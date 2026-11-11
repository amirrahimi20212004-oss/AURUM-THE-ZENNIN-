"""M-R2 — first predictive test of the Market Intelligence Engine (frozen in MR2_PREREG.md).

Question: do point-in-time market observations improve next-session NQ forecasts and decisions over simple baselines?

Pipeline (all causal; every value stamped at time t uses only data available at t):
  hourly bars of every NQ outright contract -> trading days (18:00 -> 17:00 ET) -> point-in-time front contract
  -> roll-free daily returns -> features at the decision time (16:00 ET) -> walk-forward models M0..M3
  -> probability of an up next session -> abstention-aware decision -> evaluation once the outcome is known.

Nothing here reads outcome data until run_mr2.py is executed on purchased data with owner approval.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import optimize, stats

NS = 1_000_000_000
TICK, POINT_USD = 0.25, 20.0
# ---- frozen constants (MR2_PREREG.md §4-§8) ------------------------------------------------------------------
DECISION_HOUR = 16            # decision at 16:00:01 ET, from bars that ended by 16:00 ET
MAX_GAP_DAYS = 4              # next decision day further than this in calendar days -> no observation
MIN_TRAIN = 378               # labelled rows before the first forecast (about 1.5 years)
REFIT_EVERY = 21              # trading days between refits (expanding window)
LAMBDA_MAIN, LAMBDA_CTX = 0.05, 0.20       # L2 penalty per observation (main effects; M3 context interactions)
VPCT_MIN_HISTORY = 126        # minimum history for the volatility percentile
COST = dict(base=dict(per_fill_pts=TICK / 2 + TICK, commission_usd=4.50),          # half-spread 1/2 tick + 1 tick slip
            stress=dict(per_fill_pts=TICK / 2 + 2 * TICK, commission_usd=5.50))
M1_FEATURES = ["r1", "r5", "r20", "lrv20", "vr5_20"]
M2_FEATURES = M1_FEATURES + ["dd252", "r252", "vpct", "event_next"]
CONTEXT = ["c_highvol", "c_downtrend"]
M3_INTERACT = ["r1", "r5", "r20", "lrv20", "vr5_20", "dd252", "r252", "vpct"]
MODELS = ("M0", "M1", "M2", "M3")


# ------------------------------------------------------------------ contracts and trading days
def contract_expiry(symbol: str) -> pd.Timestamp:
    """Third Friday of the contract month. NQ outrights in 2010-2017 carry a one-digit year (NQH3 = March 2013)."""
    month = "HMUZ".index(symbol[2]) * 3 + 3
    year = 2010 + int(symbol[3])
    assert len(symbol) == 4 and symbol[:2] == "NQ" and 2010 <= year <= 2017, symbol
    d = pd.Timestamp(year=year, month=month, day=1)
    return d + pd.Timedelta(days=(4 - d.weekday()) % 7 + 14)


def prepare_bars(df: pd.DataFrame) -> pd.DataFrame:
    """df: one row per hourly bar with columns ts (UTC start, tz-aware), symbol, open, high, low, close, volume.
    Keeps outright contracts only; adds ET hour, trading day and contract expiry."""
    d = df[df.symbol.str.fullmatch(r"NQ[HMUZ]\d")].copy()
    et = d.ts.dt.tz_convert("America/New_York")
    d["hour_et"] = et.dt.hour
    d["day"] = (et + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize()     # 18:00 ET starts the next day
    d["expiry"] = d.symbol.map(contract_expiry)
    return d.sort_values(["ts", "symbol"]).reset_index(drop=True)


def daily_table(bars: pd.DataFrame) -> pd.DataFrame:
    """One row per trading day: point-in-time front contract, decision price, entry, roll-free return, realised var.
    front(d) = the outright with the most volume over trading day d-1 among contracts expiring after day d + 3
    calendar days (all known before day d starts)."""
    vol = bars.groupby(["day", "symbol"]).volume.sum().unstack().sort_index()
    exp = bars.groupby("symbol").expiry.first()
    days = vol.index
    piv = {k: bars.pivot_table(index=["day", "hour_et"], columns="symbol", values=k, aggfunc="first")
           for k in ("open", "close")}
    rows = []
    for i in range(1, len(days)):
        d, prev = days[i], days[i - 1]
        ok = [s for s in vol.columns if exp[s] > d + pd.Timedelta(days=3) and vol.loc[prev, s] == vol.loc[prev, s]]
        if not ok:
            continue
        front = max(ok, key=lambda s: vol.loc[prev, s])
        get = lambda k, day, h: piv[k][front].get((day, h), np.nan) if front in piv[k] else np.nan
        c_d, c_p = get("close", d, DECISION_HOUR - 1), get("close", prev, DECISION_HOUR - 1)
        e_d = get("open", d, DECISION_HOUR)
        hb = bars[(bars.day == d) & (bars.symbol == front) & (bars.hour_et != DECISION_HOUR) & (bars.hour_et != 17)]
        hb = hb[(hb.hour_et >= 18) | (hb.hour_et < DECISION_HOUR)].sort_values("ts")
        hr = np.diff(np.log(hb.close.values))
        rows.append(dict(day=d, front=front, close16=c_d, entry_open16=e_d,
                         R=math.log(c_d / c_p) if c_d == c_d and c_p == c_p else np.nan,
                         rv=float(np.sum(hr ** 2)) if len(hr) >= 10 else np.nan, n_hours=len(hb)))
    return pd.DataFrame(rows).set_index("day")


def targets(D: pd.DataFrame, bars: pd.DataFrame) -> pd.DataFrame:
    """Next-session outcome for each decision day d: entry = open of the 16:00 ET bar on d, exit = open of the 16:00
    ET bar of the SAME contract on the next decision day. Times are ET wall clock (naive):
      decision_time = d 16:00:01; label_time = exit bar end (next day 17:00), when the outcome is certainly known."""
    op = bars[bars.hour_et == DECISION_HOUR].set_index(["day", "symbol"]).open
    days = list(D.index)
    rows = []
    for i, d in enumerate(days):
        nxt = days[i + 1] if i + 1 < len(days) else None
        front, e = D.front.iloc[i], D.entry_open16.iloc[i]
        x = op.get((nxt, front), np.nan) if nxt is not None else np.nan
        gap = (nxt - d).days if nxt is not None else 99
        valid = nxt is not None and gap <= MAX_GAP_DAYS and e == e and x == x
        r = math.log(x / e) if valid else np.nan
        rows.append(dict(day=d, next_day=nxt, exit_open16=x if valid else np.nan, r_next=r,
                         y=(1.0 if r > 0 else 0.0) if valid and r != 0 else np.nan,       # ties (r == 0) are not scored
                         decision_time=d + pd.Timedelta(hours=16, seconds=1),
                         label_time=(nxt + pd.Timedelta(hours=17)) if nxt is not None else pd.NaT))
    return pd.DataFrame(rows).set_index("day")


# ------------------------------------------------------------------ features (stamped at 16:00:01 ET on day d)
def features(D: pd.DataFrame, events_next: pd.Series | None = None) -> pd.DataFrame:
    R = D.R
    f = pd.DataFrame(index=D.index)
    f["r1"] = R
    f["r5"] = R.rolling(5).sum()
    f["r20"] = R.rolling(20).sum()
    rv20 = D.rv.rolling(20).mean()
    f["lrv20"] = np.log(np.sqrt(rv20))
    f["vr5_20"] = np.log(np.sqrt(D.rv.rolling(5).mean() / rv20))
    logp = R.cumsum()                                               # roll-free log price index
    f["dd252"] = logp - logp.rolling(252).max()
    f["r252"] = R.rolling(252).sum()
    vol20 = np.sqrt(rv20)
    f["vpct"] = vol20.expanding(VPCT_MIN_HISTORY).apply(lambda x: (x[-504:] <= x[-1]).mean(), raw=True)
    f["event_next"] = (events_next.reindex(D.index).fillna(0).astype(float) if events_next is not None else 0.0)
    f["c_highvol"] = (f.vpct > 2 / 3).astype(float).where(f.vpct.notna())
    f["c_downtrend"] = (f.r252 < 0).astype(float).where(f.r252.notna())
    f["sigma20"] = R.rolling(20).std(ddof=1)                        # for the decision rule's expected move
    return f


def condition_labels(f: pd.DataFrame) -> pd.DataFrame:
    """Objective NQ-own conditions for reporting (not gold thresholds). Missing = 'unclassified'."""
    v = np.where(f.vpct.isna(), "unclassified", np.where(f.vpct > 2 / 3, "high", np.where(f.vpct < 1 / 3, "low", "normal")))
    t = np.where(f.r252.isna(), "unclassified", np.where(f.r252 < 0, "down", "up"))
    dd = np.where(f.dd252.isna(), "unclassified", np.where(f.dd252 <= -0.10, "drawdown>=10%", "near_high"))
    return pd.DataFrame(dict(vol_state=v, trend_state=t, drawdown_state=dd, event_next=f.event_next.values), index=f.index)


# ------------------------------------------------------------------ models
def fit_logistic(X: np.ndarray, y: np.ndarray, lam: np.ndarray) -> np.ndarray:
    """L2-penalised logistic regression; intercept unpenalised. Objective: mean log loss + 0.5 * sum(lam * b^2)."""
    A = np.c_[np.ones(len(X)), X]
    pen = np.r_[0.0, lam]

    def obj(b):
        z = A @ b
        ll = np.mean(np.logaddexp(0, z) - y * z)
        return ll + 0.5 * np.sum(pen * b * b), A.T @ (1 / (1 + np.exp(-z)) - y) / len(y) + pen * b
    return optimize.minimize(obj, np.zeros(A.shape[1]), jac=True, method="L-BFGS-B").x


@dataclass
class Fitted:
    name: str
    cols: list
    mu: np.ndarray
    sd: np.ndarray
    beta: np.ndarray | None
    p0: float | None = None

    def predict(self, F: pd.DataFrame) -> np.ndarray:
        if self.name == "M0":
            return np.full(len(F), self.p0)
        X = (design(F, self.name) - self.mu) / self.sd
        return 1 / (1 + np.exp(-(np.c_[np.ones(len(X)), X] @ self.beta)))


def design(F: pd.DataFrame, model: str) -> np.ndarray:
    if model == "M1":
        return F[M1_FEATURES].values
    if model == "M2":
        return F[M2_FEATURES].values
    base = F[M2_FEATURES + CONTEXT].values
    inter = [F[c].values * F[k].values for c in CONTEXT for k in M3_INTERACT]
    return np.c_[base, np.array(inter).T]


def design_cols(model: str) -> list:
    if model == "M1":
        return list(M1_FEATURES)
    if model == "M2":
        return list(M2_FEATURES)
    return M2_FEATURES + CONTEXT + [f"{c}*{k}" for c in CONTEXT for k in M3_INTERACT]


def fit(model: str, F: pd.DataFrame, y: np.ndarray) -> Fitted:
    if model == "M0":                                               # Beta(1,1) posterior mean of P(up)
        return Fitted("M0", [], np.array([]), np.array([]), None, p0=float((1 + y.sum()) / (2 + len(y))))
    X = design(F, model)
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1.0
    cols = design_cols(model)
    lam = np.array([LAMBDA_CTX if "*" in c else LAMBDA_MAIN for c in cols])
    return Fitted(model, cols, mu, sd, fit_logistic((X - mu) / sd, y, lam))


# ------------------------------------------------------------------ walk-forward
def walk_forward(F: pd.DataFrame, y: pd.Series, label_time: pd.Series, decision_time: pd.Series) -> pd.DataFrame:
    """Expanding-window forecasts. At each refit time t only rows whose label was KNOWN by t (label_time <= t) are
    used. All models are scored on the same days: those with every M3 input present."""
    need = M2_FEATURES + CONTEXT + ["sigma20"]
    ok = F[need].notna().all(axis=1) & y.notna()
    days = F.index[ok]
    out, fitted, last_refit = [], None, None
    for i, d in enumerate(days):
        t = decision_time[d]
        train = days[(label_time[days] <= t).values]
        if len(train) < MIN_TRAIN:
            continue
        if fitted is None or i - last_refit >= REFIT_EVERY:
            fitted = {m: fit(m, F.loc[train], y[train].values) for m in MODELS}
            last_refit, refit_at, n_train = i, t, len(train)
        row = dict(day=d, refit_at=refit_at, n_train=n_train)
        for m in MODELS:
            row[f"p_{m}"] = float(fitted[m].predict(F.loc[[d]])[0])
        out.append(row)
    return pd.DataFrame(out).set_index("day")


# ------------------------------------------------------------------ decisions and evaluation
def cost_points(kind: str = "base") -> float:
    c = COST[kind]
    return 2 * c["per_fill_pts"] + c["commission_usd"] / POINT_USD


def decide(p: np.ndarray, sigma: np.ndarray, price: np.ndarray, kind: str = "base") -> np.ndarray:
    """+1 long, -1 short, 0 abstain. Trade only if the expected move in the forecast direction beats the cost:
    |2p - 1| * sqrt(2/pi) * sigma * price > round-trip cost (points)."""
    edge = np.abs(2 * p - 1) * math.sqrt(2 / math.pi) * sigma * price - cost_points(kind)
    return np.where(edge > 0, np.sign(p - 0.5), 0).astype(int)


def scores(p: np.ndarray, y: np.ndarray) -> dict:
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return dict(brier=float(np.mean((p - y) ** 2)), log_loss=float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))),
                accuracy=float(np.mean((p > 0.5) == (y == 1))), mean_p=float(p.mean()), base_rate=float(y.mean()))


def calibration(p: np.ndarray, y: np.ndarray, bins: int = 10) -> dict:
    """Recalibration logistic slope/intercept (1, 0 = calibrated) and expected calibration error."""
    lp = np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))
    if np.std(lp) < 1e-9:
        slope, icpt = np.nan, float(fit_logistic(np.zeros((len(y), 0)), y, np.zeros(0))[0])
    else:
        b = fit_logistic(lp[:, None], y, np.zeros(1))
        icpt, slope = float(b[0]), float(b[1])
    q = np.quantile(p, np.linspace(0, 1, bins + 1))
    idx = np.clip(np.searchsorted(q, p, side="right") - 1, 0, bins - 1)
    ece = float(sum(abs(p[idx == k].mean() - y[idx == k].mean()) * (idx == k).mean() for k in range(bins) if (idx == k).any()))
    return dict(slope=slope, intercept=icpt, ece=ece)


def stationary_bootstrap_idx(n: int, mean_block: float, rng) -> np.ndarray:
    idx = np.empty(n, dtype=int)
    idx[0] = rng.integers(n)
    for i in range(1, n):
        idx[i] = rng.integers(n) if rng.random() < 1 / mean_block else (idx[i - 1] + 1) % n
    return idx


def boot_mean(x: np.ndarray, B: int = 5000, mean_block: float = 10.0, seed: int = 7) -> dict:
    """Mean with a stationary block bootstrap (Politis-Romano). One-sided p for mean > 0."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 20:
        return dict(n=n, est=float(x.mean()) if n else np.nan, lo=np.nan, hi=np.nan, p_gt0=np.nan)
    rng = np.random.default_rng(seed)
    bs = np.array([x[stationary_bootstrap_idx(n, mean_block, rng)].mean() for _ in range(B)])
    return dict(n=n, est=float(x.mean()), lo=float(np.quantile(bs, .025)), hi=float(np.quantile(bs, .975)),
                p_gt0=float((bs <= 0).mean()), n_eff=n_eff(x))


