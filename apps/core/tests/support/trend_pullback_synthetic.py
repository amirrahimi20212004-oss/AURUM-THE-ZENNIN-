"""Parameterised, deterministic Trend Pullback scenario builder.

A thin layer over `support.trend_pullback_fixtures` — which already
supplies `FakeMarketView`/`FakeFeatureView`/`build_candle_series` — adding
the one thing invariant testing needs and that file does not provide: a
single entry point that turns explicit knobs (parameters, ATR, EMA,
candle series) into a `StrategyContext` and runs the real strategy.

Deliberately *not* a second copy of the view fakes. The scenario itself
is the one already proven to emit a `SetupCandidate` in
`test_intelligence_regime_strategy_integration.py`, so invariants
measured here characterise the same code path that file exercises.

Deterministic: fixed prices, fixed timestamps, no randomness, no clock
read, no database, no corpus. Every knob has an explicit default so a
test varies exactly one thing at a time.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_contracts import (
    ClassificationRef,
    DecimalValue,
    FeatureVectorRef,
    RegimeRecord,
)

from aurum_core.intelligence.engine import (
    CURRENT_FEATURE_VERSIONS,
    FEATURE_VECTOR_SCHEMA_VERSION,
)
from aurum_core.intelligence.regime import (
    CURRENT_REGIME_CONFIG_VERSION,
    CURRENT_REGIME_ENGINE_VERSION,
    CURRENT_TAXONOMY_VERSION,
)
from aurum_core.strategies.framework import NoTrade, SetupCandidate, StrategyContext
from aurum_core.strategies.trend_pullback import TrendPullbackStrategy
from aurum_core.strategies.trend_pullback import parameters as p
from support.trend_pullback_fixtures import (
    FakeFeatureView,
    FakeMarketView,
    build_candle_series,
    fake_ok_feature,
)

INSTRUMENT = "XAU/USD"
STEP = timedelta(minutes=5)
ATR_LEAD_IN = 14
T0 = datetime(2026, 1, 5, 0, 0, tzinfo=UTC)

DEFAULT_ATR = Decimal("11")
DEFAULT_EMA = Decimal("1850")

# The canonical long scenario. Index 4 ("1899","1910","1898","1905")
# carries the impulse high; index 6 is the deepest pullback candle
# (low 1895, high 1903); index 8 triggers on its close. Note entry
# derives from `max(deepest_pullback_high, previous_candle_high)` =
# max(1903, 1900) = 1903 — NOT the triggering candle's own high (1906).
# See test_b4_entry_tracks_the_c04_reference_level.
LONG_OHLC: list[tuple[str, str, str, str]] = [
    ("1885", "1886", "1884", "1885"),
    ("1883", "1884", "1880", "1882"),
    ("1882", "1895", "1881", "1894"),
    ("1894", "1900", "1893", "1899"),
    ("1899", "1910", "1898", "1905"),
    ("1905", "1908", "1900", "1903"),
    ("1902", "1903", "1895", "1898"),
    ("1898", "1900", "1897", "1899"),
    ("1899", "1906", "1899", "1905"),
]

# Parameter values the emitting scenario is calibrated for. Buffers are
# zero so `entry == reference_level` and `stop == deepest_price` exactly,
# which lets a test attribute any movement to the knob it varied.
_BASE_PARAMETERS: dict[str, str] = {
    p.K_ID: "1",
    p.LEG_LOOKBACK_ID: "9",
    p.LEG_MIN_ATR_ID: "0.5",
    p.R_MIN_ID: "0.3",
    p.R_MAX_ID: "0.7",
    p.INVAL_RATIO_ID: "0.9",
    p.ATR_FLOOR_ID: "0",
    p.ENTRY_BUFFER_ATR_ID: "0",
    p.STOP_BUFFER_ATR_ID: "0",
    p.TARGET_R_ID: "2.0",
    p.MIN_RR_ID: "1.5",
    p.TRIGGER_EXPIRY_ID: "6",
}


def parameters(**overrides: str) -> dict[str, DecimalValue]:
    """Full parameter mapping with named-constant keys. Asserts the set
    matches `PARAMETER_SPECS` so a new FP-xx cannot be silently missed."""
    values = dict(_BASE_PARAMETERS)
    values.update(overrides)
    declared = {spec.parameter_id for spec in p.PARAMETER_SPECS}
    assert set(values) == declared, (
        f"parameter set drift: {set(values) ^ declared}. Update "
        f"_BASE_PARAMETERS in support/trend_pullback_synthetic.py."
    )
    return {k: DecimalValue.from_str(v) for k, v in values.items()}


def regime_record(evaluation_time: datetime) -> RegimeRecord:
    """A `bull_trend` record supplied as an input. Engine-produced
    records are covered by `test_intelligence_regime_strategy_
    integration.py`; this builder is about the strategy's own gates."""
    return RegimeRecord(
        regime="bull_trend",
        taxonomy_version=CURRENT_TAXONOMY_VERSION,
        engine_version=CURRENT_REGIME_ENGINE_VERSION,
        config_version=CURRENT_REGIME_CONFIG_VERSION,
        feature_vector_schema_version=FEATURE_VECTOR_SCHEMA_VERSION,
        evaluation_time=evaluation_time,
        feature_vector_ref=FeatureVectorRef("fv-ref-synthetic"),
        condition_trace=("RP-08", "TREND_STRENGTH_ABOVE_THRESHOLD"),
        scores=(),
        previous_regime=None,
        dwell_count=1,
        from_regime=None,
        classification_ref=ClassificationRef("regime-ref-synthetic"),
    )


