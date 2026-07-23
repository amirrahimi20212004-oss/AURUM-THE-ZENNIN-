"""portfolio.capital_allocation -- the Capital Allocation Engine
(Milestone 48, ADR-0050). **Extends** `aurum_core.portfolio` (Milestone
24) -- a new subpackage alongside the existing flat `portfolio`
submodules (`registry`, `state`, `allocation`, `budgeting`, `exposure`,
`correlation`, `concentration`, `triggers`, `health`, `stress`,
`performance`) -- no new bounded context: same schema `portfolio`, same
role `aurum_portfolio`, same import contract. See the top-level
`aurum_core.portfolio` README for full status.

**This subpackage converts validated research opportunities into
deterministic portfolio allocation recommendations**: how much capital
should be recommended for each currently-ranked opportunity, given
research quality, opportunity strength, diversification, and portfolio
constraints. It allocates capital. It does not execute trades, place
orders, optimise with machine learning, or perform analytics.

**Deliberately, structurally distinct from `portfolio.allocation`
(Milestone 24)** -- that module computes inverse-volatility-weighted
capital *budgets* across currently-registered, currently-championed
*strategies* (a live, schema-less, event-only computation, triggered
only by `portfolio.triggers.fire_trigger`); this subpackage produces
immutable, persisted, versioned *recommendations* across ranked
research *opportunities*, with its own full five-state lifecycle,
repository, and monitoring surface. No import path either direction; no
naming collision at the Python-identifier level (`Allocation`/
`AllocationSet`/etc. vs. `AllocationResult`/`AllocationWeights`/
`AllocationTrigger`). See ADR-0050 Context for the full disclosure.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.portfolio.capital_allocation.constraints import (
    KNOWN_ALLOCATION_CONSTRAINT_TYPES,
    ConstraintEvaluationResult,
    ConstraintRecord,
    apply_allocation_constraints,
)
from aurum_core.portfolio.capital_allocation.events import (
    AllocationArchived,
    AllocationCalculated,
    AllocationConstraintApplied,
    AllocationPublished,
    AllocationSetRegistered,
    AllocationSuperseded,
)
from aurum_core.portfolio.capital_allocation.facts import (
    UNCLASSIFIED,
    OpportunityAllocationFacts,
    OpportunityClassification,
    gather_allocation_pool,
    gather_opportunity_allocation_facts,
)
from aurum_core.portfolio.capital_allocation.generation import (
    AllocationCycleResult,
    NoEligibleOpportunitiesError,
    register_allocation_set,
)
from aurum_core.portfolio.capital_allocation.lifecycle import (
    ALL_ALLOCATION_EVENT_KINDS,
    ALL_ALLOCATION_STATUSES,
    AllocationEventKind,
    AllocationLifecycleError,
    AllocationStatus,
    assert_legal_allocation_transition,
    is_valid_allocation_status,
)
from aurum_core.portfolio.capital_allocation.lifecycle_ops import (
    archive_allocation_set,
    publish_allocation_set,
)
from aurum_core.portfolio.capital_allocation.monitoring import (
    ExposureDistribution,
    MostReallocatedOpportunity,
    compute_allocation_count,
    compute_allocation_history_depth,
    compute_average_allocation_weight,
    get_allocation_concentration,
    get_cash_allocation,
    get_exposure_distribution,
    get_largest_allocation,
    get_smallest_allocation,
    list_constraint_violations,
    list_most_reallocated_opportunities,
)
from aurum_core.portfolio.capital_allocation.repository import (
    Allocation,
    AllocationConstraint,
    AllocationHistory,
    AllocationSet,
    AllocationSnapshot,
    DuplicateAllocationConstraintError,
    DuplicateAllocationError,
    DuplicateAllocationHistoryError,
    DuplicateAllocationSetError,
    DuplicateAllocationSnapshotError,
    assemble_allocation,
    assemble_allocation_constraint,
    assemble_allocation_history,
    assemble_allocation_set,
    assemble_allocation_snapshot,
    get_allocation_set_by_version,
    get_allocation_snapshot_for_set,
    get_current_allocation_set,
    get_latest_allocation_for_opportunity,
    get_latest_allocation_set,
    list_all_allocation_sets,
    list_allocation_history_for_opportunity,
    list_allocation_snapshots,
    list_allocations_by_edge,
    list_allocations_by_opportunity,
    list_allocations_for_set,
    list_archived_allocation_sets,
    list_breached_constraints_for_allocation_set,
    list_constraints_for_allocation_set,
    list_published_allocation_sets,
)
from aurum_core.portfolio.capital_allocation.scoring import (
    KNOWN_ALLOCATION_INPUTS,
    AllocationParameters,
    compute_allocation_score,
    compute_diversification_scores,
    compute_exposure_headroom_scores,
    compute_recommended_weights,
    default_allocation_parameters,
)

__all__ = [
    "ALL_ALLOCATION_EVENT_KINDS",
    "ALL_ALLOCATION_STATUSES",
    "KNOWN_ALLOCATION_CONSTRAINT_TYPES",
    "KNOWN_ALLOCATION_INPUTS",
    "UNCLASSIFIED",
    "Allocation",
    "AllocationArchived",
    "AllocationCalculated",
    "AllocationConstraint",
    "AllocationConstraintApplied",
    "AllocationCycleResult",
    "AllocationEventKind",
    "AllocationHistory",
    "AllocationLifecycleError",
    "AllocationParameters",
    "AllocationPublished",
    "AllocationSet",
    "AllocationSetRegistered",
    "AllocationSnapshot",
    "AllocationStatus",
    "AllocationSuperseded",
    "ConstraintEvaluationResult",
    "ConstraintRecord",
    "DuplicateAllocationConstraintError",
    "DuplicateAllocationError",
    "DuplicateAllocationHistoryError",
    "DuplicateAllocationSetError",
    "DuplicateAllocationSnapshotError",
    "ExposureDistribution",
    "MostReallocatedOpportunity",
    "NoEligibleOpportunitiesError",
    "OpportunityAllocationFacts",
    "OpportunityClassification",
    "apply_allocation_constraints",
    "archive_allocation_set",
    "assemble_allocation",
    "assemble_allocation_constraint",
    "assemble_allocation_history",
    "assemble_allocation_set",
    "assemble_allocation_snapshot",
    "assert_legal_allocation_transition",
    "compute_allocation_count",
    "compute_allocation_history_depth",
    "compute_allocation_score",
    "compute_average_allocation_weight",
    "compute_diversification_scores",
    "compute_exposure_headroom_scores",
    "compute_recommended_weights",
    "default_allocation_parameters",
    "gather_allocation_pool",
    "gather_opportunity_allocation_facts",
    "get_allocation_concentration",
    "get_allocation_set_by_version",
    "get_allocation_snapshot_for_set",
    "get_cash_allocation",
    "get_current_allocation_set",
    "get_exposure_distribution",
    "get_largest_allocation",
    "get_latest_allocation_for_opportunity",
    "get_latest_allocation_set",
    "get_smallest_allocation",
    "is_valid_allocation_status",
    "list_all_allocation_sets",
    "list_allocation_history_for_opportunity",
    "list_allocation_snapshots",
    "list_allocations_by_edge",
    "list_allocations_by_opportunity",
    "list_allocations_for_set",
    "list_archived_allocation_sets",
    "list_breached_constraints_for_allocation_set",
    "list_constraint_violations",
    "list_constraints_for_allocation_set",
    "list_most_reallocated_opportunities",
    "list_published_allocation_sets",
    "publish_allocation_set",
    "register_allocation_set",
]
