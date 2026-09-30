"""P818 statistics — pure Python, because there is no numpy on this box.

Everything the destruction battery needs, written once. The two pieces
that matter most are the family-wise null and the block bootstrap, and
both exist because the naive versions are wrong on this data in the
same way: trades are not independent. Two instruments on the same
Tuesday share a market; two Tuesdays in the same month share a regime.
A test that shuffles trades individually destroys that structure and
reports significance that a correlated world would not support.

**The month-block sign flip.** The null is: negate every trade in a
calendar month, with the same sign pattern applied to every candidate
at once. That kills the edge — a symmetric month contributes zero in
expectation — while preserving both the serial structure inside a month
and the cross-sectional correlation between candidates, which is what
makes the maximum statistic over many candidates behave correctly.

**And why it is fast.** A sign that is constant within a month leaves
the sum of squares untouched, so only the mean moves, and the mean
under a flip is a signed sum of a few hundred monthly totals rather
than a re-sum of fifty thousand trades. Ten thousand draws over a
hundred candidates costs ten million operations instead of ten billion.
The result is exact, not an approximation of the slow version.
"""

from __future__ import annotations

import random
from math import erfc, sqrt


def summarize(values) -> dict:
    n = len(values)
    if n < 2:
        return {"n": n, "mean": None, "se": None, "t": None}
    m = sum(values) / n
    var = sum((v - m) ** 2 for v in values) / (n - 1)
    se = sqrt(var / n)
    return {"n": n, "mean": m, "sd": sqrt(var), "se": se,
            "t": m / se if se > 0 else 0.0}


def from_sums(n: int, sr: float, sr2: float) -> dict:
    """Mean, sd and t from accumulators rather than a stored sample."""
    if n < 2:
        return {"n": n, "mean": sr / n if n else None, "se": None, "t": None}
    m = sr / n
    var = (sr2 - n * m * m) / (n - 1)
    var = max(var, 0.0)
    se = sqrt(var / n)
    return {"n": n, "mean": m, "sd": sqrt(var), "se": se,
            "t": m / se if se > 0 else 0.0}


def two_sided_p(t: float) -> float:
    return erfc(abs(t) / sqrt(2.0))


def pearson(xs, ys) -> float | None:
    n = len(xs)
    if n < 3:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    return sxy / sqrt(sxx * syy) if sxx > 0 and syy > 0 else None


def _ranks(v):
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            r[order[k]] = avg
        i = j + 1
    return r


def spearman(xs, ys) -> float | None:
    if len(xs) < 3:
        return None
    return pearson(_ranks(list(xs)), _ranks(list(ys)))


class MonthBlocks:
    """A candidate reduced to its monthly totals, which is all a flip needs."""

    __slots__ = ("counts", "months", "n", "sr", "totals")

    def __init__(self, months: list[str], rows):
        agg: dict[str, list[float]] = {}
        for mon, r in rows:
            a = agg.get(mon)
            if a is None:
                a = agg[mon] = [0.0, 0.0]
            a[0] += 1
            a[1] += r
        self.months = months
        self.counts = [agg.get(m, (0.0, 0.0))[0] for m in months]
        self.totals = [agg.get(m, (0.0, 0.0))[1] for m in months]
        self.n = sum(self.counts)
        self.sr = sum(self.totals)


