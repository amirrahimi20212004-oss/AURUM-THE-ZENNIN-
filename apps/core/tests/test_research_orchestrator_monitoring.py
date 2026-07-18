"""`research_orchestrator.monitoring` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.research_orchestrator.lifecycle import LifecycleError
from aurum_core.research_orchestrator.monitoring import (
    archive_workflow,
    complete_step,
    complete_workflow,
    compute_workflow_progress,
    fail_workflow,
    pause_workflow,
    queue_workflow,
    start_step,
    start_workflow,
    summarize_monitoring,
)
from aurum_core.research_orchestrator.repository import (
    ResearchWorkflow,
    WorkflowStep,
    assemble_workflow,
)
from aurum_core.research_orchestrator.steps import add_workflow_step
from aurum_core.research_orchestrator.workflows import create_workflow

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"ro-mon-test-{uuid4().hex[:12]}"


def _create() -> ResearchWorkflow:
    return create_workflow(
        name="test", workflow_type="x", priority=1, created_at=_NOW, workflow_id=_id()
    )


def _create_queued() -> ResearchWorkflow:
    workflow = _create()
    return queue_workflow(workflow_id=workflow.workflow_id, at=_NOW)


def _create_running() -> ResearchWorkflow:
    workflow = _create_queued()
    return start_workflow(workflow_id=workflow.workflow_id, at=_NOW)


def _create_paused() -> ResearchWorkflow:
    workflow = _create_running()
    return pause_workflow(workflow_id=workflow.workflow_id, at=_NOW)


def _add_step(workflow_id: str) -> WorkflowStep:
    return add_workflow_step(
        workflow_id=workflow_id,
        step_name="step-a",
        step_order=1,
        source_module="hypothesis_engine",
        created_at=_NOW,
    )


def test_queue_requires_created_status() -> None:
    workflow = _create_queued()  # already "queued"
    with pytest.raises(LifecycleError):
        queue_workflow(workflow_id=workflow.workflow_id, at=_NOW)


def test_queue_success() -> None:
    workflow = _create()
    updated = queue_workflow(workflow_id=workflow.workflow_id, at=_NOW)
    assert updated.status == "queued"


def test_start_requires_queued_or_paused_status() -> None:
    workflow = _create()  # still "created"
    with pytest.raises(LifecycleError):
        start_workflow(workflow_id=workflow.workflow_id, at=_NOW)


def test_start_success_from_queued() -> None:
    workflow = _create_queued()
    updated = start_workflow(workflow_id=workflow.workflow_id, at=_NOW)
    assert updated.status == "running"
    assert updated.started_at is not None


def test_start_success_from_paused_resumes() -> None:
    workflow = _create_paused()
    updated = start_workflow(workflow_id=workflow.workflow_id, at=_NOW)
    assert updated.status == "running"


def test_pause_requires_running_status() -> None:
    workflow = _create_queued()  # still "queued"
    with pytest.raises(LifecycleError):
        pause_workflow(workflow_id=workflow.workflow_id, at=_NOW)


def test_pause_success() -> None:
    workflow = _create_running()
    updated = pause_workflow(workflow_id=workflow.workflow_id, at=_NOW)
    assert updated.status == "paused"


def test_complete_requires_running_or_paused_status() -> None:
    workflow = _create_queued()  # still "queued"
    with pytest.raises(LifecycleError):
        complete_workflow(workflow_id=workflow.workflow_id, at=_NOW)


def test_complete_success_from_running() -> None:
    workflow = _create_running()
    updated = complete_workflow(workflow_id=workflow.workflow_id, at=_NOW)
    assert updated.status == "completed"
    assert updated.completed_at is not None


def test_complete_success_from_paused() -> None:
    workflow = _create_paused()
    updated = complete_workflow(workflow_id=workflow.workflow_id, at=_NOW)
    assert updated.status == "completed"


def test_fail_requires_running_or_paused_status() -> None:
    workflow = _create_queued()  # still "queued"
    with pytest.raises(LifecycleError):
        fail_workflow(workflow_id=workflow.workflow_id, at=_NOW, reason="error")


def test_fail_success() -> None:
    workflow = _create_running()
    updated = fail_workflow(workflow_id=workflow.workflow_id, at=_NOW, reason="error")
    assert updated.status == "failed"


def test_archive_legal_from_every_non_terminal_status() -> None:
    created = _create()
    updated = archive_workflow(
        workflow_id=created.workflow_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    queued = _create_queued()
    updated = archive_workflow(
        workflow_id=queued.workflow_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    running = _create_running()
    updated = archive_workflow(
        workflow_id=running.workflow_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    paused = _create_paused()
    updated = archive_workflow(
        workflow_id=paused.workflow_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    completed = complete_workflow(workflow_id=_create_running().workflow_id, at=_NOW)
    updated = archive_workflow(
        workflow_id=completed.workflow_id, at=_NOW, reason="done"
    )
    assert updated.status == "archived"

    failed = fail_workflow(
        workflow_id=_create_running().workflow_id, at=_NOW, reason="error"
    )
    updated = archive_workflow(workflow_id=failed.workflow_id, at=_NOW, reason="done")
    assert updated.status == "archived"


def test_archive_raises_when_already_archived() -> None:
    workflow = _create()
    archive_workflow(workflow_id=workflow.workflow_id, at=_NOW, reason="first")
    with pytest.raises(LifecycleError):
        archive_workflow(workflow_id=workflow.workflow_id, at=_NOW, reason="second")


def test_start_step_requires_pending_status() -> None:
    workflow = _create()
    step = _add_step(workflow.workflow_id)
    start_step(step_id=step.step_id, at=_NOW)
    with pytest.raises(LifecycleError):
        start_step(step_id=step.step_id, at=_NOW)


def test_start_step_success_updates_current_stage() -> None:
    workflow = _create()
    step = _add_step(workflow.workflow_id)
    updated_step = start_step(step_id=step.step_id, at=_NOW)
    assert updated_step.status == "running"
    updated_workflow = assemble_workflow(workflow.workflow_id)
    assert updated_workflow.current_stage == step.step_name


def test_complete_step_requires_running_status() -> None:
    workflow = _create()
    step = _add_step(workflow.workflow_id)
    with pytest.raises(LifecycleError):
        complete_step(step_id=step.step_id, at=_NOW)


def test_complete_step_success() -> None:
    workflow = _create()
    step = _add_step(workflow.workflow_id)
    start_step(step_id=step.step_id, at=_NOW)
    updated = complete_step(step_id=step.step_id, at=_NOW)
    assert updated.status == "completed"


def test_compute_workflow_progress_counts_step_statuses() -> None:
    workflow = _create()
    step1 = add_workflow_step(
        workflow_id=workflow.workflow_id,
        step_name="a",
        step_order=1,
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    step2 = add_workflow_step(
        workflow_id=workflow.workflow_id,
        step_name="b",
        step_order=2,
        source_module="market_universe",
        created_at=_NOW,
    )
    start_step(step_id=step1.step_id, at=_NOW)
    complete_step(step_id=step1.step_id, at=_NOW)
    start_step(step_id=step2.step_id, at=_NOW)

    progress = compute_workflow_progress(workflow.workflow_id)
    assert progress.total_steps == 2
    assert progress.pending_steps == 0
    assert progress.running_steps == 1
    assert progress.completed_steps == 1


def test_summarize_monitoring_reflects_current_state() -> None:
    workflow = _create_running()
    step = _add_step(workflow.workflow_id)
    start_step(step_id=step.step_id, at=_NOW)
    snapshot = summarize_monitoring(workflow.workflow_id)
    assert snapshot.status == "running"
    assert snapshot.current_stage == step.step_name
    assert snapshot.step_count == 1
    assert snapshot.dependency_count == 0
