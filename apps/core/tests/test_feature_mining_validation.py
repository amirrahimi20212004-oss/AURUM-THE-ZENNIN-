"""`feature_mining.validation` tests. Pure functions -- no database
required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.feature_mining.feature import FeatureComputationContext, MarketBar
from aurum_core.feature_mining.metadata import build_feature_metadata
from aurum_core.feature_mining.registry import Feature
from aurum_core.feature_mining.validation import (
    run_preflight,
    validate_output_range,
    verify_reproducibility,
)

_T0 = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _bar(index: int, **overrides: object) -> MarketBar:
    base: dict[str, object] = {
        "timestamp": _T0 + timedelta(minutes=index),
        "open": Decimal("100"),
        "high": Decimal("101"),
        "low": Decimal("99"),
        "close": Decimal("100.5"),
    }
    base.update(overrides)
    return MarketBar(**base)  # type: ignore[arg-type]


def _context(
    bars: tuple[MarketBar, ...], **overrides: object
) -> FeatureComputationContext:
    base: dict[str, object] = {
        "bars": bars,
        "instrument": "XAUUSD",
        "timeframe": "H1",
        "evaluation_time": bars[-1].timestamp if bars else _T0,
    }
    base.update(overrides)
    return FeatureComputationContext(**base)  # type: ignore[arg-type]


def test_preflight_ok_when_everything_satisfied() -> None:
    bars = tuple(_bar(i) for i in range(5))
    result = run_preflight(_context(bars), warmup_length=3, required_inputs=("close",))
    assert result.status == "OK"
    assert result.passed


def test_preflight_warmup_when_insufficient_bars() -> None:
    bars = tuple(_bar(i) for i in range(2))
    result = run_preflight(_context(bars), warmup_length=5, required_inputs=())
    assert result.status == "WARMUP"
    assert not result.passed


def test_preflight_unavailable_when_required_volume_missing() -> None:
    bars = tuple(_bar(i) for i in range(3))
    result = run_preflight(_context(bars), warmup_length=3, required_inputs=("volume",))
    assert result.status == "UNAVAILABLE"


def test_preflight_unavailable_when_required_session_bounds_missing() -> None:
    bars = tuple(_bar(i) for i in range(1))
    result = run_preflight(
        _context(bars),
        warmup_length=1,
        required_inputs=("session_open", "session_close"),
    )
    assert result.status == "UNAVAILABLE"


def test_preflight_lookahead_violation_when_bar_is_after_evaluation_time() -> None:
    bars = tuple(_bar(i) for i in range(3))
    context = _context(bars, evaluation_time=bars[0].timestamp)
    result = run_preflight(context, warmup_length=1, required_inputs=())
    assert result.status == "LOOKAHEAD_VIOLATION"


def test_preflight_corrupt_when_bars_not_strictly_increasing() -> None:
    bars = (_bar(0), _bar(0))  # identical timestamps
    context = _context(bars, evaluation_time=bars[-1].timestamp + timedelta(hours=1))
    result = run_preflight(context, warmup_length=1, required_inputs=())
    assert result.status == "CORRUPT"


def test_preflight_corrupt_when_a_bar_is_bypassed_into_a_non_finite_state() -> None:
    """`MarketBar.__post_init__` already refuses NaN/Infinity at
    construction -- this proves `_validate_finite`'s own redundant
    defense-in-depth actually works, by bypassing the frozen dataclass's
    normal construction path directly (the only way to reach this
    branch through this module's public API)."""
    bar = _bar(0)
    object.__setattr__(bar, "close", Decimal("NaN"))
    context = _context((bar,), evaluation_time=bar.timestamp)
    result = run_preflight(context, warmup_length=1, required_inputs=())
    assert result.status == "CORRUPT"


def test_validate_output_range_passes_none() -> None:
    assert validate_output_range(None, lower=Decimal(0), upper=Decimal(100))


def test_validate_output_range_rejects_below_lower() -> None:
    assert not validate_output_range(
        Decimal("-1"), lower=Decimal(0), upper=Decimal(100)
    )


def test_validate_output_range_rejects_above_upper() -> None:
    assert not validate_output_range(
        Decimal("101"), lower=Decimal(0), upper=Decimal(100)
    )


def test_validate_output_range_accepts_within_bounds() -> None:
    assert validate_output_range(Decimal("50"), lower=Decimal(0), upper=Decimal(100))


def test_verify_reproducibility_true_for_a_pure_function() -> None:
    feature = Feature(
        metadata=build_feature_metadata(
            feature_id="FM-TEST-REPRO",
            version="v1",
            category="volatility",
            description="test",
            warmup_length=1,
            required_inputs=(),
        ),
        compute=lambda ctx: (Decimal(len(ctx.bars)), "OK", ()),
    )
    bars = tuple(_bar(i) for i in range(3))
    assert verify_reproducibility(feature, _context(bars))
