"""The assembled `Edge`/`EdgeEvidence`/`EdgeHealth`/`EdgeLifecycleEvent`
read models (`docs/62` §4/§7). `Edge` mirrors `analytics.correlation`/
`.cointegration`/`.lead_lag`/`.regime`'s "immutable row + fields
resolved fresh from the event log" assembly, extended here to a
seven-state chain via the same monotonic-status-index technique
(ADR-0046 Context). `EdgeEvidence`/`EdgeHealth` are both plain immutable
rows -- neither has a lifecycle diagram of its own. `EdgeLifecycleEvent`
is the public, assembled form of the same append-only log `events.py`
writes to.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select

from aurum_core.common.time import require_utc
from aurum_core.research.db import session_scope
from aurum_core.research.edge_lifecycle.events import list_events_for_edge
from aurum_core.research.edge_lifecycle.lifecycle import EdgeStatus
from aurum_core.research.edge_lifecycle.models import (
    EdgeEvidenceRow,
    EdgeHealthRow,
    EdgeRow,
)


class DuplicateEdgeError(ValueError):
    """Raised when `insert_edge` is asked to create an `edge_id` that
    already exists -- a fact, never silently overwritten (docs/02
    P-06)."""


class DuplicateEdgeEvidenceError(ValueError):
    """Raised when `insert_edge_evidence` is asked to create an
    `edge_evidence_id` that already exists."""


class DuplicateEdgeHealthError(ValueError):
    """Raised when `insert_edge_health` is asked to create an
    `edge_health_id` that already exists."""


_STATUS_BY_INDEX: dict[int, EdgeStatus] = {
    0: "candidate",
    1: "validated",
    2: "active",
    3: "monitoring",
    4: "weakening",
    5: "under_review",
    6: "retired",
}

_EVENT_KIND_TO_INDEX: dict[str, int] = {
    "EdgeValidated": 1,
    "EdgeActivated": 2,
    "EdgeMonitoringStarted": 3,
    "EdgeWeakeningDetected": 4,
    "EdgeReviewStarted": 5,
    "EdgeRetired": 6,
}


@dataclass(frozen=True, slots=True, kw_only=True)
class Edge:
    edge_id: str
    edge_type: str
    regime_context: str | None
    status: EdgeStatus
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeEvidence:
    edge_evidence_id: str
    edge_id: str
    analysis_type: str
    analysis_reference: str
    recorded_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeHealth:
    edge_health_id: str
    edge_id: str
    health_score: Decimal
    confidence: Decimal
    stability: Decimal
    durability: Decimal
    regime_consistency: Decimal
    supporting_evidence_count: int
    last_validation: datetime
    version: int
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeLifecycleEvent:
    edge_id: str
    kind: str
    payload: dict[str, Any]
    recorded_at: datetime


def insert_edge(
    *,
    edge_id: str,
    edge_type: str,
    regime_context: str | None,
    created_at: datetime,
) -> None:
    if not edge_id.strip():
        raise ValueError("edge_id must be a non-empty string")
    if not edge_type.strip():
        raise ValueError("edge_type must be a non-empty string")
    if regime_context is not None and not regime_context.strip():
        raise ValueError("regime_context must be a non-empty string if supplied")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(EdgeRow, edge_id) is not None:
            raise DuplicateEdgeError(f"edge_id {edge_id!r} already exists")
        session.add(
            EdgeRow(
                edge_id=edge_id,
                edge_type=edge_type,
                regime_context=regime_context,
                created_at=created_at,
            )
        )


def get_edge_row(edge_id: str) -> EdgeRow | None:
    with session_scope() as session:
        return session.get(EdgeRow, edge_id)


def assemble_edge(edge_id: str) -> Edge:
    row = get_edge_row(edge_id)
    if row is None:
        raise LookupError(f"no edge {edge_id!r}")
    events = list_events_for_edge(edge_id)

    # Same monotonic-status-index technique `analytics.correlation`/
    # `.cointegration`/`.lead_lag`/`.regime` introduced: this lifecycle
    # has no branch at all, so status is the *highest* status index any
    # recorded event reaches, not a branching if/elif chain (ADR-0046
    # Decision).
    status_index = 0
    for event in events:
        index = _EVENT_KIND_TO_INDEX.get(event.kind)
        if index is not None:
            status_index = max(status_index, index)
    status: EdgeStatus = _STATUS_BY_INDEX[status_index]

    return Edge(
        edge_id=row.edge_id,
        edge_type=row.edge_type,
        regime_context=row.regime_context,
        status=status,
        created_at=row.created_at,
    )


def _list_all_edge_ids() -> tuple[str, ...]:
    with session_scope() as session:
        rows = (
            session.execute(select(EdgeRow).order_by(EdgeRow.created_at))
            .scalars()
            .all()
        )
        return tuple(row.edge_id for row in rows)


def list_all_edges() -> tuple[Edge, ...]:
    """Every registered edge, oldest first -- the shared base every
    other status/monitoring query filters or sorts from."""
    return tuple(assemble_edge(eid) for eid in _list_all_edge_ids())


def list_edges_by_status(status: EdgeStatus) -> tuple[Edge, ...]:
    return tuple(e for e in list_all_edges() if e.status == status)


def list_active_edges() -> tuple[Edge, ...]:
    return list_edges_by_status("active")


def list_candidate_edges() -> tuple[Edge, ...]:
    return list_edges_by_status("candidate")


def list_weakening_edges() -> tuple[Edge, ...]:
    return list_edges_by_status("weakening")


def list_retired_edges() -> tuple[Edge, ...]:
    return list_edges_by_status("retired")


def list_edge_lifecycle_events(edge_id: str) -> tuple[EdgeLifecycleEvent, ...]:
    """`docs/62` §7: "Retrieve Edge History" -- the same append-only
    log `assemble_edge` derives status from, exposed publicly."""
    events = list_events_for_edge(edge_id)
    return tuple(
        EdgeLifecycleEvent(
            edge_id=event.edge_id,
            kind=event.kind,
            payload=event.payload,
            recorded_at=event.recorded_at,
        )
        for event in events
    )


def insert_edge_evidence(
    *,
    edge_evidence_id: str,
    edge_id: str,
    analysis_type: str,
    analysis_reference: str,
    recorded_at: datetime,
) -> None:
    if not edge_evidence_id.strip():
        raise ValueError("edge_evidence_id must be a non-empty string")
    if not analysis_type.strip():
        raise ValueError("analysis_type must be a non-empty string")
    if not analysis_reference.strip():
        raise ValueError("analysis_reference must be a non-empty string")
    require_utc(recorded_at, field_name="recorded_at")
    with session_scope() as session:
        if session.get(EdgeEvidenceRow, edge_evidence_id) is not None:
            raise DuplicateEdgeEvidenceError(
                f"edge_evidence_id {edge_evidence_id!r} already exists"
            )
        session.add(
            EdgeEvidenceRow(
                edge_evidence_id=edge_evidence_id,
                edge_id=edge_id,
                analysis_type=analysis_type,
                analysis_reference=analysis_reference,
                recorded_at=recorded_at,
            )
        )


def get_edge_evidence_row(edge_evidence_id: str) -> EdgeEvidenceRow | None:
    with session_scope() as session:
        return session.get(EdgeEvidenceRow, edge_evidence_id)


def assemble_edge_evidence(edge_evidence_id: str) -> EdgeEvidence:
    row = get_edge_evidence_row(edge_evidence_id)
    if row is None:
        raise LookupError(f"no edge evidence {edge_evidence_id!r}")
    return EdgeEvidence(
        edge_evidence_id=row.edge_evidence_id,
        edge_id=row.edge_id,
        analysis_type=row.analysis_type,
        analysis_reference=row.analysis_reference,
        recorded_at=row.recorded_at,
    )


def list_edge_evidence(edge_id: str) -> tuple[EdgeEvidence, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(EdgeEvidenceRow)
                .where(EdgeEvidenceRow.edge_id == edge_id)
                .order_by(EdgeEvidenceRow.recorded_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.edge_evidence_id for row in rows)
    return tuple(assemble_edge_evidence(eid) for eid in ids)


def list_edges_by_analysis_reference(analysis_reference: str) -> tuple[Edge, ...]:
    """`docs/62` §7: "Retrieve Edges by Analysis" -- joins through
    `EdgeEvidence`'s own opaque reference, never dereferencing it."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(EdgeEvidenceRow).where(
                    EdgeEvidenceRow.analysis_reference == analysis_reference
                )
            )
            .scalars()
            .all()
        )
        edge_ids = {row.edge_id for row in rows}
    return tuple(assemble_edge(eid) for eid in sorted(edge_ids))


