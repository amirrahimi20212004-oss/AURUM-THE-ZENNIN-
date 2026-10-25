"""Time-series-appropriate uncertainty and multiple-testing controls.

* Circular block bootstrap for the mean trade R (trades cluster in
  regimes; an i.i.d. bootstrap would understate the uncertainty).
* Holm and Benjamini-Hochberg adjustments across every trial counted in
  the trial ledger — not just the ones that looked good.
* Deflated Sharpe ratio (Bailey & López de Prado, 2014): the probability
  the best observed Sharpe exceeds what the maximum of N unskilled
  trials would produce.

Seeds are explicit and recorded with every result.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Sequence
from dataclasses import dataclass
from statistics import NormalDist

import numpy as np

_NORMAL = NormalDist()
EULER_GAMMA = 0.5772156649015329


@dataclass(frozen=True, slots=True)
class BootstrapResult:
    mean: float
    ci_low: float
    ci_high: float
    p_value_le_zero: float
    """One-sided: share of the null-centred bootstrap distribution at or
    above the observed mean — small means the mean is unlikely under 0."""
    block_length: int
    n_resamples: int
    seed: int


def block_length_for(n: int) -> int:
    return max(1, math.floor(math.pow(n, 1.0 / 3.0) + 0.5))


def circular_block_bootstrap(
    x: Sequence[float] | np.ndarray,
    *,
    n_resamples: int = 2000,
    seed: int = 0,
    alpha: float = 0.05,
    block_length: int | None = None,
) -> BootstrapResult | None:
    data = np.asarray(x, dtype=np.float64)
    data = data[np.isfinite(data)]
    n = len(data)
    if n < 5:
        return None
    block = block_length or block_length_for(n)
    rng = np.random.Generator(np.random.PCG64(seed))
    n_blocks = math.ceil(n / block)
    starts = rng.integers(0, n, size=(n_resamples, n_blocks))
    offsets = np.arange(block)
    idx = (starts[:, :, None] + offsets[None, None, :]).reshape(n_resamples, -1)[
        :, :n
    ] % n
    means = data[idx].mean(axis=1)
    observed = float(data.mean())
    centred = means - means.mean()
    p = float((1 + np.count_nonzero(centred >= observed)) / (n_resamples + 1))
    lo, hi = np.quantile(means, [alpha / 2, 1 - alpha / 2])
    return BootstrapResult(observed, float(lo), float(hi), p, block, n_resamples, seed)


def holm(p_values: Sequence[float]) -> list[float]:
    m = len(p_values)
    order = sorted(range(m), key=lambda i: p_values[i])
    adjusted = [0.0] * m
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * p_values[i]))
        adjusted[i] = running
    return adjusted


def benjamini_hochberg(p_values: Sequence[float]) -> list[float]:
    m = len(p_values)
    if m == 0:
        return []
    order = sorted(range(m), key=lambda i: p_values[i], reverse=True)
    adjusted = [0.0] * m
    running = 1.0
    for rank_from_top, i in enumerate(order):
        rank = m - rank_from_top
        running = min(running, p_values[i] * m / rank)
        adjusted[i] = min(1.0, running)
    return adjusted


def expected_max_sharpe(n_trials: int, sharpe_variance: float) -> float:
    """E[max SR] of `n_trials` unskilled strategies (SR true = 0)."""
    if n_trials <= 1:
        return 0.0
    sd = math.sqrt(max(sharpe_variance, 0.0))
    a = _NORMAL.inv_cdf(1.0 - 1.0 / n_trials)
    b = _NORMAL.inv_cdf(1.0 - 1.0 / (n_trials * math.e))
    return sd * ((1.0 - EULER_GAMMA) * a + EULER_GAMMA * b)


def deflated_sharpe(
    returns: Sequence[float] | np.ndarray,
    *,
    n_trials: int,
    trial_sharpe_variance: float | None = None,
) -> dict[str, float] | None:
    """DSR on per-observation (non-annualised) Sharpe. `trial_sharpe_
    variance` is the variance of Sharpe across all trials; when unknown,
    the asymptotic 1/T variance of an unskilled Sharpe is used (which is
    *less* conservative than an empirical estimate from many trials)."""
    x = np.asarray(returns, dtype=np.float64)
    x = x[np.isfinite(x)]
    t = len(x)
    if t < 10 or x.std(ddof=1) == 0:
        return None
    sr = float(x.mean() / x.std(ddof=1))
    z = (x - x.mean()) / x.std()
    skew = float(np.mean(z**3))
    kurt = float(np.mean(z**4))
    var = trial_sharpe_variance if trial_sharpe_variance is not None else 1.0 / (t - 1)
    sr0 = expected_max_sharpe(n_trials, var)
    denom = 1.0 - skew * sr + (kurt - 1.0) / 4.0 * sr * sr
    if denom <= 0:
        return None
    stat = (sr - sr0) * math.sqrt(t - 1) / math.sqrt(denom)
    return {
        "sharpe_per_trade": sr,
        "sr0_expected_max_of_trials": sr0,
        "n_trials": float(n_trials),
        "deflated_sharpe_probability": _NORMAL.cdf(stat),
    }


def break_even_multiplier(points: Sequence[tuple[float, float | None]]) -> float | None:
    """Cost multiplier at which mean R crosses zero, by linear
    interpolation over (multiplier, mean R) points. None if it never
    crosses inside the tested range (reported with the range)."""
    pts = sorted((m, r) for m, r in points if r is not None)
    for (m0, r0), (m1, r1) in itertools.pairwise(pts):
        if r0 > 0 >= r1 and r0 != r1:
            return m0 + (m1 - m0) * r0 / (r0 - r1)
    return None


def permutation_p_value(observed: float, null_values: Sequence[float]) -> float | None:
    vals = [v for v in null_values if v is not None and math.isfinite(v)]
    if not vals:
        return None
    return (1 + sum(v >= observed for v in vals)) / (len(vals) + 1)
