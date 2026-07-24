"""`portfolio.decision_authorization.conditions` tests -- pure, no
database.
"""

from datetime import UTC, datetime
from decimal import Decimal

from aurum_core.portfolio.capital_allocation import (
    Allocation,
    AllocationSet,
    AllocationSnapshot,
)
from aurum_core.portfolio.decision_authorization.conditions import (
    KNOWN_DECISION_CONDITION_TYPES,
    evaluate_decision_conditions,
)
from aurum_core.portfolio.decision_authorization.facts import (
    DecisionAllocationContext,
    DecisionFacts,
)
from aurum_core.portfolio.decision_authorization.scoring import DecisionParameters
from aurum_core.portfolio.risk_governance import RiskDecision, RiskReview, RiskViolation
from aurum_core.research.opportunity_ranking import Opportunity

_NOW = datetime.now(UTC)
D = Decimal
_ZERO = D("0")

_ASSESSMENTS = {"research_completeness": D("0.9")}
_PARAMS = DecisionParameters()


def _allocation_set(*, status: str = "calculated") -> AllocationSet:
    return AllocationSet(
        allocation_set_id="set-1",
        version=1,
        status=status,  # type: ignore[arg-type]
        parameters_version="v1",
        cash_reserve_weight=D("0.1"),
        total_opportunities_considered=2,
        total_opportunities_allocated=2,
        created_at=_NOW,
    )


def _snapshot() -> AllocationSnapshot:
    return AllocationSnapshot(
        allocation_snapshot_id="snap-1",
        allocation_set_id="set-1",
        total_allocated_weight=D("0.9"),
        cash_reserve_weight=D("0.1"),
        concentration_index=D("0.2"),
        exposure_by_asset={},
        exposure_by_sector={},
        exposure_by_strategy={},
        opportunity_count=2,
        created_at=_NOW,
    )


def _allocation(
    *, opportunity_id: str, supporting_explanation_id: str | None
) -> Allocation:
    return Allocation(
        allocation_id=f"{opportunity_id}-alloc",
        allocation_set_id="set-1",
        opportunity_id=opportunity_id,
        edge_id=f"{opportunity_id}-edge",
        rank=1,
        allocation_score=D("0.5"),
        recommended_weight=D("0.5"),
        normalized_weight=D("0.5"),
        components={},
        supporting_explanation_id=supporting_explanation_id,
        created_at=_NOW,
    )


