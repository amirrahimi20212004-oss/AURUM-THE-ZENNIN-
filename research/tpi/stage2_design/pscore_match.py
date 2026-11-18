"""Stage II design Amendment A1: propensity-score matching feasibility (outcome-blind). Reuses the covariates computed
by matching_balance.py logic (recomputed here). Writes pscore_match.json (write-once)."""
from __future__ import annotations
import json, math, sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy.optimize import minimize
from scipy.stats import norm
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import matching as M  # noqa: E402
import units as MB  # noqa: E402

OUT = HERE / "pscore_match.json"
FAM, BANDS = ["PD", "ON", "VA", "OR30"], ["A_0930_1059", "B_1100_1359", "C_1400_1559"]


def design(X, acc):
    cont = ["X1_pre_range", "X2_approach", "X4_log_u30", "X7_minute", "X8_year"] + ([] if acc else ["X5_log_pen", "X6_log_bars"])
    D = X[cont].astype(float).copy()
    D["X7sq"] = D.X7_minute ** 2
    for k in range(4):
        D[f"t{k}"] = (X.X3_touches == k).astype(float)
    for f in FAM[1:]:
        D[f"f_{f}"] = (X.level_family == f).astype(float)
    for b in BANDS[1:]:
        D[f"b_{b}"] = (X.time_band == b).astype(float)
    D["side"] = (X.side == 1).astype(float)
    if not acc:
        D["fa"] = (X.event_type == "FAILED_ACCEPTANCE").astype(float)
    return D


def fit_logit(D, y, lam=1.0):
    mu, sd = D.mean(), D.std(ddof=0).replace(0, 1)
    Z = ((D - mu) / sd).values
    Z = np.c_[np.ones(len(Z)), Z]
    def nll(w):
        s = Z @ w
        return np.sum(np.logaddexp(0, s) - y * s) + 0.5 * lam * np.sum(w[1:] ** 2)
    def grad(w):
        p = 1 / (1 + np.exp(-(Z @ w)))
        g = Z.T @ (p - y)
        g[1:] += lam * w[1:]
        return g
    w = minimize(nll, np.zeros(Z.shape[1]), jac=grad, method="L-BFGS-B").x
    return lambda Dn: np.c_[np.ones(len(Dn)), ((Dn - mu) / sd).values] @ w


def ps_match(real, ctrl, keys, model_by_seg, acc):
    real, ctrl = real.copy(), ctrl.copy()
    for X in (real, ctrl):
        X["lps"] = np.nan
        for seg, f in model_by_seg.items():
            m = X.segment == seg
            if m.any():
                X.loc[m, "lps"] = f(design(X[m], acc))
    out = real.copy()
    out["match_id"] = None
    for seg in real.segment.unique():
        pool = pd.concat([real[real.segment == seg].lps, ctrl[ctrl.segment == seg].lps])
        cal = 0.2 * pool.std(ddof=1)
        cg = {k: g.sort_values("ctrl_id") for k, g in ctrl[ctrl.segment == seg].groupby(keys)}
        for k, g in real[real.segment == seg].groupby(keys):
            if k not in cg:
                continue
            G = cg[k]
            v, ids = G.lps.values, G.ctrl_id.values
            for idx, x in g.lps.items():
                d = np.abs(v - x)
                if d.min() <= cal:
                    out.at[idx, "match_id"] = ids[int(np.argmin(d))]
    return out


