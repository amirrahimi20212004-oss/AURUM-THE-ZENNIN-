"""Can price already reconstruct this feature?

M105 tested 145 candidates built from daily OHLC and 143 died. The point of
this module is to stop the platform spending another census rediscovering
price transforms under new names: a feature that price can reconstruct is
`SYNTHETIC`, and its expected value is already known.

**The trap this module is built around.** The obvious test — condition the
feature on several price predictors and see how much of its entropy
survives — fails badly in exactly the direction that flatters. Jointly
binning three price predictors at five bins each gives 125 cells; on 500
observations that is four per cell, and the conditional entropy collapses
toward zero whether or not price explains anything. A naive implementation
would classify every feature `SYNTHETIC` and quietly stop the programme.

So recoverability is measured **against its own rotation null**. The
dimensionality bias is present in the null by construction and cancels:
what remains is the excess of the observed reconstruction over what the
same binning produces when the alignment is destroyed.

Both directions are reported, because they are different questions and
their entropies differ. Price explaining the feature is what decides
`SYNTHETIC`; the feature explaining price is reported alongside so that a
feature which is *not* recoverable but also carries nothing is visible as
such rather than promoted for being merely exotic.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.feature.information_value import (
    BINS,
    MIN_SAMPLE,
    InformationValueError,
    conditional_entropy,
    entropy,
    quantile_bins,
)
from aurum_core.feature.models import Recoverability

SYNTHETIC_THRESHOLD = Decimal("0.5")
"""[RESEARCH DEFAULT — UNVALIDATED] Excess reconstruction at or above which
a feature is `SYNTHETIC`: price removes at least half of the feature's
entropy beyond what the null removes. A round number, disclosed as one and
fixed before any feature was measured."""


def _joint(labels: list[list[int]]) -> list[int]:
    """Collapse several binned series into one joint label per row."""
    if not labels:
        raise InformationValueError("cannot form a joint label from no series")
    length = len(labels[0])
    if any(len(series) != length for series in labels):
        raise InformationValueError(
            "price predictor series have different lengths; a misaligned "
            "predictor block attributes feature values to the wrong days"
        )
    out: list[int] = []
    for i in range(length):
        code = 0
        for series in labels:
            code = code * (max(series) + 1) + series[i]
        out.append(code)
    return out


@dataclass(frozen=True, slots=True)
class RecoverabilityReport:
    """How much of a feature price already contains."""

    feature_id: str
    n: int
    price_predictors: int
    joint_cells: int
    """How many distinct price states the conditioning produced. When this
    approaches `n`, the estimate is dominated by sparsity — which the null
    absorbs, and which this field makes visible anyway."""

    price_explains_feature: Decimal
    feature_explains_price: Decimal
    null_median: Decimal
    excess: Decimal
    """Observed reconstruction minus the null median. The number that
    decides the verdict, and the only one free of the dimensionality bias."""

    empirical_p: Decimal
    verdict: Recoverability
    reason: str


def assess_recoverability(
    feature_values: list[Decimal],
    price_predictors: dict[str, list[Decimal]],
    *,
    feature_id: str,
    rotations: int = 200,
    bins: int = BINS,
) -> RecoverabilityReport:
    """Classify a feature as NOVEL, PARTIAL or SYNTHETIC.

    `price_predictors` is a block of series derived from OHLC alone —
    trailing returns, realised range, and so on. What matters is that every
    one of them is something M105 already had.
    """
    n = len(feature_values)
    if n < MIN_SAMPLE:
        raise InformationValueError(
            f"{n} observations is below MIN_SAMPLE={MIN_SAMPLE}"
        )
    if not price_predictors:
        raise InformationValueError(
            "recoverability needs at least one price predictor; with none, "
            "every feature would be trivially NOVEL"
        )
    if rotations < 20:
        raise InformationValueError("at least 20 rotations are needed")

    f_bins = quantile_bins(feature_values, bins=bins)
    p_blocks = [
        quantile_bins(series, bins=bins)
        for _name, series in sorted(price_predictors.items())
    ]
    p_joint = _joint(p_blocks)

    h_feature = entropy(f_bins)
    h_price = entropy(p_joint)
    if h_feature <= 0:
        return RecoverabilityReport(
            feature_id=feature_id,
            n=n,
            price_predictors=len(p_blocks),
            joint_cells=len(set(p_joint)),
            price_explains_feature=Decimal(0),
            feature_explains_price=Decimal(0),
            null_median=Decimal(0),
            excess=Decimal(0),
            empirical_p=Decimal(1),
            verdict="UNKNOWN",
            reason="the feature is constant; it carries no entropy to explain",
        )

    observed = (h_feature - conditional_entropy(f_bins, p_joint)) / h_feature
    reverse = (
        (h_price - conditional_entropy(p_joint, f_bins)) / h_price
        if h_price > 0
        else Decimal(0)
    )

    null: list[Decimal] = []
    for r in range(rotations):
        offset = (n * (r + 1)) // (rotations + 1)
        if offset == 0:
            continue
        rotated = f_bins[offset:] + f_bins[:offset]
        h_rotated = entropy(rotated)
        if h_rotated > 0:
            null.append((h_rotated - conditional_entropy(rotated, p_joint)) / h_rotated)
    if not null:
        raise InformationValueError("rotation null is empty")
    ordered = sorted(null)
    median = ordered[len(ordered) // 2]
    excess = observed - median
    at_least = sum(1 for v in null if v >= observed)
    empirical_p = Decimal(1 + at_least) / Decimal(1 + len(null))

    verdict: Recoverability
    if empirical_p > Decimal("0.05"):
        verdict = "NOVEL"
        reason = (
            f"price reconstructs no more of this feature than a rotated copy "
            f"does (empirical p={empirical_p:.4f}); the apparent reconstruction "
            f"of {observed:.3f} is the binning's own bias, which the null "
            f"reproduces at {median:.3f}"
        )
    elif excess >= SYNTHETIC_THRESHOLD:
        verdict = "SYNTHETIC"
        reason = (
            f"price removes {excess:.3f} of the feature's entropy beyond the "
            f"null — at or above the {SYNTHETIC_THRESHOLD} threshold. M105 "
            f"already measured what price-derived information is worth"
        )
    else:
        verdict = "PARTIAL"
        reason = (
            f"price explains significantly more than chance (p={empirical_p:.4f}) "
            f"but only {excess:.3f} of the feature's entropy beyond the null, "
            f"below the {SYNTHETIC_THRESHOLD} threshold"
        )
    return RecoverabilityReport(
        feature_id=feature_id,
        n=n,
        price_predictors=len(p_blocks),
        joint_cells=len(set(p_joint)),
        price_explains_feature=observed,
        feature_explains_price=reverse,
        null_median=median,
        excess=excess,
        empirical_p=empirical_p,
        verdict=verdict,
        reason=reason,
    )
