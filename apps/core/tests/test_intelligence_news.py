"""Deterministic News Context tests (Milestone 5): blackout windows,
severity ranking, minutes until/since, and the honest-empty-calendar
default. Pure functions — no database required.
"""

from datetime import UTC, datetime, timedelta

import pytest

from aurum_core.intelligence import EMPTY_CALENDAR, NewsEvent, evaluate_news_context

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
