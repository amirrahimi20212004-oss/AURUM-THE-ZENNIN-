"""`research.regime_validation` (Milestone 68) — aggregation correctness
over a real, controlled `RegimeRecord` history driven through the real
`intelligence.RegimeEngine`/`persist_regime_record` (never a fabricated
raw row). Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from aurum_contracts import (
    CandleId,
    DecimalValue,
    FeatureId,
    FeatureValueEntry,
    FeatureVector,
)

from aurum_core.intelligence.engine import CURRENT_FEATURE_VERSIONS
from aurum_core.intelligence.regime import RegimeEngine, persist_regime_record
from aurum_core.research.execution import TradeResult
from aurum_core.research.regime_validation import (
    build_regime_validation_report,
    serialise_regime_validation_report,
)

_T0 = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def _entry(feature_id: str, value: str) -> FeatureValueEntry:
    return FeatureValueEntry(
        feature_id=FeatureId(feature_id),
        # Read the real version rather than pinning a literal: a feature
        # version bump otherwise desynchronises silently, surfacing as
        # INSUFFICIENT_DATA/uncertain far from its actual cause.
        definition_version=CURRENT_FEATURE_VERSIONS.get(feature_id, "v1"),
        value=DecimalValue.from_str(value),
        status="OK",
    )


def _trend_vector(
    *, instrument: str, evaluation_time: datetime, close_price: str
) -> FeatureVector:
    """`close_price=1920`/`ema_close_1h=1900`/`atr=5` -> `bull_trend`,
    `close_price=1880` -> `bear_trend` (`test_intelligence_regime.py`'s
    own non-marginal fixture values -- trend_strength = 4.0 against a
    1.0 threshold, RP-08, comfortably clear of the 20% MARGINAL band)."""
    return FeatureVector(
        instrument=instrument,
        evaluation_time=evaluation_time,
        vector_schema_version="fv-v3",
        entries=(
            _entry("close_price", close_price),
            _entry("atr", "5"),
            _entry("true_range", "5"),
            _entry("rolling_range", "20"),
            _entry("ema_close_1h", "1900"),
            _entry("rolling_data_availability", "1.0"),
        ),
        source_candle_ids=(CandleId("c0"),),
        dataset_versions="test",
    )


def _insufficient_vector(
    *, instrument: str, evaluation_time: datetime
) -> FeatureVector:
    return FeatureVector(
        instrument=instrument,
        evaluation_time=evaluation_time,
        vector_schema_version="fv-v3",
        entries=(_entry("atr", "5"),),
        source_candle_ids=(CandleId("c0"),),
        dataset_versions="test",
    )


def _seed_history(instrument: str) -> tuple[datetime, ...]:
    """4 evaluations, 5 minutes apart: bull_trend, bull_trend (dwell 2,
    same episode), uncertain (data-insufficient), bear_trend (leaving
    uncertain is direct, docs/10 §7) -- 3 episodes, 2 flips."""
    engine = RegimeEngine()
    times = tuple(_T0 + timedelta(minutes=5 * i) for i in range(4))

    r1 = engine.classify(
        feature_vector=_trend_vector(
            instrument=instrument, evaluation_time=times[0], close_price="1920"
        ),
        previous_regime_record=None,
    )
    persist_regime_record(record=r1, instrument=instrument)
    assert r1.regime == "bull_trend"

    r2 = engine.classify(
        feature_vector=_trend_vector(
            instrument=instrument, evaluation_time=times[1], close_price="1920"
        ),
        previous_regime_record=r1,
    )
    persist_regime_record(record=r2, instrument=instrument)
    assert r2.regime == "bull_trend"

    r3 = engine.classify(
        feature_vector=_insufficient_vector(
            instrument=instrument, evaluation_time=times[2]
        ),
        previous_regime_record=r2,
    )
    persist_regime_record(record=r3, instrument=instrument)
    assert r3.regime == "uncertain"

    r4 = engine.classify(
        feature_vector=_trend_vector(
            instrument=instrument, evaluation_time=times[3], close_price="1880"
        ),
        previous_regime_record=r3,
    )
    persist_regime_record(record=r4, instrument=instrument)
    assert r4.regime == "bear_trend"

    return times


def test_report_over_empty_window_is_all_zero_not_an_error() -> None:
    instrument = f"XAU/USD-REGIME-VALIDATION-EMPTY-{uuid4().hex[:8]}"
    report = build_regime_validation_report(
        instrument=instrument,
        window_start=_T0,
        window_end=_T0 + timedelta(days=1),
    )
    assert report.evaluation_count == 0
    assert report.regime_frequency == {}
    assert report.episodes == ()
    assert report.transition_matrix == {}
    assert report.flip_count == 0
    assert report.flip_rate is None
    assert report.marginal_fraction is None
    assert report.insufficient_data_fraction is None
    assert report.strategy_performance_by_regime == {}


def test_regime_frequency_and_episode_aggregation() -> None:
    instrument = f"XAU/USD-REGIME-VALIDATION-FREQ-{uuid4().hex[:8]}"
    times = _seed_history(instrument)

    report = build_regime_validation_report(
        instrument=instrument,
        window_start=times[0],
        window_end=times[-1] + timedelta(minutes=5),
    )

    assert report.evaluation_count == 4
    assert report.regime_frequency == {"bull_trend": 2, "uncertain": 1, "bear_trend": 1}
    assert report.regime_frequency_fraction["bull_trend"] == Decimal("2") / Decimal("4")

    assert report.episode_count_by_regime == {
        "bull_trend": 1,
        "uncertain": 1,
        "bear_trend": 1,
    }
    assert report.average_episode_evaluation_count_by_regime["bull_trend"] == Decimal(
        "2"
    )
    assert report.average_episode_evaluation_count_by_regime["uncertain"] == Decimal(
        "1"
    )

    # bull_trend's one episode spans times[0]..times[1]: 5 minutes = 300s.
    assert report.average_episode_duration_seconds_by_regime["bull_trend"] == Decimal(
        "300"
    )
    # uncertain/bear_trend are each a single evaluation: zero measured span.
    assert report.average_episode_duration_seconds_by_regime["uncertain"] == Decimal(
        "0"
    )
    assert report.time_spent_seconds_by_regime["bull_trend"] == Decimal("300")


def test_transition_matrix_and_flip_rate() -> None:
    instrument = f"XAU/USD-REGIME-VALIDATION-TRANS-{uuid4().hex[:8]}"
    times = _seed_history(instrument)

    report = build_regime_validation_report(
        instrument=instrument,
        window_start=times[0],
        window_end=times[-1] + timedelta(minutes=5),
    )

    assert report.transition_matrix == {
        "bull_trend": {"bull_trend": 1, "uncertain": 1},
        "uncertain": {"bear_trend": 1},
    }
    # 3 consecutive pairs total; 2 change regime (bull->uncertain, uncertain->bear).
    assert report.flip_count == 2
    assert report.flip_rate == Decimal("2") / Decimal("3")


def test_confidence_and_ambiguity_fractions() -> None:
    instrument = f"XAU/USD-REGIME-VALIDATION-CONF-{uuid4().hex[:8]}"
    times = _seed_history(instrument)

    report = build_regime_validation_report(
        instrument=instrument,
        window_start=times[0],
        window_end=times[-1] + timedelta(minutes=5),
    )

    # Only evaluation 3 (uncertain, data-insufficient) contributes.
    assert report.insufficient_data_fraction == Decimal("1") / Decimal("4")
    # None of the trend vectors are within the MARGINAL band (RP-08's
    # 20% margin, trend_strength=4.0 vs threshold=1.0).
    assert report.marginal_fraction == Decimal("0")


def test_strategy_performance_by_regime_uses_compute_regime_breakdown() -> None:
    instrument = f"XAU/USD-REGIME-VALIDATION-STRAT-{uuid4().hex[:8]}"
    engine = RegimeEngine()
    r1 = engine.classify(
        feature_vector=_trend_vector(
            instrument=instrument, evaluation_time=_T0, close_price="1920"
        ),
        previous_regime_record=None,
    )
    persist_regime_record(record=r1, instrument=instrument)

    trade = TradeResult(
        correlation_id="c",
        candidate_params_hash="h",
        strategy_id="trend-pullback",
        strategy_version="v1",
        regime_record_ref=str(r1.classification_ref),
        direction="long",
        outcome="CLOSED_TARGET",
        entry_fill_price=Decimal("1900"),
        exit_price=Decimal("1910"),
        entry_time=_T0,
        exit_time=_T0,
        r_multiple=Decimal("2"),
        mae=None,
        mfe=None,
        is_frictionless=False,
        source_candle_ids=("c0", "c1"),
    )
    unresolved_trade = TradeResult(
        correlation_id="c2",
        candidate_params_hash="h2",
        strategy_id="trend-pullback",
        strategy_version="v1",
        regime_record_ref="not-a-real-ref",
        direction="long",
        outcome="EXPIRED_UNFILLED",
        entry_fill_price=None,
        exit_price=None,
        entry_time=_T0,
        exit_time=_T0,
        r_multiple=None,
        mae=None,
        mfe=None,
        is_frictionless=False,
        source_candle_ids=(),
    )

    report = build_regime_validation_report(
        instrument=instrument,
        window_start=_T0,
        window_end=_T0 + timedelta(minutes=5),
        trades=(trade, unresolved_trade),
    )

    assert set(report.strategy_performance_by_regime) == {"bull_trend", "unknown"}
    assert report.strategy_performance_by_regime["bull_trend"].trade_count == 1
    assert report.strategy_performance_by_regime["bull_trend"].win_rate == Decimal("1")
    assert report.strategy_performance_by_regime["unknown"].trade_count == 1


def test_serialise_is_json_safe_and_carries_the_observational_disclaimer() -> None:
    instrument = f"XAU/USD-REGIME-VALIDATION-SER-{uuid4().hex[:8]}"
    times = _seed_history(instrument)
    report = build_regime_validation_report(
        instrument=instrument,
        window_start=times[0],
        window_end=times[-1] + timedelta(minutes=5),
    )
    payload = serialise_regime_validation_report(report)

    import json

    json.dumps(payload)  # must not raise -- every value is JSON-safe
    assert payload["flip_rate"] == str(Decimal("2") / Decimal("3"))
    assert "descriptive" in payload["observational_disclaimer"].lower()
    assert "threshold" in payload["observational_disclaimer"].lower()
