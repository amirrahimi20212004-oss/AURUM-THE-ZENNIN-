"""analytics -- the Analytics Framework foundation (Milestone 39,
ADR-0041). Owns schema `analytics`. See README.md for full status.

**This module provides the deterministic infrastructure for
quantitative analysis: it owns how analytical models are registered,
versioned, executed, monitored, and referenced.** It implements no
statistical algorithm itself -- no correlation, cointegration, lead/lag,
PCA, mutual information, regime detection, clustering, ML, or AI. It
imports nothing beyond `common`.

Deliberately separate from `feature_mining` (Milestone 21, real
computed quantitative features), `execution_analysis` (Milestone 19, a
real cost-attribution waterfall), and every independently-reimplemented
`*.metrics` module -- see ADR-0041 Context.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.analytics.analyses import create_analysis
from aurum_core.analytics.classification import (
    KNOWN_ANALYSIS_TYPES,
    KNOWN_REFERENCE_MODULES,
)
from aurum_core.analytics.events import (
    AnalysisActivated,
    AnalysisArchived,
    AnalysisCreated,
    AnalysisDeprecated,
    AnalysisRegistered,
    ExecutionCompleted,
    ExecutionFailed,
    ExecutionStarted,
    ResultRecorded,
)
from aurum_core.analytics.executions import start_execution
from aurum_core.analytics.lifecycle import (
    ALL_ANALYSIS_STATUSES,
    ALL_EVENT_KINDS,
    ALL_EXECUTION_STATUSES,
    ALL_RESULT_STATUSES,
    AnalysisStatus,
    EventKind,
    ExecutionStatus,
    LifecycleError,
    ResultStatus,
    is_valid_analysis_status,
    is_valid_execution_status,
    is_valid_result_status,
)
from aurum_core.analytics.monitoring import (
    MonitoringSnapshot,
    activate_analysis,
    archive_analysis,
    complete_execution,
    deprecate_analysis,
    fail_execution,
    register_analysis,
    summarize_monitoring,
)
from aurum_core.analytics.repository import (
    Analysis,
    AnalysisExecution,
    AnalysisResult,
    DuplicateAnalysisError,
    DuplicateExecutionError,
    DuplicateResultError,
    assemble_analysis,
    assemble_execution,
    assemble_result,
    get_analysis_row,
    get_execution_row,
    get_result_row,
    list_active_analyses,
    list_analyses,
    list_archived_analyses,
    list_deprecated_analyses,
    list_executions_by_analysis,
    list_executions_by_status,
    list_failed_executions,
    list_latest_executions,
    list_results_by_analysis,
    list_results_by_execution,
)
from aurum_core.analytics.results import record_result

__all__ = [
    "ALL_ANALYSIS_STATUSES",
    "ALL_EVENT_KINDS",
    "ALL_EXECUTION_STATUSES",
    "ALL_RESULT_STATUSES",
    "KNOWN_ANALYSIS_TYPES",
    "KNOWN_REFERENCE_MODULES",
    "Analysis",
    "AnalysisActivated",
    "AnalysisArchived",
    "AnalysisCreated",
    "AnalysisDeprecated",
    "AnalysisExecution",
    "AnalysisRegistered",
    "AnalysisResult",
    "AnalysisStatus",
    "DuplicateAnalysisError",
    "DuplicateExecutionError",
    "DuplicateResultError",
    "EventKind",
    "ExecutionCompleted",
    "ExecutionFailed",
    "ExecutionStarted",
    "ExecutionStatus",
    "LifecycleError",
    "MonitoringSnapshot",
    "ResultRecorded",
    "ResultStatus",
    "activate_analysis",
    "archive_analysis",
    "assemble_analysis",
    "assemble_execution",
    "assemble_result",
    "complete_execution",
    "create_analysis",
    "deprecate_analysis",
    "fail_execution",
    "get_analysis_row",
    "get_execution_row",
    "get_result_row",
    "is_valid_analysis_status",
    "is_valid_execution_status",
    "is_valid_result_status",
    "list_active_analyses",
    "list_analyses",
    "list_archived_analyses",
    "list_deprecated_analyses",
    "list_executions_by_analysis",
    "list_executions_by_status",
    "list_failed_executions",
    "list_latest_executions",
    "list_results_by_analysis",
    "list_results_by_execution",
    "record_result",
    "register_analysis",
    "start_execution",
    "summarize_monitoring",
]
