"""The knowledge registry — what a condition is currently worth.

One entry per (condition, instrument, horizon). Each carries the measured
lift over baseline, the calibration of the forecasts that produced it, the
sample size behind it, and — the part that matters most — **a rolling
window alongside the lifetime figure, so a pattern that stops working
shows it without anyone deciding to look.**

**Why decay is a comparison and not a discount factor.** An exponentially
weighted lift quietly forgets, and a pattern that died six months ago
still contributes a diminishing amount forever. Holding lifetime and
recent side by side instead makes the death visible as a divergence
between two honest numbers, and leaves the reader to judge the threshold
rather than encoding one in a half-life nobody validated.

Entries are recomputed from scored forecasts, never edited. Nothing here
decides to trade; it reports what the record says a condition has been
worth, and `status` is a label over measurements, not a recommendation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

MIN_SAMPLE_FOR_STATUS = 30
"""[RESEARCH DEFAULT — UNVALIDATED] Below this many resolved forecasts an
entry is `INSUFFICIENT` regardless of how good its lift looks. The same
never-fabricate rule `probability.validation` applies to probabilities,
applied to verdicts about conditions."""

RECENT_WINDOW = 60
"""[RESEARCH DEFAULT — UNVALIDATED] How many of the most recent resolved
forecasts constitute "recent". A round number, disclosed as one."""

DECAY_TRIGGER = Decimal("0.5")
"""[RESEARCH DEFAULT — UNVALIDATED] Recent lift below this fraction of
lifetime lift marks an entry `DECAYING`. Chosen to be obvious rather than
tuned; a tuned threshold on this platform's own data would be a parameter
search wearing a governance label."""

SIGNIFICANCE_Z = Decimal("1.96")
"""Two-sided 0.05. A lift below this on the EFFECTIVE sample is noise, and
an entry carrying it is marked `DEAD` however large the raw count looks.

