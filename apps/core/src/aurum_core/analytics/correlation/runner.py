"""`run_correlation` -- the sole write operation this milestone's own
Repositories list names (`docs/58` §5.2, ADR-0042). Both the creation-
and-first-run entry point (mirrors `analytics.executions
.start_execution`'s own "no separate create step" precedent) and the
re-run/supersession entry point. Integrates directly with Milestone
39's `Analysis`/`AnalysisExecution`/`AnalysisResult` -- the instruction's
own "these integrate with existing Analysis, Execution and Result
entities."

All input validation and every numerical computation happens *before*
any row is written -- a rejected request never creates a spurious
`AnalysisExecution`/`AnalysisResult` (ADR-0042 Context).
"""

from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal

from aurum_core.analytics import executions as analytics_executions
from aurum_core.analytics import monitoring as analytics_monitoring
from aurum_core.analytics import repository as analytics_repository
from aurum_core.analytics.correlation import events, repository
from aurum_core.analytics.correlation.lifecycle import CorrelationLifecycleError
from aurum_core.analytics.correlation.statistics import (
    CorrelationMethod,
    CorrelationParameters,
    bootstrap_confidence_interval,
    clean_paired_series,
    compute_correlation,
    is_valid_correlation_method,
    permutation_p_value,
)
from aurum_core.common.identifiers import new_id


def run_correlation(
    *,
    analysis_id: str,
    correlation_method: CorrelationMethod,
    series_a: Sequence[Decimal | None],
    series_b: Sequence[Decimal | None],
    dataset_reference_a: str,
    dataset_reference_b: str,
    execution_identifier: str,
    at: datetime,
    correlation_analysis_id: str | None = None,
    params: CorrelationParameters | None = None,
) -> repository.CorrelationResult:
    """`docs/58` §5.2. If `correlation_analysis_id` is not supplied (or
    supplied but not yet registered), this is a first run: a new
    `CorrelationAnalysis` is created and driven `pending` -> `running`
    -> `completed` within this one call. If it is supplied and already
    exists, this is a re-run: a fresh `CorrelationResult` is computed,
    linked to the previous one via a new `CorrelationHistory` row, and
    -- only on the first such re-run -- the `CorrelationAnalysis`
    advances `completed` -> `superseded`."""
    if not is_valid_correlation_method(correlation_method):
        raise ValueError(
            f"correlation_method must be one of pearson/spearman/kendall_tau, "
            f"got {correlation_method!r}"
        )
    resolved_params = params or CorrelationParameters()

    parent_analysis_row = analytics_repository.get_analysis_row(analysis_id)
    if parent_analysis_row is None:
        raise LookupError(f"no analysis {analysis_id!r}")
    parent_analysis = analytics_repository.assemble_analysis(analysis_id)

    cleaned_a, cleaned_b = clean_paired_series(series_a, series_b)
    coefficient = compute_correlation(correlation_method, cleaned_a, cleaned_b)
    p_value = permutation_p_value(
        correlation_method,
        cleaned_a,
        cleaned_b,
        observed_coefficient=coefficient,
        params=resolved_params,
    )
    confidence_interval = bootstrap_confidence_interval(
        correlation_method, cleaned_a, cleaned_b, params=resolved_params
    )

    resolved_correlation_analysis_id = correlation_analysis_id or new_id()
    existing_row = (
        repository.get_correlation_analysis_row(resolved_correlation_analysis_id)
        if correlation_analysis_id is not None
        else None
    )
    is_rerun = existing_row is not None

    previous_result: repository.CorrelationResult | None = None
    if is_rerun:
        current_correlation_analysis = repository.assemble_correlation_analysis(
            resolved_correlation_analysis_id
        )
        if current_correlation_analysis.status == "archived":
            raise CorrelationLifecycleError(
                "run_correlation requires a non-archived correlation analysis, "
                f"got {current_correlation_analysis.status!r}"
            )
        previous_result = repository.get_latest_correlation_result(
            resolved_correlation_analysis_id
        )
    else:
        repository.insert_correlation_analysis(
            correlation_analysis_id=resolved_correlation_analysis_id,
            analysis_id=analysis_id,
            correlation_method=correlation_method,
            dataset_reference_a=dataset_reference_a,
            dataset_reference_b=dataset_reference_b,
            created_at=at,
        )
        events.record_event(
            correlation_analysis_id=resolved_correlation_analysis_id,
            kind="CORRELATION_ANALYSIS_CREATED",
            payload={
                "analysis_id": analysis_id,
                "correlation_method": correlation_method,
            },
            recorded_at=at,
        )

    events.record_event(
        correlation_analysis_id=resolved_correlation_analysis_id,
        kind="CORRELATION_RUN_STARTED",
        payload={},
        recorded_at=at,
    )

    execution = analytics_executions.start_execution(
        analysis_id=analysis_id,
        execution_identifier=execution_identifier,
        dataset_reference=f"{dataset_reference_a}|{dataset_reference_b}",
        started_at=at,
    )
    analytics_monitoring.complete_execution(execution_id=execution.execution_id, at=at)

    correlation_result_id = new_id()
    analytics_repository.insert_result(
        result_id=new_id(),
        execution_id=execution.execution_id,
        result_type="correlation",
        result_reference=correlation_result_id,
        created_at=at,
    )
    repository.insert_correlation_result(
        correlation_result_id=correlation_result_id,
        correlation_analysis_id=resolved_correlation_analysis_id,
        correlation_method=correlation_method,
        correlation_coefficient=coefficient,
        p_value=p_value,
        sample_size=len(cleaned_a),
        confidence_interval_lower=confidence_interval.lower,
        confidence_interval_upper=confidence_interval.upper,
        confidence_level=confidence_interval.confidence_level,
        analysis_version=parent_analysis.version,
        execution_reference=execution.execution_id,
        created_at=at,
    )
    events.record_event(
        correlation_analysis_id=resolved_correlation_analysis_id,
        kind="CORRELATION_RUN_COMPLETED",
        payload={"correlation_result_id": correlation_result_id},
        recorded_at=at,
    )

    if is_rerun and previous_result is not None:
        history_id = new_id()
        repository.insert_correlation_history(
            history_id=history_id,
            correlation_analysis_id=resolved_correlation_analysis_id,
            previous_result_id=previous_result.correlation_result_id,
            new_result_id=correlation_result_id,
            previous_coefficient=previous_result.correlation_coefficient,
            new_coefficient=coefficient,
            superseded_at=at,
        )
        events.record_event(
            correlation_analysis_id=resolved_correlation_analysis_id,
            kind="CORRELATION_SUPERSEDED",
            payload={
                "previous_result_id": previous_result.correlation_result_id,
                "new_result_id": correlation_result_id,
            },
            recorded_at=at,
        )

    return repository.assemble_correlation_result(correlation_result_id)
