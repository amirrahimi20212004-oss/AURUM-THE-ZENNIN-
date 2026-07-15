"""Statistical building blocks (Milestone 18 ENGINE REQUIREMENTS).
Every trading-outcome statistic here (Expected R Multiple, Expected
Drawdown, Expected Profit Factor, Expected Payoff Ratio) is `edge.
metrics`'s own already-implemented formula, reused directly — see
`probability.models.ProbabilityEstimate`'s `expected_*` properties,
which read these values off the embedded `edge_metrics`/`calibration`
objects rather than recomputing them a second time here. This module's
own, genuinely new content is the frequentist win/loss rate helpers
`probability.bayesian`'s Beta-Binomial model is compared against
(`probability.calibration`'s calibration-drift functions already do
this comparison for *stated* probabilities; these two functions do it
for the *realised* win rate)."""

from __future__ import annotations

from decimal import Decimal

from aurum_core.edge import EdgeObservation, compute_observed_win_rate


def compute_frequentist_win_rate(
    observations: list[EdgeObservation],
) -> Decimal | None:
    """The plain, unsmoothed observed win rate — `edge.calibration.
    compute_observed_win_rate`, reused directly (wins / (wins +
    losses), breakeven/unresolved excluded). This is the frequentist
    quantity `probability.bayesian`'s posterior mean is a Bayesian
    alternative to, not a replacement for — both are exposed so a
    reader can see how much the prior shifted the estimate."""
    return compute_observed_win_rate(observations)


def compute_frequentist_loss_rate(
    observations: list[EdgeObservation],
) -> Decimal | None:
    """`1 - win_rate` — the complement identity holds exactly because
    `compute_observed_win_rate`'s own denominator is binary
    (win-or-loss only, breakeven/unresolved excluded), so a loss rate
    computed independently would necessarily equal this by
    construction; deriving it here instead of recomputing avoids two
    code paths that could only ever agree or both be wrong together.
    `None` when the win rate itself is `None` (no resolved observations
    at all)."""
    win_rate = compute_observed_win_rate(observations)
    if win_rate is None:
        return None
    return Decimal(1) - win_rate
