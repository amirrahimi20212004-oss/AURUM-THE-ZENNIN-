"""Domain events (`docs/46` §3.4) -- `HypothesisCreated`,
`HypothesisAccepted`, `HypothesisValidationStarted`,
`HypothesisConfirmed`, `HypothesisRejected`, `HypothesisArchived` are
real, importable dataclasses, not just string labels in a log.
`REVALIDATED`/`REVALIDATION_FAILED`/`EVIDENCE_ASSOCIATED`/
`PRIORITY_ASSIGNED` are additive, bookkeeping-only event kinds
(disclosed extension, ADR-0030 Decision) -- none gets a named
dataclass, mirroring `relationship_discovery`'s own `REVALIDATED`/
`VALIDATION_FAILED` precedent. `record_event`/
`list_events_for_hypothesis` are the low-level append-only primitives
every other function in this package writes/reads through.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.hypothesis_engine.db import session_scope
from aurum_core.hypothesis_engine.lifecycle import ALL_EVENT_KINDS, EventKind
from aurum_core.hypothesis_engine.models import HypothesisEventRow


def record_event(
    *,
    hypothesis_id: str,
    kind: EventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_EVENT_KINDS:
        raise ValueError(f"kind must be one of {sorted(ALL_EVENT_KINDS)}, got {kind!r}")
    with session_scope() as session:
        session.add(
            HypothesisEventRow(
                hypothesis_id=hypothesis_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_hypothesis(hypothesis_id: str) -> tuple[HypothesisEventRow, ...]:
    """Every event ever recorded for `hypothesis_id`, in `id`
    (insertion) order -- the same "append order is the natural, honest
    order" convention every other module's `list_events_for_*` already
    uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(HypothesisEventRow)
                .where(HypothesisEventRow.hypothesis_id == hypothesis_id)
                .order_by(HypothesisEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class HypothesisCreated:
    hypothesis_id: str
    title: str
    research_domain: str
    origin: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class HypothesisAccepted:
    hypothesis_id: str
    accepted_by: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class HypothesisValidationStarted:
    hypothesis_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class HypothesisConfirmed:
    hypothesis_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class HypothesisRejected:
    hypothesis_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class HypothesisArchived:
    hypothesis_id: str
    reason: str
    at: datetime
