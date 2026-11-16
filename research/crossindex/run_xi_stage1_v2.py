"""H-XI-1 Stage 1 runner v2 (sole change vs v1: S5 timestamp parse with utc=True; XI_STAGE1_DEFECT_2026-11-16.md). Single frozen run (XI_STAGE1_SPEC.md v1.0). Refuses without APPROVAL_XI_STAGE1.json, a matching
FREEZE_RECORD_XI.json, or if results exist (write-once). Reproduces the Stage 0 event set exactly before computing any
outcome. Implementation choices for spec ambiguities are fixed in STAGE1_RUNNER_NOTES.md (committed before the run).
"""
from __future__ import annotations

import hashlib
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
import stage0_audit as A  # noqa: E402
import xi_events as X  # noqa: E402

OUT = HERE / "xi_stage1_results.json"
B_BOOT, SEED = 20000, 20261116
COST = {"base": 3.0, "stress": 5.0}
ALPHA = 0.05
EXPECTED_PRIMARY = 239                     # Stage 0 primary event count (must be reproduced before any outcome)


def gates():
    if not (HERE / "APPROVAL_XI_STAGE1.json").exists():
        sys.exit("REFUSED: no APPROVAL_XI_STAGE1.json")
    frz = json.loads((HERE / "FREEZE_RECORD_XI.json").read_text())
    for rel, h in frz["files"].items():
        if hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != h:
            sys.exit(f"REFUSED: {rel} differs from the freeze record")
    for p, h in frz["data_files"].items():
        if hashlib.sha256(Path(p).read_bytes()).hexdigest() != h:
            sys.exit(f"REFUSED: data file {p} differs")
    if OUT.exists():
        sys.exit("REFUSED: results exist (write-once)")


def exclusion_days():
    """Identical to stage0_supplement.py (frozen): expiry weeks (prior Friday .. expiry Friday) + NQ step days."""
    def third_friday(y, m):
        d = pd.Timestamp(y, m, 1)
        return d + pd.Timedelta(days=(4 - d.weekday()) % 7 + 14)
    days = set()
    for y in range(2017, 2022):
        for mth in (3, 6, 9, 12):
            f = third_friday(y, mth)
            for k in range(-7, 1):
                days.add(pd.Timestamp((f + pd.Timedelta(days=k)).date()))
    steps = set(pd.to_datetime(json.loads((HERE / "stage0_audit.json").read_text())["roll_audit_nq_vs_cme"]["detected_step_days"]))
    return days | steps


# ---------------------------------------------------------------- inference
def day_boot(y, days, rng, B=B_BOOT):
    """Session-block bootstrap of the mean: resample event-days with replacement."""
    df = pd.DataFrame(dict(y=y, d=days))
    g = df.groupby("d").y.agg(["sum", "count"])
    s, c = g["sum"].values, g["count"].values
    idx = rng.integers(0, len(g), (B, len(g)))
    return s[idx].sum(1) / c[idx].sum(1)


def infer(y, days, rng):
    y = np.asarray(y, float)
    n = len(y)
    m = float(y.mean())
    bm = day_boot(y, days, rng)
    p_boot = float(np.mean((bm - m) >= m))                       # centred one-sided bootstrap p (H1: mean > 0)
    df = pd.DataFrame(dict(y=y, d=days))
    G = df.d.nunique()
    e = df.y - m
    se_cl = math.sqrt((e.groupby(df.d).sum() ** 2).sum()) / n     # day-clustered SE
    se_iid = float(y.std(ddof=1) / math.sqrt(n))
    p_cl = float(stats.t.sf(m / se_cl, G - 1)) if se_cl > 0 else 1.0
    return dict(n=n, days=int(G), mean_bp=m, se_cluster_bp=se_cl, se_iid_bp=se_iid,
                design_effect=float((se_cl / se_iid) ** 2) if se_iid > 0 else None,
                n_eff=float(n / (se_cl / se_iid) ** 2) if se_iid > 0 and se_cl > 0 else None,
                p_bootstrap=p_boot, p_cluster_t=p_cl, p=max(p_boot, p_cl),
                ci95_bootstrap=[float(np.quantile(bm, 0.025)), float(np.quantile(bm, 0.975))],
                upper95_one_sided=float(np.quantile(bm, 0.95)),
                net_base_bp=m - COST["base"], net_stress_bp=m - COST["stress"])


def holm(ps):
    k = sorted(ps, key=ps.get)
    out, run = {}, 0.0
    for i, key in enumerate(k):
        run = max(run, min(1.0, (len(k) - i) * ps[key]))
        out[key] = run
    return out


