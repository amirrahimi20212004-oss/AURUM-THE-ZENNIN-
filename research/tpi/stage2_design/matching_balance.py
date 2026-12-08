"""TPI Stage II design: frozen matching (STAGE_II_SPEC.md section 3) applied outcome-blind; balance, support,
representativeness, contamination and power. Reads price bars up to each event's completion and coverage metadata only.
No order-flow file, footprint, forward return or P&L. Writes matching_balance.json and matched_pairs.parquet (write-once)."""
from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp, norm

HERE = Path(__file__).resolve().parent
TPI = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(TPI / "framework"))
sys.path.insert(0, str(TPI / "stage1_5"))
import build_catalogue as B  # noqa: E402
import matching as M  # noqa: E402
import s15lib as S  # noqa: E402
import tpi_catalogue as T  # noqa: E402

OUT_J, OUT_P = HERE / "matching_balance.json", HERE / "matched_pairs.parquet"
FIXED = ["PD", "ON", "VA", "OR30"]
ALL_COV = ["X1_pre_range", "X2_approach", "X3_touches", "X4_log_u30", "X5_log_pen", "X6_log_bars", "X7_minute", "X8_year"]


def tstamp(df, col):
    return (pd.to_datetime(df.session).dt.tz_localize("America/New_York") + pd.to_timedelta(570 + df[col], unit="m")).dt.tz_convert("UTC")


def covered(df, cov):
    """>= 5 min continuous coverage before the breach and >= 5 min after the index event (one window)."""
    t0 = (tstamp(df, "breach_idx") - pd.Timedelta(seconds=300)).values
    t1 = (tstamp(df, "event_idx") + pd.Timedelta(seconds=360)).values          # event known at bar open + 60 s
    ok = np.zeros(len(df), bool)
    for _, g in cov.groupby("src"):
        st, en = g.start.values, g.end.values
        i = np.searchsorted(st, t0, side="right") - 1
        i2 = np.clip(i, 0, None)
        ok |= (i >= 0) & (t0 >= st[i2]) & (t1 <= en[i2])
    return ok


def family(name):
    for f in FIXED:
        if name.startswith(f"PLC_{f}") or name.startswith(f):
            return f
    return "VA" if name.startswith("PLC_VA") else None


def causal_clear(ctrl, ref, lo_off=30):
    """ctrl rows with no ref breach bar in [ctrl breach - 30, ctrl event bar] (same session)."""
    rb = {s: g.breach_idx.values for s, g in ref.groupby("session")}
    return np.array([not ((rb.get(s, np.array([])) >= b - lo_off) & (rb.get(s, np.array([])) <= e)).any()
                     for s, b, e in zip(ctrl.session, ctrl.breach_idx, ctrl.event_idx)])


def balance_block(real, ctrl, matched, cols):
    before, after, dist = {}, {}, {}
    w = matched.groupby("match_id").size()
    cw = ctrl.set_index("ctrl_id").loc[w.index]
    rm = matched
    for c in cols:
        before[c] = M.wstats(real[c], ctrl[c])
        after[c] = M.wstats(rm[c], cw[c], w.values)
        q = [0.1, 0.25, 0.5, 0.75, 0.9]
        dist[c] = dict(real_all=[float(x) for x in real[c].quantile(q)], real_matched=[float(x) for x in rm[c].quantile(q)],
                       ctrl_all=[float(x) for x in ctrl[c].quantile(q)],
                       ctrl_matched_weighted=[float(x) for x in np.nanquantile(np.repeat(cw[c].values.astype(float), w.values), q)],
                       ks_before=float(ks_2samp(real[c].dropna(), ctrl[c].dropna()).statistic),
                       ks_after=float(ks_2samp(rm[c].dropna(), np.repeat(cw[c].values, w.values)).statistic) if len(rm) else None)
    return before, after, dist, w


