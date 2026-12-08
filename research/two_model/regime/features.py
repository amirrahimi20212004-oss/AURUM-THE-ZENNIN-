"""Ex-ante market-state features on CME NQ DEV bars (2017-04..2021-12). NO strategy outcome is computed here.

Every feature has a decision time tau (minutes after 09:30 ET) and uses only data strictly before tau
(prior sessions, the overnight session, and RTH bars [0, tau)). `prefix_invariance_test` proves it by recomputing
each feature after deleting all data at/after tau and all later sessions.
Hindsight descriptors (full-day range, full-day trend efficiency, close location) are computed separately and
labelled as OUTCOME-SIDE: they may be used only as targets / descriptions, never as features.
"""
from __future__ import annotations

import json
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
EPS = 1e-12

FEATURES = {
    # name: (decision time tau in minutes after 09:30, description)
    "rv20": (0, "mean RTH realised vol (std of 1m log returns) over prior 20 sessions"),
    "vol_exp": (0, "prior-session RV / rv20 (volatility expansion)"),
    "gap": (1, "(today open - prior RTH close) / prior-20 median RTH range; decision 09:31 (open known)"),
    "on_range": (0, "overnight range / prior-20 median RTH range"),
    "open_vs_va": (1, "(open - prior VAL) / (prior VAH - prior VAL): <0 below value, >1 above; decision 09:31"),
    "va_width": (0, "prior VA width / prior RTH range (volume concentration of prior day)"),
    "prev_eff": (0, "prior-session efficiency |close-open| / sum|dC| (trend persistence)"),
    "fb5": (0, "share of prior 5 sessions with a failed break of their prior-day high/low"),
    "dow": (0, "weekday (calendar)"),
    "or_width": (30, "opening-range (09:30-10:00) width / prior-20 median RTH range"),
    "or_drive": (30, "(10:00 price - open) / OR width"),
    "relvol30": (30, "volume 09:30-10:00 / median of same window over prior 20 sessions"),
    "eff30": (30, "efficiency ratio over 09:30-10:00"),
}
HINDSIGHT = ["day_range_rel", "day_eff", "close_loc"]


def _rv(C):
    r = np.diff(np.log(C), axis=-1)
    return np.nanstd(r, axis=-1)


def compute(m, sessions=None, cut=None):
    """Features for all sessions of market m. If `cut` = (s0, tau) is given, every array is truncated as if the
    clock were at session s0, minute tau: later sessions removed, bars >= tau of s0 set to NaN (leakage test)."""
    O, H, L, C, V = (x.copy() for x in (m.O, m.H, m.L, m.C, m.V))
    S = m.S
    on_hi, on_lo = m.on_high.copy(), m.on_low.copy()
    if cut is not None:
        s0, tau = cut
        for a in (O, H, L, C, V):
            a[s0 + 1:] = np.nan
            a[s0, tau:] = np.nan
        on_hi[s0 + 1:] = np.nan; on_lo[s0 + 1:] = np.nan
    prev_ok = m.prev_ok
    rng = np.nanmax(H, 1) - np.nanmin(L, 1)
    med20 = pd.Series(rng).rolling(20, min_periods=10).median().shift(1).values
    rv = np.array([_rv(C[i][~np.isnan(C[i])]) if np.sum(~np.isnan(C[i])) > 30 else np.nan for i in range(S)])
    rv20 = pd.Series(rv).rolling(20, min_periods=10).mean().shift(1).values
    prior = lambda x: np.r_[np.nan, x[:-1]]
    f = pd.DataFrame(index=np.arange(S))
    f["rv20"] = rv20
    f["vol_exp"] = prior(rv) / (rv20 + EPS)
    pclose = prior(C[:, -1])
    f["gap"] = (O[:, 0] - pclose) / med20
    f["on_range"] = (on_hi - on_lo) / med20
    pvah, pval = m.prior(m.vp["vah"]), m.prior(m.vp["val"])
    f["open_vs_va"] = (O[:, 0] - pval) / (pvah - pval + EPS)
    f["va_width"] = (pvah - pval) / (prior(rng) + EPS)
    path = np.nansum(np.abs(np.diff(C, axis=1)), 1)
    eff = np.abs(C[:, -1] - O[:, 0]) / (path + EPS)
    f["prev_eff"] = prior(eff)
    pdh, pdl = prior(np.nanmax(H, 1)), prior(np.nanmin(L, 1))
    failed = ((np.nanmax(H, 1) > pdh) & (C[:, -1] < pdh)) | ((np.nanmin(L, 1) < pdl) & (C[:, -1] > pdl))
    failed = failed.astype(float); failed[np.isnan(pdh)] = np.nan
    f["fb5"] = pd.Series(failed).rolling(5, min_periods=5).mean().shift(1).values
    f["dow"] = [d.dayofweek for d in m.days]
    orh, orl = np.nanmax(H[:, :30], 1), np.nanmin(L[:, :30], 1)
    f["or_width"] = (orh - orl) / med20
    f["or_drive"] = (C[:, 29] - O[:, 0]) / (orh - orl + EPS)
    v30 = np.nansum(V[:, :30], 1)
    f["relvol30"] = v30 / (pd.Series(v30).rolling(20, min_periods=10).median().shift(1).values + EPS)
    p30 = np.nansum(np.abs(np.diff(C[:, :30], axis=1)), 1)
    f["eff30"] = np.abs(C[:, 29] - O[:, 0]) / (p30 + EPS)
    # prev_ok (same contract, contiguous prior session) gates every prior-session feature
    for k in ("vol_exp", "gap", "open_vs_va", "va_width", "prev_eff"):
        f.loc[~prev_ok, k] = np.nan
    # ---- hindsight descriptors: OUTCOME-SIDE ONLY
    h = pd.DataFrame(index=f.index)
    h["day_range_rel"] = rng / med20
    h["day_eff"] = eff
    h["close_loc"] = (C[:, -1] - np.nanmin(L, 1)) / (rng + EPS)
    return f, h


