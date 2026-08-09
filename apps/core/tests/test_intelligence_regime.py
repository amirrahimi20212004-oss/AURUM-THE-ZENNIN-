"""`RegimeEngine.classify` tests (DOC-17 §6, §11; DOC-10 §5-§8;
Milestone 9) — a pure function, no database required. Covers every
Tier-A regime's real condition (bull/bear trend, bull/bear expansion,
compression, balanced range), the mandatory `uncertain` fallback (both
"no condition met" and "data insufficient" causes), threshold boundary
cases, the full hysteresis state machine (dwell suppression, hard-exit
bypass, transition emission/resolution), invalid inputs, and the
T-PROP invariants DOC-17 §11 requires: totality, single-valuedness,
determinism, and Tier B's continued structural unreachability.
"""

from datetime import UTC, datetime
from decimal import Decimal

from aurum_contracts import (
    TIER_B_REGIMES,
    CandleId,
    ClassificationRef,
    DecimalValue,
    FeatureId,
    FeatureValueEntry,
    FeatureVector,
    FeatureVectorRef,
    RegimeId,
    RegimeRecord,
    serialize_regime_record,
)

from aurum_core.intelligence.engine import CURRENT_FEATURE_VERSIONS
from aurum_core.intelligence.regime import (
    COMPRESSION_RATIO_THRESHOLD,
    CURRENT_REGIME_CONFIG_VERSION,
    CURRENT_REGIME_ENGINE_VERSION,
    CURRENT_TAXONOMY_VERSION,
    EXPANSION_RATIO_THRESHOLD,
    MIN_DATA_AVAILABILITY,
    MIN_DWELL,
    TREND_STRENGTH_THRESHOLD,
    RegimeEngine,
)

_ALL_REGIME_IDS: tuple[RegimeId, ...] = (
    "bull_trend",
    "bear_trend",
    "bull_expansion",
    "bear_expansion",
    "balanced_range",
    "compression",
    "transition",
    "uncertain",
    "accumulation",
    "distribution",
)

_EVAL_TIME = datetime(2026, 1, 5, 12, 5, tzinfo=UTC)


def _entry(feature_id: str, value: str, *, status: str = "OK") -> FeatureValueEntry:
    return FeatureValueEntry(
        feature_id=FeatureId(feature_id),
        # Read the real version rather than pinning a literal: a feature
        # version bump otherwise desynchronises silently, surfacing as
        # INSUFFICIENT_DATA/uncertain far from its actual cause.
        definition_version=CURRENT_FEATURE_VERSIONS.get(feature_id, "v1"),
        value=DecimalValue.from_str(value) if status == "OK" else None,
        status=status,  # type: ignore[arg-type]
    )


def _vector(
    *,
    close_price: str = "1900",
    atr: str = "5",
    true_range: str = "5",
    rolling_range: str = "20",
    ema_close_1h: str = "1900",
    rolling_data_availability: str = "1.0",
    include: tuple[str, ...] = (
        "close_price",
        "atr",
        "true_range",
        "rolling_range",
        "ema_close_1h",
        "rolling_data_availability",
    ),
    statuses: dict[str, str] | None = None,
    evaluation_time: datetime = _EVAL_TIME,
) -> FeatureVector:
    statuses = statuses or {}
    values = {
        "close_price": close_price,
        "atr": atr,
        "true_range": true_range,
        "rolling_range": rolling_range,
        "ema_close_1h": ema_close_1h,
        "rolling_data_availability": rolling_data_availability,
    }
    entries = tuple(
        _entry(feature_id, values[feature_id], status=statuses.get(feature_id, "OK"))
        for feature_id in include
    )
    return FeatureVector(
        instrument="XAU/USD",
        evaluation_time=evaluation_time,
        vector_schema_version="fv-v3",
        entries=entries,
        source_candle_ids=(CandleId("c0"),),
        dataset_versions="test",
    )


