"""When a feature was born, when it died, and how fast it faded.

M108 Phase 6 asks for `birth_date`, `death_date`, `half_life` and
`decay_rate` on the registry, and for features to be able to die. The
reason a platform needs this is narrow and specific: every gate in
`governance` is evaluated once, over one sample, and answers "did this work
*over the window tested*". None of them answers "does it still work". A
feature that helped for two years and stopped can pass every one of them
forever, because the window that proved it never moves.

**Nothing here is fitted.** The obvious implementation regresses a decay
curve onto the per-period scores and reports its coefficient, and that is
curve fitting — an optimisation with free parameters, chosen to describe
the sample it was fitted to. All four quantities here are *read off* the
measured periods instead:

* `birth_date` is the first period measured — a fact.
* `death_date` is the first period of the run of consecutive periods that
  fail their own null and never recover — a reading of the p-values the
  caller already computed.
* `half_life_periods` is where the value first crosses half its peak,
  interpolated linearly between the two measured periods that bracket it.
* `decay_rate_per_period` is the average log ratio between consecutive
  measured values, which is a description of the observed path rather than
  a parameter chosen to fit it.

**This is not `diffusion.decay`, and the two must not be confused.** That
module measures how fast a *price* absorbs one event, in minutes. This one
measures how fast a *feature's measured value* erodes across time, in
periods. A feature can be absorbed instantly at every event it fires on and
still carry the same edge for a decade, and it can decay to nothing over a
decade while every individual event looks identical.

**A death is not a deletion.** The feature and its observations stay in the
registry, because a feature that died is evidence — it is the record that
this kind of information stops working, which is the only way the platform
learns not to spend the next milestone rediscovering it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from itertools import pairwise

from aurum_core.feature.models import FeatureError

DEATH_ALPHA = Decimal("0.05")
"""A period counts as failed when its own empirical p exceeds this. The
same 0.05 as `governance.PERMUTATION_ALPHA`."""

CONSECUTIVE_DEAD_PERIODS = 2
"""[RESEARCH DEFAULT — UNVALIDATED] Consecutive failed periods before a
feature is pronounced dead. One is not enough: a single quiet quarter is
ordinary, and a platform that killed a feature on one would kill most of
them and learn nothing. Disclosed as the smallest number that is not one."""


@dataclass(frozen=True, slots=True)
class FeaturePeriodScore:
    """One feature's measured value over one period, with its own null.

    `empirical_p` is required rather than optional. A period with no null
    cannot say whether the feature worked in it, and a lifespan built from
    values alone would read ordinary noise as decay.
    """

    period_start: datetime
    period_end: datetime
    value: Decimal
    empirical_p: Decimal
    n: int

    def __post_init__(self) -> None:
        if self.period_end < self.period_start:
            raise FeatureError(
                f"period ends {self.period_end} before it starts "
                f"{self.period_start}"
            )
        if self.empirical_p < 0 or self.empirical_p > 1:
            raise FeatureError(f"empirical_p {self.empirical_p} is outside [0, 1]")


@dataclass(frozen=True, slots=True)
class FeatureLifespan:
    """A feature's measured history, and whether it is still alive."""

    feature_id: str
    birth_date: datetime
    death_date: datetime | None
    """`None` while the feature is still passing its null. Not a promise
    that it will keep doing so — only that it has not yet failed
    `CONSECUTIVE_DEAD_PERIODS` in a row."""

    peak_period_start: datetime
    peak_value: Decimal
    half_life_periods: Decimal | None
    """Periods from the peak until the value first falls below half of it.
    `None` when it never does within the measured history — which is a
    different statement from a long half-life and is kept separate."""

    half_life_days: Decimal | None
    decay_rate_per_period: Decimal | None
    """Mean log ratio between consecutive measured values. Negative means
    fading. `None` when fewer than two periods carry a positive value, since
    a ratio needs two."""

    periods_measured: int
    periods_alive: int
    is_alive: bool
    notes: str = ""

    @property
    def lifetime_days(self) -> Decimal:
        end = self.death_date or self.peak_period_start
        return Decimal((end - self.birth_date).days)


