"""feature — the Feature Registry and the Information Value engines.

**Public interface. Import from here, not the submodules.**

M106 found 527,818,234 rows of non-price information already reachable and
never used. This package is the machinery that turns any of it into a
measured contribution, or refuses it.

The organising question is the one M107 asks: **does this information
contain anything not already present in price?** Two engines answer it.
`information_value` measures what a feature carries about a target, against
a rotation null, because an estimated mutual information is biased upward
and is never zero on a finite sample. `recoverability` measures what price
already explains, against its own rotation null, because conditioning on
several price predictors collapses conditional entropy whether or not price
explains anything — and a naive implementation would classify every feature
SYNTHETIC and stop the programme.

**What this package deliberately does not contain.** The paired
proper-scoring-rule comparison stays in `forecast.skill`; multiplicity
correction, the normal CDF and Stouffer combination stay in
`causal_discovery`; the Bayesian update stays in `probability.bayesian`.
This package computes information terms, recoverability, and the
aggregation into a verdict.

**Leaf discipline.** This package imports nothing from `aurum_core` outside
itself, so a feature's identity and reliability never depend on a database
being up.
"""

from aurum_core.feature.governance import (
    FEATURE_GATES,
    PERMUTATION_ALPHA,
    STABILITY_MINIMUM,
    GateResult,
    evaluate,
)
from aurum_core.feature.identity import FEATURE_ID_PREFIX, compute_feature_id
from aurum_core.feature.information_value import (
    BINS,
    MIN_SAMPLE,
    InformationValueError,
    InformationValueReport,
    assess_information_value,
    conditional_entropy,
    entropy,
    mutual_information,
    quantile_bins,
)
from aurum_core.feature.intelligence import (
    MAX_SHAPLEY_FEATURES,
    build_reliability,
    rank_features,
    shapley_values,
    sign_stability,
)
from aurum_core.feature.lifespan import (
    CONSECUTIVE_DEAD_PERIODS,
    DEATH_ALPHA,
    FeatureLifespan,
    FeaturePeriodScore,
    build_lifespan,
)
from aurum_core.feature.models import (
    Feature,
    FeatureError,
    FeatureLineage,
    FeatureObservation,
    FeatureReliability,
    FeatureScore,
    FeatureStatus,
    Recoverability,
)
from aurum_core.feature.recoverability import (
    SYNTHETIC_THRESHOLD,
    RecoverabilityReport,
    assess_recoverability,
)
from aurum_core.feature.registry import (
    FeatureRegistry,
    InMemoryFeatureRegistry,
)

__all__ = [
    "BINS",
    "CONSECUTIVE_DEAD_PERIODS",
    "DEATH_ALPHA",
    "FEATURE_GATES",
    "FEATURE_ID_PREFIX",
    "MAX_SHAPLEY_FEATURES",
    "MIN_SAMPLE",
    "PERMUTATION_ALPHA",
    "STABILITY_MINIMUM",
    "SYNTHETIC_THRESHOLD",
    "Feature",
    "FeatureError",
    "FeatureLifespan",
    "FeatureLineage",
    "FeatureObservation",
    "FeaturePeriodScore",
    "FeatureRegistry",
    "FeatureReliability",
    "FeatureScore",
    "FeatureStatus",
    "GateResult",
    "InMemoryFeatureRegistry",
    "InformationValueError",
    "InformationValueReport",
    "Recoverability",
    "RecoverabilityReport",
    "assess_information_value",
    "assess_recoverability",
    "build_lifespan",
    "build_reliability",
    "compute_feature_id",
    "conditional_entropy",
    "entropy",
    "evaluate",
    "mutual_information",
    "quantile_bins",
    "rank_features",
    "shapley_values",
    "sign_stability",
]
