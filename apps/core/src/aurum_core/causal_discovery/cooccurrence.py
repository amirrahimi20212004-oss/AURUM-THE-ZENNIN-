"""Driver pairs — Rule 6's "which combinations repeat", and the trap in it.

**Pairs are where a discovery search goes wrong.** `d` drivers make
`d(d-1)/2` pairs, so the family grows quadratically while the evidence per
pair shrinks: each pair fires only when both drivers fire, so the sample
falls at the same time the test count rises. Ten drivers are 45 pairs; at
an uncorrected 0.05 that is 2.25 false positives expected before any real
effect exists, on the thinnest samples in the study.

This module therefore does two things beyond counting:

1. It reports the pair family size, so `significance.assess_family` can be
   applied to **drivers and pairs together** rather than to each list
   separately. Two families of one alpha each is two chances to be fooled.
2. It reports `excess_over_marginals` — how much the pair beats what its
   two drivers already do alone. A pair that merely inherits a strong
   driver is not a combination effect, and without this it looks like one.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal
from itertools import combinations

from aurum_core.causal_discovery.models import CausalDiscoveryError

MIN_PAIR_OCCURRENCES = 100
"""[RESEARCH DEFAULT — UNVALIDATED] Pairs fire rarely by construction, and
a pair judged on a handful of co-occurrences is the least reliable number a
discovery search can produce."""


@dataclass(frozen=True, slots=True)
class DriverPair:
    """Two drivers that fired together, and what followed."""

    left_id: str
    right_id: str
    co_occurrences: int
    win_rate: Decimal
    baseline_rate: Decimal
    lift: Decimal
    effective_sample: int
    z_score: Decimal
    excess_over_marginals: Decimal
    """`pair lift - max(left lift, right lift)`. Positive means the
    combination adds something neither driver had alone; zero or negative
    means the pair is riding one of its members and is not a finding about
    combination at all."""

    @property
    def pair_id(self) -> str:
        return f"{self.left_id}+{self.right_id}"


def build_pairs(
    presence: dict[str, list[bool]],
    outcomes: list[bool],
    *,
    baseline_rate: Decimal,
    driver_lifts: dict[str, Decimal],
    overlap: int = 1,
) -> tuple[DriverPair, ...]:
    """Every pair that co-occurred often enough to judge.

    `presence[driver][i]` states whether that driver was present at
    occasion `i`; `outcomes[i]` is whether the outcome was favourable. All
    series must be the same length — a misaligned series would attribute
    outcomes to the wrong days, silently.

    The effective sample divides by `overlap` for the same reason every
    other test on this platform does: overlapping windows are not
    independent evidence.
    """
    if not presence:
        raise CausalDiscoveryError("cannot build pairs from no drivers")
    if overlap < 1:
        raise CausalDiscoveryError("overlap must be at least 1")
    n = len(outcomes)
    for driver_id, series in presence.items():
        if len(series) != n:
            raise CausalDiscoveryError(
                f"driver {driver_id!r} has {len(series)} flags against {n} outcomes; "
                "a misaligned series attributes outcomes to the wrong occasions"
            )

    out: list[DriverPair] = []
    for left, right in combinations(sorted(presence), 2):
        both = [
            outcomes[i] for i in range(n) if presence[left][i] and presence[right][i]
        ]
        if len(both) < MIN_PAIR_OCCURRENCES:
            continue
        wins = sum(1 for o in both if o)
        win_rate = Decimal(wins) / Decimal(len(both))
        lift = win_rate - baseline_rate
        effective = max(1, len(both) // overlap)
        standard_error = Decimal(str(math.sqrt(0.25 / effective)))
        z = lift / standard_error if standard_error > 0 else Decimal(0)
        best_marginal = max(
            driver_lifts.get(left, Decimal(0)), driver_lifts.get(right, Decimal(0))
        )
        out.append(
            DriverPair(
                left_id=left,
                right_id=right,
                co_occurrences=len(both),
                win_rate=win_rate,
                baseline_rate=baseline_rate,
                lift=lift,
                effective_sample=effective,
                z_score=z,
                excess_over_marginals=lift - best_marginal,
            )
        )
    return tuple(out)


def pair_family_size(driver_count: int) -> int:
    """`d(d-1)/2` — how many tests a pair search actually performs.

    Exposed as a function because the number is the whole point: it is what
    must enter the family-wide correction, and it is the number people
    forget when they report "the best pair we found".
    """
    if driver_count < 0:
        raise CausalDiscoveryError("driver_count must not be negative")
    return driver_count * (driver_count - 1) // 2
