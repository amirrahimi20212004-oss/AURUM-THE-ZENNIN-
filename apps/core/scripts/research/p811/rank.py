"""P811 ranking — a score fixed before the cells were seen, and a shrink.

The brief forbids ranking by expectancy alone, so the score is a
geometric mean of five components: how sure the sign is, how many years
hold it, how many ways it splits and stays positive, how much friction
it absorbs, and how often it trades. A geometric mean means any
component at zero takes the whole cell to zero, which is the right
behaviour for a deployment-quality measure: a cell that dies at half a
basis point is not rescued by trading often.

The second half of this module is the part that matters more. Ranking
six hundred cells and reporting the top of the list is a selection, and
the top of a long list is biased upward whether or not anything real is
there. So every cell is also reported after empirical-Bayes shrinkage
toward the grand mean, which is the honest estimate of what that cell
would give next time.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p810"))

from meta import random_effects

# The reference friction a retail round trip has to clear. Three basis
# points is generous against the one-cent spreads P810 measured and mean
# a cell scoring 1 here is comfortable rather than marginal.
COST_REFERENCE_BPS = 3.0
SESSIONS_PER_YEAR = 250.0


def components(cell: dict) -> dict[str, float] | None:
    if not cell.get("measured"):
        return None
    conf = max(0.0, 2.0 * (cell["share_of_resamples_positive"] - 0.5))
    yrs = cell["years"] or 1
    stab = max(0.0, 2.0 * (cell["years_positive"] / yrs - 0.5))
    p = cell.get("replication_probability")
    repl = (
        max(0.0, 2.0 * (p - 0.5)) if p is not None
        else cell["subsamples_positive"] / 4.0
    )
    lb = cell.get("breakeven_bps_lower_bound")
    cost = 0.0 if lb is None or lb <= 0 else min(1.0, lb / COST_REFERENCE_BPS)
    freq = min(1.0, (cell.get("trades_per_year") or 0.0) / SESSIONS_PER_YEAR)
    return {
        "confidence": round(conf, 4),
        "stability": round(stab, 4),
        "replication": round(repl, 4),
        "cost_robustness": round(cost, 4),
        "frequency": round(freq, 4),
    }


def score(parts: dict[str, float]) -> float:
    vals = [parts[k] for k in
            ("confidence", "stability", "replication", "cost_robustness", "frequency")]
    if any(v <= 0 for v in vals):
        return 0.0
    return math.exp(sum(math.log(v) for v in vals) / len(vals))


def annotate(cells: list[dict]) -> list[dict]:
    """Attach the five components and the composite to every cell."""
    for c in cells:
        parts = components(c)
        if parts is None:
            c["score"] = None
            continue
        c["components"] = parts
        c["score"] = round(score(parts), 4)
    return cells


def shrink(cells: list[dict]) -> dict:
    """Empirical Bayes across every measured cell.

    Each cell's estimate is pulled toward the grand mean by how noisy it
    is relative to the spread between cells. A cell at the top of the
    raw list with a wide interval moves a long way; one that is precise
    moves hardly at all. The shrunken figure is what to expect from that
    cell next time, and it is the column the leaderboards are sorted on
    when the raw one would flatter a fluke.
    """
    live = [c for c in cells if c.get("measured")]
    eff, var = [], []
    for c in live:
        lo, hi = c["ci95"]
        se = (hi - lo) / 3.92
        if se <= 0:
            se = 1e-6
        eff.append(c["expectancy"])
        var.append(se * se)
    model = random_effects(eff, var)
    tau2 = model.tau2
    for c, v in zip(live, var, strict=False):
        w = tau2 / (tau2 + v) if (tau2 + v) > 0 else 0.0
        c["shrinkage_weight"] = round(w, 4)
        c["shrunk_expectancy"] = round(
            model.mu + w * (c["expectancy"] - model.mu), 6)
    return {
        "cells": len(live),
        "grand_mean": round(model.mu, 6),
        "between_cell_tau": round(model.tau, 6),
        "i_squared": round(model.i2, 4),
        "note": (
            "Cells are not independent - six bar sizes share the same "
            "sessions and instruments within a class move together - so "
            "tau here describes the spread of measured cells, not a "
            "population of independent experiments. It is used for "
            "shrinkage, which needs only the spread, and not for a "
            "p-value, which would need the independence."
        ),
    }


def leaderboard(cells: list[dict], key, *, by="shrunk_expectancy", top=None):
    """Best cell per group, ordered by the named field."""
    best: dict[str, dict] = {}
    for c in cells:
        if not c.get("measured"):
            continue
        k = key(c)
        cur = best.get(k)
        if cur is None or (c.get(by) or -9) > (cur.get(by) or -9):
            best[k] = c
    rows = sorted(best.values(), key=lambda c: -(c.get(by) or -9))
    return rows[:top] if top else rows


def aggregate(cells: list[dict], key) -> list[dict]:
    """Group summary: how a whole timeframe or class behaves, not its best."""
    groups: dict[str, list[dict]] = {}
    for c in cells:
        if c.get("measured"):
            groups.setdefault(key(c), []).append(c)
    out = []
    for k, g in sorted(groups.items()):
        exp = [c["expectancy"] for c in g]
        sh = [c["shrunk_expectancy"] for c in g if "shrunk_expectancy" in c]
        sc = [c["score"] for c in g if c.get("score") is not None]
        be = [c["breakeven_bps"] for c in g if c.get("breakeven_bps") is not None]
        out.append({
            "group": k,
            "cells": len(g),
            "median_expectancy": round(sorted(exp)[len(exp) // 2], 6),
            "mean_expectancy": round(sum(exp) / len(exp), 6),
            "share_positive": round(sum(1 for x in exp if x > 0) / len(exp), 4),
            "share_confident": round(
                sum(1 for c in g if c["share_of_resamples_positive"] >= 0.95) / len(g), 4),
            "median_shrunk": round(sorted(sh)[len(sh) // 2], 6) if sh else None,
            "median_score": round(sorted(sc)[len(sc) // 2], 4) if sc else None,
            "best_score": round(max(sc), 4) if sc else None,
            "median_breakeven_bps": round(sorted(be)[len(be) // 2], 4) if be else None,
            "share_clearing_one_bp": round(
                sum(1 for x in be if x >= 1.0) / len(be), 4) if be else None,
        })
    return out


def matrix(cells: list[dict], field: str, *, session: str = "new york") -> dict:
    """Instrument by timeframe, for one session anchor.

    The session is fixed because a matrix that mixed anchors would not
    be a matrix of the rule - it would be a matrix of the rule and the
    clock at once, and the clock has its own table.
    """
    rows: dict[str, dict[str, object]] = {}
    for c in cells:
        if c["session"] != session:
            continue
        key = c["symbol"]
        rows.setdefault(key, {"asset_class": c["asset_class"], "market": c["market"]})
        rows[key][f"{c['timeframe_minutes']}m"] = (
            c.get(field) if c.get("measured") else None
        )
    return rows


def cost_matrix(cells: list[dict], rung: str, *, session: str = "new york") -> dict:
    """Instrument by timeframe, net of a named rung of the friction ladder."""
    rows: dict[str, dict[str, object]] = {}
    for c in cells:
        if c["session"] != session:
            continue
        rows.setdefault(c["symbol"], {"asset_class": c["asset_class"]})
        ladder = c.get("net_at_bps") or {}
        rows[c["symbol"]][f"{c['timeframe_minutes']}m"] = ladder.get(rung)
    return rows


def session_matrix(cells: list[dict], field: str) -> dict:
    """Instrument by session anchor, pooled over timeframes by the median."""
    grouped: dict[tuple[str, str], list[float]] = {}
    for c in cells:
        if not c.get("measured") or c.get(field) is None:
            continue
        grouped.setdefault((c["symbol"], c["session"]), []).append(c[field])
    out: dict[str, dict[str, object]] = {}
    for (sym, sess), vals in grouped.items():
        vals.sort()
        out.setdefault(sym, {})[sess] = round(vals[len(vals) // 2], 6)
    return out
