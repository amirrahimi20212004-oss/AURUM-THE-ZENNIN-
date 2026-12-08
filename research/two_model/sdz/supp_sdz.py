"""SDZ supplementary descriptive analysis — written AFTER seeing the main results (labelled as such in the report).

(a) corrects a reporting bug in run_sdz.py: share_ret60_gt_0.5atr counted events without a 60-min window (NaN) as
    "no continuation"; here they are excluded, and the matched-random share is computed the same way;
(b) time-left confound: eventual-failure rates by rebound tercile / hour with the next-session horizon, and the
    same-session rate restricted to interactions before 12:00 ET;
(c) process durations; (d) bullish vs bearish; (e) exits, ATR regimes; (f) MFE/MAE vs matched controls.
No new definitions, no new data. Writes supp.json next to each variant's outputs.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

import make_charts as MC
import run_sdz as RS
import sdz

HERE = Path(__file__).resolve().parent


def broke_next(r):
    if r.D_5m >= 0:
        return 1.0
    if r.broke_overnight is True or str(r.broke_overnight) == "True":
        return 1.0
    nb = r.next_break5
    return 1.0 if (nb == nb and nb is not None and float(nb) >= 0) else 0.0


def rate(g, col_or_fn):
    v = g.apply(col_or_fn, axis=1) if callable(col_or_fn) else (g[col_or_fn] >= 0).astype(float)
    return RS.fmt(RS.cboot(v, g.s), True)


def main():
    m = RS.load()
    atr_min, _ = sdz.atr15_by_minute(m.O, m.H, m.L, m.C)
    for outdir in (HERE / "out", HERE / "out_loose_posthoc"):
        E = pd.read_csv(outdir / "interactions_all.csv")
        sd_ = E[E.source == "sd"]
        M = sd_[sd_.reb_class == "meaningful"].copy()
        Pb = pd.read_csv(outdir / "primary_breaks.csv")
        res = {}
        # (a) corrected continuation share, pattern vs matched random (60-min window available)
        Pp = MC.paths_after_break(m, Pb)
        Pc = MC.matched_paths(m, atr_min, Pb)
        sel = lambda P: P[~np.isnan(P[:, 59])] if len(P) else P
        pp, pc = sel(Pp), sel(Pc)
        groups = Pb[[int(k) + 1 < 390 for k in Pb.D_5m]].s.values[~np.isnan(Pp[:, 59])] if len(Pp) else []
        res["share_move_gt_0.5atr_at_60min"] = dict(
            pattern=RS.fmt(RS.cboot((pp[:, 59] > 0.5).astype(float), groups), True) if len(pp) else "n=0",
            matched_random=f"{100 * float((pc[:, 59] > 0.5).mean()):.1f}% (n={len(pc)} control paths)" if len(pc) else "n=0",
            note="corrects run_sdz.py, which counted events without a 60-min window as non-continuation")
        res["excursions_60min_atr"] = dict(
            pattern_mfe_mae=[float(np.nanmean([np.nanmax(p[:60]) for p in pp])) if len(pp) else None,
                             float(np.nanmean([-np.nanmin(p[:60]) for p in pp])) if len(pp) else None],
            matched_mfe_mae=[float(np.nanmean([np.nanmax(p[:60]) for p in pc])) if len(pc) else None,
                             float(np.nanmean([-np.nanmin(p[:60]) for p in pc])) if len(pc) else None],
            note="from 1-min closes (the main table uses highs/lows), for a like-for-like comparison")
        # (b) time-left confound
        M["break_next"] = M.apply(broke_next, axis=1)
        M["reb_t"] = pd.qcut(M.reb_max_atr.rank(method="first"), 3, labels=["low", "mid", "high"])
        # clock hour of A (9..15); bins (8,10] (10,11] (11,13] (13,15]. A first draft used edges [9, 10, ...], which
        # silently dropped the 09:30-09:59 hour; fixed before reporting.
        M["hour_b"] = pd.cut(M.hour, [8, 10, 11, 13, 15],
                             labels=["09:30-10:59", "11:00-11:59", "12:00-13:59", "14:00-15:59"], right=True)
        assert M.hour_b.notna().all()
        early = M[M.A < 150]                                                    # interaction before 12:00 ET
        res["eventual_failure_by_rebound_tercile"] = {
            str(t): dict(n=int(len(g)), same_session=rate(g, "D_5m"), by_next_close=RS.fmt(RS.cboot(g.break_next, g.s), True),
                         same_session_if_A_before_12=rate(g[g.A < 150], "D_5m") if (g.A < 150).any() else "n=0",
                         median_reb_max_atr=float(g.reb_max_atr.median()))
            for t, g in M.groupby("reb_t", observed=True)}
        res["eventual_failure_by_hour_of_A"] = {
            str(h): dict(n=int(len(g)), same_session=rate(g, "D_5m"), by_next_close=RS.fmt(RS.cboot(g.break_next, g.s), True))
            for h, g in M.groupby("hour_b", observed=True)}
        res["interactions_before_12_n"] = int(len(early))
        # (c) durations (minutes)
        q = lambda x: [float(v) for v in np.nanquantile(x, [.25, .5, .75])] if len(x) else None
        res["durations_min_iqr"] = dict(A_to_B=q((M.B - M.A).values), A_to_rebound_high=q(M.reb_duration.values),
                                        B_to_revisit=q((M.Cv - M.B)[M.Cv >= 0].values),
                                        revisit_to_break=q((M.D_5m - M.Cv)[M.D_5m >= 0].values),
                                        B_to_break=q((M.D_5m - M.B)[M.D_5m >= 0].values))
        # (d) bullish (supply-zone failure -> long) vs bearish (demand-zone failure -> short)
        T1 = pd.read_csv(outdir / "trades_T1.csv") if (outdir / "trades_T1.csv").stat().st_size > 1 else pd.DataFrame()
        res["by_direction"] = {}
        for kind, lab in (("demand", "bearish (demand zone fails)"), ("supply", "bullish (supply zone fails)")):
            g = M[M.kind == kind]; b = Pb[Pb.kind == kind]
            t = T1[T1.kind == kind] if len(T1) else T1
            res["by_direction"][lab] = dict(
                rebounds=int(len(g)), break_same_session=rate(g, "D_5m") if len(g) else "n=0",
                break_by_next_close=RS.fmt(RS.cboot(g.break_next, g.s), True) if len(g) else "n=0",
                primary_breaks=int(len(b)), ret60_atr=RS.fmt(RS.cboot(b.ret60_atr, b.s)) if len(b) else "n=0",
                ret_close_atr=RS.fmt(RS.cboot(b.ret_close_atr, b.s)) if len(b) else "n=0",
                T1_n=int(len(t)), T1_net_pts=RS.fmt(RS.cboot(t.net_pts, t.s)) if len(t) else "n=0")
        # (e) exits and ATR regimes for T1
        if len(T1):
            res["T1_exit_reasons"] = T1.reason.value_counts().to_dict()
        json.dump(res, open(outdir / "supp.json", "w"), indent=1, default=str)
        print("=====", outdir.name)
        print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