def evaluate(real, ctrl, m, acc, label):
    mt = m[m.match_id.notna()]
    res = dict(label=label, real=int(len(real)), controls=int(len(ctrl)), matched=int(len(mt)), support=float(len(mt) / max(1, len(real))))
    if len(mt) < 2:
        return res
    w = mt.groupby("match_id").size()
    cw = ctrl.set_index("ctrl_id").loc[w.index]
    cols = ["X1_pre_range", "X2_approach", "X3_touches", "X4_log_u30", "X7_minute", "X8_year"] + ([] if acc else ["X5_log_pen", "X6_log_bars"])
    sb, sa, vr = {}, {}, {}
    for c in cols:
        sb[c] = M.wstats(real[c], ctrl[c])["smd"]
        s = M.wstats(mt[c], cw[c], w.values)
        sa[c], vr[c] = s["smd"], s["var_ratio"]
    for f in FAM:
        sb[f"fam_{f}"] = M.wstats((real.level_family == f).astype(float), (ctrl.level_family == f).astype(float))["smd"]
        sa[f"fam_{f}"] = M.wstats((mt.level_family == f).astype(float), (cw.level_family == f).astype(float), w.values)["smd"]
    for b in BANDS:
        sb[f"band_{b}"] = M.wstats((real.time_band == b).astype(float), (ctrl.time_band == b).astype(float))["smd"]
        sa[f"band_{b}"] = M.wstats((mt.time_band == b).astype(float), (cw.time_band == b).astype(float), w.values)["smd"]
    rep = {}
    for g in ("event_type", "level_family", "segment", "X8_year", "vol_tercile"):
        s = m.groupby(g).match_id.apply(lambda x: float(x.notna().mean()))
        rep[g] = {str(k): float(v / res["support"]) for k, v in s.items()}
    cc = ctrl.set_index("ctrl_id").loc[mt.match_id]
    res.update(smd_before=sb, smd_after=sa, var_ratio_after=vr, control_kish_n=float(w.sum() ** 2 / (w ** 2).sum()), max_reuse=int(w.max()),
               representativeness_ratio=rep, representativeness_fail=[f"{g}={k}" for g, d in rep.items() for k, v in d.items() if v < 0.7],
               matched_control_contamination=dict(overall=float(cc.contam_interval.mean()),
                                                  by_segment={k: float(v) for k, v in cc.groupby("segment").contam_interval.mean().items()},
                                                  by_year={int(k): float(v) for k, v in cc.groupby("X8_year").contam_interval.mean().items()}),
               unmatched_by_event_type={k: int(v) for k, v in m[m.match_id.isna()].event_type.value_counts().items()},
               unmatched_by_vol_tercile={str(k): int(v) for k, v in m[m.match_id.isna()].vol_tercile.value_counts().items()})
    res["criteria"] = dict(B1=bool(all(abs(v) < 0.1 for v in sa.values() if np.isfinite(v))),
                           B2=bool(all(0.5 <= v <= 2 for k, v in vr.items() if k not in ("X3_touches", "X8_year") and np.isfinite(v))),
                           B3=bool(res["support"] >= 0.8), B4=bool(not res["representativeness_fail"]),
                           B5=bool(res["matched_control_contamination"]["overall"] < 0.1))
    return res


def main():
    if OUT.exists():
        raise SystemExit("REFUSED: exists (write-once)")
    real, plc, acc = MB.build_units()
    u = json.loads((HERE / "matching_balance.json").read_text())["units"]
    assert (len(real), len(plc), int(plc.eligible.sum()), len(acc), int(acc.eligible.sum()), int(real.covered.sum())) == \
        (u["real_primary_episodes"], u["placebo_episodes"], u["placebo_eligible"], u["accepted_breaks"], u["accepted_eligible"], u["covered_real"])
    res = {}
    for name, ctrl_all, keys, is_acc in (("PLACEBO", plc[plc.eligible], ["segment", "side", "event_type"], False),
                                          ("ACCEPTED", acc[acc.eligible], ["segment", "side"], True)):
        models = {}
        for seg in real.segment.unique():
            r, c = real[real.segment == seg], ctrl_all[ctrl_all.segment == seg]
            D = pd.concat([design(r, is_acc), design(c, is_acc)])
            y = np.r_[np.ones(len(r)), np.zeros(len(c))]
            models[seg] = fit_logit(D, y)
        m = ps_match(real, ctrl_all, keys, models, is_acc)
        res[f"FULL_vs_{name}"] = evaluate(real, ctrl_all, m, is_acc, f"FULL_vs_{name}")
        rc, cc = real[real.covered], ctrl_all[ctrl_all.covered]
        mc = ps_match(rc, cc, keys, models, is_acc)
        res[f"COVERED_vs_{name}"] = evaluate(rc, cc, mc, is_acc, f"COVERED_vs_{name}")
    # confirmatory sizing under A1 (placebo arm)
    fp = res["FULL_vs_PLACEBO"]
    S_all = real.session.nunique()
    r_ps, c_ps = fp["matched"] / S_all, fp.get("control_kish_n", 0) / S_all
    K = 72
    conf = {}
    for icc in (0.05, 0.20):
        deff = 1 + (real.groupby("session").size().mean() - 1) * icc
        for delta in (0.10, 0.15, 0.20):
            for a_name, a in (("alpha_prog", 0.05 / (K + 1)), ("alpha_0.05", 0.05)):
                se = delta / (norm.ppf(1 - a) + norm.ppf(0.8))
                conf[f"icc{icc}_delta{delta}_{a_name}"] = dict(sessions_T2a=float((deff / r_ps + 1 / max(c_ps, 1e-9)) / se ** 2),
                                                                sessions_T1=float(deff / r_ps / se ** 2))
    res["confirmatory_sizing_A1"] = dict(per_session_matched_real=r_ps, per_session_control_kish=c_ps, scenarios=conf)
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str)[:12000])


if __name__ == "__main__":
    main()
