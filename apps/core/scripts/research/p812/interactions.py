"""P812 interactions — is the concentration additive, or does it need pairs?

An exhaustive two-way search over eighty features is three thousand
pairs and twelve thousand cells, which would find plenty and mean
nothing. So the pairs tested here are declared in advance and there are
ten of them, chosen to match the shape the brief asks about: one axis
describing the state of the market, one describing the geometry of this
morning's range, crossed.

Each pair gives a two-by-two table, cut at each instrument's own median
so that the cells are relative states rather than tickers. The quantity
of interest is not any cell's expectancy but the **interaction
contrast**

    (high-high minus high-low) minus (low-high minus low-low)

which is zero when the two axes simply add. A contrast indistinguishable
from zero means the brief's answer is "additive", and the pair need not
be carried further.

Every cell must hold at least two hundred trades or the pair is dropped
unmeasured, which is the sample-size rejection the brief requires.
"""

from __future__ import annotations

import math
from collections import defaultdict

MIN_CELL = 200

# The state axis: how much risk the world was carrying before the open.
# Realised-volatility percentiles stand in for the VIX block the vendor
# cannot serve; the overnight pair is measured in foreign exchange.
STATE_AXES = [
    ("mkt_rv20_rank252", "market realised vol percentile"),
    ("atr_rank252", "instrument ATR percentile"),
    ("mkt_drawdown252", "market drawdown from its year high"),
    ("on_fx_range", "overnight currency range"),
    ("on_fx_efficiency", "overnight trend, path efficiency"),
]

# The geometry axis: how wide this morning's range was, which decides
# both how far the target sits and how much friction the trade pays.
GEOMETRY_AXES = [
    ("or_width_rank252", "opening range percentile"),
    ("stop_pct", "stop width"),
]


def _median_split(rows, feature):
    """Above/below each instrument's own median of `feature`."""
    groups: dict[str, list] = defaultdict(list)
    for r in rows:
        v = r.get(feature)
        if isinstance(v, (int, float)) and math.isfinite(v):
            groups[r["_symbol"]].append(r)
    side: dict[int, int] = {}
    for g in groups.values():
        if len(g) < 20:
            continue
        g.sort(key=lambda r: r[feature])
        cut = len(g) // 2
        for i, r in enumerate(g):
            side[id(r)] = 0 if i < cut else 1
    return side


def pair(rows, a, b, *, cost_bps=0.0) -> dict:
    """One two-by-two table and its interaction contrast."""
    import holdout

    sa, sb = _median_split(rows, a), _median_split(rows, b)
    cells: dict[tuple[int, int], list] = defaultdict(list)
    for r in rows:
        if id(r) in sa and id(r) in sb:
            cells[(sa[id(r)], sb[id(r)])].append(r)
    if len(cells) < 4 or min(len(v) for v in cells.values()) < MIN_CELL:
        return {
            "state": a, "geometry": b, "usable": False,
            "reason": (f"a cell holds fewer than {MIN_CELL} trades"
                       if cells else "axes do not overlap"),
            "cell_sizes": {f"{k[0]}{k[1]}": len(v) for k, v in cells.items()},
        }
    stats = {k: holdout.stats(v, cost_bps=cost_bps) for k, v in cells.items()}
    e = {k: v["expectancy"] for k, v in stats.items()}
    se = {k: v["se"] for k, v in stats.items()}
    contrast = (e[(1, 1)] - e[(1, 0)]) - (e[(0, 1)] - e[(0, 0)])
    se_c = math.sqrt(sum(s * s for s in se.values()))
    return {
        "state": a,
        "geometry": b,
        "usable": True,
        "cells": {
            "low_state_low_geometry": {**stats[(0, 0)]},
            "low_state_high_geometry": {**stats[(0, 1)]},
            "high_state_low_geometry": {**stats[(1, 0)]},
            "high_state_high_geometry": {**stats[(1, 1)]},
        },
        "best_cell": max(e, key=lambda k: e[k]).__str__(),
        "worst_cell": min(e, key=lambda k: e[k]).__str__(),
        "spread": round(max(e.values()) - min(e.values()), 5),
        "interaction_contrast": round(contrast, 5),
        "t_interaction": round(contrast / se_c, 3) if se_c else None,
        "additive": bool(se_c and abs(contrast / se_c) < 2.0),
    }


def survey(rows, *, cost_bps=0.0) -> dict:
    out = []
    for a, _la in STATE_AXES:
        for b, _lb in GEOMETRY_AXES:
            out.append(pair(rows, a, b, cost_bps=cost_bps))
    live = [o for o in out if o.get("usable")]
    strong = [o for o in live if o["t_interaction"] is not None
              and abs(o["t_interaction"]) >= 2.0]
    return {
        "pairs_declared": len(STATE_AXES) * len(GEOMETRY_AXES),
        "pairs_measured": len(live),
        "pairs_with_interaction_t_over_2": len(strong),
        "expected_by_chance_at_2_sigma": round(0.0455 * len(live), 2),
        "verdict": (
            "additive" if len(strong) <= 0.0455 * len(live) + 1
            else "interaction-driven"),
        "pairs": out,
    }
