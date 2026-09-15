"""Turning a z into a verdict when many things were tested at once.

This module exists because of one measured fact about the platform: it had
**no normal CDF and no quantile function anywhere**. `math.erf` appeared in
no source file. That meant a z-score could never become a p-value, and
without p-values a family-wise correction is not expressible — so every
search over many candidates had to be judged one candidate at a time,
which is exactly how a search manufactures discoveries.

M102 already showed the cost in miniature: 84 conditional cells produced
one "winner" at z = 2.44 where 2.1 were expected by chance. Judged alone it
clears 1.96. Judged as one of 84 it is nothing. M104 searches drivers *and
driver pairs*, so the candidate count grows combinatorially and the
uncorrected verdict becomes worthless faster.

**Two corrections, deliberately both reported.**

* **Bonferroni** is the platform's documented choice for confirmatory gates
  (`docs/27` §5, reusing `research.bonferroni_adjusted_confidence_level`'s
  `alpha/N` form). It controls the probability of *any* false positive,
  assumes nothing about dependence, and is the stricter bar.
* **Benjamini-Hochberg** controls the expected *proportion* of false
  discoveries. It is the right instrument for ranking a search's output,
  and it is looser.

They are both reported and never merged. A driver that survives BH but not
Bonferroni is a candidate for further work, not a finding, and labelling it
either way without saying which test it passed is how a search result
becomes a claim.

**Float boundary, disclosed.** `normal_cdf` evaluates `math.erf` in float
and returns a `Decimal`. The platform's exact-`Decimal` rule exists for
money, where a rounding error is a real loss; a p-value has no such
property and no closed form in `Decimal`. `forecast.scoring.compute_log_loss`
already crosses the same boundary for the same reason. The conversion is
deterministic, so a replay reproduces the same p exactly.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal

DEFAULT_ALPHA = Decimal("0.05")
"""Two-sided. The same 0.05 as `knowledge.SIGNIFICANCE_Z` and
`skill.SKILL_SIGNIFICANCE_Z`: a platform with several significance bars
would eventually quote whichever one passed."""


class SignificanceError(ValueError):
    """Raised when a correction is not well posed."""


def normal_cdf(z: Decimal) -> Decimal:
    """`P(Z <= z)` for a standard normal."""
    return Decimal(str(0.5 * (1.0 + math.erf(float(z) / math.sqrt(2.0)))))


def two_sided_p(z: Decimal) -> Decimal:
    """`P(|Z| >= |z|)`.

    Two-sided throughout, because a driver that reliably precedes *losses*
    is as much a finding as one that precedes gains — Rule 6 asks for both.
    Direction is carried by the sign of the z, never by the p.
    """
    return (Decimal(1) - normal_cdf(abs(z))) * Decimal(2)


def stouffer_z(groups: dict[str, list[Decimal]]) -> Decimal:
    """Combine per-cell z-scores into one driver-level z.

    `groups` maps an **independence group** to the cell z-scores inside it.
    In practice the group is the instrument: three horizons on EUR/USD are
    three views of one price series, not three experiments.

    Cells inside a group are **averaged**, then the group means are combined
    by Stouffer: `Z = sum(group means) / sqrt(number of groups)`. Averaging
    within a group treats correlated cells as perfectly correlated, which is
    the conservative end of the range — the alternative, summing them,
    assumes they are independent when they demonstrably are not.

    **This function previously took a flat list and an `independent_groups`
    count, and it was wrong.** It summed every z but divided by the square
    root of the group count, inflating the result by exactly
    `len(zs) / groups` — a factor of 3 for nine cells in three groups. On
    the first M104 run that turned per-cell z-scores near -3 into a
    combined -22.6 and promoted six drivers to SUPPORTED. The signature now
    makes the grouping impossible to omit, because an optional correctness
    parameter is one somebody will leave out.
    """
    if not groups:
        raise SignificanceError("cannot combine an empty set of z-scores")
    means: list[Decimal] = []
    for name, zs in sorted(groups.items()):
        if not zs:
            raise SignificanceError(
                f"group {name!r} has no z-scores; an empty group would silently "
                "shrink the divisor and inflate the combined z"
            )
        means.append(sum(zs, Decimal(0)) / Decimal(len(zs)))
    return sum(means, Decimal(0)) / Decimal(str(math.sqrt(len(means))))


def bonferroni_alpha(*, alpha: Decimal = DEFAULT_ALPHA, family_size: int) -> Decimal:
    """`alpha / N`. The per-test threshold once `N` tests are in the family.

    Same form as `research.bonferroni_adjusted_confidence_level`, expressed
    as an alpha rather than a confidence level because a discovery search
    compares p-values, not intervals. `N` is clamped to `>= 1` there and
    here, for the same reason: a family's first test is not adjusted
    against itself.
    """
    if alpha <= 0 or alpha >= 1:
        raise SignificanceError(f"alpha must lie in (0, 1); got {alpha}")
    return alpha / Decimal(max(family_size, 1))


@dataclass(frozen=True, slots=True)
class FamilyVerdict:
    """What a family of tests supports once its own size is accounted for."""

    family_size: int
    alpha: Decimal
    bonferroni_alpha: Decimal
    bh_threshold: Decimal
    """The largest p-value BH accepts. `0` when BH rejects everything."""

    survives_bonferroni: tuple[str, ...]
    survives_bh: tuple[str, ...]
    expected_false_positives: Decimal
    """`family_size * alpha` — what an uncorrected reading of this family
    would find by chance alone. Reported alongside the survivors so the two
    numbers are read together."""


def assess_family(
    p_values: dict[str, Decimal], *, alpha: Decimal = DEFAULT_ALPHA
) -> FamilyVerdict:
    """Apply both corrections to one family of tests.

    The family is every test the search ran — **not** the ones that looked
    promising. Passing only the winners is the failure this whole module
    exists to prevent, and it cannot be detected from inside, so it is
    stated here as loudly as a docstring can: `p_values` must contain one
    entry per test performed.
    """
    if not p_values:
        raise SignificanceError("cannot assess an empty family")
    if alpha <= 0 or alpha >= 1:
        raise SignificanceError(f"alpha must lie in (0, 1); got {alpha}")
    for name, p in p_values.items():
        if p < 0 or p > 1:
            raise SignificanceError(f"p-value for {name!r} is {p}, outside [0, 1]")

    n = len(p_values)
    bonf = bonferroni_alpha(alpha=alpha, family_size=n)
    ordered = sorted(p_values.items(), key=lambda kv: (kv[1], kv[0]))

    # Benjamini-Hochberg: the largest rank whose p is at most (rank/n)*alpha.
    bh_cut = Decimal(0)
    for rank, (_name, p) in enumerate(ordered, start=1):
        if p <= Decimal(rank) / Decimal(n) * alpha:
            bh_cut = p
    return FamilyVerdict(
        family_size=n,
        alpha=alpha,
        bonferroni_alpha=bonf,
        bh_threshold=bh_cut,
        survives_bonferroni=tuple(sorted(k for k, p in p_values.items() if p <= bonf)),
        survives_bh=tuple(
            sorted(k for k, p in p_values.items() if bh_cut > 0 and p <= bh_cut)
        ),
        expected_false_positives=Decimal(n) * alpha,
    )
