"""`research.autonomous_orchestrator.scheduling` tests -- pure, no
database required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from aurum_core.research.autonomous_orchestrator.scheduling import (
    KNOWN_TASK_TYPES,
    ResearchTaskPriorityParameters,
    compute_age_in_days,
    compute_edge_health_urgency,
    compute_evidence_freshness_urgency,
    compute_historical_failure_urgency,
    compute_opportunity_rank_urgency,
    compute_overall_priority_score,
    compute_regime_change_urgency,
    compute_validation_age_urgency,
)

_NOW = datetime.now(UTC)
D = Decimal


# --- KNOWN_TASK_TYPES -------------------------------------------------


def test_known_task_types_contains_the_six_named_types() -> None:
    assert (
        frozenset(
            {
                "validation",
                "revalidation",
                "edge_review",
                "opportunity_review",
                "analytics_refresh",
                "research_archive",
            }
        )
        == KNOWN_TASK_TYPES
    )


# --- ResearchTaskPriorityParameters -------------------------------------------------


def test_default_parameters_construct_without_error() -> None:
    params = ResearchTaskPriorityParameters()
    assert params.validation_age_reference_days == D("90")
    assert params.evidence_freshness_reference_days == D("90")
    assert params.historical_failure_reference_count == 5


def test_default_weights_sum_to_exactly_one() -> None:
    params = ResearchTaskPriorityParameters()
    total = sum(params.weights.values(), D(0))
    assert total == D(1)


def test_default_weights_cover_the_six_known_inputs() -> None:
    params = ResearchTaskPriorityParameters()
    assert set(params.weights) == {
        "opportunity_rank",
        "edge_health",
        "validation_age",
        "evidence_freshness",
        "regime_change",
        "historical_failure_count",
    }


def test_rejects_empty_weights() -> None:
    with pytest.raises(ValueError, match="non-empty"):
        ResearchTaskPriorityParameters(weights={})


def test_rejects_negative_weight() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        ResearchTaskPriorityParameters(weights={"a": D("-0.1"), "b": D("1.1")})


def test_rejects_weights_summing_to_less_than_one() -> None:
    with pytest.raises(ValueError, match="must sum to exactly 1"):
        ResearchTaskPriorityParameters(weights={"a": D("0.4"), "b": D("0.4")})


def test_rejects_weights_summing_to_more_than_one() -> None:
    with pytest.raises(ValueError, match="must sum to exactly 1"):
        ResearchTaskPriorityParameters(weights={"a": D("0.6"), "b": D("0.6")})


def test_accepts_custom_weights_summing_to_exactly_one() -> None:
    params = ResearchTaskPriorityParameters(
        weights={"a": D("0.4"), "b": D("0.3"), "c": D("0.3")}
    )
    assert params.weights == {"a": D("0.4"), "b": D("0.3"), "c": D("0.3")}


def test_rejects_non_positive_validation_age_reference_days() -> None:
    with pytest.raises(ValueError, match="validation_age_reference_days"):
        ResearchTaskPriorityParameters(validation_age_reference_days=D("0"))
    with pytest.raises(ValueError, match="validation_age_reference_days"):
        ResearchTaskPriorityParameters(validation_age_reference_days=D("-1"))


def test_rejects_non_positive_evidence_freshness_reference_days() -> None:
    with pytest.raises(ValueError, match="evidence_freshness_reference_days"):
        ResearchTaskPriorityParameters(evidence_freshness_reference_days=D("0"))
    with pytest.raises(ValueError, match="evidence_freshness_reference_days"):
        ResearchTaskPriorityParameters(evidence_freshness_reference_days=D("-1"))


def test_rejects_historical_failure_reference_count_below_one() -> None:
    with pytest.raises(ValueError, match="historical_failure_reference_count"):
        ResearchTaskPriorityParameters(historical_failure_reference_count=0)


# --- compute_age_in_days -------------------------------------------------


def test_compute_age_in_days_whole_days() -> None:
    assert compute_age_in_days(start=_NOW, at=_NOW + timedelta(days=9)) == D(9)


def test_compute_age_in_days_fractional_from_seconds() -> None:
    assert compute_age_in_days(start=_NOW, at=_NOW + timedelta(hours=6)) == D("0.25")


def test_compute_age_in_days_zero_when_start_equals_at() -> None:
    assert compute_age_in_days(start=_NOW, at=_NOW) == D(0)


def test_compute_age_in_days_negative_when_at_precedes_start() -> None:
    assert compute_age_in_days(start=_NOW, at=_NOW - timedelta(days=3)) == D(-3)


# --- compute_opportunity_rank_urgency -------------------------------------------------


def test_compute_opportunity_rank_urgency_none_is_zero() -> None:
    assert compute_opportunity_rank_urgency(rank=None) == D(0)


def test_compute_opportunity_rank_urgency_rank_one_is_one() -> None:
    assert compute_opportunity_rank_urgency(rank=1) == D(1)


def test_compute_opportunity_rank_urgency_reciprocal() -> None:
    assert compute_opportunity_rank_urgency(rank=4) == D("0.25")
    assert compute_opportunity_rank_urgency(rank=10) == D("0.1")


# --- compute_edge_health_urgency -------------------------------------------------


def test_compute_edge_health_urgency_none_is_zero() -> None:
    assert compute_edge_health_urgency(health_score=None) == D(0)


def test_compute_edge_health_urgency_is_inverted_health() -> None:
    assert compute_edge_health_urgency(health_score=D("0.8")) == D("0.2")
    assert compute_edge_health_urgency(health_score=D("0.1")) == D("0.9")


def test_compute_edge_health_urgency_bounds() -> None:
    assert compute_edge_health_urgency(health_score=D(0)) == D(1)
    assert compute_edge_health_urgency(health_score=D(1)) == D(0)


# --- compute_validation_age_urgency -------------------------------------------------


def test_compute_validation_age_urgency_none_is_zero() -> None:
    params = ResearchTaskPriorityParameters()
    assert compute_validation_age_urgency(
        last_validation=None, at=_NOW, params=params
    ) == D(0)


def test_compute_validation_age_urgency_saturates_at_one() -> None:
    params = ResearchTaskPriorityParameters(validation_age_reference_days=D(90))
    urgency = compute_validation_age_urgency(
        last_validation=_NOW, at=_NOW + timedelta(days=200), params=params
    )
    assert urgency == D(1)


def test_compute_validation_age_urgency_partial() -> None:
    params = ResearchTaskPriorityParameters(validation_age_reference_days=D(90))
    urgency = compute_validation_age_urgency(
        last_validation=_NOW, at=_NOW + timedelta(days=45), params=params
    )
    assert urgency == D("0.5")


def test_compute_validation_age_urgency_zero_when_age_non_positive() -> None:
    params = ResearchTaskPriorityParameters(validation_age_reference_days=D(90))
    assert compute_validation_age_urgency(
        last_validation=_NOW, at=_NOW, params=params
    ) == D(0)
    assert compute_validation_age_urgency(
        last_validation=_NOW, at=_NOW - timedelta(days=1), params=params
    ) == D(0)


# --- compute_evidence_freshness_urgency -------------------------------------------------


def test_compute_evidence_freshness_urgency_none_is_zero() -> None:
    params = ResearchTaskPriorityParameters()
    assert compute_evidence_freshness_urgency(
        latest_evidence_at=None, at=_NOW, params=params
    ) == D(0)


def test_compute_evidence_freshness_urgency_saturates_at_one() -> None:
    params = ResearchTaskPriorityParameters(evidence_freshness_reference_days=D(90))
    urgency = compute_evidence_freshness_urgency(
        latest_evidence_at=_NOW, at=_NOW + timedelta(days=200), params=params
    )
    assert urgency == D(1)


def test_compute_evidence_freshness_urgency_partial() -> None:
    params = ResearchTaskPriorityParameters(evidence_freshness_reference_days=D(90))
    urgency = compute_evidence_freshness_urgency(
        latest_evidence_at=_NOW, at=_NOW + timedelta(days=45), params=params
    )
    assert urgency == D("0.5")


def test_compute_evidence_freshness_urgency_zero_when_staleness_non_positive() -> None:
    params = ResearchTaskPriorityParameters(evidence_freshness_reference_days=D(90))
    assert compute_evidence_freshness_urgency(
        latest_evidence_at=_NOW, at=_NOW, params=params
    ) == D(0)


# --- compute_regime_change_urgency -------------------------------------------------


def test_compute_regime_change_urgency_true_is_one() -> None:
    assert compute_regime_change_urgency(regime_changed=True) == D(1)


def test_compute_regime_change_urgency_false_is_zero() -> None:
    assert compute_regime_change_urgency(regime_changed=False) == D(0)


# --- compute_historical_failure_urgency -------------------------------------------------


def test_compute_historical_failure_urgency_saturates_at_one() -> None:
    params = ResearchTaskPriorityParameters(historical_failure_reference_count=5)
    assert compute_historical_failure_urgency(failure_count=10, params=params) == D(1)


def test_compute_historical_failure_urgency_partial() -> None:
    params = ResearchTaskPriorityParameters(historical_failure_reference_count=5)
    assert compute_historical_failure_urgency(failure_count=2, params=params) == D(
        2
    ) / D(5)


def test_compute_historical_failure_urgency_zero() -> None:
    params = ResearchTaskPriorityParameters(historical_failure_reference_count=5)
    assert compute_historical_failure_urgency(failure_count=0, params=params) == D(0)


# --- compute_overall_priority_score -------------------------------------------------


def test_compute_overall_priority_score_worked_example() -> None:
    urgencies = {
        "opportunity_rank": D("0.5"),
        "edge_health": D("0.4"),
        "validation_age": D("0.6"),
        "evidence_freshness": D("0.6"),
        "regime_change": D("0"),
        "historical_failure_count": D("0"),
    }
    params = ResearchTaskPriorityParameters()
    score = compute_overall_priority_score(urgencies=urgencies, weights=params.weights)
    # 0.25*0.5 + 0.20*0.4 + 0.20*0.6 + 0.15*0.6 + 0.10*0 + 0.10*0
    # = 0.125 + 0.08 + 0.12 + 0.09 = 0.415
    assert score == D("0.415")


def test_compute_overall_priority_score_all_zero_is_zero() -> None:
    params = ResearchTaskPriorityParameters()
    urgencies = dict.fromkeys(params.weights, D(0))
    assert compute_overall_priority_score(
        urgencies=urgencies, weights=params.weights
    ) == D(0)


def test_compute_overall_priority_score_all_one_is_one() -> None:
    params = ResearchTaskPriorityParameters()
    urgencies = dict.fromkeys(params.weights, D(1))
    assert compute_overall_priority_score(
        urgencies=urgencies, weights=params.weights
    ) == D(1)


def test_compute_opportunity_rank_urgency_rank_two_is_half() -> None:
    assert compute_opportunity_rank_urgency(rank=2) == D("0.5")


def test_compute_edge_health_urgency_midpoint() -> None:
    assert compute_edge_health_urgency(health_score=D("0.5")) == D("0.5")


def test_compute_historical_failure_urgency_exact_reference_count() -> None:
    params = ResearchTaskPriorityParameters(historical_failure_reference_count=5)
    assert compute_historical_failure_urgency(failure_count=5, params=params) == D(1)


def test_compute_overall_priority_score_bounded_for_partial_urgencies() -> None:
    params = ResearchTaskPriorityParameters()
    urgencies = {
        "opportunity_rank": D("0.3"),
        "edge_health": D("0.9"),
        "validation_age": D("0.1"),
        "evidence_freshness": D("0.5"),
        "regime_change": D("1"),
        "historical_failure_count": D("0.4"),
    }
    score = compute_overall_priority_score(urgencies=urgencies, weights=params.weights)
    assert D(0) <= score <= D(1)
