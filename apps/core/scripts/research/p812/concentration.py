"""P812 concentration — what the rare winners and the bad losses share.

Phases three and four ask the same question from opposite ends: given a
cohort of trades picked out by their *outcome*, what did the world look
like before they were taken? The answer is read as a shift in the
cohort's average position in each feature's own distribution. A cohort
that sits at the 0.50 mark of a feature is telling us nothing about it;
one that sits at 0.29 is telling us a great deal.

Positions are **mid-ranks within instrument**. Mid-ranks matter more
than they sound: an earlier version ranked ties by array position, which
for a binary flag orders the ties chronologically, so every flag's
"percentile" secretly encoded the date and the crisis years produced
z-scores past seventy. Ties now all share one position, and a flag whose
cohort is neutral reads as neutral.

The z-score reported is the shift divided by the standard error of a
cohort mean of that size, so it says how surprising the shift is for the
cohort's size and not merely how large it is. With fifty-eight thousand
trades a shift of 0.01 can be significant and mean nothing, so the shift
itself is reported alongside and is the number to read first.
"""

from __future__ import annotations

import math
from collections import defaultdict


def midrank_positions(rows, feature) -> dict[int, float]:
    """Each row's position in its own instrument's distribution, [0, 1].

    Tied values all receive the mean of the positions they span, so no
    ordering is invented among equals.
    """
    out: dict[int, float] = {}
    groups: dict[str, list] = defaultdict(list)
    for r in rows:
        v = r.get(feature)
        if isinstance(v, (int, float)) and math.isfinite(v):
            groups[r["_symbol"]].append(r)
    for g in groups.values():
        n = len(g)
        if n < 2:
            continue
        order = sorted(range(n), key=lambda i: g[i][feature])
        i = 0
        while i < n:
            j = i
            while j + 1 < n and g[order[j + 1]][feature] == g[order[i]][feature]:
                j += 1
            pos = (i + j) / 2.0 / (n - 1)
            for k in range(i, j + 1):
                out[id(g[order[k]])] = pos
            i = j + 1
    return out


COHORTS = {
    "ten_r_winners": lambda r: r["_exit"] == "target",
    "stop_outs": lambda r: r["_exit"] == "stop",
    "time_exit_winners": lambda r: r["_exit"] == "close" and r["_r"] > 0,
    "time_exit_losers": lambda r: r["_exit"] == "close" and r["_r"] <= 0,
}


def analyse(rows, names, *, min_cohort=50) -> dict:
    """Every cohort's position in every feature, with the shift and its z."""
    worst = {id(r) for r in sorted(rows, key=lambda r: r["_r"])[: len(rows) // 10]}
    best = {id(r) for r in sorted(rows, key=lambda r: -r["_r"])[: len(rows) // 10]}
    cohorts = dict(COHORTS)
    cohorts["worst_decile"] = lambda r: id(r) in worst
    cohorts["best_decile"] = lambda r: id(r) in best
    members = {k: [r for r in rows if p(r)] for k, p in cohorts.items()}

    out: dict[str, dict] = {k: {"n": len(v), "features": []} for k, v in members.items()}
    for f in names:
        pos = midrank_positions(rows, f)
        base = [pos[id(r)] for r in rows if id(r) in pos]
        if len(base) < 1000:
            continue
        mb = sum(base) / len(base)
        var = sum((x - mb) ** 2 for x in base) / (len(base) - 1)
        sd = math.sqrt(var) if var > 0 else 0.0
        for name, group in members.items():
            vals = [pos[id(r)] for r in group if id(r) in pos]
            if len(vals) < min_cohort or sd == 0:
                continue
            mc = sum(vals) / len(vals)
            out[name]["features"].append({
                "feature": f,
                "cohort_position": round(mc, 4),
                "baseline_position": round(mb, 4),
                "shift": round(mc - mb, 4),
                "z": round((mc - mb) / (sd / math.sqrt(len(vals))), 2),
            })
    for v in out.values():
        v["features"].sort(key=lambda d: -abs(d["z"]))
    return out


def payout_channels(rows) -> dict:
    """Where the total R actually comes from, by exit type.

    The rule has three exits and they are not three shades of the same
    thing: a target is always +10R, a stop always -1R, and the close
    exit is whatever the day left. Knowing which channel carries the
    edge decides which states matter.
    """
    total = sum(r["_r"] for r in rows)
    out = {"trades": len(rows), "total_r": round(total, 1), "channels": {}}
    for exit_kind in ("target", "stop", "close"):
        g = [r for r in rows if r["_exit"] == exit_kind]
        if not g:
            continue
        s = sum(r["_r"] for r in g)
        out["channels"][exit_kind] = {
            "n": len(g),
            "share_of_trades": round(len(g) / len(rows), 4),
            "sum_r": round(s, 1),
            "mean_r": round(s / len(g), 4),
            "share_of_total_r": round(s / total, 3) if total else None,
            "r_per_trade_taken": round(s / len(rows), 5),
        }
    closes = [r["_r"] for r in rows if r["_exit"] == "close"]
    if closes:
        closes.sort()
        out["close_exit_quantiles"] = {
            q: round(closes[int(p * (len(closes) - 1))], 4)
            for q, p in (("p05", .05), ("p25", .25), ("p50", .5),
                         ("p75", .75), ("p95", .95))
        }
    return out
