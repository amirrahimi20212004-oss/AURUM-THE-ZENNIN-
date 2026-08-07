"""Deterministic News Context (docs/03 §3: `intelligence` owns
"economic-calendar ingest, blackout predicate"; Milestone 5 task scope:
"Create deterministic interfaces for: blackout windows, event severity,
minutes until/since event, macro references. LLMs never determine
eligibility.").

No calendar *vendor* is configured yet (B-10 partially resolved by
`docs/12`; Phase 2 credentials outstanding) — this module is the
mechanical interface only. `evaluate_news_context` takes an explicit,
injected calendar; it never fetches one itself. Nothing here has any AI
dependency: this module cannot be reached by `ai_gateway` (docs/03 §4),
and no field here is free text an LLM could write to.

**"Unavailable" and "clear" are different facts and are represented
differently (`docs/12` §7, Milestone 69).** Before this milestone both
collapsed to `in_blackout=False`, so a system with no calendar vendor
was indistinguishable from one that had checked a real calendar and
found nothing — the module docstring disclosed the absence honestly but
the *type* could not express it, and `pipeline` consumers could not act
on it. Now:

- `calendar=None` (the production default): no vendor configured ->
  `calendar_status="unavailable"`. Not a blackout claim in either
  direction; an admission of ignorance.
- `calendar=EMPTY_CALENDAR`: a calendar genuinely was consulted and
  returned no events in range -> `calendar_status="available"`,
  `in_blackout=False`. A real "clear" signal.

`NewsContext.blocks_news_dependent_strategy` folds both into the one
fail-closed predicate consumers should gate on (`docs/12` §7.2): a
strategy that declares `required_news_context` may not trade during a
known blackout *or* while the calendar is unavailable, because in the
second case Aurum cannot show the window is clear.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

from aurum_core.common.time import require_utc

EventSeverity = Literal["low", "medium", "high"]
_SEVERITY_RANK: dict[EventSeverity, int] = {"low": 0, "medium": 1, "high": 2}

CalendarStatus = Literal["available", "unavailable"]
"""`docs/12` §7. `"unavailable"` means no calendar source was consulted
at all (no vendor configured, or a fetch failed) — it is never a claim
about whether news is scheduled."""


@dataclass(frozen=True, slots=True, kw_only=True)
class NewsEvent:
    """One scheduled macro/news event (a "macro reference", task scope).
    `blackout_before`/`blackout_after` define its own blackout window —
    each event owns its window width; there is no single global
    constant (different event classes warrant different windows, DOC-12
    territory once a calendar vendor and B-10 resolve)."""

    event_id: str
    event_class: str
    severity: EventSeverity
    scheduled_at: datetime
    blackout_before: timedelta
    blackout_after: timedelta

    def __post_init__(self) -> None:
        if not self.event_id.strip():
            raise ValueError("event_id must be a non-empty string")
        if not self.event_class.strip():
            raise ValueError("event_class must be a non-empty string")
        if self.severity not in _SEVERITY_RANK:
            raise ValueError(
                f"severity must be one of {sorted(_SEVERITY_RANK)}, got {self.severity!r}"
            )
        require_utc(self.scheduled_at, field_name="scheduled_at")
        if self.blackout_before < timedelta(0) or self.blackout_after < timedelta(0):
            raise ValueError("blackout_before and blackout_after must both be >= 0")

    @property
    def blackout_window(self) -> tuple[datetime, datetime]:
        return (
            self.scheduled_at - self.blackout_before,
            self.scheduled_at + self.blackout_after,
        )


EMPTY_CALENDAR: tuple[NewsEvent, ...] = ()
"""A calendar that genuinely *was* consulted and contained no events in
range -- `calendar_status="available"`, `in_blackout=False`, a real
"clear" signal. **Not** the production default: that is `calendar=None`
(`"unavailable"`), since no vendor is configured yet. Passing
`EMPTY_CALENDAR` when no calendar was actually consulted would fabricate
exactly the "verified clear" claim `docs/12` §7 forbids."""


@dataclass(frozen=True, slots=True, kw_only=True)
class NewsContext:
    evaluation_time: datetime
    calendar_status: CalendarStatus
    in_blackout: bool
    active_event_refs: tuple[str, ...]
    highest_active_severity: EventSeverity | None
    minutes_until_next_event: int | None
    minutes_since_last_event: int | None

    def __post_init__(self) -> None:
        require_utc(self.evaluation_time, field_name="evaluation_time")
        if self.in_blackout and len(self.active_event_refs) == 0:
            raise ValueError("in_blackout=True requires at least one active_event_ref")
        if not self.in_blackout and len(self.active_event_refs) != 0:
            raise ValueError("active_event_refs must be empty when in_blackout=False")
        if self.calendar_status == "unavailable" and self.in_blackout:
            raise ValueError(
                "calendar_status='unavailable' can never assert in_blackout=True -- "
                "an unconsulted calendar makes no claim about scheduled news "
                "(docs/12 §7)"
            )

    @property
    def blocks_news_dependent_strategy(self) -> bool:
        """`docs/12` §7.2 — the one fail-closed predicate `pipeline`
        consumers should gate on. True during a known blackout **and**
        whenever the calendar is unavailable: in the second case Aurum
        cannot demonstrate the window is clear, and "we did not look" is
        never grounds to proceed. Strategies that do not declare
        `required_news_context` are unaffected — this predicate only
        matters where a caller has already decided news matters."""
        return self.in_blackout or self.calendar_status == "unavailable"


def evaluate_news_context(
    *, evaluation_time: datetime, calendar: Sequence[NewsEvent] | None = None
) -> NewsContext:
    """Pure, deterministic function of `(evaluation_time, calendar)` —
    no wall clock, no live feed access, no randomness (P-01). Mechanical
    windowing only: this module makes no claim about whether a given
    event class *matters* to any strategy (that is a strategy manifest's
    `required_news_context` declaration, evaluated by
    `pipeline.eligibility`, never decided here).

    `calendar=None` (the default, and the current production state) is
    **"unavailable"**, not "empty": every derived field is `None`/empty
    because nothing was consulted, and `blocks_news_dependent_strategy`
    is `True`. Pass `EMPTY_CALENDAR` only when a calendar really was
    consulted and really had no events in range."""
    require_utc(evaluation_time, field_name="evaluation_time")

    if calendar is None:
        return NewsContext(
            evaluation_time=evaluation_time,
            calendar_status="unavailable",
            in_blackout=False,
            active_event_refs=(),
            highest_active_severity=None,
            minutes_until_next_event=None,
            minutes_since_last_event=None,
        )

    active = [
        event
        for event in calendar
        if event.blackout_window[0] <= evaluation_time <= event.blackout_window[1]
    ]
    highest_severity: EventSeverity | None = None
    if active:
        severities: list[EventSeverity] = [event.severity for event in active]
        computed_highest: EventSeverity = max(
            severities, key=lambda s: _SEVERITY_RANK[s]
        )
        highest_severity = computed_highest

    future_events = [
        event for event in calendar if event.scheduled_at > evaluation_time
    ]
    minutes_until_next = None
    if future_events:
        next_event = min(future_events, key=lambda event: event.scheduled_at)
        minutes_until_next = int(
            (next_event.scheduled_at - evaluation_time).total_seconds() // 60
        )

    past_events = [event for event in calendar if event.scheduled_at <= evaluation_time]
    minutes_since_last = None
    if past_events:
        last_event = max(past_events, key=lambda event: event.scheduled_at)
        minutes_since_last = int(
            (evaluation_time - last_event.scheduled_at).total_seconds() // 60
        )

    return NewsContext(
        evaluation_time=evaluation_time,
        calendar_status="available",
        in_blackout=len(active) > 0,
        active_event_refs=tuple(event.event_id for event in active),
        highest_active_severity=highest_severity,
        minutes_until_next_event=minutes_until_next,
        minutes_since_last_event=minutes_since_last,
    )
