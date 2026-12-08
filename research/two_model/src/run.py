"""Run the preregistered families on DEV and VAL (holdout locked; see holdout.py)."""
from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from engine import BASE, MNQ, STRESS, ZERO, sequence, simulate_a, simulate_b
from signals import model_a_candidates, model_b_candidates, model_b_signal_flags
from stats import block_bootstrap_mean, control_test, holm, summarize

OUT = Path(__file__).resolve().parents[1] / "results"
OUT.mkdir(exist_ok=True)
FA = ["A1", "A2", "A3", "A4"]
FB = ["B-A", "B-B", "B-Bt", "B-E", "B-F"]
MAXT = {"A": 2, "B": 3}


def load():
    m = pickle.load(open("/home/user/aurum_data/market.pkl", "rb"))
    bias = np.load("/home/user/aurum_data/bias.npy")
    return m, bias


def candidates(m, bias, v, **kw):
    return model_a_candidates(m, v, bias) if v.startswith("A") else model_b_candidates(m, v, **kw)


def sim_for(v):
    return simulate_a if v.startswith("A") else simulate_b


def trades_for(m, bias, v, split, costs=BASE, optimistic=False, latency=0, sim_kw=None, cand_kw=None):
    c = candidates(m, bias, v, **(cand_kw or {}))
    c = c[m.split[c.s.values] == split].copy()
    if latency:
        c["k"] = c.k + latency
        c = c[c.k <= 330]
    kw = dict(c=costs, optimistic=optimistic, **(sim_kw or {}))
    return sequence(m, c, sim_for(v), MAXT[v[0]], **kw)


def evaluate(m, bias, v, split, reps=200):
    t = trades_for(m, bias, v, split)
    s = summarize(t)
    sim = sim_for(v)
    cr = control_test(m, t, sim, "rand", reps=reps, c=BASE)
    ct = control_test(m, t, sim, "time", reps=reps, c=BASE)
    s.update({f"rand_{k}": val for k, val in cr.items()})
    s.update({f"time_{k}": val for k, val in ct.items()})
    s["p_ctrl"] = max(cr["p"], ct["p"])
    years = pd.Series(m.days[t.s.values].year if len(t) else [], dtype=int)
    s["by_year"] = t.groupby(years.values).r.agg(["count", "mean"]).round(4).to_dict("index") if len(t) else {}
    return s, t


def main():
    m, bias = load()
    results = {"DEV": {}, "VAL": {}}
    trades = {}
    for split in ("DEV", "VAL"):
        for v in FA + FB:
            s, t = evaluate(m, bias, v, split)
            results[split][v] = s
            trades[(split, v)] = t
            print(split, v, {k: (round(x, 4) if isinstance(x, float) else x) for k, x in s.items()
                             if k in ("n", "mean_r", "ci_lo", "ci_hi", "p1r", "rand_ctrl_mean", "time_ctrl_mean",
                                      "rand_p", "time_p")}, flush=True)
    # gates
    gates = {}
    p_dev = holm({v: results["DEV"][v]["p_ctrl"] for v in FA + FB})
    p_val = holm({v: results["VAL"][v]["p_ctrl"] for v in FA + FB})
    for v in FA + FB:
        d, va = results["DEV"][v], results["VAL"][v]
        yrs = {**d["by_year"], **va["by_year"]}
        pos_years = np.mean([y["mean"] > 0 for y in yrs.values()]) if yrs else 0.0
        g1 = d.get("mean_r", -1) > 0
        g2 = g1 and d["ci_lo"] > 0 and p_dev[v] < 0.05
        g3 = va.get("mean_r", -1) > 0 and p_val[v] < 0.05 and pos_years >= 0.6
        gates[v] = dict(G1=bool(g1), G2=bool(g2), G3=bool(g3), holm_p_dev=p_dev[v], holm_p_val=p_val[v],
                        frac_pos_years=float(pos_years), dev_mean=d.get("mean_r"), val_mean=va.get("mean_r"))
    results["gates"] = gates
    # Model B: signal-level filter value (each base signal simulated independently, no sequencing)
    fv = {}
    flags = model_b_signal_flags(m)
    for split in ("DEV", "VAL"):
        f = flags[m.split[flags.s.values] == split].reset_index(drop=True)
        out = simulate_b(m, f.s.values, f.k.values, f.dir.values, c=BASE)
        f["r"] = out["r"]
        fv[split] = {}
        for col in ("B-B", "B-Bt", "B-E", "B-F"):
            a, b = f[f[col]], f[~f[col]]
            diff = a.r.mean() - b.r.mean()
            rng = np.random.default_rng(3)
            # day-block bootstrap of the difference
            days = f.s.unique()
            boots = []
            g = {d: x for d, x in f.groupby("s")}
            for _ in range(1000):
                pick = pd.concat([g[d] for d in rng.choice(days, len(days))])
                aa, bb = pick[pick[col]], pick[~pick[col]]
                boots.append(aa.r.mean() - bb.r.mean())
            fv[split][col] = dict(n_with=int(len(a)), n_without=int(len(b)), mean_with=float(a.r.mean()),
                                  mean_without=float(b.r.mean()), diff=float(diff),
                                  diff_lo=float(np.nanquantile(boots, 0.025)), diff_hi=float(np.nanquantile(boots, 0.975)))
        fv[split]["B-A_all_signals_mean"] = float(f.r.mean())
    results["filter_value"] = fv
    json.dump(results, open(OUT / "main_results.json", "w"), indent=1, default=str)
    with open(OUT / "trades_dev_val.pkl", "wb") as fh:
        pickle.dump(trades, fh)
    print(json.dumps(gates, indent=1, default=str))
    print(json.dumps(fv, indent=1))


if __name__ == "__main__":
    sys.exit(main())