def run_match(real, ctrl, keys, cont, label, ctrl_contam_col):
    m = M.match(real, ctrl, keys, cont)
    matched = m[m.match_id.notna()]
    res = dict(label=label, real=int(len(real)), controls_eligible=int(len(ctrl)), matched=int(len(matched)),
               unmatched=int(len(real) - len(matched)), support=float(len(matched) / max(1, len(real))))
    if len(matched) < 2:
        res["note"] = "too few matches for balance statistics"
        return res, m
    cols = [c for c in ALL_COV if c in cont or c in ("X3_touches", "X8_year")]
    before, after, dist, w = balance_block(real, ctrl, matched, cols)
    res.update(smd_before={k: v["smd"] for k, v in before.items()}, smd_after={k: v["smd"] for k, v in after.items()},
               var_ratio_after={k: v["var_ratio"] for k, v in after.items()}, distributions=dist,
               controls_used=int(len(w)), control_kish_n=float(w.sum() ** 2 / (w ** 2).sum()), max_reuse=int(w.max()))
    # representativeness
    overall = res["support"]
    rep = {}
    for g in ("event_type", "level_family", "segment", "X8_year", "vol_tercile"):
        if g not in real:
            continue
        s = m.groupby(g).match_id.apply(lambda x: float(x.notna().mean()))
        n = m.groupby(g).size()
        rep[g] = {str(k): dict(n=int(n[k]), matched_share=float(v), ratio_to_overall=float(v / overall) if overall else None) for k, v in s.items()}
    res["representativeness"] = rep
    res["representativeness_fail"] = [f"{g}={k}" for g, d in rep.items() for k, v in d.items() if v["ratio_to_overall"] is not None and v["ratio_to_overall"] < 0.7]
    # contamination of matched controls
    cc = ctrl.set_index("ctrl_id").loc[matched.match_id]
    res["matched_control_contamination"] = dict(overall=float(cc[ctrl_contam_col].mean()),
                                                 by_segment={k: float(v) for k, v in cc.groupby("segment")[ctrl_contam_col].mean().items()},
                                                 by_year={int(k): float(v) for k, v in cc.groupby("X8_year")[ctrl_contam_col].mean().items()})
    res["criteria"] = dict(B1_abs_smd_lt_0_1=bool(all(abs(v) < 0.1 for v in res["smd_after"].values() if np.isfinite(v))),
                           B2_var_ratio_0_5_2=bool(all(0.5 <= v <= 2.0 for k, v in res["var_ratio_after"].items() if k not in ("X3_touches", "X8_year") and np.isfinite(v))),
                           B3_support_ge_0_8=bool(overall >= 0.8), B4_representative=bool(not res["representativeness_fail"]),
                           B5_contamination_lt_0_1=bool(res["matched_control_contamination"]["overall"] < 0.1))
    return res, m


