"""`OpeningDriveStrategy.evaluate()` integration tests (Milestone 8):
long setup, short setup, regime gating (unavailable/incompatible/
mismatched-direction), ATR floor, window-not-formed, expiry, and
deterministic replay. Pure — no database required (a fake `MarketView`/
`FeatureView` pair stands in for the real ones, exactly as
`strategies.trend_pullback`/`strategies.failed_breakout`'s own tests
do).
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
from aurum_core.strategies.opening_drive import OpeningDriveStrategy
from aurum_core.strategies.opening_drive.parameters import PARAMETER_SPECS
from support.trend_pullback_fixtures import (
    FakeFeatureView,
    FakeMarketView,
    build_candle_series,
    fake_ok_feature,
)

_STEP = timedelta(minutes=5)
_LONDON_OPEN = datetime(2026, 1, 5, 8, 0, tzinfo=UTC)
_INSTRUMENT = "XAU/USD"

# Identical construction to test_strategies_opening_drive_rules.py's own
# fixtures: a 3-candle opening window followed by an in-range candle and
# a trigger candle.
_LONG_OHLC: list[tuple[str, str, str, str]] = [
    ("1900", "1902", "1899", "1901"),  # idx0 (window start, open=1900)
    ("1901", "1903", "1900", "1902"),  # idx1
    (
        "1902",
        "1904",
        "1901",
        "1903",
    ),  # idx2 (window end, close=1903; OR.high=1904, OR.low=1899)
    ("1902", "1903", "1900", "1902"),  # idx3 (inside range, awaiting)
    ("1903", "1906", "1902", "1905"),  # idx4 (trigger, close=1905 > 1904)
]

_SHORT_OHLC: list[tuple[str, str, str, str]] = [
    ("1903", "1904", "1902", "1902"),  # idx0 (window start, open=1903)
    ("1902", "1903", "1900", "1901"),  # idx1
    (
        "1901",
        "1902",
        "1898",
        "1899",
    ),  # idx2 (window end, close=1899; OR.high=1904, OR.low=1898)
    ("1899", "1901", "1898", "1900"),  # idx3 (inside range, awaiting)
    ("1900", "1901", "1896", "1897"),  # idx4 (trigger, close=1897 < 1898)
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
        "FP-1301": "3",  # opening_window_candles
        "FP-1302": "0.15",  # min_drive_atr
        "FP-1303": "6",  # trigger_window
        "FP-1304": "0",  # atr_floor
        "FP-1305": "0",  # entry_buffer_atr
        "FP-1306": "0",  # stop_buffer_atr
        "FP-1307": "1.5",  # target_r
        "FP-1308": "1.5",  # min_rr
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
    start: datetime = _LONDON_OPEN,
) -> StrategyContext:
    five_minute = build_candle_series(
        ohlc,
        instrument=_INSTRUMENT,
        timeframe="5m",
        start=start,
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


def _evaluation_time_for(
    ohlc: list[tuple[str, str, str, str]], *, start: datetime = _LONDON_OPEN
) -> datetime:
    return start + _STEP * len(ohlc)


def test_long_setup_produces_a_setup_candidate() -> None:
    context = _build_context(
        ohlc=_LONG_OHLC,
        regime="bull_trend",
        evaluation_time=_evaluation_time_for(_LONG_OHLC),
    )
    output = OpeningDriveStrategy().evaluate(context)
    assert isinstance(output, SetupCandidate)
    assert output.direction == "long"
    assert (
        output.stop_price.to_decimal()
        < output.entry_price.to_decimal()
        < output.target_price.to_decimal()
    )
    assert output.source_candle_ids == ("c5-0", "c5-2", "c5-4")


def test_short_setup_produces_a_setup_candidate() -> None:
    context = _build_context(
        ohlc=_SHORT_OHLC,
        regime="bear_trend",
        evaluation_time=_evaluation_time_for(_SHORT_OHLC),
    )
    output = OpeningDriveStrategy().evaluate(context)
    assert isinstance(output, SetupCandidate)
    assert output.direction == "short"
    assert (
        output.target_price.to_decimal()
        < output.entry_price.to_decimal()
        < output.stop_price.to_decimal()
    )


def test_regime_unavailable_is_no_trade() -> None:
    context = _build_context(
        ohlc=_LONG_OHLC, regime=None, evaluation_time=_evaluation_time_for(_LONG_OHLC)
    )
    output = OpeningDriveStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("R-01", "REGIME_UNAVAILABLE")


def test_regime_incompatible_is_no_trade() -> None:
    context = _build_context(
        ohlc=_LONG_OHLC,
        regime="balanced_range",
        evaluation_time=_evaluation_time_for(_LONG_OHLC),
    )
    output = OpeningDriveStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("R-01", "REGIME_INCOMPATIBLE")


def test_drive_direction_mismatched_with_regime_is_no_trade() -> None:
    # An upward drive (_LONG_OHLC) evaluated under a bear_trend regime:
    # C-03 rejects it rather than silently reinterpreting the direction.
    context = _build_context(
        ohlc=_LONG_OHLC,
        regime="bear_trend",
        evaluation_time=_evaluation_time_for(_LONG_OHLC),
    )
    output = OpeningDriveStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("C-03", "DRIVE_REGIME_MISMATCH")


def test_missing_atr_feature_is_no_trade() -> None:
    context = _build_context(
        ohlc=_LONG_OHLC,
        regime="bull_trend",
        evaluation_time=_evaluation_time_for(_LONG_OHLC),
        atr_value=None,
    )
    output = OpeningDriveStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("C-06", "ATR_UNAVAILABLE")


def test_atr_below_floor_is_no_trade() -> None:
    parameters = _default_parameters()
    parameters["FP-1304"] = DecimalValue.from_str("100")  # atr_floor far above ATR(5)
    context = _build_context(
        ohlc=_LONG_OHLC,
        regime="bull_trend",
        evaluation_time=_evaluation_time_for(_LONG_OHLC),
        parameters=parameters,
    )
    output = OpeningDriveStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("C-05", "ATR_BELOW_FLOOR")


def test_window_not_formed_is_no_trade() -> None:
    ohlc = _LONG_OHLC[:2]  # only 2 of 3 opening_window_candles
    context = _build_context(
        ohlc=ohlc, regime="bull_trend", evaluation_time=_evaluation_time_for(ohlc)
    )
    output = OpeningDriveStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("C-02", "OPENING_WINDOW_NOT_FORMED")


def test_drive_too_shallow_is_no_trade() -> None:
    flat_ohlc = [("1900", "1901", "1899", "1900") for _ in range(3)]
    context = _build_context(
        ohlc=flat_ohlc,
        regime="bull_trend",
        evaluation_time=_evaluation_time_for(flat_ohlc),
    )
    output = OpeningDriveStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("C-03", "DRIVE_TOO_SHALLOW")


def test_awaiting_trigger_before_expiry_is_no_trade() -> None:
    ohlc = _LONG_OHLC[:4]  # through idx3, no trigger yet
    context = _build_context(
        ohlc=ohlc, regime="bull_trend", evaluation_time=_evaluation_time_for(ohlc)
    )
    output = OpeningDriveStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("C-04", "AWAITING_TRIGGER")


def test_trigger_expired_after_trigger_window_candles_elapse() -> None:
    parameters = _default_parameters()
    parameters["FP-1303"] = DecimalValue.from_str("1")  # trigger_window
    ohlc = [
        *_LONG_OHLC[:3],
        ("1902", "1903", "1900", "1902"),
        ("1902", "1903", "1900", "1902"),
    ]
    context = _build_context(
        ohlc=ohlc,
        regime="bull_trend",
        evaluation_time=_evaluation_time_for(ohlc),
        parameters=parameters,
    )
    output = OpeningDriveStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("I-03", "TRIGGER_EXPIRED")


def test_invalidated_rebreak_is_no_trade() -> None:
    ohlc = [
        *_LONG_OHLC[:3],
        ("1902", "1903", "1897", "1898"),  # closes below OR.low (1898 < 1899)
    ]
    context = _build_context(
        ohlc=ohlc, regime="bull_trend", evaluation_time=_evaluation_time_for(ohlc)
    )
    output = OpeningDriveStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("I-01", "INVALIDATED_OPENING_RANGE_REBREAK")


def test_evaluate_is_deterministically_replayable() -> None:
    context = _build_context(
        ohlc=_LONG_OHLC,
        regime="bull_trend",
        evaluation_time=_evaluation_time_for(_LONG_OHLC),
    )
    first = OpeningDriveStrategy().evaluate(context)
    second = OpeningDriveStrategy().evaluate(context)
    assert first == second
