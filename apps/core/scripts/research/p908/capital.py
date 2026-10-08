"""P908 Phase 9 — FTMO outcomes at +0.01/+0.02/+0.03/+0.05 R net, using the
P906 engine and Registry v2 unchanged.

A trend book is modelled as ONE daily P&L draw (n = 1): its daily risk is
the book's daily volatility, so k = drawdown / daily vol.
    10% annual vol -> 0.63% daily -> k = 15.9 (FTMO 100K, 10% drawdown)
    15% annual vol -> 0.95% daily -> k = 10.5
Shape: win rate 0.45 with the winner set by the edge (mildly positive
skew, as trend's daily P&L). Losers carry an extra mean 0.3 R gap (fat
left tail). Conduct: per-idea risk is small, so review risk is low
(per-claim denial 0.02); payout delay 5 trading days. Optimism kept: no
autocorrelation, no multi-month flat spells -- trend's real stream will do
worse on time-limited targets.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve()
P906 = HERE.parents[1] / "p906"
OUT = HERE.parents[5] / "docs" / "evidence" / "p908"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


E = _load("p906_engine", P906 / "engine.py")
R = _load("p906_registry", P906 / "registry.py")

EDGES = (0.0, 0.01, 0.02, 0.03, 0.05)
VOLS = {"10% vol": 15.9, "15% vol": 10.5}
ACCOUNTS = ("ftmo_2step_100k", "ftmo_1step_100k")


def job(spec):
    key, vol, k, e = spec
    g = R.BY_KEY2[key]
    gen = E.Gen([E.stream_for(0.45, e, n=1, gap=0.3)])
    pol = E.Policy(k_eval=k, k_funded=k, budget=1000.0, deny_p=0.02, delay=5)
    paths = E.run([g], gen, pol, H=252, N=6000, seed=908)
    s = E.summarise(paths)
    single = E.run([g], gen, E.Policy(k_eval=k, k_funded=k, budget=g.fee,
                                      restart=False, deny_p=0.02, delay=5),
                   H=252, N=6000, seed=909)
    s1 = E.summarise(single)
    return {"account": key, "vol": vol, "edge": e,
            "programme": {x: s[x] for x in ("ecav", "ecav_se", "p_pay90",
                                            "p_pay", "p_loss", "fees",
                                            "payouts_yr", "p_pass")},
            "single": {x: s1[x] for x in ("ecav", "p_pay90", "p_pay",
                                          "p_loss", "p_pass")}}


def main():
    specs = [(a, v, k, e) for a in ACCOUNTS for v, k in VOLS.items() for e in EDGES]
    with Pool(4) as p:
        rows = p.map(job, specs)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "capital.json").write_text(json.dumps({"rows": rows}, indent=1))
    for r in rows:
        pr, si = r["programme"], r["single"]
        print(f"{r['account']:16s} {r['vol']:7s} e{r['edge']:+.2f} | prog ECAV {pr['ecav']:7.0f} "
              f"P90 {pr['p_pay90']:.2f} P12m {pr['p_pay']:.2f} Ploss {pr['p_loss']:.2f} | "
              f"single pass {si['p_pass']:.2f} P12m {si['p_pay']:.2f} EV {si['ecav']:6.0f} Ploss {si['p_loss']:.2f}")


if __name__ == "__main__":
    main()
