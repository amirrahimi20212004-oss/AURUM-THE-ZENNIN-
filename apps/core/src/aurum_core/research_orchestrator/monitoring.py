"""Every workflow lifecycle-driving operation after creation (`docs/54`
§5.3): queuing, starting/resuming, pausing, completing, failing,
archiving, and stepping. Mirrors every prior module's exact split
(`workflows.create_workflow` reaches only `created`; everything else
lives here). No operation here is identity-gated -- a disclosed
absence, since none of the seven statuses represents a human-gated
approval (ADR-0038 Context/Consequences item 6).
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.research_orchestrator import events, repository
from aurum_core.research_orchestrator.lifecycle import (
    LifecycleError,
    assert_legal_transition,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkflowProgress:
    workflow_id: str
    total_steps: int
    pending_steps: int
    running_steps: int
    completed_steps: int


@dataclass(frozen=True, slots=True, kw_only=True)
class MonitoringSnapshot:
    workflow_id: str
    status: str
    current_stage: str | None
    step_count: int
    dependency_count: int


def queue_workflow(*, workflow_id: str, at: datetime) -> repository.ResearchWorkflow:
    """`docs/54` §5.3: `created` -> `queued`."""
    current = repository.assemble_workflow(workflow_id)
    assert_legal_transition(current.status, "queued")
    events.record_event(
        workflow_id=workflow_id, kind="QUEUED", payload={}, recorded_at=at
    )
    return repository.assemble_workflow(workflow_id)


def start_workflow(*, workflow_id: str, at: datetime) -> repository.ResearchWorkflow:
    """`docs/54` §5.3: `queued` -> `running`, or `paused` -> `running`
    (resume). The identical `STARTED` event kind covers both -- neither
    targets a different status, so no dual-role branching is needed
    (ADR-0038 Context)."""
    current = repository.assemble_workflow(workflow_id)
    assert_legal_transition(current.status, "running")
    events.record_event(
        workflow_id=workflow_id, kind="STARTED", payload={}, recorded_at=at
    )
    return repository.assemble_workflow(workflow_id)


def pause_workflow(*, workflow_id: str, at: datetime) -> repository.ResearchWorkflow:
    """`docs/54` §5.3: `running` -> `paused`."""
    current = repository.assemble_workflow(workflow_id)
    assert_legal_transition(current.status, "paused")
    events.record_event(
        workflow_id=workflow_id, kind="PAUSED", payload={}, recorded_at=at
    )
    return repository.assemble_workflow(workflow_id)


def complete_workflow(*, workflow_id: str, at: datetime) -> repository.ResearchWorkflow:
    """`docs/54` §5.3: `running` or `paused` -> `completed`. Sets
    `completed_at`."""
    current = repository.assemble_workflow(workflow_id)
    assert_legal_transition(current.status, "completed")
    events.record_event(
        workflow_id=workflow_id, kind="COMPLETED", payload={}, recorded_at=at
    )
    return repository.assemble_workflow(workflow_id)


def fail_workflow(
    *, workflow_id: str, at: datetime, reason: str
) -> repository.ResearchWorkflow:
    """`docs/54` §5.3: `running` or `paused` -> `failed`. Sets
    `completed_at`."""
    current = repository.assemble_workflow(workflow_id)
    assert_legal_transition(current.status, "failed")
    events.record_event(
        workflow_id=workflow_id,
        kind="FAILED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_workflow(workflow_id)


def archive_workflow(
    *, workflow_id: str, at: datetime, reason: str
) -> repository.ResearchWorkflow:
    """`docs/54` §5.3: any non-terminal status -> `archived`. Legal
    from every non-terminal status via this one operation -- mirrors
    every prior module's universal-terminal precedent (ADR-0038
    Context)."""
    current = repository.assemble_workflow(workflow_id)
    assert_legal_transition(current.status, "archived")
    events.record_event(
        workflow_id=workflow_id,
        kind="ARCHIVED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_workflow(workflow_id)


def start_step(*, step_id: str, at: datetime) -> repository.WorkflowStep:
    """`docs/54` §5.3: step `pending` -> `running`. Updates the parent
    workflow's `current_stage` to this step's `step_name` (ADR-0038
    Decision)."""
    current = repository.assemble_step(step_id)
    if current.status != "pending":
        raise LifecycleError(
            f"start_step requires step status 'pending', got {current.status!r}"
        )
    events.record_event(
        workflow_id=current.workflow_id,
        kind="STEP_STARTED",
        payload={"step_id": step_id, "step_name": current.step_name},
        recorded_at=at,
    )
    return repository.assemble_step(step_id)


def complete_step(*, step_id: str, at: datetime) -> repository.WorkflowStep:
    """`docs/54` §5.3: step `running` -> `completed`."""
    current = repository.assemble_step(step_id)
    if current.status != "running":
        raise LifecycleError(
            f"complete_step requires step status 'running', got {current.status!r}"
        )
    events.record_event(
        workflow_id=current.workflow_id,
        kind="STEP_COMPLETED",
        payload={"step_id": step_id},
        recorded_at=at,
    )
    return repository.assemble_step(step_id)


def compute_workflow_progress(workflow_id: str) -> WorkflowProgress:
    """`docs/54` §5.3: a deterministic count of step statuses, no
    statistical judgment."""
    steps = repository.list_steps_by_workflow(workflow_id)
    return WorkflowProgress(
        workflow_id=workflow_id,
        total_steps=len(steps),
        pending_steps=sum(1 for s in steps if s.status == "pending"),
        running_steps=sum(1 for s in steps if s.status == "running"),
        completed_steps=sum(1 for s in steps if s.status == "completed"),
    )


def summarize_monitoring(workflow_id: str) -> MonitoringSnapshot:
    """`docs/54` §5.3: a read-only snapshot assembled from the event
    log plus the step/dependency repositories, no separate monitoring
    table."""
    workflow = repository.assemble_workflow(workflow_id)
    steps = repository.list_steps_by_workflow(workflow_id)
    dependencies = repository.list_dependencies_by_workflow(workflow_id)
    return MonitoringSnapshot(
        workflow_id=workflow.workflow_id,
        status=workflow.status,
        current_stage=workflow.current_stage,
        step_count=len(steps),
        dependency_count=len(dependencies),
    )
