"""P812 holdouts — does a condition work anywhere it was not found?

A filter discovered on 2008-2016 that works on 2008-2016 has said
nothing. The brief lists five ways of asking whether it has said
anything at all, and each is a different question:

* **the pre-registered splits** ask whether it works in a period chosen
  before the search began;
* **leave-one-year-out** asks whether it depends on a single year;
* **leave-one-instrument-out** asks whether it depends on a single
  ticker;
* **regime holdouts** ask whether it only works in bull markets, or only
  in crises;
* **walk-forward** asks the operational question: if the condition had
  been re-derived from everything known at the time and applied to the
  next year only, what would it have returned?

Walk-forward is the strictest of the five and the only one that
simulates use. A condition can pass the other four and still fail it,
because the other four all let the analyst stand outside time.
"""

from __future__ import annotations

import math
from collections import defaultdict


def mean(v) -> float:
    v = list(v)
    return sum(v) / len(v) if v else float("nan")


def stats(rows, *, cost_bps=0.0) -> dict:
    if not rows:
        return {"n": 0, "expectancy": None}
    vals = [r["_r"] - cost_bps * (r["_entry"] / r["_risk"]) / 1e4 for r in rows]
    n = len(vals)
    m = sum(vals) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in vals) / (n - 1)) if n > 1 else 0.0
    se = sd / math.sqrt(n) if n else float("nan")
    return {
        "n": n,
        "expectancy": round(m, 5),
        "se": round(se, 5),
        "t": round(m / se, 3) if se else None,
        "target_rate": round(sum(1 for r in rows if r["_exit"] == "target") / n, 5),
        "stop_rate": round(sum(1 for r in rows if r["_exit"] == "stop") / n, 4),
    }


def contrast(rows, keep, *, cost_bps=0.0) -> dict:
    """What `keep` selects against what it rejects, and against everything.

    `keep` is a predicate on a row. The number that matters is not the
    selected set's expectancy but the difference between the selected and
    the rejected, because a filter that selects half the trades and
    raises expectancy by nothing has done nothing.
    """
    inside = [r for r in rows if keep(r)]
    outside = [r for r in rows if not keep(r)]
    a, b = stats(inside, cost_bps=cost_bps), stats(outside, cost_bps=cost_bps)
    all_s = stats(rows, cost_bps=cost_bps)
    d = None
    t = None
    if a["n"] > 1 and b["n"] > 1:
        d = a["expectancy"] - b["expectancy"]
        se = math.sqrt(a["se"] ** 2 + b["se"] ** 2)
        t = round(d / se, 3) if se else None
    return {
        "selected": a,
        "rejected": b,
        "all": all_s,
        "selectivity": round(a["n"] / all_s["n"], 4) if all_s["n"] else None,
        "difference": round(d, 5) if d is not None else None,
        "t_difference": t,
        "lift_over_all": (
            round(a["expectancy"] - all_s["expectancy"], 5)
            if a["n"] and all_s["n"] else None),
    }