def _previous_record(
    *,
    regime: RegimeId,
    dwell_count: int,
    from_regime: RegimeId | None = None,
) -> RegimeRecord:
    return RegimeRecord(
        regime=regime,
        taxonomy_version=CURRENT_TAXONOMY_VERSION,
        engine_version=CURRENT_REGIME_ENGINE_VERSION,
        config_version=CURRENT_REGIME_CONFIG_VERSION,
        feature_vector_schema_version="fv-v3",
        evaluation_time=datetime(2026, 1, 5, 12, 0, tzinfo=UTC),
        feature_vector_ref=FeatureVectorRef("ref"),
        condition_trace=("prior",),
        scores=(),
        previous_regime=None,
        dwell_count=dwell_count,
        from_regime=from_regime,
        classification_ref=ClassificationRef("prior-ref"),
    )


# --- Tier-A regime classification, cold start (previous_regime_record=None) --


def test_classifies_bull_trend() -> None:
    record = RegimeEngine().classify(
        feature_vector=_vector(close_price="1920", ema_close_1h="1900", atr="5"),
        previous_regime_record=None,
    )
    assert record.regime == "bull_trend"
    assert "RP-08" in record.condition_trace


def test_classifies_bear_trend() -> None:
    record = RegimeEngine().classify(
        feature_vector=_vector(close_price="1880", ema_close_1h="1900", atr="5"),
        previous_regime_record=None,
    )
    assert record.regime == "bear_trend"


def test_classifies_bull_expansion() -> None:
    record = RegimeEngine().classify(
        feature_vector=_vector(
            close_price="1920", ema_close_1h="1900", atr="5", true_range="12"
        ),
        previous_regime_record=None,
    )
    assert record.regime == "bull_expansion"


def test_classifies_bear_expansion() -> None:
    record = RegimeEngine().classify(
        feature_vector=_vector(
            close_price="1880", ema_close_1h="1900", atr="5", true_range="12"
        ),
        previous_regime_record=None,
    )
    assert record.regime == "bear_expansion"


def test_expansion_with_zero_trend_strength_ties_to_bull() -> None:
    record = RegimeEngine().classify(
        feature_vector=_vector(
            close_price="1900", ema_close_1h="1900", atr="5", true_range="12"
        ),
        previous_regime_record=None,
    )
    assert record.regime == "bull_expansion"


def test_classifies_compression() -> None:
    record = RegimeEngine().classify(
        feature_vector=_vector(
            close_price="1900.5",
            ema_close_1h="1900",
            atr="5",
            true_range="4",
            rolling_range="10",
        ),
        previous_regime_record=None,
    )
    assert record.regime == "compression"


def test_classifies_balanced_range_as_residual() -> None:
    record = RegimeEngine().classify(
        feature_vector=_vector(
            close_price="1900.5",
            ema_close_1h="1900",
            atr="5",
            true_range="4",
            rolling_range="20",
        ),
        previous_regime_record=None,
    )
    assert record.regime == "balanced_range"
    assert record.condition_trace == (
        "RESIDUAL",
        "NO_TREND_NO_EXPANSION_NO_COMPRESSION",
        "COLD_START",
    )


# --- Threshold boundary cases ------------------------------------------------


def test_expansion_ratio_exactly_at_threshold_fires() -> None:
    # true_range/atr == 2.0 exactly (>= threshold)
    record = RegimeEngine().classify(
        feature_vector=_vector(
            close_price="1900", ema_close_1h="1900", atr="5", true_range="10"
        ),
        previous_regime_record=None,
    )
    assert record.regime in ("bull_expansion", "bear_expansion")
    assert Decimal("10") / Decimal("5") == EXPANSION_RATIO_THRESHOLD


def test_expansion_ratio_just_below_threshold_does_not_fire() -> None:
    record = RegimeEngine().classify(
        feature_vector=_vector(
            close_price="1900", ema_close_1h="1900", atr="5", true_range="9.99"
        ),
        previous_regime_record=None,
    )
    assert record.regime not in ("bull_expansion", "bear_expansion")


def test_trend_strength_exactly_at_threshold_fires() -> None:
    # (1905-1900)/5 == 1.0 exactly
    record = RegimeEngine().classify(
        feature_vector=_vector(close_price="1905", ema_close_1h="1900", atr="5"),
        previous_regime_record=None,
    )
    assert record.regime == "bull_trend"
    assert (Decimal("1905") - Decimal("1900")) / Decimal(
        "5"
    ) == TREND_STRENGTH_THRESHOLD


