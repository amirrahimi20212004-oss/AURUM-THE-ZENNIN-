"""`analytics.monitoring` tests. Requires a real Postgres with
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
    complete_execution,
    deprecate_analysis,
    fail_execution,
    register_analysis,
    summarize_monitoring,
)
from aurum_core.analytics.repository import (
    Analysis,
    assemble_execution,
    assemble_result,
)
from aurum_core.analytics.results import record_result

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"an-mon-test-{uuid4().hex[:12]}"


def _create() -> Analysis:
    return create_analysis(
        analysis_name="test",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
        analysis_id=_id(),
    )


def _create_registered() -> Analysis:
    analysis = _create()
    return register_analysis(analysis_id=analysis.analysis_id, at=_NOW)


def _create_active() -> Analysis:
    analysis = _create_registered()
    return activate_analysis(analysis_id=analysis.analysis_id, at=_NOW)


def test_register_analysis_requires_created_status() -> None:
    analysis = _create_registered()  # already "registered"
    with pytest.raises(LifecycleError):
        register_analysis(analysis_id=analysis.analysis_id, at=_NOW)


def test_register_analysis_rejects_archived_analysis() -> None:
    analysis = _create()
    archive_analysis(analysis_id=analysis.analysis_id, at=_NOW, reason="closed")
    with pytest.raises(LifecycleError):
        register_analysis(analysis_id=analysis.analysis_id, at=_NOW)


def test_register_analysis_success() -> None:
    analysis = _create()
    updated = register_analysis(analysis_id=analysis.analysis_id, at=_NOW)
    assert updated.status == "registered"


def test_activate_analysis_requires_registered_status() -> None:
    analysis = _create()  # still "created"
    with pytest.raises(LifecycleError):
        activate_analysis(analysis_id=analysis.analysis_id, at=_NOW)


def test_activate_analysis_rejects_archived_analysis() -> None:
    analysis = _create_registered()
    archive_analysis(analysis_id=analysis.analysis_id, at=_NOW, reason="closed")
    with pytest.raises(LifecycleError):
        activate_analysis(analysis_id=analysis.analysis_id, at=_NOW)


def test_activate_analysis_success() -> None:
    analysis = _create_registered()
    updated = activate_analysis(analysis_id=analysis.analysis_id, at=_NOW)
    assert updated.status == "active"


def test_deprecate_analysis_rejects_created_status() -> None:
    analysis = _create()  # still "created"
    with pytest.raises(LifecycleError):
        deprecate_analysis(analysis_id=analysis.analysis_id, at=_NOW)


def test_deprecate_analysis_requires_active_status() -> None:
    analysis = _create_registered()  # still "registered"
    with pytest.raises(LifecycleError):
        deprecate_analysis(analysis_id=analysis.analysis_id, at=_NOW)


def test_deprecate_analysis_success() -> None:
    analysis = _create_active()
    updated = deprecate_analysis(analysis_id=analysis.analysis_id, at=_NOW)
    assert updated.status == "deprecated"


def test_archive_analysis_legal_from_every_non_terminal_status() -> None:
    created = _create()
    updated = archive_analysis(
        analysis_id=created.analysis_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    registered = _create_registered()
    updated = archive_analysis(
        analysis_id=registered.analysis_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    active = _create_active()
    updated = archive_analysis(
        analysis_id=active.analysis_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    deprecated = _create_active()
    deprecate_analysis(analysis_id=deprecated.analysis_id, at=_NOW)
    updated = archive_analysis(
        analysis_id=deprecated.analysis_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"


def test_archive_analysis_raises_when_already_archived() -> None:
    analysis = _create()
    archive_analysis(analysis_id=analysis.analysis_id, at=_NOW, reason="first")
    with pytest.raises(LifecycleError):
        archive_analysis(analysis_id=analysis.analysis_id, at=_NOW, reason="second")


def test_archive_analysis_rejects_blank_reason() -> None:
    analysis = _create()
    with pytest.raises(ValueError, match="reason"):
        archive_analysis(analysis_id=analysis.analysis_id, at=_NOW, reason="  ")


def test_archive_analysis_sweeps_every_execution_to_archived() -> None:
    analysis = _create_active()
    running = start_execution(
        analysis_id=analysis.analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    completed = start_execution(
        analysis_id=analysis.analysis_id,
        execution_identifier="run-2",
        dataset_reference="dataset-ref-2",
        started_at=_NOW,
    )
    complete_execution(execution_id=completed.execution_id, at=_NOW)
    failed = start_execution(
        analysis_id=analysis.analysis_id,
        execution_identifier="run-3",
        dataset_reference="dataset-ref-3",
        started_at=_NOW,
    )
    fail_execution(execution_id=failed.execution_id, at=_NOW, reason="no data")

    archive_analysis(analysis_id=analysis.analysis_id, at=_NOW, reason="done")

    assert assemble_execution(running.execution_id).status == "archived"
    assert assemble_execution(completed.execution_id).status == "archived"
    assert assemble_execution(failed.execution_id).status == "archived"


def test_archive_analysis_does_not_sweep_results() -> None:
    """Disclosed asymmetry with executions -- results remain historical
    facts, unaffected by analysis archival (ADR-0041 Context/
    Consequences item 3)."""
    analysis = _create_active()
    execution = start_execution(
        analysis_id=analysis.analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    complete_execution(execution_id=execution.execution_id, at=_NOW)
    result = record_result(
        execution_id=execution.execution_id,
        result_type="x",
        result_reference="result-ref-1",
        created_at=_NOW,
    )
    archive_analysis(analysis_id=analysis.analysis_id, at=_NOW, reason="done")
    assert assemble_result(result.result_id).status == "recorded"


def test_complete_execution_requires_running_status() -> None:
    analysis = _create_active()
    execution = start_execution(
        analysis_id=analysis.analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    complete_execution(
        execution_id=execution.execution_id, at=_NOW
    )  # already completed
    with pytest.raises(LifecycleError):
        complete_execution(execution_id=execution.execution_id, at=_NOW)


def test_complete_execution_success() -> None:
    analysis = _create_active()
    execution = start_execution(
        analysis_id=analysis.analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    updated = complete_execution(execution_id=execution.execution_id, at=_NOW)
    assert updated.status == "completed"
    assert updated.completed_at is not None


def test_fail_execution_requires_running_status() -> None:
    analysis = _create_active()
    execution = start_execution(
        analysis_id=analysis.analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    complete_execution(
        execution_id=execution.execution_id, at=_NOW
    )  # already completed
    with pytest.raises(LifecycleError):
        fail_execution(execution_id=execution.execution_id, at=_NOW, reason="x")


def test_fail_execution_success() -> None:
    analysis = _create_active()
    execution = start_execution(
        analysis_id=analysis.analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    updated = fail_execution(
        execution_id=execution.execution_id, at=_NOW, reason="no data"
    )
    assert updated.status == "failed"
    assert updated.completed_at is not None


def test_fail_execution_rejects_blank_reason() -> None:
    analysis = _create_active()
    execution = start_execution(
        analysis_id=analysis.analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    with pytest.raises(ValueError, match="reason"):
        fail_execution(execution_id=execution.execution_id, at=_NOW, reason=" ")


def test_summarize_monitoring_reflects_current_state() -> None:
    analysis = _create_active()
    execution = start_execution(
        analysis_id=analysis.analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    complete_execution(execution_id=execution.execution_id, at=_NOW)
    record_result(
        execution_id=execution.execution_id,
        result_type="x",
        result_reference="result-ref-1",
        created_at=_NOW,
    )
    snapshot = summarize_monitoring(analysis.analysis_id)
    assert snapshot.status == "active"
    assert snapshot.execution_count == 1
    assert snapshot.result_count == 1


def test_summarize_monitoring_with_no_executions() -> None:
    analysis = _create()
    snapshot = summarize_monitoring(analysis.analysis_id)
    assert snapshot.status == "created"
    assert snapshot.execution_count == 0
    assert snapshot.result_count == 0


def test_fail_execution_sets_completed_at_distinct_from_started_at() -> None:
    analysis = _create_active()
    execution = start_execution(
        analysis_id=analysis.analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    later = datetime(2030, 1, 1, tzinfo=UTC)
    updated = fail_execution(execution_id=execution.execution_id, at=later, reason="x")
    assert updated.started_at == _NOW
    assert updated.completed_at == later
