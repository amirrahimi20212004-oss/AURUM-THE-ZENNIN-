"""`research.opportunity_ranking.scoring` tests -- pure, no database
required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from aurum_core.research.opportunity_ranking.scoring import (
    KNOWN_RANKING_INPUTS,
    OpportunityRankingParameters,
    compute_age_in_days,
    compute_evidence_count_score,
    compute_historical_persistence_score,
    compute_overall_score,
    compute_regime_compatibility_score,
    compute_validation_frequency_score,
)

_NOW = datetime.now(UTC)
D = Decimal


# --- KNOWN_RANKING_INPUTS -------------------------------------------------


def test_known_ranking_inputs_contains_the_seven_named_inputs() -> None:
    assert (
        frozenset(
            {
                "edge_health",
                "statistical_confidence",
                "relationship_stability",
                "regime_compatibility",
                "historical_persistence",
                "validation_frequency",
                "evidence_count",
            }
        )
        == KNOWN_RANKING_INPUTS
    )


# --- OpportunityRankingParameters -------------------------------------------------


def test_default_parameters_construct_without_error() -> None:
    params = OpportunityRankingParameters()
    assert params.evidence_count_reference == 5
    assert params.validation_frequency_reference == D("0.1")
    assert params.persistence_reference_days == D("90")


def test_default_weights_sum_to_exactly_one() -> None:
    params = OpportunityRankingParameters()
    total = sum(params.weights.values(), D(0))
    assert total == D(1)


def test_default_weights_cover_the_seven_known_inputs() -> None:
    params = OpportunityRankingParameters()
    assert set(params.weights) == KNOWN_RANKING_INPUTS


def test_rejects_empty_weights() -> None:
    with pytest.raises(ValueError, match="non-empty"):
        OpportunityRankingParameters(weights={})


def test_rejects_negative_weight() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        OpportunityRankingParameters(weights={"a": D("-0.1"), "b": D("1.1")})


def test_rejects_weights_summing_to_less_than_one() -> None:
    with pytest.raises(ValueError, match="must sum to exactly 1"):
        OpportunityRankingParameters(weights={"a": D("0.4"), "b": D("0.4")})


def test_rejects_weights_summing_to_more_than_one() -> None:
    with pytest.raises(ValueError, match="must sum to exactly 1"):
        OpportunityRankingParameters(weights={"a": D("0.6"), "b": D("0.6")})


def test_accepts_custom_weights_summing_to_exactly_one() -> None:
    params = OpportunityRankingParameters(
        weights={"a": D("0.4"), "b": D("0.3"), "c": D("0.3")}
    )
    assert params.weights == {"a": D("0.4"), "b": D("0.3"), "c": D("0.3")}


def test_rejects_evidence_count_reference_below_one() -> None:
    with pytest.raises(ValueError, match="evidence_count_reference"):
        OpportunityRankingParameters(evidence_count_reference=0)


def test_rejects_non_positive_validation_frequency_reference() -> None:
    with pytest.raises(ValueError, match="validation_frequency_reference"):
        OpportunityRankingParameters(validation_frequency_reference=D("0"))
    with pytest.raises(ValueError, match="validation_frequency_reference"):
        OpportunityRankingParameters(validation_frequency_reference=D("-1"))


def test_rejects_non_positive_persistence_reference_days() -> None:
    with pytest.raises(ValueError, match="persistence_reference_days"):
        OpportunityRankingParameters(persistence_reference_days=D("0"))
    with pytest.raises(ValueError, match="persistence_reference_days"):
        OpportunityRankingParameters(persistence_reference_days=D("-1"))


# --- compute_age_in_days -------------------------------------------------


def test_compute_age_in_days_whole_days() -> None:
    assert compute_age_in_days(start=_NOW, at=_NOW + timedelta(days=7)) == D(7)


def test_compute_age_in_days_fractional_from_seconds() -> None:
    assert compute_age_in_days(start=_NOW, at=_NOW + timedelta(hours=12)) == D("0.5")


def test_compute_age_in_days_fractional_from_microseconds() -> None:
    start = datetime(2026, 1, 1, tzinfo=UTC)
    at = start + timedelta(microseconds=21600 * 1_000_000)
    assert compute_age_in_days(start=start, at=at) == D("0.25")


def test_compute_age_in_days_zero_when_start_equals_at() -> None:
    assert compute_age_in_days(start=_NOW, at=_NOW) == D(0)


def test_compute_age_in_days_negative_when_at_precedes_start() -> None:
    assert compute_age_in_days(start=_NOW, at=_NOW - timedelta(days=2)) == D(-2)


# --- compute_evidence_count_score -------------------------------------------------


def test_compute_evidence_count_score_saturates_at_one() -> None:
    params = OpportunityRankingParameters(evidence_count_reference=5)
    assert compute_evidence_count_score(evidence_count=10, params=params) == D(1)


def test_compute_evidence_count_score_partial() -> None:
    params = OpportunityRankingParameters(evidence_count_reference=5)
    assert compute_evidence_count_score(evidence_count=2, params=params) == D(2) / D(5)


def test_compute_evidence_count_score_zero() -> None:
    params = OpportunityRankingParameters(evidence_count_reference=5)
    assert compute_evidence_count_score(evidence_count=0, params=params) == D(0)


# --- compute_validation_frequency_score -------------------------------------------------


def test_compute_validation_frequency_score_none_is_zero() -> None:
    params = OpportunityRankingParameters(validation_frequency_reference=D("0.1"))
    assert compute_validation_frequency_score(
        validation_frequency=None, params=params
    ) == D(0)


def test_compute_validation_frequency_score_saturates_at_one() -> None:
    params = OpportunityRankingParameters(validation_frequency_reference=D("0.1"))
    assert compute_validation_frequency_score(
        validation_frequency=D("10"), params=params
    ) == D(1)


def test_compute_validation_frequency_score_partial() -> None:
    params = OpportunityRankingParameters(validation_frequency_reference=D("0.1"))
    assert compute_validation_frequency_score(
        validation_frequency=D("0.05"), params=params
    ) == D("0.5")


# --- compute_historical_persistence_score -------------------------------------------------


def test_compute_historical_persistence_score_saturates_at_one() -> None:
    params = OpportunityRankingParameters(persistence_reference_days=D(90))
    score = compute_historical_persistence_score(
        edge_created_at=_NOW, at=_NOW + timedelta(days=200), params=params
    )
    assert score == D(1)


def test_compute_historical_persistence_score_partial() -> None:
    params = OpportunityRankingParameters(persistence_reference_days=D(90))
    score = compute_historical_persistence_score(
        edge_created_at=_NOW, at=_NOW + timedelta(days=45), params=params
    )
    assert score == D("0.5")


def test_compute_historical_persistence_score_zero_when_age_non_positive() -> None:
    params = OpportunityRankingParameters(persistence_reference_days=D(90))
    assert compute_historical_persistence_score(
        edge_created_at=_NOW, at=_NOW, params=params
    ) == D(0)
    assert compute_historical_persistence_score(
        edge_created_at=_NOW, at=_NOW - timedelta(days=1), params=params
    ) == D(0)


# --- compute_regime_compatibility_score -------------------------------------------------


def test_compute_regime_compatibility_score_full_when_edge_is_regime_agnostic() -> None:
    assert compute_regime_compatibility_score(
        edge_regime_context=None, current_regime_classification="trending"
    ) == D(1)


def test_compute_regime_compatibility_score_full_when_edge_is_regime_agnostic_and_current_unknown() -> (
    None
):
    assert compute_regime_compatibility_score(
        edge_regime_context=None, current_regime_classification=None
    ) == D(1)


def test_compute_regime_compatibility_score_neutral_when_current_unknown() -> None:
    assert compute_regime_compatibility_score(
        edge_regime_context="trending", current_regime_classification=None
    ) == D("0.5")


def test_compute_regime_compatibility_score_full_on_exact_match() -> None:
    assert compute_regime_compatibility_score(
        edge_regime_context="trending", current_regime_classification="trending"
    ) == D(1)


def test_compute_regime_compatibility_score_zero_on_mismatch() -> None:
    assert compute_regime_compatibility_score(
        edge_regime_context="trending",
        current_regime_classification="range_bound",
    ) == D(0)


# --- compute_overall_score -------------------------------------------------


def test_compute_overall_score_worked_example() -> None:
    components = {
        "edge_health": D("0.8"),
        "statistical_confidence": D("0.7"),
        "relationship_stability": D("0.6"),
        "regime_compatibility": D("1"),
        "historical_persistence": D("1"),
        "validation_frequency": D("0.5"),
        "evidence_count": D("1"),
    }
    params = OpportunityRankingParameters()
    score = compute_overall_score(components=components, weights=params.weights)
    # 0.2*0.8 + 0.2*0.7 + 0.15*0.6 + 0.15*1 + 0.1*1 + 0.1*0.5 + 0.1*1
    # = 0.16 + 0.14 + 0.09 + 0.15 + 0.10 + 0.05 + 0.10 = 0.79
    assert score == D("0.79")


def test_compute_overall_score_all_zero_components_is_zero() -> None:
    params = OpportunityRankingParameters()
    components = dict.fromkeys(params.weights, D(0))
    assert compute_overall_score(components=components, weights=params.weights) == D(0)


def test_compute_overall_score_all_one_components_is_one() -> None:
    params = OpportunityRankingParameters()
    components = dict.fromkeys(params.weights, D(1))
    assert compute_overall_score(components=components, weights=params.weights) == D(1)


def test_compute_overall_score_bounded_in_zero_one_for_partial_components() -> None:
    params = OpportunityRankingParameters()
    components = {
        "edge_health": D("0.3"),
        "statistical_confidence": D("0.9"),
        "relationship_stability": D("0.1"),
        "regime_compatibility": D("0.5"),
        "historical_persistence": D("0"),
        "validation_frequency": D("1"),
        "evidence_count": D("0.4"),
    }
    score = compute_overall_score(components=components, weights=params.weights)
    assert D(0) <= score <= D(1)
