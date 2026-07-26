"""The assembled `ResearchTask`/`ResearchQueue`/`ResearchSchedule`/
`ResearchExecution`/`ResearchExecutionHistory` read models (`docs/64`
§4/§7). `ResearchTask` mirrors `opportunity_ranking.Opportunity`'s own
"immutable row + fields resolved fresh from the event log" assembly,
using the same monotonic-status-index technique (ADR-0048 Context).
`ResearchQueue`/`ResearchSchedule`/`ResearchExecution` are all plain
immutable rows -- none has a lifecycle diagram of its own.
`ResearchExecutionHistory` is the public, assembled form of the same
append-only log `events.py` writes to.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select

from aurum_core.common.time import require_utc
from aurum_core.research.autonomous_orchestrator.events import list_events_for_task
from aurum_core.research.autonomous_orchestrator.lifecycle import ResearchTaskStatus
from aurum_core.research.autonomous_orchestrator.models import (
    ResearchExecutionRow,
    ResearchQueueEntryRow,
    ResearchScheduleRow,
    ResearchTaskRow,
)
from aurum_core.research.db import session_scope


class DuplicateResearchTaskError(ValueError):
    """Raised when `insert_research_task` is asked to create a
    `research_task_id` that already exists -- a fact, never silently
    overwritten (docs/02 P-06)."""


class DuplicateResearchQueueEntryError(ValueError):
    """Raised when `insert_research_queue_entry` is asked to create a
    `research_queue_id` that already exists."""


class DuplicateResearchScheduleError(ValueError):
    """Raised when `insert_research_schedule` is asked to create a
    `research_schedule_id` that already exists."""


class DuplicateResearchExecutionError(ValueError):
    """Raised when `insert_research_execution` is asked to create a
    `research_execution_id` that already exists."""


_STATUS_BY_INDEX: dict[int, ResearchTaskStatus] = {
    0: "queued",
    1: "scheduled",
    2: "running",
    3: "completed",
    4: "superseded",
    5: "archived",
}

_EVENT_KIND_TO_INDEX: dict[str, int] = {
    "ResearchTaskScheduled": 1,
    "ResearchTaskStarted": 2,
    "ResearchTaskCompleted": 3,
    "ResearchTaskSuperseded": 4,
    "ResearchTaskArchived": 5,
}


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchTask:
    research_task_id: str
    task_type: str
    edge_id: str | None
    opportunity_id: str | None
    status: ResearchTaskStatus
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchQueue:
    research_queue_id: str
    research_task_id: str
    task_type: str
    priority_score: Decimal
    queue_position: int
    queue_version: int
    computed_at: datetime
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchSchedule:
    research_schedule_id: str
    research_task_id: str
    priority_score: Decimal
    queue_position: int | None
    scheduled_at: datetime
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchExecution:
    research_execution_id: str
    research_task_id: str
    started_at: datetime
    completed_at: datetime
    duration_seconds: Decimal
    outcome: str
    failure_reason: str | None
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchExecutionHistory:
    research_task_id: str
    kind: str
    payload: dict[str, Any]
    recorded_at: datetime


# --- ResearchTask -------------------------------------------------


def insert_research_task(
    *,
    research_task_id: str,
    task_type: str,
    edge_id: str | None,
    opportunity_id: str | None,
    created_at: datetime,
) -> None:
    if not research_task_id.strip():
        raise ValueError("research_task_id must be a non-empty string")
    if not task_type.strip():
        raise ValueError("task_type must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(ResearchTaskRow, research_task_id) is not None:
            raise DuplicateResearchTaskError(
                f"research_task_id {research_task_id!r} already exists"
            )
        session.add(
            ResearchTaskRow(
                research_task_id=research_task_id,
                task_type=task_type,
                edge_id=edge_id,
                opportunity_id=opportunity_id,
                created_at=created_at,
            )
        )


def get_research_task_row(research_task_id: str) -> ResearchTaskRow | None:
    with session_scope() as session:
        return session.get(ResearchTaskRow, research_task_id)


def assemble_research_task(research_task_id: str) -> ResearchTask:
    row = get_research_task_row(research_task_id)
    if row is None:
        raise LookupError(f"no research task {research_task_id!r}")
    events = list_events_for_task(research_task_id)

    status_index = 0
    for event in events:
        index = _EVENT_KIND_TO_INDEX.get(event.kind)
        if index is not None:
            status_index = max(status_index, index)
    status: ResearchTaskStatus = _STATUS_BY_INDEX[status_index]

    return ResearchTask(
        research_task_id=row.research_task_id,
        task_type=row.task_type,
        edge_id=row.edge_id,
        opportunity_id=row.opportunity_id,
        status=status,
        created_at=row.created_at,
    )


def _list_all_research_task_ids() -> tuple[str, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(ResearchTaskRow).order_by(ResearchTaskRow.created_at)
            )
            .scalars()
            .all()
        )
        return tuple(row.research_task_id for row in rows)


def list_all_research_tasks() -> tuple[ResearchTask, ...]:
    """Every registered task, oldest first -- the shared base every
    other status/monitoring query filters or sorts from."""
    return tuple(assemble_research_task(tid) for tid in _list_all_research_task_ids())


def list_tasks_by_status(status: ResearchTaskStatus) -> tuple[ResearchTask, ...]:
    return tuple(t for t in list_all_research_tasks() if t.status == status)


def list_tasks_by_edge(edge_id: str) -> tuple[ResearchTask, ...]:
    """`docs/64` §7: "Retrieve Tasks by Edge"."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(ResearchTaskRow)
                .where(ResearchTaskRow.edge_id == edge_id)
                .order_by(ResearchTaskRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.research_task_id for row in rows)
    return tuple(assemble_research_task(tid) for tid in ids)


