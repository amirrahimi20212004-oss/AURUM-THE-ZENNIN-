"""`feature_mining.volatility` tests. Pure functions -- no database
required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.feature_mining.engine import compute_feature
from aurum_core.feature_mining.feature import FeatureComputationContext, MarketBar
from aurum_core.feature_mining.volatility import (
    compute_atr,
    compute_historical_volatility,
    compute_parkinson_volatility,
    compute_realized_volatility,
    compute_rolling_volatility,
    compute_true_range,
)

_T0 = datetime(2026, 1, 5, tzinfo=UTC)


def _bar(
    index: int, *, open_: Decimal, high: Decimal, low: Decimal, close: Decimal
) -> MarketBar:
    return MarketBar(
        timestamp=_T0 + timedelta(minutes=index),
        open=open_,
        high=high,
        low=low,
        close=close,
    )


def _context(bars: tuple[MarketBar, ...]) -> FeatureComputationContext:
    return FeatureComputationContext(
        bars=bars,
        instrument="XAUUSD",
        timeframe="H1",
        evaluation_time=bars[-1].timestamp,
    )


def test_true_range_uses_max_of_three_components() -> None:
    previous = _bar(
        0,
        open_=Decimal("100"),
        high=Decimal("101"),
        low=Decimal("99"),
        close=Decimal("100"),
    )
    current = _bar(
        1,
        open_=Decimal("100"),
        high=Decimal("105"),
        low=Decimal("103"),
        close=Decimal("104"),
    )
    context = _context((previous, current))
    value, status, _ = compute_true_range(context)
    # high-low=2, |high-prev_close|=5, |low-prev_close|=3 -> max=5
    assert status == "OK"
    assert value == Decimal("5")


def test_atr_is_mean_of_true_ranges() -> None:
    bars = tuple(
        _bar(
            i,
            open_=Decimal("100"),
            high=Decimal("102"),
            low=Decimal("98"),
            close=Decimal("100"),
        )
        for i in range(16)
    )
    value, status, _ = compute_atr(_context(bars), window=14)
    assert status == "OK"
    assert value == Decimal("4")  # every true range is exactly high-low=4


def test_rolling_volatility_zero_for_constant_prices() -> None:
    bars = tuple(
        _bar(
            i,
            open_=Decimal("100"),
            high=Decimal("101"),
            low=Decimal("99"),
            close=Decimal("100"),
        )
        for i in range(21)
    )
    value, status, _ = compute_rolling_volatility(_context(bars), window=20)
    assert status == "OK"
    assert value == Decimal("0")


def test_historical_volatility_is_annualised() -> None:
    closes = [Decimal("100")] * 10 + [Decimal("101")] * 11
    bars = tuple(
        _bar(i, open_=c, high=c + Decimal("1"), low=c - Decimal("1"), close=c)
        for i, c in enumerate(closes)
    )
    value, status, _ = compute_historical_volatility(_context(bars), window=20)
    assert status == "OK"
    assert value is not None
    assert value > Decimal("0")


def test_realized_volatility_distinct_formula_from_historical() -> None:
    closes = [Decimal("100")] * 10 + [Decimal("101")] * 11
    bars = tuple(
        _bar(i, open_=c, high=c + Decimal("1"), low=c - Decimal("1"), close=c)
        for i, c in enumerate(closes)
    )
    context = _context(bars)
    historical, _, _ = compute_historical_volatility(context, window=20)
    realized, _, _ = compute_realized_volatility(context, window=20)
    assert historical != realized


def test_parkinson_volatility_zero_when_high_equals_low_ratio_one() -> None:
    bars = tuple(
        _bar(
            i,
            open_=Decimal("100"),
            high=Decimal("100"),
            low=Decimal("100"),
            close=Decimal("100"),
        )
        for i in range(20)
    )
    value, status, _ = compute_parkinson_volatility(_context(bars), window=20)
    assert status == "OK"
    assert value == Decimal("0")


def test_volatility_features_resolve_through_engine() -> None:
    bars = tuple(
        _bar(
            i,
            open_=Decimal("100"),
            high=Decimal("102"),
            low=Decimal("98"),
            close=Decimal("100"),
        )
        for i in range(21)
    )
    context = _context(bars)
    for feature_id in (
        "FM-VOL-001",
        "FM-VOL-002",
        "FM-VOL-003",
        "FM-VOL-004",
        "FM-VOL-005",
        "FM-VOL-006",
    ):
        result = compute_feature(feature_id=feature_id, version="v1", context=context)
        assert result.status == "OK", feature_id
