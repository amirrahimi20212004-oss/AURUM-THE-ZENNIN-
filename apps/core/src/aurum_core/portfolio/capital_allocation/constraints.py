"""Deterministic constraint evaluation and application (`docs/66` §6,
ADR-0050). Every constraint check produces a `ConstraintRecord` --
`docs/66`'s own "constraint evaluation must be explainable" requirement
is satisfied structurally by this record's own fields (limit/observed/
breached/action), not by a runtime dependency on `research
.explainability` (ADR-0050 Context; `research.explainability`'s own
`ExplanationTargetType` is a closed, three-value vocabulary with no
"allocation" member -- extending it is out of this milestone's scope,
disclosed as a forward-looking relationship, not built).

`max_allocation_weight`/`min_allocation_weight`/`max_exposure_by_*`/
`cash_reserve` are genuinely *enforced* -- they reshape the final
weights, not merely reported, since an allocation recommendation that
silently ignored its own named ceilings would defeat the instruction's
own purpose. `portfolio_concentration_limit` is deliberately
report-only, reusing `portfolio.concentration.compute_concentration`
directly (reuse, not duplication) -- proportionally scaling every
weight down by the same factor cannot change a Herfindahl index at all
(HHI is scale-invariant under uniform rescale-then-renormalise), and
genuinely reducing it would require redistributing freed capital toward
smaller positions, which itself requires iterative re-capping to avoid
re-breaching `max_allocation_weight` -- forbidden by the instruction's
own "no nonlinear or stochastic optimisation" constraint. This is the
same disclosed, honest "reported, never enforced" precedent
`portfolio.concentration`'s own module docstring already established
for the identical reason (ADR-0050 Context).

Freed capital from capping/exclusion/scaling is swept into the cash
reserve, never redistributed among the remaining opportunities --
redistribution would itself require another capping pass to avoid
re-breaching the very ceiling just enforced, i.e. an iterative fixed-
point search, which the instruction forbids. This is what guarantees
"weights must always normalize to 100%" by construction: the final cash
reserve weight is defined as `1 - sum(final opportunity weights)`, never
computed independently and reconciled after the fact.
"""

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

from aurum_core.portfolio.capital_allocation.facts import (
    UNCLASSIFIED,
    OpportunityAllocationFacts,
)
from aurum_core.portfolio.capital_allocation.scoring import AllocationParameters
from aurum_core.portfolio.concentration import (
    ConcentrationReport,
    compute_concentration,
)

KNOWN_ALLOCATION_CONSTRAINT_TYPES: frozenset[str] = frozenset(
    {
        "max_allocation",
        "min_allocation",
        "max_exposure_by_asset",
        "max_exposure_by_sector",
        "max_exposure_by_strategy",
        "cash_reserve",
        "portfolio_concentration_limit",
    }
)
"""Documentation only, per `docs/66` §6 -- `AllocationConstraintRow
.constraint_type` is an open string, not a closed `Literal`, since the
instruction's own "including" phrasing for this list is non-exhaustive
(contrast `ExplanationSectionType`'s deliberately closed vocabulary,
whose own brief names no future-extensibility requirement)."""


@dataclass(frozen=True, slots=True, kw_only=True)
class ConstraintRecord:
    constraint_type: str
    target_reference: str
    limit_value: Decimal
    observed_value: Decimal
    breached: bool
    action_taken: str


@dataclass(frozen=True, slots=True, kw_only=True)
class ConstraintEvaluationResult:
    final_weights: dict[str, Decimal]
    final_cash_reserve_weight: Decimal
    records: tuple[ConstraintRecord, ...]
    concentration_report: ConcentrationReport | None


def _apply_position_size_constraints(
    weights: dict[str, Decimal], *, parameters: AllocationParameters
) -> tuple[dict[str, Decimal], list[ConstraintRecord]]:
    records: list[ConstraintRecord] = []
    adjusted: dict[str, Decimal] = {}
    for opportunity_id, weight in weights.items():
        if weight > parameters.max_allocation_weight:
            records.append(
                ConstraintRecord(
                    constraint_type="max_allocation",
                    target_reference=opportunity_id,
                    limit_value=parameters.max_allocation_weight,
                    observed_value=weight,
                    breached=True,
                    action_taken="capped",
                )
            )
            weight = parameters.max_allocation_weight
        if weight < parameters.min_allocation_weight:
            records.append(
                ConstraintRecord(
                    constraint_type="min_allocation",
                    target_reference=opportunity_id,
                    limit_value=parameters.min_allocation_weight,
                    observed_value=weight,
                    breached=True,
                    action_taken="excluded",
                )
            )
            weight = Decimal(0)
        adjusted[opportunity_id] = weight
    return adjusted, records


