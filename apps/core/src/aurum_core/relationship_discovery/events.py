"""Domain events (`docs/45` §3.4) -- `RelationshipDiscovered`,
`RelationshipValidated`, `RelationshipActivated`, `RelationshipWeakened`,
`RelationshipDecayed`, `RelationshipRetired` are real, importable
dataclasses, not just string labels in a log. `REVALIDATED`/
`VALIDATION_FAILED` are additive, bookkeeping-only event kinds
(disclosed extension, ADR-0029 Decision) -- neither gets a named
dataclass, mirroring `research_scheduler`'s own `RETRIED`/
`REPRIORITIZED`/`JOB_CREATED` precedent. `record_event`/
`list_events_for_relationship` are the low-level append-only primitives
every other function in this package writes/reads through -- mirrors
`research_scheduler.events`/`portfolio._events` exactly.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.relationship_discovery.db import session_scope
from aurum_core.relationship_discovery.lifecycle import ALL_EVENT_KINDS, EventKind
from aurum_core.relationship_discovery.models import RelationshipEventRow


def record_event(
    *,
    relationship_id: str,
    kind: EventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_EVENT_KINDS:
        raise ValueError(f"kind must be one of {sorted(ALL_EVENT_KINDS)}, got {kind!r}")
    with session_scope() as session:
        session.add(
            RelationshipEventRow(
                relationship_id=relationship_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_relationship(
    relationship_id: str,
) -> tuple[RelationshipEventRow, ...]:
    """Every event ever recorded for `relationship_id`, in `id`
    (insertion) order -- the same "append order is the natural, honest
    order" convention `edge.list_edge_observations`/
    `research_scheduler.list_events_for_job` already use."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(RelationshipEventRow)
                .where(RelationshipEventRow.relationship_id == relationship_id)
                .order_by(RelationshipEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class RelationshipDiscovered:
    relationship_id: str
    asset_a: str
    asset_b: str
    relationship_type: str
    metric_value: str
    sample_size: int
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RelationshipValidated:
    relationship_id: str
    metric_value: str
    sample_size: int
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RelationshipActivated:
    relationship_id: str
    activated_by: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RelationshipWeakened:
    relationship_id: str
    stability_score: str
    strength_score: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RelationshipDecayed:
    relationship_id: str
    stability_score: str
    strength_score: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RelationshipRetired:
    relationship_id: str
    reason: str
    at: datetime
