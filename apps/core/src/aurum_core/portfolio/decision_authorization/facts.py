"""Fact-gathering for the decision evaluation (`docs/68` §5.2, ADR-0052)
-- every function here calls only `assemble_*`/`get_*`/`list_*` on
`portfolio.capital_allocation`/`portfolio.risk_governance`/
`research.opportunity_ranking`, never a mutator. This is the structural
expression of the instruction's own Governance Philosophy: "Research
proposes. Allocation recommends. Risk governs. Decision authorizes" --
this module reads Allocation's and Risk's own already-computed facts,
it never recomputes or mutates either.
"""

from dataclasses import dataclass

from aurum_core.portfolio import capital_allocation, risk_governance
from aurum_core.research.opportunity_ranking import (
    Opportunity,
    OpportunityRanking,
    assemble_opportunity,
    get_latest_ranking_for_opportunity,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionAllocationContext:
    allocation: capital_allocation.Allocation
    opportunity: Opportunity
    ranking: OpportunityRanking | None


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionFacts:
    allocation_set: capital_allocation.AllocationSet
    allocation_contexts: tuple[DecisionAllocationContext, ...]
    snapshot: capital_allocation.AllocationSnapshot | None
    risk_review: risk_governance.RiskReview
    risk_decision: risk_governance.RiskDecision | None
    risk_violations: tuple[risk_governance.RiskViolation, ...]


def gather_decision_facts(
    *, allocation_set_id: str, risk_review_id: str
) -> DecisionFacts:
    """Raises `LookupError` if `allocation_set_id`/`risk_review_id` does
    not exist -- the same "reject, never silently substitute" discipline
    every prior milestone's own entry point uses. Raises `ValueError` if
    the referenced `RiskReview` does not itself target
    `allocation_set_id` -- "every Decision references exactly one
    Allocation Set, one Risk Review" (docs/68 §4) is a structural
    invariant, checked here, not merely assumed."""
    allocation_set = capital_allocation.assemble_allocation_set(allocation_set_id)
    allocations = capital_allocation.list_allocations_for_set(allocation_set_id)
    snapshot = capital_allocation.get_allocation_snapshot_for_set(allocation_set_id)

    risk_review = risk_governance.assemble_risk_review(risk_review_id)
    if risk_review.allocation_set_id != allocation_set_id:
        raise ValueError(
            f"risk_review_id {risk_review_id!r} targets allocation set "
            f"{risk_review.allocation_set_id!r}, not {allocation_set_id!r} -- a "
            f"Decision must reference a Risk Review of its own Allocation Set"
        )
    risk_decision = risk_governance.get_decision_for_review(risk_review_id)
    risk_violations = risk_governance.list_violations_for_review(risk_review_id)

    contexts: list[DecisionAllocationContext] = []
    for allocation in allocations:
        opportunity = assemble_opportunity(allocation.opportunity_id)
        ranking = get_latest_ranking_for_opportunity(allocation.opportunity_id)
        contexts.append(
            DecisionAllocationContext(
                allocation=allocation, opportunity=opportunity, ranking=ranking
            )
        )

    return DecisionFacts(
        allocation_set=allocation_set,
        allocation_contexts=tuple(contexts),
        snapshot=snapshot,
        risk_review=risk_review,
        risk_decision=risk_decision,
        risk_violations=risk_violations,
    )