**This threshold was added after the registry got it wrong.** The first run
over three instruments produced two `ACTIVE` entries on raw counts, both of
which vanished once overlapping windows were accounted for. A knowledge
registry that labels noise `ACTIVE` is worse than no registry, because it
launders a coin flip into a stored belief."""

Status = Literal["INSUFFICIENT", "ACTIVE", "DECAYING", "DEAD"]


@dataclass(frozen=True, slots=True)
class ConditionOutcome:
    """One resolved, scored forecast reduced to what the registry needs."""

    condition: str
    instrument: str
    horizon: str
    predicted_up: Decimal
    baseline_up: Decimal
    went_up: bool
    sequence: int
    """Monotonic ordering within a condition. Used to pick the recent
    window; wall-clock time is deliberately not used, so a replay of the
    same records reproduces the same window."""


@dataclass(frozen=True, slots=True)
class KnowledgeEntry:
    """What the record currently says one condition is worth."""

    condition: str
    instrument: str
    horizon: str
    sample_size: int
    hit_rate: Decimal
    baseline_hit_rate: Decimal
    lifetime_lift: Decimal
    effective_sample: int
    """Raw count divided by `overlap`. Forecasts on a 5-day horizon emitted
    daily share four days each; treating them as independent inflates
    significance by roughly the square root of the overlap."""

    lift_z: Decimal
    """Lift over the standard error on the EFFECTIVE sample. The number the
    status actually turns on."""

    baseline_beaten: bool | None
    """Whether the producer beat its declared baseline on a **paired proper
    scoring rule** (`skill.compare_skill`), or `None` when no comparison was
    supplied.

    Separate from `lifetime_lift` on purpose, because the two can disagree
    and the disagreement is informative: lift compares directional hit
    rates, skill compares whole distributions on the same windows. A
    producer can call direction better while forecasting worse. When they
    disagree the paired test governs -- it removes the difficulty common to
    both producers, which the hit-rate comparison cannot."""

    abstention_rate: Decimal
    """Fraction of forecasts at exactly 0.5 — no view expressed.

    **Reported rather than netted out.** `_hit_rate` counts an abstention as
    a miss, deliberately, so a producer cannot farm hit rate by declining to
    forecast. That rule is right and its side effect is misleading: a
    producer that abstains every time shows a hit rate of zero and a lift
    near minus its baseline, which reads like catastrophic wrongness rather
    than silence. This field is how a reader tells the two apart."""

    recent_sample: int
    recent_lift: Decimal | None
    mean_abs_calibration_error: Decimal
    status: Status

    @property
    def is_actionable(self) -> bool:
        """`ACTIVE` and nothing else. `DECAYING` is deliberately excluded:
        a pattern whose recent performance has halved is not a smaller
        edge, it is an edge with an unexplained change in it."""
        return self.status == "ACTIVE"


def _hit_rate(outcomes: list[ConditionOutcome]) -> Decimal:
    """Fraction of forecasts whose higher-probability side was right.

    A forecast at exactly 0.5 is counted as a miss — it expressed no view,
    and crediting it half would let a producer farm hit rate by abstaining
    while still being scored.
    """
    if not outcomes:
        return Decimal(0)
    hits = sum(
        1
        for o in outcomes
        if (o.predicted_up > Decimal("0.5") and o.went_up)
        or (o.predicted_up < Decimal("0.5") and not o.went_up)
    )
    return Decimal(hits) / Decimal(len(outcomes))


def _baseline_rate(outcomes: list[ConditionOutcome]) -> Decimal:
    if not outcomes:
        return Decimal(0)
    hits = sum(
        1
        for o in outcomes
        if (o.baseline_up > Decimal("0.5") and o.went_up)
        or (o.baseline_up < Decimal("0.5") and not o.went_up)
    )
    return Decimal(hits) / Decimal(len(outcomes))


def build_entry(
    outcomes: list[ConditionOutcome],
    *,
    overlap: int = 1,
    baseline_beaten: bool | None = None,
) -> KnowledgeEntry:
    """Recompute one entry from every scored forecast for its condition.

    `overlap` is how many consecutive forecasts share data — for a
    `h`-period horizon emitted every period, it is `h`. **It defaults to 1
    and should almost never be left there**: the default is the
    independent case, and overlapping windows are the normal one.
    """
    if not outcomes:
        raise ValueError("cannot build a knowledge entry from no outcomes")
    conditions = {o.condition for o in outcomes}
    if len(conditions) != 1:
        raise ValueError(f"outcomes span several conditions: {sorted(conditions)}")

    ordered = sorted(outcomes, key=lambda o: o.sequence)
    n = len(ordered)
    hit = _hit_rate(ordered)
    base = _baseline_rate(ordered)
    lift = hit - base

    recent = ordered[-RECENT_WINDOW:] if n >= RECENT_WINDOW else []
    recent_lift = (_hit_rate(recent) - _baseline_rate(recent)) if recent else None

    if overlap < 1:
        raise ValueError("overlap must be at least 1")
    effective = max(1, n // overlap)
    standard_error = Decimal(str(math.sqrt(0.25 / effective)))
    lift_z = lift / standard_error if standard_error > 0 else Decimal(0)

    abstentions = sum(1 for o in ordered if o.predicted_up == Decimal("0.5"))
    abstention_rate = Decimal(abstentions) / Decimal(n)

    calibration_error = sum(
        (
            abs(o.predicted_up - (Decimal(1) if o.went_up else Decimal(0)))
            for o in ordered
        ),
        Decimal(0),
    ) / Decimal(n)

    status: Status
    if abstention_rate == 1:
        status = "INSUFFICIENT"  # expressed no view; there is nothing to judge
    elif n < MIN_SAMPLE_FOR_STATUS:
        status = "INSUFFICIENT"
    elif baseline_beaten is False:
        # The platform's rule is beat the baseline AND pass significance.
        # A positive, significant hit-rate lift on a producer whose whole
        # distribution scores worse than its baseline is not an edge; it is
        # the hit-rate metric flattering a producer the proper score
        # rejects. The conjunction is enforced here so a caller cannot read
        # ACTIVE off half of it.
        status = "DEAD"
    elif lift <= 0 or abs(lift_z) < SIGNIFICANCE_Z:
        # Not merely "small" — indistinguishable from chance on the
        # *effective* sample. A lift that fails this test is not a weak
        # edge to be nurtured; it is noise, and it is recorded as DEAD.
        status = "DEAD"
    elif recent_lift is not None and recent_lift <= 0:
        status = "DEAD"
    elif recent_lift is not None and recent_lift < lift * DECAY_TRIGGER:
        status = "DECAYING"
    else:
        status = "ACTIVE"

    return KnowledgeEntry(
        condition=ordered[0].condition,
        instrument=ordered[0].instrument,
        horizon=ordered[0].horizon,
        sample_size=n,
        hit_rate=hit,
        baseline_hit_rate=base,
        lifetime_lift=lift,
        effective_sample=effective,
        lift_z=lift_z,
        baseline_beaten=baseline_beaten,
        abstention_rate=abstention_rate,
        recent_sample=len(recent),
        recent_lift=recent_lift,
        mean_abs_calibration_error=calibration_error,
        status=status,
    )


def rank_entries(entries: list[KnowledgeEntry]) -> tuple[KnowledgeEntry, ...]:
    """Rank by lift, then sample size, then calibration.

    **Ranked on `lift_z`, not raw lift.** A large lift on a small effective
    sample is a coin that landed heads twice, and the platform has produced
    several. Effective sample breaks ties, so the same z on more independent
    evidence ranks higher.
    """
    return tuple(
        sorted(
            entries,
            key=lambda e: (
                -e.lift_z,
                -e.effective_sample,
                e.mean_abs_calibration_error,
            ),
        )
    )
