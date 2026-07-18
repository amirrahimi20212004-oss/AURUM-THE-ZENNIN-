"""The assembled `ResearchWorkflow`/`WorkflowStep`/`WorkflowDependency`
read models (`docs/54` §4.3/§4.4/§4.5). `ResearchWorkflow` mirrors every
prior primary aggregate's "immutable row + fields resolved fresh from
the event log" assembly. `WorkflowStep` extends that same pattern to a
*secondary* entity for the first time in this arc -- its status is
derived from the *parent workflow's* shared event log, filtered by
`step_id` (ADR-0038 Context/Consequences item 2). `WorkflowDependency`
is a plain, immutable row read -- no event log to walk.
"""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select

from aurum_core.common.time import require_utc
from aurum_core.research_orchestrator.db import session_scope
from aurum_core.research_orchestrator.events import list_events_for_workflow
from aurum_core.research_orchestrator.lifecycle import (
    StepStatus,
    WorkflowStatus,
    is_step_status_satisfied,
)
from aurum_core.research_orchestrator.models import (
    WorkflowDependencyRow,
    WorkflowRow,
    WorkflowStepRow,
)

_STATUS_BY_KIND: dict[str, WorkflowStatus] = {
    "CREATED": "created",
    "QUEUED": "queued",
    "STARTED": "running",
    "PAUSED": "paused",
    "COMPLETED": "completed",
    "FAILED": "failed",
    "ARCHIVED": "archived",
}
"""`STEP_STARTED`/`STEP_COMPLETED` never change the workflow's own
status."""


class DuplicateWorkflowError(ValueError):
    """Raised when `insert_workflow` is asked to create a
    `workflow_id` that already exists -- a workflow is a fact, never
    silently overwritten (docs/02 P-06)."""


class DuplicateStepError(ValueError):
    """Raised when `insert_step` is asked to create a `step_id` that
    already exists."""


class DuplicateDependencyError(ValueError):
    """Raised when `insert_dependency` is asked to create a
    `dependency_id` that already exists."""


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchWorkflow:
    workflow_id: str
    name: str
    workflow_type: str
    priority: int
    status: WorkflowStatus
    current_stage: str | None
    started_at: datetime | None
    completed_at: datetime | None
    notes: str | None
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowStep:
    step_id: str
    workflow_id: str
    step_name: str
    step_order: int
    source_module: str
    status: StepStatus
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowDependency:
    dependency_id: str
    workflow_id: str
    depends_on_step: str
    required_status: StepStatus
    created_at: datetime


