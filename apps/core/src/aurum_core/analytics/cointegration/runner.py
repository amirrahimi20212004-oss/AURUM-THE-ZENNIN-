"""`run_cointegration_analysis` -- the sole write operation this
milestone's own Repositories list names (`docs/59` §5.2, ADR-0043). Both
the creation-and-first-run entry point (mirrors `analytics.correlation
.run_correlation`'s own "no separate create step" precedent) and the
re-run/supersession entry point. Integrates directly with Milestone 39's
`Analysis`/`AnalysisExecution`/`AnalysisResult` -- the instruction's own
"these integrate with existing Analysis, Execution and Result entities."

All input validation and every numerical computation happens *before*
any row is written -- a rejected request never creates a spurious
`AnalysisExecution`/`AnalysisResult` (ADR-0043 Context).
"""

from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal

from aurum_core.analytics import executions as analytics_executions
from aurum_core.analytics import monitoring as analytics_monitoring
from aurum_core.analytics import repository as analytics_repository
from aurum_core.analytics.cointegration import events, repository
from aurum_core.analytics.cointegration.lifecycle import CointegrationLifecycleError
from aurum_core.analytics.cointegration.statistics import (
    CointegrationMethod,
    CointegrationParameters,
    bootstrap_coefficient_confidence_interval,
    clean_paired_series,
    clean_single_series,
    critical_values_from_null,
    dickey_fuller_statistic,
    is_valid_cointegration_method,
    ols_regression,
    p_value_from_null,
    simulate_null_distribution,
)
from aurum_core.common.identifiers import new_id


