"""M-R2 — first predictive test of the Market Intelligence Engine.
Frozen in MR2_PREREG.md (v1.0, commit 9a98246) and amended by MR2_AMENDMENT_1.md (v1.1). This file is v1.1.

Question: do point-in-time market observations improve next-session NQ forecasts and decisions over simple baselines?

Pipeline (all causal; every value stamped at time t uses only data available at t):
  hourly bars of every NQ outright contract -> trading days (18:00 -> 17:00 ET) -> point-in-time front contract
  -> same-contract daily returns -> features at the decision time (15:00:01 ET) -> walk-forward models M0..M3
  -> probability of an up next session -> abstention-aware decision -> fill at the close of the 15:00-16:00 ET bar
  -> exit at the close of the same contract's 15:00-16:00 ET bar on the next decision day.

Databento hourly bars are stamped with their START time (verified with free record counts, schedule_audit_counts.json):
the bar stamped 14:00 ET covers [14:00, 15:00) and is complete at 15:00:00.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import optimize, stats

NS = 1_000_000_000
TICK, POINT_USD = 0.25, 20.0
VERSION = "mr2-1.1"
# ---- frozen constants (MR2_PREREG.md §4-§8 as amended by MR2_AMENDMENT_1.md) -----------------------------------
INFO_BAR = 14                 # last bar known at the decision: [14:00, 15:00) ET; decision at 15:00:01 ET
FILL_BAR = 15                 # entry / exit price = close of the [15:00, 16:00) ET bar (last trade before 16:00)
EXPIRY_BUFFER_DAYS = 10       # a contract is eligible only if it expires more than 10 calendar days after d
MIN_INFO_BAR_VOLUME = 100     # the front contract must have traded >= 100 contracts in the 14:00 bar on d
MIN_TRAIN = 378               # labelled rows before the first forecast (about 1.5 years)
REFIT_EVERY = 21              # trading days between refits (expanding window)
LAMBDA_MAIN, LAMBDA_CTX = 0.05, 0.20       # L2 penalty per observation (main effects; M3 context interactions)
VPCT_MIN_HISTORY = 126        # minimum history for the volatility percentile
# costs per fill, measured from the last-trade price the bar reports: spread crossing (1/2 tick expected) + slippage
COST = dict(base=dict(per_fill_pts=TICK, commission_usd=4.50),                   # 1 tick per fill + $4.50 round trip
            stress=dict(per_fill_pts=2 * TICK, commission_usd=6.00))             # 2 ticks per fill + $6.00
SCHEDULE_UNCERTAIN = (pd.Timestamp("2013-10-01"), pd.Timestamp("2013-11-22"))    # US government shutdown: BLS dates moved
M1_FEATURES = ["r1", "r5", "r20", "lrv20", "vr5_20"]
M2_FEATURES = M1_FEATURES + ["dd252", "r252", "vpct", "event_next"]
CONTEXT = ["c_highvol", "c_downtrend"]
M3_INTERACT = ["r1", "r5", "r20", "lrv20", "vr5_20", "dd252", "r252", "vpct"]
MODELS = ("M0", "M1", "M2", "M3")


# ------------------------------------------------------------------ contracts and trading days
def contract_expiry(symbol: str) -> pd.Timestamp:
    """Third Friday of the contract month (final settlement at the 09:30 ET opening quotation that day).
    NQ outrights in 2010-2017 carry a one-digit year (NQH3 = March 2013)."""
    month = "HMUZ".index(symbol[2]) * 3 + 3
    year = 2010 + int(symbol[3])
    assert len(symbol) == 4 and symbol[:2] == "NQ" and 2010 <= year <= 2017, symbol
    d = pd.Timestamp(year=year, month=month, day=1)
    return d + pd.Timedelta(days=(4 - d.weekday()) % 7 + 14)


def prepare_bars(df: pd.DataFrame) -> pd.DataFrame:
    """df: one row per hourly bar with columns ts (UTC bar START, tz-aware), symbol, open, high, low, close, volume.
    Keeps outright contracts only; adds ET hour, trading day and contract expiry."""
    d = df[df.symbol.str.fullmatch(r"NQ[HMUZ]\d")].copy()
    et = d.ts.dt.tz_convert("America/New_York")
    d["hour_et"] = et.dt.hour
    d["day"] = (et + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize()     # 18:00 ET starts the next day
    d["expiry"] = d.symbol.map(contract_expiry)
    return d.sort_values(["ts", "symbol"]).reset_index(drop=True)


def daily_table(bars: pd.DataFrame) -> pd.DataFrame:
    """One row per DECISION day d: a day on which the front contract has both the 14:00 bar (information) and the
    15:00 bar (fill). Early-close days (13:15 ET), Monday holidays and unscheduled closures have neither.

    front(d) = the outright with the most volume over the previous trading day (every bar of that day ended by 18:00
    ET the evening before d, so it is complete before the decision), among contracts expiring more than 10 calendar
    days after d. A contract is never held into its final week.
    R_d = log(close of front(d)'s 14:00 bar on d / close of the SAME contract's 14:00 bar on the previous decision
    day): no return ever spans two contracts."""
    vol = bars.groupby(["day", "symbol"]).volume.sum().unstack().sort_index()
    exp = bars.groupby("symbol").expiry.first()
    days = vol.index
    key = bars.set_index(["day", "hour_et", "symbol"]).sort_index()
    cl = key.close
    vo = key.volume
    info_close = lambda day, sym: cl.get((day, INFO_BAR, sym), np.nan)
    rows, prev_decision = [], None
    for i in range(1, len(days)):
        d, prev = days[i], days[i - 1]
        ok = [s for s in vol.columns if exp[s] > d + pd.Timedelta(days=EXPIRY_BUFFER_DAYS) and vol.loc[prev, s] == vol.loc[prev, s]]
        if not ok:
            continue
        front = max(ok, key=lambda s: vol.loc[prev, s])
        c_d, e_d = info_close(d, front), cl.get((d, FILL_BAR, front), np.nan)
        v_info = vo.get((d, INFO_BAR, front), 0)
        if not (c_d == c_d and e_d == e_d) or v_info < MIN_INFO_BAR_VOLUME:
            continue                                               # not a decision day
        c_p = info_close(prev_decision, front) if prev_decision is not None else np.nan
        hb = bars[(bars.day == d) & (bars.symbol == front) & ((bars.hour_et >= 18) | (bars.hour_et <= INFO_BAR))]
        hr = np.diff(np.log(hb.sort_values("ts").close.values))
        rows.append(dict(day=d, front=front, front_prev_day_volume=float(vol.loc[prev, front]), info_close14=c_d,
                         entry_close15=e_d, R=math.log(c_d / c_p) if c_p == c_p else np.nan,
                         rv=float(np.sum(hr ** 2)) if len(hr) >= 10 else np.nan, n_hours=len(hb)))
        prev_decision = d
    return pd.DataFrame(rows).set_index("day")


def targets(D: pd.DataFrame, bars: pd.DataFrame) -> pd.DataFrame:
    """Entry = close of front(d)'s 15:00 bar on d (the last trade before 16:00 ET, after the 15:00:01 decision).
    Exit = close of the SAME contract's 15:00 bar on the next decision day, however many calendar days later (a
    position cannot be closed while the market is shut). Wall-clock ET times (naive):
      decision_time = d 15:00:01; label_time = next decision day 16:00:01 (exit bar complete)."""
    cl = bars[bars.hour_et == FILL_BAR].set_index(["day", "symbol"]).close
    days = list(D.index)
    rows = []
    for i, d in enumerate(days):
        nxt = days[i + 1] if i + 1 < len(days) else None
        front, e = D.front.iloc[i], D.entry_close15.iloc[i]
        x = cl.get((nxt, front), np.nan) if nxt is not None else np.nan
        valid = nxt is not None and e == e and x == x
        r = math.log(x / e) if valid else np.nan
        rows.append(dict(day=d, next_day=nxt, gap_days=(nxt - d).days if nxt is not None else np.nan,
                         exit_close15=x if valid else np.nan, r_next=r,
                         y=(1.0 if r > 0 else 0.0) if valid and r != 0 else np.nan,       # ties (r == 0) are not scored
                         decision_time=d + pd.Timedelta(hours=15, seconds=1),
                         label_time=(nxt + pd.Timedelta(hours=16, seconds=1)) if nxt is not None else pd.NaT))
    return pd.DataFrame(rows).set_index("day")


# ------------------------------------------------------------------ scheduled-release feature (known in advance)
def us_market_holidays(year: int) -> set:
    """Rule-based NYSE/CME full-closure holidays (published in advance). Unscheduled closures are not included."""
    def nth(month, weekday, n):
        d = pd.Timestamp(year=year, month=month, day=1)
        return d + pd.Timedelta(days=(weekday - d.weekday()) % 7 + 7 * (n - 1))
    def last(month, weekday):
        d = pd.Timestamp(year=year, month=month, day=1) + pd.offsets.MonthEnd(0)
        return d - pd.Timedelta(days=(d.weekday() - weekday) % 7)
    def observed(d):
        return d + pd.Timedelta(days=1) if d.weekday() == 6 else d - pd.Timedelta(days=1) if d.weekday() == 5 else d
    a, b, c = year % 19, year // 100, year % 100                   # Easter (anonymous Gregorian algorithm)
    dd, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - dd - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    easter = pd.Timestamp(year=year, month=(h + l - 7 * m + 114) // 31, day=(h + l - 7 * m + 114) % 31 + 1)
    hol = {nth(1, 0, 3), nth(2, 0, 3), easter - pd.Timedelta(days=2), last(5, 0), nth(9, 0, 1), nth(11, 3, 4),
           observed(pd.Timestamp(year=year, month=7, day=4)), observed(pd.Timestamp(year=year, month=12, day=25))}
    ny = pd.Timestamp(year=year, month=1, day=1)
    if ny.weekday() != 5:                                          # NYSE does not observe New Year on a Friday before
        hol.add(observed(ny))
    return hol


def next_scheduled_session(d: pd.Timestamp) -> pd.Timestamp:
    """The next weekday that is not a published market holiday (what a trader at d expects the exit day to be)."""
    x = d + pd.Timedelta(days=1)
    while x.weekday() >= 5 or x in us_market_holidays(x.year):
        x += pd.Timedelta(days=1)
    return x


def events_next(days: pd.DatetimeIndex, calendar: list[pd.Timestamp]) -> pd.Series:
    """1 if a scheduled FOMC / Employment Situation / CPI release falls on a calendar date after d and on or before
    the next SCHEDULED session (all such releases are at 08:30-14:15 ET, before the 15:00 decision and the 16:00 exit).
    During the 2013 shutdown window the release schedule was not reliably known in advance: 0.5 (uncertain)."""
    cal = sorted(set(calendar))
    out = []
    for d in days:
        if SCHEDULE_UNCERTAIN[0] <= d <= SCHEDULE_UNCERTAIN[1]:
            out.append(0.5)
            continue
        n = next_scheduled_session(d)
        out.append(float(any(d < c <= n for c in cal)))
    return pd.Series(out, index=days)


# ------------------------------------------------------------------ features (stamped at 15:00:01 ET on day d)
def features(D: pd.DataFrame, events_next: pd.Series | None = None) -> pd.DataFrame:
    R = D.R
    f = pd.DataFrame(index=D.index)
    f["r1"] = R
    f["r5"] = R.rolling(5).sum()
    f["r20"] = R.rolling(20).sum()
    rv20 = D.rv.rolling(20).mean()
    f["lrv20"] = np.log(np.sqrt(rv20))
    f["vr5_20"] = np.log(np.sqrt(D.rv.rolling(5).mean() / rv20))
    logp = R.fillna(0).cumsum().where(R.notna())                    # same-contract log price index
    f["dd252"] = logp - logp.rolling(252, min_periods=252).max()
    f["r252"] = R.rolling(252).sum()
    vol20 = np.sqrt(rv20)
    f["vpct"] = vol20.expanding(VPCT_MIN_HISTORY).apply(lambda x: (x[-504:] <= x[-1]).mean(), raw=True)
    f["event_next"] = (events_next.reindex(D.index).astype(float) if events_next is not None else 0.0)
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


def stationary_bootstrap_idx(n: int, mean_block: float, rng, B: int = 1) -> np.ndarray:
    """(B, n) indices of a stationary block bootstrap (Politis-Romano): each position starts a new block with
    probability 1/mean_block, otherwise continues the previous one (wrapping around)."""
    new = rng.random((B, n)) < 1 / mean_block
    new[:, 0] = True
    starts = rng.integers(0, n, (B, n))
    pos = np.arange(n)
    last = np.maximum.accumulate(np.where(new, pos, 0), axis=1)          # position where the current block began
    start_val = np.take_along_axis(starts, last, axis=1)
    return (start_val + pos - last) % n


def boot_mean(x: np.ndarray, B: int = 5000, mean_block: float = 10.0, seed: int = 7) -> dict:
    """Mean with a stationary block bootstrap. One-sided p for mean > 0 (share of resampled means <= 0)."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 20:
        return dict(n=n, est=float(x.mean()) if n else np.nan, lo=np.nan, hi=np.nan, p_gt0=np.nan)
    rng = np.random.default_rng(seed)
    bs = np.concatenate([x[stationary_bootstrap_idx(n, mean_block, rng, min(500, B - k))].mean(1) for k in range(0, B, 500)])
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
