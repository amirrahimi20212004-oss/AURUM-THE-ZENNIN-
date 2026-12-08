"""PSP/SMT Stage 0 structural audit (STAGE0_DESIGN_CORRECTIONS.md). Outcome-blind: no forward or signal-conditioned
return is computed. Returns used: same-hour (contemporaneous) hourly log returns only, for correlation, beta and the
unconditional residual scale. Writes stage0_audit.json (write-once) and the event table stage0_events.parquet (flags only).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import xi_events as X  # noqa: E402

NQ_LSE = Path("/home/user/aurum_data/raw/NQ_1m_2017_2021.parquet")
ES_LSE = Path("/home/user/aurum_data/raw/ES_SP500_1m_2017_2021.parquet")
NQ_CME = Path("/home/user/aurum_data/databento/ohlcv-1m/NQ_c0_ohlcv1m_DEV_20170402_20220101.dbn.zst")
OUT = HERE / "stage0_audit.json"
END = pd.Timestamp("2022-01-01", tz="UTC")
COST_BP = {"base": 3.0, "stress": 5.0}       # NQ+ES round trip, both legs (design §6)


def load_lse(p):
    d = pd.read_parquet(p)[["time", "open", "high", "low", "close", "volume"]]
    d["time"] = pd.to_datetime(d.time, utc=True)
    assert d.time.max() < END, f"{p.name}: data at/after 2022 present (protected)"
    return d.sort_values("time").reset_index(drop=True)


def roll_audit(nq):
    import databento as db
    c = db.DBNStore.from_file(str(NQ_CME)).to_df().reset_index()[["ts_event", "close"]]
    c = c.rename(columns={"ts_event": "time", "close": "cme"})
    c = c[c.time < END]
    m = nq[["time", "close"]].merge(c, on="time", how="inner")
    m["diff"] = m.close - m.cme
    m["ratio"] = m.close / m.cme
    m["tday"] = (m.time.dt.tz_convert(X.ET) + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize()
    daily = m.groupby("tday").agg(diff_med=("diff", "median"), diff_sd=("diff", "std"), ratio_sd=("ratio", "std"), n=("diff", "size"))
    step = daily.diff_med.diff().abs()
    rolls = daily.index[step > 2.0]
    # segments between detected steps: is the difference (additive) or the ratio (multiplicative) more constant?
    seg = np.searchsorted(rolls.values, daily.index.values, side="right")
    daily["seg"] = seg
    md = m.merge(daily[["seg"]], left_on="tday", right_index=True)
    within = md.groupby("seg").agg(diff_sd=("diff", "std"), ratio_sd_bp=("ratio", lambda r: 1e4 * r.std()), level=("cme", "mean"))
    return dict(matched_minutes=int(len(m)), lse_minutes=int(len(nq)), cme_minutes=int(len(c)),
                match_share_of_lse=float(len(m) / len(nq)),
                detected_step_days=[str(d.date()) for d in rolls], n_steps=int(len(rolls)),
                within_segment_diff_sd_median_pts=float(within.diff_sd.median()),
                within_segment_ratio_sd_median_bp=float(within.ratio_sd_bp.median()),
                segment_diff_levels=[round(float(v), 2) for v in daily.groupby("seg").diff_med.median().values],
                exact_close_equal_share=float((m["diff"].abs() < 1e-9).mean())), rolls


def es_roll_check(es, roll_days):
    es = es.copy()
    es["lr"] = np.log(es.close).diff()
    es["tday"] = (es.time.dt.tz_convert(X.ET) + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize()
    sd = es.lr.std()
    out = {}
    for d in roll_days:
        w = es[es.tday == d]
        out[str(d.date())] = dict(max_abs_1m_z=float((w.lr.abs() / sd).max()) if len(w) else None,
                                  volume_ratio_vs_prev5=float(w.volume.sum() / max(es[(es.tday < d) & (es.tday >= d - pd.Timedelta(days=8))].groupby("tday").volume.sum().mean(), 1)) if len(w) else None)
    top = es.assign(z=es.lr.abs() / sd).nlargest(15, "z")[["time", "z"]]
    return out, [dict(time=str(t), z=round(float(z), 1)) for t, z in top.values]


def sync_and_hours(nq, es):
    tn, te = set(nq.time.values), set(es.time.values)
    both = len(tn & te)
    Hq, He = X.hourly(nq), X.hourly(es)
    idx = Hq.index.union(He.index)
    nqb, esb = Hq.n_bars.reindex(idx).fillna(0), He.n_bars.reindex(idx).fillna(0)
    valid = (nqb >= X.MIN_BARS) & (esb >= X.MIN_BARS)
    hr = pd.DatetimeIndex(idx).hour
    rth = np.isin(hr, list(range(9, 16)))
    yr = pd.DatetimeIndex(idx).year
    inval = pd.DataFrame(dict(rth=rth, valid=valid.values, year=yr))
    tday = (pd.DatetimeIndex(idx) + pd.Timedelta(hours=6)).tz_localize(None).normalize()
    per_day = pd.Series(1, index=tday).groupby(level=0).sum()
    return dict(minute_sync_share_of_nq=both / len(tn), minute_sync_share_of_es=both / len(te),
                nq_minutes=len(tn), es_minutes=len(te), common_minutes=both,
                hours_total=int(len(idx)), rth_hours=int(rth.sum()),
                invalid_rate_rth=float(1 - inval[inval.rth].valid.mean()), invalid_rate_all=float(1 - valid.mean()),
                invalid_rate_rth_by_year={int(k): float(1 - v) for k, v in inval[inval.rth].groupby("year").valid.mean().items()},
                hours_per_tday_distribution={int(k): int(v) for k, v in per_day.value_counts().sort_index().items()}), Hq, He


def dst_check(Hq):
    out = {}
    for y in range(2017, 2022):
        for name, d in (("spring", pd.Timestamp(f"{y}-03-01") + pd.offsets.Week(weekday=6) * 2), ("autumn", pd.Timestamp(f"{y}-11-01") + pd.offsets.Week(weekday=6))):
            d = pd.Timestamp(d.date())
            s = Hq[(Hq.tday >= d - pd.Timedelta(days=3)) & (Hq.tday <= d + pd.Timedelta(days=3))]
            out[f"{y}-{name}-{d.date()}"] = {str(k.date()): int(v) for k, v in s.groupby("tday").size().items()}
    return out


def contemporaneous(P, S):
    """Same-hour log returns (close-to-close of consecutive valid hours); correlation; PIT beta; residual scale."""
    ok = P.prev_ok
    rN = np.where(ok, np.log(P.N_close / P.N_close.shift(1)), np.nan)
    rE = np.where(ok, np.log(P.E_close / P.E_close.shift(1)), np.nan)
    R = pd.DataFrame(dict(rN=rN, rE=rE), index=P.index)
    hr = pd.DatetimeIndex(P.index).hour
    R["rth"] = np.isin(hr, list(range(9, 16)))
    R["tday"] = P.N_tday.fillna(P.E_tday)
    Rr = R[R.rth].dropna()
    corr = dict(all_hours=float(R.dropna()[["rN", "rE"]].corr().iloc[0, 1]), rth=float(Rr[["rN", "rE"]].corr().iloc[0, 1]),
                rth_by_year={int(y): float(g[["rN", "rE"]].corr().iloc[0, 1]) for y, g in Rr.groupby(pd.DatetimeIndex(Rr.index).year)})
    # point-in-time trailing-20-session betas (both orientations), estimated from hours closing <= the hour BEFORE each hour
    days = sorted(Rr.tday.unique())
    pos = {d: i for i, d in enumerate(days)}
    Rr = Rr.assign(di=Rr.tday.map(pos))
    betas = {}
    for h in Rr.index:
        i = Rr.at[h, "di"]
        w = Rr[(Rr.di >= i - 20) & (Rr.index < h)]                       # hours closing <= close of the hour before h (C2)
        if len(w) >= 60:
            vN, vE = w.rN.var(), w.rE.var()
            cv = np.cov(w.rN, w.rE)[0, 1]
            betas[h] = (cv / vE, cv / vN)                                  # beta(N on E), beta(E on N)
    B = pd.DataFrame(betas, index=["b_NE", "b_EN"]).T
    J = Rr.join(B, how="inner")
    resid_N = J.rN - J.b_NE * J.rE                                       # contemporaneous residual (unconditional)
    resid_E = J.rE - J.b_EN * J.rN
    res = pd.concat([resid_N, resid_E])
    scale = dict(resid_sd_bp=float(1e4 * res.std()), resid_N_sd_bp=float(1e4 * resid_N.std()), resid_E_sd_bp=float(1e4 * resid_E.std()),
                 resid_excess_kurtosis=float(res.kurt()), rN_sd_bp=float(1e4 * Rr.rN.std()), rE_sd_bp=float(1e4 * Rr.rE.std()),
                 beta_NE_quantiles={q: float(B.b_NE.quantile(q)) for q in (0.05, 0.5, 0.95)},
                 beta_EN_quantiles={q: float(B.b_EN.quantile(q)) for q in (0.05, 0.5, 0.95)}, n_beta_hours=int(len(B)))
    return corr, scale, B


def events(P, S, B):
    E = S.copy()
    nxt_valid = P.valid.shift(-1, fill_value=False)
    nxt2_valid = P.valid.shift(-2, fill_value=False)
    consec2 = P.prev_ok.shift(-2, fill_value=False)                       # outcome hour t+2 immediately follows t+1
    E["primary_eligible"] = E.combined_aligned & E.rth_primary_window & nxt_valid & nxt2_valid & consec2
    E["beta_available"] = E.index.shift(1, freq="h").isin(B.index)        # beta at decision hour t+1 (estimated from hours <= t)
    E["primary_usable"] = E.primary_eligible & E.beta_available
    tday = P.N_tday.fillna(P.E_tday)
    hr = pd.DatetimeIndex(E.index).hour
    rth = np.isin(hr, list(range(9, 16)))
    valid = P.valid
    def rate(col, mask):
        return float(E.loc[mask, col].mean())
    vr = valid & rth
    counts = dict(
        valid_rth_hours=int(vr.sum()),
        psp_rth=int((E.psp & rth).sum()), psp_rate_rth=rate("psp", vr),
        doji_any_rate_rth=rate("doji_any", vr),
        smt_rth=int((E.smt & rth).sum()), smt_rate_rth=float(E.loc[vr & P.prev_ok, "smt"].mean()),
        smt_low_rth=int((E.smt_low & E.smt & rth).sum()), smt_high_rth=int((E.smt_high & E.smt & rth).sum()),
        smt_two_sided_rth=int((E.smt_two_sided & rth).sum()), outside_ambiguous_rth=int((E.outside_ambiguous & rth).sum()),
        eq_low_rate_rth=rate("eq_low_any", vr & P.prev_ok), eq_high_rate_rth=rate("eq_high_any", vr & P.prev_ok),
        combined_rth=int((E.combined & rth).sum()), combined_aligned_rth=int((E.combined_aligned & rth).sum()),
        combined_misaligned_rth=int((E.combined & ~E.combined_aligned & rth).sum()),
        primary_eligible=int(E.primary_eligible.sum()), primary_usable=int(E.primary_usable.sum()),
        primary_by_year={int(k): int(v) for k, v in E[E.primary_usable].groupby(pd.DatetimeIndex(E[E.primary_usable].index).year).size().items()},
        primary_by_hour={int(k): int(v) for k, v in E[E.primary_usable].groupby(pd.DatetimeIndex(E[E.primary_usable].index).hour).size().items()},
        primary_strong_share_ES=float((E.loc[E.primary_usable, "combined_strong"] == "E").mean()),
        psp_all_sessions=int(E.psp.sum()), combined_aligned_all_sessions=int(E.combined_aligned.sum()),
        # overlap of PSP and SMT on the same hour and on consecutive hours
        psp_and_smt_same_hour_rth=int((E.psp & E.smt & rth).sum()),
        share_psp_followed_by_smt_rth=float(E.loc[E.psp & rth & P.prev_ok.shift(-1, fill_value=False), "combined"].mean()))
    pu = E[E.primary_usable]
    ptday = tday.reindex(pu.index)
    per_day = ptday.value_counts()
    gaps = pd.Series(pu.index).diff().dt.total_seconds().div(3600)
    clustering = dict(events=int(len(pu)), event_days=int(per_day.size), mean_events_per_event_day=float(per_day.mean()),
                      events_per_day_distribution={int(k): int(v) for k, v in per_day.value_counts().sort_index().items()},
                      share_next_event_within_1h=float((gaps <= 1).mean()), share_next_event_within_2h=float((gaps <= 2).mean()),
                      share_overlapping_outcome_windows=float((gaps < 1).mean()))
    return E, counts, clustering


def power(clust, scale):
    N, m = clust["events"], max(clust["mean_events_per_event_day"], 1.0)
    adj = clust["share_next_event_within_2h"]
    sd = scale["resid_sd_bp"]
    za, zb = norm.ppf(0.95), norm.ppf(0.80)
    out = {}
    for icc in (0.0, 0.05, 0.10, 0.20):
        for rho in (0.0, 0.1, 0.2):
            deff = (1 + (m - 1) * icc) * (1 + 2 * rho * adj)
            neff = N / deff
            se = sd / math.sqrt(neff)
            out[f"icc{icc}_rho{rho}"] = dict(n_eff=round(neff, 1), se_bp=round(se, 3), mde80_bp=round((za + zb) * se, 3),
                                             power_at_base_cost=round(1 - norm.cdf(za - COST_BP["base"] / se), 3),
                                             power_at_stress_cost=round(1 - norm.cdf(za - COST_BP["stress"] / se), 3))
    key = out["icc0.1_rho0.1"]
    return dict(scenarios=out, decision_scenario="icc0.1_rho0.1", mde_decision_bp=key["mde80_bp"], break_even_bp=COST_BP["base"],
                underpowered=bool(key["mde80_bp"] > COST_BP["base"]),
                note="sd = unconditional contemporaneous beta-hedged hourly residual s.d. (all valid RTH hours); no outcome examined")


def main():
    if OUT.exists():
        raise SystemExit("REFUSED: stage0_audit.json exists (write-once)")
    nq, es = load_lse(NQ_LSE), load_lse(ES_LSE)
    res = dict(window=dict(nq_first=str(nq.time.min()), nq_last=str(nq.time.max()), es_first=str(es.time.min()), es_last=str(es.time.max())))
    res["roll_audit_nq_vs_cme"], rolls = roll_audit(nq)
    res["es_at_nq_roll_days"], res["es_top_abs_1m_moves"] = es_roll_check(es, rolls)
    res["sync"], Hq, He = sync_and_hours(nq, es)
    res["dst"] = dst_check(Hq)
    roll_hours = set(Hq.index[Hq.tday.isin(set(rolls))]) | set(He.index[He.tday.isin(set(rolls))])
    P = X.pair(Hq, He, roll_hours=roll_hours)
    S = X.signals(P)
    res["excluded_roll_hours"] = len(roll_hours)
    res["correlation"], res["scale"], B = contemporaneous(P, S)
    E, res["counts"], res["clustering"] = events(P, S, B)
    res["power"] = power(res["clustering"], res["scale"])
    flags = E[[c for c in E.columns if E[c].dtype == bool] + ["psp_strong", "smt_strong", "combined_strong"]]
    flags.astype({c: "string" for c in ("psp_strong", "smt_strong", "combined_strong")}).to_parquet(HERE / "stage0_events.parquet")
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: res[k] for k in ("window", "counts", "clustering")}, indent=1, default=str)[:4000])


if __name__ == "__main__":
    main()