def list_edges_by_regime(regime_context: str) -> tuple[Edge, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(EdgeRow)
                .where(EdgeRow.regime_context == regime_context)
                .order_by(EdgeRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.edge_id for row in rows)
    return tuple(assemble_edge(eid) for eid in ids)


def insert_edge_health(
    *,
    edge_health_id: str,
    edge_id: str,
    health_score: Decimal,
    confidence: Decimal,
    stability: Decimal,
    durability: Decimal,
    regime_consistency: Decimal,
    supporting_evidence_count: int,
    last_validation: datetime,
    version: int,
    created_at: datetime,
) -> None:
    if not edge_health_id.strip():
        raise ValueError("edge_health_id must be a non-empty string")
    if version < 1:
        raise ValueError(f"version must be at least 1, got {version}")
    require_utc(last_validation, field_name="last_validation")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(EdgeHealthRow, edge_health_id) is not None:
            raise DuplicateEdgeHealthError(
                f"edge_health_id {edge_health_id!r} already exists"
            )
        session.add(
            EdgeHealthRow(
                edge_health_id=edge_health_id,
                edge_id=edge_id,
                health_score=health_score,
                confidence=confidence,
                stability=stability,
                durability=durability,
                regime_consistency=regime_consistency,
                supporting_evidence_count=supporting_evidence_count,
                last_validation=last_validation,
                version=version,
                created_at=created_at,
            )
        )


def get_edge_health_row(edge_health_id: str) -> EdgeHealthRow | None:
    with session_scope() as session:
        return session.get(EdgeHealthRow, edge_health_id)


def assemble_edge_health(edge_health_id: str) -> EdgeHealth:
    row = get_edge_health_row(edge_health_id)
    if row is None:
        raise LookupError(f"no edge health {edge_health_id!r}")
    return EdgeHealth(
        edge_health_id=row.edge_health_id,
        edge_id=row.edge_id,
        health_score=row.health_score,
        confidence=row.confidence,
        stability=row.stability,
        durability=row.durability,
        regime_consistency=row.regime_consistency,
        supporting_evidence_count=row.supporting_evidence_count,
        last_validation=row.last_validation,
        version=row.version,
        created_at=row.created_at,
    )


def list_edge_health_history(edge_id: str) -> tuple[EdgeHealth, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(EdgeHealthRow)
                .where(EdgeHealthRow.edge_id == edge_id)
                .order_by(EdgeHealthRow.version)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.edge_health_id for row in rows)
    return tuple(assemble_edge_health(hid) for hid in ids)


def get_latest_edge_health(edge_id: str) -> EdgeHealth | None:
    history = list_edge_health_history(edge_id)
    if not history:
        return None
    return history[-1]


def list_edges_by_confidence(minimum_confidence: Decimal) -> tuple[Edge, ...]:
    """`docs/62` §7: "Retrieve Edges by Confidence" -- filters by each
    edge's own *latest* recorded `EdgeHealth.confidence`, descending.
    Edges with no recorded health are excluded (there is nothing to
    compare against `minimum_confidence`)."""
    results: list[tuple[Decimal, Edge]] = []
    for edge_id in _list_all_edge_ids():
        latest = get_latest_edge_health(edge_id)
        if latest is None:
            continue
        if latest.confidence >= minimum_confidence:
            results.append((latest.confidence, assemble_edge(edge_id)))
    results.sort(key=lambda item: item[0], reverse=True)
    return tuple(edge for _, edge in results)


__all__ = [
    "DuplicateEdgeError",
    "DuplicateEdgeEvidenceError",
    "DuplicateEdgeHealthError",
    "Edge",
    "EdgeEvidence",
    "EdgeHealth",
    "EdgeLifecycleEvent",
    "assemble_edge",
    "assemble_edge_evidence",
    "assemble_edge_health",
    "get_edge_evidence_row",
    "get_edge_health_row",
    "get_edge_row",
    "get_latest_edge_health",
    "insert_edge",
    "insert_edge_evidence",
    "insert_edge_health",
    "list_active_edges",
    "list_all_edges",
    "list_candidate_edges",
    "list_edge_evidence",
    "list_edge_health_history",
    "list_edge_lifecycle_events",
    "list_edges_by_analysis_reference",
    "list_edges_by_confidence",
    "list_edges_by_regime",
    "list_edges_by_status",
    "list_retired_edges",
    "list_weakening_edges",
]
