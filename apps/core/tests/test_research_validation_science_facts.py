"""`research.validation_science.facts.gather_validation_target_context`
tests. Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.research.edge_lifecycle import record_health_evaluation, register_edge
from aurum_core.research.opportunity_ranking import (
    evaluate_opportunity,
    rank_opportunities,
    register_opportunity,
)
from aurum_core.research.validation_science.facts import (
    KNOWN_VALIDATION_TARGET_TYPES,
    ValidationEvidenceInput,
    gather_validation_target_context,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


_EDGE_ID = _id("facts-edge")
register_edge(edge_id=_EDGE_ID, edge_type="correlation", at=_NOW)
record_health_evaluation(
    edge_id=_EDGE_ID,
    confidence=D("0.6"),
    stability=D("0.6"),
    regime_consistency=D("0.6"),
    at=_NOW,
)

_EDGE_ID_NO_HEALTH = _id("facts-edge-no-health")
register_edge(edge_id=_EDGE_ID_NO_HEALTH, edge_type="correlation", at=_NOW)

_OPPORTUNITY_EDGE_ID = _id("facts-opp-edge")
register_edge(edge_id=_OPPORTUNITY_EDGE_ID, edge_type="correlation", at=_NOW)
record_health_evaluation(
    edge_id=_OPPORTUNITY_EDGE_ID,
    confidence=D("0.6"),
    stability=D("0.6"),
    regime_consistency=D("0.6"),
    at=_NOW,
)
_OPPORTUNITY_ID = _id("facts-opp")
register_opportunity(
    opportunity_id=_OPPORTUNITY_ID, edge_id=_OPPORTUNITY_EDGE_ID, at=_NOW
)
evaluate_opportunity(opportunity_id=_OPPORTUNITY_ID, at=_NOW)
rank_opportunities(at=_NOW)

_OPPORTUNITY_ID_UNRANKED = _id("facts-opp-unranked")
register_opportunity(
    opportunity_id=_OPPORTUNITY_ID_UNRANKED, edge_id=_OPPORTUNITY_EDGE_ID, at=_NOW
)


def test_known_validation_target_types_has_four_entries() -> None:
    assert len(KNOWN_VALIDATION_TARGET_TYPES) == 4


def test_known_validation_target_types_content() -> None:
    assert {
        "edge",
        "opportunity",
        "hypothesis",
        "portfolio_recommendation",
    } == KNOWN_VALIDATION_TARGET_TYPES


def test_gather_context_raises_value_error_for_unknown_target_type() -> None:
    with pytest.raises(ValueError, match="target_type"):
        gather_validation_target_context(target_type="not_a_type", target_id="whatever")


def test_gather_context_raises_lookup_error_for_unknown_edge() -> None:
    with pytest.raises(LookupError):
        gather_validation_target_context(
            target_type="edge", target_id=f"nonexistent-{uuid4().hex[:12]}"
        )


def test_gather_context_raises_lookup_error_for_unknown_opportunity() -> None:
    with pytest.raises(LookupError):
        gather_validation_target_context(
            target_type="opportunity", target_id=f"nonexistent-{uuid4().hex[:12]}"
        )


def test_gather_context_edge_returns_matching_edge() -> None:
    context = gather_validation_target_context(target_type="edge", target_id=_EDGE_ID)
    assert context.edge is not None
    assert context.edge.edge_id == _EDGE_ID


def test_gather_context_edge_returns_latest_health() -> None:
    context = gather_validation_target_context(target_type="edge", target_id=_EDGE_ID)
    assert context.edge_health is not None
    assert context.edge_health.edge_id == _EDGE_ID


def test_gather_context_edge_health_is_none_when_never_evaluated() -> None:
    context = gather_validation_target_context(
        target_type="edge", target_id=_EDGE_ID_NO_HEALTH
    )
    assert context.edge is not None
    assert context.edge_health is None


def test_gather_context_edge_leaves_opportunity_fields_none() -> None:
    context = gather_validation_target_context(target_type="edge", target_id=_EDGE_ID)
    assert context.opportunity is None
    assert context.opportunity_ranking is None


def test_gather_context_opportunity_returns_matching_opportunity() -> None:
    context = gather_validation_target_context(
        target_type="opportunity", target_id=_OPPORTUNITY_ID
    )
    assert context.opportunity is not None
    assert context.opportunity.opportunity_id == _OPPORTUNITY_ID


def test_gather_context_opportunity_returns_latest_ranking() -> None:
    context = gather_validation_target_context(
        target_type="opportunity", target_id=_OPPORTUNITY_ID
    )
    assert context.opportunity_ranking is not None
    assert context.opportunity_ranking.opportunity_id == _OPPORTUNITY_ID


def test_gather_context_opportunity_ranking_is_none_when_never_ranked() -> None:
    context = gather_validation_target_context(
        target_type="opportunity", target_id=_OPPORTUNITY_ID_UNRANKED
    )
    assert context.opportunity is not None
    assert context.opportunity_ranking is None


def test_gather_context_opportunity_leaves_edge_fields_none() -> None:
    context = gather_validation_target_context(
        target_type="opportunity", target_id=_OPPORTUNITY_ID
    )
    assert context.edge is None
    assert context.edge_health is None


def test_gather_context_hypothesis_is_opaque_and_never_raises() -> None:
    context = gather_validation_target_context(
        target_type="hypothesis", target_id="any-hypothesis-id"
    )
    assert context.target_type == "hypothesis"
    assert context.target_id == "any-hypothesis-id"
    assert context.edge is None
    assert context.opportunity is None


def test_gather_context_portfolio_recommendation_is_opaque_and_never_raises() -> None:
    context = gather_validation_target_context(
        target_type="portfolio_recommendation", target_id="any-recommendation-id"
    )
    assert context.target_type == "portfolio_recommendation"
    assert context.edge is None
    assert context.opportunity is None


def test_validation_evidence_input_defaults_are_empty() -> None:
    evidence = ValidationEvidenceInput()
    assert evidence.in_sample_returns == ()
    assert evidence.out_of_sample_returns == ()
    assert evidence.regime_labels == ()
    assert evidence.instrument_labels == ()
    assert evidence.parameter_values == ()
    assert evidence.trial_count == 1
    assert evidence.survivorship_safe is True
    assert evidence.look_ahead_safe is True
    assert evidence.selection_safe is True
    assert evidence.optimisation_safe is True
    assert evidence.publication_safe is True
    assert evidence.walk_forward_start is None
    assert evidence.walk_forward_end is None
    assert evidence.baseline_health_score is None
    assert evidence.current_health_score is None
    assert evidence.capacity_notional is None
    assert evidence.market_exposure_fraction is None
    assert evidence.liquidity_robustness_score is None
    assert evidence.execution_robustness_score is None
