"""T-PROP / DST boundary tests for `intelligence.sessions` (docs/07).
Pure functions of `datetime` — no database required.
"""

from datetime import UTC, datetime

import pytest

from aurum_core.intelligence.sessions import (
    classify_session,
    daily_candle_boundary_utc,
    is_weekend_closure,
    london_session_window_utc,
    new_york_session_window_utc,
    overlap_window_utc,
    week_open_utc,
)


def test_london_session_window_is_correct_on_non_dst_date() -> None:
    # 2026-01-05: UK is on GMT (UTC+0) in January.
    instant = datetime(2026, 1, 5, 9, 0, tzinfo=UTC)
    start, end = london_session_window_utc(instant)
    assert start == datetime(2026, 1, 5, 8, 0, tzinfo=UTC)
    assert end == datetime(2026, 1, 5, 16, 30, tzinfo=UTC)


def test_london_session_window_shifts_across_bst_transition() -> None:
    # 2026-07-10: UK is on BST (UTC+1) in July -> 08:00 local is 07:00 UTC.
    instant = datetime(2026, 7, 10, 9, 0, tzinfo=UTC)
    start, end = london_session_window_utc(instant)
    assert start == datetime(2026, 7, 10, 7, 0, tzinfo=UTC)
    assert end == datetime(2026, 7, 10, 15, 30, tzinfo=UTC)


def test_new_york_session_window_shifts_across_edt_transition() -> None:
    # 2026-07-10: US is on EDT (UTC-4) -> 08:00 local is 12:00 UTC.
    instant = datetime(2026, 7, 10, 13, 0, tzinfo=UTC)
    start, end = new_york_session_window_utc(instant)
    assert start == datetime(2026, 7, 10, 12, 0, tzinfo=UTC)
    assert end == datetime(2026, 7, 10, 21, 0, tzinfo=UTC)


def test_new_york_session_window_on_est_date() -> None:
    # 2026-01-05: US is on EST (UTC-5) -> 08:00 local is 13:00 UTC.
    instant = datetime(2026, 1, 5, 14, 0, tzinfo=UTC)
    start, end = new_york_session_window_utc(instant)
    assert start == datetime(2026, 1, 5, 13, 0, tzinfo=UTC)
    assert end == datetime(2026, 1, 5, 22, 0, tzinfo=UTC)


def test_uk_us_dst_divergence_week_is_handled_without_special_casing() -> None:
    """UK's DST transition (last Sunday in March) and the US's (second
    Sunday in March) fall in different weeks — for a few days each year
    the two clocks' UTC offsets diverge from their "usual" pairing. This
    proves the overlap window is still computed correctly purely from
    each zone's own local time, with no hardcoded offset table that
    could silently be wrong during that window (docs/07 §8)."""
    # 2026-03-09: US DST already started (2nd Sunday), UK's hasn't (last
    # Sunday is 2026-03-29) -> US is UTC-4, UK is UTC+0.
    instant = datetime(2026, 3, 9, 14, 0, tzinfo=UTC)
    london_start, london_end = london_session_window_utc(instant)
    ny_start, _ny_end = new_york_session_window_utc(instant)
    assert london_start == datetime(2026, 3, 9, 8, 0, tzinfo=UTC)
    assert ny_start == datetime(2026, 3, 9, 12, 0, tzinfo=UTC)
    overlap = overlap_window_utc(instant)
    assert overlap == (ny_start, london_end)


def test_overlap_window_is_intersection_of_the_two_sessions() -> None:
    instant = datetime(2026, 1, 5, 14, 0, tzinfo=UTC)
    london_start, london_end = london_session_window_utc(instant)
    ny_start, ny_end = new_york_session_window_utc(instant)
    overlap = overlap_window_utc(instant)
    assert overlap == (max(london_start, ny_start), min(london_end, ny_end))


def test_classify_session_prioritises_overlap_over_single_session() -> None:
    overlap = overlap_window_utc(datetime(2026, 1, 5, 12, 0, tzinfo=UTC))
    assert overlap is not None
    assert classify_session(overlap[0]) == "london_ny_overlap"


def test_classify_session_returns_none_outside_all_sessions() -> None:
    # The gap between NY's winter close (22:00 UTC) and the next Asian
    # session's open (00:00 UTC next day, London-local) — the one part
    # of the day docs/07 §7 leaves genuinely uncovered.
    instant = datetime(2026, 1, 5, 23, 0, tzinfo=UTC)
    assert classify_session(instant) == "none"


def test_weekend_closure_boundaries() -> None:
    friday_before_close = datetime(2026, 1, 2, 21, 59, tzinfo=UTC)
    friday_at_close = datetime(2026, 1, 2, 22, 0, tzinfo=UTC)
    sunday_before_open = datetime(2026, 1, 4, 21, 59, tzinfo=UTC)
    sunday_at_open = datetime(2026, 1, 4, 22, 0, tzinfo=UTC)
    saturday_noon = datetime(2026, 1, 3, 12, 0, tzinfo=UTC)

    assert is_weekend_closure(friday_before_close) is False
    assert is_weekend_closure(friday_at_close) is True
    assert is_weekend_closure(saturday_noon) is True
    assert is_weekend_closure(sunday_before_open) is True
    assert is_weekend_closure(sunday_at_open) is False


def test_daily_candle_boundary_is_dst_aware() -> None:
    # 17:00 America/New_York on an EST date (Jan) is 22:00 UTC.
    winter = daily_candle_boundary_utc(datetime(2026, 1, 5).date())
    assert winter == datetime(2026, 1, 5, 22, 0, tzinfo=UTC)
    # 17:00 America/New_York on an EDT date (July) is 21:00 UTC.
    summer = daily_candle_boundary_utc(datetime(2026, 7, 10).date())
    assert summer == datetime(2026, 7, 10, 21, 0, tzinfo=UTC)


def test_week_open_utc_is_most_recent_sunday_22_utc() -> None:
    # 2026-01-05 is a Monday.
    reference = datetime(2026, 1, 5, 10, 0, tzinfo=UTC)
    assert week_open_utc(reference) == datetime(2026, 1, 4, 22, 0, tzinfo=UTC)


def test_week_open_utc_on_the_boundary_itself() -> None:
    boundary = datetime(2026, 1, 4, 22, 0, tzinfo=UTC)
    assert week_open_utc(boundary) == boundary


def test_session_functions_reject_naive_datetimes() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        london_session_window_utc(datetime(2026, 1, 5, 9, 0))
    with pytest.raises(ValueError, match="timezone-aware"):
        classify_session(datetime(2026, 1, 5, 9, 0))
