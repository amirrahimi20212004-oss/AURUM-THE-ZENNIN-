"""`run_regime_analysis` -- the sole write operation this milestone's
own Repositories list names (`docs/61` §5.2, ADR-0045). Both the
creation-and-first-run entry point (mirrors `analytics.correlation
.run_correlation`/`analytics.cointegration.run_cointegration_analysis`/
`analytics.lead_lag.run_lead_lag_analysis`'s own "no separate create
step" precedent) and the re-run/supersession entry point. Integrates
directly with Milestone 39's `Analysis`/`AnalysisExecution`/
`AnalysisResult` -- the instruction's own "these integrate with
existing Analysis, Execution and Result entities."

All input validation and every numerical computation happens *before*
any row is written -- a rejected request never creates a spurious
`AnalysisExecution`/`AnalysisResult` (ADR-0045 Context).
"""

from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal

from aurum_core.analytics import executions as analytics_executions
from aurum_core.analytics import monitoring as analytics_monitoring
from aurum_core.analytics import repository as analytics_repository
from aurum_core.analytics.regime import events, repository
from aurum_core.analytics.regime.lifecycle import RegimeLifecycleError
from aurum_core.analytics.regime.statistics import (
    RegimeMethod,
    RegimeParameters,
    classify,
    clean_series,
    is_constant_series,
    is_valid_regime_method,
)
from aurum_core.common.identifiers import new_id


def run_regime_analysis(
    *,
    analysis_id: str,
    regime_method: RegimeMethod,
    series: Sequence[Decimal | None],
    dataset_reference: str,
    execution_identifier: str,
    at: datetime,
    regime_analysis_id: str | None = None,
    params: RegimeParameters | None = None,
) -> repository.RegimeResult:
    """`docs/61` §5.2. If `regime_analysis_id` is not supplied (or
    supplied but not yet registered), this is a first run: a new
    `RegimeAnalysis` is created and driven `pending` -> `running` ->
    `completed` within this one call. If it is supplied and already
    exists, this is a re-run: a fresh `RegimeResult` is computed,
    linked to the previous one via a new `RegimeHistory` row
    (denormalizing both sides' own `regime_classification`/
    `confidence`), and -- only on the first such re-run -- the
    `RegimeAnalysis` advances `completed` -> `superseded`.
    `transition_detected`/`transition_strength` are derived by
    comparing this run's classification/confidence against the
    previous run's own (`False`/`0` on a first run)."""
    if not is_valid_regime_method(regime_method):
        raise ValueError(
            "regime_method must be one of volatility_regime_detection/"
            "trend_regime_detection/momentum_regime_detection/"
            f"market_state_classification/regime_transition_detection, got "
            f"{regime_method!r}"
        )
    resolved_params = params or RegimeParameters()

    parent_analysis_row = analytics_repository.get_analysis_row(analysis_id)
    if parent_analysis_row is None:
        raise LookupError(f"no analysis {analysis_id!r}")
    parent_analysis = analytics_repository.assemble_analysis(analysis_id)

    cleaned = clean_series(series)
    if len(cleaned) < resolved_params.min_observations:
        raise ValueError(
            "insufficient observations: min_observations="
            f"{resolved_params.min_observations} requires at least that many "
            f"cleaned observations, got {len(cleaned)}"
        )
    if is_constant_series(cleaned):
        raise ValueError("series is a constant series: regime detection is undefined")

    classification_result = classify(regime_method, cleaned, params=resolved_params)
    sample_size = len(cleaned)

    resolved_regime_analysis_id = regime_analysis_id or new_id()
    existing_row = (
        repository.get_regime_analysis_row(resolved_regime_analysis_id)
        if regime_analysis_id is not None
        else None
    )
    is_rerun = existing_row is not None

    previous_result: repository.RegimeResult | None = None
    if is_rerun:
        current_regime_analysis = repository.assemble_regime_analysis(
            resolved_regime_analysis_id
        )
        if current_regime_analysis.status == "archived":
            raise RegimeLifecycleError(
                "run_regime_analysis requires a non-archived regime analysis, "
                f"got {current_regime_analysis.status!r}"
            )
        previous_result = repository.get_latest_regime_result(
            resolved_regime_analysis_id
        )
    else:
        repository.insert_regime_analysis(
            regime_analysis_id=resolved_regime_analysis_id,
            analysis_id=analysis_id,
            regime_method=regime_method,
            dataset_reference=dataset_reference,
            created_at=at,
        )
        events.record_event(
            regime_analysis_id=resolved_regime_analysis_id,
            kind="REGIME_ANALYSIS_CREATED",
            payload={"analysis_id": analysis_id, "regime_method": regime_method},
            recorded_at=at,
        )

    events.record_event(
        regime_analysis_id=resolved_regime_analysis_id,
        kind="REGIME_RUN_STARTED",
        payload={},
        recorded_at=at,
    )

    execution = analytics_executions.start_execution(
        analysis_id=analysis_id,
        execution_identifier=execution_identifier,
        dataset_reference=dataset_reference,
        started_at=at,
    )
    analytics_monitoring.complete_execution(execution_id=execution.execution_id, at=at)

    if previous_result is not None:
        transition_detected = (
            classification_result.regime_classification
            != previous_result.regime_classification
        )
        transition_strength = abs(
            classification_result.confidence - previous_result.confidence
        )
    else:
        transition_detected = False
        transition_strength = Decimal(0)

    regime_result_id = new_id()
    analytics_repository.insert_result(
        result_id=new_id(),
        execution_id=execution.execution_id,
        result_type="regime",
        result_reference=regime_result_id,
        created_at=at,
    )
    repository.insert_regime_result(
        regime_result_id=regime_result_id,
        regime_analysis_id=resolved_regime_analysis_id,
        analysis_method=regime_method,
        regime_classification=classification_result.regime_classification,
        confidence=classification_result.confidence,
        transition_detected=transition_detected,
        transition_strength=transition_strength,
        sample_size=sample_size,
        analysis_version=parent_analysis.version,
        execution_reference=execution.execution_id,
        created_at=at,
    )
    events.record_event(
        regime_analysis_id=resolved_regime_analysis_id,
        kind="REGIME_RUN_COMPLETED",
        payload={"regime_result_id": regime_result_id},
        recorded_at=at,
    )

    if is_rerun and previous_result is not None:
        history_id = new_id()
        repository.insert_regime_history(
            history_id=history_id,
            regime_analysis_id=resolved_regime_analysis_id,
            previous_result_id=previous_result.regime_result_id,
            new_result_id=regime_result_id,
            previous_regime_classification=previous_result.regime_classification,
            new_regime_classification=classification_result.regime_classification,
            previous_confidence=previous_result.confidence,
            new_confidence=classification_result.confidence,
            superseded_at=at,
        )
        events.record_event(
            regime_analysis_id=resolved_regime_analysis_id,
            kind="REGIME_SUPERSEDED",
            payload={
                "previous_result_id": previous_result.regime_result_id,
                "new_result_id": regime_result_id,
            },
            recorded_at=at,
        )

    return repository.assemble_regime_result(regime_result_id)
