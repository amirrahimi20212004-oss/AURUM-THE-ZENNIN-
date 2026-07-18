"""`analytics.results` tests. Requires a real Postgres with migrations
applied.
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
    fail_execution,
    register_analysis,
)
from aurum_core.analytics.repository import get_execution_row
from aurum_core.analytics.results import record_result

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"an-res-test-{uuid4().hex[:12]}"


def _active_analysis_id() -> str:
    analysis_id = create_analysis(
        analysis_name="test",
        analysis_type="x",
        version="1.0.0",
        created_at=_NOW,
        analysis_id=_id(),
    ).analysis_id
    register_analysis(analysis_id=analysis_id, at=_NOW)
    activate_analysis(analysis_id=analysis_id, at=_NOW)
    return analysis_id


def _running_execution_id() -> str:
    return start_execution(
        analysis_id=_active_analysis_id(),
        execution_identifier="run-1",
        dataset_reference="dataset-ref-1",
        started_at=_NOW,
    ).execution_id


def _completed_execution_id() -> str:
    execution_id = _running_execution_id()
    complete_execution(execution_id=execution_id, at=_NOW)
    return execution_id


def _failed_execution_id() -> str:
    execution_id = _running_execution_id()
    fail_execution(execution_id=execution_id, at=_NOW, reason="no data")
    return execution_id


def test_record_result_starts_recorded() -> None:
    execution_id = _completed_execution_id()
    result = record_result(
        execution_id=execution_id,
        result_type="correlation_matrix",
        result_reference="result-ref-1",
        created_at=_NOW,
    )
    assert result.status == "recorded"


def test_record_result_generates_id_when_not_supplied() -> None:
    execution_id = _completed_execution_id()
    result = record_result(
        execution_id=execution_id,
        result_type="x",
        result_reference="result-ref-2",
        created_at=_NOW,
    )
    assert result.result_id


def test_record_result_stores_fields() -> None:
    execution_id = _completed_execution_id()
    result = record_result(
        execution_id=execution_id,
        result_type="correlation_matrix",
        result_reference="result-ref-3",
        created_at=_NOW,
        result_id=_id(),
    )
    assert result.execution_id == execution_id
    assert result.result_type == "correlation_matrix"
    assert result.result_reference == "result-ref-3"


def test_record_result_rejects_missing_execution() -> None:
    with pytest.raises(LookupError):
        record_result(
            execution_id="does-not-exist",
            result_type="x",
            result_reference="result-ref-1",
            created_at=_NOW,
        )


def test_record_result_rejects_running_execution() -> None:
    """An execution still `running` (not yet finished) is not
    eligible."""
    execution_id = _running_execution_id()
    with pytest.raises(LifecycleError):
        record_result(
            execution_id=execution_id,
            result_type="x",
            result_reference="result-ref-1",
            created_at=_NOW,
        )


def test_record_result_accepts_failed_execution() -> None:
    """A `failed` execution may still record a diagnostic result
    (ADR-0041 Context)."""
    execution_id = _failed_execution_id()
    result = record_result(
        execution_id=execution_id,
        result_type="diagnostic",
        result_reference="result-ref-1",
        created_at=_NOW,
    )
    assert result.status == "recorded"


def test_record_result_rejects_archived_execution() -> None:
    """An execution swept to `archived` by its parent analysis's own
    archival is no longer eligible for new results (ADR-0041
    Context)."""
    row = get_execution_row(_completed_execution_id())
    assert row is not None
    archive_analysis(analysis_id=row.analysis_id, at=_NOW, reason="closing")
    with pytest.raises(LifecycleError):
        record_result(
            execution_id=row.execution_id,
            result_type="x",
            result_reference="result-ref-1",
            created_at=_NOW,
        )


def test_record_result_allows_multiple_results_per_execution() -> None:
    execution_id = _completed_execution_id()
    first = record_result(
        execution_id=execution_id,
        result_type="correlation_matrix",
        result_reference="result-ref-1",
        created_at=_NOW,
    )
    second = record_result(
        execution_id=execution_id,
        result_type="p_value",
        result_reference="result-ref-2",
        created_at=_NOW,
    )
    assert first.result_id != second.result_id


def test_record_result_accepts_unknown_result_type() -> None:
    """`result_type` is a deliberately open string -- unknown values
    are permitted (ADR-0041 Context)."""
    execution_id = _completed_execution_id()
    result = record_result(
        execution_id=execution_id,
        result_type="a_brand_new_result_type",
        result_reference="result-ref-1",
        created_at=_NOW,
    )
    assert result.result_type == "a_brand_new_result_type"
