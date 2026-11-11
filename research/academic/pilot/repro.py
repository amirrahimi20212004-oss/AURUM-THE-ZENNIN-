"""Academic pilot — deterministic reproductions on held NQ data (frozen in PILOT_PREREG.md before any run).

Every rule below cites the extraction record (hypotheses.json) it implements. All tests use the held CME NQ
full-session 1-minute grid (research/two_model/onz/onz_data.py; 2017-04 .. 2021-12; contract segments never crossed)
and are DEVELOPMENT EVIDENCE ONLY: this data has been explored by more than 40 earlier Aurum tests.
Statistics reuse research/market_intelligence/mr2/mr2.py (stationary block bootstrap, Newey-West DM, Holm).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import optimize

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "research/two_model/onz"))
sys.path.insert(0, str(ROOT / "research/market_intelligence/mr2"))
import onz_data as OD  # noqa: E402  (held full-session grid)
import mr2 as MR  # noqa: E402  (statistics)

NS = OD.NS
TICK, POINT_USD = 0.25, 20.0
COST_PTS = dict(base=2 * TICK + 4.50 / POINT_USD, stress=2 * 2 * TICK + 6.00 / POINT_USD)   # M-R2 v1.1 cost model
B = 5000
NEG_ELOG_ABS_Z = 0.6351814227307391    # -E log|Z| for Z ~ N(0,1) = (euler_gamma + ln 2) / 2
CATALYSTS = ROOT / "research/two_model/onz/catalysts.json"


# ------------------------------------------------------------------ grid access
def slot(h: int, m: int) -> int:
    """Slot of the 1-minute bar STARTING at h:m ET in the 18:00 -> 17:00 trading day."""
    return ((h * 60 + m) - 1080) % 1440


class Prices:
    """Point-in-time prices from the held grid. px_close(g, h, m) = last trade price at h:m (close of the bar that
    ends at h:m); px_open(g, h, m) = first trade at or after h:m. Session g = trading day ending 17:00 on days[g]."""

    def __init__(self, grid):
        self.g = grid
        self.C = grid.C.reshape(grid.G, NS)
        self.O = grid.O.reshape(grid.G, NS)
        self.T = grid.T.reshape(grid.G, NS)
        self.days = pd.DatetimeIndex(grid.days)
        self.seg = grid.seg
        rth = self.T[:, slot(9, 30):slot(16, 0)].sum(1)
        self.rth_ok = (rth >= 380) & (self.seg >= 0)                  # full regular session (no early close)
        self.full_ok = (self.T.sum(1) >= 1200) & (self.seg >= 0)     # near-complete Globex session

    def px_close(self, g, h, m):
        return self.C[g, slot(h, m) - 1]

    def px_open(self, g, h, m):
        return self.O[g, slot(h, m)]

    def same_contract(self, a, b):
        return self.seg[a] >= 0 and self.seg[a] == self.seg[b]


def daily_frame(P: Prices) -> pd.DataFrame:
    """One row per session with the prices every hypothesis uses, plus the previous usable RTH session."""
    rows, prev = [], None
    for g in range(P.g.G):
        if not P.rth_ok[g]:
            continue
        p = prev if (prev is not None and prev == g - 1 and P.same_contract(prev, g)) else None   # consecutive session
        rows.append(dict(g=g, day=P.days[g], prev_g=p if p is not None else -1,
                         c1600=P.px_close(g, 16, 0), o0930=P.px_open(g, 9, 30), c1000=P.px_close(g, 10, 0),
                         c1030=P.px_close(g, 10, 30), c1530=P.px_close(g, 15, 30), c1531=P.px_close(g, 15, 31),
                         c0200=P.px_close(g, 2, 0), c0300=P.px_close(g, 3, 0), c1345=P.px_close(g, 13, 45), c1330=P.px_close(g, 13, 30),
                         c0815=P.px_close(g, 8, 15), c1659=P.px_close(g, 16, 59)))
        prev = g
    D = pd.DataFrame(rows).set_index("day")
    pc = D.c1600.shift(1).where(D.prev_g.values == D.g.shift(1).values)
    D["prev_c1600"] = pc
    D["R"] = np.log(D.c1600 / D.prev_c1600)                          # same-contract close-to-close (16:00)
    D["prev_day_ret"] = (np.log(D.c1600 / D.o0930)).shift(1).where(D.prev_c1600.notna())
    # causal conditions known at the previous close: volatility tercile (own history) and 1-year trend
    rv20 = D.R.rolling(20, min_periods=15).std().shift(1).dropna()
    pct = rv20.rolling(252, min_periods=126).apply(lambda x: (x <= x[-1]).mean(), raw=True)      # own trailing history
    lab = pd.cut(pct, [-0.01, 1 / 3, 2 / 3, 1.01], labels=["low", "normal", "high"]).astype(str)
    D["vol_state"] = lab.reindex(D.index).fillna("unclassified").replace("nan", "unclassified")
    # NQ rose over almost every trailing year in 2017-2021, so the M-R1 1-year-trend label has a single class here;
    # the drawdown label (M-R1 drawdown_from_252_high, previous close) is used instead: >= 10% below the high.
    dd = (D.c1600 / D.c1600.rolling(252, min_periods=126).max() - 1).shift(1)
    D["trend_state"] = np.where(dd.isna(), "unclassified", np.where(dd <= -0.10, "drawdown", "near_high"))
    return D


def calendar():
    J = json.load(open(CATALYSTS))
    out = {"FOMC": [], "NFP": [], "CPI": []}
    for c in J["catalysts"]:
        if c["kind"] in out:
            out[c["kind"]].append(pd.Timestamp(c["date"]))
    return out


# ------------------------------------------------------------------ hypotheses
def h02a_rest_of_day(D):
    """H02a (Baltussen et al. 2021, abstract): return from previous close to 15:30 predicts the last 30 minutes.
    Trade at the close of the 15:30 bar (15:31, after the signal is known) in the signal's direction; exit 16:00."""
    d = D[D.prev_c1600.notna()].copy()
    sig = np.log(d.c1530 / d.prev_c1600)
    side = np.sign(sig)
    d["signal"], d["gross_pts"] = sig, side * (d.c1600 - d.c1531)
    d["entry_px"] = d.c1531
    return d[side != 0]


