"""`analytics.repository` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.analytics.events import record_event
from aurum_core.analytics.repository import (
    DuplicateAnalysisError,
    DuplicateExecutionError,
    DuplicateResultError,
    assemble_analysis,
    assemble_execution,
    assemble_result,
    insert_analysis,
    insert_execution,
    insert_result,
    list_active_analyses,
    list_analyses,
    list_archived_analyses,
    list_deprecated_analyses,
    list_executions_by_analysis,
    list_executions_by_status,
    list_failed_executions,
    list_latest_executions,
    list_results_by_analysis,
    list_results_by_execution,
)

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"an-repo-test-{uuid4().hex[:12]}"


def test_insert_analysis_creates_row_with_no_events_yet() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="test analysis",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
        notes="test note",
    )
    analysis = assemble_analysis(analysis_id)
    assert analysis.status == "created"
    assert analysis.analysis_name == "test analysis"
    assert analysis.analysis_type == "x"
    assert analysis.version == "1.0.0"
    assert analysis.notes == "test note"


def test_insert_analysis_rejects_duplicate_id() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    with pytest.raises(DuplicateAnalysisError):
        insert_analysis(
            analysis_id=analysis_id,
            analysis_name="b",
            analysis_type="y",
            version="2.0.0",
            created_at=_NOW,
        )


def test_insert_analysis_rejects_blank_name() -> None:
    with pytest.raises(ValueError, match="analysis_name"):
        insert_analysis(
            analysis_id=_id(),
            analysis_name="  ",
            analysis_type="x",
            version="1.0.0",
            created_at=_NOW,
        )


def test_insert_analysis_rejects_blank_analysis_type() -> None:
    with pytest.raises(ValueError, match="analysis_type"):
        insert_analysis(
            analysis_id=_id(),
            analysis_name="a",
            analysis_type=" ",
            version="1.0.0",
            created_at=_NOW,
        )


def test_insert_analysis_rejects_blank_version() -> None:
    with pytest.raises(ValueError, match="version"):
        insert_analysis(
            analysis_id=_id(),
            analysis_name="a",
            analysis_type="x",
            version=" ",
            created_at=_NOW,
        )


def test_insert_analysis_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="created_at"):
        insert_analysis(
            analysis_id=_id(),
            analysis_name="a",
            analysis_type="x",
            version="1.0.0",
            created_at=datetime(2024, 1, 1),
        )


def test_assemble_analysis_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_analysis(_id())


def test_analysis_status_resolves_from_latest_event() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    assert assemble_analysis(analysis_id).status == "created"

    record_event(
        analysis_id=analysis_id, kind="REGISTERED", payload={}, recorded_at=_NOW
    )
    assert assemble_analysis(analysis_id).status == "registered"

    record_event(
        analysis_id=analysis_id, kind="ACTIVATED", payload={}, recorded_at=_NOW
    )
    assert assemble_analysis(analysis_id).status == "active"

    record_event(
        analysis_id=analysis_id, kind="DEPRECATED", payload={}, recorded_at=_NOW
    )
    assert assemble_analysis(analysis_id).status == "deprecated"

    record_event(
        analysis_id=analysis_id,
        kind="ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_analysis(analysis_id).status == "archived"


def test_list_analyses_filters_by_status() -> None:
    marker = f"status-marker-{uuid4().hex[:8]}"
    created_id = _id()
    insert_analysis(
        analysis_id=created_id,
        analysis_name="a",
        analysis_type=marker,
        version="1.0.0",
        created_at=_NOW,
    )
    registered_id = _id()
    insert_analysis(
        analysis_id=registered_id,
        analysis_name="a",
        analysis_type=marker,
        version="1.0.0",
        created_at=_NOW,
    )
    record_event(
        analysis_id=registered_id, kind="REGISTERED", payload={}, recorded_at=_NOW
    )

    created_only = [
        a for a in list_analyses(status="created") if a.analysis_type == marker
    ]
    assert [a.analysis_id for a in created_only] == [created_id]

    registered_only = [
        a for a in list_analyses(status="registered") if a.analysis_type == marker
    ]
    assert [a.analysis_id for a in registered_only] == [registered_id]


def test_list_active_analyses_filters() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    record_event(
        analysis_id=analysis_id, kind="REGISTERED", payload={}, recorded_at=_NOW
    )
    record_event(
        analysis_id=analysis_id, kind="ACTIVATED", payload={}, recorded_at=_NOW
    )
    assert analysis_id in {a.analysis_id for a in list_active_analyses()}


def test_list_deprecated_analyses_filters() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    record_event(
        analysis_id=analysis_id, kind="REGISTERED", payload={}, recorded_at=_NOW
    )
    record_event(
        analysis_id=analysis_id, kind="ACTIVATED", payload={}, recorded_at=_NOW
    )
    record_event(
        analysis_id=analysis_id, kind="DEPRECATED", payload={}, recorded_at=_NOW
    )
    assert analysis_id in {a.analysis_id for a in list_deprecated_analyses()}


def test_list_archived_analyses_filters() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    record_event(
        analysis_id=analysis_id,
        kind="ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert analysis_id in {a.analysis_id for a in list_archived_analyses()}


def test_list_analyses_filters_by_analysis_type() -> None:
    marker = f"type-marker-{uuid4().hex[:8]}"
    matching_id = _id()
    insert_analysis(
        analysis_id=matching_id,
        analysis_name="a",
        analysis_type=marker,
        version="1.0.0",
        created_at=_NOW,
    )
    other_id = _id()
    insert_analysis(
        analysis_id=other_id,
        analysis_name="a",
        analysis_type=f"other-{marker}",
        version="1.0.0",
        created_at=_NOW,
    )
    found = list_analyses(analysis_type=marker)
    assert [a.analysis_id for a in found] == [matching_id]


def test_list_analyses_with_no_filters_includes_created_analysis() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    assert analysis_id in {a.analysis_id for a in list_analyses()}


def test_insert_execution_creates_row() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    execution_id = _id()
    insert_execution(
        execution_id=execution_id,
        analysis_id=analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    execution = assemble_execution(execution_id)
    assert execution.analysis_id == analysis_id
    assert execution.execution_identifier == "run-1"
    assert execution.dataset_reference == "dataset-ref-1"
    assert execution.started_at == _NOW
    assert execution.completed_at is None


def test_insert_execution_rejects_duplicate_id() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    execution_id = _id()
    insert_execution(
        execution_id=execution_id,
        analysis_id=analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    with pytest.raises(DuplicateExecutionError):
        insert_execution(
            execution_id=execution_id,
            analysis_id=analysis_id,
            execution_identifier="run-2",
            dataset_reference="dataset-ref-2",
            started_at=_NOW,
        )


def test_insert_execution_rejects_blank_dataset_reference() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    with pytest.raises(ValueError, match="dataset_reference"):
        insert_execution(
            execution_id=_id(),
            analysis_id=analysis_id,
            execution_identifier="run-1",
            dataset_reference=" ",
            started_at=_NOW,
        )


def test_insert_execution_rejects_naive_started_at() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    with pytest.raises(ValueError, match="started_at"):
        insert_execution(
            execution_id=_id(),
            analysis_id=analysis_id,
            execution_identifier="run-1",
            dataset_reference="dataset-ref-1",
            started_at=datetime(2024, 1, 1),
        )


def test_insert_execution_rejects_blank_execution_identifier() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    with pytest.raises(ValueError, match="execution_identifier"):
        insert_execution(
            execution_id=_id(),
            analysis_id=analysis_id,
            execution_identifier=" ",
            dataset_reference="dataset-ref-1",
            started_at=_NOW,
        )


def test_assemble_execution_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_execution(_id())


def test_execution_status_resolves_from_parent_analysis_event_log() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    execution_id = _id()
    insert_execution(
        execution_id=execution_id,
        analysis_id=analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    assert assemble_execution(execution_id).status == "created"

    record_event(
        analysis_id=analysis_id,
        kind="EXECUTION_STARTED",
        payload={"execution_id": execution_id},
        recorded_at=_NOW,
    )
    assert assemble_execution(execution_id).status == "running"

    record_event(
        analysis_id=analysis_id,
        kind="EXECUTION_COMPLETED",
        payload={"execution_id": execution_id},
        recorded_at=_NOW,
    )
    execution = assemble_execution(execution_id)
    assert execution.status == "completed"
    assert execution.completed_at == _NOW


def test_execution_failed_status_resolves() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    execution_id = _id()
    insert_execution(
        execution_id=execution_id,
        analysis_id=analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    record_event(
        analysis_id=analysis_id,
        kind="EXECUTION_STARTED",
        payload={"execution_id": execution_id},
        recorded_at=_NOW,
    )
    record_event(
        analysis_id=analysis_id,
        kind="EXECUTION_FAILED",
        payload={"execution_id": execution_id, "reason": "no data"},
        recorded_at=_NOW,
    )
    execution = assemble_execution(execution_id)
    assert execution.status == "failed"
    assert execution.completed_at == _NOW


def test_execution_events_ignore_kinds_scoped_to_other_executions() -> None:
    """A `RESULT_RECORDED` event's presence in the shared log must not
    itself alter an unrelated execution's derived status."""
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    execution_id = _id()
    insert_execution(
        execution_id=execution_id,
        analysis_id=analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    record_event(
        analysis_id=analysis_id,
        kind="RESULT_RECORDED",
        payload={"execution_id": "unrelated-execution", "result_id": "res-1"},
        recorded_at=_NOW,
    )
    assert assemble_execution(execution_id).status == "created"


def test_execution_events_scoped_to_correct_execution_id() -> None:
    """An `EXECUTION_STARTED` event for one execution must not affect a
    sibling execution's own derived status."""
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    execution_a = _id()
    insert_execution(
        execution_id=execution_a,
        analysis_id=analysis_id,
        execution_identifier="a",
        dataset_reference="dataset-ref-a",
        started_at=_NOW,
    )
    execution_b = _id()
    insert_execution(
        execution_id=execution_b,
        analysis_id=analysis_id,
        execution_identifier="b",
        dataset_reference="dataset-ref-b",
        started_at=_NOW,
    )
    record_event(
        analysis_id=analysis_id,
        kind="EXECUTION_STARTED",
        payload={"execution_id": execution_a},
        recorded_at=_NOW,
    )
    assert assemble_execution(execution_a).status == "running"
    assert assemble_execution(execution_b).status == "created"


def test_execution_swept_to_archived_by_analysis_archival() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    execution_id = _id()
    insert_execution(
        execution_id=execution_id,
        analysis_id=analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    record_event(
        analysis_id=analysis_id,
        kind="ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_execution(execution_id).status == "archived"


def test_list_executions_by_analysis_filters() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    execution_id = _id()
    insert_execution(
        execution_id=execution_id,
        analysis_id=analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    found = list_executions_by_analysis(analysis_id)
    assert [e.execution_id for e in found] == [execution_id]


def test_list_executions_by_status_filters() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    execution_id = _id()
    insert_execution(
        execution_id=execution_id,
        analysis_id=analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    record_event(
        analysis_id=analysis_id,
        kind="EXECUTION_STARTED",
        payload={"execution_id": execution_id},
        recorded_at=_NOW,
    )
    assert execution_id in {
        e.execution_id for e in list_executions_by_status("running")
    }


def test_list_executions_by_status_completed_filters() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    execution_id = _id()
    insert_execution(
        execution_id=execution_id,
        analysis_id=analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    record_event(
        analysis_id=analysis_id,
        kind="EXECUTION_STARTED",
        payload={"execution_id": execution_id},
        recorded_at=_NOW,
    )
    record_event(
        analysis_id=analysis_id,
        kind="EXECUTION_COMPLETED",
        payload={"execution_id": execution_id},
        recorded_at=_NOW,
    )
    assert execution_id in {
        e.execution_id for e in list_executions_by_status("completed")
    }


def test_list_failed_executions_filters() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    execution_id = _id()
    insert_execution(
        execution_id=execution_id,
        analysis_id=analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    record_event(
        analysis_id=analysis_id,
        kind="EXECUTION_STARTED",
        payload={"execution_id": execution_id},
        recorded_at=_NOW,
    )
    record_event(
        analysis_id=analysis_id,
        kind="EXECUTION_FAILED",
        payload={"execution_id": execution_id, "reason": "no data"},
        recorded_at=_NOW,
    )
    assert execution_id in {e.execution_id for e in list_failed_executions()}


def test_list_latest_executions_orders_by_started_at_descending() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    earlier = datetime(2020, 1, 1, tzinfo=UTC)
    later = datetime(2030, 1, 1, tzinfo=UTC)
    earlier_id = _id()
    insert_execution(
        execution_id=earlier_id,
        analysis_id=analysis_id,
        execution_identifier="early",
        dataset_reference="dataset-ref-1",
        started_at=earlier,
    )
    later_id = _id()
    insert_execution(
        execution_id=later_id,
        analysis_id=analysis_id,
        execution_identifier="late",
        dataset_reference="dataset-ref-2",
        started_at=later,
    )
    # The shared test Postgres accumulates executions from every other
    # test file, so a small `limit` cannot be assumed to contain both
    # of this test's own rows relative to each other -- request enough
    # rows to guarantee both appear, then compare their relative order.
    found = list_latest_executions(limit=10_000)
    found_ids = [
        e.execution_id for e in found if e.execution_id in {earlier_id, later_id}
    ]
    assert found_ids == [later_id, earlier_id]


def test_list_latest_executions_respects_limit() -> None:
    found = list_latest_executions(limit=1)
    assert len(found) <= 1


def test_list_latest_executions_rejects_non_positive_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        list_latest_executions(limit=0)


def test_insert_result_creates_row() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    execution_id = _id()
    insert_execution(
        execution_id=execution_id,
        analysis_id=analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    result_id = _id()
    insert_result(
        result_id=result_id,
        execution_id=execution_id,
        result_type="correlation_matrix",
        result_reference="result-ref-1",
        created_at=_NOW,
    )
    result = assemble_result(result_id)
    assert result.execution_id == execution_id
    assert result.result_type == "correlation_matrix"
    assert result.result_reference == "result-ref-1"
    assert result.status == "recorded"


def test_insert_result_rejects_duplicate_id() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    execution_id = _id()
    insert_execution(
        execution_id=execution_id,
        analysis_id=analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    result_id = _id()
    insert_result(
        result_id=result_id,
        execution_id=execution_id,
        result_type="x",
        result_reference="result-ref-1",
        created_at=_NOW,
    )
    with pytest.raises(DuplicateResultError):
        insert_result(
            result_id=result_id,
            execution_id=execution_id,
            result_type="y",
            result_reference="result-ref-2",
            created_at=_NOW,
        )


def test_insert_result_rejects_blank_result_type() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    execution_id = _id()
    insert_execution(
        execution_id=execution_id,
        analysis_id=analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    with pytest.raises(ValueError, match="result_type"):
        insert_result(
            result_id=_id(),
            execution_id=execution_id,
            result_type=" ",
            result_reference="result-ref-1",
            created_at=_NOW,
        )


def test_assemble_result_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_result(_id())


def test_insert_result_rejects_blank_result_reference() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    execution_id = _id()
    insert_execution(
        execution_id=execution_id,
        analysis_id=analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    with pytest.raises(ValueError, match="result_reference"):
        insert_result(
            result_id=_id(),
            execution_id=execution_id,
            result_type="x",
            result_reference=" ",
            created_at=_NOW,
        )


def test_insert_result_rejects_naive_created_at() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    execution_id = _id()
    insert_execution(
        execution_id=execution_id,
        analysis_id=analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    with pytest.raises(ValueError, match="created_at"):
        insert_result(
            result_id=_id(),
            execution_id=execution_id,
            result_type="x",
            result_reference="result-ref-1",
            created_at=datetime(2024, 1, 1),
        )


def test_result_status_is_always_recorded() -> None:
    """`AnalysisResult` has no lifecycle diagram of its own -- its
    status is fixed at `"recorded"` for its entire life (ADR-0041
    Context)."""
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    execution_id = _id()
    insert_execution(
        execution_id=execution_id,
        analysis_id=analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    result_id = _id()
    insert_result(
        result_id=result_id,
        execution_id=execution_id,
        result_type="x",
        result_reference="result-ref-1",
        created_at=_NOW,
    )
    record_event(
        analysis_id=analysis_id,
        kind="ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_result(result_id).status == "recorded"


def test_list_results_by_execution_filters() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    execution_id = _id()
    insert_execution(
        execution_id=execution_id,
        analysis_id=analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    result_id = _id()
    insert_result(
        result_id=result_id,
        execution_id=execution_id,
        result_type="x",
        result_reference="result-ref-1",
        created_at=_NOW,
    )
    found = list_results_by_execution(execution_id)
    assert [r.result_id for r in found] == [result_id]


def test_list_results_by_analysis_aggregates_across_executions() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    execution_a = _id()
    insert_execution(
        execution_id=execution_a,
        analysis_id=analysis_id,
        execution_identifier="a",
        dataset_reference="dataset-ref-a",
        started_at=_NOW,
    )
    execution_b = _id()
    insert_execution(
        execution_id=execution_b,
        analysis_id=analysis_id,
        execution_identifier="b",
        dataset_reference="dataset-ref-b",
        started_at=_NOW,
    )
    result_a = _id()
    insert_result(
        result_id=result_a,
        execution_id=execution_a,
        result_type="x",
        result_reference="result-ref-a",
        created_at=_NOW,
    )
    result_b = _id()
    insert_result(
        result_id=result_b,
        execution_id=execution_b,
        result_type="y",
        result_reference="result-ref-b",
        created_at=_NOW,
    )
    found = {r.result_id for r in list_results_by_analysis(analysis_id)}
    assert found == {result_a, result_b}


def test_list_results_by_execution_empty_when_none_recorded() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    execution_id = _id()
    insert_execution(
        execution_id=execution_id,
        analysis_id=analysis_id,
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    )
    assert list_results_by_execution(execution_id) == ()


def test_list_results_by_analysis_empty_when_no_executions() -> None:
    analysis_id = _id()
    insert_analysis(
        analysis_id=analysis_id,
        analysis_name="a",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
    )
    assert list_results_by_analysis(analysis_id) == ()
