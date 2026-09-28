"""P813 validation — the cell that looks best is the cell most likely to lie.

A five-by-five grid offers twenty-five cells and the best of them is the
maximum of twenty-five draws. On the discovery years the best cell of the
gap-by-stop grid reaches a breakeven friction of six and a half basis
points, three times anything P812 found, and roughly none of that should
be believed until it has been attacked.

Three attacks, in increasing severity:

* **Out of sample.** The cell is fixed from discovery - its bin edges
  and its coordinates - and then measured on validation and on the
  holdout, which had no part in choosing it. Shrinkage from discovery to
  holdout is the headline number; a cell that keeps half its edge is
  real, a cell that keeps none was the maximum of twenty-five draws.

* **A permutation maximum over the grid.** Outcomes are rotated within
  instrument by whole months, the same offset everywhere, and the best
  cell of the permuted grid is recorded. Twenty thousand draws give the
  distribution of "best cell of a grid with nothing in it", and the
  observed best is read against it. This is the only test that prices
  the search itself.

* **A declared-region alternative.** A single cell of twenty-five is a
  thin, fragile object; a contiguous region declared in advance - the
  top gap quintile, any stop band - is coarser and far harder to
  overfit. Both are carried, and where they disagree the coarser one is
  believed.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict

import grid2d

SEED = 813_2026
DRAWS = 20_000
MONTH_TRADES = 21


def _edges(rows, feature, k):
    """Per-instrument bin edges, fixed on the rows supplied and reusable."""
    groups: dict[str, list] = defaultdict(list)
    for r in rows:
        v = r.get(feature)
        if isinstance(v, (int, float)) and math.isfinite(v):
            groups[r["_symbol"]].append(v)
    out = {}
    for sym, vals in groups.items():
        if len(vals) < k * 4:
            continue
        vals.sort()
        out[sym] = [vals[int(q * len(vals) / k)] for q in range(1, k)]
    return out


def _bin_of(row, feature, edges, k):
    v = row.get(feature)
    e = edges.get(row["_symbol"])
    if e is None or not isinstance(v, (int, float)) or not math.isfinite(v):
        return None
    b = 0
    while b < k - 1 and v >= e[b]:
        b += 1
    return b


def frozen_cell(discovery, row_feature, col_feature, *, k=5, cost_bps=3.0):
    """Choose the best cell on discovery and return a predicate for it.

    The predicate carries discovery's bin edges, so applying it to later
    years is applying the *same* rule rather than re-deriving a new one.
    """
    G = grid2d.grid(discovery, row_feature, col_feature, k=k, cost_bps=cost_bps)
    key = G["best_cell_key"]
    if key is None:
        return None
    i, j = (int(x) for x in key.split(","))
    re_ = _edges(discovery, row_feature, k)
    ce_ = _edges(discovery, col_feature, k)

    def keep(r, i=i, j=j):
        return (_bin_of(r, row_feature, re_, k) == i
                and _bin_of(r, col_feature, ce_, k) == j)

    return {"cell": key, "row_bin": i, "col_bin": j, "keep": keep,
            "discovery": G["best_cell"], "grid": G}


def frozen_region(discovery, row_feature, col_feature, *, k=5,
                  row_bins=(4,), col_bins=None, cost_bps=3.0):
    """A declared contiguous region, with discovery's edges frozen in."""
    re_ = _edges(discovery, row_feature, k)
    ce_ = _edges(discovery, col_feature, k) if col_bins else None

    def keep(r):
        rb = _bin_of(r, row_feature, re_, k)
        if rb is None or rb not in row_bins:
            return False
        if col_bins is None:
            return True
        cb = _bin_of(r, col_feature, ce_, k)
        return cb is not None and cb in col_bins

    return {"row_bins": list(row_bins),
            "col_bins": list(col_bins) if col_bins else None, "keep": keep}


