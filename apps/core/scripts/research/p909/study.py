"""P909 Phases 3-5 — edge versus geometry, the instant-funded comparison and
architectures by edge level, on the P906 engine and Registry v2 (unchanged),
plus one instant product added here with its grades.

Net edge grid is in R per trade AFTER friction (P906 units). Two worlds
are read off it:
    frictionless   net edge = gross edge          (P905's world)
    base friction  net edge = gross edge - 0.06   (P906 measured)
Policy: P906's admissible cells (ADM1 / ADM3, the better per account and
edge), review denial from P906's conduct table, 5-day payout delay.
"Repeatable" = three or more payouts inside 12 months.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve()
P906 = HERE.parents[1] / "p906"
OUT = HERE.parents[5] / "docs" / "evidence" / "p909"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


E = _load("p906_engine", P906 / "engine.py")
R = _load("p906_registry", P906 / "registry.py")
C = _load("p906_conduct", P906 / "conduct.py")

# Tradeify Lightning 50K (instant). Rules: Tradeify help centre (PRIMARY-
# SNIP): $2,000 EOD trail locking at $50,100 once EOD reaches $52,100,
# $1,250 daily loss limit, consistency 20% / 25% / 30% by payout number,
# $1,000 minimum withdrawal, 90% split (100% on the first $15K per some
# sources). Price $349-469 (AGGREGATOR; $409 used). Payout cap and profit
# goal not found: ASSUMED $2,000 cap and a $2,100 goal (the lock trigger).
LIGHTNING = replace(
    R.BY_KEY2["fn_direct_50k"], key="tradeify_lightning_50k", firm="Tradeify",
    product="Lightning 50K (instant)", fee=409.0, reset=409.0,
    f_daily=1_250, f_consistency=0.25, cons_perpetual=False, buffer=0,
    gate=2_100, cycle_min=0, pay_cap=2_000, min_wd=1_000, split=0.95,
    max_payouts=None, first_days=0, cycle_days=5,
    grades={"rules": "PRIMARY-SNIP", "price": "AGGREGATOR ($349-469)",
            "cap and profit goal": "ASSUMED"})

ACCTS = {g.key: g for g in R.AVAILABLE}
ACCTS[LIGHTNING.key] = LIGHTNING
EDGES = (-0.06, -0.05, -0.04, -0.01, 0.0, 0.01, 0.02, 0.05)


def adm(g, n):
    ke = 7 if g.firm == "FTMO" else 5
    kf = 10.0
    if g.win_thr:
        kf = min(kf, int(0.8 * g.f_dd / g.win_thr))
    return ke, kf, n


def job(spec):
    key, e, n, single = spec
    g = ACCTS[key]
    ke, kf, n = adm(g, n)
    deny = C.per_claim_deny(g.firm if g.firm in C.SURVIVE else "Apex", 1 / ke)
    pol = E.Policy(k_eval=ke, k_funded=kf, budget=(g.fee + g.activation) if single else 1000.0,
                   restart=not single, deny_p=deny, delay=5)
    paths = E.run([g], E.Gen([E.stream_for(0.5, e, n=n)]), pol, H=252,
                  N=3000, seed=909)
    s = E.summarise(paths)
    s["p_repeat"] = sum(1 for p in paths if p["npay"] >= 3) / len(paths)
    return {"key": key, "edge": e, "n": n, "single": single,
            **{k: s[k] for k in ("ecav", "ecav_se", "p_pay90", "p_pay",
                                 "p_loss", "fees", "payouts_yr", "p_repeat",
                                 "p_pass")}}


def main():
    specs = [(k, e, n, s) for k in ACCTS for e in EDGES for n in (1, 3)
             for s in (False, True)]
    with Pool(4) as p:
        rows = p.map(job, specs)
    best = {}
    for r in rows:
        key = (r["key"], r["edge"], r["single"])
        if key not in best or r["ecav"] > best[key]["ecav"]:
            best[key] = r
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "study.json").write_text(json.dumps(
        {"edges": EDGES, "rows": rows,
         "best": list(best.values()),
         "lightning": {k: v for k, v in LIGHTNING.__dict__.items()
                       if k in ("fee", "f_dd", "f_daily", "f_consistency",
                                "gate", "pay_cap", "min_wd", "split", "grades")}},
        indent=1, default=str))
    for k in ACCTS:
        line = []
        for e in EDGES:
            p = best[(k, e, False)]
            line.append(f"{e:+.2f}:{p['ecav']:6.0f}/{p['p_pay']:.2f}/{p['p_repeat']:.2f}")
        print(f"{k:24s}", " ".join(line))


if __name__ == "__main__":
    main()
