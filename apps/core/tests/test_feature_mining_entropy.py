"""`feature_mining.entropy` tests. Pure functions -- no database
required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.feature_mining.engine import compute_feature
from aurum_core.feature_mining.entropy import compute_return_distribution_entropy
from aurum_core.feature_mining.feature import FeatureComputationContext, MarketBar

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


def test_entropy_is_zero_for_constant_returns() -> None:
    closes = [Decimal("100")] * 21
    value, status, _ = compute_return_distribution_entropy(
        _context(closes), window=20, bucket_width=Decimal("0.001")
    )
    assert status == "OK"
    assert value == Decimal("0")


def test_entropy_is_one_bit_for_two_equally_likely_buckets() -> None:
    closes = [Decimal("100")]
    for i in range(20):
        closes.append(closes[-1] * (Decimal("1.1") if i % 2 == 0 else Decimal("0.9")))
    value, status, _ = compute_return_distribution_entropy(
        _context(closes), window=20, bucket_width=Decimal("0.01")
    )
    assert status == "OK"
    assert value is not None
    assert abs(value - Decimal("1")) < Decimal("0.01")


def test_entropy_feature_resolves_through_engine() -> None:
    closes = [Decimal("100")] * 21
    result = compute_feature(
        feature_id="FM-ENT-001", version="v1", context=_context(closes)
    )
    assert result.status == "OK"
