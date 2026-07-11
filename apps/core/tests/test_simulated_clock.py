"""T-UNIT for `SimulatedClock` (docs/03 §5.1) — no DB, no network, no
wall clock (docs/02 P-01 NFR-07)."""

from datetime import UTC, datetime, timedelta, timezone

import pytest

from aurum_core.common.clock import Clock, SimulatedClock


def test_simulated_clock_mode_is_simulated() -> None:
    assert SimulatedClock().mode == "simulated"


def test_simulated_clock_satisfies_clock_protocol() -> None:
    assert isinstance(SimulatedClock(), Clock)


def test_simulated_clock_now_before_advance_raises() -> None:
    clock = SimulatedClock()
    with pytest.raises(RuntimeError, match="advance_to"):
        clock.now()


def test_simulated_clock_now_returns_last_advanced_instant() -> None:
    clock = SimulatedClock()
    instant = datetime(2026, 7, 10, 12, 5, tzinfo=UTC)
    clock.advance_to(instant)
    assert clock.now() == instant


def test_simulated_clock_advance_forward_succeeds() -> None:
    clock = SimulatedClock()
    clock.advance_to(datetime(2026, 7, 10, 12, 0, tzinfo=UTC))
    clock.advance_to(datetime(2026, 7, 10, 12, 5, tzinfo=UTC))
    assert clock.now() == datetime(2026, 7, 10, 12, 5, tzinfo=UTC)


def test_simulated_clock_advance_to_same_instant_succeeds() -> None:
    clock = SimulatedClock()
    instant = datetime(2026, 7, 10, 12, 0, tzinfo=UTC)
    clock.advance_to(instant)
    clock.advance_to(instant)
    assert clock.now() == instant


def test_simulated_clock_refuses_moving_backwards() -> None:
    clock = SimulatedClock()
    clock.advance_to(datetime(2026, 7, 10, 12, 5, tzinfo=UTC))
    with pytest.raises(ValueError, match="cannot move backwards"):
        clock.advance_to(datetime(2026, 7, 10, 12, 0, tzinfo=UTC))


def test_simulated_clock_rejects_naive_datetime() -> None:
    clock = SimulatedClock()
    with pytest.raises(ValueError, match="timezone-aware"):
        clock.advance_to(datetime(2026, 7, 10, 12, 0))


def test_simulated_clock_rejects_non_utc_datetime() -> None:
    clock = SimulatedClock()
    non_utc = datetime(2026, 7, 10, 12, 0, tzinfo=timezone(timedelta(hours=1)))
    with pytest.raises(ValueError, match="must be UTC"):
        clock.advance_to(non_utc)
