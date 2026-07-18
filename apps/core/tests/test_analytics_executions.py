"""`analytics.executions` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.analytics.analyses import create_analysis
from aurum_core.analytics.executions import start_execution
from aurum_core.analytics.lifecycle import LifecycleError
from aurum_core.analytics.monitoring import (
    activate_analysis,
    archive_analysis,
    deprecate_analysis,
    register_analysis,
)

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"an-exe-test-{uuid4().hex[:12]}"


def _created_analysis_id() -> str:
    return create_analysis(
        analysis_name="test",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
        analysis_id=_id(),
    ).analysis_id


def _active_analysis_id() -> str:
    analysis_id = _created_analysis_id()
    register_analysis(analysis_id=analysis_id, at=_NOW)
    activate_analysis(analysis_id=analysis_id, at=_NOW)
    return analysis_id


def test_start_execution_starts_running() -> None:
    analysis_id = _active_analysis_id()
    execution = start_execution(
        analysis_id=analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    assert execution.status == "running"


def test_start_execution_generates_id_when_not_supplied() -> None:
    analysis_id = _active_analysis_id()
    execution = start_execution(
        analysis_id=analysis_id,
        execution_identifier="run-2",
        dataset_reference="dataset-ref-2",
        started_at=_NOW,
    )
    assert execution.execution_id


def test_start_execution_stores_fields() -> None:
    analysis_id = _active_analysis_id()
    execution = start_execution(
        analysis_id=analysis_id,
        execution_identifier="run-3",
        dataset_reference="dataset-ref-3",
        started_at=_NOW,
        execution_id=_id(),
    )
    assert execution.analysis_id == analysis_id
    assert execution.execution_identifier == "run-3"
    assert execution.dataset_reference == "dataset-ref-3"
    assert execution.started_at == _NOW
    assert execution.completed_at is None


def test_start_execution_rejects_missing_analysis() -> None:
    with pytest.raises(LookupError):
        start_execution(
            analysis_id="does-not-exist",
            execution_identifier="run-1",
            dataset_reference="dataset-ref-1",
            started_at=_NOW,
        )


def test_start_execution_rejects_created_analysis() -> None:
    """An analysis still `created` (not yet registered/activated) is
    not eligible."""
    analysis_id = _created_analysis_id()
    with pytest.raises(LifecycleError):
        start_execution(
            analysis_id=analysis_id,
            execution_identifier="run-1",
            dataset_reference="dataset-ref-1",
            started_at=_NOW,
        )


def test_start_execution_rejects_registered_but_inactive_analysis() -> None:
    analysis_id = _created_analysis_id()
    register_analysis(analysis_id=analysis_id, at=_NOW)
    with pytest.raises(LifecycleError):
        start_execution(
            analysis_id=analysis_id,
            execution_identifier="run-1",
            dataset_reference="dataset-ref-1",
            started_at=_NOW,
        )


def test_start_execution_rejects_deprecated_analysis() -> None:
    analysis_id = _active_analysis_id()
    deprecate_analysis(analysis_id=analysis_id, at=_NOW)
    with pytest.raises(LifecycleError):
        start_execution(
            analysis_id=analysis_id,
            execution_identifier="run-1",
            dataset_reference="dataset-ref-1",
            started_at=_NOW,
        )


def test_start_execution_rejects_archived_analysis() -> None:
    analysis_id = _active_analysis_id()
    archive_analysis(analysis_id=analysis_id, at=_NOW, reason="closing")
    with pytest.raises(LifecycleError):
        start_execution(
            analysis_id=analysis_id,
            execution_identifier="run-1",
            dataset_reference="dataset-ref-1",
            started_at=_NOW,
        )


def test_start_execution_accepts_unknown_execution_identifier() -> None:
    """`execution_identifier` is a deliberately open string -- unknown
    values are permitted (ADR-0041 Context)."""
    analysis_id = _active_analysis_id()
    execution = start_execution(
        analysis_id=analysis_id,
        execution_identifier="a_brand_new_run_label",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    assert execution.execution_identifier == "a_brand_new_run_label"