def synthetic_context(
    *,
    ohlc: list[tuple[str, str, str, str]] | None = None,
    atr: Decimal = DEFAULT_ATR,
    ema: Decimal = DEFAULT_EMA,
    **parameter_overrides: str,
) -> StrategyContext:
    """One `StrategyContext` from explicit knobs. Every argument has a
    default so a caller varies exactly one dimension."""
    series = list(LONG_OHLC if ohlc is None else ohlc)
    evaluation_time = T0 + STEP * len(series)
    lead_in = [series[0]] * ATR_LEAD_IN
    five_minute = build_candle_series(
        [*lead_in, *series],
        instrument=INSTRUMENT,
        timeframe="5m",
        start=T0 - STEP * ATR_LEAD_IN,
        step=STEP,
        id_prefix="c5",
    )
    hourly = build_candle_series(
        [("1880", "1905", "1875", "1900")],
        instrument=INSTRUMENT,
        timeframe="1h",
        start=evaluation_time - timedelta(hours=1),
        step=timedelta(hours=1),
        id_prefix="c1h",
    )
    atr_version = CURRENT_FEATURE_VERSIONS["atr"]
    ema_version = CURRENT_FEATURE_VERSIONS["ema_close_1h"]
    return StrategyContext(
        instrument=INSTRUMENT,
        evaluation_time=evaluation_time,
        market_view=FakeMarketView(
            evaluation_time=evaluation_time,
            series={"5m": five_minute, "1h": hourly},
        ),
        feature_view=FakeFeatureView(
            evaluation_time=evaluation_time,
            values={
                ("atr", atr_version): fake_ok_feature(
                    feature_id="atr",
                    version=atr_version,
                    value=atr,
                    evaluation_time=evaluation_time,
                ),
                ("ema_close_1h", ema_version): fake_ok_feature(
                    feature_id="ema_close_1h",
                    version=ema_version,
                    value=ema,
                    evaluation_time=evaluation_time,
                ),
            },
        ),
        regime_record=regime_record(evaluation_time),
        config_version="synthetic-invariants-v1",
        parameters=parameters(**parameter_overrides),
    )


def emit(**kwargs: object) -> SetupCandidate | NoTrade:
    """Run the real `TrendPullbackStrategy` over a synthetic context."""
    return TrendPullbackStrategy().evaluate(synthetic_context(**kwargs))  # type: ignore[arg-type]


def emit_candidate(**kwargs: object) -> SetupCandidate:
    """`emit()` asserting a candidate was produced — for invariants that
    are only meaningful over emitted candidates."""
    output = emit(**kwargs)
    assert isinstance(output, SetupCandidate), (
        f"synthetic scenario failed to emit with {kwargs!r}: {output!r}. "
        f"The invariant under test cannot be evaluated."
    )
    return output
