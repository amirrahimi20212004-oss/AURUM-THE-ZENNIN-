"""Session calendars (docs/07 §3a, Milestone 73).

Covers the two new closure rules, the interval-vs-instant semantics
choice §12 makes normative, DST correctness across a real transition,
and — most importantly — that an instrument declaring no calendar keeps
docs/07 §2's fixed-UTC behaviour unchanged.
"""

from datetime import UTC, datetime, timedelta

from aurum_core.marketdata.session_calendars import (
    CME_METALS_V1,
    get_session_calendar,
    is_within_daily_closure,
    is_within_weekly_closure,
)

HOUR = timedelta(hours=1)
FIVE_MIN = timedelta(minutes=5)


def _utc(y: int, m: int, d: int, hh: int, mm: int = 0) -> datetime:
    return datetime(y, m, d, hh, mm, tzinfo=UTC)


class TestResolution:
    def test_none_ref_resolves_to_none(self) -> None:
        """The fail-closed default: no declaration -> no calendar."""
        assert get_session_calendar(None) is None

    def test_unknown_ref_resolves_to_none_rather_than_raising(self) -> None:
        """Fail-closed direction: an unrecognised ref means more gaps stay
        UNEXPLAINED_GAP, never fewer."""
        assert get_session_calendar("no-such-calendar-v9") is None

    def test_known_ref_resolves(self) -> None:
        assert get_session_calendar("cme-metals-v1") is CME_METALS_V1


class TestDailyClosure:
    def test_slot_covering_the_pause_is_closure(self) -> None:
        """2026-07-07 22:00Z covers 21:00-22:00Z = 17:00-18:00 EDT."""
        assert is_within_daily_closure(
            CME_METALS_V1, slot=_utc(2026, 7, 7, 22), duration=HOUR
        )

    def test_slot_ending_at_pause_start_is_not_closure(self) -> None:
        """21:00Z covers 20:00-21:00Z = 16:00-17:00 EDT — still trading.
        This is the slot the instant-only reading would wrongly exclude."""
        assert not is_within_daily_closure(
            CME_METALS_V1, slot=_utc(2026, 7, 7, 21), duration=HOUR
        )

    def test_slot_after_pause_is_not_closure(self) -> None:
        assert not is_within_daily_closure(
            CME_METALS_V1, slot=_utc(2026, 7, 7, 23), duration=HOUR
        )

    def test_five_minute_slots_spanning_the_pause(self) -> None:
        """Exactly the twelve 5m slots closing 21:05Z..22:00Z."""
        closed = [
            s
            for i in range(288)
            if is_within_daily_closure(
                CME_METALS_V1,
                slot=(s := _utc(2026, 7, 7, 0) + FIVE_MIN * (i + 1)),
                duration=FIVE_MIN,
            )
        ]
        assert len(closed) == 12
        assert min(closed) == _utc(2026, 7, 7, 21, 5)
        assert max(closed) == _utc(2026, 7, 7, 22, 0)

    def test_dst_shifts_the_utc_window_without_special_casing(self) -> None:
        """docs/07 §8: correctness is a consequence of local-civil-time
        representation. In January the pause is 22:00-23:00Z (EST)."""
        assert is_within_daily_closure(
            CME_METALS_V1, slot=_utc(2026, 1, 7, 23), duration=HOUR
        )
        assert not is_within_daily_closure(
            CME_METALS_V1, slot=_utc(2026, 1, 7, 22), duration=HOUR
        )

    def test_weekend_is_not_daily_closure(self) -> None:
        """Saturday/Sunday are the weekly rules' concern, not the pause's."""
        assert not is_within_daily_closure(
            CME_METALS_V1, slot=_utc(2026, 7, 11, 22), duration=HOUR
        )
        assert not is_within_daily_closure(
            CME_METALS_V1, slot=_utc(2026, 7, 12, 22), duration=HOUR
        )


class TestWeeklyClosure:
    def test_sunday_slot_ending_at_reopen_is_closure(self) -> None:
        """The regression this milestone exists for: 2026-07-12 22:00Z
        covers 17:00-18:00 EDT, before the 18:00 reopen. docs/07 §2's
        fixed-UTC rule called this tradeable."""
        assert is_within_weekly_closure(
            CME_METALS_V1, slot=_utc(2026, 7, 12, 22), duration=HOUR
        )

    def test_sunday_slot_after_reopen_is_not_closure(self) -> None:
        assert not is_within_weekly_closure(
            CME_METALS_V1, slot=_utc(2026, 7, 12, 23), duration=HOUR
        )

    def test_midweek_is_never_weekly_closure(self) -> None:
        for day in (6, 7, 8, 9):  # Mon-Thu, local-time midweek
            assert not is_within_weekly_closure(
                CME_METALS_V1, slot=_utc(2026, 7, day, 22), duration=HOUR
            )

    def test_sunday_utc_early_hours_are_saturday_locally(self) -> None:
        """Regression: Sunday 00:00-04:00 UTC is Saturday evening in New
        York. Mixing a UTC weekday test with a local one dropped exactly
        these slots, leaving 12 unexplained 1h gaps instead of 4."""
        for hour in (1, 2, 3, 4):
            assert is_within_weekly_closure(
                CME_METALS_V1, slot=_utc(2026, 7, 12, hour), duration=HOUR
            )

    def test_friday_local_close_is_weekly_closure(self) -> None:
        """Friday 21:05Z = 17:05 EDT — the daily pause becomes the weekend."""
        assert is_within_weekly_closure(
            CME_METALS_V1, slot=_utc(2026, 7, 10, 22), duration=HOUR
        )
        assert not is_within_weekly_closure(
            CME_METALS_V1, slot=_utc(2026, 7, 10, 21), duration=HOUR
        )

    def test_reopen_boundary_moves_with_dst(self) -> None:
        """January: 18:00 EST = 23:00Z, so the 23:00Z slot is still shut
        where in July it would already be trading."""
        assert is_within_weekly_closure(
            CME_METALS_V1, slot=_utc(2026, 1, 11, 23), duration=HOUR
        )
        assert not is_within_weekly_closure(
            CME_METALS_V1, slot=_utc(2026, 1, 12, 0), duration=HOUR
        )
