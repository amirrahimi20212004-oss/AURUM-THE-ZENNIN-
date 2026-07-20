"""Domain events for `Opportunity` (`docs/63` §3.3, ADR-0047) -- all five
kinds are named directly by the instruction's own Events section:
`OpportunityCreated`, `OpportunityEvaluated`, `OpportunityRanked`,
`OpportunitySuperseded`, `OpportunityArchived` -- real, importable
dataclasses. `record_event`/`list_events_for_opportunity` are the
low-level append-only primitives every other function in this
subpackage writes/reads through -- reusing `research.db.session_scope`
directly (same schema, same engine, no new `db.py` needed).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.research.db import session_scope
from aurum_core.research.opportunity_ranking.lifecycle import (
    ALL_OPPORTUNITY_EVENT_KINDS,
    OpportunityEventKind,
)
from aurum_core.research.opportunity_ranking.models import OpportunityEventRow


def record_event(
    *,
    opportunity_id: str,
    kind: OpportunityEventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_OPPORTUNITY_EVENT_KINDS:
        raise ValueError(
            f"kind must be one of {sorted(ALL_OPPORTUNITY_EVENT_KINDS)}, got {kind!r}"
        )
    with session_scope() as session:
        session.add(
            OpportunityEventRow(
                opportunity_id=opportunity_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_opportunity(opportunity_id: str) -> tuple[OpportunityEventRow, ...]:
    """Every event ever recorded for `opportunity_id`, in `id`
    (insertion) order -- the same "append order is the natural, honest
    order" convention every other module's `list_events_for_*` already
    uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(OpportunityEventRow)
                .where(OpportunityEventRow.opportunity_id == opportunity_id)
                .order_by(OpportunityEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class OpportunityCreated:
    opportunity_id: str
    edge_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class OpportunityEvaluated:
    opportunity_id: str
    opportunity_score_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class OpportunityRanked:
    opportunity_id: str
    opportunity_ranking_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class OpportunitySuperseded:
    opportunity_id: str
    superseded_by_opportunity_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class OpportunityArchived:
    opportunity_id: str
    reason: str
    at: datetime
