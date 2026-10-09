"""forecast — the forecast lifecycle, as a leaf that imports nothing.

**Public interface. Import from here, not the submodules.**

This package exists because M97 traced why the platform's calibration
layer scores nothing: `edge.observations.EdgeObservation` requires an
`outcome`, so an unresolved prediction is unrepresentable, and
`expected_probability` — declared on the observation, threaded through
`edge.ingestion`, required by `compute_brier_score` — has zero suppliers
in source. The wire is connected at both ends with nothing on it.

Three separate records make the failure structurally impossible:
a `Forecast` has no outcome and so cannot be written retrospectively; a
`Resolution` has no probability and so cannot smuggle a prediction; a
`Score` is written by neither.

**What this package deliberately does not contain.** Binary calibration —
Brier, ECE, MCE, reliability buckets, probability and confidence drift —
already exists in `edge.calibration` and is not reimplemented here.
`forecast.scoring` adds only the distributional metrics the platform
lacked: log loss, multi-class Brier, CRPS and PIT. `forecast.expectancy`
likewise adds only what was absent: `edge.metrics.compute_expectancy`
scores *realised* observations, and nothing converted a *forward*
distribution into the expected value of taking an action. The division is the
same single-source-of-truth discipline `probability.calibration`
documents in its own module docstring.

**Leaf discipline, enforced.** This package imports nothing from
`aurum_core`. The import-linter contract "forecast is a leaf" fails the
build if that changes. It has to be a leaf because `edge` already imports
`research`, so a registry both can reach cannot live in either.
"""

from aurum_core.forecast.conditions import (
    LOOKBACK,
    OBSERVABLE_CONDITIONS,
    RUN_LENGTH,
    SHORT_WINDOW,
    UNOBSERVABLE,
    OhlcBar,
    activity_expansion,
    cross_market_confirmation,
    mean_reversion_stretch,
    momentum_continuation,
    participation_collapse,
    regime_transition,
    require_observable,
    trend_exhaustion,
    trend_expansion,
    volatility_compression,
    volatility_expansion,
    volume_shock,
)
from aurum_core.forecast.expectancy import (
    Action,
    ActionEV,
    ActionPayoffs,
    ExpectancyError,
    OpportunityVerdict,
    choose_action,
    compute_action_ev,
    required_edge,
    scenario_distribution,
)
from aurum_core.forecast.identity import compute_forecast_id
from aurum_core.forecast.knowledge import (
    DECAY_TRIGGER,
    MIN_SAMPLE_FOR_STATUS,
    RECENT_WINDOW,
    SIGNIFICANCE_Z,
    ConditionOutcome,
    KnowledgeEntry,
    Status,
    build_entry,
    rank_entries,
)
from aurum_core.forecast.models import (
    PROBABILITY_SUM_TOLERANCE,
    Forecast,
    ForecastInvariantError,
    ForecastType,
    Outcome,
    Resolution,
    Score,
)
from aurum_core.forecast.producers import (
    ALL_BASELINE_IDS,
    CLIMATOLOGY_ID,
    DOWN,
    FLAT,
    FLAT_BAND_BPS,
    MEAN_REVERSION_ID,
    MIN_HISTORY,
    MOMENTUM_ID,
    OUTCOME_ORDER,
    PERSISTENCE_ID,
    RANDOM_WALK_ID,
    REGIME_CONDITIONAL_ID,
    TRAILING_WINDOW,
    UP,
    Bar,
    classify_move,
    direction_state,
    forecast_climatology,
    forecast_mean_reversion,
    forecast_momentum,
    forecast_persistence,
    forecast_random_walk,
    forecast_regime_conditional,
    median_side_state,
    realised_outcomes,
    trailing_return_state,
)
from aurum_core.forecast.registry import (
    ForecastRegistry,
    InMemoryForecastRegistry,
    RegistryError,
)
from aurum_core.forecast.scoring import (
    LOG_LOSS_CLAMP,
    ScoringError,
    compute_crps,
    compute_log_loss,
    compute_multiclass_brier,
    compute_pit,
    pit_histogram,
)
from aurum_core.forecast.skill import (
    MIN_PAIRS_FOR_SKILL,
    SKILL_SIGNIFICANCE_Z,
    LossPair,
    SkillComparison,
    SkillError,
    SkillVerdict,
    compare_skill,
    rank_by_skill,
)

__all__ = [
    "ALL_BASELINE_IDS",
    "CLIMATOLOGY_ID",
    "DECAY_TRIGGER",
    "DOWN",
    "FLAT",
    "FLAT_BAND_BPS",
    "LOG_LOSS_CLAMP",
    "LOOKBACK",
    "MEAN_REVERSION_ID",
    "MIN_HISTORY",
    "MIN_PAIRS_FOR_SKILL",
    "MIN_SAMPLE_FOR_STATUS",
    "MOMENTUM_ID",
    "OBSERVABLE_CONDITIONS",
    "OUTCOME_ORDER",
    "PERSISTENCE_ID",
    "PROBABILITY_SUM_TOLERANCE",
    "RANDOM_WALK_ID",
    "RECENT_WINDOW",
    "REGIME_CONDITIONAL_ID",
    "RUN_LENGTH",
    "SHORT_WINDOW",
    "SIGNIFICANCE_Z",
    "SKILL_SIGNIFICANCE_Z",
    "TRAILING_WINDOW",
    "UNOBSERVABLE",
    "UP",
    "Action",
    "ActionEV",
    "ActionPayoffs",
    "Bar",
    "ConditionOutcome",
    "ExpectancyError",
    "Forecast",
    "ForecastInvariantError",
    "ForecastRegistry",
    "ForecastType",
    "InMemoryForecastRegistry",
    "KnowledgeEntry",
    "LossPair",
    "OhlcBar",
    "OpportunityVerdict",
    "Outcome",
    "RegistryError",
    "Resolution",
    "Score",
    "ScoringError",
    "SkillComparison",
    "SkillError",
    "SkillVerdict",
    "Status",
    "activity_expansion",
    "build_entry",
    "choose_action",
    "classify_move",
    "compare_skill",
    "compute_action_ev",
    "compute_crps",
    "compute_forecast_id",
    "compute_log_loss",
    "compute_multiclass_brier",
    "compute_pit",
    "cross_market_confirmation",
    "direction_state",
    "forecast_climatology",
    "forecast_mean_reversion",
    "forecast_momentum",
    "forecast_persistence",
    "forecast_random_walk",
    "forecast_regime_conditional",
    "mean_reversion_stretch",
    "median_side_state",
    "momentum_continuation",
    "participation_collapse",
    "pit_histogram",
    "rank_by_skill",
    "rank_entries",
    "realised_outcomes",
    "regime_transition",
    "require_observable",
    "required_edge",
    "scenario_distribution",
    "trailing_return_state",
    "trend_exhaustion",
    "trend_expansion",
    "volatility_compression",
    "volatility_expansion",
    "volume_shock",
]
