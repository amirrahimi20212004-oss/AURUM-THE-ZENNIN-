"""The assembled `AllocationSet`/`Allocation`/`AllocationConstraint`/
`AllocationHistory`/`AllocationSnapshot` read models (`docs/66` §4/§7).
`AllocationSet` mirrors `research.explainability.Explanation`'s own
"immutable row + status resolved fresh from the event log" assembly,
using the same monotonic-status-index technique. `Allocation`/
`AllocationConstraint`/`AllocationHistory`/`AllocationSnapshot` are
plain immutable rows -- none has a lifecycle diagram of its own.

`AllocationSet` is a **global singleton concept** (ADR-0050 Context) --
`get_latest_allocation_set`/`get_current_allocation_set` take no key at
all, unlike every prior milestone's per-target/per-edge equivalent.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select

from aurum_core.common.time import require_utc
from aurum_core.portfolio.capital_allocation.events import (
    list_events_for_allocation_set,
)
from aurum_core.portfolio.capital_allocation.lifecycle import (
    AllocationStatus,
)
from aurum_core.portfolio.capital_allocation.models import (
    AllocationConstraintRow,
    AllocationHistoryRow,
    AllocationRow,
    AllocationSetRow,
    AllocationSnapshotRow,
)
from aurum_core.portfolio.db import session_scope


class DuplicateAllocationSetError(ValueError):
    """Raised when `insert_allocation_set` is asked to create an
    `allocation_set_id` that already exists -- a fact, never silently
    overwritten (docs/02 P-06)."""


class DuplicateAllocationError(ValueError):
    """Raised when `insert_allocation` is asked to create an
    `allocation_id` that already exists."""


class DuplicateAllocationConstraintError(ValueError):
    """Raised when `insert_allocation_constraint` is asked to create an
    `allocation_constraint_id` that already exists."""


class DuplicateAllocationHistoryError(ValueError):
    """Raised when `insert_allocation_history` is asked to create an
    `allocation_history_id` that already exists."""


class DuplicateAllocationSnapshotError(ValueError):
    """Raised when `insert_allocation_snapshot` is asked to create an
    `allocation_snapshot_id` that already exists."""


_STATUS_BY_INDEX: dict[int, AllocationStatus] = {
    0: "draft",
    1: "calculated",
    2: "published",
    3: "superseded",
    4: "archived",
}

_EVENT_KIND_TO_INDEX: dict[str, int] = {
    "AllocationCalculated": 1,
    "AllocationPublished": 2,
    "AllocationSuperseded": 3,
    "AllocationArchived": 4,
}


@dataclass(frozen=True, slots=True, kw_only=True)
class AllocationSet:
    allocation_set_id: str
    version: int
    status: AllocationStatus
    parameters_version: str
    cash_reserve_weight: Decimal
    total_opportunities_considered: int
    total_opportunities_allocated: int
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class Allocation:
    allocation_id: str
    allocation_set_id: str
    opportunity_id: str
    edge_id: str
    rank: int
    allocation_score: Decimal
    recommended_weight: Decimal
    normalized_weight: Decimal
    components: dict[str, Decimal]
    supporting_explanation_id: str | None
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class AllocationConstraint:
    allocation_constraint_id: str
    allocation_set_id: str
    constraint_type: str
    target_reference: str
    limit_value: Decimal
    observed_value: Decimal
    breached: bool
    action_taken: str
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class AllocationHistory:
    allocation_history_id: str
    opportunity_id: str
    previous_allocation_id: str
    new_allocation_id: str
    previous_weight: Decimal
    new_weight: Decimal
    previous_rank: int
    new_rank: int
    new_allocation_set_version: int
    recorded_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class AllocationSnapshot:
    allocation_snapshot_id: str
    allocation_set_id: str
    total_allocated_weight: Decimal
    cash_reserve_weight: Decimal
    concentration_index: Decimal
    exposure_by_asset: dict[str, Decimal]
    exposure_by_sector: dict[str, Decimal]
    exposure_by_strategy: dict[str, Decimal]
    opportunity_count: int
    created_at: datetime


# --- AllocationSet -------------------------------------------------


def insert_allocation_set(
    *,
    allocation_set_id: str,
    version: int,
    parameters_version: str,
    cash_reserve_weight: Decimal,
    total_opportunities_considered: int,
    total_opportunities_allocated: int,
    created_at: datetime,
) -> None:
    if not allocation_set_id.strip():
        raise ValueError("allocation_set_id must be a non-empty string")
    if version < 1:
        raise ValueError(f"version must be at least 1, got {version}")
    if not parameters_version.strip():
        raise ValueError("parameters_version must be a non-empty string")
    if not (Decimal(0) <= cash_reserve_weight <= Decimal(1)):
        raise ValueError("cash_reserve_weight must be in [0, 1]")
    if total_opportunities_considered < 0:
        raise ValueError("total_opportunities_considered must be non-negative")
    if total_opportunities_allocated < 0:
        raise ValueError("total_opportunities_allocated must be non-negative")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(AllocationSetRow, allocation_set_id) is not None:
            raise DuplicateAllocationSetError(
                f"allocation_set_id {allocation_set_id!r} already exists"
            )
        session.add(
            AllocationSetRow(
                allocation_set_id=allocation_set_id,
                version=version,
                parameters_version=parameters_version,
                cash_reserve_weight=cash_reserve_weight,
                total_opportunities_considered=total_opportunities_considered,
                total_opportunities_allocated=total_opportunities_allocated,
                created_at=created_at,
            )
        )


def get_allocation_set_row(allocation_set_id: str) -> AllocationSetRow | None:
    with session_scope() as session:
        return session.get(AllocationSetRow, allocation_set_id)


def assemble_allocation_set(allocation_set_id: str) -> AllocationSet:
    row = get_allocation_set_row(allocation_set_id)
    if row is None:
        raise LookupError(f"no allocation set {allocation_set_id!r}")
    events = list_events_for_allocation_set(allocation_set_id)

    status_index = 0
    for event in events:
        index = _EVENT_KIND_TO_INDEX.get(event.kind)
        if index is not None:
            status_index = max(status_index, index)
    status: AllocationStatus = _STATUS_BY_INDEX[status_index]

    return AllocationSet(
        allocation_set_id=row.allocation_set_id,
        version=row.version,
        status=status,
        parameters_version=row.parameters_version,
        cash_reserve_weight=row.cash_reserve_weight,
        total_opportunities_considered=row.total_opportunities_considered,
        total_opportunities_allocated=row.total_opportunities_allocated,
        created_at=row.created_at,
    )


def _list_all_allocation_set_ids() -> tuple[str, ...]:
    with session_scope() as session:
        rows = (
            session.execute(select(AllocationSetRow).order_by(AllocationSetRow.version))
            .scalars()
            .all()
        )
        return tuple(row.allocation_set_id for row in rows)


def list_all_allocation_sets() -> tuple[AllocationSet, ...]:
    """Every allocation set ever computed, oldest (lowest version)
    first -- the shared base every other status/monitoring query
    filters or sorts from."""
    return tuple(assemble_allocation_set(sid) for sid in _list_all_allocation_set_ids())


def list_allocation_sets_by_status(
    status: AllocationStatus,
) -> tuple[AllocationSet, ...]:
    return tuple(s for s in list_all_allocation_sets() if s.status == status)


def list_published_allocation_sets() -> tuple[AllocationSet, ...]:
    """`docs/66` §7: "Retrieve Published Allocations"."""
    return list_allocation_sets_by_status("published")


def list_archived_allocation_sets() -> tuple[AllocationSet, ...]:
    """`docs/66` §7: "Retrieve Archived Allocations"."""
    return list_allocation_sets_by_status("archived")


def get_latest_allocation_set() -> AllocationSet | None:
    """`docs/66` §7: "Retrieve Latest Allocation" -- the highest
    `version` ever computed, regardless of status. A global singleton
    lookup: there is exactly one portfolio, so no key is needed
    (ADR-0050 Context). A direct, single-row query (`ORDER BY version
    DESC LIMIT 1`) -- deliberately not `max(list_all_allocation_sets(),
    ...)`, which would assemble every allocation set's own full status
    (an event-log query each) just to keep the highest version. This is
    the exact, disclosed, found-and-fixed Milestone 47 performance
    lesson (`[[aurum-test-isolation-pattern]]`) applied proactively:
    monitoring's own `_resolve_allocation_set_id` calls this on every
    query, so its cost must stay O(1) in accumulated allocation-set
    history, not O(history)."""
    with session_scope() as session:
        row = session.execute(
            select(AllocationSetRow).order_by(AllocationSetRow.version.desc()).limit(1)
        ).scalar_one_or_none()
        if row is None:
            return None
        allocation_set_id = row.allocation_set_id
    return assemble_allocation_set(allocation_set_id)


def get_allocation_set_by_version(version: int) -> AllocationSet | None:
    for allocation_set in list_all_allocation_sets():
        if allocation_set.version == version:
            return allocation_set
    return None


def get_current_allocation_set(
    *, exclude_allocation_set_id: str | None = None
) -> AllocationSet | None:
    """The single non-terminal (`draft`/`calculated`/`published`)
    allocation set, if any -- used by `register_allocation_set` to find
    whichever set a new registration should supersede. Global singleton,
    no key (ADR-0050 Context). Scans candidate ids newest-first and
    stops at the first non-terminal one found -- in ordinary operation
    every new registration immediately supersedes whichever set was
    previously current, so at most the most recent one or two sets are
    ever assembled, never the entire history (the same proactive
    application of the Milestone 47 performance lesson as
    `get_latest_allocation_set`)."""
    with session_scope() as session:
        candidate_ids = tuple(
            session.execute(
                select(AllocationSetRow.allocation_set_id).order_by(
                    AllocationSetRow.version.desc()
                )
            )
            .scalars()
            .all()
        )
    for allocation_set_id in candidate_ids:
        if allocation_set_id == exclude_allocation_set_id:
            continue
        candidate = assemble_allocation_set(allocation_set_id)
        if candidate.status in ("draft", "calculated", "published"):
            return candidate
    return None


# --- Allocation -------------------------------------------------


def insert_allocation(
    *,
    allocation_id: str,
    allocation_set_id: str,
    opportunity_id: str,
    edge_id: str,
    rank: int,
    allocation_score: Decimal,
    recommended_weight: Decimal,
    normalized_weight: Decimal,
    components: dict[str, Decimal],
    supporting_explanation_id: str | None,
    created_at: datetime,
) -> None:
    if not allocation_id.strip():
        raise ValueError("allocation_id must be a non-empty string")
    if rank < 1:
        raise ValueError(f"rank must be at least 1, got {rank}")
    if not (Decimal(0) <= normalized_weight <= Decimal(1)):
        raise ValueError("normalized_weight must be in [0, 1]")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(AllocationRow, allocation_id) is not None:
            raise DuplicateAllocationError(
                f"allocation_id {allocation_id!r} already exists"
            )
        session.add(
            AllocationRow(
                allocation_id=allocation_id,
                allocation_set_id=allocation_set_id,
                opportunity_id=opportunity_id,
                edge_id=edge_id,
                rank=rank,
                allocation_score=allocation_score,
                recommended_weight=recommended_weight,
                normalized_weight=normalized_weight,
                components={k: str(v) for k, v in components.items()},
                supporting_explanation_id=supporting_explanation_id,
                created_at=created_at,
            )
        )


def get_allocation_row(allocation_id: str) -> AllocationRow | None:
    with session_scope() as session:
        return session.get(AllocationRow, allocation_id)


def _components_to_decimal(raw: dict[str, Any]) -> dict[str, Decimal]:
    return {key: Decimal(value) for key, value in raw.items()}


def assemble_allocation(allocation_id: str) -> Allocation:
    row = get_allocation_row(allocation_id)
    if row is None:
        raise LookupError(f"no allocation {allocation_id!r}")
    return Allocation(
        allocation_id=row.allocation_id,
        allocation_set_id=row.allocation_set_id,
        opportunity_id=row.opportunity_id,
        edge_id=row.edge_id,
        rank=row.rank,
        allocation_score=row.allocation_score,
        recommended_weight=row.recommended_weight,
        normalized_weight=row.normalized_weight,
        components=_components_to_decimal(row.components),
        supporting_explanation_id=row.supporting_explanation_id,
        created_at=row.created_at,
    )


def list_allocations_for_set(allocation_set_id: str) -> tuple[Allocation, ...]:
    """Every `Allocation` row for one allocation set, `rank` ascending
    -- the full recommendation for that cycle."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(AllocationRow)
                .where(AllocationRow.allocation_set_id == allocation_set_id)
                .order_by(AllocationRow.rank)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.allocation_id for row in rows)
    return tuple(assemble_allocation(aid) for aid in ids)


