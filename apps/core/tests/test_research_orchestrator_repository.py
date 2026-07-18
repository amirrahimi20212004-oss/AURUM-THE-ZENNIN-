"""`research_orchestrator.repository` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.research_orchestrator.events import record_event
from aurum_core.research_orchestrator.repository import (
    DuplicateDependencyError,
    DuplicateStepError,
    DuplicateWorkflowError,
    assemble_dependency,
    assemble_step,
    assemble_workflow,
    insert_dependency,
    insert_step,
    insert_workflow,
    list_by_priority,
    list_by_status,
    list_completed,
    list_dependencies_by_workflow,
    list_failed,
    list_long_running,
    list_outstanding_dependencies,
    list_running,
    list_steps_by_workflow,
    list_workflows,
)

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"ro-repo-test-{uuid4().hex[:12]}"


def test_insert_workflow_creates_row_with_no_events_yet() -> None:
    workflow_id = _id()
    insert_workflow(
        workflow_id=workflow_id,
        name="test workflow",
        workflow_type="x",
        priority=3,
        created_at=_NOW,
        notes="test note",
    )
    workflow = assemble_workflow(workflow_id)
    assert workflow.status == "created"
    assert workflow.name == "test workflow"
    assert workflow.priority == 3
    assert workflow.notes == "test note"
    assert workflow.current_stage is None
    assert workflow.started_at is None
    assert workflow.completed_at is None


def test_insert_workflow_rejects_duplicate_id() -> None:
    workflow_id = _id()
    insert_workflow(
        workflow_id=workflow_id,
        name="a",
        workflow_type="x",
        priority=1,
        created_at=_NOW,
    )
    with pytest.raises(DuplicateWorkflowError):
        insert_workflow(
            workflow_id=workflow_id,
            name="b",
            workflow_type="y",
            priority=2,
            created_at=_NOW,
        )


def test_insert_workflow_rejects_blank_name() -> None:
    with pytest.raises(ValueError, match="name"):
        insert_workflow(
            workflow_id=_id(), name="  ", workflow_type="x", priority=1, created_at=_NOW
        )


def test_insert_workflow_rejects_blank_workflow_type() -> None:
    with pytest.raises(ValueError, match="workflow_type"):
        insert_workflow(
            workflow_id=_id(), name="a", workflow_type=" ", priority=1, created_at=_NOW
        )


def test_insert_workflow_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="created_at"):
        insert_workflow(
            workflow_id=_id(),
            name="a",
            workflow_type="x",
            priority=1,
            created_at=datetime(2024, 1, 1),
        )


def test_assemble_workflow_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_workflow(_id())


def test_status_and_timestamps_resolve_from_latest_event() -> None:
    workflow_id = _id()
    insert_workflow(
        workflow_id=workflow_id,
        name="a",
        workflow_type="x",
        priority=1,
        created_at=_NOW,
    )
    record_event(
        workflow_id=workflow_id,
        kind="CREATED",
        payload={"current_stage": "initializing"},
        recorded_at=_NOW,
    )
    workflow = assemble_workflow(workflow_id)
    assert workflow.status == "created"
    assert workflow.current_stage == "initializing"

    record_event(workflow_id=workflow_id, kind="QUEUED", payload={}, recorded_at=_NOW)
    assert assemble_workflow(workflow_id).status == "queued"

    record_event(workflow_id=workflow_id, kind="STARTED", payload={}, recorded_at=_NOW)
    workflow = assemble_workflow(workflow_id)
    assert workflow.status == "running"
    assert workflow.started_at == _NOW

    record_event(
        workflow_id=workflow_id,
        kind="STEP_STARTED",
        payload={"step_id": "s-1", "step_name": "discover"},
        recorded_at=_NOW,
    )
    workflow = assemble_workflow(workflow_id)
    assert workflow.current_stage == "discover"

    record_event(workflow_id=workflow_id, kind="PAUSED", payload={}, recorded_at=_NOW)
    assert assemble_workflow(workflow_id).status == "paused"

    record_event(workflow_id=workflow_id, kind="STARTED", payload={}, recorded_at=_NOW)
    workflow = assemble_workflow(workflow_id)
    assert workflow.status == "running"

    record_event(
        workflow_id=workflow_id, kind="COMPLETED", payload={}, recorded_at=_NOW
    )
    workflow = assemble_workflow(workflow_id)
    assert workflow.status == "completed"
    assert workflow.completed_at == _NOW

    record_event(
        workflow_id=workflow_id,
        kind="ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_workflow(workflow_id).status == "archived"


def test_started_at_set_only_on_first_started_event() -> None:
    workflow_id = _id()
    insert_workflow(
        workflow_id=workflow_id,
        name="a",
        workflow_type="x",
        priority=1,
        created_at=_NOW,
    )
    first_start = _NOW
    record_event(
        workflow_id=workflow_id, kind="STARTED", payload={}, recorded_at=first_start
    )
    record_event(workflow_id=workflow_id, kind="PAUSED", payload={}, recorded_at=_NOW)
    later = datetime(2026, 1, 1, tzinfo=UTC)
    record_event(workflow_id=workflow_id, kind="STARTED", payload={}, recorded_at=later)
    workflow = assemble_workflow(workflow_id)
    assert workflow.started_at == first_start  # unchanged by resume


def test_list_by_status_filters() -> None:
    marker = f"status-marker-{uuid4().hex[:8]}"
    created_id = _id()
    insert_workflow(
        workflow_id=created_id,
        name="a",
        workflow_type=marker,
        priority=1,
        created_at=_NOW,
    )
    queued_id = _id()
    insert_workflow(
        workflow_id=queued_id,
        name="a",
        workflow_type=marker,
        priority=1,
        created_at=_NOW,
    )
    record_event(workflow_id=queued_id, kind="QUEUED", payload={}, recorded_at=_NOW)

    created_only = [w for w in list_by_status("created") if w.workflow_type == marker]
    assert [w.workflow_id for w in created_only] == [created_id]

    queued_only = [w for w in list_by_status("queued") if w.workflow_type == marker]
    assert [w.workflow_id for w in queued_only] == [queued_id]


def test_list_by_priority_filters() -> None:
    marker = f"priority-marker-{uuid4().hex[:8]}"
    workflow_id = _id()
    insert_workflow(
        workflow_id=workflow_id,
        name="a",
        workflow_type=marker,
        priority=42,
        created_at=_NOW,
    )
    found = [w for w in list_by_priority(42) if w.workflow_type == marker]
    assert [w.workflow_id for w in found] == [workflow_id]


def test_list_running_filters() -> None:
    workflow_id = _id()
    insert_workflow(
        workflow_id=workflow_id,
        name="a",
        workflow_type="x",
        priority=1,
        created_at=_NOW,
    )
    record_event(workflow_id=workflow_id, kind="STARTED", payload={}, recorded_at=_NOW)
    assert workflow_id in {w.workflow_id for w in list_running()}


def test_list_failed_filters() -> None:
    workflow_id = _id()
    insert_workflow(
        workflow_id=workflow_id,
        name="a",
        workflow_type="x",
        priority=1,
        created_at=_NOW,
    )
    record_event(workflow_id=workflow_id, kind="STARTED", payload={}, recorded_at=_NOW)
    record_event(
        workflow_id=workflow_id,
        kind="FAILED",
        payload={"reason": "error"},
        recorded_at=_NOW,
    )
    assert workflow_id in {w.workflow_id for w in list_failed()}


def test_list_completed_filters() -> None:
    workflow_id = _id()
    insert_workflow(
        workflow_id=workflow_id,
        name="a",
        workflow_type="x",
        priority=1,
        created_at=_NOW,
    )
    record_event(workflow_id=workflow_id, kind="STARTED", payload={}, recorded_at=_NOW)
    record_event(
        workflow_id=workflow_id, kind="COMPLETED", payload={}, recorded_at=_NOW
    )
    assert workflow_id in {w.workflow_id for w in list_completed()}


def test_list_long_running_filters_by_cutoff() -> None:
    workflow_id = _id()
    insert_workflow(
        workflow_id=workflow_id,
        name="a",
        workflow_type="x",
        priority=1,
        created_at=_NOW,
    )
    record_event(workflow_id=workflow_id, kind="STARTED", payload={}, recorded_at=_NOW)
    future_cutoff = datetime(2999, 1, 1, tzinfo=UTC)
    assert workflow_id in {w.workflow_id for w in list_long_running(future_cutoff)}

    past_cutoff = datetime(2000, 1, 1, tzinfo=UTC)
    assert workflow_id not in {w.workflow_id for w in list_long_running(past_cutoff)}


def test_list_workflows_with_no_filters_includes_created_workflow() -> None:
    workflow_id = _id()
    insert_workflow(
        workflow_id=workflow_id,
        name="a",
        workflow_type="x",
        priority=1,
        created_at=_NOW,
    )
    assert workflow_id in {w.workflow_id for w in list_workflows()}


def test_insert_step_creates_row() -> None:
    workflow_id = _id()
    insert_workflow(
        workflow_id=workflow_id,
        name="a",
        workflow_type="x",
        priority=1,
        created_at=_NOW,
    )
    step_id = _id()
    insert_step(
        step_id=step_id,
        workflow_id=workflow_id,
        step_name="discover",
        step_order=1,
        source_module="relationship_discovery",
        created_at=_NOW,
    )
    step = assemble_step(step_id)
    assert step.workflow_id == workflow_id
    assert step.step_name == "discover"
    assert step.step_order == 1
    assert step.source_module == "relationship_discovery"
    assert step.status == "pending"


def test_insert_step_rejects_duplicate_id() -> None:
    workflow_id = _id()
    insert_workflow(
        workflow_id=workflow_id,
        name="a",
        workflow_type="x",
        priority=1,
        created_at=_NOW,
    )
    step_id = _id()
    insert_step(
        step_id=step_id,
        workflow_id=workflow_id,
        step_name="a",
        step_order=1,
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    with pytest.raises(DuplicateStepError):
        insert_step(
            step_id=step_id,
            workflow_id=workflow_id,
            step_name="b",
            step_order=2,
            source_module="hypothesis_engine",
            created_at=_NOW,
        )


def test_insert_step_rejects_blank_step_name() -> None:
    workflow_id = _id()
    insert_workflow(
        workflow_id=workflow_id,
        name="a",
        workflow_type="x",
        priority=1,
        created_at=_NOW,
    )
    with pytest.raises(ValueError, match="step_name"):
        insert_step(
            step_id=_id(),
            workflow_id=workflow_id,
            step_name=" ",
            step_order=1,
            source_module="hypothesis_engine",
            created_at=_NOW,
        )


def test_assemble_step_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_step(_id())


def test_step_status_resolves_from_parent_workflow_event_log() -> None:
    workflow_id = _id()
    insert_workflow(
        workflow_id=workflow_id,
        name="a",
        workflow_type="x",
        priority=1,
        created_at=_NOW,
    )
    step_id = _id()
    insert_step(
        step_id=step_id,
        workflow_id=workflow_id,
        step_name="a",
        step_order=1,
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    assert assemble_step(step_id).status == "pending"

    record_event(
        workflow_id=workflow_id,
        kind="STEP_STARTED",
        payload={"step_id": step_id, "step_name": "a"},
        recorded_at=_NOW,
    )
    step = assemble_step(step_id)
    assert step.status == "running"
    assert step.started_at == _NOW

    record_event(
        workflow_id=workflow_id,
        kind="STEP_COMPLETED",
        payload={"step_id": step_id},
        recorded_at=_NOW,
    )
    step = assemble_step(step_id)
    assert step.status == "completed"
    assert step.completed_at == _NOW


def test_step_events_scoped_to_correct_step_id() -> None:
    """A `STEP_STARTED` event for one step must not affect a sibling
    step's own derived status."""
    workflow_id = _id()
    insert_workflow(
        workflow_id=workflow_id,
        name="a",
        workflow_type="x",
        priority=1,
        created_at=_NOW,
    )
    step_a = _id()
    insert_step(
        step_id=step_a,
        workflow_id=workflow_id,
        step_name="a",
        step_order=1,
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    step_b = _id()
    insert_step(
        step_id=step_b,
        workflow_id=workflow_id,
        step_name="b",
        step_order=2,
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    record_event(
        workflow_id=workflow_id,
        kind="STEP_STARTED",
        payload={"step_id": step_a, "step_name": "a"},
        recorded_at=_NOW,
    )
    assert assemble_step(step_a).status == "running"
    assert assemble_step(step_b).status == "pending"


def test_list_steps_by_workflow_orders_by_step_order() -> None:
    workflow_id = _id()
    insert_workflow(
        workflow_id=workflow_id,
        name="a",
        workflow_type="x",
        priority=1,
        created_at=_NOW,
    )
    second_id = _id()
    first_id = _id()
    insert_step(
        step_id=second_id,
        workflow_id=workflow_id,
        step_name="second",
        step_order=2,
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    insert_step(
        step_id=first_id,
        workflow_id=workflow_id,
        step_name="first",
        step_order=1,
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    found = list_steps_by_workflow(workflow_id)
    assert [s.step_id for s in found] == [first_id, second_id]


def test_insert_dependency_creates_row() -> None:
    workflow_id = _id()
    insert_workflow(
        workflow_id=workflow_id,
        name="a",
        workflow_type="x",
        priority=1,
        created_at=_NOW,
    )
    step_id = _id()
    insert_step(
        step_id=step_id,
        workflow_id=workflow_id,
        step_name="a",
        step_order=1,
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    dependency_id = _id()
    insert_dependency(
        dependency_id=dependency_id,
        workflow_id=workflow_id,
        depends_on_step=step_id,
        required_status="completed",
        created_at=_NOW,
    )
    dependency = assemble_dependency(dependency_id)
    assert dependency.workflow_id == workflow_id
    assert dependency.depends_on_step == step_id
    assert dependency.required_status == "completed"


def test_insert_dependency_rejects_duplicate_id() -> None:
    workflow_id = _id()
    insert_workflow(
        workflow_id=workflow_id,
        name="a",
        workflow_type="x",
        priority=1,
        created_at=_NOW,
    )
    step_id = _id()
    insert_step(
        step_id=step_id,
        workflow_id=workflow_id,
        step_name="a",
        step_order=1,
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    dependency_id = _id()
    insert_dependency(
        dependency_id=dependency_id,
        workflow_id=workflow_id,
        depends_on_step=step_id,
        required_status="completed",
        created_at=_NOW,
    )
    with pytest.raises(DuplicateDependencyError):
        insert_dependency(
            dependency_id=dependency_id,
            workflow_id=workflow_id,
            depends_on_step=step_id,
            required_status="pending",
            created_at=_NOW,
        )


def test_assemble_dependency_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_dependency(_id())


def test_list_dependencies_by_workflow_filters() -> None:
    workflow_id = _id()
    insert_workflow(
        workflow_id=workflow_id,
        name="a",
        workflow_type="x",
        priority=1,
        created_at=_NOW,
    )
    step_id = _id()
    insert_step(
        step_id=step_id,
        workflow_id=workflow_id,
        step_name="a",
        step_order=1,
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    dependency_id = _id()
    insert_dependency(
        dependency_id=dependency_id,
        workflow_id=workflow_id,
        depends_on_step=step_id,
        required_status="completed",
        created_at=_NOW,
    )
    found = list_dependencies_by_workflow(workflow_id)
    assert [d.dependency_id for d in found] == [dependency_id]


def test_list_outstanding_dependencies_reflects_step_progress() -> None:
    workflow_id = _id()
    insert_workflow(
        workflow_id=workflow_id,
        name="a",
        workflow_type="x",
        priority=1,
        created_at=_NOW,
    )
    step_id = _id()
    insert_step(
        step_id=step_id,
        workflow_id=workflow_id,
        step_name="a",
        step_order=1,
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    dependency_id = _id()
    insert_dependency(
        dependency_id=dependency_id,
        workflow_id=workflow_id,
        depends_on_step=step_id,
        required_status="completed",
        created_at=_NOW,
    )
    assert dependency_id in {d.dependency_id for d in list_outstanding_dependencies()}

    record_event(
        workflow_id=workflow_id,
        kind="STEP_STARTED",
        payload={"step_id": step_id, "step_name": "a"},
        recorded_at=_NOW,
    )
    record_event(
        workflow_id=workflow_id,
        kind="STEP_COMPLETED",
        payload={"step_id": step_id},
        recorded_at=_NOW,
    )
    assert dependency_id not in {
        d.dependency_id for d in list_outstanding_dependencies()
    }
