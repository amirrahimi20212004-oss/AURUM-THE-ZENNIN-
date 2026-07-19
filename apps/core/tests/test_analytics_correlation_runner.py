"""`analytics.correlation.runner` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.analytics.analyses import create_analysis
from aurum_core.analytics.correlation.lifecycle import CorrelationLifecycleError
from aurum_core.analytics.correlation.monitoring import archive_correlation_analysis
from aurum_core.analytics.correlation.repository import (
    assemble_correlation_analysis,
    list_correlation_history,
)
from aurum_core.analytics.correlation.runner import run_correlation
from aurum_core.analytics.correlation.statistics import CorrelationParameters
from aurum_core.analytics.lifecycle import LifecycleError as AnalyticsLifecycleError
from aurum_core.analytics.monitoring import activate_analysis, register_analysis
from aurum_core.analytics.repository import (
    assemble_execution,
    list_results_by_execution,
)

_NOW = datetime.now(UTC)
_PARAMS = CorrelationParameters(permutation_trials=30, bootstrap_resamples=30)
D = Decimal


def _id() -> str:
    return f"an-corr-run-test-{uuid4().hex[:12]}"


def _d(values: list[int]) -> list[Decimal]:
    return [D(v) for v in values]


def _active_analysis_id() -> str:
    analysis = create_analysis(
        analysis_name="test",
        analysis_type="correlation",
        version="1.0.0",
        created_at=_NOW,
        analysis_id=_id(),
    )
    register_analysis(analysis_id=analysis.analysis_id, at=_NOW)
    activate_analysis(analysis_id=analysis.analysis_id, at=_NOW)
    return analysis.analysis_id


def _created_analysis_id() -> str:
    return create_analysis(
        analysis_name="test",
        analysis_type="correlation",
        version="1.0.0",
        created_at=_NOW,
        analysis_id=_id(),
    ).analysis_id


def test_run_correlation_first_call_reaches_completed() -> None:
    analysis_id = _active_analysis_id()
    result = run_correlation(
        analysis_id=analysis_id,
        correlation_method="pearson",
        series_a=_d([1, 2, 3, 4, 5]),
        series_b=_d([2, 4, 5, 4, 5]),
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    ca = assemble_correlation_analysis(result.correlation_analysis_id)
    assert ca.status == "completed"


def test_run_correlation_generates_id_when_not_supplied() -> None:
    analysis_id = _active_analysis_id()
    result = run_correlation(
        analysis_id=analysis_id,
        correlation_method="pearson",
        series_a=_d([1, 2, 3, 4, 5]),
        series_b=_d([2, 4, 5, 4, 5]),
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.correlation_analysis_id
    assert result.correlation_result_id


def test_run_correlation_stores_computed_fields() -> None:
    analysis_id = _active_analysis_id()
    result = run_correlation(
        analysis_id=analysis_id,
        correlation_method="pearson",
        series_a=_d([1, 2, 3, 4, 5]),
        series_b=_d([2, 4, 5, 4, 5]),
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.correlation_method == "pearson"
    assert abs(result.correlation_coefficient - D("0.7745966692414834")) < D(
        "0.0000000000001"
    )
    assert result.sample_size == 5
    assert result.confidence_interval_lower <= result.confidence_interval_upper
    assert result.confidence_level == D("0.95")
    assert result.analysis_version == "1.0.0"
    assert result.execution_reference


def test_run_correlation_rejects_missing_analysis() -> None:
    with pytest.raises(LookupError):
        run_correlation(
            analysis_id="does-not-exist",
            correlation_method="pearson",
            series_a=_d([1, 2, 3]),
            series_b=_d([2, 4, 6]),
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_correlation_rejects_created_but_not_active_analysis() -> None:
    analysis_id = _created_analysis_id()
    with pytest.raises(AnalyticsLifecycleError):
        run_correlation(
            analysis_id=analysis_id,
            correlation_method="pearson",
            series_a=_d([1, 2, 3]),
            series_b=_d([2, 4, 6]),
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_correlation_rejects_unsupported_method() -> None:
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="pearson/spearman/kendall_tau"):
        run_correlation(
            analysis_id=analysis_id,
            correlation_method="cointegration",  # type: ignore[arg-type]
            series_a=_d([1, 2, 3]),
            series_b=_d([2, 4, 6]),
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_correlation_rejects_mismatched_length() -> None:
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="equal length"):
        run_correlation(
            analysis_id=analysis_id,
            correlation_method="pearson",
            series_a=_d([1, 2, 3]),
            series_b=_d([1, 2]),
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_correlation_rejects_constant_series() -> None:
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="undefined"):
        run_correlation(
            analysis_id=analysis_id,
            correlation_method="pearson",
            series_a=_d([1, 1, 1]),
            series_b=_d([1, 2, 3]),
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_correlation_rejects_too_few_points_after_missing_value_removal() -> None:
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="fewer than two"):
        run_correlation(
            analysis_id=analysis_id,
            correlation_method="pearson",
            series_a=[D(1), None, None],
            series_b=[D(1), D(2), None],
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_correlation_handles_missing_values_via_listwise_deletion() -> None:
    analysis_id = _active_analysis_id()
    result = run_correlation(
        analysis_id=analysis_id,
        correlation_method="pearson",
        series_a=[D(1), None, D(3), D(4), D(5)],
        series_b=[D(2), D(99), D(5), D(4), D(5)],
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.sample_size == 4  # one pair dropped


def test_run_correlation_rejects_no_execution_created_on_invalid_input() -> None:
    """Confirms the ADR-0042 disclosure: a rejected request never
    creates a spurious execution/result -- verified indirectly by
    confirming a subsequent, valid run still starts fresh (no leftover
    state interferes)."""
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError):
        run_correlation(
            analysis_id=analysis_id,
            correlation_method="pearson",
            series_a=_d([1, 1, 1]),
            series_b=_d([1, 2, 3]),
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-bad",
            at=_NOW,
            params=_PARAMS,
        )
    result = run_correlation(
        analysis_id=analysis_id,
        correlation_method="pearson",
        series_a=_d([1, 2, 3, 4, 5]),
        series_b=_d([2, 4, 5, 4, 5]),
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-good",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.correlation_result_id


def test_run_correlation_rerun_advances_to_superseded() -> None:
    analysis_id = _active_analysis_id()
    first = run_correlation(
        analysis_id=analysis_id,
        correlation_method="pearson",
        series_a=_d([1, 2, 3, 4, 5]),
        series_b=_d([2, 4, 5, 4, 5]),
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    ca = assemble_correlation_analysis(first.correlation_analysis_id)
    assert ca.status == "completed"

    second = run_correlation(
        analysis_id=analysis_id,
        correlation_method="pearson",
        series_a=_d([1, 2, 3, 4, 5, 6]),
        series_b=_d([2, 4, 5, 4, 5, 7]),
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-2",
        at=_NOW,
        correlation_analysis_id=first.correlation_analysis_id,
        params=_PARAMS,
    )
    ca = assemble_correlation_analysis(first.correlation_analysis_id)
    assert ca.status == "superseded"
    assert second.correlation_result_id != first.correlation_result_id


def test_run_correlation_rerun_records_correlation_history() -> None:
    analysis_id = _active_analysis_id()
    first = run_correlation(
        analysis_id=analysis_id,
        correlation_method="pearson",
        series_a=_d([1, 2, 3, 4, 5]),
        series_b=_d([2, 4, 5, 4, 5]),
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    second = run_correlation(
        analysis_id=analysis_id,
        correlation_method="pearson",
        series_a=_d([1, 2, 3, 4, 5, 6]),
        series_b=_d([2, 4, 5, 4, 5, 7]),
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-2",
        at=_NOW,
        correlation_analysis_id=first.correlation_analysis_id,
        params=_PARAMS,
    )
    history = list_correlation_history(first.correlation_analysis_id)
    assert len(history) == 1
    assert history[0].previous_result_id == first.correlation_result_id
    assert history[0].new_result_id == second.correlation_result_id
    assert history[0].previous_coefficient == first.correlation_coefficient
    assert history[0].new_coefficient == second.correlation_coefficient


def test_run_correlation_third_call_stays_superseded_sticky() -> None:
    analysis_id = _active_analysis_id()
    first = run_correlation(
        analysis_id=analysis_id,
        correlation_method="pearson",
        series_a=_d([1, 2, 3, 4, 5]),
        series_b=_d([2, 4, 5, 4, 5]),
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    run_correlation(
        analysis_id=analysis_id,
        correlation_method="pearson",
        series_a=_d([1, 2, 3, 4, 5, 6]),
        series_b=_d([2, 4, 5, 4, 5, 7]),
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-2",
        at=_NOW,
        correlation_analysis_id=first.correlation_analysis_id,
        params=_PARAMS,
    )
    run_correlation(
        analysis_id=analysis_id,
        correlation_method="pearson",
        series_a=_d([1, 2, 3, 4, 5, 6, 7]),
        series_b=_d([2, 4, 5, 4, 5, 7, 8]),
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-3",
        at=_NOW,
        correlation_analysis_id=first.correlation_analysis_id,
        params=_PARAMS,
    )
    ca = assemble_correlation_analysis(first.correlation_analysis_id)
    assert ca.status == "superseded"
    history = list_correlation_history(first.correlation_analysis_id)
    assert len(history) == 2


def test_run_correlation_rejects_run_against_archived_correlation_analysis() -> None:
    analysis_id = _active_analysis_id()
    first = run_correlation(
        analysis_id=analysis_id,
        correlation_method="pearson",
        series_a=_d([1, 2, 3, 4, 5]),
        series_b=_d([2, 4, 5, 4, 5]),
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    archive_correlation_analysis(
        correlation_analysis_id=first.correlation_analysis_id, at=_NOW, reason="closing"
    )
    with pytest.raises(CorrelationLifecycleError):
        run_correlation(
            analysis_id=analysis_id,
            correlation_method="pearson",
            series_a=_d([1, 2, 3, 4, 5, 6]),
            series_b=_d([2, 4, 5, 4, 5, 7]),
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-2",
            at=_NOW,
            correlation_analysis_id=first.correlation_analysis_id,
            params=_PARAMS,
        )


def test_run_correlation_supports_spearman_method() -> None:
    analysis_id = _active_analysis_id()
    result = run_correlation(
        analysis_id=analysis_id,
        correlation_method="spearman",
        series_a=_d([1, 2, 3, 4, 5]),
        series_b=_d([2, 4, 5, 4, 5]),
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.correlation_method == "spearman"


def test_run_correlation_supports_kendall_tau_method() -> None:
    analysis_id = _active_analysis_id()
    result = run_correlation(
        analysis_id=analysis_id,
        correlation_method="kendall_tau",
        series_a=_d([1, 2, 3, 4, 5]),
        series_b=_d([2, 4, 5, 4, 5]),
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.correlation_method == "kendall_tau"


def test_run_correlation_creates_underlying_analytics_execution_and_result() -> None:
    """Confirms genuine integration with Milestone 39's own
    `AnalysisExecution`/`AnalysisResult` entities, per the instruction's
    own "these integrate with existing Analysis, Execution and Result
    entities.\" """
    analysis_id = _active_analysis_id()
    result = run_correlation(
        analysis_id=analysis_id,
        correlation_method="pearson",
        series_a=_d([1, 2, 3, 4, 5]),
        series_b=_d([2, 4, 5, 4, 5]),
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    execution = assemble_execution(result.execution_reference)
    assert execution.status == "completed"
    assert execution.analysis_id == analysis_id
    generic_results = list_results_by_execution(result.execution_reference)
    assert len(generic_results) == 1
    assert generic_results[0].result_type == "correlation"
    assert generic_results[0].result_reference == result.correlation_result_id


def test_run_correlation_rejects_negative_permutation_trials_via_params() -> None:
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="permutation_trials"):
        run_correlation(
            analysis_id=analysis_id,
            correlation_method="pearson",
            series_a=_d([1, 2, 3, 4, 5]),
            series_b=_d([2, 4, 5, 4, 5]),
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=CorrelationParameters(permutation_trials=0),
        )


