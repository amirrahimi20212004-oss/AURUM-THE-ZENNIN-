"""P818 Phases 4-8 scanning, and Phase 10 attribution.

Two jobs that look similar and are not. Scanning asks whether a
variable separates good trades from bad ones. Attribution asks how
much of the edge a whole family of variables is responsible for. The
first is a hypothesis test and needs a multiplicity correction; the
second is a prediction problem and needs a holdout.

**Bins are frozen on discovery and never refitted.** A quintile
boundary recomputed on the holdout is a boundary that has seen the
holdout. That sounds pedantic until you notice it is how a
"top-quintile effect" can be manufactured from noise: let the boundary
move and it will find the trades it needs.

**The contrast is declared, not chosen.** For an ordered variable it is
the top bin minus the bottom bin — a direction fixed before looking,
so a variable that works the other way round counts against itself
rather than being quietly re-read. For a categorical variable, where
there is no order to appeal to, it is the best level against the rest,
and the maximum-statistic correction pays for the selection.
"""

from __future__ import annotations

from stats import from_sums, pearson, randomisation, two_sided_p

DISCOVERY_END = "2020-01-01"
VALIDATION_END = "2023-01-01"
MIN_CELL = 120


def split_of(day: str) -> str:
    if day < DISCOVERY_END:
        return "discovery"
    return "validation" if day < VALIDATION_END else "holdout"


def quantile_edges(values, k: int = 5):
    v = sorted(x for x in values if x is not None)
    if len(v) < k * 40:
        return None
    return [v[int(i * len(v) / k)] for i in range(1, k)]


def bin_of(x, edges) -> int | None:
    if x is None or edges is None:
        return None
    lo, hi = 0, len(edges)
    while lo < hi:
        mid = (lo + hi) // 2
        if x < edges[mid]:
            hi = mid
        else:
            lo = mid + 1
    return lo


def within_instrument(rows, names, *, key="_symbol"):
    """Replace each ordered variable by its rank inside its own instrument.

    Without this, half the scan measures instrument identity. Average
    true range spans a factor of three million across this panel — NQ
    is quoted in thousands and EUR/USD in units — so sorting trades by
    raw ATR sorts them by which instrument they came from, and since
    index futures earn and FX loses, "high ATR pays" comes out with a
    t-statistic of ten while saying nothing at all about volatility.

    The reference distribution is each instrument's *discovery* slice
    only. Ranking against the full sample would let an instrument's
    later behaviour set the boundary that its earlier trades are
    scored against, which is a small leak and a real one.
    """
    refs: dict[tuple, list[float]] = {}
    ordered = []
    for n in names:
        disc = [r.get(n) for r in rows
                if split_of(r["_day"]) == "discovery"]
        numeric = [x for x in disc if isinstance(x, (int, float))]
        if numeric and len({x for x in disc if x is not None}) > 8:
            ordered.append(n)
    for r in rows:
        if split_of(r["_day"]) != "discovery":
            continue
        for n in ordered:
            v = r.get(n)
            if v is not None:
                refs.setdefault((r[key], n), []).append(v)
    for k in refs:
        refs[k].sort()
    out = []
    for r in rows:
        d = dict(r)
        for n in ordered:
            v = r.get(n)
            ref = refs.get((r[key], n))
            if v is None or not ref or len(ref) < 100:
                d[n] = None
                continue
            lo, hi = 0, len(ref)
            while lo < hi:
                mid = (lo + hi) // 2
                if ref[mid] < v:
                    lo = mid + 1
                else:
                    hi = mid
            d[n] = lo / len(ref)
        out.append(d)
    return out, ordered


def _stat(vals):
    n = len(vals)
    if n < 2:
        return {"n": n}
    s = sum(vals)
    return from_sums(n, s, sum(v * v for v in vals))


