"""MMF evaluation (frozen: MMF_PROPOSAL.md v1.0 §3 + MMF_AMENDMENT_1.md §D-§F).

Losses: T1 QLIKE on the floored r^2 proxy, T2 QLIKE on RV, T3 squared error of log range, T4 Brier.
Inference: Diebold-Mariano with Newey-West HAC (automatic lag; lag 10 sensitivity), one-sided; stationary block
bootstrap (mean block 10 sessions, B = 10,000) for the mean loss difference and the relative improvement.
Multiplicity: Holm through research/joint/ledger_joint.adjust (registered tests only, complete families only).
Decision: frozen GO rule (Amendment 1 §D-§F): GO to the utility experiment only if T2 or T3 meets every requirement on
at least one of its two primary contrasts.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import minimize

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0] / "joint"))
import ledger_joint as LJ  # noqa: E402

B, BLOCK, SEED = 10_000, 10, 2013
MODELS = ["M0", "M1", "M1b", "M2", "M3", "HAR", "M4", "M5"]
PRIMARY = [("M4", "M3"), ("M5", "M2")]
SECONDARY = [("M3", "M2"), ("M3", "M1")]
MIN_REL = 0.05
MZ_RANGE, CAL_RANGE, MIN_BSS, MIN_YEARS = (0.8, 1.2), (0.7, 1.3), 0.01, 3


def qlike(y, f):
    return y / f - np.log(y / f) - 1


def loss(t, y, f):
    if t in ("T1", "T2"):
        return qlike(y, f)
    return (y - f) ** 2


def hac_lag(n):
    return int(4 * (n / 100) ** (2 / 9))


def dm(d, lag=None):
    d = np.asarray(d, float)
    n = len(d)
    lag = hac_lag(n) if lag is None else lag
    e = d - d.mean()
    s = e @ e / n + 2 * sum((1 - k / (lag + 1)) * (e[:-k] @ e[k:]) / n for k in range(1, lag + 1))
    t = d.mean() / math.sqrt(max(s, 1e-300) / n)
    return dict(t=float(t), p_one_sided=float(1 - stats.norm.cdf(t)), lag=lag)


def sb_idx(n, rng, b=B, block=BLOCK):
    new = rng.random((b, n)) < 1 / block
    new[:, 0] = True
    starts = rng.integers(0, n, (b, n))
    pos = np.arange(n)
    last = np.maximum.accumulate(np.where(new, pos, 0), axis=1)
    return (np.take_along_axis(starts, last, axis=1) + pos - last) % n


def n_eff(x, max_lag=20):
    x = np.asarray(x, float) - np.mean(x)
    v = x @ x
    if v == 0:
        return float(len(x))
    s = sum((1 - k / (max_lag + 1)) * (x[:-k] @ x[k:]) / v for k in range(1, min(max_lag, len(x) - 1) + 1))
    return float(len(x) / max(1 + 2 * s, 1e-9))


def contrast(La, Lm, years, seed):
    """La: anchor losses, Lm: model losses (aligned). d = La - Lm (> 0: model better)."""
    d = La - Lm
    rng = np.random.default_rng(seed)
    out = dict(n=int(len(d)), mean_d=float(d.mean()), rel_improvement=float(1 - Lm.mean() / La.mean()),
               dm=dm(d), dm_lag10=dm(d, 10), n_eff=n_eff(d))
    chunk = []
    for k in range(0, B, 1000):
        ix = sb_idx(len(d), rng, min(1000, B - k))
        chunk.append(np.c_[d[ix].mean(1), 1 - Lm[ix].mean(1) / La[ix].mean(1)])
    bs = np.vstack(chunk)
    out.update(ci_mean_d=[float(np.quantile(bs[:, 0], q)) for q in (.025, .975)],
               ci_rel=[float(np.quantile(bs[:, 1], q)) for q in (.025, .975)],
               p_boot_one_sided=float(np.mean(bs[:, 0] <= 0)))
    yr = pd.Series(d, index=years).groupby(level=0).mean()
    out["by_year_mean_d"] = {int(k): float(v) for k, v in yr.items()}
    out["years_positive"] = int((yr > 0).sum())
    out["years_counted"] = int(len(yr))
    return out


def mz(t, y, f):
    x, z = (np.log(f), np.log(y)) if t in ("T1", "T2") else (f, y)
    ok = np.isfinite(x) & np.isfinite(z)
    b1, b0 = np.polyfit(x[ok], z[ok], 1)
    r2 = float(np.corrcoef(x[ok], z[ok])[0, 1] ** 2)
    return dict(slope=float(b1), intercept=float(b0), r2=r2)


def prob_scores(y, p, bins=10):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    brier = float(np.mean((p - y) ** 2))
    logs = float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))
    q = pd.qcut(pd.Series(p).rank(method="first"), bins, labels=False)
    tab = pd.DataFrame(dict(p=p, y=y, b=q.values)).groupby("b").agg(p=("p", "mean"), y=("y", "mean"), n=("y", "size"))
    ece = float(np.sum(tab.n * np.abs(tab.p - tab.y)) / len(p))
    ybar = y.mean()
    rel = float(np.sum(tab.n * (tab.p - tab.y) ** 2) / len(p))
    res = float(np.sum(tab.n * (tab.y - ybar) ** 2) / len(p))
    lg = np.log(p / (1 - p))
    X = np.c_[np.ones(len(lg)), lg]
    w = minimize(lambda w: np.sum(np.logaddexp(0, X @ w) - y * (X @ w)), np.array([0.0, 1.0]), method="BFGS").x
    return dict(brier=brier, log_score=logs, ece=ece, reliability=rel, resolution=res, uncertainty=float(ybar * (1 - ybar)),
                cal_intercept=float(w[0]), cal_slope=float(w[1]),
                reliability_table=tab.reset_index().to_dict("records"))


def year_labels(index):
    y = pd.DatetimeIndex(index).year.values.copy()
    y[y == 2012] = 2013                                              # 2012-Q4 counted with 2013 (Amendment 1 §E)
    return y


def evaluate(fc: dict[str, pd.DataFrame]) -> dict:
    out = dict(targets={}, primary={}, secondary={})
    pvals = {}
    for t, df in fc.items():
        if df.empty:
            continue
        cols = MODELS
        need = df[cols + ["y"]].replace([np.inf, -np.inf], np.nan)
        ok = need.notna().all(1)
        if t in ("T1", "T2"):
            ok &= (df[cols + ["y"]] > 0).all(1)
        D = df[ok]
        years = year_labels(D.index)
        y = D.y.values
        L = {m: loss(t, y, D[m].values) for m in cols}
        info = dict(n_rows=int(len(df)), n_scored=int(len(D)), first=str(D.index.min().date()), last=str(D.index.max().date()),
                    mean_loss={m: float(L[m].mean()) for m in cols})
        if t == "T4":
            info["prob_scores"] = {m: prob_scores(y, D[m].values) for m in cols}
            for thr in (1.5, 2.5):
                sfx = f"@{thr}"
                if f"y{sfx}" in D:
                    info[f"threshold_{thr}_brier"] = {m: float(np.mean((D[m + sfx] - D["y" + sfx]) ** 2)) for m in cols}
        else:
            info["mz"] = {m: mz(t, y, D[m].values) for m in cols}
            if "M3_d0401" in D:
                info["M3_d0401_mean_loss"] = float(loss(t, y, D.M3_d0401.values).mean())
            if t == "T2" and "y_1m" in D:
                info["mz_vs_1min_rv"] = {m: mz(t, D.y_1m.values, D[m].values) for m in cols}
            if "d_hat" in D:
                info["d_hat_by_refit"] = {str(k.date()): float(v) for k, v in D.groupby("refit_day").d_hat.first().items()}
        out["targets"][t] = info
        for i, (m, a) in enumerate(PRIMARY):
            tid = f"MMF-P-{t}-{m}vs{a}"
            c = contrast(L[a], L[m], years, SEED + i)
            out["primary"][tid] = c
            pvals[tid] = c["dm"]["p_one_sided"]
        if t != "T4":
            for i, (m, a) in enumerate(SECONDARY):
                tid = f"MMF-S-{t}-{m}vs{a}"
                c = contrast(L[a], L[m], years, SEED + 10 + i)
                out["secondary"][tid] = c
                pvals[tid] = c["dm"]["p_one_sided"]
    holm = LJ.adjust(pvals)
    for grp in ("primary", "secondary"):
        for tid, c in out[grp].items():
            c["holm"] = holm[tid]
    out["decision"] = decide(out)
    return out


def decide(out):
    checks = {}
    for tid, c in out["primary"].items():
        t, m = tid.split("-")[2], tid.split("-")[3].split("vs")[0]
        info = out["targets"][t]
        if t == "T4":
            ps = info["prob_scores"][m]
            ok = dict(holm=c["holm"] < 0.05, min_improvement=c["rel_improvement"] >= MIN_BSS,
                      calibration=CAL_RANGE[0] <= ps["cal_slope"] <= CAL_RANGE[1])
        else:
            sl = info["mz"][m]["slope"]
            ok = dict(holm=c["holm"] < 0.05, min_improvement=c["rel_improvement"] >= MIN_REL,
                      mz_slope=MZ_RANGE[0] <= sl <= MZ_RANGE[1], years=c["years_positive"] >= MIN_YEARS)
        checks[tid] = dict(ok, all=all(ok.values()))
    meets = {t: any(v["all"] for k, v in checks.items() if k.split("-")[2] == t) for t in ("T1", "T2", "T3", "T4")}
    go = meets["T2"] or meets["T3"]
    h23 = {k: bool(c["holm"] < 0.05 and c["mean_d"] > 0) for k, c in out["secondary"].items()}
    return dict(checks=checks, target_meets=meets, verdict="GO_TO_UTILITY_EXPERIMENT" if go else "STOP",
                h23_replication=h23,
                note=("T1 and T4 results are reported but cannot drive a GO (Amendment 1 §F). Separate familywise "
                      "corrections per family do not control the probability of any false discovery across the joint "
                      "MMF + M-R2 programme."))
