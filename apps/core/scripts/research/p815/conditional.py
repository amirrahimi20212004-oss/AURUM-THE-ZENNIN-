"""P815 conditional expectancy — the tables, and the trap inside them.

Deliverables 3 and 4 are conditional expectancy tables and the
interaction matrix. Building them is easy. Reading them correctly needs
one thing said first, because it invalidates the obvious version of
Phase 2.

**Breakeven cost and OR width are the same variable.**

Net R at cost c is `gross - c x burden`, and burden is `0.01 / stop
width`. In this rule the stop is the opposite edge of the opening
range, so the stop width *is* the OR width. Ranking OR-width bands by
breakeven cost therefore ranks them by `gross x width`, and a wide-range
band will show a high breakeven whether or not it has any edge at all:
the arithmetic guarantees it. A study that answered "does OR width act
as a quality filter?" with a breakeven table would be reporting the
definition of burden and calling it a discovery.

So every table here carries both columns and they answer different
questions:

* **gross R** is the only non-mechanical read of whether a state
  contains edge. It is the column to use for "is this state better?"
* **breakeven cents** is the operational read of whether the edge
  survives friction. It is the column to use for "can this state be
  traded?" - and for OR width specifically, most of its variation is
  the denominator moving, not the numerator.

Both are reported for every cell, on all three splits, with bins frozen
on discovery and never refitted. The interaction matrix adds a
family-wise correction over the whole matrix rather than per table,
because eight tables of a dozen cells each is ninety-six chances to
find something and the reader is only going to remember the best one.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict

SEED = 815_0021
CENTS = 2.1
MIN_CELL = 150


def _mean_se(v):
    n = len(v)
    if n < 2:
        return (v[0] if v else 0.0), float("nan")
    m = sum(v) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1))
    return m, sd / math.sqrt(n)


def cell(rows, *, cents: float = CENTS) -> dict:
    """Everything Phase 1 asks for about one group of trades."""
    n = len(rows)
    if n < MIN_CELL:
        return {"n": n}
    rs = [r["_r"] for r in rows]
    burden = sum(r["_burden"] for r in rows) / n
    bps = sum(r["_entry"] / r["_risk"] / 1e4 for r in rows) / n
    m, se = _mean_se(rs)
    tgt = [r for r in rows if r["_exit"] == "target"]
    stp = [r for r in rows if r["_exit"] == "stop"]
    return {
        "n": n,
        "gross": round(m, 5),
        "se": round(se, 5),
        "t": round(m / se, 3) if se else None,
        "median_r": round(sorted(rs)[n // 2], 4),
        "win_rate": round(sum(1 for x in rs if x > 0) / n, 4),
        "stop_rate": round(len(stp) / n, 4),
        "target_rate": round(len(tgt) / n, 4),
        "mean_mae": round(sum(r["_mae"] for r in rows) / n, 4),
        "mean_mfe": round(sum(r["_mfe"] for r in rows) / n, 4),
        "bars_to_target": round(sum(r["_bars"] for r in tgt) / len(tgt), 2)
        if tgt else None,
        "bars_to_stop": round(sum(r["_bars"] for r in stp) / len(stp), 2)
        if stp else None,
        "minutes_to_entry": round(
            sum(r["_minutes_to_entry"] for r in rows) / n, 1),
        "breakeven_cents": round(m / burden, 3) if burden > 0 else None,
        "breakeven_bps": round(m / bps, 2) if bps > 0 else None,
        "net_at_cost": round(m - cents * burden, 5),
        "burden_per_cent": round(burden, 5),
    }


def frozen_edges(rows, key, bins: int = 5) -> list[float]:
    """Quantile edges from the discovery sample, used everywhere after."""
    v = sorted(r[key] for r in rows
               if isinstance(r.get(key), (int, float)) and r[key] is not None)
    if not v:
        return []
    out: list[float] = []
    for i in range(1, bins):
        x = v[min(len(v) - 1, i * len(v) // bins)]
        if not out or x > out[-1]:
            out.append(x)
    return out


def band_of(x, edges) -> int | None:
    if x is None or isinstance(x, str):
        return None
    lo, hi = 0, len(edges)
    while lo < hi:
        mid = (lo + hi) // 2
        if x < edges[mid]:
            hi = mid
        else:
            lo = mid + 1
    return lo


def by_category(rows, key, *, splits=("discovery", "validation", "holdout"),
                cents: float = CENTS) -> list[dict]:
    """One row per level of a categorical feature, on every split."""
    levels = sorted({r.get(key) for r in rows if r.get(key) not in (None, "")})
    out = []
    for lv in levels:
        got = [r for r in rows if r.get(key) == lv]
        row = {"level": lv, "all": cell(got, cents=cents)}
        for s in splits:
            row[s] = cell([r for r in got if r["_split"] == s], cents=cents)
        out.append(row)
    out.sort(key=lambda r: -(r["all"].get("gross") or -99))
    return out


def by_band(rows, key, edges, *, labels=None, cents: float = CENTS) -> list[dict]:
    """One row per frozen band of a numeric feature, on every split."""
    out = []
    for b in range(len(edges) + 1):
        got = [r for r in rows if band_of(r.get(key), edges) == b]
        lab = labels[b] if labels and b < len(labels) else f"band {b + 1}"
        row = {"band": b + 1, "label": lab, "all": cell(got, cents=cents)}
        if got:
            vals = [r[key] for r in got if isinstance(r.get(key), (int, float))]
            row["range"] = [round(min(vals), 4), round(max(vals), 4)] if vals else None
        for s in ("discovery", "validation", "holdout"):
            row[s] = cell([r for r in got if r["_split"] == s], cents=cents)
        out.append(row)
    return out


# ------------------------------------------------------------ two-way

def two_way(rows, row_key, col_key, *, row_edges=None, col_edges=None,
            cents: float = CENTS, min_cell: int = MIN_CELL) -> dict:
    """One interaction table, with both margins and every cell on each split."""
    def label(r, key, edges):
        if edges is None:
            v = r.get(key)
            return None if v in (None, "") else str(v)
        b = band_of(r.get(key), edges)
        return None if b is None else f"q{b + 1}"

    grid: dict[tuple[str, str], list] = defaultdict(list)
    for r in rows:
        a, b = label(r, row_key, row_edges), label(r, col_key, col_edges)
        if a is None or b is None:
            continue
        grid[(a, b)].append(r)
    rlabels = sorted({k[0] for k in grid})
    clabels = sorted({k[1] for k in grid})
    cells = []
    for a in rlabels:
        for b in clabels:
            got = grid[(a, b)]
            if len(got) < min_cell:
                continue
            e = {"row": a, "col": b, "all": cell(got, cents=cents)}
            for s in ("discovery", "validation", "holdout"):
                e[s] = cell([r for r in got if r["_split"] == s], cents=cents)
            cells.append(e)
    return {
        "row_key": row_key, "col_key": col_key,
        "rows": rlabels, "cols": clabels,
        "cells": cells,
        "cells_measured": len(cells),
        "cells_possible": len(rlabels) * len(clabels),
    }


# --------------------------------------------------- family-wise null

def _month_blocks(rows) -> list[list[int]]:
    by: dict[str, list[int]] = defaultdict(list)
    for i, r in enumerate(rows):
        by[r["_day"][:7]].append(i)
    return [by[k] for k in sorted(by)]


def matrix_max_null(rows, memberships, *, draws: int = 4000,
                    seed: int = SEED, min_cell: int = MIN_CELL) -> dict:
    """How high the best cell in the whole matrix climbs on noise alone.

    `memberships` is a list of index lists, one per cell, over the same
    `rows`. The null flips the sign of every trade's outcome in whole
    calendar months, the same flip applied to every cell in a draw, so
    the cells' overlap and their shared calendar both survive and only
    the link to the state is destroyed.

    The statistic is the studentised cell mean. Studentising matters
    here more than usual: the cells have wildly different sizes, from a
    hundred and fifty trades to twenty thousand, and an unstudentised
    maximum would simply find the smallest cell every time.
    """
    blocks = _month_blocks(rows)
    y = [r["_r"] for r in rows]
    n_all = len(rows)

    # per cell: month totals, sum of squares, size. A sign flip constant
    # within a month leaves the sum of squares untouched, so each draw
    # costs one pass over months rather than over trades.
    prepared = []
    for idx in memberships:
        if len(idx) < min_cell:
            continue
        pos = set(idx)
        tot = [math.fsum(y[i] for i in b if i in pos) for b in blocks]
        sq = math.fsum(y[i] * y[i] for i in idx)
        prepared.append((tot, sq, len(idx)))
    if not prepared:
        return {"ran": False}

    def max_t(sign):
        best = -1e18
        for tot, sq, k in prepared:
            m = (math.fsum(tot) if sign is None
                 else math.fsum(tot[j] * sign[j] for j in range(len(tot)))) / k
            var = (sq - k * m * m) / (k - 1)
            if var <= 0:
                continue
            t = m / math.sqrt(var / k)
            if t > best:
                best = t
        return best

    observed = max_t(None)
    rng = random.Random(seed)
    null = []
    for _ in range(draws):
        sign = [1.0 if rng.random() < 0.5 else -1.0 for _ in blocks]
        null.append(max_t(sign))
    null.sort()
    beat = sum(1 for x in null if x >= observed)
    return {
        "ran": True,
        "trades": n_all,
        "cells": len(prepared),
        "month_blocks": len(blocks),
        "draws": draws,
        "observed_max_t": round(observed, 4),
        "null_max_t_median": round(null[len(null) // 2], 4),
        "null_max_t_p95": round(null[int(0.95 * len(null))], 4),
        "p_family_wise": round((beat + 1) / (draws + 1), 5),
        "p_floor": round(1 / (draws + 1), 5),
        "clears_05": (beat + 1) / (draws + 1) < 0.05,
    }


def block_interval(rows, idx, *, draws: int = 2000, seed: int = SEED + 1) -> dict:
    """Month-block bootstrap interval for one cell's expectancy."""
    blocks = _month_blocks(rows)
    pos = set(idx)
    y = [r["_r"] for r in rows]
    sums = [math.fsum(y[i] for i in b if i in pos) for b in blocks]
    sizes = [sum(1 for i in b if i in pos) for b in blocks]
    nb = len(blocks)
    rng = random.Random(seed)
    means = []
    for _ in range(draws):
        tot = cnt = 0.0
        for _ in range(nb):
            k = rng.randrange(nb)
            tot += sums[k]
            cnt += sizes[k]
        if cnt:
            means.append(tot / cnt)
    if not means:
        return {"ran": False}
    means.sort()
    return {
        "ran": True, "draws": len(means),
        "mean": round(sum(means) / len(means), 5),
        "lo95": round(means[int(0.025 * len(means))], 5),
        "hi95": round(means[int(0.975 * len(means))], 5),
        "share_above_zero": round(
            sum(1 for x in means if x > 0) / len(means), 4),
    }
