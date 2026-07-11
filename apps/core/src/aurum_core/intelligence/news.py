"""Deterministic News Context (docs/03 §3: `intelligence` owns
"economic-calendar ingest, blackout predicate"; Milestone 5 task scope:
"Create deterministic interfaces for: blackout windows, event severity,
minutes until/since event, macro references. LLMs never determine
eligibility.").

No calendar *vendor* exists (B-10 open) — this module is the mechanical
interface only. `evaluate_news_context` takes an explicit, injected
calendar (a plain sequence of `NewsEvent`); it never fetches one itself.
The production default is `EMPTY_CALENDAR` — so `in_blackout` is always
`False` today, an honest absence (no vendor to source events from), not
a fabricated "confirmed no news" claim. Nothing here has any AI
dependency: this module cannot be reached by `ai_gateway` (docs/03 §4),
and no field here is free text an LLM could write to.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

from aurum_core.common.time import require_utc

EventSeverity = Literal["low", "medium", "high"]
_SEVERITY_RANK: dict[EventSeverity, int] = {"low": 0, "medium": 1, "high": 2}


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
"""The production default until a calendar vendor exists (B-10 open) —
an explicit, honestly-empty calendar, never a fabricated "verified
clear" signal."""


@dataclass(frozen=True, slots=True, kw_only=True)
class NewsContext:
    evaluation_time: datetime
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


def evaluate_news_context(
    *, evaluation_time: datetime, calendar: Sequence[NewsEvent] = EMPTY_CALENDAR
) -> NewsContext:
    """Pure, deterministic function of `(evaluation_time, calendar)` —
    no wall clock, no live feed access, no randomness (P-01). Mechanical
    windowing only: this module makes no claim about whether a given
    event class *matters* to any strategy (that is a strategy manifest's
    `required_news_context` declaration, evaluated by
    `pipeline.eligibility`, never decided here)."""
    require_utc(evaluation_time, field_name="evaluation_time")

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
        in_blackout=len(active) > 0,
        active_event_refs=tuple(event.event_id for event in active),
        highest_active_severity=highest_severity,
        minutes_until_next_event=minutes_until_next,
        minutes_since_last_event=minutes_since_last,
    )
