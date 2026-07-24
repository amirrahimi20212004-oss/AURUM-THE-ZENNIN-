"""`portfolio.decision_authorization.scoring` tests -- pure, no
database. Every dataclass involved (`Allocation`, `DecisionAllocationContext`,
`RiskReview`) is hand-constructible without touching Postgres.
"""

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from aurum_core.portfolio.capital_allocation import Allocation
from aurum_core.portfolio.decision_authorization.facts import (
    DecisionAllocationContext,
)
from aurum_core.portfolio.decision_authorization.scoring import (
    KNOWN_DECISION_ASSESSMENT_DIMENSIONS,
    DecisionParameters,
    compute_allocation_completeness,
    compute_base_assessment_scores,
    compute_decision_confidence,
    compute_governance_readiness,
    compute_overall_decision_score,
    compute_research_completeness,
    compute_weighted_allocation_score,
    default_decision_parameters,
    extract_reused_risk_assessments,
)
from aurum_core.portfolio.risk_governance import RiskReview
from aurum_core.research.opportunity_ranking import Opportunity, OpportunityRanking

_NOW = datetime.now(UTC)
D = Decimal
_ZERO = D("0")


def _allocation(
    *,
    opportunity_id: str,
    normalized_weight: Decimal,
    allocation_score: Decimal = _ZERO,
    edge_health: Decimal = _ZERO,
) -> Allocation:
    return Allocation(
        allocation_id=f"{opportunity_id}-alloc",
        allocation_set_id="set-1",
        opportunity_id=opportunity_id,
        edge_id=f"{opportunity_id}-edge",
        rank=1,
        allocation_score=allocation_score,
        recommended_weight=normalized_weight,
        normalized_weight=normalized_weight,
        components={"edge_health": edge_health},
        supporting_explanation_id=None,
        created_at=_NOW,
    )


def _ranking(*, opportunity_id: str, confidence: Decimal) -> OpportunityRanking:
    return OpportunityRanking(
        opportunity_ranking_id=f"{opportunity_id}-ranking",
        opportunity_id=opportunity_id,
        edge_id=f"{opportunity_id}-edge",
        rank=1,
        overall_score=D("0.5"),
        confidence=confidence,
        ranking_version=1,
        evaluation_timestamp=_NOW,
        created_at=_NOW,
    )


def _context(
    *,
    opportunity_id: str,
    normalized_weight: Decimal,
    allocation_score: Decimal = _ZERO,
    edge_health: Decimal = _ZERO,
    confidence: Decimal | None = None,
) -> DecisionAllocationContext:
    return DecisionAllocationContext(
        allocation=_allocation(
            opportunity_id=opportunity_id,
            normalized_weight=normalized_weight,
            allocation_score=allocation_score,
            edge_health=edge_health,
        ),
        opportunity=Opportunity(
            opportunity_id=opportunity_id,
            edge_id=f"{opportunity_id}-edge",
            regime_context=None,
            status="ranked",
            created_at=_NOW,
        ),
        ranking=(
            _ranking(opportunity_id=opportunity_id, confidence=confidence)
            if confidence is not None
            else None
        ),
    )


def _risk_review(
    *, overall_governance_score: Decimal, assessments: dict[str, Decimal]
) -> RiskReview:
    return RiskReview(
        risk_review_id="review-1",
        allocation_set_id="set-1",
        version=1,
        status="approved",
        parameters_version="v1",
        overall_governance_score=overall_governance_score,
        assessments=assessments,
        created_at=_NOW,
    )


# --- DecisionParameters -------------------------------------------------


def test_default_parameters_assessment_weights_sum_to_one() -> None:
    params = default_decision_parameters()
    assert sum(params.assessment_weights.values(), D(0)) == D(1)


def test_default_parameters_version_is_stable_string() -> None:
    assert default_decision_parameters().version == "decision-authorization-v1"


