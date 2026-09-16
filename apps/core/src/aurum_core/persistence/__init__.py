"""persistence — why information lasts longer in some markets than others.

**Public interface. Import from here, not the submodules.**

M108 asked where information appears first and answered: nowhere. Ten
pre-registered market pairs all returned a best lag of exactly zero, with
the lagged correlation equal to the contemporaneous one to four decimals.
What did differ was how long the disturbance stayed visible — half-lives of
3.25 minutes in EUR/USD, 4.47 in USD/JPY, 7.65 in gold and 10.63 in
bitcoin. This package measures that difference and tries to explain it.

**The constraint that shapes every design choice here is arithmetic, and it
was known before any data was read.** M108's reactions were power-limited,
not evidence-limited: a day-shift null can only draw controls from days
carrying no event, US macro releases happen on most weekdays, and the
measured supply was 66 control days for EUR/USD, USD/JPY and gold against
180 for bitcoin, which trades weekends. A p-floor of `1/(controls+1)` is
0.0149 at 66, so a Bonferroni family of more than three tests is
unreachable there. **Splitting a sample by regime or tier splits its
control days too** — a two-way split leaves ~33 and a floor of 0.0294,
which clears a family of exactly one test.

So the package is built around where the power actually is:

* `curve` and `regimes` and `tiers` do the per-cell work the brief asks
  for, and every record they produce carries `gate_reachable`. When that is
  false a non-significant result **carries no information** and must not be
  read as evidence of absence.
* `association` carries the confirmatory budget, because its sample size is
  the number of *cells* rather than the number of control days. Its
  permutation is stratified by instrument, so a result is a
  within-instrument statement and cannot be inflated by the fact that
  different markets differ.
* `governance` runs three nulls as a ladder rather than a set, and reports
  how much each lets through — the shuffled-event null is included
  precisely because it is anti-conservative, and what it passes that the
  others reject is itself the evidence that the strict ones are needed.

**No threshold in this package was chosen by hand.** Status boundaries come
from each horizon's own null, regime cuts are quantiles of the observed
distribution, tier cuts are terciles drawn on a window that does not test
them, and the efficiency score is an average of ranks because any weighting
of three incommensurable quantities would be free parameters. The single
constant is the 0.05 the rest of the platform already gates on.

**What this package deliberately does not contain.** Event studies, decay
profiles and lead/lag stay in `diffusion`; mutual information and
recoverability stay in `feature`; multiplicity correction, the normal CDF
and Stouffer combination stay in `causal_discovery`. `MeasuredHorizon` is
plain data rather than a `diffusion.ReactionPoint` so the two packages can
be tested against each other instead of through each other.

**Leaf discipline.** This package imports nothing from `aurum_core` outside
itself, so a persistence verdict never depends on a database being up or on
the event engine being importable.
"""

from aurum_core.persistence.association import (
    DEFAULT_PERMUTATIONS,
    MIN_CELLS,
    Association,
    TransitionEvidence,
    measure_association,
    measure_transitions,
    spearman,
)
from aurum_core.persistence.curve import (
    PERSISTENCE_HORIZONS,
    SIGNIFICANCE_ALPHA,
    build_persistence_curve,
)
from aurum_core.persistence.efficiency import EfficiencyInput, score_efficiency
from aurum_core.persistence.governance import (
    ASSET_CLASSES,
    NULL_LADDER,
    PERSISTENCE_GATES,
    GateResult,
    build_record,
    evaluate,
)
from aurum_core.persistence.models import (
    EfficiencyScore,
    MeasuredHorizon,
    NullOutcome,
    PersistenceCurve,
    PersistenceError,
    PersistencePoint,
    PersistenceRecord,
    PersistenceStatus,
    RegimeDefinition,
    RegimeKind,
    RegimeSide,
    RegimeSplit,
)
from aurum_core.persistence.regimes import (
    DEFAULT_LOOKBACK_MINUTES,
    MIN_LOOKBACK_BARS,
    classify_events,
    first_autocorrelation,
    quantile,
    realised_volatility,
)
from aurum_core.persistence.tiers import (
    TIERS,
    Tier,
    TierAssignment,
    apply_tiers,
    assign_tiers,
)

__all__ = [
    "ASSET_CLASSES",
    "DEFAULT_LOOKBACK_MINUTES",
    "DEFAULT_PERMUTATIONS",
    "MIN_CELLS",
    "MIN_LOOKBACK_BARS",
    "NULL_LADDER",
    "PERSISTENCE_GATES",
    "PERSISTENCE_HORIZONS",
    "SIGNIFICANCE_ALPHA",
    "TIERS",
    "Association",
    "EfficiencyInput",
    "EfficiencyScore",
    "GateResult",
    "MeasuredHorizon",
    "NullOutcome",
    "PersistenceCurve",
    "PersistenceError",
    "PersistencePoint",
    "PersistenceRecord",
    "PersistenceStatus",
    "RegimeDefinition",
    "RegimeKind",
    "RegimeSide",
    "RegimeSplit",
    "Tier",
    "TierAssignment",
    "TransitionEvidence",
    "apply_tiers",
    "assign_tiers",
    "build_persistence_curve",
    "build_record",
    "classify_events",
    "evaluate",
    "first_autocorrelation",
    "measure_association",
    "measure_transitions",
    "quantile",
    "realised_volatility",
    "score_efficiency",
    "spearman",
]
