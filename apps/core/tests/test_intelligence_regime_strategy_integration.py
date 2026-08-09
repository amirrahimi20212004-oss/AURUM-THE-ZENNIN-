"""Regression tests (Milestone 9): the three real strategies
(`TrendPullbackStrategy`, `FailedBreakoutStrategy`, `OpeningDriveStrategy`)
correctly interact with the **activated** `RegimeEngine` — a real
`RegimeRecord`, produced by `RegimeEngine.classify()` from a real
`FeatureVector` (not a hand-labelled fake), correctly lets each strategy
proceed past its own R-01 regime-compatibility check when the
classification matches, and correctly rejects it when it does not.

This is the proof the pre-Milestone-9 stub could never offer: every
prior strategy test file's own `_regime_record()` helper *fabricates* a
`RegimeRecord` directly, which only proves a strategy trusts whatever
regime it is handed — it says nothing about whether the engine that is
supposed to produce that record ever could. This file closes that gap by
running the real classifier first.

Pure — no database required (a fake `MarketView`/`FeatureView` pair
stands in for the real ones downstream of the regime record, exactly as
every other strategy test file already does; only the `RegimeRecord`
itself is genuinely engine-produced here).
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_contracts import (
    CandleId,
    DecimalValue,
    FeatureId,
    FeatureValueEntry,
    FeatureVector,
    RegimeRecord,
)

from aurum_core.intelligence.engine import CURRENT_FEATURE_VERSIONS
from aurum_core.intelligence.regime import RegimeEngine
from aurum_core.strategies.failed_breakout import FailedBreakoutStrategy
from aurum_core.strategies.failed_breakout.parameters import (
    PARAMETER_SPECS as FB_PARAMETER_SPECS,
)
from aurum_core.strategies.framework import NoTrade, SetupCandidate, StrategyContext
from aurum_core.strategies.opening_drive import OpeningDriveStrategy
from aurum_core.strategies.opening_drive.parameters import (
    PARAMETER_SPECS as OD_PARAMETER_SPECS,
)
from aurum_core.strategies.trend_pullback import TrendPullbackStrategy
from aurum_core.strategies.trend_pullback.parameters import (
    PARAMETER_SPECS as TP_PARAMETER_SPECS,
)
from support.trend_pullback_fixtures import (
    FakeFeatureView,
    FakeMarketView,
    build_candle_series,
    fake_ok_feature,
)

_STEP = timedelta(minutes=5)
_INSTRUMENT = "XAU/USD"


def _feature_entry(feature_id: str, value: str) -> FeatureValueEntry:
    return FeatureValueEntry(
        feature_id=FeatureId(feature_id),
        # Read the real version rather than pinning a literal: a feature
        # version bump otherwise desynchronises silently, surfacing as
        # INSUFFICIENT_DATA/uncertain far from its actual cause.
        definition_version=CURRENT_FEATURE_VERSIONS.get(feature_id, "v1"),
        value=DecimalValue.from_str(value),
        status="OK",
    )


def _real_regime_record(
    *,
    close_price: str,
    ema_close_1h: str,
    true_range: str = "5",
    rolling_range: str = "20",
    atr: str = "5",
    evaluation_time: datetime,
) -> RegimeRecord:
    """Produces a genuine `RegimeRecord` via the real, activated
    `RegimeEngine.classify()` — the only difference from every other
    strategy test file's fake `_regime_record()` helper (DOC-10 §5)."""
    vector = FeatureVector(
        instrument=_INSTRUMENT,
        evaluation_time=evaluation_time,
        vector_schema_version="fv-v3",
        entries=(
            _feature_entry("close_price", close_price),
            _feature_entry("atr", atr),
            _feature_entry("true_range", true_range),
            _feature_entry("rolling_range", rolling_range),
            _feature_entry("ema_close_1h", ema_close_1h),
            _feature_entry("rolling_data_availability", "1.0"),
        ),
        source_candle_ids=(CandleId("c0"),),
        dataset_versions="test",
    )
    return RegimeEngine().classify(feature_vector=vector, previous_regime_record=None)


# --- Trend Pullback: needs bull_trend/bear_trend -----------------------------