def run_cointegration_analysis(
    *,
    analysis_id: str,
    cointegration_method: CointegrationMethod,
    series_a: Sequence[Decimal | None],
    series_b: Sequence[Decimal | None] | None,
    dataset_reference_a: str,
    dataset_reference_b: str | None,
    execution_identifier: str,
    at: datetime,
    cointegration_analysis_id: str | None = None,
    params: CointegrationParameters | None = None,
) -> repository.CointegrationResult:
    """`docs/59` §5.2. If `cointegration_analysis_id` is not supplied (or
    supplied but not yet registered), this is a first run: a new
    `CointegrationAnalysis` is created and driven `pending` -> `running`
    -> `completed` within this one call. If it is supplied and already
    exists, this is a re-run: a fresh `CointegrationResult` is computed,
    linked to the previous one via a new `CointegrationHistory` row
    (denormalizing both sides' own `cointegration_detected` boolean),
    and -- only on the first such re-run -- the `CointegrationAnalysis`
    advances `completed` -> `superseded`."""
    if not is_valid_cointegration_method(cointegration_method):
        raise ValueError(
            "cointegration_method must be one of engle_granger/"
            f"residual_stationarity/phillips_ouliaris, got {cointegration_method!r}"
        )
    if cointegration_method == "phillips_ouliaris":
        raise NotImplementedError(
            "phillips_ouliaris is framework-ready (a named CointegrationMethod "
            "and a PhillipsOuliarisTest Protocol exist) but has zero concrete "
            "implementation this milestone -- see docs/59 Scope and ADR-0043 "
            "Context"
        )
    if cointegration_method == "engle_granger":
        if series_b is None or dataset_reference_b is None:
            raise ValueError(
                "series_b and dataset_reference_b are required for "
                "cointegration_method='engle_granger'"
            )
    else:
        if series_b is not None or dataset_reference_b is not None:
            raise ValueError(
                "series_b and dataset_reference_b must be None for "
                f"cointegration_method={cointegration_method!r}"
            )

    resolved_params = params or CointegrationParameters()

    parent_analysis_row = analytics_repository.get_analysis_row(analysis_id)
    if parent_analysis_row is None:
        raise LookupError(f"no analysis {analysis_id!r}")
    parent_analysis = analytics_repository.assemble_analysis(analysis_id)

    confidence_interval = None
    if cointegration_method == "engle_granger":
        assert series_b is not None  # narrowed above
        cleaned_a, cleaned_b = clean_paired_series(series_a, series_b)
        ols = ols_regression(cleaned_a, cleaned_b)
        test_statistic = dickey_fuller_statistic(ols.residuals)
        sample_size = len(cleaned_a)
        confidence_interval = bootstrap_coefficient_confidence_interval(
            cleaned_a, cleaned_b, params=resolved_params
        )
    else:
        cleaned_series = clean_single_series(series_a)
        test_statistic = dickey_fuller_statistic(cleaned_series)
        sample_size = len(cleaned_series)

    simulated_null = simulate_null_distribution(
        cointegration_method, sample_size, params=resolved_params
    )
    critical_value_1pct, critical_value_5pct, critical_value_10pct = (
        critical_values_from_null(simulated_null)
    )
    p_value = p_value_from_null(simulated_null, test_statistic)
    cointegration_detected = p_value < resolved_params.significance_level

    resolved_cointegration_analysis_id = cointegration_analysis_id or new_id()
    existing_row = (
        repository.get_cointegration_analysis_row(resolved_cointegration_analysis_id)
        if cointegration_analysis_id is not None
        else None
    )
    is_rerun = existing_row is not None

    previous_result: repository.CointegrationResult | None = None
    if is_rerun:
        current_cointegration_analysis = repository.assemble_cointegration_analysis(
            resolved_cointegration_analysis_id
        )
        if current_cointegration_analysis.status == "archived":
            raise CointegrationLifecycleError(
                "run_cointegration_analysis requires a non-archived "
                f"cointegration analysis, got {current_cointegration_analysis.status!r}"
            )
        previous_result = repository.get_latest_cointegration_result(
            resolved_cointegration_analysis_id
        )
    else:
        repository.insert_cointegration_analysis(
            cointegration_analysis_id=resolved_cointegration_analysis_id,
            analysis_id=analysis_id,
            cointegration_method=cointegration_method,
            dataset_reference_a=dataset_reference_a,
            dataset_reference_b=dataset_reference_b,
            created_at=at,
        )
        events.record_event(
            cointegration_analysis_id=resolved_cointegration_analysis_id,
            kind="COINTEGRATION_ANALYSIS_CREATED",
            payload={
                "analysis_id": analysis_id,
                "cointegration_method": cointegration_method,
            },
            recorded_at=at,
        )

    events.record_event(
        cointegration_analysis_id=resolved_cointegration_analysis_id,
        kind="COINTEGRATION_RUN_STARTED",
        payload={},
        recorded_at=at,
    )

    execution = analytics_executions.start_execution(
        analysis_id=analysis_id,
        execution_identifier=execution_identifier,
        dataset_reference=f"{dataset_reference_a}|{dataset_reference_b or ''}",
        started_at=at,
    )
    analytics_monitoring.complete_execution(execution_id=execution.execution_id, at=at)

    cointegration_result_id = new_id()
    analytics_repository.insert_result(
        result_id=new_id(),
        execution_id=execution.execution_id,
        result_type="cointegration",
        result_reference=cointegration_result_id,
        created_at=at,
    )
    repository.insert_cointegration_result(
        cointegration_result_id=cointegration_result_id,
        cointegration_analysis_id=resolved_cointegration_analysis_id,
        test_method=cointegration_method,
        test_statistic=test_statistic,
        p_value=p_value,
        critical_value_1pct=critical_value_1pct,
        critical_value_5pct=critical_value_5pct,
        critical_value_10pct=critical_value_10pct,
        cointegration_detected=cointegration_detected,
        confidence_interval_lower=(
            confidence_interval.lower if confidence_interval is not None else None
        ),
        confidence_interval_upper=(
            confidence_interval.upper if confidence_interval is not None else None
        ),
        confidence_level=(
            confidence_interval.confidence_level
            if confidence_interval is not None
            else None
        ),
        sample_size=sample_size,
        analysis_version=parent_analysis.version,
        execution_reference=execution.execution_id,
        created_at=at,
    )
    events.record_event(
        cointegration_analysis_id=resolved_cointegration_analysis_id,
        kind="COINTEGRATION_RUN_COMPLETED",
        payload={"cointegration_result_id": cointegration_result_id},
        recorded_at=at,
    )

    if is_rerun and previous_result is not None:
        history_id = new_id()
        repository.insert_cointegration_history(
            history_id=history_id,
            cointegration_analysis_id=resolved_cointegration_analysis_id,
            previous_result_id=previous_result.cointegration_result_id,
            new_result_id=cointegration_result_id,
            previous_test_statistic=previous_result.test_statistic,
            new_test_statistic=test_statistic,
            previous_cointegration_detected=previous_result.cointegration_detected,
            new_cointegration_detected=cointegration_detected,
            superseded_at=at,
        )
        events.record_event(
            cointegration_analysis_id=resolved_cointegration_analysis_id,
            kind="COINTEGRATION_SUPERSEDED",
            payload={
                "previous_result_id": previous_result.cointegration_result_id,
                "new_result_id": cointegration_result_id,
            },
            recorded_at=at,
        )

    return repository.assemble_cointegration_result(cointegration_result_id)