def test_compression_ratio_exactly_at_threshold_fires() -> None:
    # rolling_range/atr == 3.0 exactly
    record = RegimeEngine().classify(
        feature_vector=_vector(
            close_price="1900",
            ema_close_1h="1900",
            atr="5",
            true_range="4",
            rolling_range="15",
        ),
        previous_regime_record=None,
    )
    assert record.regime == "compression"
    assert Decimal("15") / Decimal("5") == COMPRESSION_RATIO_THRESHOLD


# --- Uncertain: data insufficiency (never confused with "no condition met") -


def test_missing_feature_is_uncertain_with_insufficient_data_reason() -> None:
    record = RegimeEngine().classify(
        feature_vector=_vector(include=("atr", "true_range", "rolling_range")),
        previous_regime_record=None,
    )
    assert record.regime == "uncertain"
    assert any(
        r.startswith("INSUFFICIENT_DATA:close_price") for r in record.condition_trace
    )


def test_warmup_status_feature_is_uncertain() -> None:
    record = RegimeEngine().classify(
        feature_vector=_vector(statuses={"ema_close_1h": "WARMUP"}),
        previous_regime_record=None,
    )
    assert record.regime == "uncertain"
    assert any(
        r == "INSUFFICIENT_DATA:ema_close_1h:WARMUP" for r in record.condition_trace
    )


def test_data_availability_below_threshold_is_uncertain_even_with_all_features_ok() -> (
    None
):
    record = RegimeEngine().classify(
        feature_vector=_vector(rolling_data_availability="0.5"),
        previous_regime_record=None,
    )
    assert record.regime == "uncertain"
    assert Decimal("0.5") < MIN_DATA_AVAILABILITY


def test_data_availability_exactly_at_threshold_is_sufficient() -> None:
    record = RegimeEngine().classify(
        feature_vector=_vector(rolling_data_availability=str(MIN_DATA_AVAILABILITY)),
        previous_regime_record=None,
    )
    assert record.regime != "uncertain"


def test_non_positive_atr_is_uncertain() -> None:
    record = RegimeEngine().classify(
        feature_vector=_vector(atr="0"), previous_regime_record=None
    )
    assert record.regime == "uncertain"
    assert "INSUFFICIENT_DATA:atr:NON_POSITIVE" in record.condition_trace


def test_near_empty_vector_is_uncertain() -> None:
    record = RegimeEngine().classify(
        feature_vector=_vector(include=("atr",)), previous_regime_record=None
    )
    assert record.regime == "uncertain"
    assert len(record.condition_trace) >= 1


# --- Hysteresis: dwell, hard exit, transition --------------------------------


def test_unchanged_regime_increments_dwell() -> None:
    engine = RegimeEngine()
    bull_trend_vector = _vector(close_price="1920", ema_close_1h="1900", atr="5")
    first = engine.classify(
        feature_vector=bull_trend_vector, previous_regime_record=None
    )
    assert first.regime == "bull_trend"
    assert first.dwell_count == 1

    second = engine.classify(
        feature_vector=bull_trend_vector, previous_regime_record=first
    )
    assert second.regime == "bull_trend"
    assert second.dwell_count == 2


def test_regime_change_suppressed_before_min_dwell_satisfied() -> None:
    engine = RegimeEngine()
    previous = _previous_record(regime="bull_trend", dwell_count=1)
    balanced_vector = _vector(
        close_price="1900.5",
        ema_close_1h="1900",
        atr="5",
        true_range="4",
        rolling_range="20",
    )
    record = engine.classify(
        feature_vector=balanced_vector, previous_regime_record=previous
    )
    assert record.regime == "bull_trend"  # suppressed, stays previous
    assert record.dwell_count == 2
    assert "MIN_DWELL_NOT_SATISFIED" in record.condition_trace


