"""H-FOMC-IND frozen analysis (FOMC_SPEC.md v1.0). NOT executed on market data until owner approval (run_fomc.py).

Primary: long 1 NQ contract (frozen contract rule) from the entry stamp (previous trading day, clock time = exit
clock time) to the exit stamp (official statement time - 15 min), net of base costs, in bp. H0: mean <= 0.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
from scipy import stats

ALPHA = 0.05
N_MIN = 45                                   # fewer usable events -> INVALID (no inference)
MIN_EFFECT_SUPPORT_BP = 25.0
MEI_BP = 15.0
PUBLISHED_BP = 49.0                          # Lucca & Moench (2015) SPX pre-FOMC 24-h drift
MIN_YEARS_POS = 4                            # of 7 calendar years 2010..2016
HAC_LAG = 2
COST_PTS = {"base": 0.725, "stress": 1.30}   # NQ round turn (spread/slippage + fees), Aurum standard
STALE_MIN = 5
ET = "America/New_York"
VERDICTS = ("SUPPORTED_INDEPENDENT", "NEGATIVE", "NOT_ECONOMIC", "PUBLISHED_SIZE_EXCLUDED", "INCONCLUSIVE", "INVALID")


# ---------------------------------------------------------------- inference
def nw_se(y, lag=HAC_LAG):
    y = np.asarray(y, float)
    n = len(y)
    e = y - y.mean()
    s = e @ e / n + 2 * sum((1 - k / (lag + 1)) * (e[k:] @ e[:-k]) / n for k in range(1, lag + 1))
    return math.sqrt(max(s, 0.0) / n)


def classify(y_base, y_stress, years, cost_bp=None) -> dict:
    """Frozen verdict. y_*: per-event net bp in chronological order; years: calendar year of each event; cost_bp: per-event
    base cost in bp. v1.1: PUBLISHED_SIZE_EXCLUDED compares the upper bound of the GROSS mean (net bound + mean base
    cost) with the published GROSS 49 bp, so the verdict is calibrated to the published quantity."""
    y = np.asarray(y_base, float)
    n = len(y)
    if n < N_MIN:
        return dict(verdict="INVALID", n=n, p_primary=1.0)
    m = float(y.mean())
    se_iid = float(y.std(ddof=1) / math.sqrt(n))
    se_hac = nw_se(y)
    se = max(se_iid, se_hac)
    p_t = float(stats.t.sf(m / se_iid, n - 1)) if se_iid > 0 else (0.0 if m > 0 else 1.0)
    p_h = float(stats.t.sf(m / se_hac, n - 1)) if se_hac > 0 else (0.0 if m > 0 else 1.0)
    p = max(p_t, p_h)
    ub = m + float(stats.t.ppf(0.95, n - 1)) * se
    mc = float(np.mean(cost_bp)) if cost_bp is not None else 0.0
    ub_gross = ub + mc
    yr = pd.Series(y).groupby(np.asarray(years)).mean()
    l2o = float(np.sort(y)[:-2].mean())
    stress_m = float(np.mean(y_stress))
    crit = dict(p_lt_alpha=p < ALPHA, mean_ge_25=m >= MIN_EFFECT_SUPPORT_BP, years_pos_ge_4=int((yr > 0).sum()) >= MIN_YEARS_POS,
                leave_two_largest_out_gt0=l2o > 0, stress_mean_gt0=stress_m > 0)
    if all(crit.values()):
        v = "SUPPORTED_INDEPENDENT"
    elif m <= 0:
        v = "NEGATIVE"
    elif ub < MEI_BP:
        v = "NOT_ECONOMIC"
    elif ub_gross < PUBLISHED_BP:
        v = "PUBLISHED_SIZE_EXCLUDED"                                     # positive but the published gross size is rejected
    else:
        v = "INCONCLUSIVE"
    return dict(verdict=v, n=n, mean_bp=m, se_iid=se_iid, se_hac=se_hac, p_t=p_t, p_hac=p_h, p_primary=p,
                upper95_one_sided=ub, upper95_one_sided_gross=ub_gross, mean_cost_bp=mc, years_positive=int((yr > 0).sum()), by_year={int(k): float(v_) for k, v_ in yr.items()},
                leave_two_largest_out_mean=l2o, stress_mean=stress_m, criteria=crit,
                median_bp=float(np.median(y)), trimmed5_mean=float(stats.trim_mean(y, 0.05)),
                share_positive=float((y > 0).mean()), sign_test_p=float(stats.binomtest(int((y > 0).sum()), n, 0.5, alternative="greater").pvalue))


def block_bootstrap_ci(y, block=4, B=20000, seed=11):
    """Descriptive: moving blocks of 4 consecutive meetings (~half a year), percentile 95% CI of the mean."""
    y = np.asarray(y, float)
    n = len(y)
    rng = np.random.default_rng(seed)
    nb = int(math.ceil(n / block))
    starts = rng.integers(0, n - block + 1, (B, nb))
    idx = (starts[:, :, None] + np.arange(block)).reshape(B, -1)[:, :n]
    bm = y[idx].mean(1)
    return [float(np.quantile(bm, 0.025)), float(np.quantile(bm, 0.975))]


def holm(ps: dict) -> dict:
    k = sorted(ps, key=ps.get)
    out, run, m = {}, 0.0, len(k)
    for i, key in enumerate(k):
        run = max(run, min(1.0, (m - i) * ps[key]))
        out[key] = run
    return out


# ---------------------------------------------------------------- prices at frozen stamps
def price_at(bars_sym: pd.Series, ts: pd.Timestamp):
    """Close of the last bar starting in [ts - STALE_MIN - 1 min, ts - 1 min] (the bar ending by ts). None if none."""
    w = bars_sym[(bars_sym.index >= ts - pd.Timedelta(minutes=STALE_MIN + 1)) & (bars_sym.index <= ts - pd.Timedelta(minutes=1))]
    return None if w.empty else float(w.iloc[-1])


def event_returns(closes: pd.Series, events: pd.DataFrame) -> pd.DataFrame:
    """closes: Series indexed by (symbol, ET bar start) of minute closes. events: INCLUDED rows of fomc_events.json."""
    rows = []
    for _, e in events.iterrows():
        s = closes.loc[e.contract]
        pe = price_at(s, pd.Timestamp(e.entry_ts))
        px = price_at(s, pd.Timestamp(e.exit_ts))
        po = price_at(s, pd.Timestamp(e.intraday_open_ts))
        r = dict(statement_date=e.statement_date, year=int(e.statement_date[:4]), contract=e.contract, p_entry=pe, p_exit=px, p_open=po)
        if pe is None or px is None or pe <= 0 or px <= 0:
            rows.append(dict(r, usable=False))
            continue
        g = 1e4 * math.log(px / pe)
        r.update(usable=True, gross_bp=g, net_base_bp=g - 1e4 * COST_PTS["base"] / pe, net_stress_bp=g - 1e4 * COST_PTS["stress"] / pe)
        if po:
            gi = 1e4 * math.log(px / po)
            r.update(intraday_net_base_bp=gi - 1e4 * COST_PTS["base"] / po)
        rows.append(r)
    return pd.DataFrame(rows)


def analyse(R: pd.DataFrame, control_net_bp: np.ndarray, placebo_net_bp: np.ndarray, seed=5) -> dict:
    U = R[R.usable].sort_values("statement_date")
    prim = classify(U.net_base_bp.values, U.net_stress_bp.values, U.year.values, (U.gross_bp - U.net_base_bp).values)
    prim["block_bootstrap_ci95"] = block_bootstrap_ci(U.net_base_bp.values)
    # secondary family (Holm m = 2)
    c = np.asarray(control_net_bp, float)
    w = stats.ttest_ind(U.net_base_bp.values, c, equal_var=False, alternative="greater")
    iv = U.intraday_net_base_bp.dropna().values
    ti = stats.ttest_1samp(iv, 0.0, alternative="greater")
    sec_p = {"S1_excess_over_nonFOMC": float(w.pvalue), "S2_intraday_0930_to_exit": float(ti.pvalue)}
    sec = dict(p=sec_p, holm=holm(sec_p), excess_bp=float(U.net_base_bp.mean() - c.mean()), control_mean_bp=float(c.mean()),
               n_control=len(c), intraday_mean_bp=float(iv.mean()), n_intraday=len(iv))
    # descriptive controls
    rng = np.random.default_rng(seed)
    draws = np.array([rng.choice(c, len(U), replace=False).mean() for _ in range(10000)]) if len(c) >= len(U) else np.array([np.nan])
    desc = dict(random_nonFOMC_sets_share_ge_observed=float(np.mean(draws >= U.net_base_bp.mean())),
                placebo_NFP_CPI_mean_bp=float(np.mean(placebo_net_bp)) if len(placebo_net_bp) else None,
                placebo_n=int(len(placebo_net_bp)),
                largest_two=U.nlargest(2, "net_base_bp")[["statement_date", "net_base_bp"]].to_dict("records"))
    return dict(primary=prim, secondary=sec, descriptive=desc, usable=int(len(U)), unusable=R[~R.usable].statement_date.tolist())


def classify_batch(Yb: np.ndarray, Ys: np.ndarray, years, cost_bp=None) -> np.ndarray:
    """Vectorised twin of `classify` (verdict only) for power simulation; equivalence is tested."""
    Yb, Ys = np.atleast_2d(Yb), np.atleast_2d(Ys)
    S, n = Yb.shape
    if n < N_MIN:
        return np.full(S, "INVALID", dtype=object)
    m = Yb.mean(1)
    se_iid = Yb.std(1, ddof=1) / math.sqrt(n)
    E = Yb - m[:, None]
    g0 = (E * E).sum(1) / n
    s = g0 + 2 * sum((1 - k / (HAC_LAG + 1)) * (E[:, k:] * E[:, :-k]).sum(1) / n for k in range(1, HAC_LAG + 1))
    se_hac = np.sqrt(np.maximum(s, 0) / n)
    p = np.maximum(stats.t.sf(m / se_iid, n - 1), stats.t.sf(m / np.where(se_hac > 0, se_hac, np.inf), n - 1))
    ub = m + stats.t.ppf(0.95, n - 1) * np.maximum(se_iid, se_hac)
    ubg = ub + (float(np.mean(cost_bp)) if cost_bp is not None else 0.0)
    yrs = np.asarray(years)
    ypos = sum((Yb[:, yrs == y].mean(1) > 0).astype(int) for y in np.unique(yrs))
    l2o = np.sort(Yb, 1)[:, :-2].mean(1)
    sup = (p < ALPHA) & (m >= MIN_EFFECT_SUPPORT_BP) & (ypos >= MIN_YEARS_POS) & (l2o > 0) & (Ys.mean(1) > 0)
    return np.where(sup, "SUPPORTED_INDEPENDENT", np.where(m <= 0, "NEGATIVE", np.where(ub < MEI_BP, "NOT_ECONOMIC",
                    np.where(ubg < PUBLISHED_BP, "PUBLISHED_SIZE_EXCLUDED", "INCONCLUSIVE"))))


NINE_V10_UNVERIFIED = ("2011-01-26", "2011-04-27", "2011-06-22", "2011-08-09", "2011-09-21", "2011-11-02", "2011-12-13",
                       "2012-04-25", "2013-01-30")


def describe(y) -> dict:
    """Descriptive statistics for pre-specified sensitivity subsets (never changes the verdict)."""
    y = np.asarray(y, float)
    n = len(y)
    if n < 3:
        return dict(n=n)
    se = max(float(y.std(ddof=1) / math.sqrt(n)), nw_se(y))
    return dict(n=n, mean_bp=float(y.mean()), se=se, p_one_sided=float(stats.t.sf(y.mean() / se, n - 1)),
                upper95_one_sided=float(y.mean() + stats.t.ppf(0.95, n - 1) * se))
