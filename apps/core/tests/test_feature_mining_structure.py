"""`feature_mining.structure` tests. Pure functions -- no database
required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.feature_mining.engine import compute_feature
from aurum_core.feature_mining.feature import FeatureComputationContext, MarketBar
from aurum_core.feature_mining.structure import compute_range_percentile

_T0 = datetime(2026, 1, 5, tzinfo=UTC)


def _bar(index: int, *, high: Decimal, low: Decimal) -> MarketBar:
    return MarketBar(
        timestamp=_T0 + timedelta(minutes=index),
        open=low,
        high=high,
        low=low,
        close=(high + low) / Decimal(2),
    )


def _context(bars: tuple[MarketBar, ...]) -> FeatureComputationContext:
    return FeatureComputationContext(
        bars=bars,
        instrument="XAUUSD",
        timeframe="H1",
        evaluation_time=bars[-1].timestamp,
    )


def test_range_percentile_of_the_widest_bar() -> None:
    bars = tuple(_bar(i, high=Decimal(100 + i), low=Decimal("100")) for i in range(20))
    value, status, _ = compute_range_percentile(_context(bars), window=20)
    assert status == "OK"
    assert value == Decimal("100")


def test_range_percentile_resolves_through_engine() -> None:
    bars = tuple(_bar(i, high=Decimal(100 + i), low=Decimal("100")) for i in range(20))
    result = compute_feature(
        feature_id="FM-STRUCT-001", version="v1", context=_context(bars)
    )
    assert result.status == "OK"