_TP_ATR_LEAD_IN = 14
_TP_LONG_OHLC: list[tuple[str, str, str, str]] = [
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


def _tp_default_parameters() -> dict[str, DecimalValue]:
    overrides = {
        "FP-1101": "1",
        "FP-1102": "9",
        "FP-1103": "0.5",
        "FP-1104": "0.3",
        "FP-1105": "0.7",
        "FP-1106": "0.9",
        "FP-1107": "0",
        "FP-1108": "0",
        "FP-1109": "0",
        "FP-1110": "2.0",
        "FP-1111": "1.5",
        "FP-1112": "6",
    }
    assert set(overrides) == {spec.parameter_id for spec in TP_PARAMETER_SPECS}
    return {k: DecimalValue.from_str(v) for k, v in overrides.items()}


def test_trend_pullback_triggers_under_a_real_bull_trend_classification() -> None:
    evaluation_time = datetime(2026, 1, 5, 0, 0, tzinfo=UTC) + _STEP * len(
        _TP_LONG_OHLC
    )
    regime_record = _real_regime_record(
        close_price="1920", ema_close_1h="1900", evaluation_time=evaluation_time
    )
    assert regime_record.regime == "bull_trend"  # sanity: the engine really said this

    lead_in = [_TP_LONG_OHLC[0]] * _TP_ATR_LEAD_IN
    five_minute = build_candle_series(
        [*lead_in, *_TP_LONG_OHLC],
        instrument=_INSTRUMENT,
        timeframe="5m",
        start=datetime(2026, 1, 5, 0, 0, tzinfo=UTC) - _STEP * _TP_ATR_LEAD_IN,
        step=_STEP,
        id_prefix="c5",
    )
    hourly = build_candle_series(
        [("1880", "1905", "1875", "1900")],
        instrument=_INSTRUMENT,
        timeframe="1h",
        start=evaluation_time - timedelta(hours=1),
        step=timedelta(hours=1),
        id_prefix="c1h",
    )
    market_view = FakeMarketView(
        evaluation_time=evaluation_time, series={"5m": five_minute, "1h": hourly}
    )
    feature_view = FakeFeatureView(
        evaluation_time=evaluation_time,
        values={
            ("atr", "v1"): fake_ok_feature(
                feature_id="atr",
                version="v1",
                value=Decimal("11"),
                evaluation_time=evaluation_time,
            ),
            ("ema_close_1h", "v2"): fake_ok_feature(
                feature_id="ema_close_1h",
                version="v2",
                value=Decimal("1850"),
                evaluation_time=evaluation_time,
            ),
        },
    )
    context = StrategyContext(
        instrument=_INSTRUMENT,
        evaluation_time=evaluation_time,
        market_view=market_view,
        feature_view=feature_view,
        regime_record=regime_record,
        config_version="test-config-v1",
        parameters=_tp_default_parameters(),
    )
    output = TrendPullbackStrategy().evaluate(context)
    assert isinstance(output, SetupCandidate)
    assert output.direction == "long"
    assert output.regime_record_ref == regime_record.classification_ref


def test_trend_pullback_rejects_a_real_balanced_range_classification() -> None:
    evaluation_time = datetime(2026, 1, 5, 0, 0, tzinfo=UTC) + _STEP * len(
        _TP_LONG_OHLC
    )
    regime_record = _real_regime_record(
        close_price="1900.5",
        ema_close_1h="1900",
        true_range="4",
        rolling_range="20",
        evaluation_time=evaluation_time,
    )
    assert regime_record.regime == "balanced_range"

    lead_in = [_TP_LONG_OHLC[0]] * _TP_ATR_LEAD_IN
    five_minute = build_candle_series(
        [*lead_in, *_TP_LONG_OHLC],
        instrument=_INSTRUMENT,
        timeframe="5m",
        start=datetime(2026, 1, 5, 0, 0, tzinfo=UTC) - _STEP * _TP_ATR_LEAD_IN,
        step=_STEP,
        id_prefix="c5",
    )
    market_view = FakeMarketView(
        evaluation_time=evaluation_time, series={"5m": five_minute}
    )
    feature_view = FakeFeatureView(evaluation_time=evaluation_time, values={})
    context = StrategyContext(
        instrument=_INSTRUMENT,
        evaluation_time=evaluation_time,
        market_view=market_view,
        feature_view=feature_view,
        regime_record=regime_record,
        config_version="test-config-v1",
        parameters=_tp_default_parameters(),
    )
    output = TrendPullbackStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("R-01", "REGIME_INCOMPATIBLE")


# --- Failed Breakout: needs balanced_range/compression -----------------------

_FB_SHORT_OHLC: list[tuple[str, str, str, str]] = [
    ("1895", "1896", "1894", "1895"),
    ("1897", "1900", "1896", "1898"),
    ("1898", "1899", "1897", "1898"),
    ("1899", "1904", "1898", "1902"),
    ("1902", "1904", "1900", "1901"),
    ("1901", "1902", "1898", "1899"),
    ("1899", "1903", "1902", "1900"),
    ("1900", "1903", "1899", "1899"),
    ("1899", "1899", "1896", "1897"),
]


def _fb_default_parameters() -> dict[str, DecimalValue]:
    overrides = {
        "FP-1201": "1",
        "FP-1202": "9",
        "FP-1203": "0.15",
        "FP-1204": "1.5",
        "FP-1205": "6",
        "FP-1206": "12",
        "FP-1207": "0.20",
        "FP-1208": "0",
        "FP-1209": "0",
        "FP-1210": "0",
        "FP-1211": "1.5",
        "FP-1212": "1.5",
        "FP-1213": "6",
        "FP-1214": "2",
    }
    assert set(overrides) == {spec.parameter_id for spec in FB_PARAMETER_SPECS}
    return {k: DecimalValue.from_str(v) for k, v in overrides.items()}


def test_failed_breakout_triggers_under_a_real_balanced_range_classification() -> None:
    start = datetime(2026, 1, 5, 0, 0, tzinfo=UTC)
    evaluation_time = start + _STEP * len(_FB_SHORT_OHLC)
    regime_record = _real_regime_record(
        close_price="1900.5",
        ema_close_1h="1900",
        true_range="4",
        rolling_range="20",
        evaluation_time=evaluation_time,
    )
    assert regime_record.regime == "balanced_range"

    five_minute = build_candle_series(
        _FB_SHORT_OHLC,
        instrument=_INSTRUMENT,
        timeframe="5m",
        start=start,
        step=_STEP,
        id_prefix="c5",
    )
    market_view = FakeMarketView(
        evaluation_time=evaluation_time, series={"5m": five_minute}
    )
    feature_view = FakeFeatureView(
        evaluation_time=evaluation_time,
        values={
            ("atr", "v1"): fake_ok_feature(
                feature_id="atr",
                version="v1",
                value=Decimal("5"),
                evaluation_time=evaluation_time,
            ),
        },
    )
    context = StrategyContext(
        instrument=_INSTRUMENT,
        evaluation_time=evaluation_time,
        market_view=market_view,
        feature_view=feature_view,
        regime_record=regime_record,
        config_version="test-config-v1",
        parameters=_fb_default_parameters(),
    )
    output = FailedBreakoutStrategy().evaluate(context)
    assert isinstance(output, SetupCandidate)
    assert output.direction == "short"
    assert output.regime_record_ref == regime_record.classification_ref


def test_failed_breakout_rejects_a_real_bull_trend_classification() -> None:
    start = datetime(2026, 1, 5, 0, 0, tzinfo=UTC)
    evaluation_time = start + _STEP * len(_FB_SHORT_OHLC)
    regime_record = _real_regime_record(
        close_price="1920", ema_close_1h="1900", evaluation_time=evaluation_time
    )
    assert regime_record.regime == "bull_trend"

    five_minute = build_candle_series(
        _FB_SHORT_OHLC,
        instrument=_INSTRUMENT,
        timeframe="5m",
        start=start,
        step=_STEP,
        id_prefix="c5",
    )
    market_view = FakeMarketView(
        evaluation_time=evaluation_time, series={"5m": five_minute}
    )
    feature_view = FakeFeatureView(evaluation_time=evaluation_time, values={})
    context = StrategyContext(
        instrument=_INSTRUMENT,
        evaluation_time=evaluation_time,
        market_view=market_view,
        feature_view=feature_view,
        regime_record=regime_record,
        config_version="test-config-v1",
        parameters=_fb_default_parameters(),
    )
    output = FailedBreakoutStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("R-01", "REGIME_INCOMPATIBLE")


# --- Opening Drive: needs bull_trend/bear_trend (shares TP's slice) ----------

_OD_LONDON_OPEN = datetime(2026, 1, 5, 8, 0, tzinfo=UTC)
_OD_LONG_OHLC: list[tuple[str, str, str, str]] = [
    ("1900", "1902", "1899", "1901"),
    ("1901", "1903", "1900", "1902"),
    ("1902", "1904", "1901", "1903"),
    ("1902", "1903", "1900", "1902"),
    ("1903", "1906", "1902", "1905"),
]


def _od_default_parameters() -> dict[str, DecimalValue]:
    overrides = {
        "FP-1301": "3",
        "FP-1302": "0.15",
        "FP-1303": "6",
        "FP-1304": "0",
        "FP-1305": "0",
        "FP-1306": "0",
        "FP-1307": "1.5",
        "FP-1308": "1.5",
    }
    assert set(overrides) == {spec.parameter_id for spec in OD_PARAMETER_SPECS}
    return {k: DecimalValue.from_str(v) for k, v in overrides.items()}


def test_opening_drive_triggers_under_a_real_bull_trend_classification() -> None:
    evaluation_time = _OD_LONDON_OPEN + _STEP * len(_OD_LONG_OHLC)
    regime_record = _real_regime_record(
        close_price="1920", ema_close_1h="1900", evaluation_time=evaluation_time
    )
    assert regime_record.regime == "bull_trend"

    five_minute = build_candle_series(
        _OD_LONG_OHLC,
        instrument=_INSTRUMENT,
        timeframe="5m",
        start=_OD_LONDON_OPEN,
        step=_STEP,
        id_prefix="c5",
    )
    market_view = FakeMarketView(
        evaluation_time=evaluation_time, series={"5m": five_minute}
    )
    feature_view = FakeFeatureView(
        evaluation_time=evaluation_time,
        values={
            ("atr", "v1"): fake_ok_feature(
                feature_id="atr",
                version="v1",
                value=Decimal("5"),
                evaluation_time=evaluation_time,
            ),
        },
    )
    context = StrategyContext(
        instrument=_INSTRUMENT,
        evaluation_time=evaluation_time,
        market_view=market_view,
        feature_view=feature_view,
        regime_record=regime_record,
        config_version="test-config-v1",
        parameters=_od_default_parameters(),
    )
    output = OpeningDriveStrategy().evaluate(context)
    assert isinstance(output, SetupCandidate)
    assert output.direction == "long"
    assert output.regime_record_ref == regime_record.classification_ref


def test_opening_drive_rejects_a_real_balanced_range_classification() -> None:
    evaluation_time = _OD_LONDON_OPEN + _STEP * len(_OD_LONG_OHLC)
    regime_record = _real_regime_record(
        close_price="1900.5",
        ema_close_1h="1900",
        true_range="4",
        rolling_range="20",
        evaluation_time=evaluation_time,
    )
    assert regime_record.regime == "balanced_range"

    five_minute = build_candle_series(
        _OD_LONG_OHLC,
        instrument=_INSTRUMENT,
        timeframe="5m",
        start=_OD_LONDON_OPEN,
        step=_STEP,
        id_prefix="c5",
    )
    market_view = FakeMarketView(
        evaluation_time=evaluation_time, series={"5m": five_minute}
    )
    feature_view = FakeFeatureView(evaluation_time=evaluation_time, values={})
    context = StrategyContext(
        instrument=_INSTRUMENT,
        evaluation_time=evaluation_time,
        market_view=market_view,
        feature_view=feature_view,
        regime_record=regime_record,
        config_version="test-config-v1",
        parameters=_od_default_parameters(),
    )
    output = OpeningDriveStrategy().evaluate(context)
    assert isinstance(output, NoTrade)
    assert output.reason_codes == ("R-01", "REGIME_INCOMPATIBLE")


# --- Cross-cutting: docs/17 §3.2's own cross-check, exercised for real -------


def test_trend_pullback_and_opening_drive_share_the_same_real_bull_trend_record() -> (
    None
):
    """docs/25 §3's own design claim, proven against the real engine:
    Trend Pullback and Opening Drive are not regime-disjoint -- the
    identical real `RegimeRecord` that lets Trend Pullback proceed also
    lets Opening Drive proceed (both consume the same classification,
    `pipeline.ranking`'s tie-break chain -- unchanged -- decides between
    them, not the regime engine)."""
    evaluation_time = datetime(2026, 1, 6, 8, 0, tzinfo=UTC)
    regime_record = _real_regime_record(
        close_price="1920", ema_close_1h="1900", evaluation_time=evaluation_time
    )
    assert regime_record.regime == "bull_trend"

    # Both strategies' own R-01 mapping accept this identical record.
    from aurum_core.strategies.opening_drive.strategy import (
        _REGIME_TO_DIRECTION as OD_MAP,
    )
    from aurum_core.strategies.trend_pullback.strategy import (
        _REGIME_TO_DIRECTION as TP_MAP,
    )

    assert TP_MAP[regime_record.regime] == "long"
    assert OD_MAP[regime_record.regime] == "long"