def test_regime_change_proceeds_to_transition_once_dwell_satisfied() -> None:
    engine = RegimeEngine()
    previous = _previous_record(regime="bull_trend", dwell_count=MIN_DWELL)
    balanced_vector = _vector(
        close_price="1900.5",
        ema_close_1h="1900",
        atr="5",
        true_range="4",
        rolling_range="20",
    )
    record = engine.classify(
        feature_vector=balanced_vector, previous_regime_record=previous
    )
    assert record.regime == "transition"
    assert record.from_regime == "bull_trend"
    assert record.dwell_count == 0


def test_transition_resolves_to_real_successor_next_evaluation() -> None:
    engine = RegimeEngine()
    transition_record = _previous_record(
        regime="transition", dwell_count=0, from_regime="bull_trend"
    )
    balanced_vector = _vector(
        close_price="1900.5",
        ema_close_1h="1900",
        atr="5",
        true_range="4",
        rolling_range="20",
    )
    record = engine.classify(
        feature_vector=balanced_vector, previous_regime_record=transition_record
    )
    assert record.regime == "balanced_range"
    assert record.dwell_count == 1
    assert record.from_regime is None


def test_transition_falls_back_to_uncertain_when_no_successor_qualifies() -> None:
    engine = RegimeEngine()
    transition_record = _previous_record(
        regime="transition", dwell_count=0, from_regime="bull_trend"
    )
    # Data insufficiency during the grace evaluation.
    record = engine.classify(
        feature_vector=_vector(include=("atr",)),
        previous_regime_record=transition_record,
    )
    assert record.regime == "uncertain"


def test_hard_exit_bypasses_dwell_protection() -> None:
    engine = RegimeEngine()
    # Freshly entered bull_trend (dwell_count=1, well below MIN_DWELL).
    previous = _previous_record(regime="bull_trend", dwell_count=1)
    expansion_vector = _vector(
        close_price="1880", ema_close_1h="1900", atr="5", true_range="12"
    )
    record = engine.classify(
        feature_vector=expansion_vector, previous_regime_record=previous
    )
    # Hard exit -> transition immediately, not suppressed despite low dwell.
    assert record.regime == "transition"
    assert record.from_regime == "bull_trend"
    assert "HARD_EXIT" in record.condition_trace


def test_leaving_uncertain_is_direct_no_transition_hop() -> None:
    engine = RegimeEngine()
    previous = _previous_record(regime="uncertain", dwell_count=5)
    bull_trend_vector = _vector(close_price="1920", ema_close_1h="1900", atr="5")
    record = engine.classify(
        feature_vector=bull_trend_vector, previous_regime_record=previous
    )
    assert record.regime == "bull_trend"
    assert record.dwell_count == 1


def test_cold_start_enters_regime_directly() -> None:
    record = RegimeEngine().classify(
        feature_vector=_vector(close_price="1920", ema_close_1h="1900", atr="5"),
        previous_regime_record=None,
    )
    assert record.regime == "bull_trend"
    assert record.dwell_count == 1
    assert record.previous_regime is None


def test_dwell_count_increments_only_while_previous_was_uncertain_and_data_missing() -> (
    None
):
    engine = RegimeEngine()
    record = engine.classify(
        feature_vector=_vector(include=("atr",)),
        previous_regime_record=_previous_record(regime="uncertain", dwell_count=4),
    )
    assert record.dwell_count == 5

    record2 = engine.classify(
        feature_vector=_vector(include=("atr",)),
        previous_regime_record=_previous_record(regime="bull_trend", dwell_count=4),
    )
    assert record2.dwell_count == 0


# --- Confidence / margin flagging --------------------------------------------


def test_marginal_flag_set_when_threshold_barely_cleared() -> None:
    # trend_strength = 1.01, just above the 1.0 threshold (< 20% margin)
    record = RegimeEngine().classify(
        feature_vector=_vector(close_price="1905.05", ema_close_1h="1900", atr="5"),
        previous_regime_record=None,
    )
    assert record.regime == "bull_trend"
    assert "MARGINAL" in record.condition_trace


