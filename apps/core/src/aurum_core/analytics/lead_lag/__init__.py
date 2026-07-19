"""analytics.lead_lag -- the Lead/Lag Analysis Engine (Milestone 42,
ADR-0044). **Extends** the existing `analytics` schema/role (Milestone
39/40/41) -- no new bounded context. See the top-level
`aurum_core.analytics` README for full status.

**This subpackage implements a real, deterministic Cross-Correlation
Function, a directional Lag Sweep Analysis, and Maximum Correlation Lag
Detection**, a seeded-permutation-test p-value, and a seeded-bootstrap
confidence interval. It computes no Granger causality, no transfer
entropy, no dynamic time warping, no AI/ML, no trading strategy, no
portfolio optimisation, no signal generation, and no market prediction.

Deliberately separate from `analytics.correlation` (Milestone 40) and
`analytics.cointegration` (Milestone 41), independently reimplemented
despite sharing a schema -- see ADR-0044 Context.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.analytics.lead_lag.events import (
    LeadLagAnalysisArchived,
    LeadLagAnalysisCreated,
    LeadLagRunCompleted,
    LeadLagRunStarted,
    LeadLagSuperseded,
)
from aurum_core.analytics.lead_lag.lifecycle import (
    ALL_LEAD_LAG_ANALYSIS_STATUSES,
    ALL_LEAD_LAG_EVENT_KINDS,
    LeadLagAnalysisStatus,
    LeadLagEventKind,
    LeadLagLifecycleError,
    is_valid_lead_lag_analysis_status,
)
from aurum_core.analytics.lead_lag.monitoring import (
    archive_lead_lag_analysis,
    compute_lag_evolution,
    compute_lead_lag_stability,
)
from aurum_core.analytics.lead_lag.repository import (
    DuplicateLeadLagAnalysisError,
    DuplicateLeadLagHistoryError,
    DuplicateLeadLagResultError,
    LeadLagAnalysis,
    LeadLagHistory,
    LeadLagResult,
    assemble_lead_lag_analysis,
    assemble_lead_lag_history,
    assemble_lead_lag_result,
    get_latest_lead_lag_result,
    get_lead_lag_analysis_row,
    get_lead_lag_history_row,
    get_lead_lag_result_row,
    list_historical_lead_lag_results,
    list_lead_lag_analyses_by_dataset,
    list_lead_lag_analyses_by_method,
    list_lead_lag_history,
    list_strongest_lagging_relationships,
    list_strongest_leading_relationships,
)
from aurum_core.analytics.lead_lag.runner import run_lead_lag_analysis
from aurum_core.analytics.lead_lag.statistics import (
    ALL_LEAD_LAG_METHODS,
    ConfidenceInterval,
    LeadLagMethod,
    LeadLagParameters,
    bootstrap_confidence_interval,
    clean_paired_series,
    compute_cross_correlation_function,
    find_best_lag,
    is_constant_series,
    is_valid_lead_lag_method,
    pearson_correlation,
    permutation_p_value,
    shift_pair,
)

__all__ = [
    "ALL_LEAD_LAG_ANALYSIS_STATUSES",
    "ALL_LEAD_LAG_EVENT_KINDS",
    "ALL_LEAD_LAG_METHODS",
    "ConfidenceInterval",
    "DuplicateLeadLagAnalysisError",
    "DuplicateLeadLagHistoryError",
    "DuplicateLeadLagResultError",
    "LeadLagAnalysis",
    "LeadLagAnalysisArchived",
    "LeadLagAnalysisCreated",
    "LeadLagAnalysisStatus",
    "LeadLagEventKind",
    "LeadLagHistory",
    "LeadLagLifecycleError",
    "LeadLagMethod",
    "LeadLagParameters",
    "LeadLagResult",
    "LeadLagRunCompleted",
    "LeadLagRunStarted",
    "LeadLagSuperseded",
    "archive_lead_lag_analysis",
    "assemble_lead_lag_analysis",
    "assemble_lead_lag_history",
    "assemble_lead_lag_result",
    "bootstrap_confidence_interval",
    "clean_paired_series",
    "compute_cross_correlation_function",
    "compute_lag_evolution",
    "compute_lead_lag_stability",
    "find_best_lag",
    "get_latest_lead_lag_result",
    "get_lead_lag_analysis_row",
    "get_lead_lag_history_row",
    "get_lead_lag_result_row",
    "is_constant_series",
    "is_valid_lead_lag_analysis_status",
    "is_valid_lead_lag_method",
    "list_historical_lead_lag_results",
    "list_lead_lag_analyses_by_dataset",
    "list_lead_lag_analyses_by_method",
    "list_lead_lag_history",
    "list_strongest_lagging_relationships",
    "list_strongest_leading_relationships",
    "pearson_correlation",
    "permutation_p_value",
    "run_lead_lag_analysis",
    "shift_pair",
]
