"""Deterministic News Context tests (Milestone 5; extended Milestone 69):
blackout windows, severity ranking, minutes until/since, and the
`docs/12` §7 availability contract — "calendar unavailable" is a
distinct state from "calendar clear", and it fails closed. Pure
functions — no database required.
"""

from datetime import UTC, datetime, timedelta

import pytest

from aurum_core.intelligence import (
    EMPTY_CALENDAR,
    NewsContext,
    NewsEvent,
    evaluate_news_context,
)

_T0 = datetime(2026, 1, 5, 13, 30, tzinfo=UTC)


def _event(
    *, event_id: str = "evt-1", severity: str = "high", scheduled_at: datetime = _T0
) -> NewsEvent:
    return NewsEvent(
        event_id=event_id,
        event_class="NFP",
        severity=severity,  # type: ignore[arg-type]
        scheduled_at=scheduled_at,
        blackout_before=timedelta(minutes=15),
        blackout_after=timedelta(minutes=30),
    )


def test_empty_calendar_is_never_in_blackout() -> None:
    context = evaluate_news_context(evaluation_time=_T0, calendar=EMPTY_CALENDAR)
    assert context.calendar_status == "available"
    assert context.in_blackout is False
    assert context.active_event_refs == ()
    assert context.highest_active_severity is None
    assert context.minutes_until_next_event is None
    assert context.minutes_since_last_event is None


def test_evaluation_time_inside_blackout_window_is_active() -> None:
    event = _event()
    context = evaluate_news_context(evaluation_time=_T0, calendar=(event,))
    assert context.in_blackout is True
    assert context.active_event_refs == ("evt-1",)
    assert context.highest_active_severity == "high"


def test_evaluation_time_before_blackout_window_is_not_active() -> None:
    event = _event()
    before = _T0 - timedelta(minutes=16)
    context = evaluate_news_context(evaluation_time=before, calendar=(event,))
    assert context.in_blackout is False
    assert context.minutes_until_next_event == 16


def test_evaluation_time_after_blackout_window_is_not_active() -> None:
    event = _event()
    after = _T0 + timedelta(minutes=31)
    context = evaluate_news_context(evaluation_time=after, calendar=(event,))
    assert context.in_blackout is False
    assert context.minutes_since_last_event == 31


def test_highest_active_severity_picks_the_most_severe_of_overlapping_events() -> None:
    low = _event(event_id="low-evt", severity="low", scheduled_at=_T0)
    high = _event(
        event_id="high-evt", severity="high", scheduled_at=_T0 + timedelta(minutes=1)
    )
    context = evaluate_news_context(
        evaluation_time=_T0 + timedelta(minutes=1), calendar=(low, high)
    )
    assert context.highest_active_severity == "high"
    assert set(context.active_event_refs) == {"low-evt", "high-evt"}


def test_blackout_window_boundaries_are_inclusive() -> None:
    event = _event()
    start, end = event.blackout_window
    assert start == _T0 - timedelta(minutes=15)
    assert end == _T0 + timedelta(minutes=30)
    context_at_start = evaluate_news_context(evaluation_time=start, calendar=(event,))
    context_at_end = evaluate_news_context(evaluation_time=end, calendar=(event,))
    assert context_at_start.in_blackout is True
    assert context_at_end.in_blackout is True


def test_news_event_rejects_negative_blackout_windows() -> None:
    with pytest.raises(ValueError, match="blackout_before"):
        NewsEvent(
            event_id="bad",
            event_class="NFP",
            severity="low",
            scheduled_at=_T0,
            blackout_before=timedelta(minutes=-1),
            blackout_after=timedelta(minutes=0),
        )


def test_news_event_rejects_invalid_severity() -> None:
    with pytest.raises(ValueError, match="severity"):
        _event(severity="extreme")


# ---------------------------------------------------------------------------
# Milestone 69 — `docs/12` §7 availability contract
# ---------------------------------------------------------------------------


def test_no_calendar_is_unavailable_not_clear() -> None:
    """`docs/12` §7.1: the production default. Before M69 this was
    indistinguishable from a consulted-and-clear calendar."""
    context = evaluate_news_context(evaluation_time=_T0)
    assert context.calendar_status == "unavailable"
    assert context.in_blackout is False
    assert context.active_event_refs == ()
    assert context.minutes_until_next_event is None
    assert context.minutes_since_last_event is None


def test_unavailable_and_empty_are_distinguishable() -> None:
    """The whole point of §7: two states that were previously one."""
    unavailable = evaluate_news_context(evaluation_time=_T0)
    consulted_clear = evaluate_news_context(
        evaluation_time=_T0, calendar=EMPTY_CALENDAR
    )
    assert unavailable.in_blackout == consulted_clear.in_blackout is False
    assert unavailable.calendar_status != consulted_clear.calendar_status