def n_eff(x: np.ndarray, max_lag: int = 20) -> float:
    """Effective sample size of a mean under autocorrelation (Bartlett-weighted autocorrelations)."""
    x = np.asarray(x, float) - np.mean(x)
    n, v = len(x), np.dot(x, x)
    if v == 0:
        return float(n)
    s = sum((1 - k / (max_lag + 1)) * np.dot(x[:-k], x[k:]) / v for k in range(1, min(max_lag, n - 1) + 1))
    return float(n / max(1 + 2 * s, 1e-9))


def dm_test(d: np.ndarray, lag: int = 10) -> dict:
    """Diebold-Mariano on a loss differential d (positive = second model better), Newey-West HAC variance."""
    d = np.asarray(d, float)
    n = len(d)
    m = d.mean()
    e = d - m
    s = np.dot(e, e) / n + 2 * sum((1 - k / (lag + 1)) * np.dot(e[:-k], e[k:]) / n for k in range(1, lag + 1))
    t = m / math.sqrt(max(s, 1e-18) / n)
    return dict(t=float(t), p_one_sided=float(1 - stats.norm.cdf(t)))


def holm(ps: dict) -> dict:
    items = sorted((p, k) for k, p in ps.items() if p == p)
    out, run, m = {}, 0.0, len(items)
    for i, (p, k) in enumerate(items):
        run = max(run, min(1.0, (m - i) * p))
        out[k] = run
    return out
