"""Domain events for `Edge` (`docs/62` §3.3, ADR-0046) -- all nine
kinds are named directly by the instruction's own Events section:
`EdgeRegistered`, `EdgeValidated`, `EdgeActivated`,
`EdgeMonitoringStarted`, `EdgeWeakeningDetected`, `EdgeReviewStarted`,
`EdgeRetired`, `EdgeHealthUpdated`, `EdgeEvidenceAdded` -- real,
importable dataclasses. `record_event`/`list_events_for_edge` are the
low-level append-only primitives every other function in this
subpackage writes/reads through -- reusing `research.db.session_scope`
directly (same schema, same engine, no new `db.py` needed).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.research.db import session_scope
from aurum_core.research.edge_lifecycle.lifecycle import (
    ALL_EDGE_EVENT_KINDS,
    EdgeEventKind,
)
from aurum_core.research.edge_lifecycle.models import EdgeEventRow


def record_event(
    *,
    edge_id: str,
    kind: EdgeEventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_EDGE_EVENT_KINDS:
        raise ValueError(
            f"kind must be one of {sorted(ALL_EDGE_EVENT_KINDS)}, got {kind!r}"
        )
    with session_scope() as session:
        session.add(
            EdgeEventRow(
                edge_id=edge_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_edge(edge_id: str) -> tuple[EdgeEventRow, ...]:
    """Every event ever recorded for `edge_id`, in `id` (insertion)
    order -- the same "append order is the natural, honest order"
    convention every other module's `list_events_for_*` already uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(EdgeEventRow)
                .where(EdgeEventRow.edge_id == edge_id)
                .order_by(EdgeEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeRegistered:
    edge_id: str
    edge_type: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeValidated:
    edge_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeActivated:
    edge_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeMonitoringStarted:
    edge_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeWeakeningDetected:
    edge_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeReviewStarted:
    edge_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeRetired:
    edge_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeHealthUpdated:
    edge_id: str
    edge_health_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeEvidenceAdded:
    edge_id: str
    edge_evidence_id: str
    at: datetime