def feature_table(rows, name, *, value="_r", k: int = 5) -> dict | None:
    """Conditional expectancy by level, with bins frozen on discovery."""
    disc = [r for r in rows if split_of(r["_day"]) == "discovery"]
    sample = [r.get(name) for r in disc]
    numeric = [x for x in sample if isinstance(x, (int, float))]
    categorical = not numeric or len(
        {x for x in sample if x is not None}) <= 8

    levels: dict[object, list[float]] = {}
    per_split: dict[object, dict[str, list[float]]] = {}
    if categorical:
        edges = None
        for r in rows:
            lab = r.get(name)
            if lab is None:
                continue
            levels.setdefault(lab, []).append(r[value])
            per_split.setdefault(lab, {}).setdefault(
                split_of(r["_day"]), []).append(r[value])
        order = sorted(levels, key=str)
    else:
        edges = quantile_edges(sample, k)
        if edges is None:
            return None
        for r in rows:
            b = bin_of(r.get(name), edges)
            if b is None:
                continue
            levels.setdefault(b, []).append(r[value])
            per_split.setdefault(b, {}).setdefault(
                split_of(r["_day"]), []).append(r[value])
        order = sorted(levels)

    keep = {k_: v for k_, v in levels.items() if len(v) >= MIN_CELL}
    if len(keep) < 2:
        return None
    allv = [x for v in levels.values() for x in v]
    grand = sum(allv) / len(allv)
    stats = {k_: _stat(v) for k_, v in keep.items()}

    if categorical:
        best = max(keep, key=lambda k_: stats[k_]["mean"])
        rest = [x for k_, v in keep.items() if k_ != best for x in v]
        contrast = stats[best]["mean"] - (sum(rest) / len(rest) if rest
                                          else grand)
        contrast_label = f"{best} vs rest"
        a, b = keep[best], rest
    else:
        ok = [k_ for k_ in order if k_ in keep]
        top, bot = ok[-1], ok[0]
        contrast = stats[top]["mean"] - stats[bot]["mean"]
        contrast_label = f"bin {top} minus bin {bot}"
        a, b = keep[top], keep[bot]

    # Welch, because the two arms rarely have the same spread.
    sa, sb = _stat(a), _stat(b)
    se = ((sa.get("se") or 0) ** 2 + (sb.get("se") or 0) ** 2) ** 0.5
    t = contrast / se if se > 0 else 0.0
    splits = {}
    for sp in ("discovery", "validation", "holdout"):
        if categorical:
            av = per_split.get(best, {}).get(sp, [])
            bv = [x for k_ in keep if k_ != best
                  for x in per_split.get(k_, {}).get(sp, [])]
        else:
            av = per_split.get(top, {}).get(sp, [])
            bv = per_split.get(bot, {}).get(sp, [])
        splits[sp] = ((sum(av) / len(av) - sum(bv) / len(bv))
                      if len(av) >= 30 and len(bv) >= 30 else None)
    signs = [v for v in splits.values() if v is not None]
    return {
        "feature": name,
        "kind": "categorical" if categorical else "ordered",
        "levels": len(keep),
        "n": len(allv),
        "grand_mean": round(grand, 5),
        "edges": [round(e, 6) for e in edges] if edges else None,
        "by_level": {str(k_): {"n": s["n"], "mean": round(s["mean"], 5),
                               "t": round(s["t"], 3)}
                     for k_, s in sorted(stats.items(), key=lambda kv: str(kv[0]))},
        "contrast": round(contrast, 5),
        "contrast_label": contrast_label,
        "t": round(t, 3),
        "p": round(two_sided_p(t), 6),
        "splits": {k_: (round(v, 5) if v is not None else None)
                   for k_, v in splits.items()},
        "splits_same_sign": (len(signs) == 3
                             and all(v > 0 for v in signs)) or
                            (len(signs) == 3 and all(v < 0 for v in signs)),
        "_arm_a": a, "_arm_b": b,
    }


def scan(rows, names, *, value="_r") -> list[dict]:
    out = []
    for n in names:
        try:
            t = feature_table(rows, n, value=value)
        except (TypeError, ValueError, ZeroDivisionError):
            t = None
        if t:
            out.append(t)
    out.sort(key=lambda d: -abs(d["t"]))
    return out


