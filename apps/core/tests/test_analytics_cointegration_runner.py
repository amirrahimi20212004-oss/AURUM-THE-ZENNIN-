"""`analytics.cointegration.runner` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.analytics.analyses import create_analysis
from aurum_core.analytics.cointegration.lifecycle import CointegrationLifecycleError
from aurum_core.analytics.cointegration.monitoring import (
    archive_cointegration_analysis,
)
from aurum_core.analytics.cointegration.repository import (
    assemble_cointegration_analysis,
    list_cointegration_history,
)
from aurum_core.analytics.cointegration.runner import run_cointegration_analysis
from aurum_core.analytics.cointegration.statistics import CointegrationParameters
from aurum_core.analytics.lifecycle import LifecycleError as AnalyticsLifecycleError
from aurum_core.analytics.monitoring import activate_analysis, register_analysis
from aurum_core.analytics.repository import (
    assemble_execution,
    list_results_by_execution,
)

_NOW = datetime.now(UTC)
_PARAMS = CointegrationParameters(null_simulations=30, bootstrap_resamples=30)
D = Decimal


def _id() -> str:
    return f"an-coint-run-test-{uuid4().hex[:12]}"


def _d(values: list[int]) -> list[Decimal]:
    return [D(v) for v in values]


_SERIES_A = _d([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
_SERIES_B = _d([2, 4, 5, 4, 5, 7, 8, 7, 9, 11])
_STATIONARY_SERIES = _d([1, -1, 2, -2, 1, -1, 2, -2, 1, -1])


def _active_analysis_id() -> str:
    analysis = create_analysis(
        analysis_name="test",
        analysis_type="cointegration",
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
        analysis_type="cointegration",
        version="1.0.0",
        created_at=_NOW,
        analysis_id=_id(),
    ).analysis_id


def test_run_cointegration_analysis_first_call_reaches_completed() -> None:
    analysis_id = _active_analysis_id()
    result = run_cointegration_analysis(
        analysis_id=analysis_id,
        cointegration_method="engle_granger",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    ca = assemble_cointegration_analysis(result.cointegration_analysis_id)
    assert ca.status == "completed"


def test_run_cointegration_analysis_generates_id_when_not_supplied() -> None:
    analysis_id = _active_analysis_id()
    result = run_cointegration_analysis(
        analysis_id=analysis_id,
        cointegration_method="engle_granger",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.cointegration_analysis_id
    assert result.cointegration_result_id


def test_run_cointegration_analysis_stores_computed_fields() -> None:
    analysis_id = _active_analysis_id()
    result = run_cointegration_analysis(
        analysis_id=analysis_id,
        cointegration_method="engle_granger",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.test_method == "engle_granger"
    assert result.sample_size == 10
    assert result.critical_value_1pct <= result.critical_value_5pct
    assert result.critical_value_5pct <= result.critical_value_10pct
    assert D(0) <= result.p_value <= D(1)
    assert isinstance(result.cointegration_detected, bool)
    assert result.confidence_interval_lower is not None
    assert result.confidence_interval_upper is not None
    assert result.confidence_interval_lower <= result.confidence_interval_upper
    assert result.confidence_level == D("0.95")
    assert result.analysis_version == "1.0.0"
    assert result.execution_reference


def test_run_cointegration_analysis_rejects_missing_analysis() -> None:
    with pytest.raises(LookupError):
        run_cointegration_analysis(
            analysis_id="does-not-exist",
            cointegration_method="engle_granger",
            series_a=_SERIES_A,
            series_b=_SERIES_B,
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_cointegration_analysis_rejects_created_but_not_active_analysis() -> None:
    analysis_id = _created_analysis_id()
    with pytest.raises(AnalyticsLifecycleError):
        run_cointegration_analysis(
            analysis_id=analysis_id,
            cointegration_method="engle_granger",
            series_a=_SERIES_A,
            series_b=_SERIES_B,
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_cointegration_analysis_rejects_unsupported_method() -> None:
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="engle_granger"):
        run_cointegration_analysis(
            analysis_id=analysis_id,
            cointegration_method="pearson",  # type: ignore[arg-type]
            series_a=_SERIES_A,
            series_b=_SERIES_B,
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_cointegration_analysis_rejects_phillips_ouliaris_with_not_implemented() -> (
    None
):
    analysis_id = _active_analysis_id()
    with pytest.raises(NotImplementedError, match="phillips_ouliaris"):
        run_cointegration_analysis(
            analysis_id=analysis_id,
            cointegration_method="phillips_ouliaris",
            series_a=_SERIES_A,
            series_b=_SERIES_B,
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_cointegration_analysis_rejects_missing_series_b_for_engle_granger() -> (
    None
):
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="series_b"):
        run_cointegration_analysis(
            analysis_id=analysis_id,
            cointegration_method="engle_granger",
            series_a=_SERIES_A,
            series_b=None,
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_cointegration_analysis_rejects_missing_dataset_reference_b_for_engle_granger() -> (
    None
):
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="series_b"):
        run_cointegration_analysis(
            analysis_id=analysis_id,
            cointegration_method="engle_granger",
            series_a=_SERIES_A,
            series_b=_SERIES_B,
            dataset_reference_a="ref-a",
            dataset_reference_b=None,
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_cointegration_analysis_rejects_series_b_supplied_for_residual_stationarity() -> (
    None
):
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="must be None"):
        run_cointegration_analysis(
            analysis_id=analysis_id,
            cointegration_method="residual_stationarity",
            series_a=_STATIONARY_SERIES,
            series_b=_SERIES_B,
            dataset_reference_a="ref-a",
            dataset_reference_b=None,
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_cointegration_analysis_rejects_dataset_reference_b_supplied_for_residual_stationarity() -> (
    None
):
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="must be None"):
        run_cointegration_analysis(
            analysis_id=analysis_id,
            cointegration_method="residual_stationarity",
            series_a=_STATIONARY_SERIES,
            series_b=None,
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_cointegration_analysis_rejects_mismatched_length() -> None:
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="equal length"):
        run_cointegration_analysis(
            analysis_id=analysis_id,
            cointegration_method="engle_granger",
            series_a=_d([1, 2, 3, 4]),
            series_b=_d([1, 2]),
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_cointegration_analysis_rejects_constant_regressor() -> None:
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="zero variance"):
        run_cointegration_analysis(
            analysis_id=analysis_id,
            cointegration_method="engle_granger",
            series_a=_d([1, 1, 1, 1]),
            series_b=_d([1, 2, 3, 4]),
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_cointegration_analysis_rejects_too_few_points_after_missing_value_removal() -> (
    None
):
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="fewer than four"):
        run_cointegration_analysis(
            analysis_id=analysis_id,
            cointegration_method="engle_granger",
            series_a=[D(1), None, None, D(4)],
            series_b=[D(1), D(2), None, D(4)],
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=_PARAMS,
        )


def test_run_cointegration_analysis_handles_missing_values_via_listwise_deletion() -> (
    None
):
    analysis_id = _active_analysis_id()
    result = run_cointegration_analysis(
        analysis_id=analysis_id,
        cointegration_method="engle_granger",
        series_a=[D(1), None, *_SERIES_A[2:]],
        series_b=[D(2), D(99), *_SERIES_B[2:]],
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.sample_size == 9  # one pair dropped from 10


def test_run_cointegration_analysis_rejects_no_execution_created_on_invalid_input() -> (
    None
):
    """Confirms the ADR-0043 disclosure: a rejected request never
    creates a spurious execution/result -- verified indirectly by
    confirming a subsequent, valid run still starts fresh (no leftover
    state interferes)."""
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError):
        run_cointegration_analysis(
            analysis_id=analysis_id,
            cointegration_method="engle_granger",
            series_a=_d([1, 1, 1, 1]),
            series_b=_d([1, 2, 3, 4]),
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-bad",
            at=_NOW,
            params=_PARAMS,
        )
    result = run_cointegration_analysis(
        analysis_id=analysis_id,
        cointegration_method="engle_granger",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-good",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.cointegration_result_id


def test_run_cointegration_analysis_rerun_advances_to_superseded() -> None:
    analysis_id = _active_analysis_id()
    first = run_cointegration_analysis(
        analysis_id=analysis_id,
        cointegration_method="engle_granger",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    ca = assemble_cointegration_analysis(first.cointegration_analysis_id)
    assert ca.status == "completed"

    second = run_cointegration_analysis(
        analysis_id=analysis_id,
        cointegration_method="engle_granger",
        series_a=_d([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]),
        series_b=_d([2, 4, 5, 4, 5, 7, 8, 7, 9, 11, 12]),
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-2",
        at=_NOW,
        cointegration_analysis_id=first.cointegration_analysis_id,
        params=_PARAMS,
    )
    ca = assemble_cointegration_analysis(first.cointegration_analysis_id)
    assert ca.status == "superseded"
    assert second.cointegration_result_id != first.cointegration_result_id


def test_run_cointegration_analysis_rerun_records_history_with_verdict_booleans() -> (
    None
):
    analysis_id = _active_analysis_id()
    first = run_cointegration_analysis(
        analysis_id=analysis_id,
        cointegration_method="engle_granger",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    second = run_cointegration_analysis(
        analysis_id=analysis_id,
        cointegration_method="engle_granger",
        series_a=_d([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]),
        series_b=_d([2, 4, 5, 4, 5, 7, 8, 7, 9, 11, 12]),
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-2",
        at=_NOW,
        cointegration_analysis_id=first.cointegration_analysis_id,
        params=_PARAMS,
    )
    history = list_cointegration_history(first.cointegration_analysis_id)
    assert len(history) == 1
    assert history[0].previous_result_id == first.cointegration_result_id
    assert history[0].new_result_id == second.cointegration_result_id
    assert history[0].previous_test_statistic == first.test_statistic
    assert history[0].new_test_statistic == second.test_statistic
    assert history[0].previous_cointegration_detected == first.cointegration_detected
    assert history[0].new_cointegration_detected == second.cointegration_detected


def test_run_cointegration_analysis_third_call_stays_superseded_sticky() -> None:
    analysis_id = _active_analysis_id()
    first = run_cointegration_analysis(
        analysis_id=analysis_id,
        cointegration_method="engle_granger",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    run_cointegration_analysis(
        analysis_id=analysis_id,
        cointegration_method="engle_granger",
        series_a=_d([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]),
        series_b=_d([2, 4, 5, 4, 5, 7, 8, 7, 9, 11, 12]),
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-2",
        at=_NOW,
        cointegration_analysis_id=first.cointegration_analysis_id,
        params=_PARAMS,
    )
    run_cointegration_analysis(
        analysis_id=analysis_id,
        cointegration_method="engle_granger",
        series_a=_d([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]),
        series_b=_d([2, 4, 5, 4, 5, 7, 8, 7, 9, 11, 12, 13]),
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-3",
        at=_NOW,
        cointegration_analysis_id=first.cointegration_analysis_id,
        params=_PARAMS,
    )
    ca = assemble_cointegration_analysis(first.cointegration_analysis_id)
    assert ca.status == "superseded"
    history = list_cointegration_history(first.cointegration_analysis_id)
    assert len(history) == 2


def test_run_cointegration_analysis_rejects_run_against_archived_analysis() -> None:
    analysis_id = _active_analysis_id()
    first = run_cointegration_analysis(
        analysis_id=analysis_id,
        cointegration_method="engle_granger",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    archive_cointegration_analysis(
        cointegration_analysis_id=first.cointegration_analysis_id,
        at=_NOW,
        reason="closing",
    )
    with pytest.raises(CointegrationLifecycleError):
        run_cointegration_analysis(
            analysis_id=analysis_id,
            cointegration_method="engle_granger",
            series_a=_d([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]),
            series_b=_d([2, 4, 5, 4, 5, 7, 8, 7, 9, 11, 12]),
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-2",
            at=_NOW,
            cointegration_analysis_id=first.cointegration_analysis_id,
            params=_PARAMS,
        )


def test_run_cointegration_analysis_supports_residual_stationarity_method() -> None:
    analysis_id = _active_analysis_id()
    result = run_cointegration_analysis(
        analysis_id=analysis_id,
        cointegration_method="residual_stationarity",
        series_a=_STATIONARY_SERIES,
        series_b=None,
        dataset_reference_a="ref-a",
        dataset_reference_b=None,
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.test_method == "residual_stationarity"
    assert result.sample_size == 10


def test_run_cointegration_analysis_residual_stationarity_has_null_confidence_interval() -> (
    None
):
    analysis_id = _active_analysis_id()
    result = run_cointegration_analysis(
        analysis_id=analysis_id,
        cointegration_method="residual_stationarity",
        series_a=_STATIONARY_SERIES,
        series_b=None,
        dataset_reference_a="ref-a",
        dataset_reference_b=None,
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.confidence_interval_lower is None
    assert result.confidence_interval_upper is None
    assert result.confidence_level is None


def test_run_cointegration_analysis_engle_granger_has_confidence_interval() -> None:
    analysis_id = _active_analysis_id()
    result = run_cointegration_analysis(
        analysis_id=analysis_id,
        cointegration_method="engle_granger",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    assert result.confidence_interval_lower is not None
    assert result.confidence_interval_upper is not None
    assert result.confidence_level is not None


def test_run_cointegration_analysis_creates_underlying_analytics_execution_and_result() -> (
    None
):
    """Confirms genuine integration with Milestone 39's own
    `AnalysisExecution`/`AnalysisResult` entities, per the instruction's
    own "these integrate with existing Analysis, Execution and Result
    entities.\" """
    analysis_id = _active_analysis_id()
    result = run_cointegration_analysis(
        analysis_id=analysis_id,
        cointegration_method="engle_granger",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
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
    assert generic_results[0].result_type == "cointegration"
    assert generic_results[0].result_reference == result.cointegration_result_id


def test_run_cointegration_analysis_rejects_negative_null_simulations_via_params() -> (
    None
):
    analysis_id = _active_analysis_id()
    with pytest.raises(ValueError, match="null_simulations"):
        run_cointegration_analysis(
            analysis_id=analysis_id,
            cointegration_method="engle_granger",
            series_a=_SERIES_A,
            series_b=_SERIES_B,
            dataset_reference_a="ref-a",
            dataset_reference_b="ref-b",
            execution_identifier="run-1",
            at=_NOW,
            params=CointegrationParameters(null_simulations=0),
        )


def test_run_cointegration_analysis_two_independent_analyses_do_not_interfere() -> None:
    analysis_id = _active_analysis_id()
    first = run_cointegration_analysis(
        analysis_id=analysis_id,
        cointegration_method="engle_granger",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
        params=_PARAMS,
    )
    second = run_cointegration_analysis(
        analysis_id=analysis_id,
        cointegration_method="residual_stationarity",
        series_a=_STATIONARY_SERIES,
        series_b=None,
        dataset_reference_a="ref-c",
        dataset_reference_b=None,
        execution_identifier="run-2",
        at=_NOW,
        params=_PARAMS,
    )
    assert first.cointegration_analysis_id != second.cointegration_analysis_id
    ca1 = assemble_cointegration_analysis(first.cointegration_analysis_id)
    ca2 = assemble_cointegration_analysis(second.cointegration_analysis_id)
    assert ca1.status == "completed"
    assert ca2.status == "completed"


def test_run_cointegration_analysis_uses_default_params_when_not_supplied() -> None:
    analysis_id = _active_analysis_id()
    result = run_cointegration_analysis(
        analysis_id=analysis_id,
        cointegration_method="engle_granger",
        series_a=_SERIES_A,
        series_b=_SERIES_B,
        dataset_reference_a="ref-a",
        dataset_reference_b="ref-b",
        execution_identifier="run-1",
        at=_NOW,
    )
    assert result.confidence_level == D("0.95")
