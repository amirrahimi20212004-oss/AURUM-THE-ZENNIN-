"""research — hypothesis registration, reproducible dataset snapshots,
backtest engine, execution simulation, metrics, walk-forward, robustness
tooling, experiment registry, validation pipeline, and reports (docs/15;
Milestone 4). Owns schema `research`. See README.md for full status.

Public interface — import from here, not the submodules directly.
"""

from aurum_core.research.backtest import BacktestSummary, run_backtest
from aurum_core.research.execution import (
    EXECUTION_MODEL_VERSION,
    CostModel,
    ExecutionSimulator,
    PositionOutcome,
    ResolutionCandle,
    TradeResult,
)
from aurum_core.research.experiments import (
    ExperimentRecord,
    OutcomeStatus,
    Partition,
    create_experiment,
    get_experiment,
    get_experiment_metrics_document,
    list_experiments_for_family,
    list_trades_for_experiment,
    next_trial_number,
    record_trade,
)
from aurum_core.research.hypotheses import (
    VALID_STATUSES,
    HypothesisError,
    get_hypothesis,
    latest_status,
    record_hypothesis_status,
    register_hypothesis,
)
from aurum_core.research.metrics import ResearchMetrics, compute_metrics, max_drawdown
from aurum_core.research.reports import (
    ResearchReport,
    generate_report,
    get_report,
    render_markdown,
)
from aurum_core.research.risk_reporting import (
    RiskDecisionRecorder,
    RiskRunMetrics,
    compute_risk_run_metrics,
)
from aurum_core.research.robustness import (
    ConfidenceInterval,
    MonteCarloDrawdownResult,
    ParameterPerturbationResult,
    bootstrap_confidence_interval,
    monte_carlo_trade_order_drawdown,
    perturb_parameter,
    simulate_missed_trades,
    stress_cost_model,
)
from aurum_core.research.similarity import (
    HistoricalSample,
    SimilarityBasis,
    SimilarityMatch,
    SimilarityQuery,
    SimilarityResult,
    compute_feature_distance,
    find_similar_samples,
)
from aurum_core.research.snapshots import (
    HoldoutViolationError,
    assert_not_holdout,
    create_feature_regime_snapshot,
)
from aurum_core.research.validation import (
    StageResult,
    ValidationReport,
    Verdict,
    check_contamination,
    check_feasibility,
    check_frictionless_gate,
    check_holdout,
    check_in_sample,
    check_multiplicity,
    check_out_of_sample,
    check_robustness,
    check_walk_forward,
    run_validation_pipeline,
)
from aurum_core.research.walkforward import (
    WALK_FORWARD_SCHEME_VERSION,
    WalkForwardWindow,
    generate_walk_forward_windows,
)

__all__ = [
    "EXECUTION_MODEL_VERSION",
    "VALID_STATUSES",
    "WALK_FORWARD_SCHEME_VERSION",
    "BacktestSummary",
    "ConfidenceInterval",
    "CostModel",
    "ExecutionSimulator",
    "ExperimentRecord",
    "HistoricalSample",
    "HoldoutViolationError",
    "HypothesisError",
    "MonteCarloDrawdownResult",
    "OutcomeStatus",
    "ParameterPerturbationResult",
    "Partition",
    "PositionOutcome",
    "ResearchMetrics",
    "ResearchReport",
    "ResolutionCandle",
    "RiskDecisionRecorder",
    "RiskRunMetrics",
    "SimilarityBasis",
    "SimilarityMatch",
    "SimilarityQuery",
    "SimilarityResult",
    "StageResult",
    "TradeResult",
    "ValidationReport",
    "Verdict",
    "WalkForwardWindow",
    "assert_not_holdout",
    "bootstrap_confidence_interval",
    "check_contamination",
    "check_feasibility",
    "check_frictionless_gate",
    "check_holdout",
    "check_in_sample",
    "check_multiplicity",
    "check_out_of_sample",
    "check_robustness",
    "check_walk_forward",
    "compute_feature_distance",
    "compute_metrics",
    "compute_risk_run_metrics",
    "create_experiment",
    "create_feature_regime_snapshot",
    "find_similar_samples",
    "generate_report",
    "generate_walk_forward_windows",
    "get_experiment",
    "get_experiment_metrics_document",
    "get_hypothesis",
    "get_report",
    "latest_status",
    "list_experiments_for_family",
    "list_trades_for_experiment",
    "max_drawdown",
    "monte_carlo_trade_order_drawdown",
    "next_trial_number",
    "perturb_parameter",
    "record_hypothesis_status",
    "record_trade",
    "register_hypothesis",
    "render_markdown",
    "run_backtest",
    "run_validation_pipeline",
    "simulate_missed_trades",
    "stress_cost_model",
]
