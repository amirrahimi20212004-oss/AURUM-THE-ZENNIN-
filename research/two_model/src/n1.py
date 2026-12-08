"""Phase 8 cycle 1 - hypothesis N1: price-scaled (trader-era) geometry. DEV/VAL only."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from engine import BASE, REF_PRICE, scale_factor
from run import FA, FB, MAXT, OUT, candidates, load, sim_for
from engine import sequence
from stats import control_test, holm, summarize


def main():
    m, bias = load()
    f_all = scale_factor(m, np.arange(m.S))
    res = {"DEV": {}, "VAL": {}}
    for split in ("DEV", "VAL"):
        for v in FA + FB:
            kw = {} if v.startswith("A") else dict(tol=np.nan_to_num(5.0 * f_all, nan=0.0))
            c = candidates(m, bias, v, **kw)
            c = c[m.split[c.s.values] == split]
            t = sequence(m, c, sim_for(v), MAXT[v[0]], c=BASE, scale=True)
            s = summarize(t)
            for kind in ("rand", "time"):
                ct = control_test(m, t, sim_for(v), kind, reps=200, c=BASE, scale=True)
                s.update({f"{kind}_{k}": val for k, val in ct.items()})
            s["p_ctrl"] = max(s["rand_p"], s["time_p"])
            yrs = pd.Series(m.days[t.s.values].year)
            s["by_year"] = t.groupby(yrs.values).r.agg(["count", "mean"]).round(4).to_dict("index")
            res[split][v] = s
            print(split, v, {k: round(s[k], 3) for k in ("n", "mean_r", "ci_lo", "ci_hi", "p1r",
                                                          "rand_ctrl_mean", "rand_p", "time_p")}, flush=True)
    main_res = json.load(open(OUT / "main_results.json"))
    gates = {}
    for split, key in (("DEV", "dev"), ("VAL", "val")):
        pool = {f"N1-{v}": res[split][v]["p_ctrl"] for v in FA + FB}
        pool.update({v: main_res[split][v]["p_ctrl"] for v in FA + FB})
        adj = holm(pool)
        for v in FA + FB:
            gates.setdefault(v, {})[f"holm18_p_{key}"] = adj[f"N1-{v}"]
    for v in FA + FB:
        d, va = res["DEV"][v], res["VAL"][v]
        yrs = {**d["by_year"], **va["by_year"]}
        g = gates[v]
        g["G1"] = bool(d["mean_r"] > 0)
        g["G2"] = bool(g["G1"] and d["ci_lo"] > 0 and g["holm18_p_dev"] < 0.05)
        g["G3"] = bool(va["mean_r"] > 0 and g["holm18_p_val"] < 0.05 and np.mean([y["mean"] > 0 for y in yrs.values()]) >= 0.6)
    res["gates"] = gates
    res["ref_price"] = REF_PRICE
    json.dump(res, open(OUT / "n1_results.json", "w"), indent=1, default=str)
    print(json.dumps(gates, indent=1))


if __name__ == "__main__":
    main()
