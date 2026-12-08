"""H-FOMC-IND independent power audit (no FOMC-window return is computed; synthetic returns only).

Inputs (all already-seen, non-event-specific quantities):
  * sigma sources: (a) s.d. of 16:00->16:00 close-to-close log returns, all 2010-2016 panel days EXCLUDING statement
    days and the day before/after; (b) sqrt(mean full-session RV, 18:00->16:00, 30-min returns), same exclusion;
    (c) per-event heteroskedastic sigma_i proportional to the ex-ante rv20 at each event's entry day.
  * event list and per-event entry price level (for costs) from fomc_events.json / the MMF panel price at 10:00.
Simulation applies the FROZEN decision rule of fomc_test.classify to synthetic event returns.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import fomc_test as T  # noqa: E402

PANEL = ROOT / "research/forecasting/out_2010_2016/panel.csv"
EFFECTS = (0, 15, 20, 25, 30, 37, 49)
SIMS = 20000


def inputs():
    E = pd.DataFrame(json.loads((HERE / "fomc_events.json").read_text()))
    E = E[E.status == "INCLUDED"].reset_index(drop=True)
    P = pd.read_csv(PANEL, index_col=0, parse_dates=[0])
    sd_days = pd.DatetimeIndex(pd.to_datetime(E.statement_date))
    excl = set()
    for d in sd_days:
        i = P.index.searchsorted(d)
        excl |= set(P.index[max(0, i - 1): i + 2])
    Q = P[~P.index.isin(excl)]
    s_cc = float(Q.r1.std() * 1e4)
    s_rv = float(math.sqrt(Q.rvA.mean()) * 1e4)
    ent = pd.to_datetime(E.entry_day)
    rv20 = P.rv20.reindex(ent, method="ffill").values
    px = P.price10.reindex(ent, method="ffill").values
    years = pd.to_datetime(E.statement_date).dt.year.values
    rel = rv20 / np.nanmean(rv20)
    rel = np.where(np.isfinite(rel), rel, 1.0)        # 2010-06-22 entry has < 10 sessions of history: average weight
    return dict(n=len(E), s_cc=s_cc, s_rv=s_rv, rel_vol=rel, price=px, years=years,
                excluded_days=len(excl))


def simulate(inp, effect_bp, sigma_bp, hetero=True, shock="t4", tau_bp=0.0, rng=None):
    rng = rng or np.random.default_rng(1)
    n = inp["n"]
    sig = sigma_bp * (inp["rel_vol"] if hetero else np.ones(n))
    if shock == "t4":
        z = rng.standard_t(4, (SIMS, n)) / math.sqrt(2.0)
    else:
        z = rng.standard_normal((SIMS, n))
    yrs, inv = np.unique(inp["years"], return_inverse=True)
    common = rng.normal(0, tau_bp, (SIMS, len(yrs)))[:, inv] if tau_bp > 0 else 0.0
    gross = effect_bp + common + sig * z
    cost_b = 1e4 * T.COST_PTS["base"] / inp["price"]
    cost_s = 1e4 * T.COST_PTS["stress"] / inp["price"]
    Yb, Ys = gross - cost_b, gross - cost_s
    v = T.classify_batch(Yb, Ys, inp["years"], cost_b)
    m = Yb.mean(1)
    se = Yb.std(1, ddof=1) / math.sqrt(n)
    out = {k: float(np.mean(v == k)) for k in T.VERDICTS}
    E = Yb - m[:, None]
    s = (E * E).sum(1) / n + 2 * sum((1 - k / 3) * (E[:, k:] * E[:, :-k]).sum(1) / n for k in (1, 2))
    p = np.maximum(stats.t.sf(m / se, n - 1), stats.t.sf(m / np.sqrt(s / n), n - 1))
    return out | dict(primary_rejects=float(np.mean(p < T.ALPHA)))


def analytic(n, sigma_bp, effect_net):
    se = sigma_bp / math.sqrt(n)
    crit = stats.t.ppf(1 - T.ALPHA, n - 1)
    return float(1 - stats.nct.cdf(crit, n - 1, effect_net / se)), float(crit * se + (stats.norm.ppf(0.8)) * se)


def main():
    inp = inputs()
    mean_cost = float(np.mean(1e4 * T.COST_PTS["base"] / inp["price"]))
    res = dict(n_events=inp["n"], sigma_close_to_close_bp=inp["s_cc"], sigma_rv_based_bp=inp["s_rv"],
               excluded_event_adjacent_days=inp["excluded_days"], mean_base_cost_bp=mean_cost,
               mean_stress_cost_bp=float(np.mean(1e4 * T.COST_PTS["stress"] / inp["price"])))
    res["analytic_noncentral_t"] = {f"sigma{int(s)}": {f"{e}bp_gross": dict(power=round(analytic(inp["n"], s, e - mean_cost)[0], 3))
                                                      for e in EFFECTS} | dict(MDE80_net_bp=round(analytic(inp["n"], s, 0)[1], 1))
                                    for s in (inp["s_rv"], inp["s_cc"], 1.25 * inp["s_cc"])}
    scen = {"S1_cc_sigma_normal_homosk": dict(sigma_bp=inp["s_cc"], hetero=False, shock="normal"),
            "S2_cc_sigma_t4_hetero": dict(sigma_bp=inp["s_cc"], hetero=True, shock="t4"),
            "S3_rv_sigma_t4_hetero": dict(sigma_bp=inp["s_rv"], hetero=True, shock="t4"),
            "S4_cc_sigma_t4_hetero_yearcluster10": dict(sigma_bp=inp["s_cc"], hetero=True, shock="t4", tau_bp=10.0),
            "S5_cc_sigma_t4_hetero_yearcluster20": dict(sigma_bp=inp["s_cc"], hetero=True, shock="t4", tau_bp=20.0),
            "S6_sigma_x1.25_t4_hetero": dict(sigma_bp=1.25 * inp["s_cc"], hetero=True, shock="t4")}
    res["verdict_probabilities"] = {}
    for name, kw in scen.items():
        res["verdict_probabilities"][name] = {f"{e}bp": simulate(inp, e, rng=np.random.default_rng(100 + e), **kw) for e in EFFECTS}
        print(name, {e: (round(v["primary_rejects"], 2), round(v["SUPPORTED_INDEPENDENT"], 2), round(v["INCONCLUSIVE"], 2))
                     for e, v in res["verdict_probabilities"][name].items()}, flush=True)
    # calibration of PUBLISHED_SIZE_EXCLUDED: P(verdict excludes 49 bp | true effect >= 49), 100k replications
    global SIMS
    SIMS, cal = 100000, {}
    for name in ("S1_cc_sigma_normal_homosk", "S2_cc_sigma_t4_hetero", "S5_cc_sigma_t4_hetero_yearcluster20", "S6_sigma_x1.25_t4_hetero"):
        kw = scen[name]
        cal[name] = {}
        for e in (49, 55, 60):
            v = simulate(inp, e, rng=np.random.default_rng(900 + e), **kw)
            cal[name][f"{e}bp"] = dict(P_PUBLISHED_SIZE_EXCLUDED=v["PUBLISHED_SIZE_EXCLUDED"], P_NEGATIVE=v["NEGATIVE"],
                                       P_NOT_ECONOMIC=v["NOT_ECONOMIC"],
                                       P_any_verdict_rejecting_49=v["PUBLISHED_SIZE_EXCLUDED"] + v["NEGATIVE"] + v["NOT_ECONOMIC"])
    res["calibration_published_size_excluded"] = cal
    # sensitivity sample: excluding the nine v1.0-unverified meetings (n = 44), analytic iid-t power on the primary test
    res["sensitivity_n44_analytic"] = {f"{e}bp_gross": round(analytic(44, inp["s_cc"], e - mean_cost)[0], 3) for e in EFFECTS} | dict(
        MDE80_net_bp=round(analytic(44, inp["s_cc"], 0)[1], 1))
    (HERE / "power_audit.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
