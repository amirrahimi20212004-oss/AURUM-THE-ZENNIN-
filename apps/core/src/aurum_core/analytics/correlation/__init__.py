"""analytics.correlation -- the Correlation Analysis Engine (Milestone
40, ADR-0042). **Extends** the existing `analytics` schema/role
(Milestone 39) -- no new bounded context. See the top-level
`aurum_core.analytics` README for full status.

**This subpackage implements deterministic Pearson, Spearman-rank, and
Kendall's-tau-b correlation, a seeded-permutation-test p-value, and a
seeded-bootstrap confidence interval.** It computes no cointegration,
lead/lag, regression, PCA, mutual information, machine learning,
trading, or portfolio-optimisation output.

Deliberately separate from `relationship_discovery` (Milestone 27),
which already implements Pearson/Spearman as part of a bespoke
six-state relationship lifecycle with a deliberately unscored
significance test -- see ADR-0042 Context.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.analytics.correlation.events import (
    CorrelationAnalysisArchived,
    CorrelationAnalysisCreated,
    CorrelationRunCompleted,
    CorrelationRunStarted,
    CorrelationSuperseded,
)
from aurum_core.analytics.correlation.lifecycle import (
    ALL_CORRELATION_ANALYSIS_STATUSES,
    ALL_CORRELATION_EVENT_KINDS,
    CorrelationAnalysisStatus,
    CorrelationEventKind,
    CorrelationLifecycleError,
    is_valid_correlation_analysis_status,
)
from aurum_core.analytics.correlation.monitoring import (
    archive_correlation_analysis,
    compute_coefficient_evolution,
    compute_correlation_stability,
)
from aurum_core.analytics.correlation.repository import (
    CorrelationAnalysis,
    CorrelationHistory,
    CorrelationResult,
    DuplicateCorrelationAnalysisError,
    DuplicateCorrelationHistoryError,
    DuplicateCorrelationResultError,
    assemble_correlation_analysis,
    assemble_correlation_history,
    assemble_correlation_result,
    get_correlation_analysis_row,
    get_correlation_history_row,
    get_correlation_result_row,
    get_latest_correlation_result,
    list_correlation_analyses_by_dataset,
    list_correlation_analyses_by_method,
    list_correlation_history,
    list_historical_correlation_results,
    list_strongest_correlations,
    list_weakest_correlations,
)
from aurum_core.analytics.correlation.runner import run_correlation
from aurum_core.analytics.correlation.statistics import (
    ALL_CORRELATION_METHODS,
    ConfidenceInterval,
    CorrelationMethod,
    CorrelationParameters,
    bootstrap_confidence_interval,
    clean_paired_series,
    compute_correlation,
    is_valid_correlation_method,
    kendall_tau_correlation,
    pearson_correlation,
    permutation_p_value,
    spearman_correlation,
)

__all__ = [
    "ALL_CORRELATION_ANALYSIS_STATUSES",
    "ALL_CORRELATION_EVENT_KINDS",
    "ALL_CORRELATION_METHODS",
    "ConfidenceInterval",
    "CorrelationAnalysis",
    "CorrelationAnalysisArchived",
    "CorrelationAnalysisCreated",
    "CorrelationAnalysisStatus",
    "CorrelationEventKind",
    "CorrelationHistory",
    "CorrelationLifecycleError",
    "CorrelationMethod",
    "CorrelationParameters",
    "CorrelationResult",
    "CorrelationRunCompleted",
    "CorrelationRunStarted",
    "CorrelationSuperseded",
    "DuplicateCorrelationAnalysisError",
    "DuplicateCorrelationHistoryError",
    "DuplicateCorrelationResultError",
    "archive_correlation_analysis",
    "assemble_correlation_analysis",
    "assemble_correlation_history",
    "assemble_correlation_result",
    "bootstrap_confidence_interval",
    "clean_paired_series",
    "compute_coefficient_evolution",
    "compute_correlation",
    "compute_correlation_stability",
    "get_correlation_analysis_row",
    "get_correlation_history_row",
    "get_correlation_result_row",
    "get_latest_correlation_result",
    "is_valid_correlation_analysis_status",
    "is_valid_correlation_method",
    "kendall_tau_correlation",
    "list_correlation_analyses_by_dataset",
    "list_correlation_analyses_by_method",
    "list_correlation_history",
    "list_historical_correlation_results",
    "list_strongest_correlations",
    "list_weakest_correlations",
    "pearson_correlation",
    "permutation_p_value",
    "run_correlation",
    "spearman_correlation",
]
