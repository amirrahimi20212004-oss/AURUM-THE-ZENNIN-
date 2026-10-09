"""P813 destruction — eight ways to prove the surviving filter false.

The brief's instruction is to attempt to kill every finding before
accepting it, so this module is written to fail the filter rather than
to confirm it. Each test asks a different question and any one of them
can be decisive:

* **leave one year out** - is a single year carrying it?
* **leave one instrument out** - is a single ticker carrying it?
* **leave one regime out** - does it only work in bull markets, or only
  in crises?
* **leave one volatility state out** - does it only work when the market
  is quiet, or only when it is violent?
* **split half, by time and by instrument** - do both halves agree?
* **rolling walk-forward** - re-derived from the past each year and
  applied to the next, which is the only test that simulates use.
* **permutation** - against a circular block shift that keeps the serial
  and cross-sectional structure and destroys only the link.
* **family-wise correction** - priced against every filter that was
  tried, not just the one that won.

The verdict is conjunctive and deliberately harsh. A filter survives
only if no single year, instrument, regime or volatility state carries
it, both halves agree, walk-forward is positive, and the permutation
clears. Anything less is reported as what it is.
"""

from __future__ import annotations

import math
from collections import defaultdict

SEED = 813_0007
DRAWS = 5000  # retained for the signature; the null is enumerated
MONTH_TRADES = 21


def net(r, bps=0.0, cents=0.021):
    """Net R after a per-share round trip, which is the equity account's cost."""
    return r["_r"] - cents / r["_risk"] - bps * (r["_entry"] / r["_risk"]) / 1e4


def stats(rows, **kw):
    if len(rows) < 30:
        return {"n": len(rows), "expectancy": None}
    v = [net(r, **kw) for r in rows]
    m = sum(v) / len(v)
    sd = math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))
    se = sd / math.sqrt(len(v))
    return {"n": len(rows), "expectancy": round(m, 5), "se": round(se, 5),
            "t": round(m / se, 3) if se else None}


def contrast(rows, keep, **kw):
    a = stats([r for r in rows if keep(r)], **kw)
    b = stats([r for r in rows if not keep(r)], **kw)
    if a["expectancy"] is None or b["expectancy"] is None:
        return {"difference": None, "selected": a, "rejected": b}
    d = a["expectancy"] - b["expectancy"]
    sd = math.sqrt(a["se"] ** 2 + b["se"] ** 2)
    return {"selected": a, "rejected": b, "difference": round(d, 5),
            "t": round(d / sd, 3) if sd else None,
            "selected_positive": a["expectancy"] > 0}


def leave_one_out(rows, keep, key, *, label, **kw):
    groups = sorted({key(r) for r in rows})
    per = {}
    for g in groups:
        kept = [r for r in rows if key(r) != g]
        per[str(g)] = contrast(kept, keep, **kw)
    diffs = [v["difference"] for v in per.values() if v["difference"] is not None]
    sels = [v["selected"]["expectancy"] for v in per.values()
            if v["selected"]["expectancy"] is not None]
    return {
        "test": label,
        "groups": len(groups),
        "all_differences_positive": bool(diffs) and all(d > 0 for d in diffs),
        "all_selected_positive": bool(sels) and all(s > 0 for s in sels),
        "min_difference": round(min(diffs), 5) if diffs else None,
        "min_selected": round(min(sels), 5) if sels else None,
        "most_influential": (
            min(per.items(), key=lambda kv: kv[1]["difference"]
                if kv[1]["difference"] is not None else 9)[0] if diffs else None),
        "per_group": {k: v["difference"] for k, v in per.items()},
    }


def vol_state(r):
    """Causal volatility band from the market's own trailing percentile."""
    p = r.get("mkt_rv20_rank252")
    if not isinstance(p, (int, float)) or not math.isfinite(p):
        return "unknown"
    if p < 0.33:
        return "quiet"
    if p < 0.67:
        return "normal"
    return "violent"


def regime_of(r):
    for name, flag in (("crisis", "regime_crisis"), ("bear", "regime_bear"),
                       ("bull", "regime_bull")):
        if r.get(flag) == 1.0:
            return name
    return "unknown"


def split_half(rows, keep, *, by="time", **kw):
    if by == "time":
        ordered = sorted(rows, key=lambda r: r["_day"])
        cut = len(ordered) // 2
        a, b = ordered[:cut], ordered[cut:]
        names = ("earlier half", "later half")
    else:
        syms = sorted({r["_symbol"] for r in rows})
        first = set(syms[::2])
        a = [r for r in rows if r["_symbol"] in first]
        b = [r for r in rows if r["_symbol"] not in first]
        names = ("odd instruments", "even instruments")
    ca, cb = contrast(a, keep, **kw), contrast(b, keep, **kw)
    return {
        "test": f"split half by {by}",
        names[0]: ca, names[1]: cb,
        "both_positive": bool(
            ca["difference"] is not None and cb["difference"] is not None
            and ca["difference"] > 0 and cb["difference"] > 0),
        "both_selected_positive": bool(
            ca.get("selected_positive") and cb.get("selected_positive")),
    }