def main():
    for p in (OUT_J, OUT_P):
        if p.exists():
            raise SystemExit(f"REFUSED: {p.name} exists (write-once)")
    E = pd.read_parquet(TPI / "framework/tpi_catalogue.parquet")
    C = pd.read_parquet(TPI / "stage1_5/s15_classes.parquet")
    E = E.merge(C[["event_id", "research_class", "episode_id", "episode_rank"]], on="event_id")
    pop = E[E.research_class.isin(["PRIMARY", "SECONDARY"])]
    prim = E[(E.research_class == "PRIMARY") & E.is_primary & E.episode_id.notna()]
    real = prim.sort_values(["episode_id", "episode_rank"]).groupby("episode_id").head(1).copy()
    real["level_family"] = real.level_type
    real["avail"] = np.where(real.level_type == "OR30", 30, 0)
    P = pd.read_parquet(TPI / "stage1_5/placebo_events.parquet")
    PP = P[P.event_type.isin(["FAILED_BREAKOUT", "FAILED_ACCEPTANCE"])].copy()
    PP = S.cluster_events(PP.assign(level_type="PLACEBO"))
    plc = PP[PP.episode_rank == 1].copy()
    plc["level_family"] = plc.level_name.map(family)
    plc["avail"] = np.where(plc.level_family == "OR30", 30, 0)
    plc["eligible"] = causal_clear(plc, pop)
    acc = E[(E.event_type == "ACCEPTANCE") & E.level_type.isin(FIXED) & E.is_primary].copy()
    acc["level_family"] = acc.level_type
    acc["avail"] = np.where(acc.level_type == "OR30", 30, 0)
    fails = E[(E.research_class == "PRIMARY")]
    rb = {s: g.event_idx.values for s, g in fails.groupby("session")}
    acc["eligible"] = [not ((rb.get(s, np.array([])) >= b - 30) & (rb.get(s, np.array([])) <= e)).any()
                       for s, b, e in zip(acc.session, acc.breach_idx, acc.event_idx)]
    fi = {s: g[["breach_idx", "event_idx"]].values for s, g in fails.groupby("session")}
    acc["contam_interval"] = [bool(s in fi and ((fi[s][:, 0] <= e) & (fi[s][:, 1] >= b)).any()) for s, b, e in zip(acc.session, acc.breach_idx, acc.event_idx)]
    # covariates from price bars (bars <= event bar; X1-X3 use bars < breach)
    nq_a, nq_b = B.load_nq()
    sess = {}
    for seg, df in (("2010-2016", nq_a), ("2017-2021", nq_b)):
        Ss = B.build_sessions(df)
        for d, s in Ss.items():
            sess[str(d.date())] = s
    for X in (real, plc, acc):
        x1, x2, x3 = [], [], []
        for r in X.itertuples():
            s = sess[r.session]
            b, L, sd, u30 = int(r.breach_idx), float(r.level), int(r.side), float(r.u30)
            x1.append(M.pre_range(s["h"], s["l"], b, u30))
            x2.append(M.approach(s["c"], b, sd, u30))
            x3.append(M.touches_post_avail(s["h"], s["l"], s["c"], L, sd, 0.5 * u30, int(r.avail), b, T.touch_episodes))
        X["X1_pre_range"], X["X2_approach"], X["X3_touches"] = x1, x2, x3
        X["X4_log_u30"] = np.log(X.u30.astype(float))
        X["X5_log_pen"] = np.log1p(X.penetration_u30.astype(float))
        X["X6_log_bars"] = np.log1p(X.bars_breach_to_event.astype(float))
        X["X7_minute"] = X.breach_idx.astype(float)
        X["X8_year"] = X.session.str[:4].astype(int)
        X["time_band"] = [M.time_band(int(b)) for b in X.breach_idx]
    for X in (real, plc, acc):
        X["vol_tercile"] = X.groupby("segment").u30.transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=False))
    real["ctrl_id"] = real.event_id
    plc["ctrl_id"] = plc.event_id
    acc["ctrl_id"] = acc.event_id
    cov, _ = B.coverage_windows()
    for X in (real, plc, acc):
        X["covered"] = covered(X, cov)
    real["exploratory"] = real.covered
    res = dict(units=dict(real_primary_episodes=int(len(real)), placebo_episodes=int(len(plc)), placebo_eligible=int(plc.eligible.sum()),
                          accepted_breaks=int(len(acc)), accepted_eligible=int(acc.eligible.sum()),
                          covered_real=int(real.covered.sum()), covered_real_sessions=int(real[real.covered].session.nunique()),
                          covered_placebo_eligible=int((plc.covered & plc.eligible).sum()),
                          covered_accepted_eligible=int((acc.covered & acc.eligible).sum())),
               missing_covariates={k: int(real[k].isna().sum()) for k in ALL_COV})
    out_pairs = []
    blocks = [("FULL_vs_PLACEBO", real, plc[plc.eligible], M.KEYS, M.CONT, "contam_interval"),
              ("FULL_vs_ACCEPTED", real, acc[acc.eligible], M.KEYS_ACC, M.CONT_ACC, "contam_interval"),
              ("COVERED_vs_PLACEBO", real[real.covered], plc[plc.eligible & plc.covered], M.KEYS, M.CONT, "contam_interval"),
              ("COVERED_vs_ACCEPTED", real[real.covered], acc[acc.eligible & acc.covered], M.KEYS_ACC, M.CONT_ACC, "contam_interval")]
    for label, r, c, keys, cont, ccol in blocks:
        b, m = run_match(r, c, keys, cont, label, ccol)
        res[label] = b
        mm = m[m.match_id.notna()][["event_id", "session", "segment", "match_id", "match_dist"]].assign(block=label)
        out_pairs.append(mm)
    # power / MDE
    rows = list(csv.DictReader(open(TPI.parent / "two_model/EXPERIMENT_REGISTRY.csv")))
    K = sum(1 for r in rows if r["status"].startswith("COMPLETED") or r["status"].startswith("CLOSED (COMPLETED"))
    a_prog = 0.05 / (K + 1)
    zb = norm.ppf(0.8)
    pw = dict(K_registry_completed_at_freeze=K, alpha_programme=a_prog)
    cr = real[real.covered]
    m_ps = cr.groupby("session").size().mean() if len(cr) else 1.0
    for icc in (0.05, 0.20):
        deff = 1 + (m_ps - 1) * icc
        nr = len(cr) / deff
        for a_name, a in (("alpha_prog", a_prog), ("alpha_0.05", 0.05)):
            z = norm.ppf(1 - a) + zb
            t1 = z / math.sqrt(nr)
            d = {"T1_mde_sd": t1}
            for blk in ("COVERED_vs_PLACEBO", "COVERED_vs_ACCEPTED"):
                bl = res[blk]
                if bl.get("matched", 0) >= 2 and "control_kish_n" in bl:
                    nm = bl["matched"] / deff
                    d[f"{blk}_mde_sd"] = z * math.sqrt(1 / nm + 1 / max(bl["control_kish_n"], 1))
                else:
                    d[f"{blk}_mde_sd"] = None
            d["T1_mde_pct_excess_at_sd"] = {str(sd): float(math.exp(t1 * sd) - 1) for sd in (0.5, 0.8, 1.2)}
            pw[f"icc{icc}_{a_name}"] = d
    # confirmatory sizing from full-population matching rates
    fp = res["FULL_vs_PLACEBO"]
    S_all = real.session.nunique()
    r_ps = fp["matched"] / S_all
    c_ps = fp.get("control_kish_n", 0) / S_all
    conf = {}
    for icc in (0.05, 0.20):
        deff = 1 + (real.groupby("session").size().mean() - 1) * icc
        for delta in (0.10, 0.15, 0.20):
            for a_name, a in (("alpha_prog", a_prog), ("alpha_0.05", 0.05)):
                z = norm.ppf(1 - a) + zb
                se = delta / z
                sessions = (deff / r_ps + 1 / max(c_ps, 1e-9)) / se ** 2
                conf[f"icc{icc}_delta{delta}_{a_name}"] = dict(sessions_needed_T2a=float(sessions),
                                                                sessions_needed_T1_only=float(deff / r_ps / se ** 2))
    pw["confirmatory"] = dict(per_session_matched_real=r_ps, per_session_control_kish=c_ps, scenarios=conf)
    res["power"] = pw
    pd.concat(out_pairs).to_parquet(OUT_P, index=False)
    OUT_J.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: v for k, v in res.items() if k not in ("FULL_vs_PLACEBO", "FULL_vs_ACCEPTED", "COVERED_vs_PLACEBO", "COVERED_vs_ACCEPTED")}, indent=1, default=str))
    for k in ("FULL_vs_PLACEBO", "FULL_vs_ACCEPTED", "COVERED_vs_PLACEBO", "COVERED_vs_ACCEPTED"):
        v = res[k]
        print(k, json.dumps({x: v.get(x) for x in ("real", "controls_eligible", "matched", "support", "smd_before", "smd_after", "var_ratio_after",
                                                    "control_kish_n", "max_reuse", "representativeness_fail", "criteria", "matched_control_contamination")}, default=str))


if __name__ == "__main__":
    main()
