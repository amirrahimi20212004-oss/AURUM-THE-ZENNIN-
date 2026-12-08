"""Point-in-time market environment, one row per DEV session, every feature tagged with the minute it becomes known.

avail_min = minutes after 09:30 ET on the session date at which the feature is first known (0 = at the open, from data
up to the previous close or the overnight session; negative = known in advance, e.g. calendars). A feature may label a
trade only if avail_min <= the trade's entry_min (`attach` enforces this and raises LeakageError otherwise).

Sources reused: EX1 features (regime/features.py, frozen decision times), M-R1 condition definitions (vol_state,
long_trend, drawdown), the full-session grid (onz_data), the FOMC/NFP/CPI calendar (onz/catalysts.json), and the
CME roll dates verified in e1/cme_rebuild.json.
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import guard

ROOT = guard.ROOT
TM = ROOT / "research/two_model"
KNOWN_IN_ADVANCE = -10_000

# Columns that describe the outcome side of a session or trade; never usable as conditions.
HINDSIGHT = {"day_range_rel", "day_eff", "close_loc", "net_pts", "net_R", "gross_pts", "exit_px", "exit_min", "exit_ts",
             "exit_reason", "ret15_u", "ret30_u", "ret60_u", "ret120_u", "ret240_u", "ret1380_u", "mfe60_u", "mae60_u",
             "mfe240_u", "mae240_u", "mfe1380_u", "mae1380_u", "hold_min"}


class LeakageError(RuntimeError):
    pass


@dataclass(frozen=True)
class Feature:
    name: str
    avail_min: int
    source: str
    description: str


CATALOGUE: dict[str, Feature] = {}


def _reg(name, avail, source, desc):
    if name in HINDSIGHT:
        raise LeakageError(f"{name} is an outcome-side field")
    CATALOGUE[name] = Feature(name, avail, source, desc)


# ---------------------------------------------------------------- EX1 features (frozen decision times)
def _ex1_features():
    sys.path.insert(0, str(TM / "regime"))
    import features as FT  # noqa: E402
    F = guard.read_csv(TM / "regime/features_dev.csv", date_col="day")
    F["session_date"] = F.day.astype(str).str[:10]
    for k, (tau, desc) in FT.FEATURES.items():
        _reg(k, int(tau), "regime/features.py (EX1, frozen)", desc)
    return F.set_index("session_date")[list(FT.FEATURES)]


# ---------------------------------------------------------------- daily conditions from the CME RTH grid
def contract_change_sessions(days: pd.DatetimeIndex) -> np.ndarray:
    """True for the first DEV session on a new contract (Databento NQ.c.0 rolls on the Sunday after expiry)."""
    J = json.load(open(guard.check_path(TM / "e1/cme_rebuild.json")))
    first_new = [pd.Timestamp(r["first_day_new"]) for r in J["1_roll"]["rolls"]]
    out = np.zeros(len(days), bool)
    for f in first_new:
        i = days.searchsorted(f)
        if i < len(days):
            out[i] = True
    return out


def _daily_conditions(m):
    days = pd.DatetimeIndex(m.days)
    close = m.C[:, -1]
    chg = contract_change_sessions(days)
    lr = np.r_[np.nan, np.diff(np.log(close))]
    gapdays = np.r_[True, (days[1:] - days[:-1]).days > 4]
    lr[chg | gapdays] = np.nan                                         # never across contracts or long gaps
    idx = np.exp(np.nancumsum(np.nan_to_num(lr)))                      # back-adjusted chain (cross-roll move = 0)
    s = pd.Series(idx, index=days)
    r = pd.Series(lr, index=days)
    out = pd.DataFrame(index=days)
    sh = lambda x: x.shift(1)                                          # known at today's open = up to yesterday
    out["ret_prev"] = sh(r)
    for k in (5, 20, 60, 252):
        out[f"ret{k}"] = sh(np.log(s / s.shift(k)))
    out["dd252"] = sh(s / s.rolling(252, min_periods=126).max() - 1)
    rv20 = r.rolling(20, min_periods=15).std()
    pct = rv20.rolling(252, min_periods=126).apply(lambda x: (x <= x[-1]).mean(), raw=True)
    out["rv20_pct"] = sh(pct)
    out["vol_state"] = np.where(out.rv20_pct.isna(), "insufficient_history",
                                np.where(out.rv20_pct < 1 / 3, "low", np.where(out.rv20_pct > 2 / 3, "high", "normal")))
    out["long_trend"] = np.where(out.ret252.isna(), "insufficient_history", np.where(out.ret252 > 0, "up", "down"))
    rng = pd.Series(m.rth_high - m.rth_low, index=days)
    out["prev_range_rel"] = sh(rng / pd.Series(m.med20_range, index=days))
    out["post_roll5"] = pd.Series(chg, index=days).rolling(5, min_periods=1).max().astype(bool).values
    for k, d in (("ret_prev", "previous RTH close-to-close log return"), ("ret5", "5-session return"),
                 ("ret20", "20-session return"), ("ret60", "60-session return"), ("ret252", "252-session return"),
                 ("dd252", "drawdown from 252-session high (M-R1 drawdown_from_252_high)"),
                 ("rv20_pct", "20-session daily-return volatility percentile over 252 sessions (M-R1)"),
                 ("vol_state", "M-R1 vol_state: low < 1/3 <= normal <= 2/3 < high"),
                 ("long_trend", "M-R1 long_trend: sign of 252-session return"),
                 ("prev_range_rel", "previous RTH range / prior-20 median range")):
        _reg(k, 0, "CME RTH grid (previous close)", d)
    _reg("post_roll5", KNOWN_IN_ADVANCE, "roll calendar", "within the first 5 sessions of a new contract")
    out.index = out.index.strftime("%Y-%m-%d")
    return out


# ---------------------------------------------------------------- overnight session (full Globex grid)
def _overnight():
    sys.path.insert(0, str(TM / "onz"))
    import onz_data as OD  # noqa: E402
    g = OD.build()
    NS = OD.NS
    C, O = g.C.reshape(g.G, NS), g.O.reshape(g.G, NS)
    days = pd.DatetimeIndex(g.days)
    sl = lambda h, mm: ((h * 60 + mm) - 1080) % 1440
    ok = g.seg >= 0
    asia = np.log(C[:, sl(2, 0) - 1] / O[:, 0])
    europe = np.log(O[:, sl(9, 30)] / C[:, sl(2, 0) - 1])
    out = pd.DataFrame(dict(ret_asia=np.where(ok, asia, np.nan), ret_europe=np.where(ok, europe, np.nan)),
                       index=days.strftime("%Y-%m-%d"))
    _reg("ret_asia", 0, "onz full-session grid", "18:00 -> 02:00 ET return")
    _reg("ret_europe", 0, "onz full-session grid", "02:00 -> 09:30 ET return")
    return out


# ---------------------------------------------------------------- calendar (known in advance)
def third_friday(y, mth):
    d = pd.Timestamp(y, mth, 15)
    return d + pd.Timedelta(days=(4 - d.weekday()) % 7)


def _calendar(dates: pd.DatetimeIndex):
    J = json.load(open(guard.check_path(TM / "onz/catalysts.json")))
    kinds = {k: set() for k in ("FOMC", "NFP", "CPI")}
    for c in J["catalysts"]:
        if c["kind"] in kinds:
            kinds[c["kind"]].add(pd.Timestamp(c["date"]))
    out = pd.DataFrame(index=dates)
    out["fomc_day"] = dates.isin(kinds["FOMC"])
    out["nfp_day"] = dates.isin(kinds["NFP"])
    out["cpi_day"] = dates.isin(kinds["CPI"])
    out["release_0830"] = out.nfp_day | out.cpi_day
    out["any_release"] = out.release_0830 | out.fomc_day
    tf = {third_friday(y, mth) for y in range(2017, 2022) for mth in range(1, 13)}
    out["opex_fri"] = dates.isin(tf)
    out["opex_week"] = [any(0 <= (f - d).days <= 4 for f in tf) for d in dates]
    per = dates.to_period("M")
    s = pd.Series(np.arange(len(dates)), index=dates)
    rank = s.groupby(per).rank(method="first")
    size = s.groupby(per).transform("size")
    out["month_end2"] = (size - rank < 2).values
    out["month_start2"] = (rank <= 2).values
    for k, d in (("fomc_day", "scheduled FOMC statement day"), ("nfp_day", "NFP release day"),
                 ("cpi_day", "CPI release day"), ("release_0830", "NFP or CPI at 08:30"), ("any_release", "FOMC, NFP or CPI"),
                 ("opex_fri", "monthly equity options expiry (third Friday)"), ("opex_week", "week ending in options expiry"),
                 ("month_end2", "last two sessions of the month"), ("month_start2", "first two sessions of the month")):
        _reg(k, KNOWN_IN_ADVANCE, "calendar", d)
    out.index = dates.strftime("%Y-%m-%d")
    return out


def build() -> pd.DataFrame:
    """Environment table (index: session_date 'YYYY-MM-DD'), DEV sessions of the CME grid only."""
    CATALOGUE.clear()
    m = guard.cme_market_dev()
    env = _daily_conditions(m).join(_ex1_features(), how="left").join(_overnight(), how="left")
    env = env.join(_calendar(pd.DatetimeIndex(env.index)), how="left")
    guard.assert_dev_dates(env.index, "environment")
    return env


def attach(trades: pd.DataFrame, env: pd.DataFrame, features: list[str]) -> pd.DataFrame:
    """Label trades with environment features, refusing any feature not yet known at the trade's entry."""
    for f in features:
        if f in HINDSIGHT:
            raise LeakageError(f"{f} is an outcome-side field")
        if f not in CATALOGUE:
            raise LeakageError(f"{f} has no availability record")
        late = trades.entry_min.values < CATALOGUE[f].avail_min
        if late.any():
            raise LeakageError(f"{f} known at minute {CATALOGUE[f].avail_min} but {int(late.sum())} trades enter earlier")
    return trades.join(env[features], on="session_date")
