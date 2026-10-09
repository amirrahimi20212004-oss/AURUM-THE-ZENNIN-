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


# --- ATR / EMA numerical verification ---------------------------------------
#
# Added by the Phase-A execution audit. Until then `average_true_range` and
# `ema_close` — the two features DOC-14's whole geometry rests on (S-01's stop
# is `stop_buffer_atr x atr`; C-06's trend filter is `ema_close_1h`) — had no
# direct numerical test of any kind, while every simpler feature above did.
#
# Every constant below was cross-validated during that audit against three
# independent references outside this repository: an exact-`Decimal`
# reimplementation written from the docstrings, pandas 3.0.5, and TA-Lib 0.7.1.
# The references are deliberately *not* project dependencies — the verified
# values are pinned here instead, so the check runs with no new imports.
#
# One divergence is by design and worth stating plainly: `average_true_range`
# is a *simple* moving average of true range, not Wilder's exponentially
# smoothed ATR. Its own docstring says so and gives the reason (P-01: no hidden
# memory across evaluations). Against TA-Lib's Wilder ATR on a 200-candle
# random-walk series the two differ by +4.61% at `period=14`. That is a
# documented modelling choice, not an error — but any comparison with an
# external ATR must account for it.

_TR_BRANCH_SERIES = [
    # Designed so each successive true range selects a *different* branch of
    # TR's three-way max. pandas independently reproduces [3.0, 2.5, 8.0, 15.5].
    ("100.00", "102.00", "99.00", "101.00"),  # no previous close
    ("101.00", "103.00", "100.50", "102.00"),  # TR = high - low = 2.50
    ("102.00", "110.00", "109.00", "109.50"),  # TR = |high - prev_close| = 8.00
    ("109.50", "95.00", "94.00", "94.50"),  # TR = |low - prev_close| = 15.50
]


def _branch_series() -> list[ServedCandle]:
    return [
        _candle(
            candle_id=f"tr{i}",
            open_=o,
            high=h,
            low=low,
            close=c,
            close_time=_T0 + timedelta(minutes=5 * i),
        )
        for i, (o, h, low, c) in enumerate(_TR_BRANCH_SERIES)
    ]


def _ema_series() -> list[ServedCandle]:
    """Closes 100, 102, ... 110 — chosen so the SMA-seeded recursion lands on
    a whole number: seed = mean(100, 102, 104) = 102, k = 2/(3+1) = 0.5, then
    104 -> 106 -> 108. TA-Lib EMA(period=3) returns 108.0 for the same input."""
    return [
        _candle(
            candle_id=f"em{i}",
            open_=f"{v}.00",
            high=f"{v + 1}.00",
            low=f"{v - 1}.00",
            close=f"{v}.00",
            close_time=_T0 + timedelta(minutes=5 * i),
        )
        for i, v in enumerate([100, 102, 104, 106, 108, 110])
    ]


def test_true_range_selects_each_branch_of_the_three_way_max() -> None:
    series = _branch_series()
    expected = [Decimal("2.50"), Decimal("8.00"), Decimal("15.50")]
    for index, want in enumerate(expected, start=1):
        result = features.true_range(series[: index + 1])
        assert result.status == "OK"
        assert _decimal(result.value) == want, f"candle {index}"


def test_average_true_range_matches_hand_computed_sma_of_true_range() -> None:
    result = features.average_true_range(_branch_series(), period=3)
    assert result.status == "OK"
    # (2.50 + 8.00 + 15.50) / 3, quantized to the engine's 6dp output scale.
    assert _decimal(result.value) == Decimal("8.666667")


def test_average_true_range_warmup_boundary_is_period_plus_one() -> None:
    """`period` true ranges need `period + 1` candles — the extra one supplies
    the first previous close. One short is WARMUP, never a partial average."""
    series = _series(30)
    assert features.average_true_range(series[:14], period=14).status == "WARMUP"
    assert features.average_true_range(series[:15], period=14).status == "OK"
    assert features.average_true_range([], period=14).status == "WARMUP"


def test_average_true_range_rejects_a_nonpositive_period() -> None:
    for bad in (0, -1):
        try:
            features.average_true_range(_series(30), period=bad)
        except ValueError as exc:
            assert "period must be positive" in str(exc)
        else:  # pragma: no cover - the raise is the contract
            raise AssertionError(f"period={bad} must raise")


def test_average_true_range_is_bounded_by_its_own_window() -> None:
    """P-01: no hidden memory. Extra history before the window cannot change
    the value — this is what makes stateless recomputation at replay sound."""
    series = _series(60)
    assert (
        features.average_true_range(series[40:], period=14).value
        == features.average_true_range(series, period=14).value
    )


def test_average_true_range_source_candles_name_exactly_its_window() -> None:
    series = _series(60)
    result = features.average_true_range(series, period=14)
    assert result.source_candle_ids == tuple(c.candle_id for c in series[-15:])


def test_ema_close_matches_hand_computed_sma_seeded_recursion() -> None:
    result = features.ema_close(_ema_series(), period=3, burn_in_multiple=2)
    assert result.status == "OK"
    assert _decimal(result.value) == Decimal("108.000000")


def test_ema_close_warmup_boundary_is_period_times_burn_in_multiple() -> None:
    series = _series(60)
    assert features.ema_close(series[:49], period=10, burn_in_multiple=5).status == (
        "WARMUP"
    )
    assert features.ema_close(series[:50], period=10, burn_in_multiple=5).status == "OK"
    assert features.ema_close([], period=10, burn_in_multiple=5).status == "WARMUP"


def test_ema_close_rejects_nonpositive_period_or_burn_in_multiple() -> None:
    series = _series(60)
    for period, multiple, fragment in ((0, 5, "period"), (10, 0, "burn_in_multiple")):
        try:
            features.ema_close(series, period=period, burn_in_multiple=multiple)
        except ValueError as exc:
            assert f"{fragment} must be positive" in str(exc)
        else:  # pragma: no cover - the raise is the contract
            raise AssertionError(f"period={period} multiple={multiple} must raise")


def test_ema_close_is_bounded_by_its_own_burn_in_window() -> None:
    series = _series(80)
    assert (
        features.ema_close(series[30:], period=10, burn_in_multiple=5).value
        == features.ema_close(series, period=10, burn_in_multiple=5).value
    )


def test_ema_close_source_candles_name_exactly_its_window() -> None:
    series = _series(80)
    result = features.ema_close(series, period=10, burn_in_multiple=5)
    assert result.source_candle_ids == tuple(c.candle_id for c in series[-50:])


def test_atr_and_ema_are_deterministic_across_repeated_evaluation() -> None:
    """T-REPLAY at the feature level: the same input must give one answer,
    every time, with no accumulation between calls."""
    series = _series(80)
    atr = {
        _decimal(features.average_true_range(series, period=14).value)
        for _ in range(25)
    }
    ema = {
        _decimal(features.ema_close(series, period=10, burn_in_multiple=5).value)
        for _ in range(25)
    }
    assert len(atr) == 1, atr
    assert len(ema) == 1, ema
