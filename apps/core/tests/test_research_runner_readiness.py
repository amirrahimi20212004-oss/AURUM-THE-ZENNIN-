"""`research_runner.readiness` -- the data-depth readiness gate (task
requirement 6). Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from support.verified_candles import prepare_verified_candles

from aurum_core.research_runner import (
    check_warmup_readiness,
    required_warmup_candle_count,
)


def test_required_warmup_candle_count_is_600() -> None:
    """`EMA_PERIOD(50) * EMA_BURN_IN_MULTIPLE(12)` -- the exact,
    already-registered real threshold Milestone 68 found EUR/USD could
    not clear yet, not a new number invented here."""
    assert required_warmup_candle_count() == 600


def test_not_ready_when_insufficient_real_history_exists() -> None:
    instrument = f"TEST-READINESS-INSUFFICIENT-{uuid4().hex[:8]}"
    window_start = datetime(2026, 1, 5, 0, 0, tzinfo=UTC)
    # Seed only 10 hours of history -- far short of the 600 required.
    prepare_verified_candles(
        instrument,
        window_start - timedelta(hours=10),
        window_start,
        target_timeframe="1h",
    )

    result = check_warmup_readiness(
        instrument=instrument, timeframe="1h", window_start=window_start
    )
    assert not result.ready
    assert result.required_candle_count == 600
    assert result.available_candle_count == 10
    assert result.shortfall == "10/600"


def test_ready_when_sufficient_real_history_exists() -> None:
    instrument = f"TEST-READINESS-SUFFICIENT-{uuid4().hex[:8]}"
    window_start = datetime(2026, 3, 1, 0, 0, tzinfo=UTC)
    # Seed 620 hours (> 600 required) of history before window_start.
    prepare_verified_candles(
        instrument,
        window_start - timedelta(hours=620),
        window_start,
        target_timeframe="1h",
    )

    result = check_warmup_readiness(
        instrument=instrument, timeframe="1h", window_start=window_start
    )
    assert result.ready
    assert result.available_candle_count >= 600


def test_candles_at_or_after_window_start_do_not_count_towards_readiness() -> None:
    """Only history strictly *before* the evaluation window counts --
    candles inside the window itself are what the window will evaluate,
    not what warms it up."""
    instrument = f"TEST-READINESS-BOUNDARY-{uuid4().hex[:8]}"
    window_start = datetime(2026, 4, 1, 0, 0, tzinfo=UTC)
    # All history is *after* window_start -- none of it should count.
    prepare_verified_candles(
        instrument,
        window_start,
        window_start + timedelta(hours=700),
        target_timeframe="1h",
    )

    result = check_warmup_readiness(
        instrument=instrument, timeframe="1h", window_start=window_start
    )
    assert not result.ready
    assert result.available_candle_count == 0