def prefix_invariance_test(m, n=60, seed=3):
    rng = np.random.default_rng(seed)
    full, _ = compute(m)
    ok = np.flatnonzero(m.tradeable & (m.split == "DEV"))
    bad = []
    for s0 in rng.choice(ok[30:], n, replace=False):
        for name, (tau, _) in FEATURES.items():
            cf, _ = compute(m, cut=(int(s0), tau if tau > 0 else 0))
            a, b = full.at[s0, name], cf.at[s0, name]
            if not ((np.isnan(a) and np.isnan(b)) or abs(a - b) <= 1e-9 * max(1, abs(a))):
                bad.append((int(s0), name, float(a), float(b)))
    return dict(sessions_tested=n, features=len(FEATURES), violations=len(bad), examples=bad[:5])


def main():
    m = pickle.load(open("/home/user/aurum_data/market_cme_dev.pkl", "rb"))
    f, h = compute(m)
    dev = m.tradeable & (m.split == "DEV")
    F = f[dev].copy()
    F["year"] = [m.days[i].year for i in F.index]
    out = {"sessions_dev_tradeable": int(dev.sum())}
    stats = {}
    for name, (tau, desc) in FEATURES.items():
        x = F[name]
        by_year = F.groupby("year")[name].median().round(4).to_dict()
        ac1 = float(pd.Series(f[name].values).autocorr(1))
        stats[name] = dict(decision_time=f"09:30+{tau}min", description=desc, coverage=round(float(x.notna().mean()), 4),
                           p10=round(float(x.quantile(0.1)), 4), median=round(float(x.median()), 4), p90=round(float(x.quantile(0.9)), 4),
                           median_by_year=by_year, lag1_autocorr=round(ac1, 3))
    out["features"] = stats
    num = [k for k in FEATURES if k != "dow"]
    cor = F[num].corr(method="spearman")
    out["high_correlation_pairs"] = [(a, b, round(float(cor.loc[a, b]), 3)) for i, a in enumerate(num) for b in num[i + 1:]
                                     if abs(cor.loc[a, b]) >= 0.5]
    # ex-ante features vs hindsight descriptors (association only; NOT a strategy outcome)
    Hh = h[dev]
    out["feature_vs_hindsight_spearman"] = {k: {t: round(float(F[k].corr(Hh[t], method="spearman")), 3) for t in HINDSIGHT} for k in num}
    out["prefix_invariance"] = prefix_invariance_test(m)
    f.assign(day=[str(d.date()) for d in m.days], split=m.split, tradeable=m.tradeable).to_csv(HERE / "features_dev.csv", index=False)
    json.dump(out, open(HERE / "feature_feasibility.json", "w"), indent=1, default=str)
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
