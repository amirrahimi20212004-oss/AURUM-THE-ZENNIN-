"""`run_lead_lag_analysis` -- the sole write operation this milestone's
own Repositories list names (`docs/60` §5.2, ADR-0044). Both the
creation-and-first-run entry point (mirrors `analytics.correlation
.run_correlation`/`analytics.cointegration.run_cointegration_analysis`'s
own "no separate create step" precedent) and the re-run/supersession
entry point. Integrates directly with Milestone 39's `Analysis`/
`AnalysisExecution`/`AnalysisResult` -- the instruction's own "these
integrate with existing Analysis, Execution and Result entities."

All input validation and every numerical computation happens *before*
any row is written -- a rejected request never creates a spurious
`AnalysisExecution`/`AnalysisResult` (ADR-0044 Context).
"""

from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal

from aurum_core.analytics import executions as analytics_executions
from aurum_core.analytics import monitoring as analytics_monitoring
from aurum_core.analytics import repository as analytics_repository
from aurum_core.analytics.lead_lag import events, repository
from aurum_core.analytics.lead_lag.lifecycle import LeadLagLifecycleError
from aurum_core.analytics.lead_lag.statistics import (
    LeadLagMethod,
    LeadLagParameters,
    bootstrap_confidence_interval,
    clean_paired_series,
    compute_cross_correlation_function,
    find_best_lag,
    is_constant_series,
    is_valid_lead_lag_method,
    permutation_p_value,
    shift_pair,
)
from aurum_core.common.identifiers import new_id


