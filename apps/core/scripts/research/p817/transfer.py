"""P817 transfer — do P815's findings hold where the money can be made?

## What is and is not out of sample here

The eight mandatory findings were **discovered on US equity ETFs over
2008-2016**. The tradeable universe is futures, CFDs, FX, metals,
energy and agriculture over 2016-2026. Every trade in this study is
therefore out of sample for those findings twice over - a different
asset class and a later era - and the pooled result on each instrument
is already a holdout result.

That matters for how the three-way split is read. Discovery, validation
and holdout are cut *inside* the tradeable window, and their job is to
test **temporal stability**, not significance. Treating the internal
discovery slice as if it were where the finding came from would
double-count: the finding did not come from there, and nothing in this
file is permitted to re-fit anything.

The one exception is Phase 4's interaction search, which is genuine new
discovery on this data and gets a real discovery/validation/holdout
with bins frozen on the first.

## The classification rule, declared before it was run

| verdict | requires |
|---|---|
| **replicates** | the P815 sign, pooled abs(t) >= 2.0, and the same sign in all three splits |
| **partially replicates** | the P815 sign pooled, and either abs(t) >= 2.0 or the sign in at least two splits |
| **fails** | anything else |

A finding whose sign flips is a failure however large its t-statistic,
because a flipped sign with a big t is worse evidence than noise: it
says the mechanism is real and runs the other way.

## Power, stated up front

Each instrument carries roughly 2,400 trades over eleven years. Split
three ways that is 800, and a contrast inside 800 trades with a
per-trade standard deviation near 1.1 R has a standard error around
0.08 R. The per-asset-per-split cells therefore cannot resolve a 0.05 R
effect and are reported as **sign agreement**, not as significance.
Significance lives at the pooled and per-class level, where the counts
support it. Reporting a t-statistic on a cell that cannot carry one is
how P812 produced sixteen false discoveries.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict
from itertools import pairwise

SEED = 817_0011
MIN_CELL = 150
MIN_SPLIT_CELL = 60

# The eight findings the brief makes mandatory, as predicates over a
# feature row. Each carries the sign P815 measured on the ETF universe,
# so a transfer that comes back the other way is visibly a failure and
# not quietly rescored as a discovery.
FINDINGS: dict[str, dict] = {
    "Tuesday effect": {
        "keep": lambda r: r["weekday_name"] == "Tuesday",
        "p815_difference": +0.0490, "expect": +1},
    "Friday effect": {
        "keep": lambda r: r["weekday_name"] == "Friday",
        "p815_difference": +0.0458, "expect": +1},
    "Wednesday weakness": {
        "keep": lambda r: r["weekday_name"] == "Wednesday",
        "p815_difference": -0.0097, "expect": -1},
    "No-sweep effect": {
        "keep": lambda r: r.get("sweep_prev_close") == "untouched",
        "p815_difference": +0.0568, "expect": +1},
    "OR width effect": {
        "keep": lambda r: (r.get("or_width_pctile") is not None
                           and r["or_width_pctile"] < 0.80),
        "p815_difference": +0.0326, "expect": +1},
    "Prior-session efficiency": {
        "keep": None,          # needs frozen edges; filled by the driver
        "p815_difference": +0.0341, "expect": +1},
    "Volatility compression": {
        "keep": lambda r: r.get("regime") == "low_vol",
        "p815_difference": +0.0296, "expect": +1},
}
# The eighth is a panel property rather than a contrast and is handled
# by `ranking_persistence`.


def contrast(rows, keep, *, min_n: int = MIN_CELL) -> dict | None:
    a = [r["_r"] for r in rows if keep(r)]
    b = [r["_r"] for r in rows if not keep(r)]
    if len(a) < min_n or len(b) < min_n:
        return {"n_selected": len(a), "n_rejected": len(b), "usable": False}
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    va = sum((x - ma) ** 2 for x in a) / (len(a) - 1)
    vb = sum((x - mb) ** 2 for x in b) / (len(b) - 1)
    se = math.sqrt(va / len(a) + vb / len(b))
    return {"usable": True, "n_selected": len(a), "n_rejected": len(b),
            "selected": round(ma, 5), "rejected": round(mb, 5),
            "difference": round(ma - mb, 5),
            "t": round((ma - mb) / se, 3) if se else None}


def classify(pooled: dict, splits: dict, expect: int) -> str:
    """The declared rule. No discretion."""
    if not pooled or not pooled.get("usable"):
        return "insufficient data"
    d = pooled["difference"]
    if d * expect <= 0:
        return "fails"
    strong = abs(pooled["t"] or 0) >= 2.0
    signs = [v["difference"] * expect > 0 for v in splits.values()
             if v and v.get("usable")]
    if not signs:
        return "partially replicates" if strong else "fails"
    if strong and all(signs) and len(signs) == 3:
        return "replicates"
    if strong or sum(signs) >= 2:
        return "partially replicates"
    return "fails"


def matrix(rows, findings, *, by="_symbol", splits=("discovery", "validation",
                                                    "holdout")) -> list[dict]:
    """Every finding against every group, pooled and split."""
    out = []
    groups = sorted({r[by] for r in rows})
    for name, spec in findings.items():
        keep = spec["keep"]
        for g in groups:
            sub = [r for r in rows if r[by] == g]
            pooled = contrast(sub, keep)
            per = {}
            for s in splits:
                per[s] = contrast([r for r in sub if r["_split"] == s], keep,
                                  min_n=MIN_SPLIT_CELL)
            out.append({
                "finding": name, "group": g, "expect": spec["expect"],
                "p815_difference": spec["p815_difference"],
                "pooled": pooled, **per,
                "verdict": classify(pooled, per, spec["expect"]),
            })
    return out


def ranking_persistence(rows, *, draws: int = 3000, seed: int = SEED) -> dict:
    """Finding eight: does one year's instrument order survive into the next?"""
    by_year: dict[str, dict[str, list[float]]] = defaultdict(
        lambda: defaultdict(list))
    for r in rows:
        by_year[r["_year"]][r["_symbol"]].append(r["_r"])
    table = {}
    for y, d in by_year.items():
        row = {s: sum(v) / len(v) for s, v in d.items() if len(v) >= 60}
        if len(row) >= 8:
            table[y] = row
    ys = sorted(table)
    if len(ys) < 3:
        return {"ran": False}

    def spearman(a, b):
        n = len(a)
        if n < 4:
            return None

        def rk(v):
            o = sorted(range(n), key=lambda i: v[i])
            out_ = [0.0] * n
            for p, i in enumerate(o):
                out_[i] = p
            return out_
        ra, rb = rk(a), rk(b)
        ma, mb = sum(ra) / n, sum(rb) / n
        num = sum((ra[i] - ma) * (rb[i] - mb) for i in range(n))
        da = math.sqrt(sum((x - ma) ** 2 for x in ra))
        db = math.sqrt(sum((x - mb) ** 2 for x in rb))
        return num / (da * db) if da and db else None

    def lag(k):
        got = []
        for a, b in zip(ys, ys[k:], strict=False):
            sh = sorted(set(table[a]) & set(table[b]))
            if len(sh) >= 8:
                s = spearman([table[a][x] for x in sh], [table[b][x] for x in sh])
                if s is not None:
                    got.append(s)
        return (sum(got) / len(got), len(got)) if got else (None, 0)

    obs, pairs = lag(1)
    rng = random.Random(seed)
    null = []
    for _ in range(draws):
        got = []
        for a, b in pairwise(ys):
            sh = sorted(set(table[a]) & set(table[b]))
            if len(sh) < 8:
                continue
            x = [table[a][s] for s in sh]
            y2 = [table[b][s] for s in sh]
            rng.shuffle(y2)
            s = spearman(x, y2)
            if s is not None:
                got.append(s)
        if got:
            null.append(sum(got) / len(got))
    null.sort()
    beat = sum(1 for x in null if x >= obs) if obs is not None else len(null)
    decay = {}
    for k in (1, 2, 3, 4):
        m, n = lag(k)
        decay[f"lag_{k}"] = {"spearman": round(m, 4) if m else None, "pairs": n}
    return {
        "ran": True, "years": len(ys), "year_pairs": pairs,
        "mean_spearman": round(obs, 4) if obs is not None else None,
        "decay": decay,
        "null_mean": round(sum(null) / len(null), 4) if null else None,
        "null_p95": round(null[int(0.95 * len(null))], 4) if null else None,
        "p": round((beat + 1) / (len(null) + 1), 5) if null else None,
        "persists": bool(null) and (beat + 1) / (len(null) + 1) < 0.05,
    }


