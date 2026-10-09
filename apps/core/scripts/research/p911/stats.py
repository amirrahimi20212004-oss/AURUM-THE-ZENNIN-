"""P911 statistics — dependence-aware inference, multiplicity, states.

* Date-clustered mean and SE: trades on the same calendar date (across
  instruments) are one cluster, because index CFDs on one day share the
  market's move.
* Month-block bootstrap: calendar months resampled with replacement
  (2,000 draws, fixed seed); keeps within-month dependence.
* Holm step-down over the preregistered primary tests.
* Evidence states assigned by `status()`, a pure function of the
  frozen criteria in 03-preregistration.md.
"""

from __future__ import annotations

import math
import random
from statistics import NormalDist

Z = NormalDist()
MEE = 0.02                      # minimum economically meaningful effect, R
ALPHA = 0.05


def clustered(trades, key="r"):
    """mean, clustered SE, t, one-sided p, n trades, n clusters."""
    n = len(trades)
    if n < 2:
        return {"mean": None, "se": None, "t": None, "p": None, "n": n, "clusters": 0}
    m = sum(t[key] for t in trades) / n
    by = {}
    for t in trades:
        by[t["date"]] = by.get(t["date"], 0.0) + (t[key] - m)
    g = len(by)
    var = sum(v * v for v in by.values()) / (n * n) * (g / (g - 1) if g > 1 else 1)
    se = math.sqrt(var)
    tt = m / se if se > 0 else 0.0
    return {"mean": m, "se": se, "t": tt, "p": 1 - Z.cdf(tt), "n": n, "clusters": g}


def block_bootstrap(trades, key="r", reps=2000, seed=911):
    if len(trades) < 2:
        return None
    months = {}
    for t in trades:
        months.setdefault(t["date"][:7], []).append(t[key])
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


def holm(pvals):
    """{name: p} -> {name: adjusted p} (Holm step-down, monotone)."""
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    k, out, run = len(items), {}, 0.0
    for i, (name, p) in enumerate(items):
        run = max(run, min(1.0, (k - i) * p))
        out[name] = run
    return out


def drawdown(trades, key="r"):
    """Max drawdown (R) and its duration (trading dates) of the equal-weight
    cumulative R path, trades summed by date in date order."""
    by = {}
    for t in trades:
        by[t["date"]] = by.get(t["date"], 0.0) + t[key]
    eq = peak = mdd = 0.0
    dur = cur = 0
    for d in sorted(by):
        eq += by[d]
        if eq >= peak:
            peak, cur = eq, 0
        else:
            cur += 1
            dur = max(dur, cur)
        mdd = max(mdd, peak - eq)
    return {"max_dd_R": mdd, "max_dd_dates": dur}


def describe(trades, key="r"):
    xs = sorted(t[key] for t in trades)
    n = len(xs)
    if not n:
        return {}
    wins = [x for x in xs if x > 0]
    losses = [x for x in xs if x <= 0]
    return {"n": n, "mean": sum(xs) / n, "median": xs[n // 2],
            "win_rate": len(wins) / n,
            "payoff": (sum(wins) / len(wins)) / abs(sum(losses) / len(losses))
            if wins and losses and sum(losses) else None,
            "p01": xs[int(0.01 * n)], "min": xs[0], "max": xs[-1],
            "mean_ex_top1pct": sum(xs[: n - max(1, n // 100)]) / (n - max(1, n // 100))
            if n > 100 else None,
            "hold_bars_mean": sum(t["bars"] for t in trades) / n,
            **drawdown(trades, key)}


def mde(se, alpha=ALPHA, power=0.80):
    return (Z.inv_cdf(1 - alpha) + Z.inv_cdf(power)) * se if se else None


def status(c):
    """Evidence state from the frozen criteria. `c` holds:
    leak_ok, dv (disc+val pooled clustered dict), disc_holm, val_holm,
    hold (clustered dict or None), cons_dv_mean, cons_hold_mean,
    rand_p, shift_t, shift_mean, robust_share, inst_positive,
    ex_top_mean, dv_ci (bootstrap)."""
    if not c["leak_ok"]:
        return "INVALID IMPLEMENTATION", "leakage or timestamp test failed"
    dv = c["dv"]
    if dv["mean"] is None or dv["mean"] <= 0:
        return "REJECTED", "pooled discovery+validation net mean <= 0"
    stat_ok = c["disc_holm"] < ALPHA and c["val_holm"] < ALPHA
    if not stat_ok:
        hi = dv["mean"] + 1.96 * dv["se"]
        if hi >= MEE:
            return "INCONCLUSIVE", ("positive point estimate but discovery or validation "
                                    "fails Holm; the 95% interval still admits +0.02 R")
        return "REJECTED", "fails Holm and the 95% interval excludes +0.02 R"
    fails = []
    if dv["mean"] < MEE:
        fails.append("disc+val net mean below +0.02 R")
    if c["rand_p"] >= ALPHA:
        fails.append("random-direction control comparable")
    if c["shift_t"] >= 2 or c["shift_mean"] >= 0.5 * dv["mean"]:
        fails.append("day-shifted control explains >= half")
    if c["robust_share"] < 2 / 3:
        fails.append("positive in < 2/3 of perturbation cells")
    if not c["inst_positive"]:
        fails.append("not positive on every primary instrument")
    if c["ex_top_mean"] is None or c["ex_top_mean"] <= 0:
        fails.append("depends on the top 1% of trades")
    if c["cons_dv_mean"] <= 0:
        fails.append("conservative costs erase the effect")
    h = c["hold"]
    if h is None:
        return "EXPLORATORY PROMISE", "passed pre-holdout gates; holdout not run: " + "; ".join(fails)
    if h["mean"] is None or h["mean"] <= 0 or h["p"] >= ALPHA:
        fails.append("holdout not positive at one-sided p < 0.05")
    if c["cons_hold_mean"] is None or c["cons_hold_mean"] <= 0:
        fails.append("conservative costs erase the holdout effect")
    if fails:
        return "REJECTED", "; ".join(fails)
    return "VALIDATED RESEARCH CANDIDATE", "all preregistered gates passed"
