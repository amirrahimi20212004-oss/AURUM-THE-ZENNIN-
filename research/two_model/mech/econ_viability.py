"""Zero-cost economic viability assessment for F1/F2 alternatives — SYNTHETIC / ANALYTIC ONLY.

No real future-return relationship is computed; predictive strength rho is an ASSUMED input everywhere.
Measured inputs (measurement-only, from Stage A): median 60-s mid-change scale s60 and mean decision-time spread by
year. Assumptions (flagged): random-walk horizon scaling sigma_h = s60*sqrt(h/60); Gaussian linear forecasts;
exponential information decay for latency sensitivity; Brownian 1-s paths for passive fills.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
TICK, ALPHA = 0.25, 0.05 / 39
Z = stats.norm.ppf(1 - ALPHA) + stats.norm.ppf(0.8)          # 3.86
SESSION_S = 21470                                            # usable decision span 10:00-15:57:50
MBP1_USD_PER_SESSION = 20.9312 / 60


def regimes():
    o = json.load(open(HERE / "stage_a_measurement.json"))
    sp = {}
    for d, v in o["sessions"].items():
        sp.setdefault(d[:4], []).append(v["spread_ticks_at_decision"]["mean"])
    s60 = o["s60_median_by_year_pts"]
    return {"2019-like": dict(s60=s60["2019"], spread=float(np.mean(sp["2019"]))),
            "2021-like": dict(s60=s60["2021"], spread=float(np.mean(sp["2021"])))}


def costs(spread_ticks, stress):
    return spread_ticks * TICK + (2 * TICK + 5.50 / 20 if stress else 4.50 / 20)


def aggressive(rho, sig, c, n_dec, min_trades):
    """Oracle Gaussian linear forecast, trade iff |forecast| > c (optimal), threshold capped so that
    trades/session >= min_trades. Returns (net/session, net/trade, trades/session)."""
    a_max = stats.norm.isf(min_trades / (2 * n_dec)) if min_trades < 2 * n_dec else 0.0
    a = min(c / (rho * sig), a_max) if rho > 0 else a_max
    p = 2 * stats.norm.sf(a)
    per_trade = rho * sig * stats.norm.pdf(a) / stats.norm.sf(a) - c
    return n_dec * p * per_trade, per_trade, n_dec * p


def solve_rho(fn, target, lo=1e-4, hi=0.8):
    if fn(hi) < target:
        return float("nan")
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if fn(mid) < target else (lo, mid)
    return hi


def table_aggressive(R):
    out = {}
    for name, r in R.items():
        for h in (10, 30, 60, 300, 900, 1800):
            sig = r["s60"] * math.sqrt(h / 60)
            n_dec = SESSION_S / (h + 0.5)
            cb, cs = costs(r["spread"], False), costs(r["spread"], True)
            row = {"sigma_h_pts": round(sig, 2), "decisions_per_session": round(n_dec, 1),
                   "cost_base_pts": round(cb, 3), "cost_stress_pts": round(cs, 3)}
            for mt in (1, 5, 20):
                be_b = solve_rho(lambda x: aggressive(x, sig, cb, n_dec, mt)[0], 1e-9)
                be_s = solve_rho(lambda x: aggressive(x, sig, cs, n_dec, mt)[0], 1e-9)
                # meaningful profit: stress net/session >= 5 pts ($100/contract) AND stress net/trade >= 0.25 pt
                mp = solve_rho(lambda x: min(aggressive(x, sig, cs, n_dec, mt)[0] - 5.0,
                                             20 * (aggressive(x, sig, cs, n_dec, mt)[1] - 0.25)), 0.0)
                if math.isfinite(mp):
                    ns, nt, tr = aggressive(mp, sig, cs, n_dec, mt)
                    n_trades = (Z * sig / nt) ** 2
                    sessions = n_trades / tr
                else:
                    tr = sessions = float("nan")
                row[f"min_trades_{mt}"] = dict(rho_BE_base=round(be_b, 4), rho_BE_stress=round(be_s, 4), rho_MP_stress=round(mp, 4),
                                               trades_per_session_at_MP=round(tr, 1),
                                               sessions_to_confirm_MP_net=round(sessions, 0) if math.isfinite(sessions) else None,
                                               mbp1_cost_usd=round(sessions * MBP1_USD_PER_SESSION, 0) if math.isfinite(sessions) else None)
            out[f"{name}_h{h}"] = row
    return out


def latency_multiplier():
    """Information decaying exponentially with timescale tau: the move captured over (L, L+h] relative to
    (0, h] is exp(-L/tau) * (1 - e^{-h/tau}) / (1 - e^{-h/tau}) = exp(-L/tau). Required zero-latency rho
    = required rho x exp(L/tau)."""
    return {f"tau{tau}s": {f"L{L}s": round(math.exp(L / tau), 3) for L in (0.05, 0.25, 1.0)} for tau in (1, 5, 30, 300)}


def horizon_dilution(R):
    """If the predictable move m is fixed and realised with timescale tau (OFI-like), rho_h = m(1-e^{-h/tau})/
    sigma_h falls with h while cost per trade is fixed: the economics depend on m, not on the horizon."""
    r = R["2021-like"]; out = {}
    for tau in (2, 10, 60):
        for h in (10, 60, 300):
            sig = r["s60"] * math.sqrt(h / 60)
            out[f"tau{tau}_h{h}"] = round((1 - math.exp(-h / tau)) / sig, 4)   # rho per 1 pt of predictable move
    return out


def passive(rho, a, sig60, spread_t, h, adverse=0.0, fill="through", n=20000, seed=0, stress=False):
    """Passive entry at the touch (buy at bid / sell at ask) resting for h seconds from arrival; Brownian 1-s mid
    with the signal's drift; fill on a 1-tick trade-through (or touch); hold h after fill; exit aggressively.
    Returns (net per decision, fill rate, net per fill)."""
    rng = np.random.default_rng(seed)
    s1 = sig60 / math.sqrt(60); sp = spread_t * TICK
    z = rng.standard_normal(n * 4); z = z[np.abs(z) > a][:n]
    if len(z) == 0:
        return 0.0, 0.0, 0.0
    d = np.sign(z)
    sig_h = sig60 * math.sqrt(h / 60)
    drift = rho * sig_h * np.abs(z) / h                       # per second, in the predicted direction
    steps = rng.standard_normal((len(z), 2 * h)) * s1 + drift[:, None]
    path = np.cumsum(steps, 1)                                # signed: + = predicted direction
    lvl = -(sp / 2 + (TICK if fill == "through" else 0.0))    # mid must move against us by this to fill
    hit = path[:, :h] <= lvl
    filled = hit.any(1)
    tf = np.argmax(hit, 1)
    exit_mid = path[np.arange(len(z)), np.minimum(tf + h, 2 * h - 1)] - adverse
    fee = (5.50 if stress else 4.50) / 20 + (2 * TICK if stress else 0.0) * 0.5   # stress: +1 tick on aggressive exit only
    net = np.where(filled, exit_mid - sp / 2 - (-sp / 2) - fee, 0.0)          # entry at bid = mid0 - sp/2
    return float(net.mean()), float(filled.mean()), float(net[filled].mean()) if filled.any() else 0.0


def table_passive(R):
    out = {}
    r = R["2021-like"]
    for h in (10, 60, 300):
        for adverse in (0.0, 0.25):
            for fill in ("through", "touch"):
                best = {}
                for rho in (0.0, 0.03, 0.06, 0.10, 0.15):
                    res = [(a,) + passive(rho, a, r["s60"], r["spread"], h, adverse, fill, n=8000, seed=int(rho * 1000) + h)
                           for a in (0.5, 1.0, 1.5, 2.0)]
                    a, nd, fr, nf = max(res, key=lambda x: x[1])
                    n_dec = SESSION_S / (2 * h)
                    best[str(rho)] = dict(best_threshold=a, net_per_decision=round(nd, 3), fill_rate=round(fr, 3),
                                          net_per_fill=round(nf, 3),
                                          net_per_session=round(nd * n_dec * 2 * stats.norm.sf(a), 2))
                out[f"h{h}_adverse{adverse}_{fill}"] = best
    # aggressive comparison at the same settings (oracle)
    agg = {}
    for h in (10, 60, 300):
        sig = r["s60"] * math.sqrt(h / 60); n_dec = SESSION_S / (h + 0.5)
        agg[f"h{h}"] = {str(rho): round(aggressive(rho, sig, costs(r["spread"], False), n_dec, 1)[0], 2) for rho in (0.03, 0.06, 0.10, 0.15)}
    out["aggressive_base_net_per_session_same_regime"] = agg
    return out


def table_abstention(R):
    """Estimation error: beta_hat ~ N(rho, 1/n_eff). Rule: trade iff |z| sigma (|beta_hat| - kappa/sqrt(n_eff)) > c.
    Expected stress net per session at h = 60 s, 2021-like regime, averaged over beta_hat draws."""
    r = R["2021-like"]; sig = r["s60"]; c = costs(r["spread"], True); n_dec = SESSION_S / 60.5
    rng = np.random.default_rng(3); out = {}
    for rho in (0.03, 0.06, 0.10, 0.15):
        for n_eff in (2000, 10000, 43000):
            for kappa in (0.0, 1.0, 2.0):
                b = rng.normal(rho, 1 / math.sqrt(n_eff), 4000)
                eff = np.abs(b) - kappa / math.sqrt(n_eff)
                vals = []
                for bi, ei in zip(b, eff):
                    if ei <= 0:
                        vals.append(0.0); continue
                    a = c / (sig * ei)
                    vals.append(2 * n_dec * (np.sign(bi) * rho * sig * stats.norm.pdf(a) - c * stats.norm.sf(a)))
                vals = np.array(vals)
                out[f"rho{rho}_neff{n_eff}_kappa{kappa}"] = dict(mean_net_per_session=round(float(vals.mean()), 3),
                                                                 p_trading=round(float((eff > 0).mean()), 3),
                                                                 p_net_negative=round(float((vals < 0).mean()), 3))
    return out


def main():
    R = regimes()
    out = dict(inputs_measured=R, assumptions=[
        "sigma_h = s60*sqrt(h/60) (random walk)", "Gaussian linear forecast with correlation rho (assumed, not measured)",
        "stress = +1 tick per aggressive fill, $5.50 fee, 1 s latency", "decisions spaced by the horizon (non-overlapping)",
        "meaningful profit: stress net >= 5 pts/session ($100/contract/day) and >= 0.25 pt/trade",
        "confirmation: one-sided alpha 0.05/39, power 0.8, trade P&L SD = sigma_h"],
        aggressive=table_aggressive(R), latency_multiplier=latency_multiplier(),
        rho_per_point_of_predictable_move=horizon_dilution(R), passive=table_passive(R), abstention=table_abstention(R))
    json.dump(out, open(HERE / "econ_viability.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
