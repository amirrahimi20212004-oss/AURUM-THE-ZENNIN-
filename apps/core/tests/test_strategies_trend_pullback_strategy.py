"""`TrendPullbackStrategy.evaluate()` integration tests (Milestone 5):
long setup, short setup, expiry, invalidation/cancellation, deterministic
replay, feature binding, and boundary conditions. Pure — no database
required (a fake `MarketView`/`FeatureView` pair stands in for the real
ones, exactly as `strategies.framework`'s own tests do).

"Duplicate prevention" (DOC-14 C-08/OD-6) is deliberately **not** tested
here: the strategy is stateless by design (DOC-14 §6 P-01) and has no
memory of its own past output, so it cannot enforce this itself — it is
enforced by `pipeline`'s coordinator using `leg_key` history, tested in
`test_pipeline_coordinator_multistrategy.py`.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_contracts import (
    ClassificationRef,
    DecimalValue,
    FeatureVectorRef,
    RegimeRecord,
)

from aurum_core.strategies.framework import NoTrade, SetupCandidate, StrategyContext
from aurum_core.strategies.trend_pullback import TrendPullbackStrategy
from aurum_core.strategies.trend_pullback.parameters import PARAMETER_SPECS
from support.trend_pullback_fixtures import (
    FakeFeatureView,
    FakeMarketView,
    build_candle_series,
    fake_ok_feature,
)

_START = datetime(2026, 1, 5, 0, 0, tzinfo=UTC)
_STEP = timedelta(minutes=5)
_INSTRUMENT = "XAU/USD"

_ATR_LEAD_IN = 14
"""`ATR_PERIOD_FOR_LEG_QUALIFICATION` (parameters.py) is 14: L-02's
historical ATR-at-B check needs that many closed candles strictly
before B, or `identify_impulse_leg` cannot evaluate it and every
candidate end is skipped (`NO_QUALIFIED_IMPULSE_LEG`), independent of
whether a real leg is otherwise present. Every scenario below prepends
this many flat candles (identical to `ohlc[0]`, so they can never
themselves register as a swing point — ties disqualify, DOC-14 §5.1)
ahead of the scenario's own candles, purely to satisfy that historical
lookback; the strategy's real-time C-05 ATR check is separately
supplied via `atr_value` and is unaffected by this lead-in."""

_LONG_OHLC: list[tuple[str, str, str, str]] = [
    ("1885", "1886", "1884", "1885"),  # idx0
    ("1883", "1884", "1880", "1882"),  # idx1 (A)
    ("1882", "1895", "1881", "1894"),  # idx2
    ("1894", "1900", "1893", "1899"),  # idx3
    ("1899", "1910", "1898", "1905"),  # idx4 (B)
    ("1905", "1908", "1900", "1903"),  # idx5
    ("1902", "1903", "1895", "1898"),  # idx6 (deepest pullback)
    ("1898", "1900", "1897", "1899"),  # idx7
    ("1899", "1906", "1899", "1905"),  # idx8 (trigger)
]

_SHORT_OHLC: list[tuple[str, str, str, str]] = [
    ("1915", "1916", "1914", "1915"),  # idx0
    ("1917", "1920", "1916", "1918"),  # idx1 (A)
    ("1918", "1919", "1905", "1906"),  # idx2
    ("1906", "1907", "1900", "1901"),  # idx3
    ("1901", "1902", "1890", "1895"),  # idx4 (B)
    ("1895", "1900", "1892", "1897"),  # idx5
    ("1897", "1905", "1897", "1902"),  # idx6 (deepest pullback)
    ("1902", "1903", "1900", "1901"),  # idx7
    ("1901", "1901", "1894", "1895"),  # idx8 (trigger)
]


def _regime_record(regime: str, *, evaluation_time: datetime) -> RegimeRecord:
    return RegimeRecord(
        regime=regime,  # type: ignore[arg-type]
        taxonomy_version="v1",
        engine_version="v1",
        config_version="v0-unconfigured",
        feature_vector_schema_version="fv-v2",
        evaluation_time=evaluation_time,
        feature_vector_ref=FeatureVectorRef("fake-vector-ref"),
        condition_trace=("fake",),
        scores=(),
        previous_regime=None,
        dwell_count=0,
        from_regime=None,
        classification_ref=ClassificationRef("fake-classification-ref"),
    )


def _default_parameters() -> dict[str, DecimalValue]:
    overrides = {
        "FP-1101": "1",  # k
        "FP-1102": "9",  # leg_lookback
        "FP-1103": "0.5",  # leg_min_atr
        "FP-1104": "0.3",  # r_min
        "FP-1105": "0.7",  # r_max
        "FP-1106": "0.9",  # inval_ratio
        "FP-1107": "0",  # atr_floor
        "FP-1108": "0",  # entry_buffer_atr
        "FP-1109": "0",  # stop_buffer_atr
        "FP-1110": "2.0",  # target_r
        "FP-1111": "1.5",  # min_rr
        "FP-1112": "6",  # trigger_expiry
    }
    assert set(overrides) == {spec.parameter_id for spec in PARAMETER_SPECS}
    return {
        parameter_id: DecimalValue.from_str(value)
        for parameter_id, value in overrides.items()
    }


def _build_context(
    *,
    ohlc: list[tuple[str, str, str, str]],
    regime: str | None,
    evaluation_time: datetime,
    ema_value: Decimal = Decimal("1850"),
    hourly_close: str = "1900",
    atr_value: Decimal | None = Decimal("11"),
    ema_status_ok: bool = True,
    parameters: dict[str, DecimalValue] | None = None,
) -> StrategyContext:
    lead_in = [ohlc[0]] * _ATR_LEAD_IN
    five_minute = build_candle_series(
        [*lead_in, *ohlc],
        instrument=_INSTRUMENT,
        timeframe="5m",
        start=_START - _STEP * _ATR_LEAD_IN,
        step=_STEP,
        id_prefix="c5",
    )
    hourly = build_candle_series(
        [("1880", "1905", "1875", hourly_close)],
        instrument=_INSTRUMENT,
        timeframe="1h",
        start=evaluation_time - timedelta(hours=1),
        step=timedelta(hours=1),
        id_prefix="c1h",
    )
    market_view = FakeMarketView(
        evaluation_time=evaluation_time, series={"5m": five_minute, "1h": hourly}
    )
    values = {}
    if atr_value is not None:
        values[("atr", "v1")] = fake_ok_feature(
            feature_id="atr",
            version="v1",
            value=atr_value,
            evaluation_time=evaluation_time,
        )
    if ema_status_ok:
        values[("ema_close_1h", "v2")] = fake_ok_feature(
            feature_id="ema_close_1h",
            version="v2",
            value=ema_value,
            evaluation_time=evaluation_time,
        )
    feature_view = FakeFeatureView(evaluation_time=evaluation_time, values=values)
    return StrategyContext(
        instrument=_INSTRUMENT,
        evaluation_time=evaluation_time,
        market_view=market_view,
        feature_view=feature_view,
        regime_record=(
            _regime_record(regime, evaluation_time=evaluation_time) if regime else None
        ),
        config_version="test-config-v1",
        parameters=parameters or _default_parameters(),
    )


def _evaluation_time_for(ohlc: list[tuple[str, str, str, str]]) -> datetime:
    return _START + _STEP * len(ohlc)


def test_long_setup_produces_a_setup_candidate() -> None:
    context = _build_context(
        ohlc=_LONG_OHLC,
        regime="bull_trend",
        evaluation_time=_evaluation_time_for(_LONG_OHLC),
    )
    output = TrendPullbackStrategy().evaluate(context)
    assert isinstance(output, SetupCandidate)
    assert output.direction == "long"
    assert (
        output.stop_price.to_decimal()
        < output.entry_price.to_decimal()
        < output.target_price.to_decimal()
    )
    assert output.entry_price.to_decimal() == Decimal("1903")
    assert output.stop_price.to_decimal() == Decimal("1895")
    assert output.target_price.to_decimal() == Decimal("1919")
    assert output.source_candle_ids[0] == f"c5-{_ATR_LEAD_IN + 1}"  # A
    assert output.source_candle_ids[1] == f"c5-{_ATR_LEAD_IN + 4}"  # B


def test_short_setup_produces_a_setup_candidate() -> None:
    context = _build_context(
        ohlc=_SHORT_OHLC,
        regime="bear_trend",
        evaluation_time=_evaluation_time_for(_SHORT_OHLC),
        ema_value=Decimal("1950"),
        hourly_close="1900",
    )
    output = TrendPullbackStrategy().evaluate(context)
    assert isinstance(output, SetupCandidate)
    assert output.direction == "short"
    assert (
        output.target_price.to_decimal()
        < output.entry_price.to_decimal()
        < output.stop_price.to_decimal()
    )


def test_regime_incompatible_is_no_trade() -> None:
    context = _build_context(
        ohlc=_LONG_OHLC,
        regime="balanced_range",
        evaluation_time=_evaluation_time_for(_LONG_OHLC),
    )
    output = TrendPullbackStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("R-01", "REGIME_INCOMPATIBLE")


def test_regime_unavailable_is_no_trade() -> None:
    context = _build_context(
        ohlc=_LONG_OHLC, regime=None, evaluation_time=_evaluation_time_for(_LONG_OHLC)
    )
    output = TrendPullbackStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("R-01", "REGIME_UNAVAILABLE")


def test_missing_ema_feature_is_no_trade() -> None:
    context = _build_context(
        ohlc=_LONG_OHLC,
        regime="bull_trend",
        evaluation_time=_evaluation_time_for(_LONG_OHLC),
        ema_status_ok=False,
    )
    output = TrendPullbackStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("C-06", "EMA_UNAVAILABLE")


def test_trend_filter_failure_is_no_trade() -> None:
    """C-02: 1h close must be on the trend side of the EMA."""
    context = _build_context(
        ohlc=_LONG_OHLC,
        regime="bull_trend",
        evaluation_time=_evaluation_time_for(_LONG_OHLC),
        ema_value=Decimal("1950"),  # 1h close (1900) is below this -> fails for long
    )
    output = TrendPullbackStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("C-02", "TREND_FILTER_FAILED")


def test_atr_below_floor_is_no_trade() -> None:
    parameters = _default_parameters()
    parameters["FP-1107"] = DecimalValue.from_str(
        "100"
    )  # atr_floor far above the fake ATR value
    context = _build_context(
        ohlc=_LONG_OHLC,
        regime="bull_trend",
        evaluation_time=_evaluation_time_for(_LONG_OHLC),
        parameters=parameters,
    )
    output = TrendPullbackStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("C-05", "ATR_BELOW_FLOOR")


def test_no_qualified_leg_is_no_trade() -> None:
    flat_ohlc = [("1900", "1901", "1899", "1900") for _ in range(9)]
    context = _build_context(
        ohlc=flat_ohlc,
        regime="bull_trend",
        evaluation_time=_evaluation_time_for(flat_ohlc),
    )
    output = TrendPullbackStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("L-01", "NO_QUALIFIED_IMPULSE_LEG")


def test_awaiting_trigger_before_expiry_is_no_trade() -> None:
    # One extra candle after the deepest pullback that does *not* trigger
    # (stays below both reference highs).
    ohlc = [*_LONG_OHLC[:7], ("1898", "1899", "1896", "1897")]
    context = _build_context(
        ohlc=ohlc, regime="bull_trend", evaluation_time=_evaluation_time_for(ohlc)
    )
    output = TrendPullbackStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("C-04", "AWAITING_TRIGGER")


def test_trigger_expired_after_trigger_expiry_candles_elapse() -> None:
    # 7 non-triggering candles after the deepest pullback (idx6, itself
    # 2 candles after B/idx4) means B is 9 candles stale by the last
    # close — right at default `leg_lookback` (9)'s own edge, which
    # would independently exclude B as a candidate end before I-05 is
    # ever reached. Widen just this test's `leg_lookback` so the only
    # thing under test — trigger expiry — is what actually fires.
    non_triggering_tail = [("1898", "1899", "1896", "1897")] * 7
    ohlc = [*_LONG_OHLC[:7], *non_triggering_tail]
    parameters = _default_parameters()
    parameters["FP-1102"] = DecimalValue.from_str("20")  # leg_lookback
    context = _build_context(
        ohlc=ohlc,
        regime="bull_trend",
        evaluation_time=_evaluation_time_for(ohlc),
        parameters=parameters,
    )
    output = TrendPullbackStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("I-05", "TRIGGER_EXPIRED")


def test_invalidated_when_depth_exceeds_inval_ratio() -> None:
    deep_pullback_ohlc = [*_LONG_OHLC[:5], ("1905", "1906", "1881", "1882")]
    context = _build_context(
        ohlc=deep_pullback_ohlc,
        regime="bull_trend",
        evaluation_time=_evaluation_time_for(deep_pullback_ohlc),
    )
    output = TrendPullbackStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("I-01", "INVALIDATED_DEPTH_EXCEEDED")


def test_price_breaking_below_leg_origin_is_invalidated_via_depth_check() -> None:
    """I-02 ("close < A.low") is provably unreachable independent of I-01
    under this module's `L_pb` definition (see `strategy.py`'s I-02
    comment: close <= low <= L_pb, so breaking the leg origin always
    drives depth_ratio past 1.0 first). This proves the *outcome*
    (invalidated, never a trade) still holds — via I-01, not I-02."""
    broke_origin_ohlc = [*_LONG_OHLC[:5], ("1905", "1906", "1870", "1875")]
    context = _build_context(
        ohlc=broke_origin_ohlc,
        regime="bull_trend",
        evaluation_time=_evaluation_time_for(broke_origin_ohlc),
    )
    output = TrendPullbackStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("I-01", "INVALIDATED_DEPTH_EXCEEDED")


def test_pullback_too_shallow_is_no_trade() -> None:
    shallow_ohlc = [*_LONG_OHLC[:5], ("1905", "1906", "1903", "1904")]
    context = _build_context(
        ohlc=shallow_ohlc,
        regime="bull_trend",
        evaluation_time=_evaluation_time_for(shallow_ohlc),
    )
    output = TrendPullbackStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("C-03", "PULLBACK_TOO_SHALLOW")


def test_evaluate_is_deterministically_replayable() -> None:
    context = _build_context(
        ohlc=_LONG_OHLC,
        regime="bull_trend",
        evaluation_time=_evaluation_time_for(_LONG_OHLC),
    )
    first = TrendPullbackStrategy().evaluate(context)
    second = TrendPullbackStrategy().evaluate(context)
    assert first == second
