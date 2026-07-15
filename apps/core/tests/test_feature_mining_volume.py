"""`feature_mining.volume` tests. Pure functions -- no database
required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.feature_mining.engine import compute_feature
from aurum_core.feature_mining.feature import FeatureComputationContext, MarketBar
from aurum_core.feature_mining.volume import (
    compute_relative_volume,
    compute_volume_percentile,
    compute_volume_ratio,
)

_T0 = datetime(2026, 1, 5, tzinfo=UTC)


def _bar(
    index: int, *, close: Decimal, open_: Decimal | None = None, volume: Decimal | None
) -> MarketBar:
    return MarketBar(
        timestamp=_T0 + timedelta(minutes=index),
        open=open_ if open_ is not None else close,
        high=close + Decimal("1"),
        low=close - Decimal("1"),
        close=close,
        volume=volume,
    )


def _context(bars: tuple[MarketBar, ...]) -> FeatureComputationContext:
    return FeatureComputationContext(
        bars=bars,
        instrument="XAUUSD",
        timeframe="H1",
        evaluation_time=bars[-1].timestamp,
    )


def test_relative_volume() -> None:
    bars = (
        *(_bar(i, close=Decimal("100"), volume=Decimal("100")) for i in range(19)),
        _bar(19, close=Decimal("100"), volume=Decimal("200")),
    )
    value, status, _ = compute_relative_volume(_context(bars), window=20)
    assert status == "OK"
    assert value == Decimal("200") / (
        (Decimal("100") * 19 + Decimal("200")) / Decimal("20")
    )


def test_relative_volume_unavailable_without_volume() -> None:
    bars = tuple(_bar(i, close=Decimal("100"), volume=None) for i in range(20))
    value, status, _ = compute_relative_volume(_context(bars), window=20)
    assert status == "UNAVAILABLE"
    assert value is None


def test_volume_ratio_up_over_down() -> None:
    up_bars = tuple(
        _bar(i, close=Decimal("101"), open_=Decimal("100"), volume=Decimal("100"))
        for i in range(10)
    )
    down_bars = tuple(
        _bar(10 + i, close=Decimal("99"), open_=Decimal("100"), volume=Decimal("50"))
        for i in range(10)
    )
    value, status, _ = compute_volume_ratio(_context(up_bars + down_bars), window=20)
    assert status == "OK"
    assert value == Decimal("2")  # 1000 up / 500 down


def test_volume_ratio_unavailable_with_no_down_volume() -> None:
    bars = tuple(
        _bar(i, close=Decimal("101"), open_=Decimal("100"), volume=Decimal("100"))
        for i in range(20)
    )
    value, status, _ = compute_volume_ratio(_context(bars), window=20)
    assert status == "UNAVAILABLE"
    assert value is None


def test_volume_percentile_of_the_largest_bar() -> None:
    bars = tuple(
        _bar(i, close=Decimal("100"), volume=Decimal(str(i + 1))) for i in range(20)
    )
    value, status, _ = compute_volume_percentile(_context(bars), window=20)
    assert status == "OK"
    assert value == Decimal("100")


def test_volume_features_resolve_through_engine() -> None:
    bars = tuple(
        _bar(i, close=Decimal("100"), open_=Decimal("99"), volume=Decimal(str(i + 1)))
        for i in range(20)
    )
    context = _context(bars)
    for feature_id in ("FM-VOLU-001", "FM-VOLU-003"):
        result = compute_feature(feature_id=feature_id, version="v1", context=context)
        assert result.status == "OK", feature_id
