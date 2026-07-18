"""`research_orchestrator.steps` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.research_orchestrator.steps import add_workflow_step
from aurum_core.research_orchestrator.workflows import create_workflow

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"ro-step-test-{uuid4().hex[:12]}"


def _workflow_id() -> str:
    return create_workflow(
        name="test", workflow_type="x", priority=1, created_at=_NOW, workflow_id=_id()
    ).workflow_id


def test_add_workflow_step_starts_pending() -> None:
    workflow_id = _workflow_id()
    step = add_workflow_step(
        workflow_id=workflow_id,
        step_name="discover_relationship",
        step_order=1,
        source_module="relationship_discovery",
        created_at=_NOW,
    )
    assert step.status == "pending"
    assert step.started_at is None
    assert step.completed_at is None


def test_add_workflow_step_generates_id_when_not_supplied() -> None:
    workflow_id = _workflow_id()
    step = add_workflow_step(
        workflow_id=workflow_id,
        step_name="x",
        step_order=1,
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    assert step.step_id


def test_add_workflow_step_stores_fields() -> None:
    workflow_id = _workflow_id()
    step = add_workflow_step(
        workflow_id=workflow_id,
        step_name="validate_hypothesis",
        step_order=2,
        source_module="hypothesis_engine",
        created_at=_NOW,
        step_id=_id(),
    )
    assert step.workflow_id == workflow_id
    assert step.step_name == "validate_hypothesis"
    assert step.step_order == 2
    assert step.source_module == "hypothesis_engine"


def test_add_workflow_step_rejects_missing_workflow() -> None:
    with pytest.raises(LookupError):
        add_workflow_step(
            workflow_id="does-not-exist",
            step_name="x",
            step_order=1,
            source_module="hypothesis_engine",
            created_at=_NOW,
        )


def test_add_workflow_step_accepts_unknown_source_module() -> None:
    """`source_module` is a deliberately open string -- unknown values
    are permitted (ADR-0038 Context)."""
    workflow_id = _workflow_id()
    step = add_workflow_step(
        workflow_id=workflow_id,
        step_name="x",
        step_order=1,
        source_module="a_brand_new_future_module",
        created_at=_NOW,
    )
    assert step.source_module == "a_brand_new_future_module"


def test_add_workflow_step_rejects_negative_step_order() -> None:
    workflow_id = _workflow_id()
    with pytest.raises(ValueError, match="step_order"):
        add_workflow_step(
            workflow_id=workflow_id,
            step_name="x",
            step_order=-1,
            source_module="hypothesis_engine",
            created_at=_NOW,
        )
