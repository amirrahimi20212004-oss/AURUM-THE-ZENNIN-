"""Historical winner and loser investigator.

Rule: never start from the winners. Every comparison of winning trades is made against losing trades AND against all
eligible opportunities, with a permutation null that keeps the year structure; every "profitable period" is judged
against the distribution of the best (or worst) period that the strategy's own trades produce when re-timed.
All outputs here are DESCRIPTIVE or EXPLORATORY; none can reach a validated status.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import evaluate as EV
from .environment import CATALOGUE, LeakageError


def concentration(trades: pd.DataFrame) -> dict:
    x = np.sort(trades.net_pts.values)[::-1]
    tot = x.sum()
    out = dict(n=int(len(x)), total_pts=float(tot), mean=float(x.mean()), median=float(np.median(x)))
    for q in (0.01, 0.05, 0.10):
        k = max(1, int(np.ceil(q * len(x))))
        out[f"top{int(q * 100)}pct_pts"] = float(x[:k].sum())
        out[f"total_without_top{int(q * 100)}pct"] = float(tot - x[:k].sum())
        out[f"total_without_bottom{int(q * 100)}pct"] = float(tot - x[-k:].sum())
    return out


def extremes(trades: pd.DataFrame, env: pd.DataFrame, features: list[str], k: int = 15) -> dict:
    """Largest winners and losers with the environment known BEFORE each entry (features later than entry are blanked,
    not dropped, so the table shows what a trader could and could not have seen)."""
    t = trades.join(env[features], on="session_date")
    for f in features:
        late = t.entry_min < CATALOGUE[f].avail_min
        t.loc[late, f] = np.nan
    cols = ["trade_id", "session_date", "entry_ts", "direction", "net_pts", "net_R", "exit_reason"] + features
    return dict(winners=t.nlargest(k, "net_pts")[cols].to_dict("records"), losers=t.nsmallest(k, "net_pts")[cols].to_dict("records"))


def periods(trades: pd.DataFrame, eligible: pd.Index, window: int = 60, B: int = 1000, seed: int = 3,
            mean_block: float = 5.0) -> dict:
    """Rolling `window`-session net P&L. Sustained profitable / unprofitable periods are those beyond the 97.5% / 2.5%
    quantile of the best / worst window under re-timed (block-bootstrapped) sessions: a scan statistic, so testing every
    window is accounted for."""
    s, n = EV.panel(trades, eligible)
    roll = pd.Series(s).rolling(window).sum().values
    rng = np.random.default_rng(seed)
    idx = EV.stationary_bootstrap_idx(len(s), mean_block, rng, B)
    cs = np.cumsum(s[idx], axis=1)
    w = cs[:, window - 1:] - np.c_[np.zeros(B), cs[:, :-window]]
    hi, lo = np.quantile(w.max(1), .975), np.quantile(w.min(1), .025)

    def runs(mask):
        out, i = [], 0
        while i < len(mask):
            if mask[i]:
                j = i
                while j + 1 < len(mask) and mask[j + 1]:
                    j += 1
                a, b = max(0, i - window + 1), j
                out.append(dict(start=str(eligible[a]), end=str(eligible[b]), peak_window_pts=float(np.nanmax(np.abs(roll[i:j + 1]))),
                                trades=int(n[a:b + 1].sum()), net_pts=float(s[a:b + 1].sum())))
                i = j + 1
            else:
                i += 1
        return out
    return dict(window=window, null_best_window_q975=float(hi), null_worst_window_q025=float(lo),
                observed_best=float(np.nanmax(roll)), observed_worst=float(np.nanmin(roll)),
                profitable_periods=runs(np.nan_to_num(roll, nan=-np.inf) > hi),
                losing_periods=runs(np.nan_to_num(roll, nan=np.inf) < lo))


def drift_attribution(trades: pd.DataFrame) -> dict:
    """gross = d * dP over the trade window. mean(gross) = mean(d) * mean(dP)  [directional bias x market drift]
    + cov(d, dP)  [timing]. Needs exit prices (EX1 has them; LSE A/B rows do not)."""
    t = trades.dropna(subset=["exit_px", "entry_px"])
    if t.empty:
        return dict(available=False)
    dP = (t.exit_px - t.entry_px).values                      # market move over the trade's own window
    d = t.direction.values.astype(float)
    g = d * dP
    return dict(available=True, n=int(len(t)), long_share=float((d > 0).mean()), mean_gross_dir=float(g.mean()),
                drift_component=float(d.mean() * dP.mean()), timing_component=float(np.mean((d - d.mean()) * (dP - dP.mean()))),
                same_window_long_only_mean=float(dP.mean()))


def contrast(trades: pd.DataFrame, env: pd.DataFrame, features: list[str], eligible: pd.Index, B: int = 1000,
             seed: int = 5) -> pd.DataFrame:
    """For each pre-entry feature: winners vs losers (standardised difference, permutation p with labels shuffled
    within year), and winners vs ALL eligible opportunities. Holm and BH over features. Exploratory only."""
    for f in features:
        if f not in CATALOGUE or (trades.entry_min < CATALOGUE[f].avail_min).any():
            raise LeakageError(f"{f} not known before every entry")
    t = trades.join(env[features], on="session_date")
    win = (t.net_pts > 0).values
    yr = pd.DatetimeIndex(t.session_date).year.values
    rng = np.random.default_rng(seed)
    perms = []
    for _ in range(B):
        w = win.copy()
        for y in np.unique(yr):
            ix = np.flatnonzero(yr == y)
            w[ix] = rng.permutation(w[ix])
        perms.append(w)
    perms = np.array(perms)
    E = env.loc[env.index.intersection(eligible), features]
    rows, p = [], {}
    for f in features:
        x = pd.to_numeric(t[f], errors="coerce").astype(float).values
        ok = np.isfinite(x)
        sd = np.nanstd(x)
        if ok.sum() < 20 or sd == 0:
            continue
        smd = lambda w: (np.nanmean(x[w & ok]) - np.nanmean(x[~w & ok])) / sd
        obs = smd(win)
        null = np.array([smd(w) for w in perms])
        pv = float((np.sum(np.abs(null) >= abs(obs)) + 1) / (B + 1))
        allx = pd.to_numeric(E[f], errors="coerce").astype(float)
        rows.append(dict(feature=f, winners_mean=float(np.nanmean(x[win & ok])), losers_mean=float(np.nanmean(x[~win & ok])),
                         all_eligible_mean=float(allx.mean()), smd_win_vs_loss=float(obs), p_perm=pv,
                         smd_win_vs_all=float((np.nanmean(x[win & ok]) - allx.mean()) / sd)))
        p[f] = pv
    out = pd.DataFrame(rows)
    if len(out):
        h, b = EV.holm(p), EV.bh(p)
        out["p_holm"] = out.feature.map(h)
        out["q_bh"] = out.feature.map(b)
    return out


def recurrence(cond: pd.Series, gap_tol: int = 0) -> dict:
    """Does the environment recur? Frequency and number of distinct episodes per year."""
    c = cond.sort_index()
    ep = EV.episodes(c.values.astype(bool), gap_tol)
    yrs = pd.DatetimeIndex(c.index).year
    return {int(y): dict(frequency=float(c.values[yrs == y].mean()), episodes=int(len(np.unique(ep[(yrs == y) & (ep >= 0)]))))
            for y in np.unique(yrs)}


def tercile_rule(env: pd.DataFrame, feature: str, train_dates, which: str) -> tuple[float, float, pd.Series]:
    """Thresholds fitted on training sessions only; returns (lo, hi, condition over all sessions)."""
    x = pd.to_numeric(env[feature], errors="coerce")
    tr = x.loc[x.index.isin(train_dates)].dropna()
    lo, hi = float(tr.quantile(1 / 3)), float(tr.quantile(2 / 3))
    cond = {"low": x <= lo, "high": x >= hi, "mid": (x > lo) & (x < hi)}[which]
    return lo, hi, cond.fillna(False)
