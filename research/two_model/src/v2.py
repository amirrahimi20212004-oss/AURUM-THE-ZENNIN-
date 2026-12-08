"""Interview-addendum v2 hypotheses (family V2) on DEV and VAL only. Holdout is never touched here."""
from __future__ import annotations

import json
import math

import numpy as np
import pandas as pd

from engine import BASE, ENTRY_FIRST, ENTRY_LAST, TICK, range_grid, sequence, simulate_a, simulate_b2
from run import OUT, load
from signals import model_a2_candidates, model_b2_candidates
from stats import holm, norm_sf, summarize

V2_A = ["AV2-S", "AV2-SD"]
V2_B = ["BV2-VA-4R", "BV2-VA-VW", "BV2-PD-4R", "BV2-PD-VW"]
MAXT = {"A": 2, "B": 3}


def vwap_target(m, s, k, dirn, stop=12.5):
    """Main target = distance to session VWAP at the decision bar's close if >= 1R, else 4R."""
    dist = (m.VWAP[s, k - 1] - m.C[s, k - 1]) * dirn
    return np.where(dist >= stop, np.ceil(dist / TICK) * TICK, 4 * stop)


def sim_b2_4r(m, s, k, dirn, c=BASE, optimistic=False):
    return simulate_b2(m, s, k, dirn, c=c, optimistic=optimistic)


def sim_b2_vw(m, s, k, dirn, c=BASE, optimistic=False):
    return simulate_b2(m, s, k, dirn, main_target=vwap_target(m, s, k, dirn), c=c, optimistic=optimistic)


SIMS = {"AV2-S": simulate_a, "AV2-SD": simulate_a, "BV2-VA-4R": sim_b2_4r, "BV2-VA-VW": sim_b2_vw,
        "BV2-PD-4R": sim_b2_4r, "BV2-PD-VW": sim_b2_vw}


def control(m, t, sim, kind, reps=200, seed=21):
    """rand: same session, uniform time; direction random (B) or the strategy's own direction (A, short-only).
    time: same clock time and direction, random other tradeable session of the same split."""
    rng = np.random.default_rng(seed + (kind == "time"))
    n = len(t)
    s = np.repeat(t.s.values, reps)
    if kind.startswith("rand"):
        k = rng.integers(ENTRY_FIRST, ENTRY_LAST + 1, n * reps)
        d = np.repeat(t.dir.values, reps) if kind == "rand_samedir" else rng.choice([-1, 1], n * reps)
    else:
        k = np.repeat(t.k.values, reps)
        d = np.repeat(t.dir.values, reps)
        sp = m.split[s]
        s = s.copy()
        for x in np.unique(sp):
            pool = np.flatnonzero(m.tradeable & (m.split == x))
            sel = sp == x
            s[sel] = rng.choice(pool, sel.sum())
    out = sim(m, s, k, d, c=BASE)
    rm = out["r"].reshape(n, reps).mean(0)
    mu, sd = rm.mean(), rm.std(ddof=1)
    z = (t.r.mean() - mu) / sd if sd > 0 else math.nan
    return dict(ctrl_mean=float(mu), ctrl_sd=float(sd), p=norm_sf(z),
                p_rank=float((1 + (rm >= t.r.mean()).sum()) / (reps + 1)))


def candidates(m, bias, sh2, sl2, v):
    if v.startswith("AV2"):
        return model_a2_candidates(m, v, bias, sh2, sl2)
    return model_b2_candidates(m, "VA" if "-VA-" in v else "PD")


def main():
    m, bias = load()
    sh2, sl2 = range_grid(m)
    res = {"DEV": {}, "VAL": {}}
    for split in ("DEV", "VAL"):
        for v in V2_A + V2_B:
            c = candidates(m, bias, sh2, sl2, v)
            c = c[m.split[c.s.values] == split]
            t = sequence(m, c, SIMS[v], MAXT[v[0]], c=BASE)
            s = summarize(t)
            if v.startswith("BV2"):
                s["share_reaching_main_target"] = float(t.hit4r.mean()) if len(t) else math.nan
            ka = "rand_samedir" if v.startswith("AV2") else "rand"
            cr, ct = control(m, t, SIMS[v], ka), control(m, t, SIMS[v], "time")
            s.update({f"rand_{k}": x for k, x in cr.items()})
            s.update({f"time_{k}": x for k, x in ct.items()})
            s["p_ctrl"] = max(cr["p"], ct["p"])
            yrs = m.days[t.s.values].year
            s["by_year"] = t.groupby(yrs).r.agg(["count", "mean"]).round(4).to_dict("index")
            res[split][v] = s
            print(split, v, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in s.items()
                             if k in ("n", "mean_r", "ci_lo", "ci_hi", "p1r", "rand_ctrl_mean", "time_ctrl_mean",
                                      "rand_p", "time_p", "share_reaching_main_target")}, flush=True)
    # gates: Holm within V2 (6 tests) and across all 24 tests (FA/FB 9 + N1 9 + V2 6)
    prev = json.load(open(OUT / "main_results.json"))
    n1 = json.load(open(OUT / "n1_results.json"))
    gates = {}
    for split, key in (("DEV", "dev"), ("VAL", "val")):
        own = holm({v: res[split][v]["p_ctrl"] for v in V2_A + V2_B})
        allp = {f"V2:{v}": res[split][v]["p_ctrl"] for v in V2_A + V2_B}
        allp.update({f"M:{v}": prev[split][v]["p_ctrl"] for v in prev[split]})
        allp.update({f"N1:{v}": n1[split][v]["p_ctrl"] for v in n1[split]})
        a24 = holm(allp)
        for v in V2_A + V2_B:
            gates.setdefault(v, {})[f"holm6_p_{key}"] = own[v]
            gates[v][f"holm24_p_{key}"] = a24[f"V2:{v}"]
    for v in V2_A + V2_B:
        d, va, g = res["DEV"][v], res["VAL"][v], gates[v]
        yrs = {**d["by_year"], **va["by_year"]}
        g["G1"] = bool(d["mean_r"] > 0)
        g["G2"] = bool(g["G1"] and d["ci_lo"] > 0 and g["holm6_p_dev"] < 0.05)
        g["G3"] = bool(va["mean_r"] > 0 and g["holm6_p_val"] < 0.05 and np.mean([y["mean"] > 0 for y in yrs.values()]) >= 0.6)
    res["gates"] = gates
    json.dump(res, open(OUT / "v2_results.json", "w"), indent=1, default=str)
    print(json.dumps(gates, indent=1))


if __name__ == "__main__":
    main()
