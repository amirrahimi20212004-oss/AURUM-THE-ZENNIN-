"""E-ECON-0 — zero-cost exploratory economic-necessity screen (E_ECON_0_PREREG.md). Run ONCE after the freeze.

Data: ONLY the 20 Stage A sessions (manifest SHA 2ab461fb...a2a2), already held, DEV 2017-2021. Refuses any other
path, any session dated after 2021-12-31, or a manifest mismatch. Predictor, features, baseline, target: frozen F1
(OFI60 / B1 / 60-s vol-scaled winsorised mid change). Trading: Amendment 2 forward-only + causal execution.
Run: AURUM_ANALYSIS=e_econ_0 python econ0.py   (requires ECON0_UNLOCK.json)
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

import f1f2 as F
import f1f2_amend2 as A2
import f1f2_final as FF

HERE = Path(__file__).resolve().parent
DATA = Path("/home/user/aurum_data/databento/f1f2_stageA")
MANIFEST_SHA = "2ab461fb9e2fdded0a12270068df8b55acb5d9803005a483eff539016802a2a2"
RHO_BE_STRESS, RHO_BE_BASE, RHO_MP = 0.104, 0.057, 0.153
B_BOOT, SEED = 10_000, 11
STRESS = dict(lat=1_000_000_000, extra_ticks=1.0, fee=5.50 / 20)


def guard_manifest():
    mf = HERE / "STAGE_A_MANIFEST.csv"
    if hashlib.sha256(mf.read_bytes()).hexdigest() != MANIFEST_SHA:
        raise PermissionError("manifest mismatch")
    man = pd.read_csv(mf)
    if (pd.to_datetime(man.session) > "2021-12-31").any() or len(man) != 20:
        raise PermissionError("protected or unexpected session in manifest")
    return man


def session_path(date: str) -> Path:
    import re
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(date)):
        raise PermissionError(f"invalid session date {date!r}")
    if pd.Timestamp(date) > pd.Timestamp("2021-12-31"):
        raise PermissionError(f"protected date {date}")
    p = (DATA / f"NQ_mbp-1_{date}.dbn.zst").resolve()
    if p.parent != DATA.resolve():
        raise PermissionError("path outside the Stage A directory")
    return p


def build(S: F.Session):
    tg = F.grid(S.t0)
    f = F.features(S, tg)
    g = F.targets(S, tg)
    X = np.column_stack([F.b1_matrix(f), f["ofi60"].values])
    y = np.clip(g["y_pts"].values / f["s60"].values, -8, 8)
    valid = f["valid"].values & g["ok"].values & np.isfinite(X).all(1) & np.isfinite(y)
    cost_hat = f["half_spread"].values + f["hs30"].values + FF.FEE
    return dict(t=tg, f=f, g=g, X=X, y=y, valid=valid, cost_hat=cost_hat, s60=f["s60"].values)


def partial_rho(Xb, x, y):
    ro = x - Xb @ FF._ols(Xb, x); ry = y - Xb @ FF._ols(Xb, y)
    return float(np.corrcoef(ro, ry)[0, 1])


def analyse(sessions, provenance, boot=B_BOOT):
    """sessions: list of (date, year, Session, built) sorted by date."""
    FF._check(provenance)
    Xb = np.vstack([b["X"][b["valid"], :-1] for _, _, _, b in sessions])
    x = np.concatenate([b["X"][b["valid"], -1] for _, _, _, b in sessions])
    y = np.concatenate([b["y"][b["valid"]] for _, _, _, b in sessions])
    gid = np.concatenate([np.full(b["valid"].sum(), i) for i, (_, _, _, b) in enumerate(sessions)])
    res = {"n_obs": int(len(y)), "sessions": len(sessions)}
    cs = FF.clustered_slope(y, Xb, x, gid, provenance)
    res["clustered_slope"] = cs
    G = len(sessions)
    # CR1-based one-sided bounds for rho (delta method via t-scaling of rho)
    se_rho = abs(cs["partial_rho"] / cs["t"]) if cs["t"] != 0 else float("nan")
    tq = stats.t.ppf(0.95, G - 1)
    res["rho"] = cs["partial_rho"]
    res["rho_cr1_one_sided_95"] = [cs["partial_rho"] - tq * se_rho, cs["partial_rho"] + tq * se_rho]
    # session-cluster bootstrap of the partial correlation
    rng = np.random.default_rng(SEED)
    per = [(b["X"][b["valid"], :-1], b["X"][b["valid"], -1], b["y"][b["valid"]]) for _, _, _, b in sessions]
    bs = []
    for _ in range(boot):
        idx = rng.integers(0, G, G)
        bs.append(partial_rho(np.vstack([per[i][0] for i in idx]), np.concatenate([per[i][1] for i in idx]),
                              np.concatenate([per[i][2] for i in idx])))
    bs = np.array(bs)
    res["rho_boot_5_95"] = [float(np.quantile(bs, 0.05)), float(np.quantile(bs, 0.95))]
    res["rho_boot_2.5_97.5"] = [float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975))]
    # by year (descriptive, no inference)
    yrs = sorted({yr for _, yr, _, _ in sessions})
    res["rho_by_year"] = {}
    for yr in yrs:
        sub = [p for p, (_, yy, _, _) in zip(per, sessions) if yy == yr]
        res["rho_by_year"][str(yr)] = partial_rho(np.vstack([s[0] for s in sub]), np.concatenate([s[1] for s in sub]),
                                                  np.concatenate([s[2] for s in sub]))
    # ---- forward-only causal trading (Amendment 2 primary) : base and stress, kappa 0 (frozen rule) and kappa 2
    fwd_in = [dict(X=b["X"], y=np.where(b["valid"], b["y"], np.nan), s60=b["s60"]) for _, _, _, b in sessions]
    mu = A2.forward_forecasts(fwd_in, provenance)
    trades = {}
    for name, kw in (("base", {}), ("stress", STRESS)):
        for kappa in (0.0, 2.0):
            rows = []
            for i, ((d, yr, S, b), m) in enumerate(zip(sessions, mu)):
                if not np.isfinite(m).any():
                    continue
                mm = m.copy()
                if kappa > 0:      # abstention: shrink the OFI coefficient toward 0 by kappa clustered SEs (training only)
                    tr_X = np.vstack([sessions[j][3]["X"][sessions[j][3]["valid"]] for j in range(i)])
                    tr_y = np.concatenate([sessions[j][3]["y"][sessions[j][3]["valid"]] for j in range(i)])
                    tr_g = np.concatenate([np.full(sessions[j][3]["valid"].sum(), j) for j in range(i)])
                    c2 = FF.clustered_slope(tr_y, tr_X[:, :-1], tr_X[:, -1], tr_g, provenance)
                    bsh = np.sign(c2["beta"]) * max(abs(c2["beta"]) - kappa * c2["se"], 0.0)
                    mm = m - (c2["beta"] - bsh) * b["X"][:, -1] * b["s60"]
                lat = kw.get("lat", F.L_NS)
                tr = A2.execute_causal(S, b["t"], mm, b["cost_hat"], provenance, lat=lat,
                                       extra_ticks=kw.get("extra_ticks", 0.0), fee=kw.get("fee", FF.FEE))
                rows += [dict(session=d, year=yr, **x) for x in tr]
                rows.append(dict(session=d, year=yr, marker=True))
            T = pd.DataFrame(rows)
            trades[f"{name}_kappa{kappa}"] = T
    res["trading_forward_only"] = {k: summarize_trades(T) for k, T in trades.items()}
    # ---- frozen cross-fitted sensitivity (reported only)
    fold = dict(zip(range(G), FF.fold_of_sessions([d for d, _, _, _ in sessions])))
    Xall = np.vstack([b["X"] for _, _, _, b in sessions]); yall = np.concatenate([np.where(b["valid"], b["y"], np.nan) for _, _, _, b in sessions])
    gall = np.concatenate([np.full(len(b["y"]), i) for i, (_, _, _, b) in enumerate(sessions)])
    ok = np.isfinite(yall) & np.isfinite(Xall).all(1)
    pred = np.full(len(yall), np.nan)
    pred[ok] = FF.crossfit(yall[ok], Xall[ok], gall[ok], fold, provenance)
    rows = []
    off = 0
    for i, (d, yr, S, b) in enumerate(sessions):
        n = len(b["y"]); p = pred[off:off + n] * b["s60"]; off += n
        g = b["g"]
        tr = FF.execute(b["t"], np.where(b["valid"], p, np.nan), b["cost_hat"], g.ask_entry.values, g.bid_entry.values,
                        g.bid_exit.values, g.ask_exit.values, b["t"] + 2 * F.L_NS + F.H_S * F.NS, provenance)
        rows += [dict(session=d, year=yr, **x) for x in tr]; rows.append(dict(session=d, year=yr, marker=True))
    res["trading_crossfit_sensitivity_base"] = summarize_trades(pd.DataFrame(rows))
    return res, trades


def summarize_trades(T: pd.DataFrame):
    sess = T.session.unique().tolist()
    tt = T[T.get("marker").isna()] if "marker" in T else T
    if len(tt) == 0:
        return dict(sessions_traded=len(sess), trades=0)
    per_s = tt.groupby("session").net.agg(["sum", "count"]).reindex(sess, fill_value=0)
    rng = np.random.default_rng(SEED)
    bs = []
    for _ in range(B_BOOT):
        idx = rng.integers(0, len(sess), len(sess))
        sm, ct = per_s["sum"].values[idx].sum(), per_s["count"].values[idx].sum()
        bs.append(sm / ct if ct else np.nan)
    bs = np.array(bs)
    return dict(sessions_traded=len(sess), trades=int(len(tt)), trades_per_session=float(len(tt) / len(sess)),
                net_per_trade=float(tt.net.mean()), net_per_trade_ci95=[float(np.nanquantile(bs, .025)), float(np.nanquantile(bs, .975))],
                net_per_session=float(per_s["sum"].mean()), hit_rate=float((tt.net > 0).mean()),
                by_year={str(k): dict(trades=int(v.net.count()), net_per_trade=float(v.net.mean())) for k, v in tt.groupby("year")},
                exits_delayed_by_gap=int(tt.get("exit_delayed", pd.Series(dtype=bool)).fillna(False).sum()))


def decide(res):
    lo, hi = res["rho_boot_5_95"]
    hi = max(hi, res["rho_cr1_one_sided_95"][1])          # conservative: the larger upper bound
    lo = min(lo, res["rho_cr1_one_sided_95"][0])
    fwd = res["trading_forward_only"]["base_kappa0.0"]
    if hi < RHO_BE_STRESS:
        return "STOP", f"one-sided 95% upper bound of rho {hi:.4f} < stress break-even {RHO_BE_STRESS}"
    if res["rho"] >= RHO_BE_STRESS and lo >= RHO_BE_BASE and fwd.get("net_per_trade", -1) > 0:
        return "CONTINUE", "rho >= stress break-even, lower bound >= base break-even, forward-only base net > 0"
    return "INCONCLUSIVE", f"upper bound {hi:.4f} >= {RHO_BE_STRESS} but CONTINUE criteria not met"


def main():
    if os.environ.get("AURUM_ANALYSIS") != "e_econ_0":
        raise SystemExit("set AURUM_ANALYSIS=e_econ_0")
    man = guard_manifest()
    sessions = []
    for r in man.sort_values("session").itertuples():
        S = F.Session.from_records(F.load_dbn(session_path(r.session)), r.session, provenance="market")
        sessions.append((r.session, int(r.year), S, build(S)))
        print("loaded", r.session, flush=True)
    res, trades = analyse(sessions, "market")
    res["decision"], res["decision_reason"] = decide(res)
    for k, T in trades.items():
        T.to_csv(HERE / f"econ0_trades_{k}.csv", index=False)
    json.dump(res, open(HERE / "econ0_results.json", "w"), indent=1, default=float)
    print(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
