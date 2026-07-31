"""The Research Opportunity (`docs/76` §5, ADR-0060) -- the one output
shape every discovery engine ultimately produces."""

from decimal import Decimal

import pytest

from aurum_core.research_intelligence.concepts import extract_concepts
from aurum_core.research_intelligence.feature_discovery import FeatureSignal
from aurum_core.research_intelligence.identifiers import derive_feature_signal_id
from aurum_core.research_intelligence.opportunities import (
    ALL_PRIORITY_LEVELS,
    ALL_SOURCE_KINDS,
    PRIORITY_LEVEL_ORDER,
    SOURCE_KIND_ORDER,
    opportunities_of_source_kind,
    opportunity_from_anomaly,
    opportunity_from_concept,
    opportunity_from_feature,
    opportunity_from_pattern,
    opportunity_from_regime,
    opportunity_from_relationship,
    priority_from_score,
)
from support.research_intelligence_fixtures import (
    NOW,
    D,
    make_anomaly_signal,
    make_document,
    make_opportunity,
    make_pattern_signal,
    make_regime_signal,
    make_relationship_signal,
)


def test_priority_level_order_matches_all_levels() -> None:
    assert set(PRIORITY_LEVEL_ORDER) == ALL_PRIORITY_LEVELS


def test_priority_level_order_is_low_medium_high_critical() -> None:
    assert PRIORITY_LEVEL_ORDER == ("low", "medium", "high", "critical")


def test_source_kind_order_matches_all_kinds() -> None:
    assert set(SOURCE_KIND_ORDER) == ALL_SOURCE_KINDS


def test_source_kind_order_has_six_kinds() -> None:
    assert len(SOURCE_KIND_ORDER) == 6


# --- priority_from_score -------------------------------------------------------------


@pytest.mark.parametrize(
    ("score", "expected"),
    [
        (D("0.9"), "critical"),
        (D("0.85"), "critical"),
        (D("0.7"), "high"),
        (D("0.65"), "high"),
        (D("0.5"), "medium"),
        (D("0.4"), "medium"),
        (D("0.1"), "low"),
        (D("0"), "low"),
    ],
)
def test_priority_from_score_cascade(score: Decimal, expected: str) -> None:
    assert priority_from_score(score) == expected


def test_priority_from_score_never_produces_a_fifth_label() -> None:
    for raw in (D("-1"), D("0"), D("0.3"), D("0.6"), D("0.8"), D("1"), D("2")):
        assert priority_from_score(raw) in ALL_PRIORITY_LEVELS


def test_priority_from_score_accepts_custom_floors() -> None:
    assert priority_from_score(D("0.5"), critical_floor=D("0.4")) == "critical"


# --- opportunity_from_pattern ---------------------------------------------------------


def test_opportunity_from_pattern_has_source_kind_pattern() -> None:
    signal = make_pattern_signal(support_count=10)
    opportunity = opportunity_from_pattern(signal, generated_at=NOW)
    assert opportunity.source_kind == "pattern"


def test_opportunity_from_pattern_confidence_scales_with_support() -> None:
    weak = opportunity_from_pattern(
        make_pattern_signal(support_count=1), generated_at=NOW
    )
    strong = opportunity_from_pattern(
        make_pattern_signal(support_count=10), generated_at=NOW
    )
    assert weak.confidence < strong.confidence


def test_opportunity_from_pattern_confidence_never_exceeds_one() -> None:
    opportunity = opportunity_from_pattern(
        make_pattern_signal(support_count=1000), generated_at=NOW
    )
    assert opportunity.confidence == D("1")


def test_opportunity_from_pattern_carries_evidence_count() -> None:
    opportunity = opportunity_from_pattern(
        make_pattern_signal(support_count=7), generated_at=NOW
    )
    assert opportunity.evidence_count == 7


def test_opportunity_from_pattern_carries_the_feature_as_supporting_feature() -> None:
    opportunity = opportunity_from_pattern(
        make_pattern_signal(feature_id="FM-MOM-001"), generated_at=NOW
    )
    assert "FM-MOM-001" in opportunity.supporting_features


# --- opportunity_from_relationship -----------------------------------------------------


def test_opportunity_from_relationship_has_source_kind_relationship() -> None:
    signal = make_relationship_signal()
    opportunity = opportunity_from_relationship(signal, generated_at=NOW)
    assert opportunity.source_kind == "relationship"


def test_opportunity_from_relationship_confidence_is_statistic_magnitude() -> None:
    signal = make_relationship_signal(statistic=D("0.8"), lag=None)
    opportunity = opportunity_from_relationship(signal, generated_at=NOW)
    assert opportunity.confidence == D("0.8")


def test_opportunity_from_relationship_penalises_lag() -> None:
    no_lag = opportunity_from_relationship(
        make_relationship_signal(statistic=D("0.8"), lag=None), generated_at=NOW
    )
    with_lag = opportunity_from_relationship(
        make_relationship_signal(statistic=D("0.8"), lag=3), generated_at=NOW
    )
    assert with_lag.confidence < no_lag.confidence


def test_opportunity_from_relationship_has_no_supporting_features() -> None:
    opportunity = opportunity_from_relationship(
        make_relationship_signal(), generated_at=NOW
    )
    assert opportunity.supporting_features == ()


# --- opportunity_from_regime -----------------------------------------------------------


def test_opportunity_from_regime_has_source_kind_regime() -> None:
    signal = make_regime_signal()
    opportunity = opportunity_from_regime(signal, generated_at=NOW)
    assert opportunity.source_kind == "regime"


