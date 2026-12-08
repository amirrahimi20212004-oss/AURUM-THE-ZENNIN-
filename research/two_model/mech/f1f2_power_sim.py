"""F1/F2 power and null-size simulation on SYNTHETIC data (no market outcome is used).

Synthetic NQ-like RTH sessions on a 10-s clock (2,340 steps):
  * volatility = year level (held-bar 1-min sd) x intraday U-shape x log-AR(1) clustering (half-life ~1 h, sd 0.4)
  * Student-t(4) innovations; OFI with AR(1) phi_x; returns load on the OFI innovation only (efficient null); (held-data calibration ~0; sensitivity 0.3) and
    contemporaneous loading kappa on returns (literature range; NOT estimated from outcomes)
  * predictive effect: each future 10-s scaled return loads b_s on standardised OFI60 at the previous step;
    session heterogeneity b_s = b * (1 + tau * N(0,1))
  * bid/ask spread 1 or 2 ticks with the held-window 2-tick share by year (higher when volatility is high)
The analysis replicates the frozen F1 pipeline: 10-s prediction grid (overlapping 60-s targets), vol-scaled
winsorised target, baseline B1 (lagged returns, volatility, time of day), M1 = B1 + OFI10 + OFI60 + QI,
5-fold cross-fitting by session, Clark-West statistic averaged per session, one-sided session-cluster t-test with
G-1 df. The executable trade translation uses the same cross-fitted forecasts.
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
STEPS, H, TICK, COMM = 2340, 6, 0.25, 0.225
SIG1M = {2017: 1.613, 2018: 3.913, 2019: 2.898, 2020: 6.429, 2021: 6.381}
P2TICK = {2017: 0.171, 2018: 0.363, 2019: 0.216, 2020: 0.60, 2021: 0.673}
ALPHA = 0.05 / 39
K0, K1 = 180, STEPS - H - 2          # predictions 10:00:00 .. ~15:58:50


def useason(n=STEPS):
    u = np.linspace(0, 1, n)
    return 0.8 + 1.0 * np.exp(-u / 0.06) + 0.35 * np.exp(-(1 - u) / 0.08)


SEAS = useason()


def session(rng, year, b, kappa, phi_x, tau):
    phi_v, s_v = 0.5 ** (1 / 360), 0.4
    v = np.empty(STEPS); v[0] = rng.normal(0, s_v)
    e = rng.normal(0, s_v * math.sqrt(1 - phi_v ** 2), STEPS)
    for k in range(1, STEPS):
        v[k] = phi_v * v[k - 1] + e[k]
    lvl = math.exp(rng.normal(0, 0.25))                          # day-level vol dispersion within year
    sig = SIG1M[year] / math.sqrt(6) * SEAS * np.exp(v - s_v ** 2 / 2) * lvl
    tx = rng.standard_t(5, STEPS) / math.sqrt(5 / 3)
    x = np.empty(STEPS); x[0] = tx[0]
    for k in range(1, STEPS):
        x[k] = phi_x * x[k - 1] + math.sqrt(1 - phi_x ** 2) * tx[k]
    o60 = np.convolve(x, np.ones(6), "full")[:STEPS] / math.sqrt(6 * (1 + 2 * phi_x) / (1 - phi_x) if phi_x else 6)
    o60 = (o60 - o60.mean()) / o60.std()
    eps = rng.standard_t(4, STEPS) / math.sqrt(2)
    bs = b * (1 + tau * rng.normal())
    # efficient-market null: prices respond only to the UNPREDICTABLE part of order flow (OFI innovation), so
    # persistent order flow alone creates no return predictability (Bouchaud et al. 2004)
    innov = np.r_[x[0], x[1:] - phi_x * x[:-1]]
    innov = innov / innov.std()
    z = kappa * innov + math.sqrt(1 - kappa ** 2) * eps
    z[1:] += bs * o60[:-1]
    r = sig * z
    qi = 0.5 * x + math.sqrt(0.75) * rng.normal(size=STEPS)
    p2 = np.minimum(0.95, P2TICK[year] * (sig / sig.mean()) ** 0.5)
    spr = np.where(rng.random(STEPS) < p2, 2, 1) * TICK
    return r, x, o60, qi, spr


def features(r, x, o60, qi, spr):
    c = np.concatenate([[0.0], np.cumsum(r)])
    k = np.arange(K0, K1)
    win = lambda a, b_: c[k + 1 - a] - c[k + 1 - b_]               # sum r[k-b_+1 .. k-a]
    c2 = np.concatenate([[0.0], np.cumsum(r * r)])
    sh = np.sqrt((c2[k + 1] - c2[k + 1 - 180]) / 180)            # trailing-30-min 10-s sd (known at t)
    s60 = sh * math.sqrt(6)
    y_pts = c[k + 1 + H] - c[k + 1]
    y = np.clip(y_pts / s60, -8, 8)
    tod = np.minimum((k - K0) // 360, 5)
    D = np.eye(6)[tod][:, 1:]
    B = np.column_stack([np.ones(len(k)), win(0, 1) / sh, win(1, 6) / (sh * math.sqrt(5)), win(6, 30) / (sh * math.sqrt(24)),
                         np.log(sh), D])
    F = np.column_stack([x[k], o60[k], qi[k]])
    half = spr[k] / 2
    exit_half = spr[np.minimum(k + H, STEPS - 1)] / 2
    return B, F, y, y_pts, s60, half, exit_half


def ols_fit(X, y):
    return np.linalg.lstsq(X, y, rcond=None)[0]


def analyse(sessions, folds=5, rng=None, trade=True, stress=False):
    G = len(sessions)
    fid = np.arange(G) % folds
    pred_b, pred_m = [None] * G, [None] * G
    for f in range(folds):
        tr = [i for i in range(G) if fid[i] != f]
        Xb = np.vstack([sessions[i][0] for i in tr]); Xm = np.hstack([Xb, np.vstack([sessions[i][1] for i in tr])])
        yy = np.concatenate([sessions[i][2] for i in tr])
        bb, bm = ols_fit(Xb, yy), ols_fit(Xm, yy)
        for i in range(G):
            if fid[i] == f:
                B, F = sessions[i][0], sessions[i][1]
                pred_b[i], pred_m[i] = B @ bb, np.hstack([B, F]) @ bm
    cw, pc, net_tr, n_tr, days = [], [], [], [], []
    for i in range(G):
        B, F, y, y_pts, s60, half, exit_half = sessions[i]
        e1, e2 = y - pred_b[i], y - pred_m[i]
        cw.append(np.mean(e1 ** 2 - (e2 ** 2 - (pred_b[i] - pred_m[i]) ** 2)))
        if trade:   # executable rule: trade iff |forecast pts| > half-spread now + expected exit half-spread + fee
            mu = (pred_m[i] - pred_b[i] + pred_b[i]) * s60
            cost_hat = half + np.mean(half) + COMM
            nxt, pnl = 0, []
            for j in range(len(mu)):
                if j < nxt or abs(mu[j]) <= cost_hat[j]:
                    continue
                d = 1 if mu[j] > 0 else -1
                extra = (2 * TICK + 0.05) if stress else 0.0
                pnl.append(d * y_pts[j] - half[j] - exit_half[j] - COMM - extra)
                nxt = j + H + 1
            net_tr.append(sum(pnl)); n_tr.append(len(pnl))
    cw = np.array(cw)
    t_cw = cw.mean() / (cw.std(ddof=1) / math.sqrt(G))
    # PRIMARY: pooled partial slope of OFI60 on the scaled target given B1, session-clustered (CR1) SE, t(G-1)
    B = np.vstack([s[0] for s in sessions]); y = np.concatenate([s[2] for s in sessions])
    o = np.concatenate([s[1][:, 1] for s in sessions]); gid = np.repeat(np.arange(G), [len(s[2]) for s in sessions])
    ro = o - B @ ols_fit(B, o); ry = y - B @ ols_fit(B, y)
    beta = (ro @ ry) / (ro @ ro)
    e = ry - beta * ro
    sc = np.bincount(gid, weights=ro * e)
    se = math.sqrt((sc @ sc) * G / (G - 1)) / (ro @ ro)
    t = beta / se
    p = 1 - stats.t.cdf(t, G - 1)
    out = dict(t=float(t), p=float(p), t_cw=float(t_cw), p_cw=float(1 - stats.t.cdf(t_cw, G - 1)),
               partial_rho=float(np.corrcoef(ro, ry)[0, 1]), deff=float((se ** 2) / (np.var(e) / (ro @ ro))))
    if trade:
        out.update(net_per_trade=float(sum(net_tr) / max(sum(n_tr), 1)), trades_per_day=float(np.mean(n_tr)),
                   net_per_day=float(np.mean(net_tr)))
    return out


def years_for(G):
    ys = sorted(SIG1M)
    return [ys[i % 5] for i in range(G)]


def run(G, rho_b, kappa=0.5, phi_x=0.05, tau=0.0, sims=200, seed=0, trade=False, stress=False):
    rng = np.random.default_rng(seed)
    res = []
    for _ in range(sims):
        S = [features(*session(rng, y, rho_b, kappa, phi_x, tau)) for y in years_for(G)]
        res.append(analyse(S, trade=trade, stress=stress))
    return res


def calibrate(b, kappa=0.5, phi_x=0.05, n=60, seed=99):
    """Implied partial correlation of OFI60 with the scaled 60-s target given B1 (large synthetic sample)."""
    rng = np.random.default_rng(seed)
    S = [features(*session(rng, y, b, kappa, phi_x, 0.0)) for y in years_for(n)]
    B = np.vstack([s[0] for s in S]); y = np.concatenate([s[2] for s in S]); o = np.vstack([s[1] for s in S])[:, 1]
    ry = y - B @ ols_fit(B, y); ro = o - B @ ols_fit(B, o)
    return float(np.corrcoef(ry, ro)[0, 1])


def main():
    t0 = time.time()
    out = {"alpha_one_sided": ALPHA}
    # calibrate b -> partial rho
    cal = {b: calibrate(b) for b in (0.0, 0.01, 0.02, 0.03)}
    slope = np.polyfit(list(cal), list(cal.values()), 1)[0]
    out["calibration_b_to_partial_rho"] = {str(k): round(v, 4) for k, v in cal.items()}
    b_of = lambda rho: rho / slope
    # size under the null (realistic dependence), nominal 0.05 / 0.01 / 0.00128 tails
    size = {}
    for G in (20, 40):
        for phi_x, tau in ((0.05, 0.0), (0.3, 0.0)):
            r = run(G, 0.0, phi_x=phi_x, tau=tau, sims=600, seed=G + int(phi_x * 100))
            ps = np.array([x["p"] for x in r]); ts = np.array([x["t"] for x in r])
            pc = np.array([x["p_cw"] for x in r]); dd = np.array([x["deff"] for x in r])
            size[f"G{G}_phi{phi_x}"] = dict(rej_0_05=float((ps < 0.05).mean()), rej_0_01=float((ps < 0.01).mean()),
                                            rej_alpha=float((ps < ALPHA).mean()), t_mean=float(ts.mean()), t_sd=float(ts.std()),
                                            cw_rej_0_05=float((pc < 0.05).mean()), deff_median=float(np.median(dd)),
                                            n_per_session=K1 - K0, n_eff_per_session=float((K1 - K0) / np.median(dd)))
            print("size", G, phi_x, size[f"G{G}_phi{phi_x}"], round(time.time() - t0), flush=True)
    out["null_size"] = size
    # power at alpha = 0.05/39
    pw = {}
    for rho in (0.02, 0.03, 0.04, 0.06):
        for tau in (0.0, 0.75):
            for G in (20, 40, 60, 80):
                r = run(G, b_of(rho), tau=tau, sims=150, seed=int(rho * 1000) + G + int(tau * 10))
                pw[f"rho{rho}_tau{tau}_G{G}"] = float(np.mean([x["p"] < ALPHA for x in r]))
                print("power", rho, tau, G, pw[f"rho{rho}_tau{tau}_G{G}"], round(time.time() - t0), flush=True)
    out["power"] = pw
    # executable forecast-to-trade translation (synthetic), G=40, tau=0
    tr = {}
    for rho in (0.0, 0.02, 0.04, 0.06, 0.09):
        r = run(40, b_of(rho), sims=40, seed=7 + int(rho * 1000), trade=True)
        a = lambda k: [x[k] for x in r]
        tr[str(rho)] = dict(net_per_trade_pts=round(float(np.mean(a("net_per_trade"))), 3),
                            net_per_trade_sd_across_sims=round(float(np.std(a("net_per_trade"))), 3),
                            trades_per_day=round(float(np.mean(a("trades_per_day"))), 2),
                            net_per_day_pts=round(float(np.mean(a("net_per_day"))), 2),
                            p_net_per_day_positive=round(float(np.mean(np.array(a("net_per_day")) > 0)), 2))
        print("trade", rho, tr[str(rho)], round(time.time() - t0), flush=True)
    out["trade_translation_G40"] = tr
    out["runtime_s"] = round(time.time() - t0)
    json.dump(out, open(HERE / "f1f2_power_sim.json", "w"), indent=1)


def f2_power():
    """F2: event-level cluster power for a mean signed change (F2a) and replenishment slope (F2b)."""
    out = {}
    rng = np.random.default_rng(5)
    for n_e in (50, 150, 300):
        for G in (20, 40, 60, 80):
            for mu_frac in (0.0, 0.5, 1.0):          # effect as a fraction of round-trip cost at event times
                rej_a, rej_b = 0, 0
                sims = 300
                for _ in range(sims):
                    means, slopes = [], []
                    for y in years_for(G):
                        sd60 = SIG1M[y] * 1.5         # post-sweep volatility assumed 1.5x unconditional
                        cost = (1 + P2TICK[y]) * TICK + COMM + 0.25   # wider post-sweep spread (+1 tick)
                        u = rng.normal(0, 0.3 * sd60)  # session random effect
                        rr = rng.normal(size=n_e)
                        eff = mu_frac * cost
                        yv = u + eff + rng.standard_t(4, n_e) / math.sqrt(2) * sd60
                        yb = u + eff * rr / 0.7 * 0.5 + rng.standard_t(4, n_e) / math.sqrt(2) * sd60  # Q5-Q1 ~ eff
                        means.append(yv.mean() / sd60)
                        slopes.append(np.polyfit(rr, yb / sd60, 1)[0])
                    for arr, key in ((means, "a"), (slopes, "b")):
                        arr = np.array(arr); t = arr.mean() / (arr.std(ddof=1) / math.sqrt(G))
                        p = 2 * (1 - stats.t.cdf(abs(t), G - 1)) if key == "a" else 1 - stats.t.cdf(t, G - 1)
                        if p < ALPHA:
                            if key == "a": rej_a += 1
                            else: rej_b += 1
                out[f"ne{n_e}_G{G}_eff{mu_frac}"] = dict(F2a=rej_a / sims, F2b=rej_b / sims)
    json.dump(out, open(HERE / "f2_power_sim.json", "w"), indent=1)
    print(json.dumps(out))





def finish():
    """Resume after the first run hit the session time limit: parse completed size/power lines, finish the rest."""
    import ast, re
    out = {"alpha_one_sided": ALPHA}
    cal = {b: calibrate(b) for b in (0.0, 0.01, 0.02, 0.03)}
    slope = np.polyfit(list(cal), list(cal.values()), 1)[0]
    out["calibration_b_to_partial_rho"] = {str(k): round(v, 4) for k, v in cal.items()}
    b_of = lambda rho: rho / slope
    size, pw = {}, {}
    for line in open(HERE / "sim_log.txt"):
        if line.startswith("size"):
            _, G, phi, rest = line.split(" ", 3)
            size[f"G{G}_phi{phi}"] = ast.literal_eval(rest[: rest.rindex("}") + 1])
        elif line.startswith("power"):
            _, rho, tau, G, v, _t = line.split()
            pw[f"rho{rho}_tau{tau}_G{G}"] = float(v)
    for G in (60, 80):
        k = f"rho0.06_tau0.75_G{G}"
        if k not in pw:
            r = run(G, b_of(0.06), tau=0.75, sims=150, seed=60 + G + 7)
            pw[k] = float(np.mean([x["p"] < ALPHA for x in r]))
    out["null_size"], out["power"] = size, pw
    tr = {}
    for rho in (0.0, 0.02, 0.04, 0.06, 0.09):
        for stress in (False, True):
            r = run(40, b_of(rho), sims=30, seed=7 + int(rho * 1000), trade=True, stress=stress)
            a = lambda k: np.array([x[k] for x in r])
            tr[f"{rho}_{'stress' if stress else 'base'}"] = dict(
                net_per_trade_pts=round(float(a("net_per_trade").mean()), 3),
                net_per_trade_sd_across_sims=round(float(a("net_per_trade").std()), 3),
                trades_per_day=round(float(a("trades_per_day").mean()), 2),
                net_per_day_pts=round(float(a("net_per_day").mean()), 2),
                net_per_day_sd_across_sims=round(float(a("net_per_day").std()), 2),
                share_sims_net_per_day_positive=round(float((a("net_per_day") > 0).mean()), 2))
            print("trade", rho, stress, tr[f"{rho}_{'stress' if stress else 'base'}"], flush=True)
    out["trade_translation_G40"] = tr
    json.dump(out, open(HERE / "f1f2_power_sim.json", "w"), indent=1)


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    {"f2": f2_power, "finish": finish}.get(arg, main)()
