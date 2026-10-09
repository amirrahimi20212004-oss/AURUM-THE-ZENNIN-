"""P905 — every measurement, as stages. `python study.py <stage>`.

Stages write docs/evidence/p905/<stage>.json. Nothing reads market data.

    sweep     RD0/RD3: every complete registry account x a policy and
              profile grid, at edge 0 and +0.02 R. Selection is on N=1500;
              the selected configuration is re-run on N=10000 with a
              fresh seed, and only the re-run is reported (no winner's
              curse in the headline).
    surfaces  RD1: archetype geometries, single attempt, P(pass) and
              P(first payout) over win rate x k (risk) x edge.
    portfolio RD2: K weak streams with correlation rho, vol-targeted to
              one stream's daily risk, against one stream of the same
              daily Sharpe.
    levers    RD5: edge increments against account, sizing, budget,
              consistency, stacking and diversification levers.
    stacking  RD6: sequential, simultaneous, cross-firm and
              evaluation+instant stacks at equal fee budget.
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path

import engine as E  # noqa: N812
from registry import BY_KEY, REGISTRY

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "evidence" / "p905"
H = 252
COMPLETE = [g.key for g in REGISTRY if g.complete]


def job(spec):
    """spec: dict(label, slots[keys], streams[(w, e, n, gap, weight)],
    rho_s, rho_a, policy{...}, N, seed, overrides{key: {field: v}})"""
    slots = []
    for k in spec["slots"]:
        g = BY_KEY[k]
        ov = spec.get("overrides", {}).get(k)
        slots.append(replace(g, **ov) if ov else g)
    streams = [E.stream_for(w, e, n=n, gap=gap, weight=wt)
               for w, e, n, gap, wt in spec["streams"]]
    gen = E.Gen(streams, rho_s=spec.get("rho_s", 0.0),
                rho_a=spec.get("rho_a", 1.0))
    pol = E.Policy(**spec["policy"])
    paths = E.run(slots, gen, pol, H=spec.get("H", H), N=spec["N"],
                  seed=spec["seed"])
    s = E.summarise(paths)
    if len(slots) > 1:
        a = [1.0 if p["slot_paid"][0] else 0.0 for p in paths]
        b = [1.0 if p["slot_paid"][1] else 0.0 for p in paths]
        s["fail_corr"] = _corr(a, b)
    return {"label": spec["label"], "spec": spec, **s}


def _corr(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((y - mb) ** 2 for y in b)
    if va == 0 or vb == 0:
        return None
    return sum((x - ma) * (y - mb) for x, y in zip(a, b, strict=True)) / math.sqrt(va * vb)


def pool(specs):
    with Pool(4) as p:
        return p.map(job, specs, chunksize=1)


def pol(k_eval, k_funded, budget=1000.0, **kw):
    return {"k_eval": k_eval, "k_funded": k_funded, "budget": budget, **kw}


# ---------------------------------------------------------------- RD0/RD3
WS = (0.3, 0.5, 0.7)
KE = (3, 4, 6, 8, 12)
KF = (4, 8, 12)
NS = (1, 3)


def sweep():
    specs = []
    for e in (0.0, 0.02):
        for key in COMPLETE:
            for w in WS:
                for ke in KE:
                    for kf in KF:
                        for n in NS:
                            specs.append({
                                "label": f"{key}|e{e}|w{w}|ke{ke}|kf{kf}|n{n}",
                                "slots": [key], "streams": [(w, e, n, 0.0, 1.0)],
                                "policy": pol(ke, kf), "N": 1500, "seed": 7})
    rows = pool(specs)
    best = {}
    for r in rows:
        key, e = r["label"].split("|")[:2]
        for obj in ("ecav", "p_pay90"):
            cur = best.get((key, e, obj))
            if cur is None or r[obj] > cur[obj]:
                best[(key, e, obj)] = r
    confirm = []
    for (_key, _e, obj), r in best.items():
        sp = dict(r["spec"], N=10000, seed=99,
                  label=f"CONFIRM|{obj}|{r['spec']['label']}")
        confirm.append(sp)
    # the same accounts at one reference configuration, for a fixed-policy rank
    for e in (0.0, 0.02):
        for key in COMPLETE:
            confirm.append({"label": f"REF|{key}|e{e}", "slots": [key],
                            "streams": [(0.5, e, 1, 0.0, 1.0)],
                            "policy": pol(8, 8), "N": 10000, "seed": 99})
    conf = pool(confirm)
    slim = [{k: v for k, v in r.items() if k != "spec"} for r in rows]
    return {"grid": slim, "confirm": conf}


# ---------------------------------------------------------------- RD1
ARCH = ("A_static", "A_eod_lock", "A_eod", "A_intra_lock", "A_intra",
        "A_static_daily", "A_eod_lock_c50", "A_eod_lock_c30", "A_two_step",
        "A_instant")


def surfaces():
    specs = []
    for key in ARCH:
        for e in (0.0, 0.02, 0.05):
            for w in (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8):
                for k in (3, 4, 6, 8, 12, 16):
                    for n in (1, 4):
                        if n == 4 and k not in (4, 8, 16):
                            continue
                        specs.append({
                            "label": f"{key}|e{e}|w{w}|k{k}|n{n}",
                            "slots": [key], "streams": [(w, e, n, 0.0, 1.0)],
                            "policy": pol(k, k, budget=1e9, restart=False),
                            "N": 1500, "seed": 11})
    # holding period: overnight gap on losers, intraday vs swing
    for key in ("A_static", "A_eod_lock", "A_intra"):
        for gap in (0.0, 0.15, 0.4):
            for k in (4, 8):
                specs.append({
                    "label": f"GAP|{key}|gap{gap}|k{k}",
                    "slots": [key], "streams": [(0.45, 0.0, 1, gap, 1.0)],
                    "policy": pol(k, k, budget=1e9, restart=False),
                    "N": 3000, "seed": 12})
    rows = pool(specs)
    return {"rows": [{k: v for k, v in r.items() if k != "spec"} for r in rows]}


# ---------------------------------------------------------------- RD2
PGEO = ("ftmo_2step_100k", "ftmo_1step_100k", "topstep_50k", "fn_rapid_50k",
        "A_static", "A_intra")


def portfolio():
    specs = []
    for key in PGEO:
        for e in (0.0, 0.01, 0.02):
            for K in (1, 2, 4, 8):
                for rho in (0.0, 0.3, 0.6):
                    if K == 1 and rho > 0:
                        continue
                    wt = 1 / math.sqrt(K * (1 + (K - 1) * rho))
                    streams = [(0.5, e, 1, 0.0, wt)] * K
                    specs.append({
                        "label": f"PORT|{key}|e{e}|K{K}|rho{rho}",
                        "slots": [key], "streams": streams, "rho_s": rho,
                        "policy": pol(8, 8), "N": 2500, "seed": 21})
                    # one stream with the portfolio's daily Sharpe
                    E1 = e * math.sqrt(K) / math.sqrt(1 + (K - 1) * rho)
                    specs.append({
                        "label": f"ONE|{key}|e{e}|K{K}|rho{rho}",
                        "slots": [key], "streams": [(0.5, E1, 1, 0.0, 1.0)],
                        "policy": pol(8, 8), "N": 2500, "seed": 21})
                    # the same K streams WITHOUT vol targeting: K x the risk
                    if e > 0:
                        specs.append({
                            "label": f"RAW|{key}|e{e}|K{K}|rho{rho}",
                            "slots": [key],
                            "streams": [(0.5, e, 1, 0.0, 1.0)] * K,
                            "rho_s": rho,
                            "policy": pol(8, 8), "N": 2500, "seed": 21})
    rows = pool(specs)
    return {"rows": [{k: v for k, v in r.items() if k != "spec"} for r in rows]}


# ---------------------------------------------------------------- RD5
def levers(base_key, ke, kf, w, n):
    def mk(label, e=0.0, key=base_key, k_e=ke, k_f=kf, budget=1000.0,
          slots=None, rho_a=1.0, overrides=None, streams=None, rho_s=0.0):
        return {"label": label, "slots": slots or [key],
                "streams": streams or [(w, e, n, 0.0, 1.0)],
                "rho_s": rho_s, "rho_a": rho_a,
                "policy": pol(k_e, k_f, budget=budget),
                "overrides": overrides or {}, "N": 10000, "seed": 31}

    specs = []
    for e in (-0.05, -0.02, 0.0, 0.001, 0.005, 0.01, 0.02, 0.05):
        specs.append(mk(f"EDGE|{e}", e=e))
    specs += [
        mk("SIZE|default k8/8", k_e=8, k_f=8),
        mk("SIZE|k_eval-2", k_e=max(ke - 2, 2)),
        mk("SIZE|k_eval+4", k_e=ke + 4),
        mk("BUDGET|500", budget=500.0),
        mk("BUDGET|2000", budget=2000.0),
        mk("BUDGET|4000", budget=4000.0),
        mk("CONS|none", overrides={base_key: {"eval_consistency": None,
                                             "f_consistency": None}}),
        mk("CONS|0.30", overrides={base_key: {"eval_consistency": 0.30,
                                             "f_consistency": 0.30}}),
        mk("STACK|3 same rho1", slots=[base_key] * 3, budget=3000.0),
        mk("STACK|3 same rho0", slots=[base_key] * 3, budget=3000.0, rho_a=0.0),
        mk("SEQ|budget 3000", budget=3000.0),
        mk("DIV|4 streams rho.3 e.01 voltarget",
          streams=[(w, 0.01, n, 0.0, 1 / math.sqrt(4 * 1.9))] * 4, rho_s=0.3),
        mk("DIV|1 stream e.01", e=0.01),
    ]
    rows = pool(specs)
    return {"base": [base_key, ke, kf, w, n],
            "rows": [{k: v for k, v in r.items() if k != "spec"} for r in rows]}


# ---------------------------------------------------------------- RD6
def stacking(cfg):
    """cfg: {key: (ke, kf, w, n)} best configurations from the sweep."""
    def mk(label, keys, e, budget, rho_a=1.0):
        # every slot uses the first key's best (k, w, n); risk is each
        # geometry's own drawdown / k, so a shared k is comparable
        ke, kf, w, n = cfg[keys[0]]
        return {"label": label, "slots": keys,
                "streams": [(w, e, n, 0.0, 1.0)], "rho_a": rho_a,
                "policy": pol(ke, kf, budget=budget),
                "N": 6000, "seed": 41}

    specs = []
    first = list(cfg)
    for e in (0.0, 0.02):
        for key in first:
            for B in (1000.0, 3000.0):
                specs.append(mk(f"SEQ|{key}|e{e}|B{B}", [key], e, B))
            for K, B in ((3, 3000.0), (5, 5000.0)):
                for rho in (1.0, 0.5, 0.0):
                    specs.append(mk(f"SIM{K}|{key}|e{e}|rho{rho}",
                                   [key] * K, e, B, rho))
        mix = [k for k in ("ftmo_1step_100k", "topstep_50k", "fn_rapid_50k")
               if k in cfg]
        for rho in (1.0, 0.5):
            specs.append(mk(f"MIXFIRM|{'+'.join(mix)}|e{e}|rho{rho}", mix, e,
                           3000.0, rho))
        if "fn_rapid_50k" in cfg and "instant_futures_50k" in cfg:
            specs.append(mk(f"EVAL+INST|e{e}", ["fn_rapid_50k",
                                               "instant_futures_50k"], e, 3000.0))
    rows = pool(specs)
    return {"rows": [{k: v for k, v in r.items() if k != "spec"} for r in rows]}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    stage = sys.argv[1]
    if stage == "sweep":
        res = sweep()
    elif stage == "surfaces":
        res = surfaces()
    elif stage == "portfolio":
        res = portfolio()
    elif stage in ("levers", "stacking"):
        sw = json.loads((OUT / "sweep.json").read_text())
        cfg = {}
        for r in sw["confirm"]:
            parts = r["label"].split("|")
            if parts[0] != "CONFIRM" or parts[1] != "ecav" or parts[3] != "e0.0":
                continue
            sp = r["spec"]
            cfg[parts[2]] = (sp["policy"]["k_eval"], sp["policy"]["k_funded"],
                             sp["streams"][0][0], sp["streams"][0][2], r["ecav"])
        if stage == "levers":
            top = max(cfg, key=lambda k: cfg[k][4] if
                      BY_KEY[k].firm != "(archetype)" else -1e9)
            ke, kf, w, n, _ = cfg[top]
            res = levers(top, ke, kf, w, n)
        else:
            res = stacking({k: v[:4] for k, v in cfg.items()})
    else:
        raise SystemExit(f"unknown stage {stage}")
    (OUT / f"{stage}.json").write_text(json.dumps(res, indent=1, default=str))
    print("wrote", stage)


if __name__ == "__main__":
    main()