def measure(rows, keep, *, cost_bps=3.0):
    sel = [r for r in rows if keep(r)]
    if len(sel) < 30:
        return {"n": len(sel)}
    vals = [grid2d.net(r, cost_bps) for r in sel]
    gross = [r["_r"] for r in sel]
    m = sum(vals) / len(vals)
    sd = math.sqrt(sum((x - m) ** 2 for x in vals) / (len(vals) - 1))
    se = sd / math.sqrt(len(vals))
    b = sum((r["_entry"] / r["_risk"]) / 1e4 for r in sel) / len(sel)
    g = sum(gross) / len(gross)
    allr = [grid2d.net(r, cost_bps) for r in rows]
    return {
        "n": len(sel),
        "selectivity": round(len(sel) / len(rows), 5),
        "expectancy": round(m, 5),
        "gross": round(g, 5),
        "se": round(se, 5),
        "t": round(m / se, 3) if se else None,
        "breakeven_bps": round(g / b, 3) if b > 0 else None,
        "baseline": round(sum(allr) / len(allr), 5),
        "lift": round(m - sum(allr) / len(allr), 5),
        "target_rate": round(
            sum(1 for r in sel if r["_exit"] == "target") / len(sel), 5),
        "close_rate": round(
            sum(1 for r in sel if r["_exit"] == "close") / len(sel), 4),
        "trades_per_year": round(len(sel) / max(1, len({r["_year"] for r in sel})), 1),
    }


def _shift(rows, months):
    groups: dict[str, list] = defaultdict(list)
    for r in rows:
        groups[r["_symbol"]].append(r)
    moved = {}
    for g in groups.values():
        g.sort(key=lambda r: r["_day"])
        n = len(g)
        k = (months * MONTH_TRADES) % n if n > 1 else 0
        for i, r in enumerate(g):
            moved[id(r)] = g[(i + k) % n]["_r"]
    return moved


def grid_maximum_null(rows, row_feature, col_feature, *, k=5, cost_bps=3.0,
                      draws=DRAWS, seed=SEED, min_cell=grid2d.MIN_CELL) -> dict:
    """What the best cell of this grid looks like when nothing is there.

    Bins never move under the null - only the outcomes rotate - so the
    cell memberships are computed once and every draw is a pass of sums.
    The burden stays with its own row, because stop width is known before
    entry and shuffling it would destroy the very thing being tested.
    """
    rb = grid2d.bins_within(rows, row_feature, k)
    cb = grid2d.bins_within(rows, col_feature, k)
    cells: dict[tuple[int, int], list] = defaultdict(list)
    order = []
    for r in rows:
        if id(r) in rb and id(r) in cb:
            cells[(rb[id(r)], cb[id(r)])].append(r)
            order.append(r)
    live = {kk: v for kk, v in cells.items() if len(v) >= min_cell}
    if not live:
        return {"ran": False}
    burden = {id(r): (r["_entry"] / r["_risk"]) / 1e4 for r in order}
    observed = max(
        sum(r["_r"] - cost_bps * burden[id(r)] for r in v) / len(v)
        for v in live.values())
    rng = random.Random(seed)
    months = max(3, len(order) // (MONTH_TRADES * 15))
    beats = 0
    nulls = []
    for _ in range(draws):
        moved = _shift(order, rng.randrange(1, months))
        best = -9.0
        for v in live.values():
            s = 0.0
            for r in v:
                s += moved[id(r)] - cost_bps * burden[id(r)]
            m = s / len(v)
            if m > best:
                best = m
        nulls.append(best)
        beats += best >= observed
    nulls.sort()
    return {
        "ran": True,
        "cells_tested": len(live),
        "draws": draws,
        "observed_best": round(observed, 5),
        "null_best_median": round(nulls[draws // 2], 5),
        "null_best_p95": round(nulls[int(0.95 * draws)], 5),
        "p_family_wise": round((beats + 1) / (draws + 1), 5),
        "clears": bool(observed >= nulls[int(0.95 * draws)]),
    }