def insert_workflow(
    *,
    workflow_id: str,
    name: str,
    workflow_type: str,
    priority: int,
    created_at: datetime,
    notes: str | None = None,
) -> None:
    if not workflow_id.strip():
        raise ValueError("workflow_id must be a non-empty string")
    if not name.strip():
        raise ValueError("name must be a non-empty string")
    if not workflow_type.strip():
        raise ValueError("workflow_type must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(WorkflowRow, workflow_id) is not None:
            raise DuplicateWorkflowError(f"workflow_id {workflow_id!r} already exists")
        session.add(
            WorkflowRow(
                workflow_id=workflow_id,
                name=name,
                workflow_type=workflow_type,
                priority=priority,
                notes=notes,
                created_at=created_at,
            )
        )


def get_workflow_row(workflow_id: str) -> WorkflowRow | None:
    with session_scope() as session:
        return session.get(WorkflowRow, workflow_id)


def assemble_workflow(workflow_id: str) -> ResearchWorkflow:
    row = get_workflow_row(workflow_id)
    if row is None:
        raise LookupError(f"no workflow {workflow_id!r}")
    events = list_events_for_workflow(workflow_id)

    status: WorkflowStatus = "created"
    current_stage: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None

    for event in events:
        if event.kind == "CREATED":
            current_stage = event.payload.get("current_stage")
        if event.kind in _STATUS_BY_KIND:
            status = _STATUS_BY_KIND[event.kind]
        if event.kind == "STARTED" and started_at is None:
            started_at = event.recorded_at
        if event.kind in ("COMPLETED", "FAILED"):
            completed_at = event.recorded_at
        if event.kind == "STEP_STARTED":
            current_stage = event.payload.get("step_name")

    return ResearchWorkflow(
        workflow_id=row.workflow_id,
        name=row.name,
        workflow_type=row.workflow_type,
        priority=row.priority,
        status=status,
        current_stage=current_stage,
        started_at=started_at,
        completed_at=completed_at,
        notes=row.notes,
        created_at=row.created_at,
    )


def list_workflows(
    *,
    status: WorkflowStatus | None = None,
    workflow_type: str | None = None,
    priority: int | None = None,
) -> tuple[ResearchWorkflow, ...]:
    """Generic filter query the named monitoring queries (`docs/54` §7)
    are built from. `status` is filtered in Python after assembly,
    since it is derived from the event log, never a queryable column
    directly."""
    with session_scope() as session:
        query = select(WorkflowRow)
        if workflow_type is not None:
            query = query.where(WorkflowRow.workflow_type == workflow_type)
        if priority is not None:
            query = query.where(WorkflowRow.priority == priority)
        query = query.order_by(WorkflowRow.created_at)
        rows = session.execute(query).scalars().all()
        workflow_ids = tuple(row.workflow_id for row in rows)

    workflows = tuple(assemble_workflow(workflow_id) for workflow_id in workflow_ids)
    if status is not None:
        workflows = tuple(w for w in workflows if w.status == status)
    return workflows


def list_by_status(status: WorkflowStatus) -> tuple[ResearchWorkflow, ...]:
    return list_workflows(status=status)


def list_by_priority(priority: int) -> tuple[ResearchWorkflow, ...]:
    return list_workflows(priority=priority)


def list_running() -> tuple[ResearchWorkflow, ...]:
    return list_by_status("running")


def list_failed() -> tuple[ResearchWorkflow, ...]:
    return list_by_status("failed")


def list_completed() -> tuple[ResearchWorkflow, ...]:
    return list_by_status("completed")


def list_long_running(before: datetime) -> tuple[ResearchWorkflow, ...]:
    """`docs/54` §7: workflows still `running` that started at or
    before the caller-supplied cutoff -- no autonomous "long" duration
    is computed here (mirrors `market_universe.list_recently_
    validated`/`research_registry.list_recently_completed`'s identical
    "explicit input, never autonomous" precedent, inverted)."""
    require_utc(before, field_name="before")
    return tuple(
        w
        for w in list_by_status("running")
        if w.started_at is not None and w.started_at <= before
    )


def insert_step(
    *,
    step_id: str,
    workflow_id: str,
    step_name: str,
    step_order: int,
    source_module: str,
    created_at: datetime,
) -> None:
    if not step_id.strip():
        raise ValueError("step_id must be a non-empty string")
    if not step_name.strip():
        raise ValueError("step_name must be a non-empty string")
    if not source_module.strip():
        raise ValueError("source_module must be a non-empty string")
    if step_order < 0:
        raise ValueError(f"step_order must be non-negative, got {step_order}")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(WorkflowStepRow, step_id) is not None:
            raise DuplicateStepError(f"step_id {step_id!r} already exists")
        session.add(
            WorkflowStepRow(
                step_id=step_id,
                workflow_id=workflow_id,
                step_name=step_name,
                step_order=step_order,
                source_module=source_module,
                created_at=created_at,
            )
        )


def get_step_row(step_id: str) -> WorkflowStepRow | None:
    with session_scope() as session:
        return session.get(WorkflowStepRow, step_id)


def assemble_step(step_id: str) -> WorkflowStep:
    row = get_step_row(step_id)
    if row is None:
        raise LookupError(f"no step {step_id!r}")
    events = list_events_for_workflow(row.workflow_id)

    status: StepStatus = "pending"
    started_at: datetime | None = None
    completed_at: datetime | None = None

    for event in events:
        if event.kind == "STEP_STARTED" and event.payload.get("step_id") == step_id:
            status = "running"
            started_at = event.recorded_at
        if event.kind == "STEP_COMPLETED" and event.payload.get("step_id") == step_id:
            status = "completed"
            completed_at = event.recorded_at

    return WorkflowStep(
        step_id=row.step_id,
        workflow_id=row.workflow_id,
        step_name=row.step_name,
        step_order=row.step_order,
        source_module=row.source_module,
        status=status,
        started_at=started_at,
        completed_at=completed_at,
        created_at=row.created_at,
    )


def list_steps_by_workflow(workflow_id: str) -> tuple[WorkflowStep, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(WorkflowStepRow)
                .where(WorkflowStepRow.workflow_id == workflow_id)
                .order_by(WorkflowStepRow.step_order)
            )
            .scalars()
            .all()
        )
        step_ids = tuple(row.step_id for row in rows)
    return tuple(assemble_step(step_id) for step_id in step_ids)