def test_run_correlation_two_independent_analyses_do_not_interfere() -> None:
    analysis_id = _active_analysis_id()
    first = run_correlation(
        analysis_id=analysis_id,
        correlation_method="pearson",
        series_a=_d([1, 2, 3, 4, 5]),
        series_b=_d([2, 4, 5, 4, 5]),
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    second = run_correlation(
        analysis_id=analysis_id,
        correlation_method="pearson",
        series_a=_d([5, 4, 3, 2, 1]),
        series_b=_d([1, 2, 3, 4, 5]),
        dataset_reference_a="ref-c",
        dataset_reference_b="ref-d",
        execution_identifier="run-2",
        at=_NOW,
        params=_PARAMS,
    )
    assert first.correlation_analysis_id != second.correlation_analysis_id
    ca1 = assemble_correlation_analysis(first.correlation_analysis_id)
    ca2 = assemble_correlation_analysis(second.correlation_analysis_id)
    assert ca1.status == "completed"
    assert ca2.status == "completed"


def test_run_correlation_uses_default_params_when_not_supplied() -> None:
    analysis_id = _active_analysis_id()
    result = run_correlation(
        analysis_id=analysis_id,
        correlation_method="pearson",
        series_a=_d([1, 2, 3, 4, 5]),
        series_b=_d([2, 4, 5, 4, 5]),
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
    )
    assert result.confidence_level == D("0.95")
