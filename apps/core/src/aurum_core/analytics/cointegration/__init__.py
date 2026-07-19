"""analytics.cointegration -- the Cointegration Analysis Engine
(Milestone 41, ADR-0043). **Extends** the existing `analytics`
schema/role (Milestone 39/40) -- no new bounded context. See the
top-level `aurum_core.analytics` README for full status.

**This subpackage implements a real, deterministic Engle-Granger
two-step test and a real, deterministic standalone Residual Stationarity
Assessment**, both sharing one Dickey-Fuller statistic helper, plus a
named `PhillipsOuliarisTest` Protocol with zero concrete implementation.
It computes no trading strategy, no mean-reversion trading signal, no
signal generation, no portfolio optimisation, no AI/ML, no order
execution, and no market prediction.

Deliberately separate from `relationship_discovery` (Milestone 27),
whose own `CointegrationTest`/`HalfLifeEstimator` Protocols remain
unfulfilled, and independently reimplemented from `analytics.correlation`
(Milestone 40) despite sharing a schema -- see ADR-0043 Context.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.analytics.cointegration.events import (
    CointegrationAnalysisArchived,
    CointegrationAnalysisCreated,
    CointegrationRunCompleted,
    CointegrationRunStarted,
    CointegrationSuperseded,
)
from aurum_core.analytics.cointegration.lifecycle import (
    ALL_COINTEGRATION_ANALYSIS_STATUSES,
    ALL_COINTEGRATION_EVENT_KINDS,
    CointegrationAnalysisStatus,
    CointegrationEventKind,
    CointegrationLifecycleError,
    is_valid_cointegration_analysis_status,
)
from aurum_core.analytics.cointegration.monitoring import (
    CointegrationPersistence,
    archive_cointegration_analysis,
    compute_cointegration_persistence,
    compute_cointegration_stability,
    compute_result_evolution,
)
from aurum_core.analytics.cointegration.repository import (
    CointegrationAnalysis,
    CointegrationHistory,
    CointegrationResult,
    DuplicateCointegrationAnalysisError,
    DuplicateCointegrationHistoryError,
    DuplicateCointegrationResultError,
    assemble_cointegration_analysis,
    assemble_cointegration_history,
    assemble_cointegration_result,
    get_cointegration_analysis_row,
    get_cointegration_history_row,
    get_cointegration_result_row,
    get_latest_cointegration_result,
    list_cointegration_analyses_by_dataset,
    list_cointegration_analyses_by_method,
    list_cointegration_history,
    list_historical_cointegration_results,
    list_strongest_cointegration_relationships,
)
from aurum_core.analytics.cointegration.runner import run_cointegration_analysis
from aurum_core.analytics.cointegration.statistics import (
    ALL_COINTEGRATION_METHODS,
    CointegrationMethod,
    CointegrationParameters,
    ConfidenceInterval,
    OlsResult,
    PhillipsOuliarisTest,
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

__all__ = [
    "ALL_COINTEGRATION_ANALYSIS_STATUSES",
    "ALL_COINTEGRATION_EVENT_KINDS",
    "ALL_COINTEGRATION_METHODS",
    "CointegrationAnalysis",
    "CointegrationAnalysisArchived",
    "CointegrationAnalysisCreated",
    "CointegrationAnalysisStatus",
    "CointegrationEventKind",
    "CointegrationHistory",
    "CointegrationLifecycleError",
    "CointegrationMethod",
    "CointegrationParameters",
    "CointegrationPersistence",
    "CointegrationResult",
    "CointegrationRunCompleted",
    "CointegrationRunStarted",
    "CointegrationSuperseded",
    "ConfidenceInterval",
    "DuplicateCointegrationAnalysisError",
    "DuplicateCointegrationHistoryError",
    "DuplicateCointegrationResultError",
    "OlsResult",
    "PhillipsOuliarisTest",
    "archive_cointegration_analysis",
    "assemble_cointegration_analysis",
    "assemble_cointegration_history",
    "assemble_cointegration_result",
    "bootstrap_coefficient_confidence_interval",
    "clean_paired_series",
    "clean_single_series",
    "compute_cointegration_persistence",
    "compute_cointegration_stability",
    "compute_result_evolution",
    "critical_values_from_null",
    "dickey_fuller_statistic",
    "get_cointegration_analysis_row",
    "get_cointegration_history_row",
    "get_cointegration_result_row",
    "get_latest_cointegration_result",
    "is_valid_cointegration_analysis_status",
    "is_valid_cointegration_method",
    "list_cointegration_analyses_by_dataset",
    "list_cointegration_analyses_by_method",
    "list_cointegration_history",
    "list_historical_cointegration_results",
    "list_strongest_cointegration_relationships",
    "ols_regression",
    "p_value_from_null",
    "run_cointegration_analysis",
    "simulate_null_distribution",
]
