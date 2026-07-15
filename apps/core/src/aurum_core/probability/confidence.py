"""The Confidence Engine (Milestone 18 "CONFIDENCE ENGINE"): a
deterministic interval around every Bayesian probability estimate.
"Wide interval when sample size is low. Narrow interval when evidence
is strong. Confidence must decrease when evidence quality decreases."

**Method — a normal approximation to the Beta posterior**, not an
exact Beta quantile: `probability.bayesian.compute_posterior_variance`
gives the Beta posterior's exact variance in closed form, but its
exact quantiles require numerically inverting the incomplete Beta
function — an iterative root-find this platform's "no ML, no
optimisation, no randomness" numeric-arithmetic discipline (ADR-0003/
ADR-0010: closed-form `Decimal` arithmetic only) does not admit.
Instead, `mean ± z * sqrt(variance)` (the standard normal
approximation to a distribution given its own mean and variance) is
used — accurate when `alpha + beta` is not tiny, which is guaranteed
here since `confidence_interval` is only ever populated (`probability.
engine`) once the group already clears `probability.validation.
MIN_SAMPLE_SIZE_FOR_PROBABILITY` (30 resolved observations), the same
regime this platform's other normal-approximation-based statistics
(e.g. `research.metrics`'s bootstrap `z`-based intervals) already
operate in. This is a disclosed approximation, not an exact interval.

**Why it narrows with sample size**: `compute_posterior_variance`'s own
formula divides by `(alpha + beta + 1)`, which grows with every
resolved observation — no separate heuristic is needed for "wide when
sample size is low, narrow when strong."

**Why it widens with poor calibration**: `calibration_error`
(`edge.calibration.compute_calibration_error` — how far the stated
probability was from what actually happened) inflates the variance
before the interval is built: `variance * (1 + calibration_error)`.
This is this module's own definition (mirroring `edge.metrics`'s own
disclosed "arbitrary but fixed, documented" composite-score
convention, e.g. `compute_consistency_score`) — a poorly-calibrated
history should not be treated as if it earned as narrow an interval as
an equally-sized, well-calibrated one, but no external standard fixes
the exact inflation factor, so the simplest, monotonic, disclosed
choice (`1 + calibration_error`, which is always `>= 1` since
`calibration_error >= 0`) is used rather than an unexplained constant.
"""

from __future__ import annotations

from decimal import Decimal

from aurum_core.probability.bayesian import (
    compute_posterior_mean,
    compute_posterior_variance,
)
from aurum_core.probability.models import BetaPosterior, ConfidenceInterval

CONFIDENCE_INTERVAL_Z_SCORE = Decimal("1.959963985")
"""The standard normal distribution's 97.5th percentile — the
textbook constant for a two-sided ~95% interval (`docs/27` VG-07 uses
the identical `0.95` confidence level for its own, differently-shaped
bootstrap interval). A fixed, standard statistical convention, not a
value fit to any observed data."""

DEFAULT_CONFIDENCE_LEVEL = Decimal("0.95")


def compute_confidence_interval(
    posterior: BetaPosterior,
    *,
    calibration_error: Decimal | None = None,
    z: Decimal = CONFIDENCE_INTERVAL_Z_SCORE,
    confidence_level: Decimal = DEFAULT_CONFIDENCE_LEVEL,
) -> ConfidenceInterval:
    """`mean +/- z * sqrt(variance)`, clamped to `[0, 1]` (a probability
    can never leave that range, even though the normal approximation
    itself is unbounded). `variance` is inflated by `(1 +
    calibration_error)` first when a calibration error is supplied —
    see module docstring "Why it widens with poor calibration"."""
    mean = compute_posterior_mean(posterior)
    variance = compute_posterior_variance(posterior)
    if calibration_error is not None:
        variance = variance * (Decimal(1) + calibration_error)
    half_width = z * variance.sqrt()
    lower = max(Decimal(0), mean - half_width)
    upper = min(Decimal(1), mean + half_width)
    return ConfidenceInterval(
        lower=lower, upper=upper, confidence_level=confidence_level
    )
