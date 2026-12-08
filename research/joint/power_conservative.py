"""MMF Amendment 1: CONSERVATIVE synthetic power (no real market data).

Compared with forecasting/power_sim.py (v1.0):
* the baseline does NOT know its volatility component: it sees it with log-error sd 0.20 (an estimated forecast);
* unpredictable daily log-vol shock sd 0.40 with AR(1) persistence 0.3 (autocorrelated loss differences);
* RV measurement noise sd 0.50 (5-minute RV over 6 hours is noisier than the v1.0 assumption);
* n_est 378, n_oos 900 (windows.json after early-close allowance);
* alpha = 0.05 / 8 one-sided (Holm first step over the 8 primary contrasts of Amendment 1).
Maps each planted incremental effect to its implied Spearman rho with |scaled move| and its expected QLIKE gain, so the
minimum improvement can be read in both units.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from scipy import stats
from scipy.optimize import minimize

HERE = Path(__file__).resolve().parent
N_EST, N_OOS, REPS, ALPHA = 378, 900, 400, 0.05 / 8
BASE_ERR, SHOCK, SHOCK_AR, RV_NOISE = 0.20, 0.40, 0.3, 0.50


def dm_p(d, lag=None):
    d = np.asarray(d, float)
    n = len(d)
    lag = lag or int(4 * (n / 100) ** (2 / 9))
    e = d - d.mean()
    s = e @ e / n + 2 * sum((1 - k / (lag + 1)) * (e[:-k] @ e[k:]) / n for k in range(1, lag + 1))
    return 1 - stats.norm.cdf(d.mean() / math.sqrt(max(s, 1e-18) / n))


def one(beta, rng):
    n = N_EST + N_OOS
    ls = np.zeros(n)
    u = np.zeros(n)
    for i in range(1, n):
        ls[i] = 0.97 * ls[i - 1] + 0.25 * rng.normal()
        u[i] = SHOCK_AR * u[i - 1] + math.sqrt(1 - SHOCK_AR ** 2) * SHOCK * rng.normal()
    s_true = 0.01 * np.exp(ls - ls.mean())
    s_hat = s_true * np.exp(rng.normal(0, BASE_ERR, n))                 # the baseline's own (imperfect) forecast
    x = rng.normal(size=n)
    sig = s_true * np.exp(beta * x + u - (beta ** 2 + SHOCK ** 2) / 2)
    r = sig * rng.standard_t(5, n) / math.sqrt(5 / 3)
    rv = sig ** 2 * np.exp(rng.normal(-RV_NOISE ** 2 / 2, RV_NOISE, n))
    ev = (np.abs(r) >= 2 * s_hat).astype(float)
    tr, te = slice(0, N_EST), slice(N_EST, n)
    y = np.log(rv) - np.log(s_hat ** 2)
    a0, v0 = y[tr].mean(), y[tr].var()
    b, a1 = np.polyfit(x[tr], y[tr], 1)
    v1 = np.var(y[tr] - (a1 + b * x[tr]))
    f0 = np.exp(a0 + v0 / 2) * s_hat[te] ** 2
    f1 = np.exp(a1 + b * x[te] + v1 / 2) * s_hat[te] ** 2
    q = lambda R, F: R / F - np.log(R / F) - 1
    q0, q1 = q(rv[te], f0), q(rv[te], f1)
    p0 = np.full(N_OOS, ev[tr].mean())
    X = np.c_[np.ones(N_EST), x[tr]]
    w = minimize(lambda w: -np.sum(ev[tr] * (X @ w) - np.log1p(np.exp(X @ w))), np.zeros(2), method="BFGS").x
    p1 = 1 / (1 + np.exp(-(w[0] + w[1] * x[te])))
    b0, b1 = (p0 - ev[te]) ** 2, (p1 - ev[te]) ** 2
    return (dm_p(q0 - q1) < ALPHA, dm_p(b0 - b1) < ALPHA, stats.spearmanr(x, np.abs(r) / s_hat).statistic,
            1 - q1.mean() / q0.mean(), 1 - b1.mean() / b0.mean())


def main():
    rng = np.random.default_rng(23)
    res = {}
    for beta in (0.05, 0.10, 0.15, 0.20, 0.30, 0.40):
        a = np.array([one(beta, rng) for _ in range(REPS)])
        res[str(beta)] = dict(power_rv_qlike=float(a[:, 0].mean()), power_event_brier=float(a[:, 1].mean()),
                              implied_rho=float(a[:, 2].mean()), mean_rel_qlike_gain=float(a[:, 3].mean()),
                              mean_brier_skill=float(a[:, 4].mean()))
        print(beta, {k: round(v, 3) for k, v in res[str(beta)].items()}, flush=True)
    json.dump(dict(doc=__doc__, params=dict(n_est=N_EST, n_oos=N_OOS, reps=REPS, alpha=ALPHA, base_err=BASE_ERR,
                                             shock=SHOCK, shock_ar=SHOCK_AR, rv_noise=RV_NOISE), results=res),
              open(HERE / "power_conservative.json", "w"), indent=1)


if __name__ == "__main__":
    main()
