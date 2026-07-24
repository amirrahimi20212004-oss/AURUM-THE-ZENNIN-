"""`portfolio.decision_authorization.reasons` tests -- pure, no
database.
"""

from datetime import UTC, datetime
from decimal import Decimal

from aurum_core.portfolio.capital_allocation import Allocation
from aurum_core.portfolio.decision_authorization.facts import (
    DecisionAllocationContext,
)
from aurum_core.portfolio.decision_authorization.reasons import (
    KNOWN_DECISION_REASON_TYPES,
    build_decision_reasons,
)
from aurum_core.portfolio.risk_governance import RiskReview
from aurum_core.research.opportunity_ranking import Opportunity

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


def _context(
    *,
    opportunity_id: str,
    normalized_weight: Decimal,
    allocation_score: Decimal = _ZERO,
    edge_health: Decimal = _ZERO,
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
        ranking=None,
    )


def _risk_review(*, assessments: dict[str, Decimal]) -> RiskReview:
    return RiskReview(
        risk_review_id="review-1",
        allocation_set_id="set-1",
        version=1,
        status="approved",
        parameters_version="v1",
        overall_governance_score=D("0.8"),
        assessments=assessments,
        created_at=_NOW,
    )


_ASSESSMENTS = {
    "research_completeness": D("0.9"),
    "allocation_completeness": D("0.8"),
    "risk_approval": D("0.7"),
    "portfolio_stability": D("0.6"),
    "portfolio_diversification": D("0.5"),
    "capital_preservation": D("0.4"),
    "constraint_compliance": D("0.3"),
    "governance_readiness": D("0.2"),
    "decision_confidence": D("0.1"),
}


def test_known_decision_reason_types_has_ten_members() -> None:
    assert len(KNOWN_DECISION_REASON_TYPES) == 10


def test_build_decision_reasons_always_returns_exactly_ten_records() -> None:
    risk_review = _risk_review(assessments={})
    reasons = build_decision_reasons(
        contexts=[], assessments=_ASSESSMENTS, risk_review=risk_review
    )
    assert len(reasons) == 10
    assert {r.reason_type for r in reasons} == KNOWN_DECISION_REASON_TYPES


def test_research_evidence_reason_reuses_research_completeness() -> None:
    risk_review = _risk_review(assessments={})
    reasons = build_decision_reasons(
        contexts=[], assessments=_ASSESSMENTS, risk_review=risk_review
    )
    by_type = {r.reason_type: r for r in reasons}
    assert by_type["research_evidence"].value == _ASSESSMENTS["research_completeness"]


def test_risk_governance_reason_reuses_risk_approval() -> None:
    risk_review = _risk_review(assessments={})
    reasons = build_decision_reasons(
        contexts=[], assessments=_ASSESSMENTS, risk_review=risk_review
    )
    by_type = {r.reason_type: r for r in reasons}
    assert by_type["risk_governance"].value == _ASSESSMENTS["risk_approval"]


def test_constraint_compliance_reason_reuses_constraint_compliance() -> None:
    risk_review = _risk_review(assessments={})
    reasons = build_decision_reasons(
        contexts=[], assessments=_ASSESSMENTS, risk_review=risk_review
    )
    by_type = {r.reason_type: r for r in reasons}
    assert (
        by_type["constraint_compliance"].value == _ASSESSMENTS["constraint_compliance"]
    )


def test_diversification_reason_reuses_portfolio_diversification() -> None:
    risk_review = _risk_review(assessments={})
    reasons = build_decision_reasons(
        contexts=[], assessments=_ASSESSMENTS, risk_review=risk_review
    )
    by_type = {r.reason_type: r for r in reasons}
    assert by_type["diversification"].value == _ASSESSMENTS["portfolio_diversification"]


def test_capital_preservation_reason_reuses_capital_preservation() -> None:
    risk_review = _risk_review(assessments={})
    reasons = build_decision_reasons(
        contexts=[], assessments=_ASSESSMENTS, risk_review=risk_review
    )
    by_type = {r.reason_type: r for r in reasons}
    assert by_type["capital_preservation"].value == _ASSESSMENTS["capital_preservation"]


