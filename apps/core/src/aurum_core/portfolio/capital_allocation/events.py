"""Domain events for `AllocationSet` (`docs/66` §3.4, ADR-0050) -- five
kinds named directly by the instruction's own Events section
(`AllocationCalculated`, `AllocationPublished`, `AllocationSuperseded`,
`AllocationArchived`, `AllocationConstraintApplied`) plus one ADR-added
audit event (`AllocationSetRegistered`) for the `draft` status itself.
`record_event`/`list_events_for_allocation_set` are the low-level
append-only primitives every other function in this subpackage
writes/reads through -- a dedicated `allocation_events` table, not a
reuse of `portfolio._events.record_event` (that generic, `subject_id`-
keyed log is shared by every *existing* `portfolio` reporting submodule;
capital allocation instead mirrors `research.explainability`'s own
dedicated, `allocation_set_id`-scoped event log, since a whole 5-state
lifecycle with monotonic status derivation needs its own uncluttered
per-entity log, not a shared platform-wide one)."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.portfolio.capital_allocation.lifecycle import (
    ALL_ALLOCATION_EVENT_KINDS,
    AllocationEventKind,
)
from aurum_core.portfolio.capital_allocation.models import AllocationEventRow
from aurum_core.portfolio.db import session_scope


def record_event(
    *,
    allocation_set_id: str,
    kind: AllocationEventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_ALLOCATION_EVENT_KINDS:
        raise ValueError(
            f"kind must be one of {sorted(ALL_ALLOCATION_EVENT_KINDS)}, got {kind!r}"
        )
    with session_scope() as session:
        session.add(
            AllocationEventRow(
                allocation_set_id=allocation_set_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_allocation_set(
    allocation_set_id: str,
) -> tuple[AllocationEventRow, ...]:
    """Every event ever recorded for `allocation_set_id`, in `id`
    (insertion) order -- the same "append order is the natural, honest
    order" convention every other module's `list_events_for_*` already
    uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(AllocationEventRow)
                .where(AllocationEventRow.allocation_set_id == allocation_set_id)
                .order_by(AllocationEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class AllocationSetRegistered:
    allocation_set_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class AllocationCalculated:
    allocation_set_id: str
    total_opportunities_allocated: int
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class AllocationConstraintApplied:
    allocation_set_id: str
    allocation_constraint_id: str
    constraint_type: str
    breached: bool
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class AllocationPublished:
    allocation_set_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class AllocationSuperseded:
    allocation_set_id: str
    superseded_by_allocation_set_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class AllocationArchived:
    allocation_set_id: str
    reason: str
    at: datetime
