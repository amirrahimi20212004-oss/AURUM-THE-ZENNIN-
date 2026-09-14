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
    CLIMATOLOGY_ID,
    MIN_HISTORY,
    PERSISTENCE_ID,
    RANDOM_WALK_ID,
    REGIME_CONDITIONAL_ID,
    Bar,
    forecast_climatology,
    forecast_persistence,
    forecast_random_walk,
    forecast_regime_conditional,
    resolve_direction,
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

__all__ = [
    "CLIMATOLOGY_ID",
    "DECAY_TRIGGER",
    "LOG_LOSS_CLAMP",
    "MIN_HISTORY",
    "MIN_SAMPLE_FOR_STATUS",
    "PERSISTENCE_ID",
    "PROBABILITY_SUM_TOLERANCE",
    "RANDOM_WALK_ID",
    "RECENT_WINDOW",
    "REGIME_CONDITIONAL_ID",
    "SIGNIFICANCE_Z",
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
    "OpportunityVerdict",
    "Outcome",
    "RegistryError",
    "Resolution",
    "Score",
    "ScoringError",
    "Status",
    "build_entry",
    "choose_action",
    "compute_action_ev",
    "compute_crps",
    "compute_forecast_id",
    "compute_log_loss",
    "compute_multiclass_brier",
    "compute_pit",
    "forecast_climatology",
    "forecast_persistence",
    "forecast_random_walk",
    "forecast_regime_conditional",
    "pit_histogram",
    "rank_entries",
    "required_edge",
    "resolve_direction",
    "scenario_distribution",
]