def test_parameters_rejects_empty_assessment_weights() -> None:
    with pytest.raises(ValueError, match="non-empty"):
        DecisionParameters(assessment_weights={})


def test_parameters_rejects_negative_assessment_weight() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        DecisionParameters(
            assessment_weights={"risk_approval": D("-0.1"), "x": D("1.1")}
        )


def test_parameters_rejects_assessment_weights_not_summing_to_one() -> None:
    with pytest.raises(ValueError, match="sum to exactly 1"):
        DecisionParameters(assessment_weights={"risk_approval": D("0.5")})


@pytest.mark.parametrize(
    "field_name", ["research_completeness_floor", "evidence_presence_floor"]
)
def test_parameters_rejects_negative_floor(field_name: str) -> None:
    with pytest.raises(ValueError, match=field_name):
        DecisionParameters(**{field_name: D("-0.1")})  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "field_name", ["research_completeness_floor", "evidence_presence_floor"]
)
def test_parameters_rejects_floor_above_one(field_name: str) -> None:
    with pytest.raises(ValueError, match=field_name):
        DecisionParameters(**{field_name: D("1.5")})  # type: ignore[arg-type]


def test_parameters_rejects_rejection_floor_above_approval_floor() -> None:
    with pytest.raises(ValueError, match="rejection_score_floor"):
        DecisionParameters(
            approval_score_floor=D("0.3"), rejection_score_floor=D("0.5")
        )


def test_parameters_accepts_valid_custom_configuration() -> None:
    params = DecisionParameters(
        approval_score_floor=D("0.8"), rejection_score_floor=D("0.2")
    )
    assert params.approval_score_floor == D("0.8")


def test_known_decision_assessment_dimensions_matches_default_weight_keys() -> None:
    assert (
        set(default_decision_parameters().assessment_weights)
        == KNOWN_DECISION_ASSESSMENT_DIMENSIONS
    )


def test_known_decision_assessment_dimensions_has_nine_members() -> None:
    assert len(KNOWN_DECISION_ASSESSMENT_DIMENSIONS) == 9


# --- compute_research_completeness -------------------------------------------------


def test_research_completeness_vacuous_when_no_allocations() -> None:
    assert compute_research_completeness([]) == D(1)


def test_research_completeness_all_ranked() -> None:
    contexts = [
        _context(opportunity_id="a", normalized_weight=D("0.5"), confidence=D("0.7")),
        _context(opportunity_id="b", normalized_weight=D("0.5"), confidence=D("0.8")),
    ]
    assert compute_research_completeness(contexts) == D(1)


def test_research_completeness_partial() -> None:
    contexts = [
        _context(opportunity_id="a", normalized_weight=D("0.5"), confidence=D("0.7")),
        _context(opportunity_id="b", normalized_weight=D("0.5"), confidence=None),
    ]
    assert compute_research_completeness(contexts) == D("0.5")


# --- compute_allocation_completeness -------------------------------------------------


def test_allocation_completeness_vacuous_when_none_considered() -> None:
    assert compute_allocation_completeness(total_considered=0, total_allocated=0) == D(
        1
    )


def test_allocation_completeness_full() -> None:
    assert compute_allocation_completeness(total_considered=4, total_allocated=4) == D(
        1
    )


def test_allocation_completeness_partial() -> None:
    assert compute_allocation_completeness(total_considered=4, total_allocated=1) == D(
        "0.25"
    )


# --- compute_weighted_allocation_score / compute_decision_confidence -------


def test_weighted_allocation_score_zero_with_no_allocations() -> None:
    assert compute_weighted_allocation_score([], D(0)) == D(0)


def test_weighted_allocation_score_worked_example() -> None:
    contexts = [
        _context(
            opportunity_id="a", normalized_weight=D("0.5"), allocation_score=D("0.8")
        ),
        _context(
            opportunity_id="b", normalized_weight=D("0.5"), allocation_score=D("0.4")
        ),
    ]
    total_weight = D("1.0")
    # 0.5*0.8 + 0.5*0.4 = 0.6
    assert compute_weighted_allocation_score(contexts, total_weight) == D("0.6")


