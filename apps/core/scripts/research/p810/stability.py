"""P810 stability tools — through time, against attack, and under cost.

Everything here operates on an ordered list of per-trade R multiples and
their dates. Nothing fits, nothing selects, nothing optimises. The tests
are the standard non-parametric ones because the per-trade distribution
is a 19% chance of up to ten R against an 81% chance of minus one, and a
normal approximation on that is not credible at any window shorter than
a few hundred trades.
"""

from __future__ import annotations

import math
import random
from bisect import bisect_left
from itertools import pairwise

SEED = 20260930


def mean(v) -> float:
    v = list(v)
    return sum(v) / len(v) if v else float("nan")


def stdev(v) -> float:
    v = list(v)
    if len(v) < 2:
        return 0.0
    m = mean(v)
    return math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))


def boot_ci(v: list[float], *, seed: int = SEED, draws: int = 4000, level: float = 0.95):
    n = len(v)
    if n < 2:
        return (float("nan"), float("nan"))
    rng = random.Random(seed)
    b = sorted(mean(rng.choices(v, k=n)) for _ in range(draws))
    lo = int((1 - level) / 2 * draws)
    hi = int((1 + level) / 2 * draws) - 1
    return (b[lo], b[hi])


def buckets(rows, key) -> dict:
    out: dict[str, list] = {}
    for r in rows:
        out.setdefault(str(key(r)), []).append(r)
    return dict(sorted(out.items()))


def rolling(dates: list[str], values: list[float], months: int, *, step_months: int = 1):
    """Calendar rolling windows, stepped monthly. Dates must be sorted."""
    if not dates:
        return []
    def ym(d):
        return int(d[:4]) * 12 + int(d[5:7]) - 1
    first, last = ym(dates[0]), ym(dates[-1])
    keys = [ym(d) for d in dates]
    out = []
    start = first
    while start + months - 1 <= last:
        end = start + months
        lo = bisect_left(keys, start)
        hi = bisect_left(keys, end)
        window = values[lo:hi]
        if len(window) >= 20:
            out.append(
                {
                    "start": f"{start // 12:04d}-{start % 12 + 1:02d}",
                    "end": f"{(end - 1) // 12:04d}-{(end - 1) % 12 + 1:02d}",
                    "trades": len(window),
                    "mean": round(mean(window), 6),
                }
            )
        start += step_months
    return out


def expanding(dates: list[str], values: list[float]) -> list[dict]:
    """Expectancy on everything up to the end of each year."""
    out = []
    total = 0.0
    n = 0
    year = None
    for d, v in zip(dates, values, strict=False):
        y = d[:4]
        if year is not None and y != year:
            out.append({"through": year, "trades": n, "mean": round(total / n, 6)})
        year = y
        total += v
        n += 1
    if year is not None and n:
        out.append({"through": year, "trades": n, "mean": round(total / n, 6)})
    return out


def cusum_change_point(values: list[float], *, seed: int = SEED, perms: int = 4000) -> dict:
    """Largest departure of the running mean, with a permutation p-value.

    Distribution-free: under the null that the ordering carries no
    information, every permutation of the series is equally likely, so
    the max-CUSUM statistic's null distribution is generated directly.
    """
    n = len(values)
    if n < 40:
        return {"n": n, "testable": False}
    m = mean(values)
    s = stdev(values)
    if s <= 0:
        return {"n": n, "testable": False}

    def stat(seq):
        run = 0.0
        best = 0.0
        at = 0
        for i, x in enumerate(seq):
            run += x - m
            a = abs(run)
            if a > best:
                best, at = a, i
        return best / (s * math.sqrt(n)), at

    observed, at = stat(values)
    rng = random.Random(seed)
    shuffled = list(values)
    hits = 0
    for _ in range(perms):
        rng.shuffle(shuffled)
        if stat(shuffled)[0] >= observed:
            hits += 1
    before = values[: at + 1]
    after = values[at + 1:]
    return {
        "n": n,
        "testable": True,
        "statistic": round(observed, 4),
        "p": round((hits + 1) / (perms + 1), 5),
        "break_index": at,
        "share_before": round((at + 1) / n, 4),
        "mean_before": round(mean(before), 6) if before else None,
        "mean_after": round(mean(after), 6) if after else None,
        "permutations": perms,
    }


