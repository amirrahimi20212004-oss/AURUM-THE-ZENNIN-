"""`research.opportunity_ranking.evaluation.evaluate_opportunity` tests.
Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.research.edge_lifecycle import (
    EdgeLifecycleParameters,
    add_edge_evidence,
    register_edge,
    retire_edge,
)
from aurum_core.research.edge_lifecycle import (
    record_health_evaluation as record_edge_health,
)
from aurum_core.research.opportunity_ranking.evaluation import evaluate_opportunity
from aurum_core.research.opportunity_ranking.lifecycle import OpportunityRankingError
from aurum_core.research.opportunity_ranking.opportunities import register_opportunity
from aurum_core.research.opportunity_ranking.repository import (
    assemble_opportunity,
    get_opportunity_score_for_opportunity,
    list_opportunity_lifecycle_events,
)
from aurum_core.research.opportunity_ranking.scoring import OpportunityRankingParameters

_NOW = datetime.now(UTC)
D = Decimal


def _id(prefix: str = "opp-orank-eval-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _new_edge_with_health(
    *,
    created_at: datetime = _NOW,
    regime_context: str | None = None,
    confidence: Decimal | None = None,
    stability: Decimal | None = None,
    regime_consistency: Decimal | None = None,
    health_at: datetime = _NOW,
    evidence_count: int = 1,
) -> str:
    resolved_confidence = confidence if confidence is not None else D("0.8")
    resolved_stability = stability if stability is not None else D("0.7")
    resolved_regime_consistency = (
        regime_consistency if regime_consistency is not None else D("0.6")
    )
    edge_id = _id("edge")
    register_edge(
        edge_id=edge_id,
        edge_type="correlation",
        at=created_at,
        regime_context=regime_context,
    )
    for i in range(evidence_count):
        add_edge_evidence(
            edge_id=edge_id,
            analysis_type="correlation",
            analysis_reference=f"ref-{i}",
            at=created_at,
        )
    record_edge_health(
        edge_id=edge_id,
        confidence=resolved_confidence,
        stability=resolved_stability,
        regime_consistency=resolved_regime_consistency,
        at=health_at,
    )
    return edge_id


def _new_pending_opportunity(edge_id: str, *, at: datetime = _NOW) -> str:
    opportunity_id = _id()
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=at)
    return opportunity_id


# --- basic behaviour -------------------------------------------------


def test_evaluate_opportunity_creates_score_row() -> None:
    edge_id = _new_edge_with_health()
    opportunity_id = _new_pending_opportunity(edge_id)
    score = evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    assert score.opportunity_id == opportunity_id
    assert score.created_at == _NOW
    assert D(0) <= score.overall_score <= D(1)


def test_evaluate_opportunity_advances_status_to_evaluated() -> None:
    edge_id = _new_edge_with_health()
    opportunity_id = _new_pending_opportunity(edge_id)
    evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    assert assemble_opportunity(opportunity_id).status == "evaluated"


def test_evaluate_opportunity_fires_opportunity_evaluated_event() -> None:
    edge_id = _new_edge_with_health()
    opportunity_id = _new_pending_opportunity(edge_id)
    score = evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    history = list_opportunity_lifecycle_events(opportunity_id)
    evaluated_events = [e for e in history if e.kind == "OpportunityEvaluated"]
    assert len(evaluated_events) == 1
    assert (
        evaluated_events[0].payload["opportunity_score_id"]
        == score.opportunity_score_id
    )


def test_evaluate_opportunity_reads_edge_health_directly() -> None:
    edge_id = _new_edge_with_health(confidence=D("0.9"), stability=D("0.5"))
    opportunity_id = _new_pending_opportunity(edge_id)
    score = evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    assert score.components["statistical_confidence"] == D("0.9")
    assert score.components["relationship_stability"] == D("0.5")


def test_evaluate_opportunity_computes_evidence_count_score() -> None:
    edge_id = _new_edge_with_health(evidence_count=5)
    opportunity_id = _new_pending_opportunity(edge_id)
    params = OpportunityRankingParameters(evidence_count_reference=5)
    score = evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW, params=params)
    assert score.components["evidence_count"] == D(1)


def test_evaluate_opportunity_computes_historical_persistence_score() -> None:
    created_at = _NOW - timedelta(days=45)
    edge_id = _new_edge_with_health(created_at=created_at, health_at=_NOW)
    opportunity_id = _new_pending_opportunity(edge_id)
    params = OpportunityRankingParameters(persistence_reference_days=D(90))
    score = evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW, params=params)
    assert score.components["historical_persistence"] == D("0.5")


def test_evaluate_opportunity_persists_weights_alongside_components() -> None:
    edge_id = _new_edge_with_health()
    opportunity_id = _new_pending_opportunity(edge_id)
    params = OpportunityRankingParameters()
    score = evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW, params=params)
    assert score.weights == params.weights


def test_evaluate_opportunity_generates_id_when_none_supplied() -> None:
    edge_id = _new_edge_with_health()
    opportunity_id = _new_pending_opportunity(edge_id)
    score = evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    assert score.opportunity_score_id


# --- regime compatibility branches -------------------------------------------------


def test_evaluate_opportunity_regime_compatibility_full_when_edge_agnostic() -> None:
    edge_id = _new_edge_with_health(regime_context=None)
    opportunity_id = _new_pending_opportunity(edge_id)
    score = evaluate_opportunity(
        opportunity_id=opportunity_id, at=_NOW, current_regime_classification="trending"
    )
    assert score.components["regime_compatibility"] == D(1)


def test_evaluate_opportunity_regime_compatibility_neutral_when_current_unknown() -> (
    None
):
    edge_id = _new_edge_with_health(regime_context="trending")
    opportunity_id = _new_pending_opportunity(edge_id)
    score = evaluate_opportunity(
        opportunity_id=opportunity_id, at=_NOW, current_regime_classification=None
    )
    assert score.components["regime_compatibility"] == D("0.5")


def test_evaluate_opportunity_regime_compatibility_full_on_match() -> None:
    edge_id = _new_edge_with_health(regime_context="trending")
    opportunity_id = _new_pending_opportunity(edge_id)
    score = evaluate_opportunity(
        opportunity_id=opportunity_id, at=_NOW, current_regime_classification="trending"
    )
    assert score.components["regime_compatibility"] == D(1)


def test_evaluate_opportunity_regime_compatibility_zero_on_mismatch() -> None:
    edge_id = _new_edge_with_health(regime_context="trending")
    opportunity_id = _new_pending_opportunity(edge_id)
    score = evaluate_opportunity(
        opportunity_id=opportunity_id,
        at=_NOW,
        current_regime_classification="range_bound",
    )
    assert score.components["regime_compatibility"] == D(0)


# --- rejection paths -------------------------------------------------


def test_evaluate_opportunity_raises_lookup_error_for_unknown_opportunity() -> None:
    with pytest.raises(LookupError):
        evaluate_opportunity(opportunity_id=_id("unknown"), at=_NOW)


def test_evaluate_opportunity_rejects_non_pending_opportunity() -> None:
    edge_id = _new_edge_with_health()
    opportunity_id = _new_pending_opportunity(edge_id)
    evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    with pytest.raises(OpportunityRankingError):
        evaluate_opportunity(
            opportunity_id=opportunity_id, at=_NOW + timedelta(seconds=1)
        )


def test_evaluate_opportunity_rejects_retired_edge() -> None:
    edge_id = _new_edge_with_health()
    opportunity_id = _new_pending_opportunity(edge_id)
    retire_edge(edge_id=edge_id, at=_NOW, reason="done")
    with pytest.raises(OpportunityRankingError):
        evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)


def test_evaluate_opportunity_rejects_edge_with_no_recorded_health() -> None:
    edge_id = _id("edge-no-health")
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    opportunity_id = _new_pending_opportunity(edge_id)
    with pytest.raises(ValueError, match="no recorded EdgeHealth"):
        evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)


def test_evaluate_opportunity_rejects_additional_components_colliding_with_standard_keys() -> (
    None
):
    edge_id = _new_edge_with_health()
    opportunity_id = _new_pending_opportunity(edge_id)
    with pytest.raises(ValueError, match="must not collide"):
        evaluate_opportunity(
            opportunity_id=opportunity_id,
            at=_NOW,
            additional_components={"edge_health": D("0.5")},
        )


def test_evaluate_opportunity_rejects_component_weight_key_mismatch() -> None:
    edge_id = _new_edge_with_health()
    opportunity_id = _new_pending_opportunity(edge_id)
    params = OpportunityRankingParameters(
        weights={"edge_health": D("0.5"), "statistical_confidence": D("0.5")}
    )
    with pytest.raises(ValueError, match="must exactly match"):
        evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW, params=params)


# --- additional_components extensibility -------------------------------------------------


def test_evaluate_opportunity_accepts_additional_components_for_future_inputs() -> None:
    edge_id = _new_edge_with_health()
    opportunity_id = _new_pending_opportunity(edge_id)
    base_weights = OpportunityRankingParameters().weights
    extended_weights = {
        **{k: v / D(2) for k, v in base_weights.items()},
        "my_new_input": D(0),
    }
    # Rebalance so the sum stays exactly 1: halve every default weight
    # and give the remainder to the new input.
    remainder = D(1) - sum(extended_weights.values(), D(0))
    extended_weights["my_new_input"] = remainder
    params = OpportunityRankingParameters(weights=extended_weights)
    score = evaluate_opportunity(
        opportunity_id=opportunity_id,
        at=_NOW,
        additional_components={"my_new_input": D("0.9")},
        params=params,
    )
    assert score.components["my_new_input"] == D("0.9")
    assert score.weights["my_new_input"] == remainder


def test_evaluate_opportunity_rejects_additional_component_out_of_bounds() -> None:
    edge_id = _new_edge_with_health()
    opportunity_id = _new_pending_opportunity(edge_id)
    base_weights = OpportunityRankingParameters().weights
    extended_weights = {**base_weights, "my_new_input": D("0.1")}
    total = sum(extended_weights.values(), D(0))
    extended_weights["edge_health"] += D(1) - total
    params = OpportunityRankingParameters(weights=extended_weights)
    with pytest.raises(ValueError, match="between 0 and 1"):
        evaluate_opportunity(
            opportunity_id=opportunity_id,
            at=_NOW,
            additional_components={"my_new_input": D("1.5")},
            params=params,
        )


# --- supersession -------------------------------------------------


def test_evaluate_opportunity_supersedes_prior_evaluated_opportunity_for_same_edge() -> (
    None
):
    edge_id = _new_edge_with_health()
    first_id = _new_pending_opportunity(edge_id, at=_NOW)
    evaluate_opportunity(opportunity_id=first_id, at=_NOW)
    assert assemble_opportunity(first_id).status == "evaluated"

    second_id = _new_pending_opportunity(edge_id, at=_NOW + timedelta(seconds=1))
    evaluate_opportunity(opportunity_id=second_id, at=_NOW + timedelta(seconds=1))

    assert assemble_opportunity(first_id).status == "superseded"
    assert assemble_opportunity(second_id).status == "evaluated"


def test_evaluate_opportunity_supersedes_prior_ranked_opportunity_for_same_edge() -> (
    None
):
    from aurum_core.research.opportunity_ranking.ranking_pass import rank_opportunities

    edge_id = _new_edge_with_health()
    first_id = _new_pending_opportunity(edge_id, at=_NOW)
    evaluate_opportunity(opportunity_id=first_id, at=_NOW)
    rank_opportunities(at=_NOW)
    assert assemble_opportunity(first_id).status == "ranked"

    second_id = _new_pending_opportunity(edge_id, at=_NOW + timedelta(seconds=1))
    evaluate_opportunity(opportunity_id=second_id, at=_NOW + timedelta(seconds=1))
    assert assemble_opportunity(first_id).status == "superseded"


def test_evaluate_opportunity_fires_opportunity_superseded_with_new_id_in_payload() -> (
    None
):
    edge_id = _new_edge_with_health()
    first_id = _new_pending_opportunity(edge_id, at=_NOW)
    evaluate_opportunity(opportunity_id=first_id, at=_NOW)
    second_id = _new_pending_opportunity(edge_id, at=_NOW + timedelta(seconds=1))
    evaluate_opportunity(opportunity_id=second_id, at=_NOW + timedelta(seconds=1))

    history = list_opportunity_lifecycle_events(first_id)
    superseded_events = [e for e in history if e.kind == "OpportunitySuperseded"]
    assert len(superseded_events) == 1
    assert superseded_events[0].payload == {"superseded_by_opportunity_id": second_id}


def test_evaluate_opportunity_does_not_supersede_pending_sibling() -> None:
    edge_id = _new_edge_with_health()
    pending_sibling_id = _new_pending_opportunity(edge_id, at=_NOW)
    evaluated_id = _new_pending_opportunity(edge_id, at=_NOW + timedelta(seconds=1))
    evaluate_opportunity(opportunity_id=evaluated_id, at=_NOW + timedelta(seconds=1))
    assert assemble_opportunity(pending_sibling_id).status == "pending"


def test_evaluate_opportunity_does_not_supersede_opportunities_for_different_edges() -> (
    None
):
    edge_a = _new_edge_with_health()
    edge_b = _new_edge_with_health()
    opportunity_a = _new_pending_opportunity(edge_a, at=_NOW)
    evaluate_opportunity(opportunity_id=opportunity_a, at=_NOW)

    opportunity_b = _new_pending_opportunity(edge_b, at=_NOW + timedelta(seconds=1))
    evaluate_opportunity(opportunity_id=opportunity_b, at=_NOW + timedelta(seconds=1))
    assert assemble_opportunity(opportunity_a).status == "evaluated"


def test_evaluate_opportunity_no_supersession_when_no_prior_current_exists() -> None:
    edge_id = _new_edge_with_health()
    opportunity_id = _new_pending_opportunity(edge_id)
    evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    history = list_opportunity_lifecycle_events(opportunity_id)
    assert not any(e.kind == "OpportunitySuperseded" for e in history)


# --- helper reuse from edge_lifecycle -------------------------------------------------


def test_evaluate_opportunity_get_opportunity_score_for_opportunity_returns_none_before_evaluation() -> (
    None
):
    edge_id = _new_edge_with_health()
    opportunity_id = _new_pending_opportunity(edge_id)
    assert get_opportunity_score_for_opportunity(opportunity_id) is None


def test_evaluate_opportunity_get_opportunity_score_for_opportunity_returns_score_after() -> (
    None
):
    edge_id = _new_edge_with_health()
    opportunity_id = _new_pending_opportunity(edge_id)
    score = evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    fetched = get_opportunity_score_for_opportunity(opportunity_id)
    assert fetched is not None
    assert fetched.opportunity_score_id == score.opportunity_score_id


def test_edge_lifecycle_parameters_still_importable_alongside_opportunity_ranking() -> (
    None
):
    """Smoke check that both modules' own parameter classes coexist
    without collision."""
    assert EdgeLifecycleParameters().min_evidence_count == 2


# --- additional coverage -------------------------------------------------


def test_evaluate_opportunity_accepts_custom_opportunity_score_id() -> None:
    edge_id = _new_edge_with_health()
    opportunity_id = _new_pending_opportunity(edge_id)
    score_id = _id("custom-score")
    score = evaluate_opportunity(
        opportunity_id=opportunity_id, at=_NOW, opportunity_score_id=score_id
    )
    assert score.opportunity_score_id == score_id


def test_evaluate_opportunity_evidence_count_score_zero_with_no_evidence() -> None:
    edge_id = _id("edge-no-evidence")
    from aurum_core.research.edge_lifecycle import register_edge as _reg

    _reg(edge_id=edge_id, edge_type="correlation", at=_NOW)
    record_edge_health(
        edge_id=edge_id,
        confidence=D("0.7"),
        stability=D("0.7"),
        regime_consistency=D("0.6"),
        at=_NOW,
    )
    opportunity_id = _new_pending_opportunity(edge_id)
    score = evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    assert score.components["evidence_count"] == D(0)


def test_evaluate_opportunity_evidence_count_score_saturates_with_many_evidence() -> (
    None
):
    edge_id = _new_edge_with_health(evidence_count=20)
    opportunity_id = _new_pending_opportunity(edge_id)
    params = OpportunityRankingParameters(evidence_count_reference=5)
    score = evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW, params=params)
    assert score.components["evidence_count"] == D(1)


def test_evaluate_opportunity_overall_score_matches_manual_computation() -> None:
    edge_id = _new_edge_with_health(
        created_at=_NOW - timedelta(days=90),
        confidence=D("0.8"),
        stability=D("0.6"),
        health_at=_NOW,
        evidence_count=5,
        regime_context="trending",
    )
    opportunity_id = _new_pending_opportunity(edge_id)
    params = OpportunityRankingParameters(
        evidence_count_reference=5,
        validation_frequency_reference=D("0.1"),
        persistence_reference_days=D(90),
    )
    score = evaluate_opportunity(
        opportunity_id=opportunity_id,
        at=_NOW,
        current_regime_classification="trending",
        params=params,
    )
    manual = sum((params.weights[k] * v for k, v in score.components.items()), D(0))
    assert score.overall_score == manual
    assert score.components["evidence_count"] == D(1)
    assert score.components["historical_persistence"] == D(1)
    assert score.components["regime_compatibility"] == D(1)


def test_evaluate_opportunity_all_components_within_zero_one_bounds() -> None:
    edge_id = _new_edge_with_health()
    opportunity_id = _new_pending_opportunity(edge_id)
    score = evaluate_opportunity(
        opportunity_id=opportunity_id, at=_NOW, current_regime_classification=None
    )
    for name, value in score.components.items():
        assert D(0) <= value <= D(1), f"{name}={value} out of bounds"


def test_evaluate_opportunity_uses_default_params_when_none_supplied() -> None:
    edge_id = _new_edge_with_health()
    opportunity_id = _new_pending_opportunity(edge_id)
    score = evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    assert score.weights == OpportunityRankingParameters().weights