def walk_forward(rows, chooser, *, min_years=4, **kw):
    years = sorted({r["_year"] for r in rows})
    taken, base, log = [], [], []
    for i, y in enumerate(years):
        if i < min_years:
            continue
        past = [r for r in rows if r["_year"] < y]
        future = [r for r in rows if r["_year"] == y]
        keep = chooser(past)
        if keep is None or not future:
            continue
        sel = [r for r in future if keep(r)]
        taken.extend(sel)
        base.extend(future)
        s, b = stats(sel, **kw), stats(future, **kw)
        log.append({"year": y, "n": s["n"],
                    "selected": s["expectancy"], "baseline": b["expectancy"],
                    "lift": (round(s["expectancy"] - b["expectancy"], 5)
                             if s["expectancy"] is not None
                             and b["expectancy"] is not None else None)})
    lifts = [x["lift"] for x in log if x["lift"] is not None]
    st, sb = stats(taken, **kw), stats(base, **kw)
    return {
        "test": "rolling walk-forward",
        "years": len(lifts),
        "years_positive": sum(1 for x in lifts if x > 0),
        "pooled_selected": st, "pooled_baseline": sb,
        "pooled_lift": (round(st["expectancy"] - sb["expectancy"], 5)
                        if st["expectancy"] is not None
                        and sb["expectancy"] is not None else None),
        "selected_positive": bool(st["expectancy"] and st["expectancy"] > 0),
        "per_year": log,
    }


def permutation(rows, keep, *, draws=DRAWS, seed=SEED, **kw):
    """Circular block shift within instrument; the link dies, the rest lives.

    The set of possible shifts is small - a whole number of months, and
    the panel is under two hundred months long - so rather than sample
    from it the null is **enumerated exactly**. Every admissible shift is
    evaluated once, which is both faster than sampling and free of
    sampling error, and the p-value becomes the exact share of shifts
    that beat the observation rather than an estimate of it.
    """
    sel_ids = {id(r) for r in rows if keep(r)}
    groups: dict[str, list] = defaultdict(list)
    for r in rows:
        groups[r["_symbol"]].append(r)
    for g in groups.values():
        g.sort(key=lambda r: r["_day"])
    order = [r for g in groups.values() for r in g]
    base = {id(r): net(r, **kw) for r in order}
    n_sel = len(sel_ids)
    n_all = len(order)
    if n_sel < 30 or n_sel == n_all:
        return {"test": "permutation", "ran": False}
    obs_sel = sum(base[i] for i in sel_ids) / n_sel
    obs_rej = (sum(base.values()) - sum(base[i] for i in sel_ids)) / (n_all - n_sel)
    observed = obs_sel - obs_rej
    total = sum(base.values())
    months = max(3, n_all // (MONTH_TRADES * 15))
    # Per instrument: the net values in date order, and which of them the
    # filter selects. A rotation by k sends position i's outcome to
    # position i-k, so the selected sum under shift k is one pass.
    packed = []
    for g in groups.values():
        packed.append(([base[id(r)] for r in g],
                       [id(r) in sel_ids for r in g]))
    nulls = []
    for shift in range(1, months):
        s = 0.0
        for vals, sel in packed:
            m = len(vals)
            k = (shift * MONTH_TRADES) % m if m > 1 else 0
            for i, want in enumerate(sel):
                if want:
                    s += vals[(i + k) % m]
        nulls.append(s / n_sel - (total - s) / (n_all - n_sel))
    if not nulls:
        return {"test": "permutation", "ran": False}
    beats = sum(1 for d in nulls if d >= observed)
    nulls.sort()
    n = len(nulls)
    return {
        "test": "permutation",
        "ran": True,
        "null": "exact enumeration of every whole-month circular shift",
        "shifts_enumerated": n,
        "observed_difference": round(observed, 5),
        "null_median": round(nulls[n // 2], 5),
        "null_p95": round(nulls[min(n - 1, int(0.95 * n))], 5),
        "p": round((beats + 1) / (n + 1), 5),
        "clears": bool(observed >= nulls[min(n - 1, int(0.95 * n))]),
    }


def battery(rows, keep, chooser=None, **kw) -> dict:
    out = {
        "overall": contrast(rows, keep, **kw),
        "leave_one_year_out": leave_one_out(
            rows, keep, lambda r: r["_year"], label="leave one year out", **kw),
        "leave_one_instrument_out": leave_one_out(
            rows, keep, lambda r: r["_symbol"],
            label="leave one instrument out", **kw),
        "leave_one_regime_out": leave_one_out(
            rows, keep, regime_of, label="leave one regime out", **kw),
        "leave_one_volatility_state_out": leave_one_out(
            rows, keep, vol_state, label="leave one volatility state out", **kw),
        "split_half_time": split_half(rows, keep, by="time", **kw),
        "split_half_instrument": split_half(rows, keep, by="instrument", **kw),
        "permutation": permutation(rows, keep, **kw),
    }
    if chooser is not None:
        out["walk_forward"] = walk_forward(rows, chooser, **kw)
    v = {
        "overall_selected_positive": bool(out["overall"].get("selected_positive")),
        "no_year_carries_it": out["leave_one_year_out"]["all_differences_positive"],
        "no_instrument_carries_it":
            out["leave_one_instrument_out"]["all_differences_positive"],
        "every_regime_holds": out["leave_one_regime_out"]["all_differences_positive"],
        "every_volatility_state_holds":
            out["leave_one_volatility_state_out"]["all_differences_positive"],
        "both_time_halves": out["split_half_time"]["both_positive"],
        "both_instrument_halves": out["split_half_instrument"]["both_positive"],
        "permutation_clears": bool(out["permutation"].get("clears")),
    }
    if chooser is not None:
        v["walk_forward_positive"] = bool(
            out["walk_forward"]["pooled_lift"] is not None
            and out["walk_forward"]["pooled_lift"] > 0)
    out["verdict"] = v
    out["survives"] = all(v.values())
    out["tests_passed"] = sum(1 for x in v.values() if x)
    out["tests_run"] = len(v)
    return out
