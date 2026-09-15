"""The records of causal discovery: drivers, hypotheses, and what they earned.

**These objects state hypotheses. They never state causes.** A `Driver` is
a named, observable market condition; a `Hypothesis` is the claim that the
driver changes the distribution of future returns for one instrument at one
horizon; a `CausalObservation` is one occasion on which that claim was
tested against what happened. Nothing here can express "X caused Y", and
that is the point — the resolvable form of a cause is a conditional
distribution that gets scored, and the unresolvable form is an assertion
nobody can be wrong about.

**Why `DriverReliability` carries statistics it does not compute.** Its
`win_rate`, `lift`, `brier`, `log_loss` and `z_score` are populated from
`forecast.knowledge` and `forecast.scoring`, which are the platform's
single source of truth for them. Recomputing them here would give the
platform two lift formulas that could drift apart, and the last two
milestones were both spent on exactly that class of failure. What this
package adds is the layer above: combining per-cell evidence into a
driver-level verdict **that accounts for how many drivers were tested**,
which is what `significance` provides and nothing else did.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Literal

DriverStatus = Literal["INSUFFICIENT", "REJECTED", "CANDIDATE", "SUPPORTED"]
"""Four states, and the middle one matters.

* `INSUFFICIENT` — too few occurrences to judge.
* `REJECTED` — judged, and the evidence does not support it.
* `CANDIDATE` — survives Benjamini-Hochberg but not Bonferroni. **Not a
  finding.** It is a name worth testing on data this search has not seen.
* `SUPPORTED` — survives Bonferroni at the family's true size.

Collapsing `CANDIDATE` into `SUPPORTED` is how a search becomes a claim, so
they are separate states rather than a confidence number somebody rounds.
"""


class CausalDiscoveryError(ValueError):
    """Raised when a record would be malformed or unfalsifiable."""


@dataclass(frozen=True, slots=True)
class Driver:
    """A named, observable condition that might precede a change in returns.

    `observable_via` names the function that computes it. A driver with no
    computation behind it is an opinion, and this field is what stops one
    entering the registry — it is checked against
    `forecast.conditions.require_observable` at the boundary.
    """

    driver_id: str
    name: str
    description: str
    observable_via: str

    def __post_init__(self) -> None:
        for attribute in ("driver_id", "name", "description", "observable_via"):
            if not getattr(self, attribute).strip():
                raise CausalDiscoveryError(f"{attribute} must be a non-empty string")


@dataclass(frozen=True, slots=True)
class ForecastCondition:
    """The executable definition of when a driver is present."""

    condition_id: str
    definition: str
    """Prose, for the reader. The authority is `observable_via`; this
    explains it and is never parsed."""

    def __post_init__(self) -> None:
        if not self.condition_id.strip() or not self.definition.strip():
            raise CausalDiscoveryError("a condition needs an id and a definition")


@dataclass(frozen=True, slots=True)
class Hypothesis:
    """ "When this driver is present, the return distribution for this
    instrument at this horizon differs from its baseline."

    Every field is required because every one of them is needed to resolve
    the claim. A hypothesis missing an instrument or a horizon cannot be
    scored, and an unscoreable hypothesis is precisely what this package
    refuses to store.
    """

    hypothesis_id: str
    driver_id: str
    instrument: str
    horizon: str
    baseline_id: str
    """What the hypothesis must beat. Inherited from the forecast layer's
    rule that no forecast exists without a declared baseline."""

    created_at: datetime
    statement: str = ""

    def __post_init__(self) -> None:
        for attribute in (
            "hypothesis_id",
            "driver_id",
            "instrument",
            "horizon",
            "baseline_id",
        ):
            if not getattr(self, attribute).strip():
                raise CausalDiscoveryError(
                    f"{attribute} must be a non-empty string; a hypothesis missing "
                    "it cannot be resolved, and an unresolvable hypothesis must "
                    "not be stored"
                )


@dataclass(frozen=True, slots=True)
class CausalObservation:
    """One occasion on which a hypothesis met reality.

    `forecast_id` and `resolution_outcome` are the join back to the
    forecast registry: this record carries references, never a copy of the
    probabilities. A second copy of a forecast is a second version of the
    truth.
    """

    observation_id: str
    hypothesis_id: str
    condition_present: bool
    forecast_id: str
    resolution_outcome: str
    observed_up: bool
    sequence: int

    def __post_init__(self) -> None:
        if not self.forecast_id.strip():
            raise CausalDiscoveryError(
                "a causal observation must reference the forecast it resolved; "
                "an observation with no forecast has no resolution path"
            )


@dataclass(frozen=True, slots=True)
class DriverReliability:
    """What the whole record says one driver has been worth.

    Statistics are carried from `forecast`, not recomputed — see the module
    docstring. `p_value`, `family_size` and `status` are this package's own
    contribution, and they are the difference between "this driver looked
    good" and "this driver looked good out of forty that were tried".
    """

    driver_id: str
    sample_count: int
    cell_count: int
    independent_groups: int
    win_rate: Decimal
    lift: Decimal
    brier: Decimal
    log_loss: Decimal
    z_score: Decimal
    p_value: Decimal
    family_size: int
    """How many drivers were tested alongside this one. Stored on the
    record because a p-value without it is not interpretable, and the two
    get separated the moment they live in different places."""

    survives_bonferroni: bool
    survives_bh: bool
    status: DriverStatus
    cells: tuple[str, ...] = field(default_factory=tuple)

    @property
    def direction(self) -> str:
        """`positive`, `negative` or `neutral` — the sign of the effect,
        which the two-sided p deliberately discards."""
        if self.z_score > 0:
            return "positive"
        if self.z_score < 0:
            return "negative"
        return "neutral"