# ---------------------------------------------------------------- outcomes
def returns(P):
    ok = P.prev_ok
    rN = pd.Series(np.where(ok, np.log(P.N_close / P.N_close.shift(1)), np.nan), index=P.index)
    rE = pd.Series(np.where(ok, np.log(P.E_close / P.E_close.shift(1)), np.nan), index=P.index)
    return rN, rE


def rel(strong, h_out, h_beta, rN, rE, B):
    """1e4 * (r_S - beta * r_W) at outcome hour h_out, beta estimated at decision hour h_beta (hours < h_beta)."""
    bNE, bEN = B.b_NE.get(h_beta, np.nan), B.b_EN.get(h_beta, np.nan)
    if strong == "N":
        return 1e4 * (rN.get(h_out, np.nan) - bNE * rE.get(h_out, np.nan))
    return 1e4 * (rE.get(h_out, np.nan) - bEN * rN.get(h_out, np.nan))


def main():
    gates()
    rng = np.random.default_rng(SEED)
    nq, es = A.load_lse(A.NQ_LSE), A.load_lse(A.ES_LSE)
    Hq, He = X.hourly(nq), X.hourly(es)
    excl = exclusion_days()
    roll_hours = set(Hq.index[Hq.tday.isin(excl)]) | set(He.index[He.tday.isin(excl)])
    P = X.pair(Hq, He, roll_hours=roll_hours)
    S = X.signals(P)
    corr, scale, B = A.contemporaneous(P, S)
    E, counts, clust = A.events(P, S, B)
    prim = E[E.primary_usable]
    if EXPECTED_PRIMARY is not None and len(prim) != EXPECTED_PRIMARY:
        sys.exit(f"STOPPED: primary event set ({len(prim)}) differs from Stage 0 ({EXPECTED_PRIMARY})")
    rN, rE = returns(P)
    H = pd.Timedelta(hours=1)
    tday = P.N_tday.fillna(P.E_tday)
    res = dict(integrity=dict(primary_events_match_stage0=True, excluded_days=len(excl), excluded_hours=len(roll_hours)))

    # ---------------- primary
    rows = []
    for t, e in prim.iterrows():
        smt_side = "low" if S.at[t + H, "smt_low"] and not S.at[t + H, "smt_high"] else ("high" if S.at[t + H, "smt_high"] and not S.at[t + H, "smt_low"] else "two_sided")
        r = rel(e.combined_strong, t + 2 * H, t + H, rN, rE, B)
        rows.append(dict(t=str(t), day=str(tday[t].date()), year=t.year, hour=t.hour, strong=e.combined_strong, smt_side=smt_side,
                         beta=float(B.b_NE[t + H] if e.combined_strong == "N" else B.b_EN[t + H]), R_rel_bp=r))
    PR = pd.DataFrame(rows)
    if PR.R_rel_bp.isna().any():
        sys.exit("STOPPED: missing primary outcome")
    pi = infer(PR.R_rel_bp.values, PR.day.values, rng)
    yr = PR.groupby("year").R_rel_bp.mean()
    l2o = float(np.sort(PR.R_rel_bp.values)[:-2].mean())

    # misaligned combined (descriptive check): outcome with PSP-strong and with SMT-strong; criterion uses the larger
    mis = E[E.combined & ~E.combined_aligned & E.rth_primary_window & P.valid.shift(-2, fill_value=False) & P.prev_ok.shift(-2, fill_value=False)]
    mis = mis[mis.index.shift(1, freq="h").isin(B.index)]
    mis_psp = [rel(e.psp_strong, t + 2 * H, t + H, rN, rE, B) for t, e in mis.iterrows()]
    mis_smt = [rel(S.at[t + H, "smt_strong"], t + 2 * H, t + H, rN, rE, B) for t, e in mis.iterrows()]
    mis_max = max(np.nanmean(mis_psp), np.nanmean(mis_smt)) if len(mis) else -np.inf

    crit = dict(p_lt_alpha=pi["p"] < ALPHA, years_pos_ge_3=int((yr > 0).sum()) >= 3, leave_two_largest_out_gt0=l2o > 0,
                misaligned_not_larger=bool(mis_max <= pi["mean_bp"]))
    if len(PR) < 150:
        verdict = "INVALID"
    elif all(crit.values()):
        verdict = "ECONOMIC_ABOVE_COST" if pi["mean_bp"] >= COST["stress"] else "SUPPORTED_STATISTICAL"
    elif pi["mean_bp"] <= 0:
        verdict = "NEGATIVE"
    elif pi["upper95_one_sided"] < COST["base"]:
        verdict = "COST_EXCLUDED"
    else:
        verdict = "INCONCLUSIVE"
    res["primary"] = dict(inference=pi, by_year={int(k): float(v) for k, v in yr.items()}, years_positive=int((yr > 0).sum()),
                          leave_two_largest_out_mean_bp=l2o, criteria=crit, verdict=verdict,
                          misaligned=dict(n=int(len(mis)), mean_psp_strong_bp=float(np.nanmean(mis_psp)) if len(mis) else None,
                                          mean_smt_strong_bp=float(np.nanmean(mis_smt)) if len(mis) else None),
                          by_hour={int(k): dict(n=int(len(g)), mean=float(g.mean())) for k, g in PR.groupby("hour").R_rel_bp},
                          by_strong={k: dict(n=int(len(g)), mean=float(g.mean())) for k, g in PR.groupby("strong").R_rel_bp},
                          by_side={k: dict(n=int(len(g)), mean=float(g.mean())) for k, g in PR.groupby("smt_side").R_rel_bp},
                          median_bp=float(PR.R_rel_bp.median()), share_positive=float((PR.R_rel_bp > 0).mean()),
                          largest_two=PR.nlargest(2, "R_rel_bp")[["t", "R_rel_bp"]].to_dict("records"),
                          smallest_two=PR.nsmallest(2, "R_rel_bp")[["t", "R_rel_bp"]].to_dict("records"))

    # ---------------- secondary family (Holm m = 5)
    hr = pd.DatetimeIndex(S.index).hour
    def one_hour(flag, strong_col, hours):
        sel = S[flag & np.isin(hr, hours) & P.valid & P.prev_ok.shift(-1, fill_value=False)]
        ys, ds = [], []
        for t, e in sel.iterrows():
            if t not in B.index:
                continue
            v = rel(e[strong_col], t + H, t, rN, rE, B)
            if np.isfinite(v):
                ys.append(v); ds.append(tday[t])
        return np.array(ys), np.array(ds)
    sec = {}
    y1, d1 = one_hour(S.psp, "psp_strong", list(range(9, 15)))
    sec["S1_psp_alone_1h"] = infer(y1, d1, rng)
    y2, d2 = one_hour(S.smt, "smt_strong", list(range(9, 15)))
    sec["S2_smt_alone_1h"] = infer(y2, d2, rng)
    y3, d3 = [], []
    for t, e in prim.iterrows():
        acc, h = 0.0, t + 2 * H
        n_h = 0
        while h.hour <= 15 and n_h < 4 and P.valid.get(h, False) and P.prev_ok.get(h, False) and tday.get(h) == tday[t]:
            acc += rel(e.combined_strong, h, t + H, rN, rE, B)
            h += H
            n_h += 1
        y3.append(acc); d3.append(tday[t])
    sec["S3_combined_4h"] = infer(np.array(y3), np.array(d3), rng)
    abs_rows = PR[PR.smt_side != "two_sided"]
    y4 = []
    for _, r in abs_rows.iterrows():
        t = pd.Timestamp(r.t)
        rs = (rN if r.strong == "N" else rE).get(t + 2 * H)
        y4.append(1e4 * rs * (1 if r.smt_side == "low" else -1))
    sec["S4_combined_absolute_direction"] = infer(np.array(y4), abs_rows.day.values, rng)
    # S5: primary minus magnitude-matched control (no PSP at t; |hedged hour-t relative return| in the same decile)
    elig = S[P.valid & P.prev_ok.shift(-1, fill_value=False) & P.prev_ok.shift(-2, fill_value=False) & np.isin(hr, list(range(9, 14)))
             & S.index.shift(1, freq="h").isin(B.index)]
    mag, strong_c = {}, {}
    for t in elig.index:
        b = B.b_NE.get(t + H, np.nan)
        x = rN.get(t, np.nan) - b * rE.get(t, np.nan)
        if np.isfinite(x):
            mag[t] = abs(x)
            strong_c[t] = "N" if x > 0 else "E"
    M = pd.Series(mag)
    dec = pd.qcut(M.rank(method="first"), 10, labels=False)
    ev_dec = dec.reindex(pd.to_datetime(PR.t, utc=True).dt.tz_convert(X.ET)).values   # v2 fix: mixed DST offsets
    ctrl_pool = M.index[~S.psp.reindex(M.index).fillna(False).values]
    ctrl = pd.DataFrame(dict(dec=dec.reindex(ctrl_pool).values), index=ctrl_pool)
    ctrl["y"] = [rel(strong_c[t], t + 2 * H, t + H, rN, rE, B) for t in ctrl.index]
    ctrl = ctrl.dropna()
    w = pd.Series(ev_dec).value_counts(normalize=True)
    ctrl_mean = float(sum(w.get(k, 0) * ctrl[ctrl.dec == k].y.mean() for k in w.index))
    bm_p = day_boot(PR.R_rel_bp.values, PR.day.values, rng)
    cd = ctrl.assign(d=[tday[t] for t in ctrl.index])
    # bootstrap of the decile-weighted control mean by resampling control days
    gdays = cd.d.unique()
    cb = []
    for _ in range(2000):
        pick = rng.choice(gdays, len(gdays))
        cc = cd.set_index("d").loc[pick].reset_index()
        cb.append(sum(w.get(k, 0) * cc[cc.dec == k].y.mean() for k in w.index))
    cb = np.array(cb)
    diff = pi["mean_bp"] - ctrl_mean
    dist = bm_p[:2000] - cb
    sec["S5_primary_minus_magnitude_matched_control"] = dict(diff_bp=diff, control_mean_bp=ctrl_mean, n_control=int(len(ctrl)),
                                                             ci95=[float(np.quantile(dist, 0.025)), float(np.quantile(dist, 0.975))],
                                                             p=float(np.mean((dist - diff) >= diff)))
    ps = {k: v["p"] for k, v in sec.items()}
    hh = holm(ps)
    for k in sec:
        sec[k]["holm_p"] = hh[k]
    res["secondary"] = sec

    # ---------------- descriptive controls
    desc = {}
    rand = []
    for _ in range(5000):
        pick = rng.choice(len(ctrl), len(PR), replace=False)
        rand.append(ctrl.y.values[pick].mean())
    rand = np.array(rand)
    desc["matched_frequency_random_hours"] = dict(mean_bp=float(rand.mean()), p95=float(np.quantile(rand, 0.95)),
                                                  share_ge_primary=float(np.mean(rand >= pi["mean_bp"])))
    # time-shifted ES placebo: ES hourly candles from the same clock hour one trading day earlier
    tds = sorted(He.tday.unique())
    prevmap = {tds[i]: tds[i - 1] for i in range(1, len(tds))}
    shift_idx = {}
    by_day = {d: g for d, g in He.groupby("tday")}
    for d in tds[1:]:
        g = by_day[prevmap[d]]
        nd = d - prevmap[d]
        shift_idx.update({h + nd: h for h in g.index})
    He_shift = He.loc[list(shift_idx.values())].copy()
    He_shift.index = pd.DatetimeIndex(list(shift_idx.keys()))
    He_shift["tday"] = (He_shift.index + pd.Timedelta(hours=6)).tz_localize(None).normalize()
    He_shift = He_shift[~He_shift.index.duplicated()].sort_index()
    Ps = X.pair(Hq, He_shift, roll_hours=roll_hours)
    Ss = X.signals(Ps)
    plc = Ss[Ss.combined_aligned & Ss.rth_primary_window & P.valid.reindex(Ss.index).fillna(False).shift(-2, fill_value=False)]
    yp = [rel(e.combined_strong, t + 2 * H, t + H, rN, rE, B) for t, e in plc.iterrows() if (t + H) in B.index]
    yp = np.array([v for v in yp if np.isfinite(v)])
    desc["time_shifted_es_placebo"] = dict(n=int(len(yp)), mean_bp=float(yp.mean()) if len(yp) else None)
    desc["role_reversal_mean_bp"] = -pi["mean_bp"]
    # NQ-only previous-hour sweep control (regardless of ES): NQ breaks prev low -> ES "strong"; breaks prev high -> NQ "strong"
    sw = P[P.prev_ok & np.isin(hr, list(range(10, 15))) & (P.N_brk_low != P.N_brk_high) & P.valid.shift(-1, fill_value=False) & P.prev_ok.shift(-1, fill_value=False)]
    ysw = [rel("E" if r.N_brk_low else "N", t + H, t, rN, rE, B) for t, r in sw.iterrows() if t in B.index]
    ysw = np.array([v for v in ysw if np.isfinite(v)])
    desc["nq_only_previous_hour_sweep"] = dict(n=int(len(ysw)), mean_bp=float(ysw.mean()))
    res["descriptive_controls"] = desc
    res["costs_bp"] = COST
    res["power_context"] = dict(stage0_mde80_bp=2.33, break_even_base_bp=3.0)
    res["per_event"] = PR.to_dict("records")
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print(verdict)


if __name__ == "__main__":
    main()
