"""P813 two-way maps — is the gap effect anything but stop width?

The ladders in `gap.py` show median stop width rising monotonically with
gap size: the widest-gap decile carries a stop nearly twice the width of
the narrowest. That matters enormously, because net R is gross minus the
cost times a burden that is inversely proportional to stop width. A
variable that merely predicts a wide stop will look like an edge at any
non-zero friction while carrying no information about direction at all.

So the central test of this milestone is not "does gap predict return".
It is **"does gap predict return among trades whose stops are the same
width"**. That is what a conditional grid answers and a ladder cannot.

Both axes are cut within instrument, so a cell means the same thing on
TLT as on SOXL. Three readings come out of one grid:

* the **cells** themselves, which is the map the brief asks for;
* the **gap effect held at fixed stop width**, read down each stop
  column - if gap survives here it is not a friction artefact;
* the **stop effect held at fixed gap**, read across each gap row -
  which says whether stop width is doing work of its own.

A cell below `MIN_CELL` trades is reported as empty rather than given a
number, because a five-by-five grid of fifty-eight thousand trades still
leaves corners thin once both axes are conditioned within instrument.
"""

from __future__ import annotations

import math
from collections import defaultdict

MIN_CELL = 150


def mean(v) -> float:
    v = list(v)
    return sum(v) / len(v) if v else float("nan")


def _se(v) -> float:
    v = list(v)
    if len(v) < 2:
        return float("nan")
    m = sum(v) / len(v)
    return math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1) / len(v))


def net(r, bps):
    return r["_r"] - bps * (r["_entry"] / r["_risk"]) / 1e4


def _jitter(row) -> float:
    return (hash((row["_symbol"], row["_day"], "p813")) & 0xFFFFFFFF) / 0xFFFFFFFF


def bins_within(rows, feature, k):
    """Bucket 0..k-1 of `feature`, computed inside each instrument."""
    groups: dict[str, list] = defaultdict(list)
    for r in rows:
        v = r.get(feature)
        if isinstance(v, (int, float)) and math.isfinite(v):
            groups[r["_symbol"]].append(r)
    out: dict[int, int] = {}
    for g in groups.values():
        if len(g) < k:
            continue
        g.sort(key=lambda r: (r[feature], _jitter(r)))
        n = len(g)
        for rank, r in enumerate(g):
            out[id(r)] = min(k - 1, rank * k // n)
    return out


def cell_stats(rows, cost_bps):
    if not rows:
        return None
    vals = [net(r, cost_bps) for r in rows]
    gross = [r["_r"] for r in rows]
    b = mean((r["_entry"] / r["_risk"]) / 1e4 for r in rows)
    g = mean(gross)
    return {
        "n": len(rows),
        "expectancy": round(mean(vals), 5),
        "gross": round(g, 5),
        "se": round(_se(vals), 5),
        "t": round(mean(vals) / _se(vals), 2) if _se(vals) else None,
        "target_rate": round(
            sum(1 for r in rows if r["_exit"] == "target") / len(rows), 5),
        "close_rate": round(
            sum(1 for r in rows if r["_exit"] == "close") / len(rows), 4),
        "median_stop_pct": round(
            sorted(r["stop_pct"] for r in rows)[len(rows) // 2], 4),
        "breakeven_bps": round(g / b, 3) if b > 0 else None,
    }


def grid(rows, row_feature, col_feature, *, k=5, cost_bps=0.0) -> dict:
    """A k-by-k map, plus the conditional effect along each axis."""
    rb = bins_within(rows, row_feature, k)
    cb = bins_within(rows, col_feature, k)
    cells: dict[tuple[int, int], list] = defaultdict(list)
    for r in rows:
        if id(r) in rb and id(r) in cb:
            cells[(rb[id(r)], cb[id(r)])].append(r)
    table = {}
    for (i, j), got in cells.items():
        s = cell_stats(got, cost_bps) if len(got) >= MIN_CELL else None
        table[f"{i},{j}"] = s

    # the column variable's effect, held inside each row band
    conditional_col = []
    for i in range(k):
        lo = cells.get((i, 0), [])
        hi = cells.get((i, k - 1), [])
        if len(lo) < MIN_CELL or len(hi) < MIN_CELL:
            conditional_col.append(None)
            continue
        a, b = cell_stats(hi, cost_bps), cell_stats(lo, cost_bps)
        sd = math.sqrt(a["se"] ** 2 + b["se"] ** 2)
        conditional_col.append({
            "band": i, "n_low": b["n"], "n_high": a["n"],
            "low": b["expectancy"], "high": a["expectancy"],
            "difference": round(a["expectancy"] - b["expectancy"], 5),
            "t": round((a["expectancy"] - b["expectancy"]) / sd, 3) if sd else None,
            "stop_low": b["median_stop_pct"], "stop_high": a["median_stop_pct"],
        })
    # the row variable's effect, held inside each column band
    conditional_row = []
    for j in range(k):
        lo = cells.get((0, j), [])
        hi = cells.get((k - 1, j), [])
        if len(lo) < MIN_CELL or len(hi) < MIN_CELL:
            conditional_row.append(None)
            continue
        a, b = cell_stats(hi, cost_bps), cell_stats(lo, cost_bps)
        sd = math.sqrt(a["se"] ** 2 + b["se"] ** 2)
        conditional_row.append({
            "band": j, "n_low": b["n"], "n_high": a["n"],
            "low": b["expectancy"], "high": a["expectancy"],
            "difference": round(a["expectancy"] - b["expectancy"], 5),
            "t": round((a["expectancy"] - b["expectancy"]) / sd, 3) if sd else None,
        })
    live_c = [c for c in conditional_col if c]
    live_r = [c for c in conditional_row if c]
    best = max(
        (v for v in table.values() if v), key=lambda v: v["expectancy"], default=None)
    worst = min(
        (v for v in table.values() if v), key=lambda v: v["expectancy"], default=None)
    return {
        "rows": row_feature,
        "cols": col_feature,
        "k": k,
        "cost_bps": cost_bps,
        "cells": table,
        "col_effect_within_row_band": conditional_col,
        "row_effect_within_col_band": conditional_row,
        "col_effect_bands_positive": sum(1 for c in live_c if c["difference"] > 0),
        "col_effect_bands": len(live_c),
        "col_effect_median_t": (
            round(sorted(c["t"] for c in live_c)[len(live_c) // 2], 3)
            if live_c else None),
        "row_effect_bands_positive": sum(1 for c in live_r if c["difference"] > 0),
        "row_effect_bands": len(live_r),
        "row_effect_median_t": (
            round(sorted(c["t"] for c in live_r)[len(live_r) // 2], 3)
            if live_r else None),
        "best_cell": best,
        "worst_cell": worst,
        "best_cell_key": max(
            (kk for kk, v in table.items() if v),
            key=lambda kk: table[kk]["expectancy"], default=None),
    }