def list_allocations_by_opportunity(opportunity_id: str) -> tuple[Allocation, ...]:
    """`docs/66` §7: "Retrieve Allocations by Opportunity" -- every
    allocation this opportunity has ever received, across every
    allocation set, oldest first."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(AllocationRow)
                .where(AllocationRow.opportunity_id == opportunity_id)
                .order_by(AllocationRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.allocation_id for row in rows)
    return tuple(assemble_allocation(aid) for aid in ids)


def list_allocations_by_edge(edge_id: str) -> tuple[Allocation, ...]:
    """`docs/66` §7: "Retrieve Allocations by Edge"."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(AllocationRow)
                .where(AllocationRow.edge_id == edge_id)
                .order_by(AllocationRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.allocation_id for row in rows)
    return tuple(assemble_allocation(aid) for aid in ids)


def count_all_allocations() -> int:
    """A direct `COUNT(*)` -- deliberately not
    `sum(len(list_allocations_for_set(s)) for s in list_all_...())`,
    which would assemble every single `Allocation` row ever persisted
    (including each one's own JSONB `components` decode) just to count
    them, an unbounded-with-history cost for a monitoring query expected
    to be cheap (proactive application of the Milestone 47 performance
    lesson, `[[aurum-test-isolation-pattern]]`)."""
    with session_scope() as session:
        return session.execute(
            select(func.count()).select_from(AllocationRow)
        ).scalar_one()


