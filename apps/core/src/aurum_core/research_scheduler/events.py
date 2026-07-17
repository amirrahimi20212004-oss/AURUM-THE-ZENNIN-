"""Domain events (`docs/44` §4.2) -- `ResearchJobScheduled`,
`ResearchJobStarted`, `ResearchJobCompleted`, `ResearchJobFailed`,
`ResearchJobCancelled` are real, importable dataclasses, not just
string labels in a log. `record_event`/`list_events_for_job` are the
low-level append-only primitives every other function in this package
writes/reads through -- mirrors `portfolio._events` exactly.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.research_scheduler.db import session_scope
from aurum_core.research_scheduler.models import ResearchSchedulerEventRow
from aurum_core.research_scheduler.vocabulary import ALL_EVENT_KINDS, EventKind


def record_event(
    *, job_id: str, kind: EventKind, payload: dict[str, Any], recorded_at: datetime
) -> None:
    if kind not in ALL_EVENT_KINDS:
        raise ValueError(f"kind must be one of {sorted(ALL_EVENT_KINDS)}, got {kind!r}")
    with session_scope() as session:
        session.add(
            ResearchSchedulerEventRow(
                job_id=job_id, kind=kind, payload=payload, recorded_at=recorded_at
            )
        )


def list_events_for_job(job_id: str) -> tuple[ResearchSchedulerEventRow, ...]:
    """Every event ever recorded for `job_id`, in `id` (insertion) order
    -- the same "append order is the natural, honest order" convention
    `edge.list_edge_observations`/`research.list_experiments_for_family`
    already use."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(ResearchSchedulerEventRow)
                .where(ResearchSchedulerEventRow.job_id == job_id)
                .order_by(ResearchSchedulerEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchJobScheduled:
    job_id: str
    scheduled_execution_time: datetime
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchJobStarted:
    job_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchJobCompleted:
    job_id: str
    result_summary: str
    execution_duration_seconds: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchJobFailed:
    job_id: str
    failure_reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchJobCancelled:
    job_id: str
    reason: str
    at: datetime
