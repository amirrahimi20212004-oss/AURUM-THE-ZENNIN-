"""X1: execution-realism sensitivity on DEV (report-only, never used for selection)."""
from __future__ import annotations

import json

import numpy as np

from engine import BASE, MNQ, STRESS, ZERO, Costs
from run import FA, FB, OUT, load, trades_for
from stats import block_bootstrap_mean


def row(t):
    if len(t) == 0:
        return dict(n=0)
    m, lo, hi = block_bootstrap_mean(t.r.values, t.s.values, n_boot=500)
    return dict(n=int(len(t)), mean_r=round(m, 4), lo=round(lo, 4), hi=round(hi, 4))


def main():
    m, bias = load()
    out = {}
    scen = {"zero_cost": dict(costs=ZERO), "base": dict(costs=BASE), "stress": dict(costs=STRESS),
            "mnq_costs": dict(costs=MNQ), "optimistic_ordering": dict(optimistic=True),
            "latency_+1bar": dict(latency=1),
            "no_spike_extra": dict(costs=Costs(spike_extra_ticks=0.0))}
    for v in FA + FB:
        out[v] = {}
        for name, kw in scen.items():
            out[v][name] = row(trades_for(m, bias, v, "DEV", **kw))
        if v.startswith("A"):
            for st in (20.0, 30.0):
                out[v][f"stop_{st:g}"] = row(trades_for(m, bias, v, "DEV", sim_kw=dict(stop=st, target=1.6 * st)))
            out[v]["target_1R"] = row(trades_for(m, bias, v, "DEV", sim_kw=dict(target=25.0)))
        else:
            for st in (10.0, 15.0):
                out[v][f"stop_{st:g}"] = row(trades_for(m, bias, v, "DEV", sim_kw=dict(stop=st)))
            out[v]["runner_2R"] = row(trades_for(m, bias, v, "DEV", sim_kw=dict(runner="fixed")))
            if v != "B-A":
                for tol in (3.0, 8.0):
                    out[v][f"tol_{tol:g}"] = row(trades_for(m, bias, v, "DEV", cand_kw=dict(tol=tol)))
        # same-bar ambiguity rate: pessimistic vs optimistic outcome differs
        tp = trades_for(m, bias, v, "DEV")
        to = trades_for(m, bias, v, "DEV", optimistic=True)
        key = ["s", "k", "dir"]
        j = tp.merge(to, on=key, suffixes=("_p", "_o"))
        out[v]["ambiguous_share"] = float((j.reason_p != j.reason_o).mean()) if len(j) else None
        print(v, json.dumps(out[v]), flush=True)
    json.dump(out, open(OUT / "execution_sensitivity.json", "w"), indent=1)


if __name__ == "__main__":
    main()
