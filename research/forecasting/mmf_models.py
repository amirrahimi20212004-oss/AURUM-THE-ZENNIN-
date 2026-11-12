"""MMF models (frozen: MMF_PROPOSAL.md v1.0 §2 + MMF_AMENDMENT_1.md §C). Walk-forward, point in time.

Input: the per-session panel from mmf_data.panel (index = trading day). Output: one row per evaluated session with
every model's forecast for T1 (variance of the close-to-close return), T2 (10:00-16:00 RV), T3 (log range, log
scale) and T4 (event probability).

Point-in-time rules:
* M0 / M1 / M1b / M2 are filters of the target's own past values (sessions strictly before the forecast session).
* M3 (H23), HAR, M4, M5 and every logistic map are refit at the first eligible session of each calendar month on
  training rows whose target interval ENDED before the refit time (mmf_spec.training_mask); parameters are then fixed
  until the next refit. Anchor forecasts on training rows are one-step predictions made with the refit's parameters
  from data before each row.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mmf_spec as MS  # noqa: E402

LAMBDA = 0.94
MIN_TRAIN, WIN_HIST, WIN_MIN = 378, 252, 126
H23_P, H23_K = 5, 1000
FEATS = ["vol_exp", "lor_width", "lrelvol30", "lgap"]
FEATS_T1 = ["vol_exp"]
VARIANCE_TARGETS = {"T1": "r2_floor", "T2": "rv_t2"}
SERIES = {"T1": "rvA", "T2": "rv_t2", "T3": "lr_t3"}          # the series M3/HAR model (T1: the 18:00->16:00 RV)


# ---------------------------------------------------------------- helpers
def frac_weights(d, k=H23_K):
    w = np.empty(k)
    w[0] = 1.0
    for j in range(1, k):
        w[j] = w[j - 1] * (j - 1 - d) / j
    return w


def gph_d(y, power=0.5):
    y = np.asarray(y) - np.mean(y)
    n = len(y)
    m = int(n ** power)
    f = np.fft.rfft(y)
    I = (np.abs(f[1:m + 1]) ** 2) / (2 * np.pi * n)
    lam = 2 * np.pi * np.arange(1, m + 1) / n
    X = -2 * np.log(2 * np.sin(lam / 2))
    return float(np.polyfit(X, np.log(I), 1)[0])


def h23_fit_predict(y_hist: np.ndarray, n_train: int, d_fixed: float | None = None):
    """AR(5) on (1-L)^d (y - mu), d by GPH and parameters on the first n_train values; returns one-step predictions
    pred[i] = forecast of y[i+1] from y[:i+1] (all positions), and the residual variance."""
    d = gph_d(y_hist[:n_train]) if d_fixed is None else d_fixed
    mu = y_hist[:n_train].mean()
    z = y_hist - mu
    w = frac_weights(d)
    x = np.convolve(z, w)[: len(z)]
    p = H23_P
    X = np.column_stack([x[p - 1 - j: n_train - 1 - j] for j in range(p)])
    Xc = np.c_[np.ones(len(X)), X]
    a, *_ = np.linalg.lstsq(Xc, x[p:n_train], rcond=None)
    s2 = float(np.var(x[p:n_train] - Xc @ a))
    n = len(z)
    pred = np.full(n, np.nan)
    for i in range(p - 1, n):
        xhat = a[0] + a[1:] @ x[i::-1][:p]
        hist = z[i::-1][: H23_K - 1]
        pred[i] = mu + xhat - w[1:1 + len(hist)] @ hist
    return pred, s2, d


def har_fit_predict(ly: np.ndarray, n_train: int, level=None):
    """HAR on the log scale: ly_t = a + b1 ly_{t-1} + b2 log mean5 + b3 log mean22 (means of `level` if given, else of
    ly). Returns one-step predictions pred[i] (for position i+1) and residual variance."""
    lv = level if level is not None else ly
    s = pd.Series(lv)
    m5 = s.rolling(5).mean().values
    m22 = s.rolling(22).mean().values
    f5 = np.log(m5) if level is not None else m5
    f22 = np.log(m22) if level is not None else m22
    Xall = np.c_[np.ones(len(ly)), ly, f5, f22]                       # row i -> predicts ly[i+1]
    rows = np.arange(21, n_train - 1)
    b, *_ = np.linalg.lstsq(Xall[rows], ly[rows + 1], rcond=None)
    s2 = float(np.var(ly[rows + 1] - Xall[rows] @ b))
    return Xall @ b, s2


def fit_logistic(X, y):
    X = np.c_[np.ones(len(X)), X]
    def nll(w):
        z = X @ w
        return np.sum(np.logaddexp(0, z) - y * z) + 1e-6 * w @ w
    w = minimize(nll, np.zeros(X.shape[1]), method="BFGS").x
    return w


def predict_logistic(w, X):
    return 1 / (1 + np.exp(-(np.c_[np.ones(len(X)), X] @ w)))


def causal_winsor(x: pd.Series) -> pd.Series:
    past = x.shift(1)
    lo = past.rolling(WIN_HIST, min_periods=WIN_MIN).quantile(0.01)
    hi = past.rolling(WIN_HIST, min_periods=WIN_MIN).quantile(0.99)
    return x.clip(lo, hi).where(lo.notna())


# ---------------------------------------------------------------- simple filters (daily, point in time)
def filters(y: pd.Series) -> pd.DataFrame:
    """M0 expanding mean, M1 20-value mean, M1b previous value, M2 EWMA(0.94), each using values strictly before."""
    v = y.dropna()
    ew = v.ewm(alpha=1 - LAMBDA, adjust=False).mean()
    out = pd.DataFrame(dict(M0=v.expanding().mean(), M1=v.rolling(20).mean(), M1b=v, M2=ew)).shift(1)
    return out.reindex(y.index).ffill()


# ---------------------------------------------------------------- walk-forward
def run(P: pd.DataFrame) -> dict[str, pd.DataFrame]:
    P = P.copy()
    for c, f in (("lor_width", "or_width"), ("lrelvol30", "relvol30")):
        P[c] = np.log(P[f].where(P[f] > 0))
    P["lgap"] = np.log1p(P.gap.abs())
    for c in FEATS:
        P[c] = causal_winsor(P[c])
    days = P.index
    prev = P.prev_day
    # target end and origin times (ET) per row
    t_end, t_org = {}, {}
    for t in MS.TARGETS:
        t_end[t] = pd.Series([MS.interval(t, d, p)[1] if p == p else pd.NaT for d, p in zip(days, prev)], index=days)
        t_org[t] = pd.Series([MS.origin_time(t, d, p) if p == p else pd.NaT for d, p in zip(days, prev)], index=days)
    filt = {t: filters(P[VARIANCE_TARGETS.get(t, "lr_t3")]) for t in ("T1", "T2", "T3")}
    ok_base = P.eligible & P.prev_ok & P[FEATS + ["rv20", "sigma_base", "rv_t2", "lr_t3", "r2_floor"]].notna().all(1)
    rows = P.index[ok_base]
    months = pd.Series(rows, index=rows).groupby(rows.to_period("M")).first()
    out = {t: [] for t in MS.TARGETS}
    for refit_day in months.values:
        refit_day = pd.Timestamp(refit_day)
        nxt = months[months > refit_day]
        block = rows[(rows >= refit_day) & (rows < (pd.Timestamp(nxt.iloc[0]) if len(nxt) else rows[-1] + pd.Timedelta(days=1)))]
        for t in MS.TARGETS:
            refit_time = t_org[t].loc[refit_day]
            train = rows[MS.training_mask(refit_time, t_end[t].loc[rows]).values]
            if len(train) < MIN_TRAIN:
                continue
            out[t].append(_block(t, P, filt, train, block, refit_day))
    return {t: (pd.concat(v) if v else pd.DataFrame()) for t, v in out.items()}


def _series_preds(P, t, before_day):
    """M3 and HAR one-step predictions for every session, parameters from series values of sessions < before_day."""
    s = P[SERIES[t]].dropna()
    if t in ("T1", "T2"):
        ly, level = np.log(np.sqrt(s.values)), s.values
    else:
        ly, level = s.values, None
    n_train = int((s.index < before_day).sum())
    p3, s2, d = h23_fit_predict(ly, n_train)
    p3f, s2f, _ = h23_fit_predict(ly, n_train, d_fixed=0.401)          # descriptive sensitivity (paper's d)
    ph, sh = har_fit_predict(np.log(s.values) if level is not None else ly, n_train, level)
    # prediction for session X = prediction made after the last series value strictly before X
    pos = np.searchsorted(s.index.values, P.index.values, side="left") - 1
    take = lambda a: np.where(pos >= 0, a[np.maximum(pos, 0)], np.nan)
    if level is not None:
        m3 = np.exp(2 * take(p3) + 2 * s2)                       # variance (lognormal correction on log sd)
        m3f = np.exp(2 * take(p3f) + 2 * s2f)
        har = np.exp(take(ph) + sh / 2)                          # variance (HAR on log RV)
    else:
        m3, m3f, har = take(p3), take(p3f), take(ph)             # log range
    S = lambda a: pd.Series(a, index=P.index)
    return S(m3), S(har), d, S(m3f)


def _ols(Xtr, ytr, Xte):
    A = np.c_[np.ones(len(Xtr)), Xtr]
    b, *_ = np.linalg.lstsq(A, ytr, rcond=None)
    s2 = float(np.var(ytr - A @ b))
    return np.c_[np.ones(len(Xte)), Xte] @ b, s2


def _block(t, P, filt, train, block, refit_day):
    idx = train.append(block)
    res = pd.DataFrame(index=block)
    res["refit_day"], res["n_train"] = refit_day, len(train)
    if t in ("T1", "T2", "T3"):
        F = filt[t]
        m3, har, d, m3f = _series_preds(P, t, refit_day)
        y = P[VARIANCE_TARGETS.get(t, "lr_t3")]
        if t == "T1":                                            # map RV(18:00->16:00) forecasts to r^2 scale
            c3 = float(np.nanmean(y.loc[train] / m3.loc[train]))
            ch = float(np.nanmean(y.loc[train] / har.loc[train]))
            cf = float(np.nanmean(y.loc[train] / m3f.loc[train]))
            m3, har, m3f = m3 * c3, har * ch, m3f * cf
        fc = dict(M0=F.M0, M1=F.M1, M1b=F.M1b, M2=F.M2, M3=m3, HAR=har)
        feats = FEATS_T1 if t == "T1" else FEATS
        ly = np.log(y) if t != "T3" else y
        for name, anchor in (("M4", fc["M3"]), ("M5", fc["M2"])):
            la = np.log(anchor) if t != "T3" else anchor
            X = np.c_[la.loc[idx].values, P.loc[idx, feats].values]
            ntr = len(train)
            ok = np.isfinite(X[:ntr]).all(1) & np.isfinite(ly.loc[train].values)
            pred, s2 = _ols(X[:ntr][ok], ly.loc[train].values[ok], X[ntr:])
            fc[name] = pd.Series(np.exp(pred + s2 / 2) if t != "T3" else pred, index=block)
        for k, v in fc.items():
            res[k] = v.loc[block].values
        res["M3_d0401"] = m3f.loc[block].values
        res["y"] = y.loc[block].values
        if t == "T2":
            res["y_1m"] = P.loc[block, "rv_t2_1m"].values               # descriptive: 1-minute RV target
        res["d_hat"] = d
        res.attrs["refit"] = refit_day
    else:                                                        # T4: logistic maps of T2 variance forecasts
        F2 = filt["T2"]
        m3, har, _, _ = _series_preds(P, "T2", refit_day)
        sb = P.sigma_base
        xs = {k: np.log(np.sqrt(v) / sb) for k, v in dict(M1=F2.M1, M1b=F2.M1b, M2=F2.M2, M3=m3, HAR=har).items()}
        ntr = len(train)
        for thr in (2.0, 1.5, 2.5):                              # 2.0 primary; 1.5 / 2.5 descriptive, own fits
            sfx = "" if thr == 2.0 else f"@{thr}"
            yv = P[f"event_{thr}"]
            res["M0" + sfx] = float(yv.loc[train].mean())
            for k, x in xs.items():
                Xa = x.loc[idx].values[:, None]
                ok = np.isfinite(Xa[:ntr, 0])
                w = fit_logistic(Xa[:ntr][ok], yv.loc[train].values[ok])
                res[k + sfx] = predict_logistic(w, Xa[ntr:])
            for name, base in (("M4", xs["M3"]), ("M5", xs["M2"])):
                Xa = np.c_[base.loc[idx].values, P.loc[idx, FEATS].values]
                ok = np.isfinite(Xa[:ntr]).all(1)
                w = fit_logistic(Xa[:ntr][ok], yv.loc[train].values[ok])
                res[name + sfx] = predict_logistic(w, Xa[ntr:])
            res["y" + sfx] = yv.loc[block].values
    return res
