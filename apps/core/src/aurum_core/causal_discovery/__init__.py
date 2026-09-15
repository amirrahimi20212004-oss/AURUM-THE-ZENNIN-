"""causal_discovery — finding what forecasts should exist.

**Public interface. Import from here, not the submodules.**

M102 established that the forecast machinery works and the information
source does not: 84 conditional cells, one winner where 2.1 were expected
by chance, mean skill z of -0.666. The bottleneck moved from forecasting to
discovering what is worth forecasting.

The danger in that move is specific. A discovery search runs many tests, and
the more candidates it considers the more certainly it finds something. This
package's contribution is not a search — a search is easy — it is the
apparatus that stops a search from lying: a normal CDF (the platform had
none, `math.erf` appeared nowhere in source), a two-sided p, Stouffer
combination with an explicit independence count, and Bonferroni and
Benjamini-Hochberg applied to the **whole** family including the pairs.

**What this package deliberately does not contain.** Lift, hit rate, Brier,
log loss and per-cell z already exist in `forecast.knowledge` and
`forecast.scoring` and are not reimplemented; `DriverReliability` carries
them. Bonferroni's confidence-level form already exists in
`research.validation` and keeps that role for confirmatory gates; the alpha
form here is the same `alpha/N` applied to p-values, which is what a search
compares.

**Leaf discipline.** This package imports nothing from `aurum_core` outside
itself, so it cannot reach the domain stack, and nothing about a driver can
depend on a database being up.
"""

from aurum_core.causal_discovery.cooccurrence import (
    MIN_PAIR_OCCURRENCES,
    DriverPair,
    build_pairs,
    pair_family_size,
)
from aurum_core.causal_discovery.drivers import (
    MIN_OCCURRENCES,
    CellEvidence,
    assess_drivers,
    top_negative,
    top_positive,
)
from aurum_core.causal_discovery.models import (
    CausalDiscoveryError,
    CausalObservation,
    Driver,
    DriverReliability,
    DriverStatus,
    ForecastCondition,
    Hypothesis,
)
from aurum_core.causal_discovery.significance import (
    DEFAULT_ALPHA,
    FamilyVerdict,
    SignificanceError,
    assess_family,
    bonferroni_alpha,
    normal_cdf,
    stouffer_z,
    two_sided_p,
)

__all__ = [
    "DEFAULT_ALPHA",
    "MIN_OCCURRENCES",
    "MIN_PAIR_OCCURRENCES",
    "CausalDiscoveryError",
    "CausalObservation",
    "CellEvidence",
    "Driver",
    "DriverPair",
    "DriverReliability",
    "DriverStatus",
    "FamilyVerdict",
    "ForecastCondition",
    "Hypothesis",
    "SignificanceError",
    "assess_drivers",
    "assess_family",
    "bonferroni_alpha",
    "build_pairs",
    "normal_cdf",
    "pair_family_size",
    "stouffer_z",
    "top_negative",
    "top_positive",
    "two_sided_p",
]