def test_marginal_flag_not_set_when_threshold_comfortably_cleared() -> None:
    # trend_strength = 4.0, far past the 1.0 threshold
    record = RegimeEngine().classify(
        feature_vector=_vector(close_price="1920", ema_close_1h="1900", atr="5"),
        previous_regime_record=None,
    )
    assert "MARGINAL" not in record.condition_trace


def test_scores_are_never_negative_and_never_a_probability_claim() -> None:
    record = RegimeEngine().classify(
        feature_vector=_vector(close_price="1920", ema_close_1h="1900", atr="5"),
        previous_regime_record=None,
    )
    assert len(record.scores) > 0
    for _regime_id, score in record.scores:
        assert score.to_decimal() >= 0


# --- T-PROP invariants (DOC-17 §11) ------------------------------------------


def test_classify_is_deterministic() -> None:
    engine = RegimeEngine()
    vector = _vector(close_price="1920", ema_close_1h="1900", atr="5")
    first = engine.classify(feature_vector=vector, previous_regime_record=None)
    second = engine.classify(feature_vector=vector, previous_regime_record=None)
    assert serialize_regime_record(first) == serialize_regime_record(second)


def test_classify_is_total_and_single_valued_across_many_inputs() -> None:
    """Every call returns exactly one valid RegimeId, never raises, never
    returns anything else — RE-P11."""
    engine = RegimeEngine()
    scenarios = [
        _vector(close_price="1920", ema_close_1h="1900", atr="5"),
        _vector(close_price="1880", ema_close_1h="1900", atr="5"),
        _vector(close_price="1920", ema_close_1h="1900", atr="5", true_range="12"),
        _vector(close_price="1880", ema_close_1h="1900", atr="5", true_range="12"),
        _vector(
            close_price="1900.5",
            ema_close_1h="1900",
            atr="5",
            true_range="4",
            rolling_range="10",
        ),
        _vector(
            close_price="1900.5",
            ema_close_1h="1900",
            atr="5",
            true_range="4",
            rolling_range="20",
        ),
        _vector(include=("atr",)),
        _vector(rolling_data_availability="0.1"),
    ]
    for vector in scenarios:
        record = engine.classify(feature_vector=vector, previous_regime_record=None)
        assert record.regime in _ALL_REGIME_IDS
        assert len(record.condition_trace) >= 1


def test_tier_b_is_structurally_unreachable_across_varied_inputs_and_history() -> None:
    """No combination of feature values or previous-regime history can
    produce a Tier B regime — proof Tier B remains disabled, not merely
    unlikely (DOC-17 §3.1, ADR-0002)."""
    engine = RegimeEngine()
    seen_regimes: set[RegimeId] = set()
    close_prices = ("1850", "1880", "1900", "1900.5", "1920", "1950")
    true_ranges = ("2", "4", "5", "12", "20")
    for close in close_prices:
        for tr in true_ranges:
            for regime_id in _ALL_REGIME_IDS:
                for dwell in (0, 1, MIN_DWELL, 50):
                    previous = _previous_record(regime=regime_id, dwell_count=dwell)
                    record = engine.classify(
                        feature_vector=_vector(
                            close_price=close,
                            ema_close_1h="1900",
                            atr="5",
                            true_range=tr,
                        ),
                        previous_regime_record=previous,
                    )
                    seen_regimes.add(record.regime)
    assert seen_regimes.isdisjoint(TIER_B_REGIMES)


def test_config_and_engine_and_taxonomy_versions_are_recorded() -> None:
    record = RegimeEngine().classify(
        feature_vector=_vector(close_price="1920", ema_close_1h="1900", atr="5"),
        previous_regime_record=None,
    )
    assert record.taxonomy_version == CURRENT_TAXONOMY_VERSION
    assert record.engine_version == CURRENT_REGIME_ENGINE_VERSION
    assert record.config_version == CURRENT_REGIME_CONFIG_VERSION
    assert "research-defaults" in record.config_version


def test_condition_trace_always_carries_a_reason_code() -> None:
    record = RegimeEngine().classify(
        feature_vector=_vector(close_price="1920", ema_close_1h="1900", atr="5"),
        previous_regime_record=None,
    )
    assert len(record.condition_trace) >= 1