def insert_dependency(
    *,
    dependency_id: str,
    workflow_id: str,
    depends_on_step: str,
    required_status: str,
    created_at: datetime,
) -> None:
    if not dependency_id.strip():
        raise ValueError("dependency_id must be a non-empty string")
    if not depends_on_step.strip():
        raise ValueError("depends_on_step must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(WorkflowDependencyRow, dependency_id) is not None:
            raise DuplicateDependencyError(
                f"dependency_id {dependency_id!r} already exists"
            )
        session.add(
            WorkflowDependencyRow(
                dependency_id=dependency_id,
                workflow_id=workflow_id,
                depends_on_step=depends_on_step,
                required_status=required_status,
                created_at=created_at,
            )
        )


def get_dependency_row(dependency_id: str) -> WorkflowDependencyRow | None:
    with session_scope() as session:
        return session.get(WorkflowDependencyRow, dependency_id)


def assemble_dependency(dependency_id: str) -> WorkflowDependency:
    row = get_dependency_row(dependency_id)
    if row is None:
        raise LookupError(f"no dependency {dependency_id!r}")
    return WorkflowDependency(
        dependency_id=row.dependency_id,
        workflow_id=row.workflow_id,
        depends_on_step=row.depends_on_step,
        required_status=row.required_status,  # type: ignore[arg-type]
        created_at=row.created_at,
    )


def list_dependencies_by_workflow(workflow_id: str) -> tuple[WorkflowDependency, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(WorkflowDependencyRow)
                .where(WorkflowDependencyRow.workflow_id == workflow_id)
                .order_by(WorkflowDependencyRow.created_at)
            )
            .scalars()
            .all()
        )
        dependency_ids = tuple(row.dependency_id for row in rows)
    return tuple(assemble_dependency(dependency_id) for dependency_id in dependency_ids)


def list_outstanding_dependencies() -> tuple[WorkflowDependency, ...]:
    """`docs/54` §6: every declared dependency whose referenced step has
    not yet reached the required status. Tracked and queried, never
    automatically enforced (ADR-0038 Context/Consequences item 3). A
    dependency whose `depends_on_step` does not resolve to a real
    `WorkflowStep` row is skipped rather than raising -- the public API
    (`dependencies.add_dependency`) always validates the step exists
    before insertion, so this can only happen via a row inserted
    outside that path (e.g. a raw-SQL test fixture); this query
    degrades gracefully rather than letting one such row fail the
    entire result, mirroring `market_universe.list_relationships_by_
    asset_class`'s identical precedent (ADR-0034 Consequences item 7)."""
    with session_scope() as session:
        rows = session.execute(select(WorkflowDependencyRow)).scalars().all()
        dependency_ids = tuple(row.dependency_id for row in rows)

    outstanding = []
    for dependency_id in dependency_ids:
        dependency = assemble_dependency(dependency_id)
        step_row = get_step_row(dependency.depends_on_step)
        if step_row is None:
            continue
        step = assemble_step(dependency.depends_on_step)
        if not is_step_status_satisfied(
            actual=step.status, required=dependency.required_status
        ):
            outstanding.append(dependency)
    return tuple(outstanding)


__all__ = [
    "DuplicateDependencyError",
    "DuplicateStepError",
    "DuplicateWorkflowError",
    "ResearchWorkflow",
    "WorkflowDependency",
    "WorkflowStep",
    "assemble_dependency",
    "assemble_step",
    "assemble_workflow",
    "get_dependency_row",
    "get_step_row",
    "get_workflow_row",
    "insert_dependency",
    "insert_step",
    "insert_workflow",
    "list_by_priority",
    "list_by_status",
    "list_completed",
    "list_dependencies_by_workflow",
    "list_failed",
    "list_long_running",
    "list_outstanding_dependencies",
    "list_running",
    "list_steps_by_workflow",
    "list_workflows",
]
