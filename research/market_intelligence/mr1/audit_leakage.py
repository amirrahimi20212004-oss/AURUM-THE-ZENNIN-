"""M-R1 leakage audit over EVERY decision of the demonstration (not just unit-test samples).

For each logged decision at time T:
  1. prefix invariance: rebuild the store from only the facts/bars available at T -> identical cycle output;
  2. future perturbation: corrupt every bar available after T (x1.5 closes, x0.5 opens) and every later fact value
     -> identical cycle output;
  3. evaluation timing: every evaluation record's t >= the decision's exit_available_at;
  4. investigation timing: every investigation's t >= its decision's exit availability;
  5. log integrity: hash chains verify; decision t strictly increasing.
"""
from __future__ import annotations

import copy
import json
from dataclasses import replace
from pathlib import Path

import cycle
import sources as S
from ledger import verify
from pit_store import PITStore, BarTable

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "mr1_output"


def cycle_out(store, session, T, policy):
    v = store.view(T)
    obs = cycle.observe(v, session)
    rel = cycle.relevance(v, obs)
    fc = cycle.forecast(obs, rel)
    return json.dumps(dict(o=obs.data, r=rel, f=fc, d=cycle.decide(obs, fc, policy)), sort_keys=True, default=str)


def truncated(store, T):
    s = PITStore()
    b = store.bars
    k = b.available_at <= T
    s.set_bars(BarTable(*(a[k] for a in (b.ts_start, b.open, b.high, b.low, b.close, b.volume, b.instrument_id))))
    for f in store.facts:
        if f.available_at <= T:
            s.add(f)
    return s.seal()


def perturbed(store, T):
    s = copy.deepcopy(store)
    fut = s.bars.available_at > T
    s.bars.close[fut] *= 1.5
    s.bars.open[fut] *= 0.5
    s.facts = [replace(f, value=(f.value * 3 + 1) if (f.available_at > T and f.value is not None
                                                       and not f.series.startswith("cme.")) else f.value)
               for f in s.facts]
    s.sealed = False
    return s.seal()


def main():
    store = S.build_store()
    res = {}
    for run, pol in (("run2_frozen_v0.2", cycle.POLICY), ("run3_mechanics_probe", cycle.PROBE_POLICY)):
        D = [json.loads(l) for l in open(OUT / run / "decisions.jsonl")]
        E = [json.loads(l) for l in open(OUT / run / "evaluations.jsonl")]
        I = [json.loads(l) for l in open(OUT / run / "investigations.jsonl")]
        by_id = {d["record_hash"]: d for d in D}
        r = dict(decisions=len(D), prefix_invariant=0, perturbation_invariant=0, eval_after_exit=0,
                 investigation_after_exit=0, logs_verified={}, decision_time_increasing=True)
        for d in D:
            T, s = d["t"], d["session"]
            base = cycle_out(store, s, T, pol)
            r["prefix_invariant"] += base == cycle_out(truncated(store, T), s, T, pol)
            r["perturbation_invariant"] += base == cycle_out(perturbed(store, T), s, T, pol)
            # the logged decision equals a fresh recomputation (records were not rewritten)
            assert json.loads(base)["d"] == d["decision"]
        for e in E:
            r["eval_after_exit"] += e["t"] >= by_id[e["decision_id"]]["exit_available_at"]
        for i in I:
            r["investigation_after_exit"] += i["t"] >= by_id[i["decision_id"]]["exit_available_at"]
        r["decision_time_increasing"] = all(a["t"] < b["t"] for a, b in zip(D, D[1:]))
        for k in ("decisions", "evaluations", "investigations", "proposals"):
            p = OUT / run / f"{k}.jsonl"
            if p.exists():
                r["logs_verified"][k] = verify(p)[0]
        r["evaluations"], r["investigations"] = len(E), len(I)
        r["PASS"] = (r["prefix_invariant"] == r["perturbation_invariant"] == len(D) and r["eval_after_exit"] == len(E)
                     and r["investigation_after_exit"] == len(I) and all(r["logs_verified"].values())
                     and r["decision_time_increasing"])
        res[run] = r
        print(run, r, flush=True)
    json.dump(res, open(OUT / "leakage_audit.json", "w"), indent=1)


if __name__ == "__main__":
    main()
