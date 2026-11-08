"""Statistics: day-block bootstrap, controls, Holm, Wilson."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from engine import ENTRY_FIRST, ENTRY_LAST, Market


def wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return (math.nan, math.nan, math.nan)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return p, c - h, c + h


def block_bootstrap_mean(r: np.ndarray, s: np.ndarray, n_boot=2000, seed=7):
    if len(r) == 0:
        return math.nan, math.nan, math.nan
    rng = np.random.default_rng(seed)
    days, inv = np.unique(s, return_inverse=True)
    sums = np.bincount(inv, weights=r)
    cnts = np.bincount(inv)
    idx = rng.integers(0, len(days), size=(n_boot, len(days)))
    means = sums[idx].sum(1) / cnts[idx].sum(1)
    return float(r.mean()), float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))


def norm_sf(z: float) -> float:
    return 0.5 * math.erfc(z / math.sqrt(2))


def control_test(m: Market, trades: pd.DataFrame, sim, kind: str, reps=200, seed=11, **kw):
    """Null distribution of the mean R for matched random controls.

    C-rand: same session, uniform entry bar in the entry window, random direction.
    C-time: same entry bar and direction, random other tradeable session of the same split."""
    rng = np.random.default_rng(seed + (0 if kind == "rand" else 1))
    n = len(trades)
    if n == 0:
        return dict(ctrl_mean=math.nan, ctrl_sd=math.nan, z=math.nan, p=math.nan, p_rank=math.nan)
    s = np.repeat(trades.s.values, reps)
    if kind == "rand":
        k = rng.integers(ENTRY_FIRST, ENTRY_LAST + 1, size=n * reps)
        d = rng.choice([-1, 1], size=n * reps)
    else:
        k = np.repeat(trades.k.values, reps)
        d = np.repeat(trades.dir.values, reps)
        pool = {sp: np.flatnonzero(m.tradeable & (m.split == sp)) for sp in np.unique(m.split)}
        sp_of = m.split[s]
        s = s.copy()
        for sp in np.unique(sp_of):
            sel = sp_of == sp
            s[sel] = rng.choice(pool[sp], size=sel.sum())
    out = sim(m, s, k, d, **kw)
    rep_means = out["r"].reshape(n, reps).mean(axis=0)
    mu, sd = rep_means.mean(), rep_means.std(ddof=1)
    obs = trades.r.mean()
    z = (obs - mu) / sd if sd > 0 else math.nan
    p_rank = (1 + (rep_means >= obs).sum()) / (reps + 1)
    ev = out["event"]
    res = ev[ev >= 0]
    return dict(ctrl_mean=float(mu), ctrl_sd=float(sd), z=float(z), p=norm_sf(z), p_rank=float(p_rank),
                ctrl_p1r=float(res.mean()) if len(res) else math.nan)


def holm(pvals: dict[str, float]) -> dict[str, float]:
    items = sorted((p, k) for k, p in pvals.items() if not math.isnan(p))
    m = len(items)
    adj, running = {}, 0.0
    for i, (p, k) in enumerate(items):
        running = max(running, min(1.0, (m - i) * p))
        adj[k] = running
    for k, p in pvals.items():
        adj.setdefault(k, math.nan)
    return adj


def summarize(trades: pd.DataFrame) -> dict:
    n = len(trades)
    if n == 0:
        return dict(n=0)
    ev = trades.event.values
    res = ev[ev >= 0]
    p, lo, hi = wilson(int(res.sum()), len(res))
    mean, mlo, mhi = block_bootstrap_mean(trades.r.values, trades.s.values)
    reasons = trades.reason.value_counts(normalize=True).round(3).to_dict()
    return dict(n=n, sessions=int(trades.s.nunique()), mean_r=mean, ci_lo=mlo, ci_hi=mhi,
                total_r=float(trades.r.sum()), win_rate=float((trades.r > 0).mean()),
                p1r=p, p1r_lo=lo, p1r_hi=hi, unresolved=float((ev < 0).mean()), reasons=reasons)
