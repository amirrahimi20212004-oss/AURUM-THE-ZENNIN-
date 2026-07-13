"""Generic append-only event primitives for the `paper` schema
(docs/29 §6.2; ADR-0014). One `kind`-discriminated table backs every
order-lifecycle, ledger, position-lifecycle, and session-status fact —
`paper.broker`/`.ledger`/`.positions`/`.session` each build their own
typed constructors on top of `record_paper_event`/`list_paper_events`,
mirroring `shadow.events`'s exact primitive/typed-constructor split
(ADR-0013).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from aurum_core.common.time import require_utc
from aurum_core.paper.db import session_scope
from aurum_core.paper.models import PaperEventRow


@dataclass(frozen=True, slots=True, kw_only=True)
class PaperEvent:
    id: int
    session_id: str
    correlation_id: str | None
    kind: str
    payload: dict[str, Any]
    recorded_at: datetime


def record_paper_event(
    *,
    session_id: str,
    correlation_id: str | None,
    kind: str,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    """The one write path every `paper` sub-module uses — append-only,
    never conditional, never overwritten."""
    if not session_id.strip():
        raise ValueError("session_id must be a non-empty string")
    if not kind.strip():
        raise ValueError("kind must be a non-empty string")
    require_utc(recorded_at, field_name="recorded_at")
    with session_scope() as db:
        db.add(
            PaperEventRow(
                session_id=session_id,
                correlation_id=correlation_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_paper_events(
    session_id: str, *, kind: str | None = None
) -> tuple[PaperEvent, ...]:
    """Every event for `session_id`, in recorded order, optionally
    filtered to one `kind` — the unfiltered list always shows
    everything, exactly `shadow.events.list_shadow_events`'s own
    discipline."""
    with session_scope() as db:
        query = db.query(PaperEventRow).filter(PaperEventRow.session_id == session_id)
        if kind is not None:
            query = query.filter(PaperEventRow.kind == kind)
        rows = query.order_by(
            PaperEventRow.recorded_at.asc(), PaperEventRow.id.asc()
        ).all()
        return tuple(
            PaperEvent(
                id=row.id,
                session_id=row.session_id,
                correlation_id=row.correlation_id,
                kind=row.kind,
                payload=dict(row.payload),
                recorded_at=row.recorded_at,
            )
            for row in rows
        )


def list_paper_events_by_correlation(correlation_id: str) -> tuple[PaperEvent, ...]:
    """Every event sharing one pipeline cycle's `correlation_id`, across
    every session."""
    with session_scope() as db:
        rows = (
            db.query(PaperEventRow)
            .filter(PaperEventRow.correlation_id == correlation_id)
            .order_by(PaperEventRow.recorded_at.asc(), PaperEventRow.id.asc())
            .all()
        )
        return tuple(
            PaperEvent(
                id=row.id,
                session_id=row.session_id,
                correlation_id=row.correlation_id,
                kind=row.kind,
                payload=dict(row.payload),
                recorded_at=row.recorded_at,
            )
            for row in rows
        )
