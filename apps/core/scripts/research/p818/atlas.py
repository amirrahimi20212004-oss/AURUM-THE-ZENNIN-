"""P818 — pooling the grid, and the one ranking rule declared in advance.

The grid is measured per instrument. Turning that into an atlas means
pooling, and pooling has one trap worth naming: cost is a property of
the instrument, not of the cell, so a cell's net expectancy is only
defined once each instrument's own trades are charged its own cost.
Pooling gross and then subtracting an average cost gives a different —
and wrong — answer, by an amount that grows with how unequal the
universe is. This one is thirty times unequal.

**The ranking is fixed here before any cell was looked at.** The brief
names payout probability as the objective, and payout probability
cannot be evaluated seven thousand times. So the atlas ranks on a
barrier proxy — the probability a drifting random walk reaches the
profit target before the drawdown limit, which is the evaluation
stripped of its daily loss limit and its clock — and the exact
two-stage model is run only on the shortlist the proxy selects. The
proxy is an upper bound on the real thing and is never reported as the
real thing.
"""

from __future__ import annotations

from math import exp, sqrt

from stats import from_sums

SPLITS = ("discovery", "validation", "holdout")


def barrier_proxy(mean: float, sd: float, *, target_pct: float = 0.08,
                  dd_pct: float = 0.05, risk: float = 0.01) -> float | None:
    """P(reach the profit target before the drawdown limit), by scale function.

    An evaluation is a two-barrier problem, not an expectancy problem,
    and the difference reverses rankings: variance is how you *arrive*,
    so a configuration with lower expectancy and more spread can pass
    more often. This is the standard drifting-Brownian result, applied
    in R units, and it deliberately ignores both the daily loss limit
    and the calendar deadline — which is why it is an upper bound and
    why the shortlist it produces is then simulated properly.
    """
    if sd is None or sd <= 0 or mean is None:
        return None
    a = target_pct / risk          # R to make
    b = dd_pct / risk              # R that kills
    v = sd * sd
    z = 2.0 * mean / v
    try:
        up, dn = exp(z * b), exp(-z * a)
    except OverflowError:
        return 1.0 if mean > 0 else 0.0
    return (up - 1.0) / (up - dn) if up != dn else a / (a + b)


def pool(store: dict, idx: int, symbols=None) -> dict:
    """One cell, pooled across instruments, with cost charged per instrument."""
    n = sr = sr2 = 0.0
    net_num = 0.0
    sb_tot = 0.0
    sbars = 0.0
    n1bar = 0.0
    per_year: dict[str, list[float]] = {}
    per_split: dict[str, list[float]] = {}
    per_inst: dict[str, dict] = {}
    for sym, d in store.items():
        if symbols is not None and sym not in symbols:
            continue
        c = d["cells"]
        ni = c["n"][idx]
        if not ni:
            continue
        cost = d["cost_bps"] / 1e4
        n += ni
        sr += c["sr"][idx]
        sr2 += c["sr2"][idx]
        sb_tot += c["sb"][idx]
        sbars += c.get("sbars", [0] * (idx + 1))[idx]
        n1bar += c.get("n1bar", [0] * (idx + 1))[idx]
        net_num += c["sr"][idx] - cost * c["sb"][idx]
        for y, (yn, ys) in c["year"][idx].items():
            a = per_year.setdefault(y, [0.0, 0.0])
            a[0] += yn
            a[1] += ys
        for sp, (sn, ss) in c["split"][idx].items():
            a = per_split.setdefault(sp, [0.0, 0.0])
            a[0] += sn
            a[1] += ss
        per_inst[sym] = {"n": ni, "mean": c["sr"][idx] / ni,
                         "net": (c["sr"][idx] - cost * c["sb"][idx]) / ni}
    if n < 2:
        return {"n": int(n), "usable": False}
    st = from_sums(int(n), sr, sr2)
    years = {y: v[1] / v[0] for y, v in per_year.items() if v[0] >= 20}
    splits = {s: (v[1] / v[0] if v[0] else None) for s, v in per_split.items()}
    pos_years = sum(1 for v in years.values() if v > 0)
    pos_inst = sum(1 for v in per_inst.values() if v["mean"] > 0)
    return {
        "usable": True,
        "n": int(n),
        "instruments": len(per_inst),
        "gross": st["mean"],
        "sd": st["sd"],
        "se": st["se"],
        "t": st["t"],
        "net": net_num / n,
        "breakeven_bps": 1e4 * sr / sb_tot if sb_tot > 0 else None,
        "years": years,
        "year_positive": pos_years,
        "year_total": len(years),
        "splits": splits,
        "split_positive": sum(1 for s in SPLITS
                              if (splits.get(s) or 0) > 0),
        "instrument_positive": pos_inst,
        "per_instrument": per_inst,
        "mean_bars_to_exit": sbars / n,
        # The share of trades that began and ended inside one bar. A
        # cell above about a third here is describing intrabar path
        # assumptions rather than a tradeable rule, and P809 measured
        # how wrong those assumptions are.
        "share_resolved_in_entry_bar": n1bar / n,
        "payout_proxy": barrier_proxy(st["mean"], st["sd"]),
        "payout_proxy_net": barrier_proxy(net_num / n, st["sd"]),
    }


def stability(cell: dict) -> float:
    """How much of the cell survives being cut up, on [0, 1].

    A geometric mean, so any component at zero takes the whole score to
    zero. That is the right shape for a deployment measure: a cell that
    is positive in one era and negative in the other two is not
    two-thirds of a finding.
    """
    if not cell.get("usable"):
        return 0.0
    yt = cell["year_total"] or 1
    parts = [
        cell["year_positive"] / yt,
        cell["split_positive"] / 3.0,
        cell["instrument_positive"] / max(cell["instruments"], 1),
    ]
    prod = 1.0
    for p in parts:
        prod *= max(p, 0.0)
    return prod ** (1.0 / len(parts))


def score(cell: dict) -> float:
    """The pre-declared ranking: net barrier proxy, weighted by stability.

    Not expectancy, which the brief forbids as an objective; not the
    proxy alone, which would hand the top of the leaderboard to
    whichever cell got lucky in one era.
    """
    if not cell.get("usable"):
        return 0.0
    p = cell.get("payout_proxy_net") or 0.0
    return p * sqrt(stability(cell))
