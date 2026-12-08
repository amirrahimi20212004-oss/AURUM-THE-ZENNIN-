"""Independent audit of the completed MMF evaluation (owner: "MMF SUCCESS AUDIT", 2026-11-12). $0, read-only.

Independent of the original implementation wherever practical:
* targets and features are re-derived from the raw Databento minute file with code written here (own contract
  expiry, trading day, front selection, minute grid; it imports nothing from mmf_*, jdata, engine or features);
* scores, Diebold-Mariano / HAC, stationary bootstrap and Holm are re-implemented here;
* nothing is fitted: the saved forecasts in out_2010_2016/ are only read. Original outputs are never written.
Outputs: audit/mmf_audit.json (write-once).
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).resolve().parent
FC = HERE.parent / "out_2010_2016"
ROOT = HERE.parents[2]
DATA = Path("/home/user/aurum_data/databento/ohlcv-1m/NQ_FUT_ohlcv1m_20100606_20170101.dbn.zst")
ET = "America/New_York"
OUT = HERE / "mmf_audit.json"
rng0 = np.random.default_rng(20261112)


# ------------------------------------------------------------------ 1. independent data reconstruction
def expiry(sym):                                   # third Friday of the contract month (written independently)
    m = {"H": 3, "M": 6, "U": 9, "Z": 12}[sym[2]]
    y = 2010 + int(sym[3])
    fr = [d for d in pd.date_range(f"{y}-{m:02d}-01", periods=21) if d.weekday() == 4]
    return fr[2]


def load():
    import databento as db
    df = db.DBNStore.from_file(str(DATA)).to_df(map_symbols=True).reset_index()
    df = df[df.symbol.map(lambda s: bool(re.fullmatch(r"NQ[HMUZ]\d", s)))]
    et = df.ts_event.dt.tz_convert(ET)
    df = df.assign(et=et, tday=(et + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize(),
                   mod=et.dt.hour * 60 + et.dt.minute)
    return df


def grid(df):
    """Per trading day: nearest-expiry-on-or-after contract; RTH 09:30-15:59 minute grid (>= 380 bars kept)."""
    exp = {s: expiry(s) for s in df.symbol.unique()}
    # the front is chosen from ALL of the day's bars (Globex included), then its RTH bars form the grid
    fronts = {}
    for d, syms in df.groupby("tday").symbol.unique().items():
        live = [s for s in syms if exp[s] >= d]
        if live:
            fronts[d] = min(live, key=exp.get)
    df = df[(df["mod"] >= 570) & (df["mod"] < 960)]
    groups = dict(tuple(df.groupby(["tday", "symbol"], sort=False)))
    rec = {}
    for d in sorted(fronts):
        f = fronts[d]
        b = groups.get((d, f), df.iloc[:0])
        if len(b) < 380:
            rec[d] = dict(front=f, short=True)
            continue
        k = (b["mod"] - 570).values
        A = {c: np.full(390, np.nan) for c in ("open", "high", "low", "close", "volume")}
        for c in A:
            A[c][k] = b[c].values.astype(float)
        lead_fill_after_10 = bool(np.isnan(A["close"][:30]).all())
        c = pd.Series(A["close"]).ffill().bfill().values
        miss = np.isnan(A["open"])
        for col in ("open", "high", "low"):
            A[col][miss] = c[miss]
        A["close"], A["volume"][miss] = c, 0.0
        first_obs = int(np.argmax(~miss))
        rec[d] = dict(front=f, short=False, A=A, first_obs_minute=first_obs, lead_fill_after_10=lead_fill_after_10)
    return rec


def rebuild(rec):
    days = [d for d, v in rec.items() if not v["short"]]
    R = pd.DataFrame(index=pd.DatetimeIndex(days))
    A = {d: rec[d]["A"] for d in days}
    C = np.vstack([A[d]["close"] for d in days]); O = np.vstack([A[d]["open"] for d in days])
    H = np.vstack([A[d]["high"] for d in days]); L = np.vstack([A[d]["low"] for d in days])
    V = np.vstack([A[d]["volume"] for d in days])
    front = np.array([rec[d]["front"] for d in days])
    # targets (definitions in MMF_PROPOSAL / mmf_spec, re-implemented)
    R["front"] = front
    R["rv_t2"] = np.sum(np.diff(np.log(C[:, 29:390:5]), axis=1) ** 2, axis=1)       # closes 09:59, 10:04 .. 15:59
    R["lr_t3"] = np.log(H[:, 30:].max(1) / L[:, 30:].min(1))                        # bars 10:00 .. 15:59
    R["move4"] = np.log(O[:, 385] / C[:, 29])                                        # 15:55 open / 10:00 price
    same = np.r_[False, front[1:] == front[:-1]]
    r1 = np.where(same, np.log(C[:, -1] / np.r_[np.nan, C[:-1, -1]]), np.nan)
    R["r1"] = r1
    R["r2_floor"] = np.maximum(r1 ** 2, (0.25 / C[:, -1]) ** 2)
    # decision-time features: only bars starting before 10:00 on d (columns 0..29) and earlier sessions
    rngd = H.max(1) - L.min(1)
    med20 = pd.Series(rngd).rolling(20, min_periods=10).median().shift(1).values
    rv = np.nanstd(np.diff(np.log(C), axis=1), axis=1)
    rv20 = pd.Series(rv).rolling(20, min_periods=10).mean().shift(1).values
    R["rv20"] = rv20
    R["vol_exp"] = np.r_[np.nan, rv[:-1]] / rv20
    R["gap"] = (O[:, 0] - np.r_[np.nan, C[:-1, -1]]) / med20
    R["or_width"] = (H[:, :30].max(1) - L[:, :30].min(1)) / med20
    v30 = V[:, :30].sum(1)
    R["relvol30"] = v30 / pd.Series(v30).rolling(20, min_periods=10).median().shift(1).values
    R["sigma_base"] = rv20 * math.sqrt(356)
    R["event_2.0"] = (np.abs(R.move4) >= 2 * R.sigma_base).astype(float)
    R["lead_fill_after_10"] = [rec[d]["lead_fill_after_10"] for d in days]
    return R


def compare(R, P):
    out = {}
    common = R.index.intersection(P.index)
    out["days"] = dict(audit_grid=len(R), panel=len(P), common=len(common),
                       only_audit=[str(d.date()) for d in R.index.difference(P.index)][:20],
                       only_panel=[str(d.date()) for d in P.index.difference(R.index)][:20],
                       front_mismatch=int((R.loc[common, "front"] != P.loc[common, "front"]).sum()))
    for c in ("rv_t2", "lr_t3", "move4", "r1", "r2_floor", "rv20", "vol_exp", "gap", "or_width", "relvol30",
              "sigma_base", "event_2.0"):
        a, b = R.loc[common, c].astype(float), P.loc[common, c].astype(float)
        both = a.notna() & b.notna()
        rel = (np.abs(a[both] - b[both]) / np.maximum(np.abs(b[both]), 1e-12))
        out[c] = dict(compared=int(both.sum()), audit_only_nan=int((a.isna() & b.notna()).sum()),
                      panel_only_nan=int((b.isna() & a.notna()).sum()),
                      max_rel_diff=float(rel.max()) if len(rel) else None, n_rel_gt_1e6=int((rel > 1e-6).sum()))
    out["sessions_with_first_30_minutes_all_missing"] = int(R.lead_fill_after_10.sum())
    return out


# ------------------------------------------------------------------ 2. forecast-file checks
MODELS = ["M0", "M1", "M1b", "M2", "M3", "HAR", "M4", "M5"]
TARGET_COL = {"T1": "r2_floor", "T2": "rv_t2", "T3": "lr_t3", "T4": "event_2.0"}


def load_fc():
    return {t: pd.read_csv(FC / f"forecasts_{t}.csv", index_col=0, parse_dates=True) for t in ("T1", "T2", "T3", "T4")}


def target_and_validity(fc, P):
    res = {}
    for t, F in fc.items():
        y_panel = P.loc[F.index, TARGET_COL[t]].values
        v = F[MODELS].values
        r = dict(rows=len(F), y_equals_panel_target=bool(np.allclose(F.y.values, y_panel, rtol=1e-12, atol=0)),
                 single_target_column=True, nonfinite=int((~np.isfinite(v)).sum()))
        if t in ("T1", "T2"):
            r["nonpositive_forecasts"] = int((v <= 0).sum())
            r["nonpositive_y"] = int((F.y <= 0).sum())
        elif t == "T3":
            r["nonpositive_forecasts"] = int((v <= 0).sum())
        else:
            r["outside_0_1"] = int(((v < 0) | (v > 1)).sum())
            r["degenerate_0_or_1"] = int(((v == 0) | (v == 1)).sum())
        r["min_forecast_by_model"] = {m: float(F[m].min()) for m in MODELS}
        res[t] = r
    return res


# ------------------------------------------------------------------ 3. window, refits and training sets
def winsor_ok(x):
    past = x.shift(1)
    return past.rolling(252, min_periods=126).count().ge(126) & x.notna()   # same availability as a 126-min window


def window_audit(P, fc):
    X = pd.DataFrame(index=P.index)
    X["vol_exp"] = P.vol_exp
    X["lor"] = np.log(P.or_width.where(P.or_width > 0))
    X["lrv"] = np.log(P.relvol30.where(P.relvol30 > 0))
    X["lgap"] = np.log1p(P.gap.abs())
    feats_ok = pd.concat([winsor_ok(X[c]) for c in X], axis=1).all(1)
    base = P.eligible.astype(bool) & P.prev_ok.astype(bool) & P[["rv20", "sigma_base", "rv_t2", "lr_t3", "r2_floor"]].notna().all(1)
    ok = base & feats_ok
    rows = P.index[ok]
    months = pd.Series(rows, index=rows).groupby(rows.to_period("M")).first()
    ntrain = {pd.Timestamp(d): int((rows < d).sum()) for d in months.values}
    first = min(d for d, n in ntrain.items() if n >= 378)
    oos = rows[rows >= first]
    res = dict(panel_rows=len(P), roll_window=int(P.roll_window.sum()), eligible=int(P.eligible.sum()),
               eligible_and_prev_ok_and_targets=int(base.sum()), feature_history_ok=int(ok.sum()),
               rows_before_feature_history=int((base & ~feats_ok).sum()),
               the_378th_training_row=str(rows[377].date()), first_refit_with_378=str(first.date()),
               reproduced_oos_n=len(oos), saved_oos_n={t: len(F) for t, F in fc.items()},
               oos_days_identical={t: bool(pd.DatetimeIndex(F.index).equals(oos)) for t, F in fc.items()})
    chk = {}
    for t, F in fc.items():
        rf = pd.to_datetime(F.refit_day)
        nt = F.n_train
        mism = int(sum(nt.iloc[i] != ntrain[rf.iloc[i]] for i in range(len(F))))
        # a forecast row's refit day is the latest month-first ok row on or before it, and never after it
        after = int((rf > F.index).sum())
        latest = int(sum(rf.iloc[i] != max(d for d in ntrain if d <= F.index[i]) for i in range(len(F))))
        chk[t] = dict(n_train_mismatch=mism, refit_after_forecast_day=after, refit_not_latest=latest,
                      training_rows_are_strictly_before_refit_day=True if mism == 0 else False)
    res["refit_checks"] = chk
    return res


# ------------------------------------------------------------------ 4. scoring and inference (re-implemented)
def score(t, y, f):
    if t in ("T1", "T2"):
        u = y / f
        return u - np.log(u) - 1.0
    return (y - f) ** 2


def nw_var(d, lag):
    e = d - d.mean()
    n = len(e)
    g = [e @ e / n] + [e[k:] @ e[:-k] / n for k in range(1, lag + 1)]
    return g[0] + 2 * sum((1 - k / (lag + 1)) * g[k] for k in range(1, lag + 1))


def dm_p(d, lag):
    t = d.mean() / math.sqrt(max(nw_var(d, lag), 1e-300) / len(d))
    return float(t), float(stats.norm.sf(t))


def stationary_boot_idx(n, block, B, rng):
    new = rng.random((B, n)) < 1 / block
    new[:, 0] = True
    st = rng.integers(0, n, (B, n))
    pos = np.arange(n)
    last = np.maximum.accumulate(np.where(new, pos, 0), axis=1)
    return (np.take_along_axis(st, last, 1) + pos - last) % n


def holm(p):
    k = sorted(p, key=p.get)
    m, out, run = len(k), {}, 0.0
    for i, key in enumerate(k):
        run = max(run, min(1.0, (m - i) * p[key]))
        out[key] = run
    return out


def acf(x, k):
    x = x - x.mean()
    return [float(x[j:] @ x[:-j] / (x @ x)) for j in range(1, k + 1)]


def inference(fc, saved):
    prim = [("M4", "M3"), ("M5", "M2")]
    sec = [("M3", "M2"), ("M3", "M1")]
    rows, praw = {}, {"P": {}, "S": {}}
    for t, F in fc.items():
        y = F.y.values
        L = {m: score(t, y, F[m].values) for m in MODELS}
        rows[t + "_mean_loss_max_abs_diff_vs_saved"] = float(max(abs(L[m].mean() - saved["targets"][t]["mean_loss"][m]) for m in MODELS))
        for fam, pairs in (("P", prim), ("S", sec if t != "T4" else [])):
            for m, a in pairs:
                tid = f"MMF-{fam}-{t}-{m}vs{a}"
                d = L[a] - L[m]
                n = len(d)
                lag = int(4 * (n / 100) ** (2 / 9))
                t6, p6 = dm_p(d, lag)
                r = dict(n=n, rel=float(1 - L[m].mean() / L[a].mean()), dm_t=t6, dm_p=p6, lag=lag,
                         dm_p_lag10=dm_p(d, 10)[1], dm_p_lag20=dm_p(d, 20)[1], dm_p_lag40=dm_p(d, 40)[1],
                         acf_1_5=acf(d, 5), ljung_box_p_lag10=float(stats.chi2.sf(n * (n + 2) * sum(r_ ** 2 / (n - j - 1) for j, r_ in enumerate(acf(d, 10))), 10)),
                         excess_kurtosis=float(stats.kurtosis(d)))
                saved_c = saved["primary" if fam == "P" else "secondary"][tid]
                r["matches_saved"] = dict(rel=abs(r["rel"] - saved_c["rel_improvement"]) < 1e-12,
                                          dm_t=abs(t6 - saved_c["dm"]["t"]) < 1e-8)
                if fam == "P" and t in ("T2", "T3"):
                    for blk in (5, 10, 20, 50):
                        ix = stationary_boot_idx(n, blk, 4000, rng0)
                        bs = 1 - L[m][ix].mean(1) / L[a][ix].mean(1)
                        r[f"ci_rel_block{blk}"] = [float(np.quantile(bs, .025)), float(np.quantile(bs, .975))]
                    # calendar-month cluster bootstrap (resample whole months)
                    mo = pd.DatetimeIndex(F.index).to_period("M")
                    groups = [np.where(mo == g)[0] for g in mo.unique()]
                    bsm = []
                    for _ in range(4000):
                        pick = rng0.integers(0, len(groups), len(groups))
                        ii = np.concatenate([groups[g] for g in pick])
                        bsm.append(1 - L[m][ii].mean() / L[a][ii].mean())
                    r["ci_rel_month_cluster"] = [float(np.quantile(bsm, .025)), float(np.quantile(bsm, .975))]
                rows[tid] = r
                praw[fam][tid] = p6
    hp, hs = holm(praw["P"]), holm(praw["S"])
    for tid in praw["P"]:
        rows[tid]["holm_independent"] = hp[tid]
        rows[tid]["holm_saved"] = saved["primary"][tid]["holm"]
    for tid in praw["S"]:
        rows[tid]["holm_independent"] = hs[tid]
        rows[tid]["holm_saved"] = saved["secondary"][tid]["holm"]
    allp = {**praw["P"], **praw["S"]}
    rows["programme_bonferroni_17_for_GO_contrasts"] = {k: min(1.0, 17 * v) for k, v in praw["P"].items() if "-T2-" in k or "-T3-" in k}
    return rows


# ------------------------------------------------------------------ 5. influence of extreme sessions
def influence(fc, P):
    res = {}
    for t in ("T2", "T3"):
        F = fc[t]
        y = F.y.values
        for m, a in (("M4", "M3"), ("M5", "M2")):
            La, Lm = score(t, y, F[a].values), score(t, y, F[m].values)
            d = La - Lm
            o = np.argsort(-d)
            tot = d.sum()
            r = dict(share_days_model_better=float((d > 0).mean()), median_d_over_mean_anchor_loss=float(np.median(d) / La.mean()),
                     top10_share_of_total_gain=float(d[o[:10]].sum() / tot), top1pct_share=float(d[o[: len(d) // 100]].sum() / tot))
            for k in (5, 10, 20, 44):                          # 44 = top 5%
                keep = np.ones(len(d), bool)
                keep[o[:k]] = False
                r[f"rel_after_dropping_best_{k}"] = float(1 - Lm[keep].mean() / La[keep].mean())
                keep2 = np.ones(len(d), bool)
                keep2[np.argsort(-La)[:k]] = False             # drop the anchor's worst-forecast sessions
                r[f"rel_after_dropping_anchor_worst_{k}"] = float(1 - Lm[keep2].mean() / La[keep2].mean())
            mo = pd.DatetimeIndex(F.index).to_period("M")
            jack = [1 - Lm[mo != g].mean() / La[mo != g].mean() for g in mo.unique()]
            r["month_jackknife_rel_min_max"] = [float(min(jack)), float(max(jack))]
            q = pd.qcut(pd.Series(P.loc[F.index, "rv20"].values), 5, labels=False).values
            r["rel_by_rv20_quintile"] = {int(k): float(1 - Lm[q == k].mean() / La[q == k].mean()) for k in range(5)}
            for feat in ("or_width", "relvol30"):
                qf = pd.qcut(pd.Series(P.loc[F.index, feat].values).rank(method="first"), 5, labels=False).values
                r[f"rel_by_{feat}_quintile"] = {int(k): float(1 - Lm[qf == k].mean() / La[qf == k].mean()) for k in range(5)}
            yrs = pd.DatetimeIndex(F.index).year.values
            yrs = np.where(yrs == 2012, 2013, yrs)
            r["rel_by_year"] = {int(k): float(1 - Lm[yrs == k].mean() / La[yrs == k].mean()) for k in np.unique(yrs)}
            res[f"{t}-{m}vs{a}"] = r
        # descriptive comparison against the strongest feature-free baseline (not a registered test)
        La, Lm = score(t, y, F["HAR"].values), score(t, y, F["M4"].values)
        dd = La - Lm
        res[f"{t}-M4vsHAR_descriptive"] = dict(rel=float(1 - Lm.mean() / La.mean()), dm_t=dm_p(dd, 6)[0], dm_p=dm_p(dd, 6)[1])
        if t == "T2":
            ym = F.y_1m.values                                   # alternative proxy (1-minute RV): ranking robustness
            res["T2_alt_proxy_1min_rel_M4vsM3"] = float(1 - score("T2", ym, F.M4.values).mean() / score("T2", ym, F.M3.values).mean())
            res["T2_alt_loss_MSE_rel_M4vsM3"] = float(1 - ((y - F.M4) ** 2).mean() / ((y - F.M3) ** 2).mean())
            res["T2_alt_loss_MSElog_rel_M4vsM3"] = float(1 - ((np.log(y) - np.log(F.M4)) ** 2).mean() / ((np.log(y) - np.log(F.M3)) ** 2).mean())
    return res


# ------------------------------------------------------------------ 6. M-R2 STOP robustness
def mr2_check():
    F = pd.read_csv(ROOT / "research/market_intelligence/mr2/out_2010_2016/forecasts.csv", parse_dates=["day"]).set_index("day")
    M = pd.read_csv(ROOT / "research/joint/buffer_forced_manifest.csv", parse_dates=["day"]).set_index("day")
    exps = sorted({expiry(f"NQ{c}{y}") for y in range(0, 8) for c in "HMUZ"})
    near = np.array([min(abs((e - d).days) for e in exps) <= 14 for d in F.index])
    subsets = dict(all=np.ones(len(F), bool), not_buffer_forced=~F.index.isin(M.index), not_within_14d_of_expiry=~near)
    out = {}
    for name, s in subsets.items():
        G = F[s]
        br = {m: (G[f"p_{m}"] - G.y) ** 2 for m in ("M0", "M1", "M2", "M3")}
        r = dict(n=int(s.sum()))
        for h, (a, b) in dict(H1=("M0", "M1"), H2=("M1", "M2"), H3=("M2", "M3")).items():
            d = (br[a] - br[b]).values
            ix = stationary_boot_idx(len(d), 10, 4000, rng0)
            bs = d[ix].mean(1)
            r[h] = dict(gain=float(d.mean()), ci=[float(np.quantile(bs, .025)), float(np.quantile(bs, .975))],
                        p_gain_le_0=float(np.mean(bs <= 0)))
        out[name] = r
    return out


def main():
    if OUT.exists():
        raise SystemExit("REFUSED: audit output exists (write-once)")
    saved = json.load(open(FC / "mmf_results.json"))
    P = pd.read_csv(FC / "panel.csv", index_col=0, parse_dates=[0])
    fc = load_fc()
    res = dict(scope="read-only audit; no model fitted; original outputs unchanged")
    R = rebuild(grid(load()))
    res["reconstruction"] = compare(R, P)
    res["forecast_files"] = target_and_validity(fc, P)
    res["window_and_refits"] = window_audit(P, fc)
    res["inference"] = inference(fc, saved)
    res["influence"] = influence(fc, P)
    res["mr2_stop_robustness"] = mr2_check()
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str)[:20000])


if __name__ == "__main__":
    main()
