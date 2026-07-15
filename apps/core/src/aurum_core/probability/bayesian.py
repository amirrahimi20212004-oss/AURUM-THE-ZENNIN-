"""Deterministic Bayesian updating (Milestone 18 "BAYESIAN UPDATING").
A closed-form Beta-Binomial conjugate model — no ML, no optimisation,
no randomness, no numerical fitting anywhere in this module. Every
equation is stated in this docstring, once, and used nowhere else in a
different form.

**The model.** A trade's outcome (restricted to `"win"`/`"loss"` —
`"breakeven"`/`"unresolved"` excluded, identical to `edge.calibration`'s
own binary-target convention, since a 0/1 Bernoulli target has no
honest encoding for "exactly broke even" or "not yet resolved") is
modelled as one Bernoulli trial with unknown win probability `p`. The
Beta distribution is the conjugate prior for a Bernoulli/Binomial
likelihood, which is *why* it is used here — not a hyperparameter
search, a fixed textbook fact of exponential-family conjugacy:

```
Prior:      p ~ Beta(alpha_0, beta_0)
Likelihood: wins ~ Binomial(n, p),  n = wins + losses
Posterior:  p | data ~ Beta(alpha_0 + wins, beta_0 + losses)
```

**Prior choice**: `alpha_0 = beta_0 = 1` — the uniform distribution
over `[0, 1]`, i.e. Laplace's rule of succession. This is a standard,
maximally non-informative textbook default (not the only defensible
choice — Jeffreys' `Beta(0.5, 0.5)` is a common alternative) chosen for
being the simplest, most conservative starting point that favours
neither a win nor a loss before any evidence arrives; it is not fit to,
or derived from, this platform's own trade data (mirroring every other
`[RESEARCH DEFAULT — UNVALIDATED]` constant already disclosed elsewhere
in this codebase, e.g. `docs/27`'s VG-xx register).

**Posterior mean** (point estimate of `p`, `probability.confidence`'s
input): `alpha / (alpha + beta)` — the standard Beta-distribution mean.

**Posterior variance** (closed form, no quantile function needed):
`(alpha * beta) / ((alpha + beta)^2 * (alpha + beta + 1))` — the
standard Beta-distribution variance formula.

**Incremental updating** ("historical observations update probability
estimates; new evidence changes posterior probabilities"): conjugate
updating is associative — updating a prior with observations `{A, B}`
in one call produces the identical posterior as updating with `A`
first, then updating that result with `B` (`alpha`/`beta` are sums of
independent win/loss counts either way). `update_posterior` exploits
this directly: it never restarts from the original prior, it adds the
new batch's wins/losses onto whatever posterior it is given.
"""

from __future__ import annotations

from decimal import Decimal

from aurum_core.edge import EdgeObservation
from aurum_core.probability.models import BetaPosterior

PRIOR_ALPHA = Decimal("1")
PRIOR_BETA = Decimal("1")
"""Laplace's rule of succession (`Beta(1, 1)`, uniform over `[0, 1]`) —
see module docstring "Prior choice"."""

_RESOLVED_BINARY_OUTCOMES = frozenset({"win", "loss"})
"""Identical restriction to `edge.calibration`'s own binary-target
convention (that module's `_RESOLVED_OUTCOMES`, not importable directly
since it is private) — a Bernoulli/Binomial model has no honest
encoding for `"breakeven"` or `"unresolved"`."""


def count_wins_and_losses(observations: list[EdgeObservation]) -> tuple[int, int]:
    """The Binomial likelihood's `(wins, losses)` sufficient statistic
    — the only fact the Beta-Binomial model needs out of the raw
    observation list; every other field on `EdgeObservation` is
    irrelevant to this particular computation."""
    wins = sum(1 for o in observations if o.outcome == "win")
    losses = sum(1 for o in observations if o.outcome == "loss")
    return wins, losses


def compute_beta_posterior(
    observations: list[EdgeObservation],
    *,
    prior_alpha: Decimal = PRIOR_ALPHA,
    prior_beta: Decimal = PRIOR_BETA,
) -> BetaPosterior:
    """Computes the posterior directly from a full observation list —
    equivalent to calling `update_posterior` once from
    `BetaPosterior(alpha=prior_alpha, beta=prior_beta)` (see module
    docstring "Incremental updating"; a dedicated test proves the
    equivalence)."""
    wins, losses = count_wins_and_losses(observations)
    return BetaPosterior(
        alpha=prior_alpha + Decimal(wins), beta=prior_beta + Decimal(losses)
    )


def update_posterior(
    prior: BetaPosterior, observations: list[EdgeObservation]
) -> BetaPosterior:
    """Updates an *already-computed* posterior with a new batch of
    observations — `alpha_new = alpha_old + wins`, `beta_new =
    beta_old + losses`. Never recomputes from the original prior; this
    is what makes "new evidence changes posterior probabilities" a
    genuine update rather than a full recomputation each time."""
    wins, losses = count_wins_and_losses(observations)
    return BetaPosterior(
        alpha=prior.alpha + Decimal(wins), beta=prior.beta + Decimal(losses)
    )


def compute_posterior_mean(posterior: BetaPosterior) -> Decimal:
    """`alpha / (alpha + beta)` — the Beta distribution's mean; the
    Bayesian point estimate of the win probability."""
    return posterior.alpha / (posterior.alpha + posterior.beta)


def compute_posterior_variance(posterior: BetaPosterior) -> Decimal:
    """`(alpha * beta) / ((alpha + beta)^2 * (alpha + beta + 1))` — the
    Beta distribution's variance, closed form (no numerical Beta
    quantile inversion required). Shrinks roughly as `1 / n` as
    `alpha + beta` grows, which is exactly why `probability.confidence`
    derives a narrower interval from more evidence without any extra,
    separately-tuned heuristic."""
    total = posterior.alpha + posterior.beta
    return (posterior.alpha * posterior.beta) / (total**2 * (total + 1))