def h08_pre_announcement(D, dates, h, m):
    """H08a/H08b (Lucca & Moench, SR512): 24-hour window from h:m on the previous session to h:m on the release day;
    other sessions' identical windows are the comparison."""
    d = D[D.prev_c1600.notna()].copy()
    prev = D.loc[:, ["g"]].assign(px=D[f"c{h:02d}{m:02d}"])
    d["start"] = prev.px.shift(1).reindex(d.index)
    d = d[d.start.notna()]
    d["ret"] = np.log(d[f"c{h:02d}{m:02d}"] / d.start)
    d["gross_pts"] = d[f"c{h:02d}{m:02d}"] - d.start
    d["event"] = d.index.isin(pd.DatetimeIndex(dates))
    d["entry_px"] = d.start
    return d


def h09_announcement_day(D, dates):
    """H09 (Savor & Wilson 2013, abstract): close-to-close return on scheduled announcement days vs other days."""
    d = D[D.R.notna()].copy()
    d["event"] = d.index.isin(pd.DatetimeIndex(dates))
    d["ret"], d["gross_pts"], d["entry_px"] = d.R, d.c1600 - d.prev_c1600, d.prev_c1600
    return d


def h15_night_day(D):
    """H15a/b (Cliff, Cooper & Gulen 2008, abstract): night (16:00 close -> 09:30 open) vs day (09:30 -> 16:00);
    the first trading hour declines."""
    d = D[D.prev_c1600.notna()].copy()
    d["night"] = np.log(d.o0930 / d.prev_c1600)
    d["day_r"] = np.log(d.c1600 / d.o0930)
    d["first_hour"] = np.log(d.c1030 / d.o0930)
    d["gross_pts"], d["entry_px"] = d.o0930 - d.prev_c1600, d.prev_c1600            # long every night
    return d


