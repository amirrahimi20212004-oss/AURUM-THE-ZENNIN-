"""Records for measuring how long information stays in a price.

M108 asked where information appears first and answered: nowhere. Ten
pre-registered market pairs all returned a best lag of exactly zero. What
did differ was how long the disturbance remained visible — excess-volatility
half-lives of 3.25 minutes in EUR/USD, 4.47 in USD/JPY, 7.65 in gold and
10.63 in bitcoin. M109 asks why.

**The constraint this package is built around, stated before anything
else.** M108's reaction measurement was *power-limited, not
evidence-limited*: every cell sat exactly at its own p-floor, because a
day-shift null can only draw controls from days carrying no event, and US
macro releases happen on most weekdays. The measured supply was 66 control
days for EUR/USD, USD/JPY and gold, and 180 for bitcoin, which trades
weekends.

That supply is what M109 can spend. A p-floor of `1/(controls+1)` is 0.0149
at 66 controls, so a Bonferroni family of more than three tests is already
unreachable there. **Splitting a sample by regime or by tier splits its
control days too**: a two-way split leaves ~33 controls and a floor of
0.0294, which clears a family of exactly one test. So the regime and tier
phases are built, run, and reported as *exploratory* — and the confirmatory
budget goes to the one question whose sample size is the number of cells
rather than the number of control days.

**No threshold in this package is chosen by hand.** Every status boundary
is decided by a horizon's own null, every regime cut is a quantile of the
data, and the one constant is the alpha the rest of the platform already
gates on. A threshold on a research statistic is a parameter waiting to be
tuned until the answer is interesting, and this programme has spent five
milestones removing exactly that kind of number.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Literal

PersistenceStatus = Literal["PERSISTING", "DECAYING", "ABSORBED", "DEAD"]
"""Decided entirely by which horizons beat their own null — no cut-offs.

* `DEAD` — the one-minute reaction is not separable from its null. There is
  no reaction, so there is nothing to persist, and every other number on
  the curve is a ratio to noise.
* `ABSORBED` — significant at one minute and at no later horizon. The
  information reached the price faster than anything could be measured,
  let alone acted on.
* `DECAYING` — significant at one minute and at some later horizon, but not
  at the longest horizon measured.
* `PERSISTING` — still significant at the longest horizon measured.
"""

RegimeKind = Literal["VOLATILITY", "TREND", "CROSS_ASSET"]
RegimeSide = Literal["HIGH", "LOW", "TRENDING", "MEAN_REVERTING", "ON", "OFF"]


class PersistenceError(ValueError):
    """Raised when a persistence measurement is not well posed."""


@dataclass(frozen=True, slots=True)
class MeasuredHorizon:
    """One horizon of an already-measured reaction, as plain data.

    **This is the package's whole input, and it is deliberately not a
    `diffusion.ReactionPoint`.** `persistence` is a leaf: it imports nothing
    from `aurum_core`, so a persistence verdict never depends on the event
    engine being importable, and the two packages can be tested against each
    other rather than through each other. The research script does the
    mapping, which is one place and one obvious line.
    """

    horizon_minutes: int
    excess_ratio: Decimal
    """`event window mean absolute move / the same clock time on other
    days`. 1.0 means indistinguishable from an ordinary moment."""

    empirical_p: Decimal
    """This horizon's own null p. Required, not optional: a horizon with no
    null cannot say whether anything happened in it, and a persistence curve
    built from ratios alone would read ordinary noise as decay."""

    n: int

    def __post_init__(self) -> None:
        if self.horizon_minutes <= 0:
            raise PersistenceError(
                f"horizon {self.horizon_minutes} must be positive; persistence "
                "is measured forward from the event"
            )
        if self.empirical_p < 0 or self.empirical_p > 1:
            raise PersistenceError(f"p {self.empirical_p} is outside [0, 1]")
        if self.n <= 0:
            raise PersistenceError("a horizon measured on no events says nothing")

    @property
    def excess(self) -> Decimal:
        """Elevation above the no-information level. Zero means ordinary."""
        return self.excess_ratio - Decimal(1)


@dataclass(frozen=True, slots=True)
class PersistencePoint:
    """How much of the initial reaction is still present at one horizon."""

    horizon_minutes: int
    persistence: Decimal
    """`excess(h) / excess(shortest)`. 1.0 at the shortest horizon by
    construction; 0 when the market is back to ordinary.

    **Negative values are real and are not clipped.** A market quieter than
    an ordinary same-clock-time window after an event is a measurement, and
    flooring it at zero would hide it."""

    excess_ratio: Decimal
    empirical_p: Decimal
    significant: bool
    n: int


@dataclass(frozen=True, slots=True)
class PersistenceCurve:
    """One cell's persistence profile, plus what it is allowed to claim."""

    cell: str
    source: str
    instrument: str
    reference_horizon_minutes: int
    reference_excess: Decimal
    """`excess` at the reference horizon — the denominator of every point.
    Reported because it is an estimate with its own error, and a small
    denominator makes every downstream ratio unstable."""

    points: tuple[PersistencePoint, ...]
    status: PersistenceStatus
    half_life_minutes: Decimal | None
    """Where persistence first crosses 0.5, interpolated in log-horizon
    between the bracketing measured points. The 0.5 is the *definition* of a
    half-life, not a tuned threshold. `None` when the curve never crosses
    within the measured range — a different statement from a long half-life,
    and kept separate."""

    last_significant_minutes: int | None
    control_days: int
    """Null placements behind this cell. `1/(control_days+1)` is the
    smallest p it can express, which is what decides whether any gate
    applied to it is reachable at all."""

    p_floor: Decimal
    notes: str = ""

    def point(self, horizon_minutes: int) -> PersistencePoint | None:
        for candidate in self.points:
            if candidate.horizon_minutes == horizon_minutes:
                return candidate
        return None