def list_tasks_by_opportunity(opportunity_id: str) -> tuple[ResearchTask, ...]:
    """`docs/64` §7: "Retrieve Tasks by Opportunity"."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(ResearchTaskRow)
                .where(ResearchTaskRow.opportunity_id == opportunity_id)
                .order_by(ResearchTaskRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.research_task_id for row in rows)
    return tuple(assemble_research_task(tid) for tid in ids)


def get_current_task_for_key(
    *,
    task_type: str,
    edge_id: str | None,
    opportunity_id: str | None,
    exclude_research_task_id: str | None = None,
) -> ResearchTask | None:
    """The single non-`running`/`superseded`/`archived` task most
    recently created sharing `(task_type, edge_id, opportunity_id)`, if
    any -- used by `register_task`/`schedule_task`/
    `complete_task_execution` to find whichever task a new one should
    supersede. `running` is deliberately excluded -- superseding work
    already underway has no meaning here (ADR-0048 Context)."""
    current = [
        t
        for t in list_all_research_tasks()
        if t.task_type == task_type
        and t.edge_id == edge_id
        and t.opportunity_id == opportunity_id
        and t.status not in ("running", "superseded", "archived")
        and t.research_task_id != exclude_research_task_id
    ]
    if not current:
        return None
    return max(current, key=lambda t: t.created_at)


def list_research_task_history(
    research_task_id: str,
) -> tuple[ResearchExecutionHistory, ...]:
    """`docs/64` §7: "Retrieve Task History" -- the same append-only log
    `assemble_research_task` derives status from, exposed publicly."""
    events = list_events_for_task(research_task_id)
    return tuple(
        ResearchExecutionHistory(
            research_task_id=event.research_task_id,
            kind=event.kind,
            payload=event.payload,
            recorded_at=event.recorded_at,
        )
        for event in events
    )


# --- ResearchQueue -------------------------------------------------


def insert_research_queue_entry(
    *,
    research_queue_id: str,
    research_task_id: str,
    task_type: str,
    priority_score: Decimal,
    queue_position: int,
    queue_version: int,
    computed_at: datetime,
    created_at: datetime,
) -> None:
    if not research_queue_id.strip():
        raise ValueError("research_queue_id must be a non-empty string")
    if queue_position < 1:
        raise ValueError(f"queue_position must be at least 1, got {queue_position}")
    if queue_version < 1:
        raise ValueError(f"queue_version must be at least 1, got {queue_version}")
    require_utc(computed_at, field_name="computed_at")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(ResearchQueueEntryRow, research_queue_id) is not None:
            raise DuplicateResearchQueueEntryError(
                f"research_queue_id {research_queue_id!r} already exists"
            )
        session.add(
            ResearchQueueEntryRow(
                research_queue_id=research_queue_id,
                research_task_id=research_task_id,
                task_type=task_type,
                priority_score=priority_score,
                queue_position=queue_position,
                queue_version=queue_version,
                computed_at=computed_at,
                created_at=created_at,
            )
        )


def get_research_queue_entry_row(
    research_queue_id: str,
) -> ResearchQueueEntryRow | None:
    with session_scope() as session:
        return session.get(ResearchQueueEntryRow, research_queue_id)


def assemble_research_queue_entry(research_queue_id: str) -> ResearchQueue:
    row = get_research_queue_entry_row(research_queue_id)
    if row is None:
        raise LookupError(f"no research queue entry {research_queue_id!r}")
    return ResearchQueue(
        research_queue_id=row.research_queue_id,
        research_task_id=row.research_task_id,
        task_type=row.task_type,
        priority_score=row.priority_score,
        queue_position=row.queue_position,
        queue_version=row.queue_version,
        computed_at=row.computed_at,
        created_at=row.created_at,
    )


def list_queue_snapshots_for_task(research_task_id: str) -> tuple[ResearchQueue, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(ResearchQueueEntryRow)
                .where(ResearchQueueEntryRow.research_task_id == research_task_id)
                .order_by(ResearchQueueEntryRow.queue_version)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.research_queue_id for row in rows)
    return tuple(assemble_research_queue_entry(qid) for qid in ids)


def get_latest_queue_entry_for_task(research_task_id: str) -> ResearchQueue | None:
    snapshots = list_queue_snapshots_for_task(research_task_id)
    if not snapshots:
        return None
    return snapshots[-1]


def get_latest_queue_version() -> int:
    with session_scope() as session:
        result = session.execute(
            select(ResearchQueueEntryRow.queue_version).order_by(
                ResearchQueueEntryRow.queue_version.desc()
            )
        ).first()
        return int(result[0]) if result is not None else 0


def list_current_queue() -> tuple[ResearchQueue, ...]:
    """`docs/64` §7: "Retrieve Queue" -- the full ordered leaderboard
    from the single most recent queue-computation pass, `queue_position`
    ascending. Empty if no queue pass has ever run."""
    latest_version = get_latest_queue_version()
    if latest_version == 0:
        return ()
    with session_scope() as session:
        rows = (
            session.execute(
                select(ResearchQueueEntryRow)
                .where(ResearchQueueEntryRow.queue_version == latest_version)
                .order_by(ResearchQueueEntryRow.queue_position)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.research_queue_id for row in rows)
    return tuple(assemble_research_queue_entry(qid) for qid in ids)


def list_tasks_by_priority(minimum_priority: Decimal) -> tuple[ResearchTask, ...]:
    """`docs/64` §7: "Retrieve Tasks by Priority" -- filters the current
    queue pass by `priority_score`, descending. Tasks outside the
    current pass are excluded (there is nothing to compare against
    `minimum_priority`)."""
    results: list[tuple[Decimal, ResearchTask]] = []
    for entry in list_current_queue():
        if entry.priority_score >= minimum_priority:
            results.append(
                (entry.priority_score, assemble_research_task(entry.research_task_id))
            )
    results.sort(key=lambda item: item[0], reverse=True)
    return tuple(task for _, task in results)


# --- ResearchSchedule -------------------------------------------------


def insert_research_schedule(
    *,
    research_schedule_id: str,
    research_task_id: str,
    priority_score: Decimal,
    queue_position: int | None,
    scheduled_at: datetime,
    created_at: datetime,
) -> None:
    if not research_schedule_id.strip():
        raise ValueError("research_schedule_id must be a non-empty string")
    require_utc(scheduled_at, field_name="scheduled_at")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(ResearchScheduleRow, research_schedule_id) is not None:
            raise DuplicateResearchScheduleError(
                f"research_schedule_id {research_schedule_id!r} already exists"
            )
        session.add(
            ResearchScheduleRow(
                research_schedule_id=research_schedule_id,
                research_task_id=research_task_id,
                priority_score=priority_score,
                queue_position=queue_position,
                scheduled_at=scheduled_at,
                created_at=created_at,
            )
        )


def get_research_schedule_row(
    research_schedule_id: str,
) -> ResearchScheduleRow | None:
    with session_scope() as session:
        return session.get(ResearchScheduleRow, research_schedule_id)


def assemble_research_schedule(research_schedule_id: str) -> ResearchSchedule:
    row = get_research_schedule_row(research_schedule_id)
    if row is None:
        raise LookupError(f"no research schedule {research_schedule_id!r}")
    return ResearchSchedule(
        research_schedule_id=row.research_schedule_id,
        research_task_id=row.research_task_id,
        priority_score=row.priority_score,
        queue_position=row.queue_position,
        scheduled_at=row.scheduled_at,
        created_at=row.created_at,
    )


def get_schedule_for_task(research_task_id: str) -> ResearchSchedule | None:
    """Exactly one `ResearchSchedule` is ever recorded per task."""
    with session_scope() as session:
        row = session.execute(
            select(ResearchScheduleRow).where(
                ResearchScheduleRow.research_task_id == research_task_id
            )
        ).scalar_one_or_none()
        if row is None:
            return None
        schedule_id = row.research_schedule_id
    return assemble_research_schedule(schedule_id)


# --- ResearchExecution -------------------------------------------------


def insert_research_execution(
    *,
    research_execution_id: str,
    research_task_id: str,
    started_at: datetime,
    completed_at: datetime,
    duration_seconds: Decimal,
    outcome: str,
    failure_reason: str | None,
    created_at: datetime,
) -> None:
    if not research_execution_id.strip():
        raise ValueError("research_execution_id must be a non-empty string")
    if outcome not in ("success", "failure"):
        raise ValueError(f"outcome must be 'success' or 'failure', got {outcome!r}")
    if outcome == "failure" and not (failure_reason and failure_reason.strip()):
        raise ValueError("failure_reason is required when outcome is 'failure'")
    require_utc(started_at, field_name="started_at")
    require_utc(completed_at, field_name="completed_at")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(ResearchExecutionRow, research_execution_id) is not None:
            raise DuplicateResearchExecutionError(
                f"research_execution_id {research_execution_id!r} already exists"
            )
        session.add(
            ResearchExecutionRow(
                research_execution_id=research_execution_id,
                research_task_id=research_task_id,
                started_at=started_at,
                completed_at=completed_at,
                duration_seconds=duration_seconds,
                outcome=outcome,
                failure_reason=failure_reason,
                created_at=created_at,
            )
        )


def get_research_execution_row(
    research_execution_id: str,
) -> ResearchExecutionRow | None:
    with session_scope() as session:
        return session.get(ResearchExecutionRow, research_execution_id)


def assemble_research_execution(research_execution_id: str) -> ResearchExecution:
    row = get_research_execution_row(research_execution_id)
    if row is None:
        raise LookupError(f"no research execution {research_execution_id!r}")
    return ResearchExecution(
        research_execution_id=row.research_execution_id,
        research_task_id=row.research_task_id,
        started_at=row.started_at,
        completed_at=row.completed_at,
        duration_seconds=row.duration_seconds,
        outcome=row.outcome,
        failure_reason=row.failure_reason,
        created_at=row.created_at,
    )


def get_execution_for_task(research_task_id: str) -> ResearchExecution | None:
    """Exactly one `ResearchExecution` is ever recorded per task."""
    with session_scope() as session:
        row = session.execute(
            select(ResearchExecutionRow).where(
                ResearchExecutionRow.research_task_id == research_task_id
            )
        ).scalar_one_or_none()
        if row is None:
            return None
        execution_id = row.research_execution_id
    return assemble_research_execution(execution_id)


def list_all_executions() -> tuple[ResearchExecution, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(ResearchExecutionRow).order_by(ResearchExecutionRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.research_execution_id for row in rows)
    return tuple(assemble_research_execution(eid) for eid in ids)


def list_executions_by_edge(edge_id: str) -> tuple[ResearchExecution, ...]:
    """Every `ResearchExecution` whose own task references `edge_id` --
    used by `scheduling.count_historical_failures`, called once per
    queued task on every `queue_management.compute_queue`/`schedule_task`
    pass. A direct, scoped query (`research_task_id IN (...)`, bounded
    to this edge's own small task set) -- deliberately not
    `list_all_executions()` filtered in Python, which fetches every
    execution recorded platform-wide (plus one extra assembly query per
    row) just to discard all but the handful belonging to this edge.
    Same class of fix as Milestone 47's `get_latest_ranking_for_opportunity`
    lesson and this milestone's own `get_current_ranking_for_opportunity`/
    `get_latest_ranking_version` fixes one layer over in
    `opportunity_ranking` -- found and fixed together, Milestone 52."""
    task_ids = tuple(t.research_task_id for t in list_tasks_by_edge(edge_id))
    if not task_ids:
        return ()
    with session_scope() as session:
        rows = (
            session.execute(
                select(ResearchExecutionRow)
                .where(ResearchExecutionRow.research_task_id.in_(task_ids))
                .order_by(ResearchExecutionRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.research_execution_id for row in rows)
    return tuple(assemble_research_execution(eid) for eid in ids)


__all__ = [
    "DuplicateResearchExecutionError",
    "DuplicateResearchQueueEntryError",
    "DuplicateResearchScheduleError",
    "DuplicateResearchTaskError",
    "ResearchExecution",
    "ResearchExecutionHistory",
    "ResearchQueue",
    "ResearchSchedule",
    "ResearchTask",
    "assemble_research_execution",
    "assemble_research_queue_entry",
    "assemble_research_schedule",
    "assemble_research_task",
    "get_current_task_for_key",
    "get_execution_for_task",
    "get_latest_queue_entry_for_task",
    "get_latest_queue_version",
    "get_research_execution_row",
    "get_research_queue_entry_row",
    "get_research_schedule_row",
    "get_research_task_row",
    "get_schedule_for_task",
    "insert_research_execution",
    "insert_research_queue_entry",
    "insert_research_schedule",
    "insert_research_task",
    "list_all_executions",
    "list_all_research_tasks",
    "list_current_queue",
    "list_executions_by_edge",
    "list_queue_snapshots_for_task",
    "list_research_task_history",
    "list_tasks_by_edge",
    "list_tasks_by_opportunity",
    "list_tasks_by_priority",
    "list_tasks_by_status",
]