def count_allocation_history_by_opportunity() -> dict[str, int]:
    """A single grouped `COUNT(*) ... GROUP BY opportunity_id` query --
    deliberately not an in-Python loop over every allocation set's own
    every allocation, for the identical reason `count_all_allocations`
    documents."""
    with session_scope() as session:
        rows = session.execute(
            select(AllocationHistoryRow.opportunity_id, func.count()).group_by(
                AllocationHistoryRow.opportunity_id
            )
        ).all()
    return {row[0]: row[1] for row in rows}


def get_latest_allocation_for_opportunity(opportunity_id: str) -> Allocation | None:
    """A direct, single-row query (`ORDER BY created_at DESC LIMIT 1`)
    -- deliberately not `list_allocations_by_opportunity(...)[-1]`,
    which fetches and assembles an opportunity's *entire* allocation
    history just to discard all but the last row. This mirrors the
    exact, disclosed, found-and-fixed Milestone 47 performance lesson
    (`[[aurum-test-isolation-pattern]]`): any "get latest" repository
    function must be a direct bounded query, never a full-history
    fetch-then-slice, so its own cost stays O(1) in accumulated history
    depth rather than compounding across every future allocation cycle
    computed against this project's shared, never-reset test database."""
    with session_scope() as session:
        row = session.execute(
            select(AllocationRow)
            .where(AllocationRow.opportunity_id == opportunity_id)
            .order_by(AllocationRow.created_at.desc())
            .limit(1)
        ).scalar_one_or_none()
        if row is None:
            return None
        allocation_id = row.allocation_id
    return assemble_allocation(allocation_id)