def trend(times: list[float], values: list[float], *, seed: int = SEED, perms: int = 4000):
    """Least-squares slope per year, with a permutation test on the slope."""
    n = len(values)
    if n < 40:
        return {"n": n, "testable": False}
    tbar, vbar = mean(times), mean(values)
    sxx = sum((t - tbar) ** 2 for t in times)
    if sxx <= 0:
        return {"n": n, "testable": False}

    def slope(vals):
        return sum((t - tbar) * (v - vbar) for t, v in zip(times, vals, strict=False)) / sxx

    observed = slope(values)
    rng = random.Random(seed)
    shuffled = list(values)
    hits = 0
    for _ in range(perms):
        rng.shuffle(shuffled)
        if abs(slope(shuffled)) >= abs(observed):
            hits += 1
    span = max(times) - min(times)
    return {
        "n": n,
        "testable": True,
        "slope_per_year": round(observed, 6),
        "change_over_the_sample": round(observed * span, 6),
        "p": round((hits + 1) / (perms + 1), 5),
        "permutations": perms,
    }


def concentration(values: list[float]) -> dict:
    """How much of the total comes from how few trades."""
    n = len(values)
    total = sum(values)
    gains_total = sum(v for v in values if v > 0)
    ranked = sorted(values, reverse=True)
    out: dict[str, object] = {
        "trades": n,
        "net_total_r": round(total, 4),
        "gross_gains_r": round(gains_total, 4),
        "note": (
            "The net total is a small difference between large gains and "
            "large losses, so a top-k sum divided by it exceeds one and is "
            "a multiple rather than a share. Both are reported: the "
            "multiple says how much of the net result rides on a handful of "
            "trades, and the share of gross gains is the ordinary "
            "concentration measure."
        ),
    }
    for share in (0.001, 0.005, 0.01, 0.05, 0.10):
        k = max(1, round(share * n))
        top = sum(ranked[:k])
        out[f"top_{share * 100:g}pct_multiple_of_the_net_total"] = (
            round(top / total, 4) if total else None
        )
        out[f"top_{share * 100:g}pct_share_of_gross_gains"] = (
            round(top / gains_total, 4) if gains_total else None
        )
    for k in (1, 5, 10, 25):
        out[f"without_the_best_{k}"] = round(
            (total - sum(ranked[:k])) / (n - k), 6
        ) if n > k else None
    # Gini on the positive contributions only; negatives make the usual
    # definition meaningless, so this describes where the gains sit.
    gains = sorted(v for v in values if v > 0)
    if gains:
        g = len(gains)
        cum = sum((i + 1) * x for i, x in enumerate(gains))
        out["gini_of_the_winners"] = round(
            (2 * cum) / (g * sum(gains)) - (g + 1) / g, 4
        )
        out["winners"] = g
        out["share_of_trades_that_win"] = round(g / n, 4)
    return out


def cost_ladder(
    gross: list[float], burden: list[float], grid, *, seed: int = SEED, draws: int = 2000
) -> list[dict]:
    """Net expectancy at every rung of a cost ladder, with intervals.

    Net R at cost c is gross minus c times a per-trade burden that does
    not itself depend on c - one over the stop distance for a per-share
    charge, the price over the stop distance for a charge in basis
    points. A resample's mean at every rung is therefore a straight line
    in c through two numbers, so the bootstrap runs once rather than
    once per rung. Exact, not an approximation, and it makes a sixty
    rung ladder on sixty thousand trades cost what one rung would.
    """
    n = len(gross)
    rng = random.Random(seed)
    boot_g, boot_b = [], []
    pop = range(n)
    pick_g, pick_b = gross.__getitem__, burden.__getitem__
    for _ in range(draws):
        idx = rng.choices(pop, k=n)
        boot_g.append(sum(map(pick_g, idx)) / n)
        boot_b.append(sum(map(pick_b, idx)) / n)
    mg, mb = mean(gross), mean(burden)
    out = []
    for level in grid:
        m = mg - level * mb
        at = sorted(g - level * b for g, b in zip(boot_g, boot_b, strict=False))
        lo = at[int(0.05 * draws)]
        hi = at[int(0.95 * draws) - 1]
        out.append(
            {
                "level": level,
                "mean": round(m, 6),
                "ci90": [round(lo, 6), round(hi, 6)],
                "one_sided_lower_95": round(lo, 6),
                "positive": m > 0,
                "lower_bound_clears_zero": lo > 0,
            }
        )
    return out


def crossing(ladder: list[dict], field: str) -> float | None:
    """Where the ladder crosses zero, linearly interpolated between rungs."""
    for a, b in pairwise(ladder):
        ya, yb = a[field], b[field]
        if ya is None or yb is None:
            continue
        if (ya > 0) != (yb > 0):
            if ya == yb:
                return a["level"]
            frac = ya / (ya - yb)
            return round(a["level"] + frac * (b["level"] - a["level"]), 6)
    return None
