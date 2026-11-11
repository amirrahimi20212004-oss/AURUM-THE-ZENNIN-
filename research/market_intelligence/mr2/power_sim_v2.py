"""M-R2 v1.1 power study on the ACTUAL endpoint and decision path (synthetic only; no market data).

Each repetition simulates ~6.5 years of daily NQ-like returns with volatility clustering (GARCH(1,1), 1.1% daily vol,
53% up days, i.e. a drift like 2010-2016) and runs the frozen pipeline end to end:
features -> walk-forward M0..M3 -> block-bootstrap Brier contrasts with Holm -> decision policies with stress costs
-> the frozen GO / INCONCLUSIVE / STOP rule. A signal of size s (SD of P(up) around its base rate) is planted in a
feature that only M1 can use (r20), only M2 can use (the volatility percentile vpct), or only M3 can use (r5, on
high-volatility days only). (A first H2 version planted the signal in dd252; it fed back on itself, since a drawdown
raised the chance of further down days, and produced a degenerate market. It was replaced before use.)
Reports P(contrast passes), P(GO) and the false-GO rate under no signal. Writes power_sim_v2.json.
"""
from __future__ import annotations

import json
import math
import os
from multiprocessing import Pool

import numpy as np
import pandas as pd

import mr2 as M
import run_mr2 as RUN

N_DAYS, BASE_P, VOL = 1650, 0.53, 0.011
REPS = int(os.environ.get("REPS", 100))
ONLY = os.environ.get("ONLY")
SCENARIOS = [("null", 0.0), ("H1_r20", 0.035), ("H1_r20", 0.05), ("H1_r20", 0.08), ("H2_vpct", 0.05), ("H2_vpct", 0.08),
             ("H3_r5_highvol", 0.05), ("H3_r5_highvol", 0.08), ("H3_r5_highvol", 0.12)]


def simulate(kind, s, seed):
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2010-06-07", periods=N_DAYS)
    w, a, b = VOL ** 2 * (1 - 0.08 - 0.90), 0.08, 0.90
    sig2, r, sigs = VOL ** 2, np.zeros(N_DAYS), np.zeros(N_DAYS)
    for t in range(N_DAYS):
        if t:
            sig2 = w + a * r[t - 1] ** 2 + b * sig2
        sigs[t] = math.sqrt(sig2)
        z = 0.0
        if t >= 252 and s > 0:
            if kind == "H1_r20":
                z = r[t - 20:t].sum() / (VOL * math.sqrt(20))
            elif kind == "H2_vpct":
                pct = (sigs[max(0, t - 505):t - 1] <= sigs[t - 1]).mean()
                z = (pct - 0.5) / 0.2887                       # uniform percentile, standardised
            elif kind == "H3_r5_highvol":
                hv = sigs[t - 1] > np.quantile(sigs[max(0, t - 505):t - 1], 2 / 3)
                z = hv * math.sqrt(3) * r[t - 5:t].sum() / (VOL * math.sqrt(5))
        p = min(max(BASE_P + s * z, 0.02), 0.98)
        r[t] = (1 if rng.random() < p else -1) * abs(rng.normal()) * sigs[t] * math.sqrt(math.pi / 2) * 0.8
    price = 2600 * np.exp(np.cumsum(r))
    D = pd.DataFrame(dict(front="NQU0", R=np.r_[np.nan, r[1:]], rv=sigs ** 2 * np.exp(rng.normal(0, 0.3, N_DAYS)),
                          entry_close15=price), index=days)
    nxt = list(days[1:]) + [pd.NaT]
    r_next = np.r_[r[1:], np.nan]
    T = pd.DataFrame(dict(next_day=nxt, gap_days=1, exit_close15=np.r_[price[1:], np.nan], r_next=r_next,
                          y=np.where(np.isnan(r_next), np.nan, (r_next > 0).astype(float)),
                          decision_time=days + pd.Timedelta(hours=15, seconds=1),
                          label_time=pd.DatetimeIndex(nxt) + pd.Timedelta(hours=16, seconds=1)), index=days)
    return D, T


def one(args):
    kind, s, seed = args
    D, T = simulate(kind, s, seed)
    F = M.features(D)
    C = M.condition_labels(F)
    W = M.walk_forward(F, T.y, T.label_time, T.decision_time)
    W = W.join(T[["y", "r_next", "exit_close15", "gap_days", "label_time", "decision_time"]]).join(D[["entry_close15"]]) \
         .join(F[["sigma20"]]).join(C)
    W = W[W.y.notna()]
    res = RUN.analyze(W, D, T, B=1000)
    c = res["classification"]
    return dict(n=len(W), passed=c["primary_passed"], verdict=c["verdict"], go_model=c["go_model"],
                econ={k: res["decision_vs_M0"][f"{k}_stress"]["est"] for k in ("M1", "M2", "M3")},
                gain={k: res["vs_M0"][k]["brier_gain"]["est"] for k in ("M1", "M2", "M3")},
                acc={k: res["scores"][k]["accuracy"] for k in M.MODELS})


def main():
    scen = [x for x in SCENARIOS if not ONLY or x[0] == ONLY]
    jobs = [(k, s, 1000 * SCENARIOS.index((k, s)) + j) for (k, s) in scen for j in range(REPS)]
    out = [None] * len(jobs)
    with Pool(min(8, os.cpu_count() or 2)) as pool:
        for k, r in enumerate(pool.imap(one, jobs, chunksize=1)):
            out[k] = r
            if (k + 1) % 50 == 0:
                print(f"progress {k + 1}/{len(jobs)}", flush=True)
    res = {}
    for i, (k, s) in enumerate(scen):
        rows = out[i * REPS:(i + 1) * REPS]
        key = f"{k}|s={s}"
        res[key] = dict(
            reps=len(rows), forecast_days=float(np.mean([r["n"] for r in rows])),
            p_pass={h: float(np.mean([r["passed"][h] for r in rows])) for h in rows[0]["passed"]},
            p_GO=float(np.mean([r["verdict"] == "GO_TO_CONFIRMATION" for r in rows])),
            p_INCONCLUSIVE=float(np.mean([r["verdict"].startswith("INCONCLUSIVE") for r in rows])),
            mean_brier_gain_vs_M0={m: float(np.mean([r["gain"][m] for r in rows])) for m in ("M1", "M2", "M3")},
            mean_econ_gain_vs_M0_pts={m: float(np.mean([r["econ"][m] for r in rows])) for m in ("M1", "M2", "M3")},
            mean_accuracy={m: float(np.mean([r["acc"][m] for r in rows])) for m in M.MODELS})
        print(key, json.dumps(res[key]), flush=True)
    path = "power_sim_v2.json"
    old = json.load(open(path))["scenarios"] if ONLY and os.path.exists(path) else {}
    old = {k: v for k, v in old.items() if not k.startswith(ONLY or "\0") and not k.startswith("H2_dd252")}
    json.dump(dict(reps=REPS, scenarios={**old, **res}), open(path, "w"), indent=1)


if __name__ == "__main__":
    main()
