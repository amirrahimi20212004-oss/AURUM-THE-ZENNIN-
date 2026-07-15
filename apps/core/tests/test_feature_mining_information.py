"""`feature_mining.information` tests. Pure functions -- no database
required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.feature_mining.engine import compute_feature
from aurum_core.feature_mining.feature import FeatureComputationContext, MarketBar
from aurum_core.feature_mining.information import compute_return_autocorrelation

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


def test_autocorrelation_unavailable_with_zero_variance() -> None:
    closes = [Decimal("100")] * 21
    value, status, _ = compute_return_autocorrelation(_context(closes), window=20)
    assert status == "UNAVAILABLE"
    assert value is None


def test_autocorrelation_is_strongly_negative_for_strict_alternation() -> None:
    """20 returns alternating exactly +0.1/-0.1 (mean 0): every
    consecutive product is -0.01 (19 pairs, numerator -0.19), every
    squared term is 0.01 (20 terms, denominator 0.2) -> exactly -0.95,
    not a perfect -1 (that would require the pairwise-product count to
    equal the squared-term count, which a finite alternating series of
    even length never gives)."""
    closes = [Decimal("100")]
    for i in range(20):
        closes.append(closes[-1] * (Decimal("1.1") if i % 2 == 0 else Decimal("0.9")))
    value, status, _ = compute_return_autocorrelation(_context(closes), window=20)
    assert status == "OK"
    assert value == Decimal("-0.95")


def test_autocorrelation_feature_resolves_through_engine() -> None:
    closes = [Decimal(str(100 + (i % 2))) for i in range(21)]
    result = compute_feature(
        feature_id="FM-INFO-001", version="v1", context=_context(closes)
    )
    assert result.status in ("OK", "UNAVAILABLE")