@dataclass(frozen=True, slots=True)
class RegimeDefinition:
    """An **observable** regime, with the rule that assigns it.

    M103's rule, carried forward: a label is refused unless it is computed
    from something directly observed. That milestone rejected retail,
    institutional and market-maker classifications for exactly this reason.

    `risk on` and `risk off` are the dangerous case here, because the name
    is a narrative and the narrative is not observable. What *is* observable
    is the sign of one asset's trailing return minus another's, and that is
    what this package measures. The label is a convenience for readers; the
    rule is the definition, and `basis` states it.
    """

    kind: RegimeKind
    basis: str
    """The observable quantity, named precisely enough to recompute."""

    lookback_minutes: int
    cut_rule: str
    """How the boundary was chosen. Always a quantile of the observed
    distribution — never a number picked by hand."""

    cut_value: Decimal


@dataclass(frozen=True, slots=True)
class RegimeSplit:
    """One cell measured separately inside each side of a regime."""

    cell: str
    definition: RegimeDefinition
    sides: tuple[tuple[RegimeSide, PersistenceCurve], ...]
    difference: Decimal | None
    """Half-life on the first side minus the second, in minutes. `None` when
    either side has no half-life to difference."""

    empirical_p: Decimal | None
    """From the regime-shift null: the same events reassigned to regimes
    measured on other days. `None` when the split could not be tested."""

    gate_reachable: bool
    """Whether the split's own p-floor lies below the family threshold it is
    being judged against. **False means a negative result here carries no
    information**, and that must be reported rather than read as evidence of
    no difference."""


@dataclass(frozen=True, slots=True)
class EfficiencyScore:
    """A descriptive, ordinal ranking. Not a measurement on a scale.

    The brief asks for a score from reaction speed, absorption speed and
    persistence duration. Any weighted combination of three quantities in
    different units needs weights, and weights are free parameters — so this
    is the **average of ranks** instead. It orders cells and says nothing
    about how far apart they are, which is exactly as much as three
    incommensurable measurements support.

    The three components travel with the score at all times, because a
    composite that has shed its inputs is the easiest number in the platform
    to over-read.
    """

    cell: str
    asset_class: str
    peak_horizon_minutes: int
    absorption_minutes: int | None
    half_life_minutes: Decimal | None
    rank_peak: int
    rank_absorption: int
    rank_half_life: int
    mean_rank: Decimal
    cells_ranked: int

    def __post_init__(self) -> None:
        if self.cells_ranked < 2:
            raise PersistenceError(
                "a rank needs at least two cells; a single-cell ranking is a "
                "restatement of its own input"
            )


@dataclass(frozen=True, slots=True)
class NullOutcome:
    """What one null said about one finding."""

    name: str
    description: str
    empirical_p: Decimal
    placements: int
    survived: bool
    """`True` when the finding beat this null at the family threshold."""


@dataclass(frozen=True, slots=True)
class PersistenceRecord:
    """A registry entry: one persistence pattern and everything behind it."""

    cell: str
    source: str
    instrument: str
    asset_class: str
    status: PersistenceStatus
    half_life_minutes: Decimal | None
    control_days: int
    p_floor: Decimal
    family_alpha: Decimal
    gate_reachable: bool
    nulls: tuple[NullOutcome, ...]
    survives_all_nulls: bool
    evidence: str
    failures: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not self.evidence.strip():
            raise PersistenceError(
                f"{self.cell} has no evidence string; a registry entry that "
                "cannot say what supports it is an opinion with a schema"
            )