def _apply_bucket_constraint(
    weights: dict[str, Decimal],
    *,
    constraint_type: str,
    bucket_by_opportunity: dict[str, str],
    ceiling: Decimal,
) -> tuple[dict[str, Decimal], list[ConstraintRecord]]:
    bucket_totals: dict[str, Decimal] = defaultdict(lambda: Decimal(0))
    members_by_bucket: dict[str, list[str]] = defaultdict(list)
    for opportunity_id, weight in weights.items():
        bucket = bucket_by_opportunity.get(opportunity_id, UNCLASSIFIED)
        bucket_totals[bucket] += weight
        members_by_bucket[bucket].append(opportunity_id)

    records: list[ConstraintRecord] = []
    adjusted = dict(weights)
    for bucket, total in sorted(bucket_totals.items()):
        breached = total > ceiling
        records.append(
            ConstraintRecord(
                constraint_type=constraint_type,
                target_reference=bucket,
                limit_value=ceiling,
                observed_value=total,
                breached=breached,
                action_taken="scaled_down" if breached else "none",
            )
        )
        if breached and total > Decimal(0):
            scale = ceiling / total
            for opportunity_id in members_by_bucket[bucket]:
                adjusted[opportunity_id] = adjusted[opportunity_id] * scale
    return adjusted, records


def apply_allocation_constraints(
    pool: tuple[OpportunityAllocationFacts, ...],
    recommended_weights: dict[str, Decimal],
    *,
    parameters: AllocationParameters,
    raw_cash_reserve_weight_input: Decimal,
    effective_cash_reserve_weight: Decimal,
) -> ConstraintEvaluationResult:
    """`docs/66` §6/§7. `recommended_weights` must already reflect
    `effective_cash_reserve_weight` (i.e. sum to `1 -
    effective_cash_reserve_weight`) -- this function only ever removes
    weight (capping/exclusion/bucket-scaling), never adds it back to an
    opportunity, so the post-constraint sum can only fall; the shortfall
    becomes the *final* cash reserve weight by construction."""
    records: list[ConstraintRecord] = []

    cash_reserve_breached = (
        raw_cash_reserve_weight_input < parameters.min_cash_reserve_weight
    )
    records.append(
        ConstraintRecord(
            constraint_type="cash_reserve",
            target_reference="portfolio",
            limit_value=parameters.min_cash_reserve_weight,
            observed_value=raw_cash_reserve_weight_input,
            breached=cash_reserve_breached,
            action_taken="raised" if cash_reserve_breached else "none",
        )
    )

    weights, position_size_records = _apply_position_size_constraints(
        recommended_weights, parameters=parameters
    )
    records.extend(position_size_records)

    asset_by_opportunity = {
        facts.opportunity.opportunity_id: facts.classification.asset_class
        for facts in pool
    }
    weights, asset_records = _apply_bucket_constraint(
        weights,
        constraint_type="max_exposure_by_asset",
        bucket_by_opportunity=asset_by_opportunity,
        ceiling=parameters.max_exposure_by_asset,
    )
    records.extend(asset_records)

    sector_by_opportunity = {
        facts.opportunity.opportunity_id: facts.classification.sector for facts in pool
    }
    weights, sector_records = _apply_bucket_constraint(
        weights,
        constraint_type="max_exposure_by_sector",
        bucket_by_opportunity=sector_by_opportunity,
        ceiling=parameters.max_exposure_by_sector,
    )
    records.extend(sector_records)

    strategy_by_opportunity = {
        facts.opportunity.opportunity_id: facts.classification.strategy_id
        for facts in pool
    }
    weights, strategy_records = _apply_bucket_constraint(
        weights,
        constraint_type="max_exposure_by_strategy",
        bucket_by_opportunity=strategy_by_opportunity,
        ceiling=parameters.max_exposure_by_strategy,
    )
    records.extend(strategy_records)

    total_allocated = sum(weights.values(), Decimal(0))
    final_cash_reserve_weight = Decimal(1) - total_allocated

    concentration_report: ConcentrationReport | None = None
    if total_allocated > Decimal(0):
        normalized_for_concentration = {
            opportunity_id: weight / total_allocated
            for opportunity_id, weight in weights.items()
            if weight > Decimal(0)
        }
        concentration_report = compute_concentration(
            normalized_for_concentration,
            ceiling=parameters.max_portfolio_concentration_hhi,
        )
        records.append(
            ConstraintRecord(
                constraint_type="portfolio_concentration_limit",
                target_reference="portfolio",
                limit_value=parameters.max_portfolio_concentration_hhi,
                observed_value=concentration_report.herfindahl_index,
                breached=concentration_report.breached,
                action_taken="reported_only",
            )
        )

    return ConstraintEvaluationResult(
        final_weights=weights,
        final_cash_reserve_weight=final_cash_reserve_weight,
        records=tuple(records),
        concentration_report=concentration_report,
    )