# --- AllocationConstraint -------------------------------------------------


def insert_allocation_constraint(
    *,
    allocation_constraint_id: str,
    allocation_set_id: str,
    constraint_type: str,
    target_reference: str,
    limit_value: Decimal,
    observed_value: Decimal,
    breached: bool,
    action_taken: str,
    created_at: datetime,
) -> None:
    if not allocation_constraint_id.strip():
        raise ValueError("allocation_constraint_id must be a non-empty string")
    if not constraint_type.strip():
        raise ValueError("constraint_type must be a non-empty string")
    if not target_reference.strip():
        raise ValueError("target_reference must be a non-empty string")
    if not action_taken.strip():
        raise ValueError("action_taken must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(AllocationConstraintRow, allocation_constraint_id) is not None:
            raise DuplicateAllocationConstraintError(
                f"allocation_constraint_id {allocation_constraint_id!r} already "
                "exists"
            )
        session.add(
            AllocationConstraintRow(
                allocation_constraint_id=allocation_constraint_id,
                allocation_set_id=allocation_set_id,
                constraint_type=constraint_type,
                target_reference=target_reference,
                limit_value=limit_value,
                observed_value=observed_value,
                breached=breached,
                action_taken=action_taken,
                created_at=created_at,
            )
        )


def get_allocation_constraint_row(
    allocation_constraint_id: str,
) -> AllocationConstraintRow | None:
    with session_scope() as session:
        return session.get(AllocationConstraintRow, allocation_constraint_id)


def assemble_allocation_constraint(
    allocation_constraint_id: str,
) -> AllocationConstraint:
    row = get_allocation_constraint_row(allocation_constraint_id)
    if row is None:
        raise LookupError(f"no allocation constraint {allocation_constraint_id!r}")
    return AllocationConstraint(
        allocation_constraint_id=row.allocation_constraint_id,
        allocation_set_id=row.allocation_set_id,
        constraint_type=row.constraint_type,
        target_reference=row.target_reference,
        limit_value=row.limit_value,
        observed_value=row.observed_value,
        breached=row.breached,
        action_taken=row.action_taken,
        created_at=row.created_at,
    )


def list_constraints_for_allocation_set(
    allocation_set_id: str,
) -> tuple[AllocationConstraint, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(AllocationConstraintRow)
                .where(AllocationConstraintRow.allocation_set_id == allocation_set_id)
                .order_by(AllocationConstraintRow.allocation_constraint_id)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.allocation_constraint_id for row in rows)
    return tuple(assemble_allocation_constraint(cid) for cid in ids)


def list_breached_constraints_for_allocation_set(
    allocation_set_id: str,
) -> tuple[AllocationConstraint, ...]:
    return tuple(
        c for c in list_constraints_for_allocation_set(allocation_set_id) if c.breached
    )


# --- AllocationHistory -------------------------------------------------


def insert_allocation_history(
    *,
    allocation_history_id: str,
    opportunity_id: str,
    previous_allocation_id: str,
    new_allocation_id: str,
    previous_weight: Decimal,
    new_weight: Decimal,
    previous_rank: int,
    new_rank: int,
    new_allocation_set_version: int,
    recorded_at: datetime,
) -> None:
    if not allocation_history_id.strip():
        raise ValueError("allocation_history_id must be a non-empty string")
    require_utc(recorded_at, field_name="recorded_at")
    with session_scope() as session:
        if session.get(AllocationHistoryRow, allocation_history_id) is not None:
            raise DuplicateAllocationHistoryError(
                f"allocation_history_id {allocation_history_id!r} already exists"
            )
        session.add(
            AllocationHistoryRow(
                allocation_history_id=allocation_history_id,
                opportunity_id=opportunity_id,
                previous_allocation_id=previous_allocation_id,
                new_allocation_id=new_allocation_id,
                previous_weight=previous_weight,
                new_weight=new_weight,
                previous_rank=previous_rank,
                new_rank=new_rank,
                new_allocation_set_version=new_allocation_set_version,
                recorded_at=recorded_at,
            )
        )


def get_allocation_history_row(
    allocation_history_id: str,
) -> AllocationHistoryRow | None:
    with session_scope() as session:
        return session.get(AllocationHistoryRow, allocation_history_id)


def assemble_allocation_history(allocation_history_id: str) -> AllocationHistory:
    row = get_allocation_history_row(allocation_history_id)
    if row is None:
        raise LookupError(f"no allocation history {allocation_history_id!r}")
    return AllocationHistory(
        allocation_history_id=row.allocation_history_id,
        opportunity_id=row.opportunity_id,
        previous_allocation_id=row.previous_allocation_id,
        new_allocation_id=row.new_allocation_id,
        previous_weight=row.previous_weight,
        new_weight=row.new_weight,
        previous_rank=row.previous_rank,
        new_rank=row.new_rank,
        new_allocation_set_version=row.new_allocation_set_version,
        recorded_at=row.recorded_at,
    )


def list_allocation_history_for_opportunity(
    opportunity_id: str,
) -> tuple[AllocationHistory, ...]:
    """`docs/66` §7: "Retrieve Allocation History" -- the denormalized
    weight/rank delta log for one opportunity, chronological."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(AllocationHistoryRow)
                .where(AllocationHistoryRow.opportunity_id == opportunity_id)
                .order_by(AllocationHistoryRow.new_allocation_set_version)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.allocation_history_id for row in rows)
    return tuple(assemble_allocation_history(hid) for hid in ids)


# --- AllocationSnapshot -------------------------------------------------


def insert_allocation_snapshot(
    *,
    allocation_snapshot_id: str,
    allocation_set_id: str,
    total_allocated_weight: Decimal,
    cash_reserve_weight: Decimal,
    concentration_index: Decimal,
    exposure_by_asset: dict[str, Decimal],
    exposure_by_sector: dict[str, Decimal],
    exposure_by_strategy: dict[str, Decimal],
    opportunity_count: int,
    created_at: datetime,
) -> None:
    if not allocation_snapshot_id.strip():
        raise ValueError("allocation_snapshot_id must be a non-empty string")
    if opportunity_count < 0:
        raise ValueError("opportunity_count must be non-negative")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(AllocationSnapshotRow, allocation_snapshot_id) is not None:
            raise DuplicateAllocationSnapshotError(
                f"allocation_snapshot_id {allocation_snapshot_id!r} already exists"
            )
        session.add(
            AllocationSnapshotRow(
                allocation_snapshot_id=allocation_snapshot_id,
                allocation_set_id=allocation_set_id,
                total_allocated_weight=total_allocated_weight,
                cash_reserve_weight=cash_reserve_weight,
                concentration_index=concentration_index,
                exposure_by_asset={k: str(v) for k, v in exposure_by_asset.items()},
                exposure_by_sector={k: str(v) for k, v in exposure_by_sector.items()},
                exposure_by_strategy={
                    k: str(v) for k, v in exposure_by_strategy.items()
                },
                opportunity_count=opportunity_count,
                created_at=created_at,
            )
        )


def get_allocation_snapshot_row(
    allocation_snapshot_id: str,
) -> AllocationSnapshotRow | None:
    with session_scope() as session:
        return session.get(AllocationSnapshotRow, allocation_snapshot_id)


def assemble_allocation_snapshot(allocation_snapshot_id: str) -> AllocationSnapshot:
    row = get_allocation_snapshot_row(allocation_snapshot_id)
    if row is None:
        raise LookupError(f"no allocation snapshot {allocation_snapshot_id!r}")
    return AllocationSnapshot(
        allocation_snapshot_id=row.allocation_snapshot_id,
        allocation_set_id=row.allocation_set_id,
        total_allocated_weight=row.total_allocated_weight,
        cash_reserve_weight=row.cash_reserve_weight,
        concentration_index=row.concentration_index,
        exposure_by_asset=_components_to_decimal(row.exposure_by_asset),
        exposure_by_sector=_components_to_decimal(row.exposure_by_sector),
        exposure_by_strategy=_components_to_decimal(row.exposure_by_strategy),
        opportunity_count=row.opportunity_count,
        created_at=row.created_at,
    )


def get_allocation_snapshot_for_set(
    allocation_set_id: str,
) -> AllocationSnapshot | None:
    with session_scope() as session:
        row = session.execute(
            select(AllocationSnapshotRow).where(
                AllocationSnapshotRow.allocation_set_id == allocation_set_id
            )
        ).scalar_one_or_none()
        if row is None:
            return None
        snapshot_id = row.allocation_snapshot_id
    return assemble_allocation_snapshot(snapshot_id)


def list_allocation_snapshots() -> tuple[AllocationSnapshot, ...]:
    """`docs/66` §7: "Retrieve Allocation Snapshots" -- every aggregate
    resulting-portfolio-state record ever produced, oldest first."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(AllocationSnapshotRow).order_by(AllocationSnapshotRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.allocation_snapshot_id for row in rows)
    return tuple(assemble_allocation_snapshot(sid) for sid in ids)


__all__ = [
    "Allocation",
    "AllocationConstraint",
    "AllocationHistory",
    "AllocationSet",
    "AllocationSnapshot",
    "DuplicateAllocationConstraintError",
    "DuplicateAllocationError",
    "DuplicateAllocationHistoryError",
    "DuplicateAllocationSetError",
    "DuplicateAllocationSnapshotError",
    "assemble_allocation",
    "assemble_allocation_constraint",
    "assemble_allocation_history",
    "assemble_allocation_set",
    "assemble_allocation_snapshot",
    "count_all_allocations",
    "count_allocation_history_by_opportunity",
    "get_allocation_constraint_row",
    "get_allocation_history_row",
    "get_allocation_row",
    "get_allocation_set_by_version",
    "get_allocation_set_row",
    "get_allocation_snapshot_for_set",
    "get_allocation_snapshot_row",
    "get_current_allocation_set",
    "get_latest_allocation_for_opportunity",
    "get_latest_allocation_set",
    "insert_allocation",
    "insert_allocation_constraint",
    "insert_allocation_history",
    "insert_allocation_set",
    "insert_allocation_snapshot",
    "list_all_allocation_sets",
    "list_allocation_history_for_opportunity",
    "list_allocation_sets_by_status",
    "list_allocation_snapshots",
    "list_allocations_by_edge",
    "list_allocations_by_opportunity",
    "list_allocations_for_set",
    "list_archived_allocation_sets",
    "list_breached_constraints_for_allocation_set",
    "list_constraints_for_allocation_set",
    "list_published_allocation_sets",
]