def family_wise(candidates: list[MonthBlocks], sr2: list[float],
                *, draws: int = 10000, seed: int = 818) -> dict:
    """Max-|t| over a family of candidates, against a month-block sign-flip null.

    One sign pattern per draw, shared by every candidate, which is the
    point: candidates that move together under the real data also move
    together under the null, so the maximum is not inflated by counting
    the same market twice.
    """
    if not candidates:
        return {"ran": False}
    months = candidates[0].months
    nm = len(months)
    rng = random.Random(seed)

    def tstat(sr: float, n: float, ss: float) -> float:
        if n < 2:
            return 0.0
        m = sr / n
        var = max((ss - n * m * m) / (n - 1), 0.0)
        se = sqrt(var / n) if var > 0 else 0.0
        return abs(m / se) if se > 0 else 0.0

    observed = max(tstat(c.sr, c.n, s2)
                   for c, s2 in zip(candidates, sr2, strict=True))
    null = []
    for _ in range(draws):
        flip = [1.0 if rng.random() < 0.5 else -1.0 for _ in range(nm)]
        best = 0.0
        for c, s2 in zip(candidates, sr2, strict=True):
            # The sum of squares is invariant: a sign flip inside a
            # month changes no r squared. Only the sum moves.
            tot = 0.0
            t_ = c.totals
            for i in range(nm):
                tot += flip[i] * t_[i]
            v = tstat(tot, c.n, s2)
            if v > best:
                best = v
        null.append(best)
    null.sort()
    k = sum(1 for v in null if v >= observed)
    return {"ran": True, "candidates": len(candidates), "draws": draws,
            "observed_max_abs_t": round(observed, 4),
            "null_median": round(null[len(null) // 2], 4),
            "null_p95": round(null[int(0.95 * len(null))], 4),
            "p_family_wise": round((k + 1) / (draws + 1), 5),
            "clears_05": (k + 1) / (draws + 1) < 0.05}


def block_bootstrap(rows, *, draws: int = 2000, seed: int = 818,
                    level: float = 0.95) -> dict:
    """A confidence interval that resamples months, not trades."""
    by: dict[str, list[float]] = {}
    for mon, r in rows:
        by.setdefault(mon, []).append(r)
    keys = list(by)
    if len(keys) < 6:
        return {"ran": False}
    rng = random.Random(seed)
    means = []
    for _ in range(draws):
        tot = cnt = 0.0
        for _ in range(len(keys)):
            v = by[keys[rng.randrange(len(keys))]]
            tot += sum(v)
            cnt += len(v)
        if cnt:
            means.append(tot / cnt)
    means.sort()
    a = (1.0 - level) / 2.0
    return {"ran": True, "lo": round(means[int(a * len(means))], 5),
            "hi": round(means[int((1 - a) * len(means))], 5),
            "median": round(means[len(means) // 2], 5)}


def randomisation(rows, label_of, *, draws: int = 2000, seed: int = 818,
                  contrast=None) -> dict:
    """Shuffle a label inside month blocks, keeping its marginal exactly.

    This is the test that separates "the weekday matters" from "some
    partition of this data matters". P815 and P816 never ran it; P817
    ran it and it killed the volatility-compression filter.
    """
    by_month: dict[str, list[tuple[object, float]]] = {}
    for mon, lab, r in rows:
        by_month.setdefault(mon, []).append((lab, r))
    if contrast is None:
        def contrast(groups):
            best = max(groups.values(), key=lambda v: sum(v) / len(v))
            allv = [x for v in groups.values() for x in v]
            return sum(best) / len(best) - sum(allv) / len(allv)

    def groups_of(assign):
        g: dict[object, list[float]] = {}
        for items in assign.values():
            for lab, r in items:
                g.setdefault(lab, []).append(r)
        return {k: v for k, v in g.items() if len(v) >= 30}

    observed = contrast(groups_of(by_month))
    rng = random.Random(seed)
    null = []
    for _ in range(draws):
        shuffled = {}
        for mon, items in by_month.items():
            labs = [x[0] for x in items]
            rng.shuffle(labs)
            shuffled[mon] = [(labs[i], items[i][1])
                             for i in range(len(items))]
        g = groups_of(shuffled)
        if g:
            null.append(contrast(g))
    null.sort()
    k = sum(1 for v in null if abs(v) >= abs(observed))
    return {"observed": round(observed, 5),
            "null_p95": round(null[int(0.95 * len(null))], 5) if null else None,
            "p": round((k + 1) / (len(null) + 1), 5) if null else None,
            "survives": ((k + 1) / (len(null) + 1) < 0.05) if null else None}


def shrink(cells: list[dict], key: str = "mean") -> list[float]:
    """Empirical-Bayes shrinkage toward the grand mean.

    The top of a long leaderboard is biased upward whether or not
    anything real is there. Shrinking each cell by how noisy it is
    relative to the spread of all cells is the cheapest correction that
    is not simply ignoring the problem.
    """
    good = [c for c in cells if c.get("se")]
    if len(good) < 5:
        return [c.get(key) or 0.0 for c in cells]
    grand = sum(c[key] for c in good) / len(good)
    between = sum((c[key] - grand) ** 2 for c in good) / (len(good) - 1)
    within = sum(c["se"] ** 2 for c in good) / len(good)
    tau2 = max(between - within, 0.0)
    out = []
    for c in cells:
        if not c.get("se") or tau2 <= 0:
            out.append(grand)
            continue
        w = tau2 / (tau2 + c["se"] ** 2)
        out.append(grand + w * (c[key] - grand))
    return out
