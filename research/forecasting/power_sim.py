"""Market Movement Forecasting: SYNTHETIC power simulation (no real market outcome is used).

DGP per day t: baseline volatility s_t (known to the baseline model, persistent), an extra predictable component
x_t ~ N(0,1) known only to the conditional model, true vol sigma_t = s_t * exp(beta * x_t + u_t - c).
Window return r_t = sigma_t * z_t (Student-t, 5 df, unit variance); realized variance RV_t = sigma_t^2 * exp(eta_t),
eta ~ N(-0.061, 0.35) (measurement noise), plus an unpredictable daily log-vol shock u ~ N(0, 0.35) known to no model. Event E_t = |r_t| >= 2 s_t.
Models: baseline uses s_t (calibrated in-sample); conditional fits log-variance slope on x and a logistic on (x) in a
480-day estimation sample; evaluation on n_oos days. One-sided DM (HAC lag 10), alpha = 0.05/4 (Holm first step).
Reports power by beta, and the Spearman rho(x, |r|/s) that each beta implies (to compare with the S1-tail rho 0.15-0.31).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
N_EST, N_OOS, REPS, ALPHA = 480, 1000, 400, 0.05 / 4


def dm_p(d, lag=10):
    d = np.asarray(d, float)
    n, m = len(d), d.mean()
    e = d - m
    s = e @ e / n + 2 * sum((1 - k / (lag + 1)) * (e[:-k] @ e[k:]) / n for k in range(1, lag + 1))
    return 1 - stats.norm.cdf(m / math.sqrt(max(s, 1e-18) / n))


def one(beta, rng):
    n = N_EST + N_OOS
    ls = np.zeros(n)
    for i in range(1, n):
        ls[i] = 0.97 * ls[i - 1] + 0.25 * rng.normal()            # persistent baseline log-vol
    s = 0.01 * np.exp(ls - ls.mean())
    x = rng.normal(size=n)
    u = rng.normal(0, 0.35, n)                                      # unpredictable daily log-vol shock
    sig = s * np.exp(beta * x + u - (beta ** 2 + 0.35 ** 2) / 2)
    z = rng.standard_t(5, n) / math.sqrt(5 / 3)
    r = sig * z
    rv = sig ** 2 * np.exp(rng.normal(-0.06125, 0.35, n))
    ev = (np.abs(r) >= 2 * s).astype(float)
    tr, te = slice(0, N_EST), slice(N_EST, n)
    # continuous: log RV = a + log s^2 (+ b x)
    y = np.log(rv) - np.log(s ** 2)
    a0 = y[tr].mean()
    b, a1 = np.polyfit(x[tr], y[tr], 1)
    f0 = np.exp(a0) * s[te] ** 2
    f1 = np.exp(a1 + b * x[te]) * s[te] ** 2 * np.exp(-0.5 * np.var(y[tr] - (a1 + b * x[tr])) + 0.5 * np.var(y[tr] - a0))
    q = lambda R, F: R / F - np.log(R / F) - 1
    p_q = dm_p(q(rv[te], f0) - q(rv[te], f1))
    # probability: baseline constant rate; conditional logistic on x
    p0 = np.full(N_OOS, ev[tr].mean())
    from scipy.optimize import minimize
    X = np.c_[np.ones(N_EST), x[tr]]
    nll = lambda w: -np.sum(ev[tr] * (X @ w) - np.log1p(np.exp(X @ w)))
    w = minimize(nll, np.zeros(2), method="BFGS").x
    p1 = 1 / (1 + np.exp(-(w[0] + w[1] * x[te])))
    p_b = dm_p((p0 - ev[te]) ** 2 - (p1 - ev[te]) ** 2)
    rho = stats.spearmanr(x, np.abs(r) / s).statistic
    rel = 1 - q(rv[te], f1).mean() / q(rv[te], f0).mean()
    bss = 1 - ((p1 - ev[te]) ** 2).mean() / ((p0 - ev[te]) ** 2).mean()
    return p_q < ALPHA, p_b < ALPHA, rho, rel, bss, ev.mean()


def main():
    rng = np.random.default_rng(11)
    out = {}
    for beta in (0.05, 0.10, 0.15, 0.20, 0.30, 0.40):
        res = np.array([one(beta, rng) for _ in range(REPS)])
        out[str(beta)] = dict(power_qlike_rv=float(res[:, 0].mean()), power_brier_event=float(res[:, 1].mean()),
                              implied_rho_x_abs_scaled_move=float(res[:, 2].mean()),
                              mean_rel_qlike_gain=float(res[:, 3].mean()), mean_brier_skill=float(res[:, 4].mean()),
                              event_rate=float(res[:, 5].mean()))
        print(beta, out[str(beta)], flush=True)
    json.dump(dict(design=__doc__, n_est=N_EST, n_oos=N_OOS, reps=REPS, alpha=ALPHA, results=out),
              open(HERE / "power_sim.json", "w"), indent=1)


if __name__ == "__main__":
    main()
