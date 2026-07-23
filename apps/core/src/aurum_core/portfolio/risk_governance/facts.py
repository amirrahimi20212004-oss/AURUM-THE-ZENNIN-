"""Fact-gathering for the risk-governance evaluation (`docs/67` §5.2,
ADR-0051) -- every function here calls only `assemble_*`/`get_*`/
`list_*` on `portfolio.capital_allocation`/`research.opportunity_ranking`/
`research.explainability`, never a mutator. This is the structural
expression of the instruction's own governance philosophy: "Research
proposes. Allocation recommends. Risk governs" -- this module reads
Allocation's own already-computed recommendation, it never recomputes
or mutates it.
"""

from dataclasses import dataclass

from aurum_core.portfolio import capital_allocation
from aurum_core.research.explainability import Explanation, assemble_explanation
from aurum_core.research.opportunity_ranking import (
    Opportunity,
    OpportunityRanking,
    assemble_opportunity,
    get_latest_ranking_for_opportunity,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class AllocationGovernanceContext:
    allocation: capital_allocation.Allocation
    opportunity: Opportunity
    ranking: OpportunityRanking | None
    supporting_explanation: Explanation | None


@dataclass(frozen=True, slots=True, kw_only=True)
class AllocationSetGovernanceFacts:
    allocation_set: capital_allocation.AllocationSet
    allocation_contexts: tuple[AllocationGovernanceContext, ...]
    snapshot: capital_allocation.AllocationSnapshot | None


def gather_allocation_set_facts(allocation_set_id: str) -> AllocationSetGovernanceFacts:
    """Raises `LookupError` if `allocation_set_id` does not exist --
    the same "reject, never silently substitute" discipline every prior
    milestone's own entry point uses. `snapshot` is `None` only for a
    structurally malformed allocation set reached via a raw low-level
    write that bypassed `register_allocation_set`'s own normal path."""
    allocation_set = capital_allocation.assemble_allocation_set(allocation_set_id)
    allocations = capital_allocation.list_allocations_for_set(allocation_set_id)
    snapshot = capital_allocation.get_allocation_snapshot_for_set(allocation_set_id)

    contexts: list[AllocationGovernanceContext] = []
    for allocation in allocations:
        opportunity = assemble_opportunity(allocation.opportunity_id)
        ranking = get_latest_ranking_for_opportunity(allocation.opportunity_id)
        supporting_explanation = (
            assemble_explanation(allocation.supporting_explanation_id)
            if allocation.supporting_explanation_id is not None
            else None
        )
        contexts.append(
            AllocationGovernanceContext(
                allocation=allocation,
                opportunity=opportunity,
                ranking=ranking,
                supporting_explanation=supporting_explanation,
            )
        )

    return AllocationSetGovernanceFacts(
        allocation_set=allocation_set,
        allocation_contexts=tuple(contexts),
        snapshot=snapshot,
    )