def control(rows, name, *, value="_r", draws=1500) -> dict:
    """Does this variable beat a relabelling of itself inside month blocks?"""
    disc = [r for r in rows if split_of(r["_day"]) == "discovery"]
    sample = [r.get(name) for r in disc]
    numeric = [x for x in sample if isinstance(x, (int, float))]
    if numeric and len({x for x in sample if x is not None}) > 8:
        edges = quantile_edges(sample)
        if edges is None:
            return {"ran": False}
        trip = [(r["_month"], bin_of(r.get(name), edges), r[value])
                for r in rows if r.get(name) is not None]
    else:
        trip = [(r["_month"], r.get(name), r[value])
                for r in rows if r.get(name) is not None]
    if len(trip) < 500:
        return {"ran": False}
    return {"ran": True, **randomisation(trip, None, draws=draws)}


# ------------------------------------------------- Phase 10: attribution

GROUPS = {
    "microstructure": "mic_",
    "overnight": "on_",
    "liquidity": "liq",
    "volatility": "vol_",
    "calendar": "cal_",
}


def attribute(rows, names, *, value="_r") -> dict:
    """How much of the edge each family explains, out of sample.

    Conditional means are fitted on discovery and validation, summed
    across the family's variables into a single score per trade, and
    the score is then judged only on the holdout. That is a harder
    test than an in-sample variance decomposition and a fairer one:
    a family with many levels can explain any amount of in-sample
    variance and still predict nothing.
    """
    fit = [r for r in rows if split_of(r["_day"]) != "holdout"]
    hold = [r for r in rows if split_of(r["_day"]) == "holdout"]
    if len(hold) < 500:
        return {"ran": False}
    base = sum(r[value] for r in fit) / len(fit)
    out = {"holdout_n": len(hold),
           "holdout_mean": round(sum(r[value] for r in hold) / len(hold), 5),
           "groups": {}}
    for gname, prefix in GROUPS.items():
        members = [n for n in names if n.startswith(prefix)]
        tables = {}
        for n in members:
            disc = [r.get(n) for r in fit]
            numeric = [x for x in disc if isinstance(x, (int, float))]
            cat = not numeric or len({x for x in disc
                                      if x is not None}) <= 8
            edges = None if cat else quantile_edges(disc)
            if not cat and edges is None:
                continue
            agg: dict[object, list[float]] = {}
            for r in fit:
                key = r.get(n) if cat else bin_of(r.get(n), edges)
                if key is None:
                    continue
                agg.setdefault(key, []).append(r[value])
            tables[n] = (cat, edges,
                         {k_: sum(v) / len(v) - base
                          for k_, v in agg.items() if len(v) >= MIN_CELL})
        if not tables:
            continue
        scored = []
        for r in hold:
            s = 0.0
            hits = 0
            for n, (cat, edges, tab) in tables.items():
                key = r.get(n) if cat else bin_of(r.get(n), edges)
                d = tab.get(key)
                if d is not None:
                    s += d
                    hits += 1
            if hits:
                scored.append((s / hits, r[value]))
        if len(scored) < 400:
            continue
        scored.sort()
        q = len(scored) // 5
        lo = [y for _s, y in scored[:q]]
        hi = [y for _s, y in scored[-q:]]
        out["groups"][gname] = {
            "variables": len(tables),
            "holdout_scored": len(scored),
            "top_quintile_mean": round(sum(hi) / len(hi), 5),
            "bottom_quintile_mean": round(sum(lo) / len(lo), 5),
            "spread": round(sum(hi) / len(hi) - sum(lo) / len(lo), 5),
            "correlation": (round(pearson([s for s, _y in scored],
                                          [y for _s, y in scored]), 5)),
        }
    ranked = sorted(out["groups"].items(),
                    key=lambda kv: -(kv[1]["spread"] or 0))
    out["ranking"] = [k for k, _v in ranked]
    return out