def test_liquidity_reason_reuses_risk_review_liquidity_assessment() -> None:
    risk_review = _risk_review(assessments={"liquidity": D("0.65")})
    reasons = build_decision_reasons(
        contexts=[], assessments=_ASSESSMENTS, risk_review=risk_review
    )
    by_type = {r.reason_type: r for r in reasons}
    assert by_type["liquidity"].value == D("0.65")


def test_liquidity_reason_defaults_to_zero_when_absent() -> None:
    risk_review = _risk_review(assessments={})
    reasons = build_decision_reasons(
        contexts=[], assessments=_ASSESSMENTS, risk_review=risk_review
    )
    by_type = {r.reason_type: r for r in reasons}
    assert by_type["liquidity"].value == D(0)


def test_opportunity_ranking_reason_reuses_decision_confidence() -> None:
    risk_review = _risk_review(assessments={})
    reasons = build_decision_reasons(
        contexts=[], assessments=_ASSESSMENTS, risk_review=risk_review
    )
    by_type = {r.reason_type: r for r in reasons}
    assert by_type["opportunity_ranking"].value == _ASSESSMENTS["decision_confidence"]


def test_portfolio_health_reason_is_average_of_three_dimensions() -> None:
    risk_review = _risk_review(assessments={})
    reasons = build_decision_reasons(
        contexts=[], assessments=_ASSESSMENTS, risk_review=risk_review
    )
    by_type = {r.reason_type: r for r in reasons}
    expected = (
        _ASSESSMENTS["capital_preservation"]
        + _ASSESSMENTS["portfolio_diversification"]
        + _ASSESSMENTS["portfolio_stability"]
    ) / D(3)
    assert by_type["portfolio_health"].value == expected


def test_edge_health_reason_is_weighted_average_of_component() -> None:
    contexts = [
        _context(opportunity_id="a", normalized_weight=D("0.5"), edge_health=D("0.8")),
        _context(opportunity_id="b", normalized_weight=D("0.5"), edge_health=D("0.4")),
    ]
    risk_review = _risk_review(assessments={})
    reasons = build_decision_reasons(
        contexts=contexts, assessments=_ASSESSMENTS, risk_review=risk_review
    )
    by_type = {r.reason_type: r for r in reasons}
    # 0.5*0.8 + 0.5*0.4 = 0.6
    assert by_type["edge_health"].value == D("0.6")


def test_edge_health_reason_zero_with_no_allocations() -> None:
    risk_review = _risk_review(assessments={})
    reasons = build_decision_reasons(
        contexts=[], assessments=_ASSESSMENTS, risk_review=risk_review
    )
    by_type = {r.reason_type: r for r in reasons}
    assert by_type["edge_health"].value == D(0)


def test_allocation_quality_reason_is_weighted_average_allocation_score() -> None:
    contexts = [
        _context(
            opportunity_id="a", normalized_weight=D("0.5"), allocation_score=D("0.9")
        ),
        _context(
            opportunity_id="b", normalized_weight=D("0.5"), allocation_score=D("0.3")
        ),
    ]
    risk_review = _risk_review(assessments={})
    reasons = build_decision_reasons(
        contexts=contexts, assessments=_ASSESSMENTS, risk_review=risk_review
    )
    by_type = {r.reason_type: r for r in reasons}
    # 0.5*0.9 + 0.5*0.3 = 0.6
    assert by_type["allocation_quality"].value == D("0.6")


def test_every_reason_has_a_nonempty_narrative() -> None:
    risk_review = _risk_review(assessments={"liquidity": D("0.5")})
    contexts = [_context(opportunity_id="a", normalized_weight=D("1"))]
    reasons = build_decision_reasons(
        contexts=contexts, assessments=_ASSESSMENTS, risk_review=risk_review
    )
    for reason in reasons:
        assert reason.narrative.strip()


def test_reasons_order_matches_known_reason_types_declaration_order() -> None:
    risk_review = _risk_review(assessments={})
    reasons = build_decision_reasons(
        contexts=[], assessments=_ASSESSMENTS, risk_review=risk_review
    )
    expected_order = (
        "research_evidence",
        "opportunity_ranking",
        "edge_health",
        "allocation_quality",
        "risk_governance",
        "constraint_compliance",
        "portfolio_health",
        "diversification",
        "liquidity",
        "capital_preservation",
    )
    assert tuple(r.reason_type for r in reasons) == expected_order
