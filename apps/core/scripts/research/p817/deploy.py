"""P817 deployment — baskets, per-asset execution limits, and kill-shots.

Three jobs the earlier milestones each did half of.

**Baskets.** P816 measured configurations one at a time. The brief asks
for four portfolios optimised against four different objectives, which
is the right framing because those objectives genuinely disagree: the
highest-expectancy basket and the highest-payout basket are not the
same set of instruments, and pretending otherwise is how a deployment
ends up optimising Sharpe by accident.

**Per-asset execution limits.** A single blended slippage figure hides
the thing a deployment needs: *which instrument breaks first*. Cost
tolerance is `breakeven_bps - assumed_cost_bps`, and it varies by a
factor of thirty across this universe. Latency tolerance cannot be
derived and has to be re-walked.

**Kill-shots.** Five attempts to break the thesis, of which two are
randomisation controls. A randomisation control is the only test that
distinguishes "the weekday matters" from "some five-way split of the
data matters", and neither P815 nor P816 ran one.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict

SEED = 817_0029


def net_bps(r, *, multiple: float = 1.0) -> float:
    """R net of this instrument's own round-trip cost in basis points."""
    return r["_r"] - multiple * r["_cost_bps"] * (r["_entry"] / r["_risk"]) / 1e4


def stats(rows, *, multiple: float = 1.0) -> dict:
    n = len(rows)
    if n < 100:
        return {"n": n, "usable": False}
    g = sum(r["_r"] for r in rows) / n
    nb = sum(net_bps(r, multiple=multiple) for r in rows) / n
    burden = sum(r["_entry"] / r["_risk"] / 1e4 for r in rows) / n
    cost = sum(r["_cost_bps"] for r in rows) / n
    sd = math.sqrt(sum((r["_r"] - g) ** 2 for r in rows) / (n - 1))
    days = len({r["_day"] for r in rows})
    peak = eq = worst = 0.0
    for d in sorted({r["_day"] for r in rows}):
        same = [net_bps(r, multiple=multiple) for r in rows if r["_day"] == d]
        eq += sum(same) / len(same)
        peak = max(peak, eq)
        worst = min(worst, eq - peak)
    return {
        "usable": True, "n": n, "trading_days": days,
        "trades_per_day": round(n / days, 2),
        "gross": round(g, 5), "t": round(g / (sd / math.sqrt(n)), 2),
        "net": round(nb, 5),
        "breakeven_bps": round(g / burden, 2) if burden else None,
        "mean_cost_bps": round(cost, 2),
        "cost_tolerance_bps": round(g / burden - cost, 2) if burden else None,
        "max_drawdown_r": round(worst, 2),
        "win_rate": round(sum(1 for r in rows if r["_r"] > 0) / n, 4),
    }


def per_asset_execution(rows) -> list[dict]:
    """Cost tolerance per instrument: which one breaks first, and by how much."""
    out = []
    for sym in sorted({r["_symbol"] for r in rows}):
        sub = [r for r in rows if r["_symbol"] == sym]
        s = stats(sub)
        if not s.get("usable"):
            continue
        s["symbol"] = sym
        s["asset_class"] = sub[0]["_class"]
        # the multiple of the assumed cost at which net expectancy hits zero
        s["survivable_cost_multiple"] = (
            round(s["breakeven_bps"] / s["mean_cost_bps"], 2)
            if s["mean_cost_bps"] else None)
        out.append(s)
    out.sort(key=lambda r: -(r["survivable_cost_multiple"] or 0))
    return out


# ------------------------------------------------------------ baskets

def build_baskets(rows, per_asset, *, payout_of, sizes=(3, 5, 8, 12)) -> dict:
    """Four portfolios, four objectives, each chosen by its own criterion.

    Every ranking is computed on the *discovery and validation* splits
    only and then read on holdout, so a basket is never chosen using
    the data it is scored on.
    """
    fit = [r for r in rows if r["_split"] in ("discovery", "validation")]
    rank_src = {}
    for sym in sorted({r["_symbol"] for r in fit}):
        sub = [r for r in fit if r["_symbol"] == sym]
        s = stats(sub)
        if s.get("usable"):
            rank_src[sym] = s

    orders = {
        "A. highest expectancy": sorted(
            rank_src, key=lambda s: -rank_src[s]["gross"]),
        "D. highest robustness": sorted(
            rank_src, key=lambda s: -(rank_src[s]["cost_tolerance_bps"] or -99)),
    }
    # B and C need the barrier model, so they are scored not sorted
    out: dict = {"ranking_source": "discovery + validation only",
                 "per_asset_fit": rank_src, "baskets": []}
    cands: list[tuple[str, list[str]]] = []
    for label, order in orders.items():
        for k in sizes:
            cands.append((f"{label} (top {k})", order[:k]))
    # B and C: search the same candidate sets, pick by pass / by payout
    seen = {tuple(sorted(c)) for _l, c in cands}
    for k in sizes:
        by_t = sorted(rank_src, key=lambda s: -rank_src[s]["t"])[:k]
        if tuple(sorted(by_t)) not in seen:
            cands.append((f"by t-statistic (top {k})", by_t))
            seen.add(tuple(sorted(by_t)))

    for label, syms in cands:
        sub = [r for r in rows if r["_symbol"] in syms]
        hold = [r for r in sub if r["_split"] == "holdout"]
        s_all, s_hold = stats(sub), stats(hold)
        p, y, p90, y90 = payout_of(sub)
        out["baskets"].append({
            "label": label, "instruments": syms, "size": len(syms),
            "all": s_all, "holdout": s_hold,
            "pass": p, "payout": y, "pass_90d": p90, "payout_90d": y90,
        })
    return out


