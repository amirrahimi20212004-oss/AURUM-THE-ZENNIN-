"""`FailedBreakoutStrategy.evaluate()` integration tests (Milestone 6):
short setup, long setup, regime gating, ATR floor, no-sweep, expiry,
and deterministic replay. Pure — no database required (a fake
`MarketView`/`FeatureView` pair stands in for the real ones, exactly as
`strategies.trend_pullback`'s own tests do).
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_contracts import (
    ClassificationRef,
    DecimalValue,
    FeatureVectorRef,
    RegimeRecord,
)

from aurum_core.strategies.failed_breakout import FailedBreakoutStrategy
from aurum_core.strategies.failed_breakout.parameters import PARAMETER_SPECS
from aurum_core.strategies.framework import NoTrade, SetupCandidate, StrategyContext
from support.trend_pullback_fixtures import (
    FakeFeatureView,
    FakeMarketView,
    build_candle_series,
    fake_ok_feature,
)

_START = datetime(2026, 1, 5, 0, 0, tzinfo=UTC)
_STEP = timedelta(minutes=5)
_INSTRUMENT = "XAU/USD"

# Identical construction and tie-break reasoning to
# test_strategies_failed_breakout_rules.py's own fixtures: idx1 is the
# only confirmed swing high/low (k=1) in each series.
_SHORT_OHLC: list[tuple[str, str, str, str]] = [
    ("1895", "1896", "1894", "1895"),  # idx0
    ("1897", "1900", "1896", "1898"),  # idx1 (R, swing high)
    ("1898", "1899", "1897", "1898"),  # idx2 (confirms idx1)
    ("1899", "1904", "1898", "1902"),  # idx3 (sweep begins, ties idx4)
    ("1902", "1904", "1900", "1901"),  # idx4 (sweep extends, X=1904, ties idx3)
    ("1901", "1902", "1898", "1899"),  # idx5 (rejection, close<=R)
    ("1899", "1903", "1902", "1900"),  # idx6 (not yet a retest, ties idx7)
    ("1900", "1903", "1899", "1899"),  # idx7 (retest, low<=R+proximity, ties idx6)
    ("1899", "1899", "1896", "1897"),  # idx8 (trigger, close<low7 and <R)
]

_LONG_OHLC: list[tuple[str, str, str, str]] = [
    ("1905", "1906", "1904", "1905"),  # idx0
    ("1903", "1904", "1900", "1902"),  # idx1 (R, swing low)
    ("1902", "1903", "1901", "1902"),  # idx2 (confirms idx1)
    ("1901", "1902", "1896", "1898"),  # idx3 (sweep begins, ties idx4)
    ("1899", "1900", "1896", "1899"),  # idx4 (sweep extends, X=1896, ties idx3)
    ("1898", "1902", "1899", "1901"),  # idx5 (rejection, close>=R)
    ("1898", "1898", "1897", "1898"),  # idx6 (not yet a retest, ties idx7)
    ("1897", "1900", "1897", "1900"),  # idx7 (retest, high>=R-proximity, ties idx6)
    ("1901", "1904", "1901", "1903"),  # idx8 (trigger, close>high7 and >R)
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
        "FP-1201": "1",  # k
        "FP-1202": "9",  # level_lookback
        "FP-1203": "0.15",  # min_sweep_atr
        "FP-1204": "1.5",  # max_sweep_atr
        "FP-1205": "6",  # sweep_timeout
        "FP-1206": "12",  # retest_window
        "FP-1207": "0.20",  # retest_proximity_atr
        "FP-1208": "0",  # atr_floor
        "FP-1209": "0",  # entry_buffer_atr
        "FP-1210": "0",  # stop_buffer_atr
        "FP-1211": "1.5",  # target_r
        "FP-1212": "1.5",  # min_rr
        "FP-1213": "6",  # trigger_expiry
        "FP-1214": "2",  # max_attempts_per_level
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
    atr_value: Decimal | None = Decimal("5"),
    parameters: dict[str, DecimalValue] | None = None,
) -> StrategyContext:
    five_minute = build_candle_series(
        ohlc,
        instrument=_INSTRUMENT,
        timeframe="5m",
        start=_START,
        step=_STEP,
        id_prefix="c5",
    )
    market_view = FakeMarketView(
        evaluation_time=evaluation_time, series={"5m": five_minute}
    )
    values = {}
    if atr_value is not None:
        values[("atr", "v1")] = fake_ok_feature(
            feature_id="atr",
            version="v1",
            value=atr_value,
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


def test_short_setup_produces_a_setup_candidate() -> None:
    context = _build_context(
        ohlc=_SHORT_OHLC,
        regime="balanced_range",
        evaluation_time=_evaluation_time_for(_SHORT_OHLC),
    )
    output = FailedBreakoutStrategy().evaluate(context)
    assert isinstance(output, SetupCandidate)
    assert output.direction == "short"
    assert (
        output.target_price.to_decimal()
        < output.entry_price.to_decimal()
        < output.stop_price.to_decimal()
    )
    assert output.source_candle_ids[2] == "c5-5"  # rejection candle
    assert output.source_candle_ids[3] == "c5-7"  # retest candle
    assert output.source_candle_ids[4] == "c5-8"  # trigger candle


def test_long_setup_produces_a_setup_candidate() -> None:
    context = _build_context(
        ohlc=_LONG_OHLC,
        regime="compression",
        evaluation_time=_evaluation_time_for(_LONG_OHLC),
    )
    output = FailedBreakoutStrategy().evaluate(context)
    assert isinstance(output, SetupCandidate)
    assert output.direction == "long"
    assert (
        output.stop_price.to_decimal()
        < output.entry_price.to_decimal()
        < output.target_price.to_decimal()
    )


def test_regime_incompatible_is_no_trade() -> None:
    context = _build_context(
        ohlc=_SHORT_OHLC,
        regime="bull_trend",
        evaluation_time=_evaluation_time_for(_SHORT_OHLC),
    )
    output = FailedBreakoutStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("R-01", "REGIME_INCOMPATIBLE")


def test_regime_unavailable_is_no_trade() -> None:
    context = _build_context(
        ohlc=_SHORT_OHLC, regime=None, evaluation_time=_evaluation_time_for(_SHORT_OHLC)
    )
    output = FailedBreakoutStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("R-01", "REGIME_UNAVAILABLE")


def test_missing_atr_feature_is_no_trade() -> None:
    context = _build_context(
        ohlc=_SHORT_OHLC,
        regime="balanced_range",
        evaluation_time=_evaluation_time_for(_SHORT_OHLC),
        atr_value=None,
    )
    output = FailedBreakoutStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("C-06", "ATR_UNAVAILABLE")


def test_atr_below_floor_is_no_trade() -> None:
    parameters = _default_parameters()
    parameters["FP-1208"] = DecimalValue.from_str("100")  # atr_floor far above ATR(5)
    context = _build_context(
        ohlc=_SHORT_OHLC,
        regime="balanced_range",
        evaluation_time=_evaluation_time_for(_SHORT_OHLC),
        parameters=parameters,
    )
    output = FailedBreakoutStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("C-05", "ATR_BELOW_FLOOR")


def test_no_sweep_is_no_trade() -> None:
    flat_ohlc = [("1900", "1901", "1899", "1900") for _ in range(9)]
    context = _build_context(
        ohlc=flat_ohlc,
        regime="balanced_range",
        evaluation_time=_evaluation_time_for(flat_ohlc),
    )
    output = FailedBreakoutStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("C-02", "NO_ELIGIBLE_REFERENCE_LEVEL")


def test_awaiting_trigger_before_expiry_is_no_trade() -> None:
    ohlc = [*_SHORT_OHLC[:8], ("1899", "1900", "1898", "1899.5")]
    context = _build_context(
        ohlc=ohlc, regime="balanced_range", evaluation_time=_evaluation_time_for(ohlc)
    )
    output = FailedBreakoutStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("C-04", "AWAITING_TRIGGER")


def test_trigger_expired_after_trigger_expiry_candles_elapse() -> None:
    non_triggering_tail = [("1899", "1900", "1898", "1899.5")] * 7
    ohlc = [*_SHORT_OHLC[:8], *non_triggering_tail]
    parameters = _default_parameters()
    parameters["FP-1202"] = DecimalValue.from_str("20")  # level_lookback headroom
    context = _build_context(
        ohlc=ohlc,
        regime="balanced_range",
        evaluation_time=_evaluation_time_for(ohlc),
        parameters=parameters,
    )
    output = FailedBreakoutStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("I-05", "TRIGGER_EXPIRED")


def test_evaluate_is_deterministically_replayable() -> None:
    context = _build_context(
        ohlc=_SHORT_OHLC,
        regime="balanced_range",
        evaluation_time=_evaluation_time_for(_SHORT_OHLC),
    )
    first = FailedBreakoutStrategy().evaluate(context)
    second = FailedBreakoutStrategy().evaluate(context)
    assert first == second