def test_unavailable_calendar_blocks_news_dependent_strategy() -> None:
    """`docs/12` §7.2 fail-closed: "we did not look" is never grounds
    to proceed."""
    assert (
        evaluate_news_context(evaluation_time=_T0).blocks_news_dependent_strategy
        is True
    )


def test_consulted_clear_calendar_does_not_block() -> None:
    assert (
        evaluate_news_context(
            evaluation_time=_T0, calendar=EMPTY_CALENDAR
        ).blocks_news_dependent_strategy
        is False
    )


def test_known_blackout_blocks() -> None:
    assert (
        evaluate_news_context(
            evaluation_time=_T0, calendar=(_event(),)
        ).blocks_news_dependent_strategy
        is True
    )


def test_unavailable_can_never_assert_a_blackout() -> None:
    """`NewsContext.__post_init__` — an unconsulted calendar cannot
    claim a blackout any more than it can claim clearance."""
    with pytest.raises(ValueError, match="unavailable"):
        NewsContext(
            evaluation_time=_T0,
            calendar_status="unavailable",
            in_blackout=True,
            active_event_refs=("evt-1",),
            highest_active_severity="high",
            minutes_until_next_event=None,
            minutes_since_last_event=None,
        )


# ---------------------------------------------------------------------------
# Milestone 69 — representative calendar fixture from `docs/12` §5/§6.2
# ---------------------------------------------------------------------------

_NB: dict[str, tuple[timedelta, timedelta]] = {
    # docs/12 §6.2 NB-01..NB-06, as (before, after)
    "high": (timedelta(minutes=30), timedelta(minutes=60)),
    "medium": (timedelta(minutes=15), timedelta(minutes=30)),
    "low": (timedelta(minutes=0), timedelta(minutes=15)),
}


def _tiered(event_id: str, event_class: str, severity: str, at: datetime) -> NewsEvent:
    before, after = _NB[severity]
    return NewsEvent(
        event_id=event_id,
        event_class=event_class,
        severity=severity,  # type: ignore[arg-type]
        scheduled_at=at,
        blackout_before=before,
        blackout_after=after,
    )


def _representative_calendar() -> tuple[NewsEvent, ...]:
    """A day shaped like a real one for XAU/USD (`docs/12` §5): an
    inflation release, a growth release, and a policy decision."""
    day = datetime(2026, 3, 18, tzinfo=UTC)
    return (
        _tiered("cpi", "inflation_release", "high", day.replace(hour=13, minute=30)),
        _tiered("retail", "growth_release", "medium", day.replace(hour=14, minute=0)),
        _tiered("fomc", "monetary_policy_decision", "high", day.replace(hour=19)),
    )


def test_representative_calendar_high_tier_window_is_asymmetric() -> None:
    """`docs/12` §6.2: after > before is the load-bearing choice."""
    calendar = _representative_calendar()
    cpi = calendar[0]
    start, end = cpi.blackout_window
    assert cpi.scheduled_at - start == timedelta(minutes=30)  # NB-01
    assert end - cpi.scheduled_at == timedelta(minutes=60)  # NB-02

    # 45 minutes after CPI is still blacked out; 45 before is not.
    assert (
        evaluate_news_context(
            evaluation_time=cpi.scheduled_at + timedelta(minutes=45), calendar=calendar
        ).in_blackout
        is True
    )
    assert (
        evaluate_news_context(
            evaluation_time=cpi.scheduled_at - timedelta(minutes=45), calendar=calendar
        ).in_blackout
        is False
    )


def test_representative_calendar_overlapping_tiers_report_highest_severity() -> None:
    """CPI (high, 13:30) and retail sales (medium, 14:00) overlap at
    14:00 — the medium event must not mask the high one."""
    calendar = _representative_calendar()
    at = datetime(2026, 3, 18, 14, 0, tzinfo=UTC)
    context = evaluate_news_context(evaluation_time=at, calendar=calendar)
    assert context.calendar_status == "available"
    assert set(context.active_event_refs) == {"cpi", "retail"}
    assert context.highest_active_severity == "high"


def test_representative_calendar_quiet_window_is_genuinely_clear() -> None:
    """17:00 sits after retail sales' window closes and before FOMC's
    opens — a real "clear" signal, not an absence of data."""
    calendar = _representative_calendar()
    at = datetime(2026, 3, 18, 17, 0, tzinfo=UTC)
    context = evaluate_news_context(evaluation_time=at, calendar=calendar)
    assert context.calendar_status == "available"
    assert context.in_blackout is False
    assert context.blocks_news_dependent_strategy is False
    assert context.minutes_until_next_event == 120  # FOMC at 19:00
