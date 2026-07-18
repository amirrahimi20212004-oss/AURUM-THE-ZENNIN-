"""`research_orchestrator.workflows` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

from aurum_core.research_orchestrator.workflows import create_workflow

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"ro-wf-test-{uuid4().hex[:12]}"


def test_create_workflow_always_reaches_created_status() -> None:
    workflow = create_workflow(
        name="test",
        workflow_type="alpha_discovery_pipeline",
        priority=1,
        created_at=_NOW,
        workflow_id=_id(),
    )
    assert workflow.status == "created"


def test_create_workflow_generates_id_when_not_supplied() -> None:
    workflow = create_workflow(
        name="test", workflow_type="x", priority=1, created_at=_NOW
    )
    assert workflow.workflow_id


def test_create_workflow_stores_priority_and_notes() -> None:
    workflow = create_workflow(
        name="test",
        workflow_type="x",
        priority=7,
        created_at=_NOW,
        workflow_id=_id(),
        notes="registered via smoke path",
    )
    assert workflow.priority == 7
    assert workflow.notes == "registered via smoke path"


def test_create_workflow_stores_initial_current_stage() -> None:
    workflow = create_workflow(
        name="test",
        workflow_type="x",
        priority=1,
        created_at=_NOW,
        current_stage="initializing",
        workflow_id=_id(),
    )
    assert workflow.current_stage == "initializing"


def test_create_workflow_defaults_to_no_current_stage() -> None:
    workflow = create_workflow(
        name="test", workflow_type="x", priority=1, created_at=_NOW, workflow_id=_id()
    )
    assert workflow.current_stage is None
    assert workflow.started_at is None
    assert workflow.completed_at is None


def test_create_workflow_accepts_unknown_workflow_type() -> None:
    """`workflow_type` is a deliberately open string -- unknown values
    are permitted (ADR-0038 Context)."""
    workflow = create_workflow(
        name="test",
        workflow_type="a_brand_new_workflow_type",
        priority=1,
        created_at=_NOW,
        workflow_id=_id(),
    )
    assert workflow.workflow_type == "a_brand_new_workflow_type"
