"""`feature_mining.liquidity` tests. Pure functions -- no database
required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.feature_mining.engine import compute_feature
from aurum_core.feature_mining.feature import FeatureComputationContext, MarketBar
from aurum_core.feature_mining.liquidity import compute_spread, compute_vwap_distance

_T0 = datetime(2026, 1, 5, tzinfo=UTC)


def _bar(
    index: int,
    *,
    high: Decimal = Decimal("101"),
    low: Decimal = Decimal("99"),
    close: Decimal = Decimal("100"),
    volume: Decimal | None = None,
    spread: Decimal | None = None,
) -> MarketBar:
    return MarketBar(
        timestamp=_T0 + timedelta(minutes=index),
        open=close,
        high=high,
        low=low,
        close=close,
        volume=volume,
        spread=spread,
    )


def _context(bars: tuple[MarketBar, ...]) -> FeatureComputationContext:
    return FeatureComputationContext(
        bars=bars,
        instrument="XAUUSD",
        timeframe="H1",
        evaluation_time=bars[-1].timestamp,
    )


def test_spread_pass_through() -> None:
    bars = (_bar(0, spread=Decimal("0.3")),)
    value, status, _ = compute_spread(_context(bars))
    assert status == "OK"
    assert value == Decimal("0.3")


def test_spread_unavailable_when_not_supplied() -> None:
    bars = (_bar(0),)
    value, status, _ = compute_spread(_context(bars))
    assert status == "UNAVAILABLE"
    assert value is None


def test_vwap_distance_zero_when_close_equals_typical_price_everywhere() -> None:
    bars = tuple(
        _bar(
            i,
            high=Decimal("100"),
            low=Decimal("100"),
            close=Decimal("100"),
            volume=Decimal("10"),
        )
        for i in range(20)
    )
    value, status, _ = compute_vwap_distance(_context(bars), window=20)
    assert status == "OK"
    assert value == Decimal("0")


def test_vwap_distance_unavailable_without_volume() -> None:
    bars = tuple(_bar(i, volume=None) for i in range(20))
    value, status, _ = compute_vwap_distance(_context(bars), window=20)
    assert status == "UNAVAILABLE"
    assert value is None


def test_liquidity_features_resolve_through_engine() -> None:
    bars = tuple(
        _bar(
            i,
            high=Decimal("100"),
            low=Decimal("100"),
            close=Decimal("100"),
            volume=Decimal("10"),
            spread=Decimal("0.2"),
        )
        for i in range(20)
    )
    context = _context(bars)
    for feature_id in ("FM-LIQ-001", "FM-LIQ-002"):
        result = compute_feature(feature_id=feature_id, version="v1", context=context)
        assert result.status == "OK", feature_id
