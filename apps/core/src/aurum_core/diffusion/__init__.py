"""diffusion — where information appears first, and how long it takes to spread.

**Public interface. Import from here, not the submodules.**

M107 asked what information exists that price does not already hold, and
answered: macro surprises are novel and carry nothing measurable at five
days. M108 asks the question that leaves open. Not *does this source
predict returns* — that has been tested and refused twice — but *how does
information reach prices at all*: when it arrives, how fast each market
absorbs it, and whether one market consistently moves before another.

**This package's contribution is not the measurement.** Event studies and
cross-correlations are arithmetic. What is hard is that market data
manufactures both of them out of nothing, and every defence here exists
because of a specific way that happens:

* `reaction` refuses an event the instrument was not trading for. A US
  equity is shut for three quarters of the day, and an event landing in
  that time yields an anchor-to-anchor move of zero that reads as
  instantaneous absorption.
* `reaction` measures every horizon on one event sample, so a curve's shape
  is decay rather than a record of which events had five days of data after
  them.
* `decay` refuses to report a half-life for a peak the null explains, and
  carries the drift-adjusted signed response beside the absorption horizon,
  because an absolute excess ratio falls toward 1 as the horizon grows even
  for a price that jumped and never came back.
* `leadlag` builds every pairing by wall-clock time rather than by array
  offset, drops returns that span a session gap, and refuses a pair without
  genuine overlap — the three ways asynchronous trading hours turn "open"
  into "leading".
* `governance` requires a lagged correlation to exceed the contemporaneous
  one, and ranks a source `LAGGING` when the market moved before its
  release, however clean the reaction after it.

**What this package deliberately does not contain.** Multiplicity
correction, the normal CDF and Stouffer combination stay in
`causal_discovery`; mutual information and recoverability stay in `feature`;
the paired scoring-rule comparison stays in `forecast.skill`. `governance`
takes `family_alpha` as a parameter rather than computing it, for the same
reason `feature.governance` does: only the caller knows how many tests the
scan ran, and M105 was caught deriving a family size from the subset that
had already looked promising.

**Leaf discipline.** This package imports nothing from `aurum_core` outside
itself, so a diffusion measurement never depends on a database being up.
"""

from aurum_core.diffusion.decay import ABSORPTION_ALPHA, build_decay_profile
from aurum_core.diffusion.governance import (
    DIFFUSION_GATES,
    PERMUTATION_ALPHA,
    STABILITY_MINIMUM,
    LeadLagVerdict,
    classify,
    classify_source,
    verdict,
)
from aurum_core.diffusion.leadlag import (
    LAG_LADDER_MINUTES,
    MIN_OVERLAP_FRACTION,
    MIN_SHARED,
    STABILITY_BLOCKS,
    measure_lead_lag,
    synchronise,
)
from aurum_core.diffusion.models import (
    EVENT_ID_PREFIX,
    DecayProfile,
    DiffusionError,
    DiffusionStatus,
    EventCategory,
    InformationEvent,
    InformationSourceReliability,
    LeadLagResult,
    ReactionCurve,
    ReactionPoint,
    SynchronisedWindow,
    compute_event_id,
)
from aurum_core.diffusion.reaction import (
    DEFAULT_SHIFTS,
    HORIZONS,
    MIN_EVENTS,
    MIN_RELOCATION_FRACTION,
    bar_spacing_minutes,
    measure_reaction,
)

__all__ = [
    "ABSORPTION_ALPHA",
    "DEFAULT_SHIFTS",
    "DIFFUSION_GATES",
    "EVENT_ID_PREFIX",
    "HORIZONS",
    "LAG_LADDER_MINUTES",
    "MIN_EVENTS",
    "MIN_OVERLAP_FRACTION",
    "MIN_RELOCATION_FRACTION",
    "MIN_SHARED",
    "PERMUTATION_ALPHA",
    "STABILITY_BLOCKS",
    "STABILITY_MINIMUM",
    "DecayProfile",
    "DiffusionError",
    "DiffusionStatus",
    "EventCategory",
    "InformationEvent",
    "InformationSourceReliability",
    "LeadLagResult",
    "LeadLagVerdict",
    "ReactionCurve",
    "ReactionPoint",
    "SynchronisedWindow",
    "bar_spacing_minutes",
    "build_decay_profile",
    "classify",
    "classify_source",
    "compute_event_id",
    "measure_lead_lag",
    "measure_reaction",
    "synchronise",
    "verdict",
]
