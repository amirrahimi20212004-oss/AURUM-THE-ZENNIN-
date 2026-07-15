"""edge — Edge Intelligence and Probability Calibration Engine
(Milestone 16), extended by the deterministic evidence pipeline
(Milestone 17). Owns schema `edge`. See README.md for full status.

**This is a research module only.** It does not generate trades, does
not execute anything, does not modify strategy logic, and does not
promote anything — it scientifically records completed trades as
observations and computes deterministic statistics over them (edge
magnitude, calibration quality, sample adequacy, strategy/regime/
session/weekday/setup/ORB-type/confidence dependence, decay over
time). Every calculation is exact `Decimal` arithmetic; there is no
AI, no LLM, no machine learning, and no probabilistic randomness
anywhere in this package.

Public interface — import from here, not the submodules directly.
`aurum_core.probability` (Milestone 18) is this module's first real
consumer beyond its own tests — it reads every symbol it needs
exclusively through this file, per this module's own documented
convention, never by reaching into `edge.calibration`/`.metrics`/
`.evidence`/`.reports` directly.
"""

from aurum_core.edge.calibration import (
    DEFAULT_BUCKET_COUNT,
    MIN_SAMPLE_SIZE_FOR_CALIBRATION,
    CalibrationReport,
    ConfidenceDrift,
    ProbabilityBucket,
    ProbabilityDrift,
    compute_brier_score,
    compute_calibration_error,
    compute_calibration_ratio,
    compute_confidence_distribution,
    compute_confidence_drift,
    compute_estimated_probability,
    compute_expected_calibration_error,
    compute_maximum_calibration_error,
    compute_observed_win_rate,
    compute_probability_buckets,
    compute_probability_drift,
    generate_calibration_report,
)
from aurum_core.edge.evidence import (
    ALL_EVIDENCE_STATUSES,
    EvidenceStatus,
    GradedMetrics,
    evaluate_evidence_status,
    grade_calibration_report,
    grade_edge_metrics,
)
from aurum_core.edge.ingestion import (
    EdgeIngestionError,
    compute_replay_fingerprint,
    ingest_completed_paper_position,
    ingest_completed_research_trade,
)
from aurum_core.edge.metrics import (
    MIN_SAMPLE_SIZE_FOR_EDGE_METRICS,
    EdgeMetrics,
    compute_confidence_score,
    compute_consistency_score,
    compute_edge_score,
    compute_expectancy,
    compute_kelly_fraction,
    compute_loss_rate,
    compute_max_drawdown,
    compute_payoff_ratio,
    compute_profit_factor,
    compute_recovery_factor,
    compute_risk_of_ruin,
    compute_sample_adequacy_score,
    compute_sharpe_ratio,
    compute_sortino_ratio,
    compute_ulcer_index,
    compute_win_rate,
    generate_edge_metrics,
)
from aurum_core.edge.observations import (
    OUTCOME_VALUES,
    Direction,
    EdgeObservation,
    Outcome,
    get_edge_observation,
    list_edge_observations,
    record_edge_observation,
)
from aurum_core.edge.orb import (
    ALL_ORB_REJECTION_TYPES,
    ALL_ORB_VARIANTS,
    OrbRejectionType,
    OrbVariant,
    is_valid_orb_rejection_type,
    is_valid_orb_variant,
)
from aurum_core.edge.reports import (
    MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY,
    EdgeReport,
    FoldMetrics,
    GroupedEdgeMetrics,
    SampleSizeReport,
    compute_confidence_bucket_dependency_report,
    compute_edge_decay_report,
    compute_edge_stability_score,
    compute_orb_type_dependency_report,
    compute_regime_dependency_report,
    compute_robustness_score,
    compute_sample_size_report,
    compute_session_dependency_report,
    compute_setup_dependency_report,
    compute_strategy_dependency_report,
    compute_weekday_dependency_report,
    generate_calibration_trend_report,
    generate_edge_report,
)

__all__ = [
    "ALL_EVIDENCE_STATUSES",
    "ALL_ORB_REJECTION_TYPES",
    "ALL_ORB_VARIANTS",
    "DEFAULT_BUCKET_COUNT",
    "MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY",
    "MIN_SAMPLE_SIZE_FOR_CALIBRATION",
    "MIN_SAMPLE_SIZE_FOR_EDGE_METRICS",
    "OUTCOME_VALUES",
    "CalibrationReport",
    "ConfidenceDrift",
    "Direction",
    "EdgeIngestionError",
    "EdgeMetrics",
    "EdgeObservation",
    "EdgeReport",
    "EvidenceStatus",
    "FoldMetrics",
    "GradedMetrics",
    "GroupedEdgeMetrics",
    "OrbRejectionType",
    "OrbVariant",
    "Outcome",
    "ProbabilityBucket",
    "ProbabilityDrift",
    "SampleSizeReport",
    "compute_brier_score",
    "compute_calibration_error",
    "compute_calibration_ratio",
    "compute_confidence_bucket_dependency_report",
    "compute_confidence_distribution",
    "compute_confidence_drift",
    "compute_confidence_score",
    "compute_consistency_score",
    "compute_edge_decay_report",
    "compute_edge_score",
    "compute_edge_stability_score",
    "compute_estimated_probability",
    "compute_expectancy",
    "compute_expected_calibration_error",
    "compute_kelly_fraction",
    "compute_loss_rate",
    "compute_max_drawdown",
    "compute_maximum_calibration_error",
    "compute_observed_win_rate",
    "compute_orb_type_dependency_report",
    "compute_payoff_ratio",
    "compute_probability_buckets",
    "compute_probability_drift",
    "compute_profit_factor",
    "compute_recovery_factor",
    "compute_regime_dependency_report",
    "compute_replay_fingerprint",
    "compute_risk_of_ruin",
    "compute_robustness_score",
    "compute_sample_adequacy_score",
    "compute_sample_size_report",
    "compute_session_dependency_report",
    "compute_setup_dependency_report",
    "compute_sharpe_ratio",
    "compute_sortino_ratio",
    "compute_strategy_dependency_report",
    "compute_ulcer_index",
    "compute_weekday_dependency_report",
    "compute_win_rate",
    "evaluate_evidence_status",
    "generate_calibration_report",
    "generate_calibration_trend_report",
    "generate_edge_metrics",
    "generate_edge_report",
    "get_edge_observation",
    "grade_calibration_report",
    "grade_edge_metrics",
    "ingest_completed_paper_position",
    "ingest_completed_research_trade",
    "is_valid_orb_rejection_type",
    "is_valid_orb_variant",
    "list_edge_observations",
    "record_edge_observation",
]