def build_lifespan(
    feature_id: str,
    scores: list[FeaturePeriodScore],
    *,
    alpha: Decimal = DEATH_ALPHA,
    consecutive_dead: int = CONSECUTIVE_DEAD_PERIODS,
) -> FeatureLifespan:
    """Read a feature's lifespan off its per-period scores.

    `scores` must be one entry per measured period, **including the periods
    where the feature did nothing**. A history assembled from only the
    periods that worked describes a feature that never decays, which is the
    failure this module exists to catch.
    """
    if not feature_id.strip():
        raise FeatureError("a lifespan needs a feature_id")
    if len(scores) < 2:
        raise FeatureError(
            f"{len(scores)} period(s) cannot show decay; a lifespan needs at "
            "least two measured periods"
        )
    if consecutive_dead < 1:
        raise FeatureError("consecutive_dead must be at least 1")

    ordered = sorted(scores, key=lambda s: s.period_start)
    for earlier, later in pairwise(ordered):
        if later.period_start < earlier.period_end:
            raise FeatureError(
                f"periods overlap at {later.period_start}; overlapping windows "
                "double-count the same observations and flatten any decay"
            )

    birth = ordered[0].period_start
    peak = max(ordered, key=lambda s: (s.value, -s.period_start.timestamp()))
    peak_index = ordered.index(peak)

    # Death: the first period of a run of `consecutive_dead` failures that
    # is never followed by a passing period.
    death: datetime | None = None
    run_start: int | None = None
    run = 0
    for index, score in enumerate(ordered):
        if score.empirical_p > alpha:
            if run == 0:
                run_start = index
            run += 1
        else:
            run = 0
            run_start = None
    if run >= consecutive_dead and run_start is not None:
        death = ordered[run_start].period_start

    alive_periods = sum(1 for s in ordered if s.empirical_p <= alpha)
    if alive_periods == 0:
        # A feature that never passed its null in any period did not die; it
        # was never alive. Recording a death date would put it in the
        # register of things that stopped working, which is a different and
        # more interesting claim than "this never worked".
        death = None

    # Half-life: where the value first crosses half the peak, interpolated
    # between the bracketing periods rather than fitted across all of them.
    half_life: Decimal | None = None
    half_life_days: Decimal | None = None
    if peak.value > 0:
        target = peak.value / Decimal(2)
        previous = peak
        previous_offset = 0
        for offset, score in enumerate(ordered[peak_index + 1 :], start=1):
            if score.value <= target:
                if previous.value == score.value:
                    crossing = Decimal(offset)
                else:
                    fraction = (previous.value - target) / (
                        previous.value - score.value
                    )
                    crossing = Decimal(previous_offset) + fraction * Decimal(
                        offset - previous_offset
                    )
                half_life = crossing
                span_days = Decimal((score.period_start - peak.period_start).days)
                half_life_days = (
                    span_days * crossing / Decimal(offset) if offset else Decimal(0)
                )
                break
            previous = score
            previous_offset = offset

    # Decay rate: the mean log ratio between consecutive positive values.
    ratios: list[Decimal] = []
    for earlier, later in pairwise(ordered):
        if earlier.value > 0 and later.value > 0:
            ratios.append(Decimal(str(math.log(float(later.value / earlier.value)))))
    decay_rate = sum(ratios, Decimal(0)) / Decimal(len(ratios)) if ratios else None

    if alive_periods == 0:
        notes = (
            f"never passed its null in any of {len(ordered)} measured periods; "
            "it was never alive, so it has no death date and nothing decayed"
        )
    elif death is not None:
        notes = (
            f"failed its null in the final {run} consecutive period(s) from "
            f"{death:%Y-%m-%d}; the feature is dead, and the record is kept "
            "because a feature that stopped working is evidence about its kind"
        )
    else:
        notes = (
            f"passing its null as of {ordered[-1].period_start:%Y-%m-%d}; "
            f"alive in {alive_periods} of {len(ordered)} measured periods"
        )

    return FeatureLifespan(
        feature_id=feature_id,
        birth_date=birth,
        death_date=death,
        peak_period_start=peak.period_start,
        peak_value=peak.value,
        half_life_periods=half_life,
        half_life_days=half_life_days,
        decay_rate_per_period=decay_rate,
        periods_measured=len(ordered),
        periods_alive=alive_periods,
        is_alive=death is None and alive_periods > 0,
        notes=notes,
    )
