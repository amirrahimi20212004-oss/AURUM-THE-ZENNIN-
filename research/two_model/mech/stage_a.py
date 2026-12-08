"""F1/F2 Stage A — MEASUREMENT AND FEASIBILITY PILOT ONLY (F1F2_FROZEN_READY_SPEC.md §9).

Computes: integrity, coverage, book reconstruction diagnostics, timestamp checks, positive controls PC1/PC2,
blinded nuisance parameters (separate ACFs; never the predictor x target cross-product), F2 event counts and
decision-time features, execution feasibility (book validity at fill times).
NEVER computes: the F1-P slope/partial correlation, F2a mean, F2b slope, cross-fitted forecasts, negative controls
on the primary statistic, or any trading P&L. It does not import f1f2_final (enforced by test_f1f2.py).
Run: PYTHONPATH=../src python stage_a.py
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

import f1f2 as F

HERE = Path(__file__).resolve().parent
DATA = Path("/home/user/aurum_data/databento/f1f2_stageA")
FORBIDDEN_OUTPUT_KEYS = ("beta", "partial_rho", "p_value_primary", "pnl", "net_per_trade", "clark_west")


def ols_resid(X, y):
    return y - X @ np.linalg.lstsq(X, y, rcond=None)[0]


def acf(x, L):
    x = x - x.mean(); d = x @ x
    return np.array([(x[l:] @ x[:-l]) / d for l in range(1, L + 1)])


def pc2_queue_imbalance(S: F.Session, max_n=20000):
    """QI right after each mid change -> direction of the NEXT mid change (event time, no latency)."""
    v = S._v
    mid = (S.bid[v] + S.ask[v]) / 2
    ch = np.flatnonzero(np.diff(mid) != 0) + 1               # states where mid just changed
    if len(ch) < 3:
        return None
    nxt = ch[1:]; cur = ch[:-1]
    dirn = np.sign(mid[nxt] - mid[nxt - 1])
    qi = (S.bsz[v][cur] - S.asz[v][cur]) / (S.bsz[v][cur] + S.asz[v][cur])
    if len(qi) > max_n:
        sel = np.linspace(0, len(qi) - 1, max_n).astype(int); qi, dirn = qi[sel], dirn[sel]
    return qi, (dirn > 0).astype(float)


def logit_cluster(xs, ys, gs):
    x = np.concatenate(xs); y = np.concatenate(ys); g = np.concatenate(gs)
    X = np.column_stack([np.ones_like(x), x]); b = np.zeros(2)
    for _ in range(25):
        p = 1 / (1 + np.exp(-X @ b)); W = p * (1 - p)
        H = X.T @ (X * W[:, None]); b = b + np.linalg.solve(H, X.T @ (y - p))
    p = 1 / (1 + np.exp(-X @ b)); H = X.T @ (X * (p * (1 - p))[:, None]); Hi = np.linalg.inv(H)
    _, gi = np.unique(g, return_inverse=True); G = gi.max() + 1
    sc = np.zeros((G, 2))
    np.add.at(sc, gi, X * (y - p)[:, None])
    V = Hi @ (sc.T @ sc) @ Hi * G / (G - 1)
    acc = float(((X @ b > 0) == (y > 0.5)).mean())
    return dict(slope=float(b[1]), t=float(b[1] / math.sqrt(V[1, 1])), G=int(G), n=int(len(y)), accuracy=acc)


DEFF_SYNTH = 4.05                                   # blinded estimator on synthetic null sessions (frozen)
POWER_F1 = {20: 0.23, 40: 0.63, 60: 0.91, 80: 0.97}  # rho_det 0.03, tau 0.75, alpha 0.05/39 (f1f2_power_sim.json)
POWER_F2B = {50: {20: .07, 40: .27, 60: .49, 80: .64}, 150: {20: .39, 40: .80, 60: .99, 80: 1.0},
             300: {20: .69, 40: 1.0, 60: 1.0, 80: 1.0}}           # quintile spread 0.5 x cost (f2_power_sim.json)
POWER_F2A = {50: {20: .10, 40: .35, 60: .64, 80: .80}, 150: {20: .07, 40: .43, 60: .77, 80: .92},
             300: {20: .10, 40: .47, 60: .73, 80: .89}}           # effect = 1 x cost


def _interp(tab, g):
    ks = sorted(tab); g = min(max(g, ks[0]), ks[-1])
    return float(np.interp(g, ks, [tab[k] for k in ks]))


def sample_size_rule(deff_hat, events_per_session):
    """Frozen rule (spec §9): smallest N in {40,60,80} with power >= 0.80 for F1-P at rho_det (scaled by
    deff_hat/DEFF_SYNTH) and for F2b-P at the measured event rate; capped at 80."""
    r = deff_hat / DEFF_SYNTH
    pf1 = {N: _interp(POWER_F1, N / r) for N in (40, 60, 80)}
    ne = min(max(events_per_session, 50), 300)
    lo = max(k for k in POWER_F2B if k <= ne); hi = min(k for k in POWER_F2B if k >= ne)
    w = 0 if hi == lo else (ne - lo) / (hi - lo)
    pf2b = {N: (1 - w) * POWER_F2B[lo][N] + w * POWER_F2B[hi][N] for N in (40, 60, 80)}
    pf2a = {N: (1 - w) * POWER_F2A[lo][N] + w * POWER_F2A[hi][N] for N in (40, 60, 80)}
    ok = [N for N in (40, 60, 80) if pf1[N] >= 0.80 and pf2b[N] >= 0.80]
    N = ok[0] if ok else 80
    return dict(deff_ratio=r, power_F1=pf1, power_F2b=pf2b, power_F2a=pf2a, recommended_total_sessions=N,
                adequate=bool(ok), events_per_session_used=ne)


def main():
    man = pd.read_csv(HERE / "STAGE_A_MANIFEST.csv")
    out = {"manifest_sha256": hashlib.sha256((HERE / "STAGE_A_MANIFEST.csv").read_bytes()).hexdigest(), "sessions": {}}
    pc1_x, pc1_y, pc1_g, pc2_x, pc2_y, pc2_g = [], [], [], [], [], []
    acf_y, acf_o, s60_by, ev_rows, feas = [], [], [], [], []
    for r in man.itertuples():
        path = DATA / f"NQ_mbp-1_{r.session}.dbn.zst"
        info = {"file": path.name}
        if not path.exists():
            info["status"] = "MISSING"; out["sessions"][r.session] = info; continue
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        try:
            rec = F.load_dbn(path)
            S = F.Session.from_records(rec, r.session, provenance="market")
        except Exception as e:  # roll / ordering / decode failures are measurement failures, reported
            info["status"] = f"REJECTED: {type(e).__name__}: {e}"; out["sessions"][r.session] = info; continue
        info.update(S.diag)
        ts = np.asarray(rec["ts_recv"]).astype(np.int64); te = np.asarray(rec["ts_event"]).astype(np.int64)
        lat = (ts - te) / 1e6
        info["recv_minus_event_ms"] = dict(p50=float(np.median(lat)), p99=float(np.percentile(lat, 99)),
                                           p999=float(np.percentile(lat, 99.9)), negative_share=float((lat < 0).mean()))
        info["first_record_utc"] = str(pd.Timestamp(int(ts.min()), tz="UTC")); info["last_record_utc"] = str(pd.Timestamp(int(ts.max()), tz="UTC"))
        info["coverage_start_s"] = float((ts.min() - S.t0) / F.NS); info["coverage_end_s"] = float((ts.max() - S.t0) / F.NS)
        tg = F.grid(S.t0)
        f = F.features(S, tg)
        g = F.targets(S, tg)                       # outcome side: used ONLY for validity flags and blinded ACF
        ok = f["valid"].values & g["ok"].values
        info["grid_points"] = int(len(tg)); info["valid_prediction_share"] = float(ok.mean())
        info["book_valid_at_entry_share"] = float(np.isfinite(g.ask_entry).mean())
        info["book_valid_at_exit_share"] = float(np.isfinite(g.bid_exit).mean())
        info["spread_ticks_at_decision"] = dict(mean=float(np.nanmean(f.spread_ticks)), share_1=float(np.nanmean(f.spread_ticks == 1)),
                                                share_ge3=float(np.nanmean(f.spread_ticks >= 3)))
        info["depth_D_median"] = float(np.nanmedian(f.D))
        # PC1 (contemporaneous, measurement validity): mid change over [t-60, t) vs OFI over the same window
        i0, ok0 = S.state_before(tg); i1, ok1 = S.state_before(tg - 60 * F.NS)
        dmid = np.where(ok0 & ok1, (S.bid[i0] + S.ask[i0] - S.bid[i1] - S.ask[i1]) / 2, np.nan)
        m1 = ok & np.isfinite(dmid)
        pc1_x.append(f.ofi60.values[m1]); pc1_y.append(dmid[m1] / f.s60.values[m1]); pc1_g.append(np.full(m1.sum(), len(pc1_g)))
        q = pc2_queue_imbalance(S)
        if q is not None:
            pc2_x.append(q[0]); pc2_y.append(q[1]); pc2_g.append(np.full(len(q[0]), len(pc2_g)))
        # blinded nuisance: B1 residual ACFs computed SEPARATELY for target and predictor (no cross-product)
        if ok.sum() > 500:
            B = F.b1_matrix(f[ok]); yv = np.clip(g.y_pts.values[ok] / f.s60.values[ok], -8, 8)
            acf_y.append(acf(ols_resid(B, yv), 60)); acf_o.append(acf(ols_resid(B, f.ofi60.values[ok]), 60))
        s60_by.append((int(r.year), float(np.nanmedian(f.s60))))
        ev = F.sweeps(S)
        info["f2_events"] = int(len(ev)); info["f2_events_valid"] = int(ev.valid.sum()) if len(ev) else 0
        if len(ev):
            e = ev[ev.valid]
            ev_rows.append(dict(session=r.session, year=int(r.year), n=len(e), RR_median=float(e.RR.median()) if len(e) else np.nan,
                                spread_tc_mean=float(e.spread_tc.mean()) if len(e) else np.nan,
                                disp_median=float(e.disp_ticks.median()) if len(e) else np.nan))
        info["status"] = "OK"
        out["sessions"][r.session] = info
        print(r.session, info["status"], info["valid_prediction_share"], info["f2_events_valid"], flush=True)
    # ---- aggregate
    ok_sessions = [k for k, v in out["sessions"].items() if v.get("status") == "OK"]
    out["sessions_ok"] = len(ok_sessions)
    if pc1_x:
        x, y, gg = np.concatenate(pc1_x), np.concatenate(pc1_y), np.concatenate(pc1_g)
        b = np.polyfit(x, y, 1); r2 = float(np.corrcoef(x, y)[0, 1] ** 2)
        per = [float(np.corrcoef(a, c)[0, 1] ** 2) for a, c in zip(pc1_x, pc1_y) if len(a) > 10]
        out["PC1"] = dict(slope=float(b[0]), R2=r2, R2_min_session=float(min(per)), R2_median_session=float(np.median(per)),
                          rule="slope>0 and pooled R2>=0.20", passed=bool(b[0] > 0 and r2 >= 0.20))
    if pc2_x:
        res = logit_cluster(pc2_x, pc2_y, pc2_g)
        res.update(rule="clustered logistic t > 5", passed=bool(res["t"] > 5))
        out["PC2"] = res
    if acf_y:
        ry, ro = np.mean(acf_y, 0), np.mean(acf_o, 0)
        deff = 1 + 2 * float(np.sum(ry * ro))
        out["blinded_nuisance"] = dict(deff_hat=deff, acf_target_lag1_6=ry[:6].round(4).tolist(), acf_ofi_lag1_6=ro[:6].round(4).tolist(),
                                       note="separate ACFs; predictor-target cross-product never computed")
    sb = pd.DataFrame(s60_by, columns=["year", "s60"])
    out["s60_median_by_year_pts"] = sb.groupby("year").s60.median().round(3).to_dict()
    out["s60_between_session_sd_log"] = float(np.log(sb.s60).std())
    E = pd.DataFrame(ev_rows)
    if len(E):
        out["f2_events_per_session"] = dict(mean=float(E.n.mean()), min=int(E.n.min()), max=int(E.n.max()),
                                            by_year=E.groupby("year").n.mean().round(1).to_dict())
        out["f2_RR_median"] = float(E.RR_median.median()); out["f2_spread_tc_mean"] = float(E.spread_tc_mean.mean())
    if "blinded_nuisance" in out and "f2_events_per_session" in out:
        out["sample_size_rule"] = sample_size_rule(out["blinded_nuisance"]["deff_hat"], out["f2_events_per_session"]["mean"])
    txt = json.dumps(out, default=str)
    assert not any(f'"{k}"' in txt for k in FORBIDDEN_OUTPUT_KEYS), "Stage A output contains a forbidden efficacy key"
    json.dump(out, open(HERE / "stage_a_measurement.json", "w"), indent=1, default=str)
    print(json.dumps({k: v for k, v in out.items() if k != "sessions"}, indent=1, default=str))


if __name__ == "__main__":
    main()
