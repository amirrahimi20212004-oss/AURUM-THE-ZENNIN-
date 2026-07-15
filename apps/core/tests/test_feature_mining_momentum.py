"""`feature_mining.momentum` tests. Pure functions -- no database
required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.feature_mining.engine import compute_feature
from aurum_core.feature_mining.feature import FeatureComputationContext, MarketBar
from aurum_core.feature_mining.momentum import (
    compute_log_returns,
    compute_momentum,
    compute_rate_of_change,
)

_T0 = datetime(2026, 1, 5, tzinfo=UTC)


def _bar(index: int, close: Decimal) -> MarketBar:
    return MarketBar(
        timestamp=_T0 + timedelta(minutes=index),
        open=close,
        high=close + Decimal("1"),
        low=close - Decimal("1"),
        close=close,
    )


def _context(closes: list[Decimal]) -> FeatureComputationContext:
    bars = tuple(_bar(i, c) for i, c in enumerate(closes))
    return FeatureComputationContext(
        bars=bars,
        instrument="XAUUSD",
        timeframe="H1",
        evaluation_time=bars[-1].timestamp,
    )


def test_rate_of_change() -> None:
    closes = [Decimal("100")] * 10 + [Decimal("110")]
    value, status, _ = compute_rate_of_change(_context(closes), window=10)
    assert status == "OK"
    assert value == Decimal("10")  # (110-100)/100*100


def test_log_returns() -> None:
    closes = [Decimal("100"), Decimal("110")]
    value, status, _ = compute_log_returns(_context(closes))
    assert status == "OK"
    assert value == (Decimal("110") / Decimal("100")).ln()


def test_log_returns_unavailable_for_non_positive_close() -> None:
    closes = [Decimal("100"), Decimal("-5")]
    value, status, _ = compute_log_returns(_context(closes))
    assert status == "UNAVAILABLE"
    assert value is None


def test_momentum_is_raw_price_difference() -> None:
    closes = [Decimal("100")] * 10 + [Decimal("115")]
    value, status, _ = compute_momentum(_context(closes), window=10)
    assert status == "OK"
    assert value == Decimal("15")


def test_momentum_features_resolve_through_engine() -> None:
    closes = [Decimal(str(100 + i)) for i in range(11)]
    context = _context(closes)
    for feature_id in ("FM-MOM-001", "FM-MOM-002", "FM-MOM-003"):
        result = compute_feature(feature_id=feature_id, version="v1", context=context)
        assert result.status == "OK", feature_id
