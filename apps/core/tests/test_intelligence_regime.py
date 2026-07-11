"""T-PROP invariants for `RegimeEngine.classify` (DOC-17 §6, §11) — a
pure function, no database required. Proves the classifier is total,
single-valued, deterministic, and structurally incapable of emitting
anything but `"uncertain"` while B-06 remains open (RE-P11's mandatory
fallback; Tier B is unreachable, not merely disabled).
"""

from datetime import UTC, datetime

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

from aurum_core.intelligence.regime import (
    CURRENT_REGIME_ENGINE_VERSION,
    CURRENT_TAXONOMY_VERSION,
    UNCONFIGURED_REGIME_CONFIG_VERSION,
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


def _feature_vector(
    evaluation_time: datetime = datetime(2026, 1, 5, 12, 5, tzinfo=UTC)
) -> FeatureVector:
    return FeatureVector(
        instrument="XAU/USD",
        evaluation_time=evaluation_time,
        vector_schema_version="fv-v1",
        entries=(
            FeatureValueEntry(
                feature_id=FeatureId("candle_return"),
                definition_version="v1",
                value=DecimalValue.from_str("1.5"),
                status="OK",
            ),
        ),
        source_candle_ids=(CandleId("c0"),),
        dataset_versions="test",
    )


def _previous_record(*, regime: RegimeId, dwell_count: int) -> RegimeRecord:
    return RegimeRecord(
        regime=regime,
        taxonomy_version=CURRENT_TAXONOMY_VERSION,
        engine_version=CURRENT_REGIME_ENGINE_VERSION,
        config_version=UNCONFIGURED_REGIME_CONFIG_VERSION,
        feature_vector_schema_version="fv-v1",
        evaluation_time=datetime(2026, 1, 5, 12, 0, tzinfo=UTC),
        feature_vector_ref=FeatureVectorRef("ref"),
        condition_trace=("prior",),
        scores=(),
        previous_regime=None,
        dwell_count=dwell_count,
        from_regime=None,
        classification_ref=ClassificationRef("prior-ref"),
    )


def test_classify_always_returns_uncertain_with_no_previous_record() -> None:
    record = RegimeEngine().classify(
        feature_vector=_feature_vector(), previous_regime_record=None
    )
    assert record.regime == "uncertain"
    assert record.previous_regime is None
    assert record.dwell_count == 0
    assert record.from_regime is None


def test_classify_always_returns_uncertain_regardless_of_previous_regime() -> None:
    engine = RegimeEngine()
    for regime_id in _ALL_REGIME_IDS:
        record = engine.classify(
            feature_vector=_feature_vector(),
            previous_regime_record=_previous_record(regime=regime_id, dwell_count=3),
        )
        assert record.regime == "uncertain", f"classify() must never emit {regime_id!r}"


def test_tier_b_is_structurally_unreachable() -> None:
    """No input to `classify()` can produce a Tier B regime — proof that
    Tier B remains disabled, not merely unlikely."""
    engine = RegimeEngine()
    seen_regimes = set()
    for regime_id in _ALL_REGIME_IDS:
        for dwell in (0, 1, 50):
            record = engine.classify(
                feature_vector=_feature_vector(),
                previous_regime_record=_previous_record(
                    regime=regime_id, dwell_count=dwell
                ),
            )
            seen_regimes.add(record.regime)
    assert seen_regimes == {"uncertain"}
    assert seen_regimes.isdisjoint(TIER_B_REGIMES)


def test_dwell_count_increments_only_while_previous_was_uncertain() -> None:
    engine = RegimeEngine()
    record = engine.classify(
        feature_vector=_feature_vector(),
        previous_regime_record=_previous_record(regime="uncertain", dwell_count=4),
    )
    assert record.dwell_count == 5

    record = engine.classify(
        feature_vector=_feature_vector(),
        previous_regime_record=_previous_record(regime="bull_trend", dwell_count=4),
    )
    assert record.dwell_count == 0


def test_classify_is_deterministic() -> None:
    engine = RegimeEngine()
    vector = _feature_vector()
    first = engine.classify(feature_vector=vector, previous_regime_record=None)
    second = engine.classify(feature_vector=vector, previous_regime_record=None)
    assert serialize_regime_record(first) == serialize_regime_record(second)


def test_condition_trace_always_carries_a_reason_code() -> None:
    record = RegimeEngine().classify(
        feature_vector=_feature_vector(), previous_regime_record=None
    )
    assert len(record.condition_trace) >= 1
    assert "B-06" in record.condition_trace[0]


def test_config_version_names_itself_unconfigured() -> None:
    record = RegimeEngine().classify(
        feature_vector=_feature_vector(), previous_regime_record=None
    )
    assert record.config_version == UNCONFIGURED_REGIME_CONFIG_VERSION