def h16_european_open(D):
    """H16a/b (Boyarchenko, Larsen & Whelan, SR917): 02:00-03:00 ET return is positive; larger after a sell-off in
    the preceding U.S. session (proxy: previous regular-session return < 0; the paper uses closing order imbalance)."""
    d = D[D.prev_c1600.notna()].copy()
    d["ret"] = np.log(d.c0300 / d.c0200)
    d["gross_pts"], d["entry_px"] = d.c0300 - d.c0200, d.c0200
    d["selloff"] = d.prev_day_ret < 0
    return d[d.prev_day_ret.notna()]


def monthly(D):
    d = D[D.R.notna()]
    m = d.R.groupby(d.index.to_period("M"))
    out = pd.DataFrame(dict(ret=m.sum(), rv=m.apply(lambda x: float((x ** 2).sum())), n=m.size()))
    return out[out.n >= 10]          # roll windows are excluded sessions: a roll month keeps ~13 days (deviation)


def h20_vol_managed(D):
    """H20 (Moreira & Muir 2017, abstract): take less risk when volatility is high. ASSUMED form (text unavailable):
    weight_t = c / RV_{t-1}, RV = sum of squared daily returns in the previous month; c sets equal full-sample volatility
    (a level choice that leaves the Sharpe ratio unchanged). Sensitivity: c / sqrt(RV_{t-1})."""
    m = monthly(D)
    m["rv_prev"] = m.rv.shift(1)
    m = m[m.rv_prev.notna()].copy()
    for name, w in (("inv_var", 1 / m.rv_prev), ("inv_vol", 1 / np.sqrt(m.rv_prev))):
        raw = w * m.ret
        k = m.ret.std() / raw.std()
        m[name], m["w_" + name] = raw * k, w * k
    return m


def h04_h05_trend(D):
    """H04 (MOP 2012, AQR abstract): sign of past 12-month return -> next month. H05 (Hurst et al. 2017, text): equal
    blend of 1-, 3-, 12-month signs, scaled to 10% annual ex-ante vol from rolling 36 months of monthly returns."""
    m = monthly(D)
    r = m.ret
    s1, s3, s12 = np.sign(r), np.sign(r.rolling(3).sum()), np.sign(r.rolling(12).sum())
    m["pos_h04"] = s12.shift(1)
    blend = (s1 + s3 + s12) / 3
    vol = r.rolling(36).std() * math.sqrt(12)
    m["pos_h05"] = (blend * (0.10 / vol)).shift(1)
    m["h04"], m["h05"] = m.pos_h04 * r, m.pos_h05 * r
    return m


# ------------------------------------------------------------------ H23: realized-volatility forecasting (ABDL 2003)
def daily_rv(P: Prices) -> pd.DataFrame:
    """30-minute log returns over the Globex session (18:00 -> 17:00 ET; ABDL used 30-minute returns), session close
    16:59; daily return close-to-close between consecutive usable sessions on one contract."""
    marks = np.arange(0, NS + 1, 30)
    rows, prev = [], None
    for g in range(P.g.G):
        if not P.full_ok[g]:
            prev = None
            continue
        c = np.r_[P.O[g, 0], P.C[g, marks[1:] - 1]]
        rv = float(np.sum(np.diff(np.log(c)) ** 2))
        close = P.C[g, NS - 1]
        r = math.log(close / P.C[prev, NS - 1]) if prev is not None and P.same_contract(prev, g) else np.nan
        rows.append(dict(day=P.days[g], rv=rv, r=r))
        prev = g
    return pd.DataFrame(rows).set_index("day")


def frac_weights(d, k):
    w = [1.0]
    for j in range(1, k):
        w.append(w[-1] * (j - 1 - d) / j)
    return np.array(w)                                                # (1-L)^d = sum w_j L^j


