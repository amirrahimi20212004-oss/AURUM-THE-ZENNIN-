"""AREE statistics: dependence-aware inference for conditional effects.

* Clusters are calendar dates: SPY and QQQ on one day are one bet.
* `cell_diff`: mean(in-cell) - mean(out-of-cell) from the regression
  r = a + b * 1[in cell], with a CR1 cluster-robust (date) variance.
* `random_abstention`: the matched null for a filter. Keep the same number
  of trades the policy keeps, chosen at random; p = P(random >= policy).
  A filter that cannot beat random thinning has shown nothing.
* Holm step-down and month-block bootstrap as in P911.
"""

from __future__ import annotations

import math
import random
from statistics import NormalDist

Z = NormalDist()


def clustered(rs: list[float], dates: list[str]) -> dict[str, float | int | None]:
    n = len(rs)
    if n < 2:
        return {
            "mean": None,
            "se": None,
            "t": None,
            "p_one": None,
            "n": n,
            "clusters": 0,
        }
    m = sum(rs) / n
    by: dict[str, float] = {}
    for r, d in zip(rs, dates, strict=True):
        by[d] = by.get(d, 0.0) + (r - m)
    g = len(by)
    var = sum(x * x for x in by.values()) / (n * n) * (g / (g - 1) if g > 1 else 1)
    se = math.sqrt(var)
    t = m / se if se > 0 else 0.0
    return {"mean": m, "se": se, "t": t, "p_one": 1 - Z.cdf(t), "n": n, "clusters": g}


def cell_diff(
    rs: list[float], dates: list[str], inc: list[bool]
) -> dict[str, float | int | None]:
    """OLS r = a + b*1[in], CR1 date-clustered SE of b (pure Python, 2x2)."""
    n = len(rs)
    n1 = sum(1 for x in inc if x)
    if n1 < 2 or n1 > n - 2:
        return {"diff": None, "se": None, "t": None, "p_two": None, "n_in": n1}
    m1 = sum(r for r, x in zip(rs, inc, strict=True) if x) / n1
    m0 = sum(r for r, x in zip(rs, inc, strict=True) if not x) / (n - n1)
    b = m1 - m0
    det = n * n1 - n1 * n1
    inv = ((n1 / det, -n1 / det), (-n1 / det, n / det))  # (X'X)^-1
    groups: dict[str, list[float]] = {}
    for r, d, x in zip(rs, dates, inc, strict=True):
        e = r - (m1 if x else m0)
        u = groups.setdefault(d, [0.0, 0.0])
        u[0] += e
        u[1] += e if x else 0.0
    meat = [[0.0, 0.0], [0.0, 0.0]]
    for u in groups.values():
        for i in range(2):
            for j in range(2):
                meat[i][j] += u[i] * u[j]
    g = len(groups)
    adj = g / (g - 1) * (n - 1) / (n - 2)
    # second row of inv @ meat @ inv, element [1][1]
    row = [inv[1][0] * meat[0][k] + inv[1][1] * meat[1][k] for k in range(2)]
    var = adj * (row[0] * inv[0][1] + row[1] * inv[1][1])
    se = math.sqrt(var) if var > 0 else 0.0
    t = b / se if se > 0 else 0.0
    return {"diff": b, "se": se, "t": t, "p_two": 2 * (1 - Z.cdf(abs(t))), "n_in": n1}


def holm(pvals: dict[str, float]) -> dict[str, float]:
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    k, out, run = len(items), {}, 0.0
    for i, (name, p) in enumerate(items):
        run = max(run, min(1.0, (k - i) * p))
        out[name] = run
    return out


def random_abstention(
    rs: list[float], keep: list[bool], reps: int = 2000, seed: int = 2026
) -> dict[str, float]:
    n_keep = sum(keep)
    pol = sum(r for r, k in zip(rs, keep, strict=True) if k) / n_keep
    rng = random.Random(seed)
    idx = list(range(len(rs)))
    ge = 0
    for _ in range(reps):
        m = sum(rs[i] for i in rng.sample(idx, n_keep)) / n_keep
        ge += m >= pol
    return {"policy_mean": pol, "p": (ge + 1) / (reps + 1)}


def block_bootstrap(
    rs: list[float], dates: list[str], reps: int = 2000, seed: int = 2026
) -> list[float] | None:
    if len(rs) < 2:
        return None
    months: dict[str, list[float]] = {}
    for r, d in zip(rs, dates, strict=True):
        months.setdefault(d[:7], []).append(r)
    blocks = list(months.values())
    rng = random.Random(seed)
    means = []
    for _ in range(reps):
        s = c = 0.0
        for _ in range(len(blocks)):
            b = blocks[rng.randrange(len(blocks))]
            s += sum(b)
            c += len(b)
        means.append(s / c)
    means.sort()
    return [means[int(0.025 * reps)], means[int(0.975 * reps) - 1]]


def max_drawdown(rs: list[float], dates: list[str]) -> float:
    by: dict[str, float] = {}
    for r, d in zip(rs, dates, strict=True):
        by[d] = by.get(d, 0.0) + r
    eq = peak = mdd = 0.0
    for d in sorted(by):
        eq += by[d]
        peak = max(peak, eq)
        mdd = max(mdd, peak - eq)
    return mdd


def mde(se: float, alpha: float = 0.05, power: float = 0.80) -> float:
    return (Z.inv_cdf(1 - alpha) + Z.inv_cdf(power)) * se
