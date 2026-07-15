"""probability — the Probability Decision Engine (Milestone 18,
ADR-0019). See README.md for full status.

**This is not an AI.** It is a deterministic statistical engine that
estimates the probability a completed setup achieves its target before
its stop, purely from historical `EdgeObservation`s `aurum_core.edge`
already recorded. No LLM, no neural network, no machine learning, no
optimisation, no prediction model, no probabilistic randomness — every
number is closed-form `Decimal` arithmetic (a Beta-Binomial Bayesian
conjugate update, a normal-approximation confidence interval, and
direct reuse of `edge.metrics`/`edge.calibration`/`edge.evidence`'s own
already-implemented formulas) or a disclosed absence
(`INSUFFICIENT_SAMPLE`) — never a fabricated value.

**No database of its own.** `probability` owns no schema, no table, no
migration — every function here is a pure reduction over an
`EdgeObservation` list a caller already has (from `edge.
list_edge_observations` or any other source), mirroring `edge.
calibration`/`edge.metrics`/`edge.reports`'s own "pure function over
already-persisted data" shape exactly. See ADR-0019 for the schema-less
design rationale in full.

Public interface — import from here, not the submodules directly.
"""

from aurum_core.probability.bayesian import (
    PRIOR_ALPHA,
    PRIOR_BETA,
    compute_beta_posterior,
    compute_posterior_mean,
    compute_posterior_variance,
    count_wins_and_losses,
    update_posterior,
)
from aurum_core.probability.confidence import (
    CONFIDENCE_INTERVAL_Z_SCORE,
    DEFAULT_CONFIDENCE_LEVEL,
    compute_confidence_interval,
)
from aurum_core.probability.engine import estimate_probability
from aurum_core.probability.filters import (
    DEFAULT_TIME_WINDOW_COUNT,
    group_by_confidence_bucket,
    group_by_orb_variant,
    group_by_regime,
    group_by_risk_profile,
    group_by_session,
    group_by_setup_type,
    group_by_strategy,
    group_by_time_window,
    group_by_weekday,
)
from aurum_core.probability.models import (
    BetaPosterior,
    ConfidenceInterval,
    DataFreshness,
    GroupedProbability,
    ProbabilityEstimate,
    RankedGroup,
)
from aurum_core.probability.reports import (
    DEFAULT_TOP_N,
    ProbabilityReport,
    compute_confidence_bucket_probability_report,
    compute_orb_type_probability_report,
    compute_regime_probability_report,
    compute_risk_profile_probability_report,
    compute_session_probability_report,
    compute_strategy_probability_report,
    compute_time_window_probability_report,
    compute_weekday_probability_report,
    find_highest_probability_setups,
    find_largest_calibration_errors,
    find_largest_confidence_changes,
    find_least_stable_strategies,
    find_lowest_probability_setups,
    find_most_stable_strategies,
    find_strongest_edge,
    find_weakest_edge,
    generate_probability_report,
)
from aurum_core.probability.statistics import (
    compute_frequentist_loss_rate,
    compute_frequentist_win_rate,
)
from aurum_core.probability.validation import (
    MIN_SAMPLE_SIZE_FOR_PROBABILITY,
    count_resolved_binary_observations,
    evaluate_probability_evidence_grade,
    meets_minimum_sample,
)

__all__ = [
    "CONFIDENCE_INTERVAL_Z_SCORE",
    "DEFAULT_CONFIDENCE_LEVEL",
    "DEFAULT_TIME_WINDOW_COUNT",
    "DEFAULT_TOP_N",
    "MIN_SAMPLE_SIZE_FOR_PROBABILITY",
    "PRIOR_ALPHA",
    "PRIOR_BETA",
    "BetaPosterior",
    "ConfidenceInterval",
    "DataFreshness",
    "GroupedProbability",
    "ProbabilityEstimate",
    "ProbabilityReport",
    "RankedGroup",
    "compute_beta_posterior",
    "compute_confidence_bucket_probability_report",
    "compute_confidence_interval",
    "compute_frequentist_loss_rate",
    "compute_frequentist_win_rate",
    "compute_orb_type_probability_report",
    "compute_posterior_mean",
    "compute_posterior_variance",
    "compute_regime_probability_report",
    "compute_risk_profile_probability_report",
    "compute_session_probability_report",
    "compute_strategy_probability_report",
    "compute_time_window_probability_report",
    "compute_weekday_probability_report",
    "count_resolved_binary_observations",
    "count_wins_and_losses",
    "estimate_probability",
    "evaluate_probability_evidence_grade",
    "find_highest_probability_setups",
    "find_largest_calibration_errors",
    "find_largest_confidence_changes",
    "find_least_stable_strategies",
    "find_lowest_probability_setups",
    "find_most_stable_strategies",
    "find_strongest_edge",
    "find_weakest_edge",
    "generate_probability_report",
    "group_by_confidence_bucket",
    "group_by_orb_variant",
    "group_by_regime",
    "group_by_risk_profile",
    "group_by_session",
    "group_by_setup_type",
    "group_by_strategy",
    "group_by_time_window",
    "group_by_weekday",
    "meets_minimum_sample",
    "update_posterior",
]
