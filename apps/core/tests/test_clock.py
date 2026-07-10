"""Proves RealClock satisfies Clock and always returns aware UTC datetimes.

Also documents (without implementing) the interface any future
SimulatedClock must satisfy: `test_minimal_object_satisfying_clock_shape_
is_a_clock` shows the Clock Protocol requires exactly `now() -> datetime`
and a `mode` property — the exact shape docs/03 §5.1 describes for
SimulatedClock ("advanced by the replayer to each historical event's
timestamp"), with `mode == "simulated"` (docs/02 P-03's "logged,
read-only flag").
"""

from datetime import UTC, datetime, timedelta

from aurum_core.common.clock import Clock, RealClock


def test_real_clock_returns_aware_utc_datetime() -> None:
    value = RealClock().now()
    assert value.tzinfo is not None
    assert value.utcoffset() == timedelta(0)


def test_real_clock_mode_is_real() -> None:
    assert RealClock().mode == "real"


def test_real_clock_satisfies_clock_protocol() -> None:
    assert isinstance(RealClock(), Clock)


def test_minimal_object_satisfying_clock_shape_is_a_clock() -> None:
    class _MinimalClock:
        @property
        def mode(self) -> str:
            return "simulated"

        def now(self) -> datetime:
            return datetime(2026, 7, 10, 12, 0, tzinfo=UTC)

    assert isinstance(_MinimalClock(), Clock)


def test_real_clock_now_is_injectable_via_protocol_typed_parameter() -> None:
    def read_time(clock: Clock) -> datetime:
        return clock.now()

    result = read_time(RealClock())
    assert result.tzinfo is not None
