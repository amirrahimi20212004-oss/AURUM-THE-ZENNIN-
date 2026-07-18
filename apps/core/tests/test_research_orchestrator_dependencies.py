"""`research_orchestrator.dependencies` tests. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.research_orchestrator.dependencies import add_dependency
from aurum_core.research_orchestrator.steps import add_workflow_step
from aurum_core.research_orchestrator.workflows import create_workflow

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"ro-dep-test-{uuid4().hex[:12]}"


def _workflow_id() -> str:
    return create_workflow(
        name="test", workflow_type="x", priority=1, created_at=_NOW, workflow_id=_id()
    ).workflow_id


def _step_id(workflow_id: str) -> str:
    return add_workflow_step(
        workflow_id=workflow_id,
        step_name="x",
        step_order=1,
        source_module="hypothesis_engine",
        created_at=_NOW,
    ).step_id


def test_add_dependency_stores_fields() -> None:
    workflow_id = _workflow_id()
    step_id = _step_id(workflow_id)
    dependency = add_dependency(
        workflow_id=workflow_id,
        depends_on_step=step_id,
        required_status="completed",
        created_at=_NOW,
    )
    assert dependency.workflow_id == workflow_id
    assert dependency.depends_on_step == step_id
    assert dependency.required_status == "completed"


def test_add_dependency_generates_id_when_not_supplied() -> None:
    workflow_id = _workflow_id()
    step_id = _step_id(workflow_id)
    dependency = add_dependency(
        workflow_id=workflow_id,
        depends_on_step=step_id,
        required_status="pending",
        created_at=_NOW,
    )
    assert dependency.dependency_id


def test_add_dependency_rejects_missing_workflow() -> None:
    workflow_id = _workflow_id()
    step_id = _step_id(workflow_id)
    with pytest.raises(LookupError):
        add_dependency(
            workflow_id="does-not-exist",
            depends_on_step=step_id,
            required_status="completed",
            created_at=_NOW,
        )


def test_add_dependency_rejects_missing_step() -> None:
    workflow_id = _workflow_id()
    with pytest.raises(LookupError):
        add_dependency(
            workflow_id=workflow_id,
            depends_on_step="does-not-exist",
            required_status="completed",
            created_at=_NOW,
        )


def test_add_dependency_rejects_invalid_required_status() -> None:
    workflow_id = _workflow_id()
    step_id = _step_id(workflow_id)
    with pytest.raises(ValueError, match="required_status"):
        add_dependency(
            workflow_id=workflow_id,
            depends_on_step=step_id,
            required_status="bogus",  # type: ignore[arg-type]
            created_at=_NOW,
        )
