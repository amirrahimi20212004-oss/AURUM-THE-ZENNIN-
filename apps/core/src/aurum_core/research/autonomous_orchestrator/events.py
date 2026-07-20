"""Domain events for `ResearchTask` (`docs/64` §3.3, ADR-0048) -- all
six kinds are named directly by the instruction's own Events section:
`ResearchTaskCreated`, `ResearchTaskScheduled`, `ResearchTaskStarted`,
`ResearchTaskCompleted`, `ResearchTaskSuperseded`, `ResearchTaskArchived`
-- real, importable dataclasses. `record_event`/`list_events_for_task`
are the low-level append-only primitives every other function in this
subpackage writes/reads through -- reusing `research.db.session_scope`
directly (same schema, same engine, no new `db.py` needed).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.research.autonomous_orchestrator.lifecycle import (
    ALL_RESEARCH_TASK_EVENT_KINDS,
    ResearchTaskEventKind,
)
from aurum_core.research.autonomous_orchestrator.models import ResearchTaskEventRow
from aurum_core.research.db import session_scope


def record_event(
    *,
    research_task_id: str,
    kind: ResearchTaskEventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_RESEARCH_TASK_EVENT_KINDS:
        raise ValueError(
            f"kind must be one of {sorted(ALL_RESEARCH_TASK_EVENT_KINDS)}, got "
            f"{kind!r}"
        )
    with session_scope() as session:
        session.add(
            ResearchTaskEventRow(
                research_task_id=research_task_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_task(research_task_id: str) -> tuple[ResearchTaskEventRow, ...]:
    """Every event ever recorded for `research_task_id`, in `id`
    (insertion) order -- the same "append order is the natural, honest
    order" convention every other module's `list_events_for_*` already
    uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(ResearchTaskEventRow)
                .where(ResearchTaskEventRow.research_task_id == research_task_id)
                .order_by(ResearchTaskEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchTaskCreated:
    research_task_id: str
    task_type: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchTaskScheduled:
    research_task_id: str
    research_schedule_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchTaskStarted:
    research_task_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchTaskCompleted:
    research_task_id: str
    research_execution_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchTaskSuperseded:
    research_task_id: str
    superseded_by_research_task_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchTaskArchived:
    research_task_id: str
    reason: str
    at: datetime