def test_decision_confidence_zero_with_no_allocations() -> None:
    assert compute_decision_confidence([], D(0)) == D(0)


def test_decision_confidence_missing_ranking_contributes_zero() -> None:
    contexts = [
        _context(opportunity_id="a", normalized_weight=D("0.5"), confidence=D("1.0")),
        _context(opportunity_id="b", normalized_weight=D("0.5"), confidence=None),
    ]
    # 0.5*1.0 + 0.5*0 = 0.5
    assert compute_decision_confidence(contexts, D("1.0")) == D("0.5")


# --- compute_governance_readiness -------------------------------------------------


def test_governance_readiness_all_complete() -> None:
    assert compute_governance_readiness(
        research_completeness=D(1),
        allocation_completeness=D(1),
        risk_decision_rendered=True,
    ) == D(1)


def test_governance_readiness_all_incomplete() -> None:
    assert compute_governance_readiness(
        research_completeness=D(0),
        allocation_completeness=D(0),
        risk_decision_rendered=False,
    ) == D(0)


def test_governance_readiness_partial() -> None:
    # (1 + 0 + 1) / 3 = 2/3
    result = compute_governance_readiness(
        research_completeness=D(1),
        allocation_completeness=D(0),
        risk_decision_rendered=True,
    )
    assert result == D(2) / D(3)


# --- extract_reused_risk_assessments -------------------------------------------------


def test_extract_reused_risk_assessments_pulls_four_dimensions() -> None:
    risk_review = _risk_review(
        overall_governance_score=D("0.9"),
        assessments={
            "portfolio_stability": D("0.7"),
            "diversification": D("0.6"),
            "capital_preservation": D("0.5"),
            "constraint_compliance": D("0.4"),
            "leverage": D("1"),
        },
    )
    reused = extract_reused_risk_assessments(risk_review)
    assert reused == {
        "portfolio_stability": D("0.7"),
        "portfolio_diversification": D("0.6"),
        "capital_preservation": D("0.5"),
        "constraint_compliance": D("0.4"),
    }


def test_extract_reused_risk_assessments_defaults_missing_key_to_zero() -> None:
    risk_review = _risk_review(overall_governance_score=D("0.9"), assessments={})
    reused = extract_reused_risk_assessments(risk_review)
    assert all(value == D(0) for value in reused.values())


# --- compute_base_assessment_scores -------------------------------------------------


def test_base_assessment_scores_reuses_risk_approval_directly() -> None:
    risk_review = _risk_review(
        overall_governance_score=D("0.77"),
        assessments={
            "portfolio_stability": D("0.1"),
            "diversification": D("0.2"),
            "capital_preservation": D("0.3"),
            "constraint_compliance": D("0.4"),
        },
    )
    scores = compute_base_assessment_scores(
        contexts=[],
        total_considered=0,
        total_allocated=0,
        risk_review=risk_review,
        risk_decision_rendered=True,
    )
    assert scores["risk_approval"] == D("0.77")
    assert scores["portfolio_stability"] == D("0.1")
    assert scores["portfolio_diversification"] == D("0.2")
    assert scores["capital_preservation"] == D("0.3")
    assert scores["constraint_compliance"] == D("0.4")
    assert scores["research_completeness"] == D(1)
    assert scores["allocation_completeness"] == D(1)
    assert scores["governance_readiness"] == D(1)
    assert scores["decision_confidence"] == D(0)


def test_base_assessment_scores_covers_all_nine_dimensions() -> None:
    risk_review = _risk_review(overall_governance_score=D("0.5"), assessments={})
    scores = compute_base_assessment_scores(
        contexts=[],
        total_considered=0,
        total_allocated=0,
        risk_review=risk_review,
        risk_decision_rendered=False,
    )
    assert set(scores) == KNOWN_DECISION_ASSESSMENT_DIMENSIONS