def test_opportunity_from_regime_confidence_is_copied_directly() -> None:
    signal = make_regime_signal(confidence=D("0.73"))
    opportunity = opportunity_from_regime(signal, generated_at=NOW)
    assert opportunity.confidence == D("0.73")


# --- opportunity_from_anomaly -----------------------------------------------------------


def test_opportunity_from_anomaly_has_source_kind_anomaly() -> None:
    signal = make_anomaly_signal()
    opportunity = opportunity_from_anomaly(signal, generated_at=NOW)
    assert opportunity.source_kind == "anomaly"


def test_opportunity_from_anomaly_confidence_grows_with_z_score() -> None:
    weak = opportunity_from_anomaly(
        make_anomaly_signal(z_score=D("2")), generated_at=NOW
    )
    strong = opportunity_from_anomaly(
        make_anomaly_signal(z_score=D("6")), generated_at=NOW
    )
    assert weak.confidence < strong.confidence


def test_opportunity_from_anomaly_confidence_never_exceeds_one() -> None:
    opportunity = opportunity_from_anomaly(
        make_anomaly_signal(z_score=D("100")), generated_at=NOW
    )
    assert opportunity.confidence == D("1")


def test_opportunity_from_anomaly_window_is_the_observed_instant() -> None:
    signal = make_anomaly_signal(observed_at=NOW)
    opportunity = opportunity_from_anomaly(signal, generated_at=NOW)
    assert opportunity.window_start == opportunity.window_end == NOW


# --- opportunity_from_feature -----------------------------------------------------------


def _make_feature_signal(*, quality_state: str = "GOOD") -> FeatureSignal:
    return FeatureSignal(
        feature_id="FM-MOM-001",
        version="1",
        instrument="EURUSD",
        evaluation_time=NOW,
        value=D("1"),
        quality_state=quality_state,  # type: ignore[arg-type]
        signal_id=derive_feature_signal_id(
            feature_id="FM-MOM-001",
            version="1",
            instrument="EURUSD",
            evaluation_time=NOW.isoformat(),
        ),
        statement="test",
    )


def test_opportunity_from_feature_has_source_kind_feature() -> None:
    opportunity = opportunity_from_feature(_make_feature_signal(), generated_at=NOW)
    assert opportunity.source_kind == "feature"


def test_opportunity_from_feature_good_quality_confidence_is_one() -> None:
    signal = _make_feature_signal(quality_state="GOOD")
    opportunity = opportunity_from_feature(signal, generated_at=NOW)
    assert opportunity.confidence == D("1")


def test_opportunity_from_feature_degraded_quality_confidence_is_lower() -> None:
    signal = _make_feature_signal(quality_state="DEGRADED")
    opportunity = opportunity_from_feature(signal, generated_at=NOW)
    assert opportunity.confidence < D("1")


# --- opportunity_from_concept -----------------------------------------------------------


def test_opportunity_from_concept_has_source_kind_external_research() -> None:
    concept = extract_concepts(make_document())[0]
    opportunity = opportunity_from_concept(
        concept, occurrence_count=1, generated_at=NOW
    )
    assert opportunity.source_kind == "external_research"


def test_opportunity_from_concept_confidence_grows_with_occurrence_count() -> None:
    concept = extract_concepts(make_document())[0]
    weak = opportunity_from_concept(concept, occurrence_count=1, generated_at=NOW)
    strong = opportunity_from_concept(concept, occurrence_count=5, generated_at=NOW)
    assert weak.confidence < strong.confidence


def test_opportunity_from_concept_confidence_never_exceeds_one() -> None:
    concept = extract_concepts(make_document())[0]
    opportunity = opportunity_from_concept(
        concept, occurrence_count=100, generated_at=NOW
    )
    assert opportunity.confidence == D("1")


def test_opportunity_from_concept_has_no_window() -> None:
    concept = extract_concepts(make_document())[0]
    opportunity = opportunity_from_concept(
        concept, occurrence_count=1, generated_at=NOW
    )
    assert opportunity.window_start is None
    assert opportunity.window_end is None


# --- opportunities_of_source_kind -----------------------------------------------------


def test_opportunities_of_source_kind_filters() -> None:
    opportunities = (
        make_opportunity(source_kind="pattern"),
        make_opportunity(
            source_kind="regime", opportunity_id="rop-different", title="Different"
        ),
    )
    filtered = opportunities_of_source_kind(opportunities, source_kind="pattern")
    assert all(o.source_kind == "pattern" for o in filtered)


def test_opportunities_of_source_kind_with_no_matches_is_empty() -> None:
    assert opportunities_of_source_kind((), source_kind="pattern") == ()


# --- general dataclass invariants ------------------------------------------------------


def test_opportunity_priority_matches_its_own_confidence() -> None:
    opportunity = opportunity_from_regime(
        make_regime_signal(confidence=D("0.9")), generated_at=NOW
    )
    assert opportunity.priority == priority_from_score(opportunity.confidence)


def test_opportunity_default_evidence_count_is_one() -> None:
    opportunity = opportunity_from_regime(make_regime_signal(), generated_at=NOW)
    assert opportunity.evidence_count == 1


def test_opportunity_ordering_is_by_source_kind_then_title_then_id() -> None:
    first = make_opportunity(source_kind="anomaly", title="A", opportunity_id="rop-1")
    second = make_opportunity(source_kind="pattern", title="A", opportunity_id="rop-2")
    assert sorted([second, first]) == [first, second]
