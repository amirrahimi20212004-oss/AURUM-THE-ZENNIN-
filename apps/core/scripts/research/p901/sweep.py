# ruff: noqa: SIM115
"""P901 — P(first payout) as a function of net expectancy, and of risk.

The edge axis gives a common currency: every stress in stress.py can be
restated as "worth this many R of expectancy", which is what lets edge,
risk management and challenge rules be compared on one scale.

Usage: sweep.py [paths]
"""
import json
import sys
from dataclasses import replace
from multiprocessing import Pool

sys.path.insert(0, "apps/core/scripts/research/p901")
import stress as T  # noqa: N812

PATHS = int(sys.argv[1]) if len(sys.argv) > 1 else 40_000
NETS = (-0.030, -0.0205, -0.010, 0.000, 0.005, 0.010, 0.020, 0.030, 0.050)
RISKS = (0.0075, 0.01, 0.015, 0.02, 0.025, 0.03)
CAPS = (None, 0.40)


def one(args):
    net, risk, cap, k, n = args
    v = replace(T.VENUE, consistency=cap)
    g = net + T.FR + T.CM
    r = T.S.campaign(T.BASE, v, T.S.Plan(risk), g, paths=n, budget=500,
                     seed=902_000 + 131 * k)
    return r["p_payout"], r["mean_fees"], n


def main():
    out = {"paths": PATHS, "edge": {}, "risk": {}}
    jobs = []
    for cap in CAPS:
        for net in NETS:
            jobs.append(("edge", net, 0.02, cap))
        for risk in RISKS:
            for net in (0.000, 0.010):
                jobs.append(("risk", net, risk, cap))
    with Pool(4) as pool:
        for kind, net, risk, cap in jobs:
            parts = pool.map(one, [(net, risk, cap, k, PATHS // 4)
                                   for k in range(4)])
            n = sum(p[2] for p in parts)
            p = sum(p[0] * p[2] for p in parts) / n
            f = sum(p[1] * p[2] for p in parts) / n
            key = f"{cap}|{net}|{risk}"
            out[kind][key] = {"p_payout": p, "mean_fees": f}
            print(f"{kind:5s} cap {cap!s:4s} net {net:+.4f} risk "
                  f"{risk:.4f}  P {p:.4f}  fees ${f:.0f}", flush=True)
            json.dump(out, open(T.OUT / "p901_sweep.json", "w"), indent=1)


if __name__ == "__main__":
    main()
