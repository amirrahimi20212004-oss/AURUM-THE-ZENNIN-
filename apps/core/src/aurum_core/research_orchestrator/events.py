"""Domain events (`docs/54` §3.5) -- `WorkflowCreated`, `WorkflowQueued`,
`WorkflowStarted`, `StepStarted`, `StepCompleted`, `WorkflowPaused`,
`WorkflowCompleted`, `WorkflowFailed`, `WorkflowArchived` are real,
importable dataclasses, not just string labels in a log. All nine of
the instruction's own named events map onto event kinds -- zero
additive kinds needed, the sixth consecutive milestone with this
property, and the first needing no dual-role logic at all (ADR-0038
Consequences item 1). `record_event`/`list_events_for_workflow` are the
low-level append-only primitives every other function in this package
writes/reads through.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.research_orchestrator.db import session_scope
from aurum_core.research_orchestrator.lifecycle import ALL_EVENT_KINDS, EventKind
from aurum_core.research_orchestrator.models import WorkflowEventRow


def record_event(
    *,
    workflow_id: str,
    kind: EventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_EVENT_KINDS:
        raise ValueError(f"kind must be one of {sorted(ALL_EVENT_KINDS)}, got {kind!r}")
    with session_scope() as session:
        session.add(
            WorkflowEventRow(
                workflow_id=workflow_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_workflow(workflow_id: str) -> tuple[WorkflowEventRow, ...]:
    """Every event ever recorded for `workflow_id`, in `id` (insertion)
    order -- the same "append order is the natural, honest order"
    convention every other module's `list_events_for_*` already uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(WorkflowEventRow)
                .where(WorkflowEventRow.workflow_id == workflow_id)
                .order_by(WorkflowEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowCreated:
    workflow_id: str
    name: str
    workflow_type: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowQueued:
    workflow_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowStarted:
    workflow_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class StepStarted:
    workflow_id: str
    step_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class StepCompleted:
    workflow_id: str
    step_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowPaused:
    workflow_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowCompleted:
    workflow_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowFailed:
    workflow_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowArchived:
    workflow_id: str
    reason: str
    at: datetime
