"""ONZ simulator validation on a market with NO edge by construction (synthetic martingale, no real data).

Every policy must show zero GROSS expectancy up to sampling error: any systematic profit here would mean look-ahead
or a fill bug. Bars are built so that each minute's high/low are the true extremes of a finer random walk.
Writes null_check.json.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

import onz
import run_onz as R
from onz_data import NS, RTH0, RTH1, assemble

HERE = Path(__file__).resolve().parent


def martingale_grid(seed, G=1500, sub=6):
    rng = np.random.default_rng(seed)
    N = G * NS
    slot = np.arange(N) % NS
    vol = np.where((slot >= RTH0) & (slot < RTH1), 1.0, 0.45) * 0.9 / np.sqrt(sub)
    steps = rng.normal(0, 1, (N, sub)) * vol[:, None]
    jump = rng.random(N) < 0.0008
    steps[jump, 0] += rng.normal(0, 12, jump.sum())
    path = 8000 + np.cumsum(steps.ravel()).reshape(N, sub)
    path = np.round(path * 4) / 4
    C = path[:, -1]
    O = np.r_[C[0], C[:-1]]
    H = np.maximum(path.max(1), O)
    L = np.minimum(path.min(1), O)
    n = np.arange(N)
    days = pd.bdate_range("2000-01-03", periods=G).values.astype("datetime64[D]")
    excluded = (np.arange(G) % 63) >= 55
    return assemble(days, n // NS, n % NS, O, H, L, C, np.arange(G) // 63, excluded)


def main():
    out = {}
    for seed in (11, 12, 13):
        g = martingale_grid(seed)
        g.seg_bounds_cache = g.seg_bounds()
        cx = onz.Ctx(g)
        sc = onz.scan(cx)
        E = R.event_table(g, cx, sc)
        M = E[E.reb_class == "meaningful"]
        sigs = dict(P1=R.signal_table(g, cx, sc, M, "D1", "d1"), P2=R.signal_table(g, cx, sc, M, "D2", "d2"),
                    P3=R.signal_table(g, cx, sc, M, "P3", "p3"))
        for nm, S in sigs.items():
            for ex, tg in (("target", onz.TGT_R), ("no_target", None)):
                T = R.run_policy(cx, S, tg)
                gross = T.net_pts + onz.COMM + 2 * onz.TICK * (T.reason != "target") + onz.TICK * (T.reason == "target")
                se = gross.std() / np.sqrt(len(T))
                out[f"seed{seed}_{nm}_{ex}"] = dict(n=int(len(T)), gross_mean=float(gross.mean()), se=float(se),
                                                    z=float(gross.mean() / se), net_mean=float(T.net_pts.mean()))
            c = S["ret240_u"]
            out[f"seed{seed}_{nm}_ret240_u"] = dict(n=int(c.notna().sum()), mean=float(c.mean()), se=float(c.std() / np.sqrt(c.notna().sum())),
                                                    z=float(c.mean() / (c.std() / np.sqrt(c.notna().sum()))))
    zs = np.array([v["z"] for v in out.values()])
    out["summary"] = dict(tests=int(len(zs)), mean_z=float(zs.mean()), max_abs_z=float(np.abs(zs).max()),
                          share_abs_z_gt_2=float((np.abs(zs) > 2).mean()))
    json.dump(out, open(HERE / "null_check.json", "w"), indent=1)
    for k, v in out.items():
        print(k, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in v.items()})


if __name__ == "__main__":
    main()
