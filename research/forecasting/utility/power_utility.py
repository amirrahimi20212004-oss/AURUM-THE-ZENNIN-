"""Power and expected-effect study for the MMF economic utility experiment (design only; $0).

Semi-synthetic: the forecast-error structure is REAL (the completed 2010-2016 MMF T2 forecasts M2, M3, M4 and the
realised RV y, read from research/forecasting/out_2010_2016/forecasts_T2.csv), but every RETURN is SYNTHETIC:
the 10:00->15:55 path is simulated with variance y_t (71 five-minute steps, Student-t(5) shocks) and a planted
direction edge. No real price move, trade or policy outcome of any period is used, so no utility result on any data
is computed here.

Policies (UTILITY_DESIGN.md §2): identical entries/exits; only the volatility forecast differs.
  A constant risk: sigma = trailing-252 median realised sd (slow level only)
  B EWMA (M2), C MMF (M4); decomposition arms M3 (H23) and M5 are not simulated here.
U1 time exit at 15:55, size = R / sigma_hat (equal ex-ante risk R), cap 3x A's size.
U2 = U1 plus a protective stop at 1.0 sigma_hat from entry.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
FC = HERE.parent / "out_2010_2016" / "forecasts_T2.csv"
N_DEV, BLOCK, SIMS, STEPS = 930, 20, 2000, 71
RISK, COST_PTS, PRICE, GAMMA, CAP = 0.005, 0.725, 8000.0, 10.0, 3.0
MEI_CER = 0.005                                   # 0.50% of account per year
CALIB = False
rng = np.random.default_rng(11)


def block_sample(n_src, n, block):
    idx = []
    while len(idx) < n:
        s = rng.integers(0, n_src - block)
        idx.extend(range(s, s + block))
    return np.array(idx[:n])


def simulate(y, f, sA, edge, stop):
    """y: true variance (10:00-16:00), f: dict of variance forecasts, sA: arm A sigma. Returns daily account returns."""
    n = len(y)
    sd_true = np.sqrt(y * STEPS / 72)
    shocks = rng.standard_t(5, (n, STEPS)) / np.sqrt(5 / 3)
    dirn = np.where(rng.random(n) < 0.5, 1.0, -1.0)
    drift = edge * sd_true / STEPS                                  # per-step drift in the traded direction
    path = np.cumsum(shocks * (sd_true / np.sqrt(STEPS))[:, None] + drift[:, None], axis=1)   # signed by dirn below
    out = {}
    sig = dict(A=sA, B=np.sqrt(f["M2"] * STEPS / 72), C=np.sqrt(f["M4"] * STEPS / 72), O=sd_true)
    if CALIB:                                                       # frozen level normalisation (design §3): every
        realized = np.abs(path[:, -1] - drift * STEPS) + 0.0        # arm's sigma x trailing-252 median of |move|/sigma,
        for k in ("A", "B", "C"):                                   # computed from completed past sessions only
            ratio = pd.Series(realized / sig[k]).rolling(252, min_periods=60).median().shift(1)
            sig[k] = sig[k] * (ratio / 0.6745).bfill().values      # 0.6745 = median |N(0,1)|
    for k, s in sig.items():
        s_eff = np.maximum(s, sA / CAP)                             # identical leverage cap for every arm
        pnl_units = path[:, -1].copy()                              # move in the traded direction (log units)
        stopped = np.zeros(n, bool)
        if stop:
            hit = (path <= -1.0 * s_eff[:, None])
            stopped = hit.any(1)
            pnl_units = np.where(stopped, -1.0 * s_eff - 0.25 / PRICE, pnl_units)
        gross = RISK * pnl_units / s_eff
        cost = RISK * (COST_PTS / PRICE) / s_eff
        out[k] = dict(r=gross - cost, stopped=stopped, lev=1 / s_eff)
    _ = dirn
    return out


def cer(r, g=GAMMA):
    return 252 * (r.mean() - g / 2 * r.var())


def hac_t(u, lag=6):
    e = u - u.mean()
    n = len(u)
    s = e @ e / n + 2 * sum((1 - k / (lag + 1)) * (e[:-k] @ e[k:]) / n for k in range(1, lag + 1))
    return u.mean() / np.sqrt(s / n)


def stats_for(sim):
    rB, rC, rA, rO = sim["B"]["r"], sim["C"]["r"], sim["A"]["r"], sim["O"]["r"]
    mB, mC = rB.mean(), rC.mean()
    u = (rC - rB) - GAMMA / 2 * ((rC - mC) ** 2 - (rB - mB) ** 2)
    es = lambda r: -np.mean(np.sort(r)[: max(1, int(0.025 * len(r)))])
    dd = lambda r: float(np.max(np.maximum.accumulate(np.cumsum(r)) - np.cumsum(r)))
    eqv = lambda r: r / r.std()                                     # equal realised vol (descriptive normalisation)
    return dict(dCER=cer(rC) - cer(rB), dCER_CvsA=cer(rC) - cer(rA), dCER_OracleVsB=cer(rO) - cer(rB), t=hac_t(u),
                dES=es(rB) - es(rC), dMaxDD=dd(rB) - dd(rC),
                dSharpe=(eqv(rC).mean() - eqv(rB).mean()) * np.sqrt(252),
                stop_B=sim["B"]["stopped"].mean(), stop_C=sim["C"]["stopped"].mean(),
                sd_ratio_C_over_B=rC.std() / rB.std())


def main():
    global CALIB, SIMS
    SIMS = 1000
    allres = {}
    for CALIB in (False, True):
        allres["level_normalised" if CALIB else "raw_levels"] = run_all()
    (HERE / "power_utility.json").write_text(json.dumps(allres, indent=1))


def run_all():
    F = pd.read_csv(FC, index_col=0, parse_dates=True)
    y, M2, M4 = F.y.values, F.M2.values, F.M4.values
    sA_full = pd.Series(np.sqrt(y * STEPS / 72)).rolling(252, min_periods=60).median().shift(1).bfill().values
    res = {}
    for stop in (False, True):
        for edge in (0.0, 0.05, 0.10):
            rows = []
            for _ in range(SIMS):
                ix = block_sample(len(y), N_DEV, BLOCK)
                sim = simulate(y[ix], dict(M2=M2[ix], M4=M4[ix]), sA_full[ix], edge, stop)
                rows.append(stats_for(sim))
            D = pd.DataFrame(rows)
            key = f"{'U2_stop' if stop else 'U1_time_exit'}_edge{edge}"
            print("CALIB" if CALIB else "RAW", end=" ")
            res[key] = dict(
                mean_dCER_pct_per_yr=100 * D.dCER.mean(), sd_dCER_pct=100 * D.dCER.std(),
                mean_dCER_CvsA_pct=100 * D.dCER_CvsA.mean(), mean_dCER_OracleVsB_pct=100 * D.dCER_OracleVsB.mean(),
                power_one_sided_5pct=float((D.t > 1.645).mean()),
                power_and_meets_MEI=float(((D.t > 1.645) & (D.dCER >= MEI_CER)).mean()),
                p_dCER_ge_MEI=float((D.dCER >= MEI_CER).mean()),
                mean_dES_pct_of_account=100 * D.dES.mean(), mean_dMaxDD_pct=100 * D.dMaxDD.mean(),
                mean_dSharpe_equal_vol=D.dSharpe.mean(), mean_sd_ratio_C_over_B=D.sd_ratio_C_over_B.mean(),
                stop_rate_B=D.stop_B.mean(), stop_rate_C=D.stop_C.mean())
            print(key, json.dumps({k: round(v, 4) for k, v in res[key].items()}), flush=True)
    # sample size needed for 80% power at the expected effect (U1, edge 0.05), from the simulated effect and its sd
    e = res["U1_time_exit_edge0.05"]
    z = 1.645 + 0.842
    res["n_sessions_for_80pct_power_U1_edge0.05"] = int(N_DEV * (z * e["sd_dCER_pct"] / max(e["mean_dCER_pct_per_yr"], 1e-9)) ** 2)
    res["settings"] = dict(N_DEV=N_DEV, BLOCK=BLOCK, SIMS=SIMS, RISK_per_day=RISK, COST_PTS=COST_PTS, PRICE=PRICE,
                           GAMMA=GAMMA, CAP=CAP, MEI_CER=MEI_CER, shocks="Student-t(5)", source=str(FC.name), sims=SIMS)
    return res


if __name__ == "__main__":
    main()
