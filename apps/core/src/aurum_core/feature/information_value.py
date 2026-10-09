"""Does this information contain anything not already in price?

Mutual information answers that in principle. In practice it has one
property that makes a naive implementation worse than useless: **estimated
MI is biased upward and is never zero on a finite sample.** Two independent
series of 500 observations binned into five quantiles will show positive
mutual information every time. A report that printed that number would
declare every feature informative.

So every measurement here is paired with a permutation null. `mutual_information`
returns the raw estimate; `assess_information_value` returns it alongside
the distribution obtained by shuffling one variable against the other, and
the only number a caller should act on is the empirical p — the same
discipline M104 established for z-scores and M105 for census edges, applied
to information rather than to significance.

**Binning is by quantile, not by width.** Equal-frequency bins need no
threshold: the data defines the edges, and a feature cannot be made to look
informative by choosing where to cut. The bin count is disclosed and fixed.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal

BINS = 5
"""[RESEARCH DEFAULT — UNVALIDATED] Quantile bins per variable. Five is a
round number, disclosed as one. More bins raise the upward bias of the MI
estimate; the permutation null absorbs that, because it is computed at the
same bin count."""

MIN_SAMPLE = 100
"""[RESEARCH DEFAULT — UNVALIDATED] Below this, MI estimates are dominated
by their own bias and the null is too coarse to resolve anything."""

_LN2 = Decimal(str(math.log(2)))


class InformationValueError(ValueError):
    """Raised when a measurement is not well posed."""


def quantile_bins(values: list[Decimal], *, bins: int = BINS) -> list[int]:
    """Assign each value to an equal-frequency bin.

    Ties are kept together: a value equal to a bin edge goes to the lower
    bin, so a series with heavy ties yields fewer occupied bins rather than
    an arbitrary split. That shows up honestly as lower entropy instead of
    as spurious structure.
    """
    if bins < 2:
        raise InformationValueError("bins must be at least 2")
    if not values:
        raise InformationValueError("cannot bin an empty series")
    ordered = sorted(values)
    n = len(ordered)
    # The LAST value of each bin, not the first value of the next one:
    # with `>` as the comparison, taking the first value of the next bin
    # leaves the edge itself in the lower bin and yields 21/20/20/20/19
    # on 100 distinct values, which is not equal frequency.
    edges = [ordered[max((n * k) // bins - 1, 0)] for k in range(1, bins)]
    out: list[int] = []
    for v in values:
        index = 0
        for edge in edges:
            if v > edge:
                index += 1
        out.append(index)
    return out


def _counts(labels: list[int]) -> dict[int, int]:
    out: dict[int, int] = {}
    for label in labels:
        out[label] = out.get(label, 0) + 1
    return out


def entropy(labels: list[int]) -> Decimal:
    """Shannon entropy in bits."""
    if not labels:
        raise InformationValueError("cannot compute entropy of an empty series")
    n = Decimal(len(labels))
    total = Decimal(0)
    for count in _counts(labels).values():
        p = Decimal(count) / n
        if p > 0:
            total -= p * (p.ln() / _LN2)
    return total


def conditional_entropy(target: list[int], given: list[int]) -> Decimal:
    """`H(target | given)` in bits."""
    if len(target) != len(given):
        raise InformationValueError(
            f"series lengths differ ({len(target)} vs {len(given)}); a "
            "misaligned pair measures the association of unrelated rows"
        )
    if not target:
        raise InformationValueError("cannot condition on an empty series")
    n = Decimal(len(target))
    joint: dict[tuple[int, int], int] = {}
    for t, g in zip(target, given, strict=True):
        joint[(t, g)] = joint.get((t, g), 0) + 1
    given_counts = _counts(given)
    total = Decimal(0)
    for (_t, g), count in joint.items():
        p_joint = Decimal(count) / n
        p_conditional = Decimal(count) / Decimal(given_counts[g])
        total -= p_joint * (p_conditional.ln() / _LN2)
    return total


def mutual_information(x: list[int], y: list[int]) -> Decimal:
    """`I(X;Y) = H(X) - H(X|Y)`, in bits.

    **This estimate is biased upward and is never zero on real data.** Read
    it only against the null from `assess_information_value`.
    """
    return entropy(x) - conditional_entropy(x, y)


def _rotate(labels: list[int], offset: int) -> list[int]:
    return labels[offset:] + labels[:offset]


@dataclass(frozen=True, slots=True)
class InformationValueReport:
    """What one feature carries about one target, against its own null."""

    source: str
    feature_id: str
    n: int
    effective_sample_size: int
    target_entropy: Decimal
    mutual_information: Decimal
    conditional_entropy_reduction: Decimal
    """`I(target; feature) / H(target)` — the fraction of the target's
    uncertainty the feature removes. Scale-free, so features with different
    marginal distributions compare."""

    null_median: Decimal
    null_max: Decimal
    empirical_p: Decimal
    novelty: Decimal
    """MI in excess of the null median, floored at zero. What is left after
    subtracting what independence alone produces."""

    redundancy: Decimal
    """`I(feature; price) / H(feature)` where supplied — how much of the
    feature price already explains."""

    predictive_value: Decimal
    stability: Decimal
    confidence: str

    @property
    def is_informative(self) -> bool:
        """Empirical p at or below 0.05 **and** positive novelty. The
        conjunction, because a p alone can be achieved by a null that is
        simply narrow."""
        return self.empirical_p <= Decimal("0.05") and self.novelty > 0


def assess_information_value(
    feature_values: list[Decimal],
    target_values: list[Decimal],
    *,
    source: str,
    feature_id: str,
    rotations: int = 200,
    overlap: int = 1,
    bins: int = BINS,
    price_values: list[Decimal] | None = None,
    stability: Decimal = Decimal(0),
) -> InformationValueReport:
    """Mutual information against a rotation null.

    **A rotation, not a shuffle.** Both series are autocorrelated — a
    yield curve and a return series both are — and an i.i.d. shuffle
    destroys that structure, producing a null far narrower than the truth
    and a p far smaller than it should be. Rotating the target against the
    feature preserves each series' own autocorrelation and destroys only
    their alignment, which is the single thing under test.
    """
    if len(feature_values) != len(target_values):
        raise InformationValueError(
            f"feature has {len(feature_values)} values against "
            f"{len(target_values)} targets; a misaligned pair measures nothing"
        )
    n = len(feature_values)
    if n < MIN_SAMPLE:
        raise InformationValueError(
            f"{n} observations is below MIN_SAMPLE={MIN_SAMPLE}; an MI estimate "
            "on fewer is dominated by its own upward bias"
        )
    if overlap < 1:
        raise InformationValueError("overlap must be at least 1")
    if rotations < 20:
        raise InformationValueError(
            "at least 20 rotations are needed for an empirical p below 0.05 "
            "to be expressible at all"
        )

    f_bins = quantile_bins(feature_values, bins=bins)
    t_bins = quantile_bins(target_values, bins=bins)
    h_target = entropy(t_bins)
    observed = mutual_information(t_bins, f_bins)

    null: list[Decimal] = []
    for r in range(rotations):
        offset = (n * (r + 1)) // (rotations + 1)
        if offset == 0:
            continue
        null.append(mutual_information(_rotate(t_bins, offset), f_bins))
    if not null:
        raise InformationValueError("rotation null is empty")
    ordered_null = sorted(null)
    at_least = sum(1 for v in null if v >= observed)
    empirical_p = Decimal(1 + at_least) / Decimal(1 + len(null))
    median = ordered_null[len(ordered_null) // 2]
    novelty = max(observed - median, Decimal(0))

    redundancy = Decimal(0)
    if price_values is not None:
        if len(price_values) != n:
            raise InformationValueError("price series length differs from feature")
        p_bins = quantile_bins(price_values, bins=bins)
        h_feature = entropy(f_bins)
        if h_feature > 0:
            redundancy = mutual_information(f_bins, p_bins) / h_feature

    reduction = observed / h_target if h_target > 0 else Decimal(0)
    effective = max(1, n // overlap)
    confidence = (
        "INSUFFICIENT"
        if effective < MIN_SAMPLE
        else (
            "SUPPORTED"
            if empirical_p <= Decimal("0.05") and novelty > 0
            else "NOT_SUPPORTED"
        )
    )
    return InformationValueReport(
        source=source,
        feature_id=feature_id,
        n=n,
        effective_sample_size=effective,
        target_entropy=h_target,
        mutual_information=observed,
        conditional_entropy_reduction=reduction,
        null_median=median,
        null_max=ordered_null[-1],
        empirical_p=empirical_p,
        novelty=novelty,
        redundancy=redundancy,
        predictive_value=novelty / h_target if h_target > 0 else Decimal(0),
        stability=stability,
        confidence=confidence,
    )