# ------------------------------------------------ family-wise correction

def _month_blocks(rows) -> list[list[int]]:
    by: dict[str, list[int]] = defaultdict(list)
    for i, r in enumerate(rows):
        by[r["_day"][:7]].append(i)
    return [by[k] for k in sorted(by)]


def family_wise(rows, cells, *, draws: int = 4000, seed: int = SEED + 1,
                min_cell: int = MIN_CELL) -> dict:
    """Max studentised contrast over the whole matrix, month-block sign flip.

    The same sign pattern hits every cell in a draw, so the enormous
    overlap between cells - thirty-seven instruments sharing one
    calendar, eight findings sharing those instruments - survives into
    the null instead of being wished away.
    """
    blocks = _month_blocks(rows)
    y = [r["_r"] for r in rows]
    prepared = []
    for idx_a, idx_b in cells:
        if len(idx_a) < min_cell or len(idx_b) < min_cell:
            continue
        sa, sb = set(idx_a), set(idx_b)
        ta = [math.fsum(y[i] for i in b if i in sa) for b in blocks]
        tb = [math.fsum(y[i] for i in b if i in sb) for b in blocks]
        qa = math.fsum(y[i] * y[i] for i in idx_a)
        qb = math.fsum(y[i] * y[i] for i in idx_b)
        prepared.append((ta, tb, qa, qb, len(idx_a), len(idx_b)))
    if not prepared:
        return {"ran": False}

    def max_t(sign):
        best = -1e18
        for ta, tb, qa, qb, na, nb in prepared:
            if sign is None:
                ma, mb = math.fsum(ta) / na, math.fsum(tb) / nb
            else:
                ma = math.fsum(ta[j] * sign[j] for j in range(len(ta))) / na
                mb = math.fsum(tb[j] * sign[j] for j in range(len(tb))) / nb
            va = (qa - na * ma * ma) / (na - 1)
            vb = (qb - nb * mb * mb) / (nb - 1)
            if va <= 0 or vb <= 0:
                continue
            se = math.sqrt(va / na + vb / nb)
            t = abs(ma - mb) / se
            if t > best:
                best = t
        return best

    observed = max_t(None)
    rng = random.Random(seed)
    null = []
    for _ in range(draws):
        s = [1.0 if rng.random() < 0.5 else -1.0 for _ in blocks]
        null.append(max_t(s))
    null.sort()
    beat = sum(1 for x in null if x >= observed)
    return {"ran": True, "cells": len(prepared), "draws": draws,
            "month_blocks": len(blocks),
            "observed_max_abs_t": round(observed, 4),
            "null_median": round(null[len(null) // 2], 4),
            "null_p95": round(null[int(0.95 * len(null))], 4),
            "p_family_wise": round((beat + 1) / (draws + 1), 5),
            "clears_05": (beat + 1) / (draws + 1) < 0.05}
