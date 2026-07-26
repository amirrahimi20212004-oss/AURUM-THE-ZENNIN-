"""Shared, hand-built `OperatorFacts`/entity constructors for
`operator.operator_intelligence` pure unit tests -- no DB round-trip
needed, since every consumed dataclass (`Edge`, `Opportunity`, ...) is
plain and directly constructible. Mirrors `tests/support/fixture_risk
.py`'s own shared-fixture precedent.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from aurum_core.common.rng import SeededRng
from aurum_core.operator.operator_intelligence.facts import (
    OperatorEvidenceInput,
    OperatorFacts,
)
from aurum_core.portfolio.capital_allocation import Allocation, AllocationSet
from aurum_core.portfolio.capital_allocation import (
    register_allocation_set as _register_allocation_set,
)
from aurum_core.portfolio.decision_authorization import Decision
from aurum_core.portfolio.decision_authorization import (
    DecisionParameters as _DecisionParameters,
)
from aurum_core.portfolio.decision_authorization import (
    publish_decision as _publish_decision,
)
from aurum_core.portfolio.decision_authorization import (
    register_decision as _register_decision,
)
from aurum_core.portfolio.risk_governance import RiskDecision, RiskReview, RiskViolation
from aurum_core.portfolio.risk_governance import (
    RiskGovernanceParameters as _RiskGovernanceParameters,
)
from aurum_core.portfolio.risk_governance import (
    register_risk_review as _register_risk_review,
)
from aurum_core.research.edge_lifecycle import Edge, EdgeHealth
from aurum_core.research.edge_lifecycle import (
    record_health_evaluation as _record_health_evaluation,
)
from aurum_core.research.edge_lifecycle import register_edge as _register_edge
from aurum_core.research.opportunity_ranking import Opportunity, OpportunityRanking
from aurum_core.research.opportunity_ranking import (
    evaluate_opportunity as _evaluate_opportunity,
)
from aurum_core.research.opportunity_ranking import (
    rank_opportunities as _rank_opportunities,
)
from aurum_core.research.opportunity_ranking import (
    register_opportunity as _register_opportunity,
)
from aurum_core.research.validation_science import (
    ValidationEvidenceInput as _ValidationEvidenceInput,
)
from aurum_core.research.validation_science import ValidationStudy
from aurum_core.research.validation_science import (
    register_validation_study as _register_validation_study,
)

D = Decimal
NOW = datetime.now(UTC)

_LENIENT_RISK_PARAMETERS = _RiskGovernanceParameters(
    capital_preservation_ceiling=D("1"),
    max_portfolio_drawdown_ceiling=D("1"),
    max_position_size_ceiling=D("1"),
    max_sector_exposure_ceiling=D("1"),
    max_asset_exposure_ceiling=D("1"),
    max_strategy_exposure_ceiling=D("1"),
    max_correlated_exposure_ceiling=D("1"),
    max_portfolio_volatility_ceiling=D("1"),
    max_leverage_ceiling=D("1"),
    cash_reserve_requirement_floor=D("0"),
    liquidity_requirement_floor=D("0"),
    risk_budget_ceiling=D("1"),
    concentration_threshold_ceiling=D("1"),
    approval_score_floor=D("0"),
    rejection_score_floor=D("0"),
)

_LENIENT_DECISION_PARAMETERS = _DecisionParameters(
    research_completeness_floor=D("0"),
    evidence_presence_floor=D("0"),
    approval_score_floor=D("0"),
    rejection_score_floor=D("0"),
)

_STRONG_RETURNS = tuple(
    D(v) for v in ["1", "0.8", "1.2", "0.9", "1.1", "1.0", "0.95", "1.05"]
)


def new_id(prefix: str = "test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def make_edge(
    *, edge_id: str | None = None, regime_context: str | None = "trend"
) -> Edge:
    return Edge(
        edge_id=edge_id or new_id("edge"),
        edge_type="correlation",
        regime_context=regime_context,
        status="active",
        created_at=NOW,
    )


def make_opportunity(
    *,
    opportunity_id: str | None = None,
    edge_id: str,
    regime_context: str | None = "trend",
) -> Opportunity:
    return Opportunity(
        opportunity_id=opportunity_id or new_id("opp"),
        edge_id=edge_id,
        regime_context=regime_context,
        status="ranked",
        created_at=NOW,
    )


def make_ranking(
    *, opportunity_id: str, edge_id: str, confidence: Decimal | None = None
) -> OpportunityRanking:
    resolved_confidence = confidence if confidence is not None else D("0.7")
    return OpportunityRanking(
        opportunity_ranking_id=new_id("rank"),
        opportunity_id=opportunity_id,
        edge_id=edge_id,
        rank=1,
        overall_score=D("0.8"),
        confidence=resolved_confidence,
        ranking_version=1,
        evaluation_timestamp=NOW,
        created_at=NOW,
    )


def make_edge_health(
    *, edge_id: str, health_score: Decimal | None = None
) -> EdgeHealth:
    resolved_health_score = health_score if health_score is not None else D("0.7")
    return EdgeHealth(
        edge_health_id=new_id("health"),
        edge_id=edge_id,
        health_score=resolved_health_score,
        confidence=D("0.7"),
        stability=D("0.7"),
        durability=D("0.7"),
        regime_consistency=D("0.7"),
        supporting_evidence_count=5,
        last_validation=NOW,
        version=1,
        created_at=NOW,
    )


def make_validation_study(
    *, target_id: str, outcome: str = "validated"
) -> ValidationStudy:
    return ValidationStudy(
        validation_study_id=new_id("val"),
        target_type="opportunity",
        target_id=target_id,
        version=1,
        status=outcome,  # type: ignore[arg-type]
        parameters_version="v1",
        overall_validation_score=D("0.8"),
        assessments={},
        outcome=outcome,
        reasoning="test reasoning",
        created_at=NOW,
    )


def make_allocation_set(*, status: str = "published") -> AllocationSet:
    return AllocationSet(
        allocation_set_id=new_id("set"),
        version=1,
        status=status,  # type: ignore[arg-type]
        parameters_version="v1",
        cash_reserve_weight=D("0.2"),
        total_opportunities_considered=1,
        total_opportunities_allocated=1,
        created_at=NOW,
    )


def make_allocation(
    *, allocation_set_id: str, opportunity_id: str, edge_id: str
) -> Allocation:
    return Allocation(
        allocation_id=new_id("alloc"),
        allocation_set_id=allocation_set_id,
        opportunity_id=opportunity_id,
        edge_id=edge_id,
        rank=1,
        allocation_score=D("0.8"),
        recommended_weight=D("0.3"),
        normalized_weight=D("0.3"),
        components={},
        supporting_explanation_id=None,
        created_at=NOW,
    )


def make_risk_review(*, allocation_set_id: str) -> RiskReview:
    return RiskReview(
        risk_review_id=new_id("review"),
        allocation_set_id=allocation_set_id,
        version=1,
        status="approved",
        parameters_version="v1",
        overall_governance_score=D("0.8"),
        assessments={},
        created_at=NOW,
    )


def make_risk_decision(
    *, risk_review_id: str, outcome: str = "approved"
) -> RiskDecision:
    return RiskDecision(
        risk_decision_id=new_id("rdec"),
        risk_review_id=risk_review_id,
        outcome=outcome,
        reasoning="test reasoning",
        created_at=NOW,
    )


def make_risk_violation(
    *, risk_review_id: str, severity: str = "warning"
) -> RiskViolation:
    return RiskViolation(
        risk_violation_id=new_id("viol"),
        risk_review_id=risk_review_id,
        constraint_type="max_position_size",
        observed_value=D("0.5"),
        threshold=D("0.4"),
        severity=severity,
        recommendation="reduce exposure",
        created_at=NOW,
    )


def make_decision(
    *,
    allocation_set_id: str,
    risk_review_id: str,
    status: str = "published",
    outcome: str = "approved",
) -> Decision:
    return Decision(
        decision_id=new_id("dec"),
        allocation_set_id=allocation_set_id,
        risk_review_id=risk_review_id,
        version=1,
        status=status,  # type: ignore[arg-type]
        parameters_version="v1",
        overall_decision_score=D("0.8"),
        assessments={},
        outcome=outcome,
        reasoning="test reasoning",
        created_at=NOW,
    )


def make_empty_facts(*, evidence: OperatorEvidenceInput | None = None) -> OperatorFacts:
    return OperatorFacts(
        as_of=NOW,
        allocation_set=None,
        allocations=(),
        allocation_constraints=(),
        risk_review=None,
        risk_violations=(),
        risk_decision=None,
        decision=None,
        opportunities={},
        opportunity_rankings={},
        edges={},
        edge_health={},
        opportunity_validations={},
        evidence=evidence if evidence is not None else OperatorEvidenceInput(),
    )


def make_full_facts(
    *,
    validation_outcome: str = "validated",
    risk_outcome: str = "approved",
    decision_status: str = "published",
    decision_outcome: str = "approved",
    allocation_status: str = "published",
    include_ranking: bool = True,
    include_validation: bool = True,
    include_second_opportunity: bool = False,
    evidence: OperatorEvidenceInput | None = None,
) -> OperatorFacts:
    """One published allocation, fully governed, by default -- callers
    override exactly the dimension they want to probe."""
    edge = make_edge()
    opportunity = make_opportunity(edge_id=edge.edge_id)
    allocation_set = make_allocation_set(status=allocation_status)
    allocation = make_allocation(
        allocation_set_id=allocation_set.allocation_set_id,
        opportunity_id=opportunity.opportunity_id,
        edge_id=edge.edge_id,
    )
    risk_review = make_risk_review(allocation_set_id=allocation_set.allocation_set_id)
    risk_decision = make_risk_decision(
        risk_review_id=risk_review.risk_review_id, outcome=risk_outcome
    )
    decision = make_decision(
        allocation_set_id=allocation_set.allocation_set_id,
        risk_review_id=risk_review.risk_review_id,
        status=decision_status,
        outcome=decision_outcome,
    )

    opportunities = {opportunity.opportunity_id: opportunity}
    edges = {edge.edge_id: edge}
    edge_health = {edge.edge_id: make_edge_health(edge_id=edge.edge_id)}
    allocations = [allocation]

    opportunity_rankings = {}
    if include_ranking:
        opportunity_rankings[opportunity.opportunity_id] = make_ranking(
            opportunity_id=opportunity.opportunity_id, edge_id=edge.edge_id
        )

    opportunity_validations = {}
    if include_validation:
        opportunity_validations[opportunity.opportunity_id] = make_validation_study(
            target_id=opportunity.opportunity_id, outcome=validation_outcome
        )

    if include_second_opportunity:
        second_edge = make_edge()
        second_opportunity = make_opportunity(edge_id=second_edge.edge_id)
        second_allocation = make_allocation(
            allocation_set_id=allocation_set.allocation_set_id,
            opportunity_id=second_opportunity.opportunity_id,
            edge_id=second_edge.edge_id,
        )
        opportunities[second_opportunity.opportunity_id] = second_opportunity
        edges[second_edge.edge_id] = second_edge
        edge_health[second_edge.edge_id] = make_edge_health(edge_id=second_edge.edge_id)
        allocations.append(second_allocation)
        if include_ranking:
            opportunity_rankings[second_opportunity.opportunity_id] = make_ranking(
                opportunity_id=second_opportunity.opportunity_id,
                edge_id=second_edge.edge_id,
            )
        if include_validation:
            opportunity_validations[second_opportunity.opportunity_id] = (
                make_validation_study(
                    target_id=second_opportunity.opportunity_id,
                    outcome=validation_outcome,
                )
            )

    return OperatorFacts(
        as_of=NOW,
        allocation_set=allocation_set,
        allocations=tuple(allocations),
        allocation_constraints=(),
        risk_review=risk_review,
        risk_violations=(),
        risk_decision=risk_decision,
        decision=decision,
        opportunities=opportunities,
        opportunity_rankings=opportunity_rankings,
        edges=edges,
        edge_health=edge_health,
        opportunity_validations=opportunity_validations,
        evidence=evidence if evidence is not None else OperatorEvidenceInput(),
    )


def build_real_governance_chain(
    *,
    at: datetime,
    validate: bool = True,
    publish: bool = True,
) -> dict[str, str]:
    """A genuine, real end-to-end governance chain against Postgres --
    one edge, one opportunity, one ranking pass, one published
    `AllocationSet`, one approved `RiskReview`, and (by default) one
    published `Decision` with a `validated` `ValidationStudy` -- mirrors
    the identical `_new_opportunity`/`register_allocation_set`/
    `register_risk_review`/`register_decision` helper chain
    `decision_authorization`'s/`validation_science`'s own repository
    tests already established. Returns every id a caller might need,
    keyed by name."""
    edge_id = new_id("gov-edge")
    _register_edge(
        edge_id=edge_id, edge_type="correlation", regime_context="trend", at=at
    )
    _record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.7"),
        stability=D("0.7"),
        regime_consistency=D("0.7"),
        at=at,
    )
    opportunity_id = new_id("gov-opp")
    _register_opportunity(
        opportunity_id=opportunity_id, edge_id=edge_id, regime_context="trend", at=at
    )
    _evaluate_opportunity(opportunity_id=opportunity_id, at=at)
    _rank_opportunities(at=at)

    cycle = _register_allocation_set(at=at, opportunity_ids=(opportunity_id,))
    allocation_set_id = cycle.allocation_set.allocation_set_id

    review_result = _register_risk_review(
        allocation_set_id=allocation_set_id, at=at, parameters=_LENIENT_RISK_PARAMETERS
    )
    risk_review_id = review_result.risk_review.risk_review_id

    decision_id = ""
    if publish:
        decision_result = _register_decision(
            allocation_set_id=allocation_set_id,
            risk_review_id=risk_review_id,
            at=at,
            parameters=_LENIENT_DECISION_PARAMETERS,
        )
        decision_id = decision_result.decision.decision_id
        if decision_result.decision.status == "approved":
            _publish_decision(decision_id=decision_id, at=at)

    validation_study_id = ""
    if validate:
        evidence = _ValidationEvidenceInput(
            in_sample_returns=_STRONG_RETURNS,
            out_of_sample_returns=_STRONG_RETURNS,
            walk_forward_start=at - timedelta(days=365),
            walk_forward_end=at,
        )
        validation_result = _register_validation_study(
            target_type="opportunity",
            target_id=opportunity_id,
            evidence=evidence,
            rng=SeededRng(seed=1),
            at=at,
        )
        validation_study_id = validation_result.study.validation_study_id

    return {
        "edge_id": edge_id,
        "opportunity_id": opportunity_id,
        "allocation_set_id": allocation_set_id,
        "risk_review_id": risk_review_id,
        "decision_id": decision_id,
        "validation_study_id": validation_study_id,
    }
