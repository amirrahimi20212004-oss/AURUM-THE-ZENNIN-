"""`register_allocation_set` -- the sole creation entry point this
milestone's own Repositories list names "Register Allocation Set"
(`docs/66` §5.2, ADR-0050). A single, atomic call -- mirrors
`research.explainability.generate_explanation`'s own identical
single-entry-point shape: `draft` (index 0, reached via
`AllocationSetRegistered`) and `calculated` (index 1, reached via
`AllocationCalculated`) both complete within this one function, since
`AllocationSetRow` is inserted once, fully populated, immutable from
the start -- there is no later `UPDATE` to "fill in" a placeholder
draft row (docs/02 P-06). The state machine still genuinely supports an
isolated `draft` (nothing prevents a future caller from inserting the
row via `repository.insert_allocation_set` directly without calculating
it, exactly as this milestone's own lifecycle tests do to exercise
transition legality in isolation from real generation) -- `register_
allocation_set` itself simply never needs to pause between the two
(ADR-0050 Context).
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.common.identifiers import new_id
from aurum_core.common.time import require_utc
from aurum_core.portfolio.capital_allocation import events, repository
from aurum_core.portfolio.capital_allocation.constraints import (
    apply_allocation_constraints,
)
from aurum_core.portfolio.capital_allocation.facts import (
    OpportunityClassification,
    gather_allocation_pool,
)
from aurum_core.portfolio.capital_allocation.scoring import (
    AllocationParameters,
    compute_allocation_score,
    compute_diversification_scores,
    compute_exposure_headroom_scores,
    compute_recommended_weights,
    default_allocation_parameters,
)
from aurum_core.risk import OpenExposure


class NoEligibleOpportunitiesError(Exception):
    """Raised when the current ranking pass contains no opportunity
    genuinely eligible for allocation (`facts.gather_allocation_pool`
    returns an empty pool) -- there is nothing to allocate capital to."""


@dataclass(frozen=True, slots=True, kw_only=True)
class AllocationCycleResult:
    allocation_set: repository.AllocationSet
    allocations: tuple[repository.Allocation, ...]
    constraints: tuple[repository.AllocationConstraint, ...]
    snapshot: repository.AllocationSnapshot


def register_allocation_set(
    *,
    at: datetime,
    classifications: Mapping[str, OpportunityClassification] | None = None,
    existing_positions: tuple[OpenExposure, ...] = (),
    parameters: AllocationParameters | None = None,
    cash_reserve_weight: Decimal | None = None,
    allocation_set_id: str | None = None,
    opportunity_ids: tuple[str, ...] | None = None,
) -> AllocationCycleResult:
    """`docs/66` §5.2. Raises `NoEligibleOpportunitiesError` if the pool
    is empty. Creates a new `AllocationSet` (status `calculated` by the
    time it returns), fires `AllocationSetRegistered` then
    `AllocationCalculated`, writes one `Allocation` row per pooled
    opportunity (including any excluded by `min_allocation`, at weight
    `0` -- "considered" and "allocated" are deliberately distinct
    counts), one `AllocationConstraint` row per check performed, one
    `AllocationHistory` row per opportunity that also appears in the
    immediately-prior allocation set, and exactly one
    `AllocationSnapshot`; supersedes whichever other `AllocationSet` is
    currently non-terminal, if any (global singleton, ADR-0050
    Context)."""
    require_utc(at, field_name="at")
    params = parameters or default_allocation_parameters()
    resolved_classifications = dict(classifications or {})

    pool = gather_allocation_pool(
        classifications=resolved_classifications, opportunity_ids=opportunity_ids
    )
    if not pool:
        raise NoEligibleOpportunitiesError(
            "no opportunity in the current ranking pass is eligible for "
            "allocation (needs status='ranked', an OpportunityScore, an "
            "OpportunityRanking, and a recorded EdgeHealth)"
        )

    diversification_scores = compute_diversification_scores(pool)
    exposure_headroom_scores = compute_exposure_headroom_scores(
        pool, existing_positions=existing_positions
    )

    scores_by_opportunity: dict[str, Decimal] = {}
    components_by_opportunity: dict[str, dict[str, Decimal]] = {}
    for facts in pool:
        opportunity_id = facts.opportunity.opportunity_id
        score, components = compute_allocation_score(
            facts,
            diversification_score=diversification_scores[opportunity_id],
            exposure_headroom_score=exposure_headroom_scores[opportunity_id],
            parameters=params,
        )
        scores_by_opportunity[opportunity_id] = score
        components_by_opportunity[opportunity_id] = components

    raw_cash_reserve_weight_input = (
        cash_reserve_weight or params.min_cash_reserve_weight
    )
    effective_cash_reserve_weight = max(
        raw_cash_reserve_weight_input, params.min_cash_reserve_weight
    )
    recommended_weights = compute_recommended_weights(
        scores_by_opportunity, cash_reserve_weight=effective_cash_reserve_weight
    )

    constraint_result = apply_allocation_constraints(
        pool,
        recommended_weights,
        parameters=params,
        raw_cash_reserve_weight_input=raw_cash_reserve_weight_input,
        effective_cash_reserve_weight=effective_cash_reserve_weight,
    )

    ranked_opportunity_ids = sorted(
        constraint_result.final_weights,
        key=lambda oid: (-constraint_result.final_weights[oid], oid),
    )
    rank_by_opportunity = {
        opportunity_id: rank
        for rank, opportunity_id in enumerate(ranked_opportunity_ids, start=1)
    }

    latest = repository.get_latest_allocation_set()
    version = 1 if latest is None else latest.version + 1
    prior = repository.get_current_allocation_set()

    resolved_allocation_set_id = allocation_set_id or new_id()
    total_allocated_weight = sum(constraint_result.final_weights.values(), Decimal(0))
    total_opportunities_allocated = sum(
        1 for w in constraint_result.final_weights.values() if w > Decimal(0)
    )

    repository.insert_allocation_set(
        allocation_set_id=resolved_allocation_set_id,
        version=version,
        parameters_version=params.version,
        cash_reserve_weight=constraint_result.final_cash_reserve_weight,
        total_opportunities_considered=len(pool),
        total_opportunities_allocated=total_opportunities_allocated,
        created_at=at,
    )
    events.record_event(
        allocation_set_id=resolved_allocation_set_id,
        kind="AllocationSetRegistered",
        payload={"version": version},
        recorded_at=at,
    )

    allocations: list[repository.Allocation] = []
    for facts in pool:
        opportunity_id = facts.opportunity.opportunity_id
        allocation_id = new_id()
        repository.insert_allocation(
            allocation_id=allocation_id,
            allocation_set_id=resolved_allocation_set_id,
            opportunity_id=opportunity_id,
            edge_id=facts.edge.edge_id,
            rank=rank_by_opportunity[opportunity_id],
            allocation_score=scores_by_opportunity[opportunity_id],
            recommended_weight=recommended_weights[opportunity_id],
            normalized_weight=constraint_result.final_weights[opportunity_id],
            components=components_by_opportunity[opportunity_id],
            supporting_explanation_id=(
                facts.supporting_explanation.explanation_id
                if facts.supporting_explanation is not None
                else None
            ),
            created_at=at,
        )
        allocations.append(repository.assemble_allocation(allocation_id))

    constraint_rows: list[repository.AllocationConstraint] = []
    for record in constraint_result.records:
        allocation_constraint_id = new_id()
        repository.insert_allocation_constraint(
            allocation_constraint_id=allocation_constraint_id,
            allocation_set_id=resolved_allocation_set_id,
            constraint_type=record.constraint_type,
            target_reference=record.target_reference,
            limit_value=record.limit_value,
            observed_value=record.observed_value,
            breached=record.breached,
            action_taken=record.action_taken,
            created_at=at,
        )
        events.record_event(
            allocation_set_id=resolved_allocation_set_id,
            kind="AllocationConstraintApplied",
            payload={
                "allocation_constraint_id": allocation_constraint_id,
                "constraint_type": record.constraint_type,
                "breached": record.breached,
            },
            recorded_at=at,
        )
        constraint_rows.append(
            repository.assemble_allocation_constraint(allocation_constraint_id)
        )

    if prior is not None:
        prior_allocations = {
            allocation.opportunity_id: allocation
            for allocation in repository.list_allocations_for_set(
                prior.allocation_set_id
            )
        }
        for allocation in allocations:
            prior_allocation = prior_allocations.get(allocation.opportunity_id)
            if prior_allocation is None:
                continue
            repository.insert_allocation_history(
                allocation_history_id=new_id(),
                opportunity_id=allocation.opportunity_id,
                previous_allocation_id=prior_allocation.allocation_id,
                new_allocation_id=allocation.allocation_id,
                previous_weight=prior_allocation.normalized_weight,
                new_weight=allocation.normalized_weight,
                previous_rank=prior_allocation.rank,
                new_rank=allocation.rank,
                new_allocation_set_version=version,
                recorded_at=at,
            )

    exposure_by_asset: dict[str, Decimal] = {}
    exposure_by_sector: dict[str, Decimal] = {}
    exposure_by_strategy: dict[str, Decimal] = {}
    for facts in pool:
        weight = constraint_result.final_weights[facts.opportunity.opportunity_id]
        exposure_by_asset[facts.classification.asset_class] = (
            exposure_by_asset.get(facts.classification.asset_class, Decimal(0)) + weight
        )
        exposure_by_sector[facts.classification.sector] = (
            exposure_by_sector.get(facts.classification.sector, Decimal(0)) + weight
        )
        exposure_by_strategy[facts.classification.strategy_id] = (
            exposure_by_strategy.get(facts.classification.strategy_id, Decimal(0))
            + weight
        )

    concentration_index = (
        constraint_result.concentration_report.herfindahl_index
        if constraint_result.concentration_report is not None
        else Decimal(0)
    )
    allocation_snapshot_id = new_id()
    repository.insert_allocation_snapshot(
        allocation_snapshot_id=allocation_snapshot_id,
        allocation_set_id=resolved_allocation_set_id,
        total_allocated_weight=total_allocated_weight,
        cash_reserve_weight=constraint_result.final_cash_reserve_weight,
        concentration_index=concentration_index,
        exposure_by_asset=exposure_by_asset,
        exposure_by_sector=exposure_by_sector,
        exposure_by_strategy=exposure_by_strategy,
        opportunity_count=len(pool),
        created_at=at,
    )

    events.record_event(
        allocation_set_id=resolved_allocation_set_id,
        kind="AllocationCalculated",
        payload={
            "total_opportunities_considered": len(pool),
            "total_opportunities_allocated": total_opportunities_allocated,
        },
        recorded_at=at,
    )

    if prior is not None:
        events.record_event(
            allocation_set_id=prior.allocation_set_id,
            kind="AllocationSuperseded",
            payload={"superseded_by_allocation_set_id": resolved_allocation_set_id},
            recorded_at=at,
        )

    return AllocationCycleResult(
        allocation_set=repository.assemble_allocation_set(resolved_allocation_set_id),
        allocations=tuple(allocations),
        constraints=tuple(constraint_rows),
        snapshot=repository.assemble_allocation_snapshot(allocation_snapshot_id),
    )