def gph_d(y, power=0.5):
    """Log-periodogram (GPH) estimate of the fractional order d on the estimation sample (ABDL estimated d on theirs)."""
    y = np.asarray(y) - np.mean(y)
    n = len(y)
    m = int(n ** power)
    f = np.fft.rfft(y)
    I = (np.abs(f[1:m + 1]) ** 2) / (2 * np.pi * n)
    lam = 2 * np.pi * np.arange(1, m + 1) / n
    X = -2 * np.log(2 * np.sin(lam / 2))
    return float(np.polyfit(X, np.log(I), 1)[0])


def lm_forecasts(y, n_est, d, p=5, k=1000):
    """Long-memory AR(p) on fractionally differenced (y - mu); parameters estimated on the first n_est points only.
    Returns one-step-ahead forecasts of y for t >= n_est and the residual variance."""
    y = np.asarray(y, float)
    mu = y[:n_est].mean()
    w = frac_weights(d, k)
    z = y - mu
    x = np.array([np.dot(w[:min(k, t + 1)], z[t::-1][:min(k, t + 1)]) for t in range(len(y))])
    X = np.column_stack([x[p - 1 - j:n_est - 1 - j] for j in range(p)])
    a, *_ = np.linalg.lstsq(np.c_[np.ones(len(X)), X], x[p:n_est], rcond=None)
    s2 = float(np.var(x[p:n_est] - np.c_[np.ones(len(X)), X] @ a))
    out = np.full(len(y), np.nan)
    for t in range(n_est - 1, len(y) - 1):
        xhat = a[0] + np.dot(a[1:], x[t:t - p:-1])
        hist = z[t::-1][:k - 1]
        out[t + 1] = mu + xhat - np.dot(w[1:1 + len(hist)], hist)
    return out, s2


def garch_forecasts(r, n_est):
    """GARCH(1,1) by Gaussian quasi-ML on the estimation sample; one-step variance forecasts afterwards."""
    r = np.asarray(r, float) - np.nanmean(r[:n_est])
    def path(par, rr):
        w, a, b = par
        h = np.empty(len(rr)); h[0] = np.var(rr[:n_est])
        for t in range(1, len(rr)):
            h[t] = w + a * rr[t - 1] ** 2 + b * h[t - 1]
        return h
    def nll(par):
        w, a, b = par
        if w <= 0 or a < 0 or b < 0 or a + b >= 0.999:
            return 1e10
        h = path(par, r[:n_est])
        return 0.5 * np.sum(np.log(h) + r[:n_est] ** 2 / h)
    v0 = np.var(r[:n_est])
    par = optimize.minimize(nll, [v0 * 0.05, 0.08, 0.9], method="Nelder-Mead", options=dict(maxiter=4000, xatol=1e-10, fatol=1e-10)).x
    h = path(par, r)
    return np.r_[np.nan, h[1:]], par                                   # h[t] uses information up to t-1


def h23_volatility(P: Prices, split=pd.Timestamp("2020-01-01")):
    V = daily_rv(P)
    V = V[V.r.notna()]
    n_est = int((V.index < split).sum())
    y = np.log(np.sqrt(V.rv.values))                                    # log realized standard deviation
    absr = np.log(np.abs(V.r.values) + 1e-6)
    d_hat = gph_d(y[:n_est])
    out = pd.DataFrame(index=V.index, data=dict(rv=V.rv, r=V.r))
    for name, d in (("VAR_RV", d_hat), ("VAR_RV_d0401", 0.401)):
        f, s2 = lm_forecasts(y, n_est, d)
        out[name] = np.exp(2 * f + 2 * s2)                             # variance forecast (lognormal correction)
    f, s2 = lm_forecasts(absr, n_est, d_hat)
    out["VAR_ABS"] = np.exp(2 * (f + NEG_ELOG_ABS_Z))                      # E log|r| = log sd + E log|Z| under normality (ASSUMED)
    out["GARCH"], garch_par = garch_forecasts(V.r.values, n_est)
    rm = np.empty(len(V)); rm[0] = np.var(V.r.values[:20])
    for t in range(1, len(V)):
        rm[t] = 0.94 * rm[t - 1] + 0.06 * V.r.values[t - 1] ** 2       # RiskMetrics (J.P. Morgan 1996, lambda 0.94)
    out["RiskMetrics"] = rm
    return out.iloc[n_est:], dict(d_hat=d_hat, garch=list(map(float, garch_par)), n_est=n_est, n_oos=len(V) - n_est)