def run_lead_lag_analysis(
    *,
    analysis_id: str,
    lead_lag_method: LeadLagMethod,
    series_a: Sequence[Decimal | None],
    series_b: Sequence[Decimal | None],
    dataset_reference_a: str,
    dataset_reference_b: str,
    execution_identifier: str,
    at: datetime,
    lead_lag_analysis_id: str | None = None,
    params: LeadLagParameters | None = None,
) -> repository.LeadLagResult:
    """`docs/60` §5.2. If `lead_lag_analysis_id` is not supplied (or
    supplied but not yet registered), this is a first run: a new
    `LeadLagAnalysis` is created and driven `pending` -> `running` ->
    `completed` within this one call. If it is supplied and already
    exists, this is a re-run: a fresh `LeadLagResult` is computed,
    linked to the previous one via a new `LeadLagHistory` row
    (denormalizing both sides' own `best_lag`/`correlation_at_best_lag`),
    and -- only on the first such re-run -- the `LeadLagAnalysis`
    advances `completed` -> `superseded`."""
    if not is_valid_lead_lag_method(lead_lag_method):
        raise ValueError(
            "lead_lag_method must be one of cross_correlation/lag_sweep/"
            f"max_correlation_lag, got {lead_lag_method!r}"
        )
    resolved_params = params or LeadLagParameters()

    parent_analysis_row = analytics_repository.get_analysis_row(analysis_id)
    if parent_analysis_row is None:
        raise LookupError(f"no analysis {analysis_id!r}")
    parent_analysis = analytics_repository.assemble_analysis(analysis_id)

    cleaned_a, cleaned_b = clean_paired_series(series_a, series_b)
    if len(cleaned_a) < resolved_params.max_lag + 2:
        raise ValueError(
            "invalid lag range: max_lag="
            f"{resolved_params.max_lag} leaves fewer than 2 paired points even "
            f"at the most extreme lag, given {len(cleaned_a)} cleaned "
            "observations"
        )
    if is_constant_series(cleaned_a):
        raise ValueError(
            "series_a is a constant series: lead/lag analysis is undefined"
        )
    if is_constant_series(cleaned_b):
        raise ValueError(
            "series_b is a constant series: lead/lag analysis is undefined"
        )

    min_lag = 0 if lead_lag_method == "lag_sweep" else -resolved_params.max_lag
    ccf = compute_cross_correlation_function(
        cleaned_a, cleaned_b, min_lag=min_lag, max_lag=resolved_params.max_lag
    )
    best_lag, correlation_at_best_lag = find_best_lag(ccf)

    lag_series_a, lag_series_b = shift_pair(cleaned_a, cleaned_b, best_lag)
    sample_size = len(lag_series_a)
    p_value = permutation_p_value(
        lag_series_a,
        lag_series_b,
        observed_correlation=correlation_at_best_lag,
        params=resolved_params,
    )
    confidence_interval = bootstrap_confidence_interval(
        lag_series_a, lag_series_b, params=resolved_params
    )

    if best_lag >= 0:
        lead_asset, lag_asset = dataset_reference_a, dataset_reference_b
    else:
        lead_asset, lag_asset = dataset_reference_b, dataset_reference_a

    resolved_lead_lag_analysis_id = lead_lag_analysis_id or new_id()
    existing_row = (
        repository.get_lead_lag_analysis_row(resolved_lead_lag_analysis_id)
        if lead_lag_analysis_id is not None
        else None
    )
    is_rerun = existing_row is not None

    previous_result: repository.LeadLagResult | None = None
    if is_rerun:
        current_lead_lag_analysis = repository.assemble_lead_lag_analysis(
            resolved_lead_lag_analysis_id
        )
        if current_lead_lag_analysis.status == "archived":
            raise LeadLagLifecycleError(
                "run_lead_lag_analysis requires a non-archived lead-lag "
                f"analysis, got {current_lead_lag_analysis.status!r}"
            )
        previous_result = repository.get_latest_lead_lag_result(
            resolved_lead_lag_analysis_id
        )
    else:
        repository.insert_lead_lag_analysis(
            lead_lag_analysis_id=resolved_lead_lag_analysis_id,
            analysis_id=analysis_id,
            lead_lag_method=lead_lag_method,
            dataset_reference_a=dataset_reference_a,
            dataset_reference_b=dataset_reference_b,
            created_at=at,
        )
        events.record_event(
            lead_lag_analysis_id=resolved_lead_lag_analysis_id,
            kind="LEAD_LAG_ANALYSIS_CREATED",
            payload={
                "analysis_id": analysis_id,
                "lead_lag_method": lead_lag_method,
            },
            recorded_at=at,
        )

    events.record_event(
        lead_lag_analysis_id=resolved_lead_lag_analysis_id,
        kind="LEAD_LAG_RUN_STARTED",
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

    lead_lag_result_id = new_id()
    analytics_repository.insert_result(
        result_id=new_id(),
        execution_id=execution.execution_id,
        result_type="lead_lag",
        result_reference=lead_lag_result_id,
        created_at=at,
    )
    repository.insert_lead_lag_result(
        lead_lag_result_id=lead_lag_result_id,
        lead_lag_analysis_id=resolved_lead_lag_analysis_id,
        analysis_method=lead_lag_method,
        lead_asset=lead_asset,
        lag_asset=lag_asset,
        best_lag=best_lag,
        correlation_at_best_lag=correlation_at_best_lag,
        p_value=p_value,
        sample_size=sample_size,
        confidence_interval_lower=confidence_interval.lower,
        confidence_interval_upper=confidence_interval.upper,
        confidence_level=confidence_interval.confidence_level,
        analysis_version=parent_analysis.version,
        execution_reference=execution.execution_id,
        created_at=at,
    )
    events.record_event(
        lead_lag_analysis_id=resolved_lead_lag_analysis_id,
        kind="LEAD_LAG_RUN_COMPLETED",
        payload={"lead_lag_result_id": lead_lag_result_id},
        recorded_at=at,
    )

    if is_rerun and previous_result is not None:
        history_id = new_id()
        repository.insert_lead_lag_history(
            history_id=history_id,
            lead_lag_analysis_id=resolved_lead_lag_analysis_id,
            previous_result_id=previous_result.lead_lag_result_id,
            new_result_id=lead_lag_result_id,
            previous_best_lag=previous_result.best_lag,
            new_best_lag=best_lag,
            previous_correlation_at_best_lag=previous_result.correlation_at_best_lag,
            new_correlation_at_best_lag=correlation_at_best_lag,
            superseded_at=at,
        )
        events.record_event(
            lead_lag_analysis_id=resolved_lead_lag_analysis_id,
            kind="LEAD_LAG_SUPERSEDED",
            payload={
                "previous_result_id": previous_result.lead_lag_result_id,
                "new_result_id": lead_lag_result_id,
            },
            recorded_at=at,
        )

    return repository.assemble_lead_lag_result(lead_lag_result_id)