# ---------------------------------------------------------- kill-shots

def ablate(rows, filters, payout_of) -> list[dict]:
    """Remove each filter in turn from the full stack and measure the loss."""
    out = []
    full = [r for r in rows if all(f(r) for f in filters.values())]
    base = stats(full)
    _p, y, _p9, y9 = payout_of(full)
    out.append({"removed": "nothing (the full stack)", **base,
                "payout": y, "payout_90d": y9})
    for name in filters:
        keep = {k: v for k, v in filters.items() if k != name}
        sub = [r for r in rows if all(f(r) for f in keep.values())]
        s = stats(sub)
        _p2, y2, _p9b, y92 = payout_of(sub)
        out.append({"removed": name, **s, "payout": y2, "payout_90d": y92,
                    "delta_gross": round(s["gross"] - base["gross"], 5),
                    "delta_payout": round((y2 or 0) - (y or 0), 4)})
    return out


def randomise_labels(rows, field, *, seed: int = SEED, blocks: str = "_month"):
    """Shuffle a state label within month blocks, preserving its marginal.

    This is the control neither P815 nor P816 ran, and it is the only
    one that separates "the weekday matters" from "some five-way split
    of this data matters". The marginal distribution of the label is
    preserved exactly; only its alignment to outcomes is destroyed, and
    it is destroyed within months so that any calendar drift in the
    label survives into the null.
    """
    rng = random.Random(seed)
    by_block: dict[str, list[int]] = defaultdict(list)
    for i, r in enumerate(rows):
        by_block[r["_day"][:7]].append(i)
    shuffled = [dict(r) for r in rows]
    for idxs in by_block.values():
        vals = [rows[i][field] for i in idxs]
        rng.shuffle(vals)
        for i, v in zip(idxs, vals, strict=True):
            shuffled[i][field] = v
    return shuffled


def randomisation_control(rows, field, keep, *, draws: int = 200,
                          seed: int = SEED) -> dict:
    """How large a contrast does a shuffled label produce, and how often?"""
    real = [r["_r"] for r in rows if keep(r)]
    rest = [r["_r"] for r in rows if not keep(r)]
    if len(real) < 200 or len(rest) < 200:
        return {"ran": False}
    observed = sum(real) / len(real) - sum(rest) / len(rest)
    null = []
    for d in range(draws):
        sh = randomise_labels(rows, field, seed=seed + d)
        a = [r["_r"] for r in sh if keep(r)]
        b = [r["_r"] for r in sh if not keep(r)]
        if len(a) > 50 and len(b) > 50:
            null.append(sum(a) / len(a) - sum(b) / len(b))
    if not null:
        return {"ran": False}
    null.sort()
    beat = sum(1 for x in null if abs(x) >= abs(observed))
    return {
        "ran": True, "field": field, "draws": len(null),
        "observed_difference": round(observed, 5),
        "null_abs_p95": round(sorted(abs(x) for x in null)[int(0.95 * len(null))], 5),
        "p": round((beat + 1) / (len(null) + 1), 5),
        "survives": (beat + 1) / (len(null) + 1) < 0.05,
    }


def leave_one_class_out(rows, filters) -> list[dict]:
    """Does any single asset class carry the result?"""
    out = []
    classes = sorted({r["_class"] for r in rows})
    full = [r for r in rows if all(f(r) for f in filters.values())]
    base = stats(full)["gross"]
    for c in classes:
        sub = [r for r in full if r["_class"] != c]
        s = stats(sub)
        if s.get("usable"):
            out.append({"dropped": c, "gross": s["gross"], "t": s["t"],
                        "delta": round(s["gross"] - base, 5)})
    out.sort(key=lambda r: r["gross"])
    return out
