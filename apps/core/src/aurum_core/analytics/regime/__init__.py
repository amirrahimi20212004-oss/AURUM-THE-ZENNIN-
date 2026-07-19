"""analytics.regime -- the Regime Detection Engine (Milestone 43,
ADR-0045). **Extends** the existing `analytics` schema/role (Milestone
39/40/41/42) -- no new bounded context. See the top-level
`aurum_core.analytics` README for full status.

**This subpackage implements real, deterministic Volatility/Trend/
Momentum Regime Detection, a composite Market State Classification, and
Regime Transition Detection.** It computes no Hidden Markov Model, no
Bayesian switching model, no neural network, no ML/AI, no trading
strategy, no portfolio optimisation, and no order execution.

Deliberately separate from `intelligence.RegimeEngine` (Milestone 3/9),
the real live/backtest classifier using ADR-0002's own, different
ten-regime taxonomy -- neither module imports the other. Also
deliberately separate from `analytics.correlation`/`.cointegration`/
`.lead_lag` (independently reimplemented, no cross-import) -- see
ADR-0045 Context.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.analytics.regime.events import (
    RegimeAnalysisArchived,
    RegimeAnalysisCreated,
    RegimeRunCompleted,
    RegimeRunStarted,
    RegimeSuperseded,
)
from aurum_core.analytics.regime.lifecycle import (
    ALL_REGIME_ANALYSIS_STATUSES,
    ALL_REGIME_EVENT_KINDS,
    RegimeAnalysisStatus,
    RegimeEventKind,
    RegimeLifecycleError,
    is_valid_regime_analysis_status,
)
from aurum_core.analytics.regime.monitoring import (
    RegimeStreak,
    archive_regime_analysis,
    compute_longest_regime_duration,
    compute_most_frequent_regime,
    compute_transition_frequency,
)
from aurum_core.analytics.regime.repository import (
    DuplicateRegimeAnalysisError,
    DuplicateRegimeHistoryError,
    DuplicateRegimeResultError,
    RegimeAnalysis,
    RegimeDuration,
    RegimeHistory,
    RegimeResult,
    assemble_regime_analysis,
    assemble_regime_history,
    assemble_regime_result,
    compute_regime_duration,
    get_latest_regime_result,
    get_regime_analysis_row,
    get_regime_history_row,
    get_regime_result_row,
    list_historical_regime_results,
    list_regime_analyses_by_dataset,
    list_regime_analyses_by_method,
    list_regime_history,
)
from aurum_core.analytics.regime.runner import run_regime_analysis
from aurum_core.analytics.regime.statistics import (
    ALL_REGIME_CLASSIFICATIONS,
    ALL_REGIME_METHODS,
    ClassificationResult,
    RegimeClassification,
    RegimeMethod,
    RegimeParameters,
    classify,
    classify_market_state,
    classify_momentum_regime,
    classify_regime_transition,
    classify_trend_regime,
    classify_volatility_regime,
    clean_series,
    compute_momentum_statistic,
    compute_returns,
    compute_trend_statistic,
    compute_volatility_statistic,
    is_constant_series,
    is_valid_regime_classification,
    is_valid_regime_method,
    mean,
    stdev,
)

__all__ = [
    "ALL_REGIME_ANALYSIS_STATUSES",
    "ALL_REGIME_CLASSIFICATIONS",
    "ALL_REGIME_EVENT_KINDS",
    "ALL_REGIME_METHODS",
    "ClassificationResult",
    "DuplicateRegimeAnalysisError",
    "DuplicateRegimeHistoryError",
    "DuplicateRegimeResultError",
    "RegimeAnalysis",
    "RegimeAnalysisArchived",
    "RegimeAnalysisCreated",
    "RegimeAnalysisStatus",
    "RegimeClassification",
    "RegimeDuration",
    "RegimeEventKind",
    "RegimeHistory",
    "RegimeLifecycleError",
    "RegimeMethod",
    "RegimeParameters",
    "RegimeResult",
    "RegimeRunCompleted",
    "RegimeRunStarted",
    "RegimeStreak",
    "RegimeSuperseded",
    "archive_regime_analysis",
    "assemble_regime_analysis",
    "assemble_regime_history",
    "assemble_regime_result",
    "classify",
    "classify_market_state",
    "classify_momentum_regime",
    "classify_regime_transition",
    "classify_trend_regime",
    "classify_volatility_regime",
    "clean_series",
    "compute_longest_regime_duration",
    "compute_momentum_statistic",
    "compute_most_frequent_regime",
    "compute_regime_duration",
    "compute_returns",
    "compute_transition_frequency",
    "compute_trend_statistic",
    "compute_volatility_statistic",
    "get_latest_regime_result",
    "get_regime_analysis_row",
    "get_regime_history_row",
    "get_regime_result_row",
    "is_constant_series",
    "is_valid_regime_analysis_status",
    "is_valid_regime_classification",
    "is_valid_regime_method",
    "list_historical_regime_results",
    "list_regime_analyses_by_dataset",
    "list_regime_analyses_by_method",
    "list_regime_history",
    "mean",
    "run_regime_analysis",
    "stdev",
]
