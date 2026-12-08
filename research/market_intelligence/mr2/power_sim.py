"""M-R2 power and minimum-useful-effect calculation (synthetic only; no market data).

Setting matched to the frozen design: 1,067 scored forecast days after 378 training days, expanding refits every 21
days, an L2 logistic model with 5 standardized features of which ONE carries signal, persistence typical of trailing
return / volatility features. Truth: P(up) = 0.5 + s * z_t (z standardized, clipped to [0.02, 0.98]); s is the
standard deviation of the true probability around 0.5. Test: Diebold-Mariano with Newey-West (lag 10) on the Brier
differential, one-sided at the first Holm step for three primaries (alpha 0.05/3). Writes power_sim.json.
"""
from __future__ import annotations

import json
import math

import numpy as np
from scipy import stats

import mr2 as M

N_TRAIN, N_OOS, REPS = 378, 1067, 300


def one(s, phi, rng):
    n = N_TRAIN + N_OOS
    X = np.zeros((n, 5))
    e = rng.normal(size=(n, 5))
    for t in range(n):
        X[t] = (phi * X[t - 1] if t else 0) + math.sqrt(1 - phi ** 2) * e[t]
    p = np.clip(0.5 + s * X[:, 0], 0.02, 0.98)
    y = (rng.random(n) < p).astype(float)
    pm, p0 = np.empty(N_OOS), np.empty(N_OOS)
    for i in range(N_OOS):
        t = N_TRAIN + i
        if i % M.REFIT_EVERY == 0:
            Xt, yt = X[:t - 1], y[:t - 1]                     # the previous day's label is not yet known
            mu, sd = Xt.mean(0), Xt.std(0)
            b = M.fit_logistic((Xt - mu) / sd, yt, np.full(5, M.LAMBDA_MAIN))
            base = (1 + yt.sum()) / (2 + len(yt))
        pm[i] = 1 / (1 + math.exp(-(b[0] + ((X[t] - mu) / sd) @ b[1:])))
        p0[i] = base
    yo = y[N_TRAIN:]
    d = (p0 - yo) ** 2 - (pm - yo) ** 2
    acc = np.mean((pm > 0.5) == (yo == 1))
    return M.dm_test(d)["p_one_sided"] < 0.05 / 3, d.mean(), acc


def main():
    rng = np.random.default_rng(11)
    out = {}
    for phi in (0.0, 0.9):
        for s in (0.0, 0.02, 0.035, 0.05, 0.065, 0.08, 0.1):
            r = [one(s, phi, rng) for _ in range(REPS)]
            out[f"phi={phi}|s={s}"] = dict(power=float(np.mean([x[0] for x in r])), mean_brier_gain=float(np.mean([x[1] for x in r])),
                                           true_brier_gain=s ** 2, oracle_accuracy=0.5 + s * math.sqrt(2 / math.pi),
                                           model_accuracy=float(np.mean([x[2] for x in r])))
            print(phi, s, out[f"phi={phi}|s={s}"], flush=True)
    json.dump(out, open("power_sim.json", "w"), indent=1)


if __name__ == "__main__":
    main()