def by_year(rows, keep, *, cost_bps=0.0) -> dict:
    years = defaultdict(list)
    for r in rows:
        years[r["_year"]].append(r)
    out = {}
    for y, g in sorted(years.items()):
        out[str(y)] = contrast(g, keep, cost_bps=cost_bps)
    diffs = [v["difference"] for v in out.values()
             if v["difference"] is not None and v["selected"]["n"] >= 30]
    return {
        "per_year": out,
        "years": len(diffs),
        "years_positive": sum(1 for d in diffs if d > 0),
        "median_difference": round(sorted(diffs)[len(diffs) // 2], 5) if diffs else None,
        "worst_year": round(min(diffs), 5) if diffs else None,
        "best_year": round(max(diffs), 5) if diffs else None,
    }


def leave_one_out(rows, keep, key, *, cost_bps=0.0) -> dict:
    """Refit nothing; just drop one group at a time and re-measure."""
    groups = sorted({key(r) for r in rows})
    out = {}
    for g in groups:
        kept = [r for r in rows if key(r) != g]
        out[str(g)] = contrast(kept, keep, cost_bps=cost_bps)
    diffs = [v["difference"] for v in out.values() if v["difference"] is not None]
    full = contrast(rows, keep, cost_bps=cost_bps)["difference"]
    return {
        "dropped": out,
        "groups": len(groups),
        "all_positive": all(d > 0 for d in diffs) if diffs else False,
        "min_difference": round(min(diffs), 5) if diffs else None,
        "max_difference": round(max(diffs), 5) if diffs else None,
        "full_sample_difference": full,
        "most_influential": (
            min(out.items(), key=lambda kv: kv[1]["difference"]
                if kv[1]["difference"] is not None else 9)[0] if diffs else None),
    }


def by_regime(rows, keep, *, cost_bps=0.0) -> dict:
    out = {}
    for name, flag in (("bull", "regime_bull"), ("bear", "regime_bear"),
                       ("crisis", "regime_crisis")):
        g = [r for r in rows if r.get(flag) == 1.0]
        if len(g) >= 200:
            out[name] = contrast(g, keep, cost_bps=cost_bps)
    diffs = [v["difference"] for v in out.values() if v["difference"] is not None]
    return {
        "per_regime": out,
        "all_positive": all(d > 0 for d in diffs) if diffs else False,
        "min_difference": round(min(diffs), 5) if diffs else None,
    }


def walk_forward(rows, chooser, *, min_years=4, cost_bps=0.0) -> dict:
    """Re-derive the condition each year from the past, apply it to the next.

    `chooser(past_rows)` returns a predicate. It may look at anything in
    `past_rows` and nothing else. The result is the concatenation of
    each year's out-of-sample trades, so the reported expectancy is one
    a trader could actually have had.
    """
    years = sorted({r["_year"] for r in rows})
    taken: list[dict] = []
    all_next: list[dict] = []
    log = []
    for i, y in enumerate(years):
        if i < min_years:
            continue
        past = [r for r in rows if r["_year"] < y]
        future = [r for r in rows if r["_year"] == y]
        if not past or not future:
            continue
        keep = chooser(past)
        if keep is None:
            log.append({"year": y, "chose": None})
            continue
        sel = [r for r in future if keep(r)]
        taken.extend(sel)
        all_next.extend(future)
        s = stats(sel, cost_bps=cost_bps)
        b = stats(future, cost_bps=cost_bps)
        log.append({
            "year": y,
            "n_selected": s["n"],
            "selected": s["expectancy"],
            "baseline": b["expectancy"],
            "lift": (round(s["expectancy"] - b["expectancy"], 5)
                     if s["n"] and b["n"] else None),
        })
    lifts = [x["lift"] for x in log if x.get("lift") is not None]
    return {
        "years": len(lifts),
        "years_positive": sum(1 for x in lifts if x > 0),
        "pooled_selected": stats(taken, cost_bps=cost_bps),
        "pooled_baseline": stats(all_next, cost_bps=cost_bps),
        "pooled_lift": (
            round(stats(taken, cost_bps=cost_bps)["expectancy"]
                  - stats(all_next, cost_bps=cost_bps)["expectancy"], 5)
            if taken and all_next else None),
        "median_lift": round(sorted(lifts)[len(lifts) // 2], 5) if lifts else None,
        "per_year": log,
    }


def gauntlet(rows, keep, chooser=None, *, cost_bps=0.0) -> dict:
    """Every holdout the brief names, run on one condition."""
    out = {
        "full": contrast(rows, keep, cost_bps=cost_bps),
        "splits": {
            s: contrast([r for r in rows if r["_split"] == s], keep, cost_bps=cost_bps)
            for s in ("discovery", "validation", "holdout")
        },
        "leave_one_year_out": leave_one_out(rows, keep, lambda r: r["_year"],
                                            cost_bps=cost_bps),
        "leave_one_instrument_out": leave_one_out(rows, keep, lambda r: r["_symbol"],
                                                  cost_bps=cost_bps),
        "by_year": by_year(rows, keep, cost_bps=cost_bps),
        "by_regime": by_regime(rows, keep, cost_bps=cost_bps),
    }
    if chooser is not None:
        out["walk_forward"] = walk_forward(rows, chooser, cost_bps=cost_bps)
    # The verdict is deliberately harsh: a condition passes only if it
    # helps out of sample, in most years, with no year or instrument
    # carrying it, and in every regime with a usable sample.
    v = out["splits"]
    out["verdict"] = {
        "validation_positive": bool(v["validation"]["difference"] is not None
                                    and v["validation"]["difference"] > 0),
        "holdout_positive": bool(v["holdout"]["difference"] is not None
                                 and v["holdout"]["difference"] > 0),
        "every_year_dropped_positive": out["leave_one_year_out"]["all_positive"],
        "every_instrument_dropped_positive":
            out["leave_one_instrument_out"]["all_positive"],
        "majority_of_years_positive": bool(
            out["by_year"]["years"] and
            out["by_year"]["years_positive"] / out["by_year"]["years"] > 0.5),
        "every_regime_positive": out["by_regime"]["all_positive"],
    }
    out["verdict"]["survives"] = all(out["verdict"].values())
    return out
