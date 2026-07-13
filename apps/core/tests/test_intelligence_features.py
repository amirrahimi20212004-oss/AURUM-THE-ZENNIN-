"""Unit tests for `intelligence.features` (DOC-18 §4 foundational
features) — pure functions over `ServedCandle` sequences, no database
required. Covers warm-up/status handling (FE-P12) and basic value
correctness for every foundational feature.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_contracts import DecimalValue, FeatureValue, Price

from aurum_core.intelligence import features
from aurum_core.marketdata import ServedCandle


def _candle(
    *, candle_id: str, open_: str, high: str, low: str, close: str, close_time: datetime
) -> ServedCandle:
    return ServedCandle(
        candle_id=candle_id,
        instrument="XAU/USD",
        timeframe="5m",
        open=Price.from_str(open_),
        high=Price.from_str(high),
        low=Price.from_str(low),
        close=Price.from_str(close),
        open_time=close_time - timedelta(minutes=5),
        close_time=close_time,
    )


_T0 = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)  # a Monday, London/NY session


def _series(n: int) -> list[ServedCandle]:
    """`n` candles with distinct, deterministic OHLC so rolling/wick/
    distance features are non-trivial (unlike the flat marketdata test
    fixtures)."""
    candles = []
    for i in range(n):
        base = 1900.00 + i
        candles.append(
            _candle(
                candle_id=f"c{i}",
                open_=f"{base:.2f}",
                high=f"{base + 2:.2f}",
                low=f"{base - 1:.2f}",
                close=f"{base + 1:.2f}",
                close_time=_T0 + timedelta(minutes=5 * i),
            )
        )
    return candles


def _decimal(value: FeatureValue) -> Decimal:
    assert isinstance(value, DecimalValue)
    return value.to_decimal()


def test_candle_return_no_warmup_and_correct_value() -> None:
    result = features.candle_return(_series(1))
    assert result.status == "OK"
    assert _decimal(result.value) == Decimal("1")  # close(1901) - open(1900)
    assert result.source_candle_ids == ("c0",)


def test_candle_return_empty_series_is_warmup() -> None:
    result = features.candle_return([])
    assert result.status == "WARMUP"
    assert result.value is None
    assert result.source_candle_ids == ()


def test_close_price_no_warmup_and_correct_value() -> None:
    result = features.close_price(_series(1))
    assert result.status == "OK"
    assert _decimal(result.value) == Decimal("1901")  # close of c0
    assert result.source_candle_ids == ("c0",)


def test_close_price_empty_series_is_warmup() -> None:
    result = features.close_price([])
    assert result.status == "WARMUP"
    assert result.value is None
    assert result.source_candle_ids == ()


def test_close_price_uses_most_recent_candle() -> None:
    result = features.close_price(_series(3))
    assert result.status == "OK"
    assert _decimal(result.value) == Decimal("1903")  # close of c2 (base=1902, +1)
    assert result.source_candle_ids == ("c2",)


def test_candle_body_and_wicks() -> None:
    series = _series(1)
    assert _decimal(features.candle_body(series).value) == Decimal("1")
    assert _decimal(features.candle_upper_wick(series).value) == Decimal(
        "1"
    )  # 1902 - 1901
    assert _decimal(features.candle_lower_wick(series).value) == Decimal(
        "1"
    )  # 1900 - 1899


def test_true_range_is_warmup_on_first_candle_ever() -> None:
    result = features.true_range(_series(1))
    assert result.status == "WARMUP"
    assert result.value is None


def test_true_range_uses_previous_close_once_available() -> None:
    series = _series(2)
    result = features.true_range(series)
    assert result.status == "OK"
    # candle 1: high=1903, low=1900, prev_close=1901 -> max(3, 2, 1) = 3
    assert _decimal(result.value) == Decimal("3")
    assert result.source_candle_ids == ("c0", "c1")


def test_distance_from_prev_high_and_low_warmup_on_first_candle() -> None:
    series = _series(1)
    assert features.distance_from_prev_high(series).status == "WARMUP"
    assert features.distance_from_prev_low(series).status == "WARMUP"


def test_distance_from_prev_high_and_low_values() -> None:
    series = _series(2)
    # candle1.close=1902, candle0.high=1902 -> distance 0
    assert _decimal(features.distance_from_prev_high(series).value) == Decimal("0")
    # candle1.close=1902, candle0.low=1899 -> distance 3
    assert _decimal(features.distance_from_prev_low(series).value) == Decimal("3")


def test_rolling_range_warmup_until_lookback_satisfied() -> None:
    series = _series(5)
    result = features.rolling_range(series, lookback=10)
    assert result.status == "WARMUP"
    assert result.value is None


def test_rolling_range_uses_only_the_trailing_window() -> None:
    series = _series(10)
    result = features.rolling_range(series, lookback=3)
    assert result.status == "OK"
    window = series[-3:]
    expected_high = max(_decimal_price(c.high) for c in window)
    expected_low = min(_decimal_price(c.low) for c in window)
    assert _decimal(result.value) == expected_high - expected_low
    assert result.source_candle_ids == tuple(c.candle_id for c in window)


def _decimal_price(price: Price) -> Decimal:
    return Decimal(price.mantissa).scaleb(-price.scale)


def test_session_id_warmup_on_empty_series() -> None:
    assert features.session_id([]).status == "WARMUP"


def test_session_id_returns_categorical_string() -> None:
    result = features.session_id(_series(1))
    assert result.status == "OK"
    assert isinstance(result.value, str)
    assert result.value in {"london", "new_york", "london_ny_overlap", "asia", "none"}


def test_rolling_data_availability_partial_window_is_ok_not_warmup() -> None:
    series = _series(3)
    result = features.rolling_data_availability(series, lookback=10)
    assert result.status == "OK"
    assert _decimal(result.value) == Decimal("3") / Decimal("10")


def test_rolling_data_availability_full_window_is_one() -> None:
    series = _series(10)
    result = features.rolling_data_availability(series, lookback=10)
    assert _decimal(result.value) == Decimal("1")


def test_rolling_data_availability_zero_candles_is_zero_not_warmup() -> None:
    result = features.rolling_data_availability([], lookback=5)
    assert result.status == "OK"
    assert _decimal(result.value) == Decimal("0")


def test_rolling_data_availability_rejects_nonpositive_lookback() -> None:
    import pytest

    with pytest.raises(ValueError, match="lookback must be positive"):
        features.rolling_data_availability(_series(1), lookback=0)
