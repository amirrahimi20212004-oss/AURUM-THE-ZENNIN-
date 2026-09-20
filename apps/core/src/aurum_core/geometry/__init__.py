"""geometry — edge, capital and execution priced as one optimisation.

**Public interface. Import from here, not the submodules.**

P350 asked whether capital or intelligence was the binding constraint.
P351 asked whether P350's answer survived contact with reality. P400 starts
from the observation that the question was malformed: a firm's rules decide
how much an edge is worth, and an edge decides which firms are worth
entering, so neither has an answer on its own.

**The four things this package adds to `capital`:**

* real firms' published terms, each number carrying its provenance
  (`Sourced`), because P351's dominant finding was a rule nobody had read;
* the programme terms `capital` never modelled - monthly subscriptions,
  capped payouts, limited payout counts, refunded fees;
* an allocation across firms that has to justify any diversification
  against the concentration it gives up;
* a measurement of Aurum's own research efficiency, which is the only
  instrument here whose data this repository already owns.

**Dependency discipline.** This package imports `aurum_core.capital` and
nothing else from `aurum_core`, reusing the barrier simulator rather than
duplicating it - the two packages price one instrument between them.
"""

from aurum_core.geometry.allocation import allocate
from aurum_core.geometry.firms import (
    DEFAULT_PATHS,
    DEFAULT_SEED,
    MAX_CYCLES,
    assumed,
    minimum_viable_edge_for,
    price_firm,
    rank_firms,
)
from aurum_core.geometry.models import (
    AllocationPlan,
    AllocationSlice,
    CounterpartyScore,
    DecayRisk,
    EdgeRecord,
    FeeKind,
    FeeSchedule,
    FirmELCE,
    FirmRecord,
    GeometryError,
    PayoutPolicy,
    ResearchActivity,
    Sourced,
)
from aurum_core.geometry.survival import (
    rank_by_survival,
    testable_here,
)
from aurum_core.geometry.velocity import (
    portfolio_efficiency,
    rank_by_efficiency,
    wasted_fraction,
)

__all__ = [
    "DEFAULT_PATHS",
    "DEFAULT_SEED",
    "MAX_CYCLES",
    "AllocationPlan",
    "AllocationSlice",
    "CounterpartyScore",
    "DecayRisk",
    "EdgeRecord",
    "FeeKind",
    "FeeSchedule",
    "FirmELCE",
    "FirmRecord",
    "GeometryError",
    "PayoutPolicy",
    "ResearchActivity",
    "Sourced",
    "allocate",
    "assumed",
    "minimum_viable_edge_for",
    "portfolio_efficiency",
    "price_firm",
    "rank_by_efficiency",
    "rank_by_survival",
    "rank_firms",
    "testable_here",
    "wasted_fraction",
]