# --- compute_overall_decision_score -------------------------------------------------


def test_overall_decision_score_all_dimensions_at_one_yields_one() -> None:
    params = default_decision_parameters()
    assessments = {name: D(1) for name in params.assessment_weights}
    assert compute_overall_decision_score(
        assessments=assessments, parameters=params
    ) == D(1)


def test_overall_decision_score_all_dimensions_at_zero_yields_zero() -> None:
    params = default_decision_parameters()
    assessments = {name: D(0) for name in params.assessment_weights}
    assert compute_overall_decision_score(
        assessments=assessments, parameters=params
    ) == D(0)


def test_overall_decision_score_respects_custom_weights() -> None:
    params = DecisionParameters(assessment_weights={"risk_approval": D(1)})
    assessments = {"risk_approval": D("0.7"), "capital_preservation": D("0.2")}
    assert compute_overall_decision_score(
        assessments=assessments, parameters=params
    ) == D("0.7")


def test_overall_decision_score_ignores_assessment_not_in_weights() -> None:
    params = DecisionParameters(assessment_weights={"risk_approval": D(1)})
    assessments = {"risk_approval": D("0.5"), "some_future_dimension": D("0.9")}
    assert compute_overall_decision_score(
        assessments=assessments, parameters=params
    ) == D("0.5")


# --- additional edge cases -------------------------------------------------


def test_research_completeness_all_unranked() -> None:
    contexts = [
        _context(opportunity_id="a", normalized_weight=D("0.5"), confidence=None),
        _context(opportunity_id="b", normalized_weight=D("0.5"), confidence=None),
    ]
    assert compute_research_completeness(contexts) == D(0)


def test_allocation_completeness_zero_when_none_allocated() -> None:
    assert compute_allocation_completeness(total_considered=4, total_allocated=0) == D(
        0
    )


def test_weighted_allocation_score_single_allocation() -> None:
    contexts = [
        _context(
            opportunity_id="a", normalized_weight=D("1"), allocation_score=D("0.6")
        )
    ]
    assert compute_weighted_allocation_score(contexts, D("1")) == D("0.6")


def test_decision_confidence_all_ranked_full_confidence() -> None:
    contexts = [
        _context(opportunity_id="a", normalized_weight=D("0.5"), confidence=D("1")),
        _context(opportunity_id="b", normalized_weight=D("0.5"), confidence=D("1")),
    ]
    assert compute_decision_confidence(contexts, D("1")) == D(1)


def test_governance_readiness_risk_decision_not_rendered_alone() -> None:
    result = compute_governance_readiness(
        research_completeness=D(1),
        allocation_completeness=D(1),
        risk_decision_rendered=False,
    )
    assert result == D(2) / D(3)


def test_extract_reused_risk_assessments_returns_exactly_four_keys() -> None:
    risk_review = _risk_review(overall_governance_score=D("0.5"), assessments={})
    reused = extract_reused_risk_assessments(risk_review)
    assert set(reused) == {
        "portfolio_stability",
        "portfolio_diversification",
        "capital_preservation",
        "constraint_compliance",
    }


def test_base_assessment_scores_risk_decision_not_rendered_lowers_readiness() -> None:
    risk_review = _risk_review(overall_governance_score=D("0.5"), assessments={})
    scores = compute_base_assessment_scores(
        contexts=[],
        total_considered=0,
        total_allocated=0,
        risk_review=risk_review,
        risk_decision_rendered=False,
    )
    assert scores["governance_readiness"] == D(2) / D(3)


def test_parameters_rejects_approval_floor_above_one() -> None:
    with pytest.raises(ValueError, match="approval_score_floor"):
        DecisionParameters(approval_score_floor=D("1.5"), rejection_score_floor=D("0"))