# ------------------------------------------------------------------ evaluation helpers
def boot_diff(x, mask, b=B, seed=7):
    """Mean of x where mask minus mean where ~mask, with a stationary block bootstrap over days (keeps the mix)."""
    x, mask = np.asarray(x, float), np.asarray(mask, bool)
    ok = np.isfinite(x)
    x, mask = x[ok], mask[ok]
    rng = np.random.default_rng(seed)
    idx = MR.stationary_bootstrap_idx(len(x), 10, rng, b)
    xs, ms = x[idx], mask[idx]
    with np.errstate(invalid="ignore"):
        bs = (np.where(ms, xs, 0).sum(1) / ms.sum(1)) - (np.where(~ms, xs, 0).sum(1) / (~ms).sum(1))
    bs = bs[np.isfinite(bs)]
    est = x[mask].mean() - x[~mask].mean()
    return dict(n_event=int(mask.sum()), n_other=int((~mask).sum()), est=float(est), lo=float(np.quantile(bs, .025)),
                hi=float(np.quantile(bs, .975)), p_gt0=float((bs <= 0).mean()), p_lt0=float((bs >= 0).mean()))


def trade_stats(t: pd.DataFrame, per_year: float | None = None):
    """t: one row per trade with gross_pts and entry_px. Costs: one NQ round trip per trade."""
    g = t.gross_pts.values
    out = dict(n=int(len(g)), gross_pts=MR.boot_mean(g, B), gross_bp_mean=float(np.mean(g / t.entry_px.values) * 1e4))
    for k, c in COST_PTS.items():
        net = g - c
        eq = np.cumsum(net)
        out[f"net_{k}"] = dict(**MR.boot_mean(net, B), win_rate=float((net > 0).mean()),
                               max_dd_pts=float((eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min()),
                               worst_trade_pts=float(net.min()), total_pts=float(net.sum()))
    yrs = (t.index.max() - t.index.min()).days / 365.25
    sd = np.std(g - COST_PTS["base"], ddof=1)
    out["sharpe_net_base_annual"] = float((np.mean(g) - COST_PTS["base"]) / sd * math.sqrt(len(g) / yrs)) if sd > 0 else None
    out["break_even_cost_pts"] = float(np.mean(g))
    out["extra_ticks"] = {f"+{x}": float(np.mean(g) - COST_PTS["base"] - x * 2 * TICK) for x in (1, 2, 3)}
    out["by_year_net_base"] = {int(y): round(float(v), 3) for y, v in (pd.Series(g - COST_PTS["base"], index=t.index)
                                                                       .groupby(t.index.year).mean().items())}
    return out


def by_condition(x: pd.Series, D: pd.DataFrame):
    out = {}
    for col in ("vol_state", "trend_state"):
        lab = D[col].reindex(x.index)
        out[col] = {str(k): dict(n=int((lab == k).sum()), mean_bp=round(float(x[lab == k].mean() * 1e4), 3))
                    for k in sorted(lab.dropna().unique())}
    return out


def mz(real_var, fc_var):
    """Mincer-Zarnowitz: realized std on forecast std (ABDL eq. 17 form): R2, intercept, slope."""
    y, x = np.sqrt(real_var), np.sqrt(fc_var)
    ok = np.isfinite(y) & np.isfinite(x)
    X = np.c_[np.ones(ok.sum()), x[ok]]
    b, *_ = np.linalg.lstsq(X, y[ok], rcond=None)
    res = y[ok] - X @ b
    return dict(r2=float(1 - res.var() / y[ok].var()), b0=float(b[0]), b1=float(b[1]), n=int(ok.sum()))


def qlike(real, fc):
    return real / fc - np.log(real / fc) - 1
