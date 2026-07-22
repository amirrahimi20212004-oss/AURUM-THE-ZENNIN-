"""Capital-allocation monitoring queries (`docs/66` §8, ADR-0050). All
queries here read already-persisted `AllocationSet`/`Allocation`/
`AllocationConstraint`/`AllocationHistory`/`AllocationSnapshot` rows --
no new statistics, no ML, no optimisation, purely deterministic
aggregation. Per-set queries operate on a single already-bounded
allocation set (mirrors `research.explainability.monitoring`'s own
in-Python iteration style, since one set's own row count is naturally
bounded by pool size, not accumulated history); the two whole-history
aggregates (`compute_allocation_count`, `list_most_reallocated_
opportunities`) instead delegate to a direct SQL `COUNT`/`GROUP BY`
in `repository.py`, proactively applying the Milestone 47 performance
lesson rather than scanning every allocation set's every allocation in
Python. Every function accepting an optional `allocation_set_id`
defaults to `repository.get_latest_allocation_set()` when omitted --
"the current recommendation," the only meaningful default for a
global-singleton concept (ADR-0050 Context)."""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.portfolio.capital_allocation import repository


def _resolve_allocation_set_id(allocation_set_id: str | None) -> str | None:
    if allocation_set_id is not None:
        return allocation_set_id
    latest = repository.get_latest_allocation_set()
    return latest.allocation_set_id if latest is not None else None


def compute_allocation_count() -> int:
    """`docs/66` §8: total `Allocation` rows ever persisted, across
    every allocation set."""
    return repository.count_all_allocations()


def compute_average_allocation_weight(
    allocation_set_id: str | None = None,
) -> Decimal | None:
    """`docs/66` §8: the mean `normalized_weight` among opportunities
    that received a nonzero allocation in the given (or latest) set --
    `None` when the set does not exist or nothing was allocated."""
    resolved = _resolve_allocation_set_id(allocation_set_id)
    if resolved is None:
        return None
    weights = [
        a.normalized_weight
        for a in repository.list_allocations_for_set(resolved)
        if a.normalized_weight > Decimal(0)
    ]
    if not weights:
        return None
    return sum(weights, Decimal(0)) / Decimal(len(weights))


def get_largest_allocation(
    allocation_set_id: str | None = None,
) -> repository.Allocation | None:
    """`docs/66` §8: the `Allocation` row with the highest
    `normalized_weight` in the given (or latest) set."""
    resolved = _resolve_allocation_set_id(allocation_set_id)
    if resolved is None:
        return None
    allocations = repository.list_allocations_for_set(resolved)
    if not allocations:
        return None
    return max(allocations, key=lambda a: a.normalized_weight)


def get_smallest_allocation(
    allocation_set_id: str | None = None,
) -> repository.Allocation | None:
    """`docs/66` §8: the `Allocation` row with the lowest nonzero
    `normalized_weight` in the given (or latest) set -- `None` if
    nothing was allocated (every row is `0`, or the set is empty)."""
    resolved = _resolve_allocation_set_id(allocation_set_id)
    if resolved is None:
        return None
    allocated = [
        a
        for a in repository.list_allocations_for_set(resolved)
        if a.normalized_weight > Decimal(0)
    ]
    if not allocated:
        return None
    return min(allocated, key=lambda a: a.normalized_weight)


def get_allocation_concentration(
    allocation_set_id: str | None = None,
) -> Decimal | None:
    """`docs/66` §8: the Herfindahl-Hirschman concentration index
    recorded on the given (or latest) set's own `AllocationSnapshot`."""
    resolved = _resolve_allocation_set_id(allocation_set_id)
    if resolved is None:
        return None
    snapshot = repository.get_allocation_snapshot_for_set(resolved)
    return snapshot.concentration_index if snapshot is not None else None


def get_cash_allocation(allocation_set_id: str | None = None) -> Decimal | None:
    """`docs/66` §8: the final cash-reserve weight for the given (or
    latest) set -- `None` if it does not exist, mirroring every other
    per-set monitoring query's own graceful-`None` convention rather
    than raising `LookupError`."""
    resolved = _resolve_allocation_set_id(allocation_set_id)
    if resolved is None:
        return None
    row = repository.get_allocation_set_row(resolved)
    if row is None:
        return None
    return repository.assemble_allocation_set(resolved).cash_reserve_weight


@dataclass(frozen=True, slots=True, kw_only=True)
class ExposureDistribution:
    by_asset: dict[str, Decimal]
    by_sector: dict[str, Decimal]
    by_strategy: dict[str, Decimal]


def get_exposure_distribution(
    allocation_set_id: str | None = None,
) -> ExposureDistribution | None:
    """`docs/66` §8: the given (or latest) set's own recorded exposure
    breakdown by asset class / sector / strategy."""
    resolved = _resolve_allocation_set_id(allocation_set_id)
    if resolved is None:
        return None
    snapshot = repository.get_allocation_snapshot_for_set(resolved)
    if snapshot is None:
        return None
    return ExposureDistribution(
        by_asset=snapshot.exposure_by_asset,
        by_sector=snapshot.exposure_by_sector,
        by_strategy=snapshot.exposure_by_strategy,
    )


def list_constraint_violations(
    allocation_set_id: str | None = None,
) -> tuple[repository.AllocationConstraint, ...]:
    """`docs/66` §8: every breached constraint recorded for the given
    (or latest) set."""
    resolved = _resolve_allocation_set_id(allocation_set_id)
    if resolved is None:
        return ()
    return repository.list_breached_constraints_for_allocation_set(resolved)


def compute_allocation_history_depth(opportunity_id: str) -> int:
    """`docs/66` §8: how many times this opportunity's own allocation
    has changed across consecutive allocation sets -- the count of its
    own `AllocationHistory` rows."""
    return len(repository.list_allocation_history_for_opportunity(opportunity_id))


@dataclass(frozen=True, slots=True, kw_only=True)
class MostReallocatedOpportunity:
    opportunity_id: str
    reallocation_count: int


def list_most_reallocated_opportunities(
    limit: int,
) -> tuple[MostReallocatedOpportunity, ...]:
    """`docs/66` §8: opportunities ranked by how many times their own
    allocation has changed across consecutive sets, descending --
    mirrors `research.explainability.monitoring
    .list_most_revised_explanations`'s identical shape one level up.
    Backed by a single grouped SQL count, not an in-Python scan over
    every allocation set's every allocation (`repository
    .count_allocation_history_by_opportunity`)."""
    if limit < 1:
        raise ValueError("limit must be a positive integer")
    counts = repository.count_allocation_history_by_opportunity()
    ranked = sorted(counts.items(), key=lambda item: item[1], reverse=True)
    return tuple(
        MostReallocatedOpportunity(opportunity_id=oid, reallocation_count=count)
        for oid, count in ranked[:limit]
    )