def _context(
    *, opportunity_id: str, supporting_explanation_id: str | None = None
) -> DecisionAllocationContext:
    return DecisionAllocationContext(
        allocation=_allocation(
            opportunity_id=opportunity_id,
            supporting_explanation_id=supporting_explanation_id,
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


def _risk_review() -> RiskReview:
    return RiskReview(
        risk_review_id="review-1",
        allocation_set_id="set-1",
        version=1,
        status="approved",
        parameters_version="v1",
        overall_governance_score=D("0.8"),
        assessments={},
        created_at=_NOW,
    )


def _risk_decision(*, outcome: str) -> RiskDecision:
    return RiskDecision(
        risk_decision_id="decision-1",
        risk_review_id="review-1",
        outcome=outcome,
        reasoning="test reasoning",
        created_at=_NOW,
    )


def _violation(*, severity: str) -> RiskViolation:
    return RiskViolation(
        risk_violation_id="violation-1",
        risk_review_id="review-1",
        constraint_type="max_position_size",
        observed_value=D("0.5"),
        threshold=D("0.4"),
        severity=severity,
        recommendation="Reduce it.",
        created_at=_NOW,
    )


def _facts(
    *,
    allocation_set_status: str = "calculated",
    contexts: tuple[DecisionAllocationContext, ...] = (),
    snapshot: AllocationSnapshot | None = None,
    risk_decision: RiskDecision | None = None,
    risk_violations: tuple[RiskViolation, ...] = (),
) -> DecisionFacts:
    return DecisionFacts(
        allocation_set=_allocation_set(status=allocation_set_status),
        allocation_contexts=contexts,
        snapshot=snapshot,
        risk_review=_risk_review(),
        risk_decision=risk_decision,
        risk_violations=risk_violations,
    )


def test_known_decision_condition_types_has_six_members() -> None:
    assert len(KNOWN_DECISION_CONDITION_TYPES) == 6


def test_evaluate_conditions_always_returns_exactly_six_records() -> None:
    facts = _facts()
    conditions = evaluate_decision_conditions(
        facts=facts, assessments=_ASSESSMENTS, parameters=_PARAMS
    )
    assert len(conditions) == 6
    assert {c.condition_type for c in conditions} == KNOWN_DECISION_CONDITION_TYPES


def test_risk_review_approved_true_when_outcome_approved() -> None:
    facts = _facts(risk_decision=_risk_decision(outcome="approved"))
    conditions = evaluate_decision_conditions(
        facts=facts, assessments=_ASSESSMENTS, parameters=_PARAMS
    )
    by_type = {c.condition_type: c for c in conditions}
    assert by_type["risk_review_approved"].satisfied is True


def test_risk_review_approved_true_when_outcome_approved_with_warnings() -> None:
    facts = _facts(risk_decision=_risk_decision(outcome="approved_with_warnings"))
    conditions = evaluate_decision_conditions(
        facts=facts, assessments=_ASSESSMENTS, parameters=_PARAMS
    )
    by_type = {c.condition_type: c for c in conditions}
    assert by_type["risk_review_approved"].satisfied is True


def test_risk_review_approved_false_when_outcome_rejected() -> None:
    facts = _facts(risk_decision=_risk_decision(outcome="rejected"))
    conditions = evaluate_decision_conditions(
        facts=facts, assessments=_ASSESSMENTS, parameters=_PARAMS
    )
    by_type = {c.condition_type: c for c in conditions}
    assert by_type["risk_review_approved"].satisfied is False


def test_risk_review_approved_false_when_no_decision_rendered() -> None:
    facts = _facts(risk_decision=None)
    conditions = evaluate_decision_conditions(
        facts=facts, assessments=_ASSESSMENTS, parameters=_PARAMS
    )
    by_type = {c.condition_type: c for c in conditions}
    assert by_type["risk_review_approved"].satisfied is False


def test_no_critical_violations_true_with_no_violations() -> None:
    facts = _facts(risk_violations=())
    conditions = evaluate_decision_conditions(
        facts=facts, assessments=_ASSESSMENTS, parameters=_PARAMS
    )
    by_type = {c.condition_type: c for c in conditions}
    assert by_type["no_critical_violations"].satisfied is True


def test_no_critical_violations_true_with_only_non_critical_violations() -> None:
    facts = _facts(risk_violations=(_violation(severity="medium"),))
    conditions = evaluate_decision_conditions(
        facts=facts, assessments=_ASSESSMENTS, parameters=_PARAMS
    )
    by_type = {c.condition_type: c for c in conditions}
    assert by_type["no_critical_violations"].satisfied is True


def test_no_critical_violations_false_with_a_critical_violation() -> None:
    facts = _facts(risk_violations=(_violation(severity="critical"),))
    conditions = evaluate_decision_conditions(
        facts=facts, assessments=_ASSESSMENTS, parameters=_PARAMS
    )
    by_type = {c.condition_type: c for c in conditions}
    assert by_type["no_critical_violations"].satisfied is False


def test_allocation_published_true_when_status_published() -> None:
    facts = _facts(allocation_set_status="published")
    conditions = evaluate_decision_conditions(
        facts=facts, assessments=_ASSESSMENTS, parameters=_PARAMS
    )
    by_type = {c.condition_type: c for c in conditions}
    assert by_type["allocation_published"].satisfied is True


def test_allocation_published_false_when_status_calculated() -> None:
    facts = _facts(allocation_set_status="calculated")
    conditions = evaluate_decision_conditions(
        facts=facts, assessments=_ASSESSMENTS, parameters=_PARAMS
    )
    by_type = {c.condition_type: c for c in conditions}
    assert by_type["allocation_published"].satisfied is False


def test_research_complete_true_when_at_or_above_floor() -> None:
    facts = _facts()
    assessments = {"research_completeness": D("0.80")}
    conditions = evaluate_decision_conditions(
        facts=facts, assessments=assessments, parameters=_PARAMS
    )
    by_type = {c.condition_type: c for c in conditions}
    assert by_type["research_complete"].satisfied is True


def test_research_complete_false_when_below_floor() -> None:
    facts = _facts()
    assessments = {"research_completeness": D("0.79")}
    conditions = evaluate_decision_conditions(
        facts=facts, assessments=assessments, parameters=_PARAMS
    )
    by_type = {c.condition_type: c for c in conditions}
    assert by_type["research_complete"].satisfied is False


def test_required_evidence_present_vacuous_true_with_no_allocations() -> None:
    facts = _facts(contexts=())
    conditions = evaluate_decision_conditions(
        facts=facts, assessments=_ASSESSMENTS, parameters=_PARAMS
    )
    by_type = {c.condition_type: c for c in conditions}
    assert by_type["required_evidence_present"].satisfied is True


def test_required_evidence_present_true_when_all_allocations_have_evidence() -> None:
    contexts = (
        _context(opportunity_id="a", supporting_explanation_id="exp-1"),
        _context(opportunity_id="b", supporting_explanation_id="exp-2"),
    )
    facts = _facts(contexts=contexts)
    conditions = evaluate_decision_conditions(
        facts=facts, assessments=_ASSESSMENTS, parameters=_PARAMS
    )
    by_type = {c.condition_type: c for c in conditions}
    assert by_type["required_evidence_present"].satisfied is True


def test_required_evidence_present_false_when_below_floor() -> None:
    contexts = (
        _context(opportunity_id="a", supporting_explanation_id=None),
        _context(opportunity_id="b", supporting_explanation_id=None),
    )
    facts = _facts(contexts=contexts)
    conditions = evaluate_decision_conditions(
        facts=facts, assessments=_ASSESSMENTS, parameters=_PARAMS
    )
    by_type = {c.condition_type: c for c in conditions}
    assert by_type["required_evidence_present"].satisfied is False


def test_required_evidence_present_respects_custom_floor() -> None:
    contexts = (
        _context(opportunity_id="a", supporting_explanation_id="exp-1"),
        _context(opportunity_id="b", supporting_explanation_id=None),
    )
    facts = _facts(contexts=contexts)
    lenient = DecisionParameters(evidence_presence_floor=D("0.5"))
    conditions = evaluate_decision_conditions(
        facts=facts, assessments=_ASSESSMENTS, parameters=lenient
    )
    by_type = {c.condition_type: c for c in conditions}
    assert by_type["required_evidence_present"].satisfied is True


def test_governance_complete_true_with_decision_and_snapshot() -> None:
    facts = _facts(
        risk_decision=_risk_decision(outcome="approved"), snapshot=_snapshot()
    )
    conditions = evaluate_decision_conditions(
        facts=facts, assessments=_ASSESSMENTS, parameters=_PARAMS
    )
    by_type = {c.condition_type: c for c in conditions}
    assert by_type["governance_complete"].satisfied is True


def test_governance_complete_false_without_risk_decision() -> None:
    facts = _facts(risk_decision=None, snapshot=_snapshot())
    conditions = evaluate_decision_conditions(
        facts=facts, assessments=_ASSESSMENTS, parameters=_PARAMS
    )
    by_type = {c.condition_type: c for c in conditions}
    assert by_type["governance_complete"].satisfied is False


def test_governance_complete_false_without_snapshot() -> None:
    facts = _facts(risk_decision=_risk_decision(outcome="approved"), snapshot=None)
    conditions = evaluate_decision_conditions(
        facts=facts, assessments=_ASSESSMENTS, parameters=_PARAMS
    )
    by_type = {c.condition_type: c for c in conditions}
    assert by_type["governance_complete"].satisfied is False


def test_every_condition_has_a_nonempty_detail() -> None:
    facts = _facts(
        risk_decision=_risk_decision(outcome="approved"), snapshot=_snapshot()
    )
    conditions = evaluate_decision_conditions(
        facts=facts, assessments=_ASSESSMENTS, parameters=_PARAMS
    )
    for condition in conditions:
        assert condition.detail.strip()
