"""MMF data layer: CME NQ.FUT 1-minute bars -> one row per session with every target, feature and model input.

Frozen definitions: MMF_PROPOSAL.md v1.0 + MMF_AMENDMENT_1.md; timing in mmf_spec.py. Shared bar handling in
research/joint/jdata.py (calendar front, trading day). EX1 features via research/two_model/regime/features.py on an
engine.Market grid, exactly as on DEV. Nothing here reads an outcome to make a choice.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in ("research/joint", "research/two_model/src", "research/two_model/regime"):
    if str(ROOT / p) not in sys.path:
        sys.path.insert(0, str(ROOT / p))
import jdata as J  # noqa: E402
import data as ENGDATA  # noqa: E402  (research/two_model/src/data.py: add_sessions)
import engine as EN  # noqa: E402
import features as FT  # noqa: E402

ET = "America/New_York"
K10, K_EXIT, MKT_MIN = 29, 385, 356         # 10:00 price = close of 09:59 bar; 15:55 bar open; 356 minutes
DEGRADED = {"2014-06-11", "2014-06-12", "2014-06-13", "2014-06-15", "2014-09-22", "2014-09-23", "2014-09-24", "2014-09-25"}
FEATS = ["vol_exp", "or_width", "relvol30", "gap"]


def second_thursday(y, m):
    d = pd.Timestamp(y, m, 1)
    return d + pd.Timedelta(days=(3 - d.weekday()) % 7 + 7)


def roll_window(days: pd.DatetimeIndex) -> np.ndarray:
    m = np.zeros(len(days), bool)
    for y in sorted(set(days.year)):
        for mo in (3, 6, 9, 12):
            rd = second_thursday(y, mo)
            m |= (days >= rd - pd.Timedelta(days=1)) & (days <= rd + pd.Timedelta(days=8))
    return m


def build_market(min_df: pd.DataFrame):
    """Calendar-front minutes -> engine.Market; session flags re-derived for 2010-2016 (the engine hard-codes 2017+)."""
    fronts = J.calendar_front(min_df)
    fm = J.front_minutes(min_df, fronts)
    fm["time_et"] = fm.time.dt.tz_convert(ET)
    m = EN.Market(ENGDATA.add_sessions(fm))
    days = pd.DatetimeIndex(m.days)
    fr = fronts.set_index("day")
    change = fr.contract_change.reindex(days).fillna(False).values.astype(bool)
    same_prev = np.r_[False, fr.front.reindex(days).values[1:] == fr.front.reindex(days).values[:-1]]
    m.prev_ok = m.prev_ok & same_prev & ~change                     # E1 rule: no prior-day level across contracts
    m.roll_excluded = roll_window(days)
    degraded = np.array([str(d.date()) in DEGRADED for d in days])
    m.tradeable = (~m.roll_excluded) & m.prev_ok & ~np.isnan(m.med20_range) & ~degraded
    m.split = np.array(["MMF2010"] * m.S, dtype=object)
    m.front = fr.front.reindex(days).values
    return m, fronts, fm


def full_session_rv(fm: pd.DataFrame, days: pd.DatetimeIndex, end_hhmm=(16, 0)) -> pd.Series:
    """RV of 30-minute log returns from the 18:00 ET open of trading day d (Sunday for Monday sessions) to `end_hhmm`
    ET on d: 44 returns to 16:00. Price at a mark = the close of the last minute bar COMPLETE by the mark (a bar
    starting at t ends at t + 1 min); the first price is the session's first open."""
    fm = fm.copy()
    fm["day"] = J.trading_day(fm.time)
    want = set(days)
    out = {}
    for d, g in fm.groupby("day", sort=True):
        if d not in want:
            continue
        t1 = pd.Timestamp(f"{d.date()} {end_hhmm[0]:02d}:{end_hhmm[1]:02d}").tz_localize(ET)
        tet = g.time.dt.tz_convert(ET)
        g, tet = g[tet < t1], tet[tet < t1]
        if len(g) < 200:
            continue
        marks = pd.date_range(tet.iloc[0].floor("30min") + pd.Timedelta(minutes=30), t1, freq="30min")
        ends = (tet + pd.Timedelta(minutes=1)).values
        idx = np.searchsorted(ends, marks.values, side="right") - 1
        px = np.r_[g.open.iloc[0], g.close.values[idx[idx >= 0]]]
        r = np.diff(np.log(px))
        out[d] = float(np.sum(r ** 2)) if len(r) >= 20 else np.nan
    return pd.Series(out, dtype=float).reindex(days)


def panel(min_df: pd.DataFrame) -> pd.DataFrame:
    m, fronts, fm = build_market(min_df)
    days = pd.DatetimeIndex(m.days)
    f, _ = FT.compute(m)
    O, H, L, C = m.O, m.H, m.L, m.C
    S = m.S
    prev_close = np.r_[np.nan, C[:-1, -1]]
    r1 = np.where(m.prev_ok, np.log(C[:, -1] / prev_close), np.nan)
    p5 = C[:, K10::5][:, :73]                                           # 10:00, 10:05, ..., 16:00 (C[389] = 16:00)
    rv_t2 = np.sum(np.diff(np.log(p5), axis=1) ** 2, axis=1)
    rv_t2_1m = np.sum(np.diff(np.log(C[:, K10:]), axis=1) ** 2, axis=1)
    lr_t3 = np.log(H[:, K10 + 1:].max(1) / L[:, K10 + 1:].min(1))
    move4 = np.log(O[:, K_EXIT] / C[:, K10])
    sigma_base = f.rv20.values * math.sqrt(MKT_MIN)
    P = pd.DataFrame(dict(day=days, prev_day=np.r_[pd.NaT, days[:-1]], front=m.front, prev_ok=m.prev_ok,
                          roll_window=m.roll_excluded, eligible=m.tradeable, price10=C[:, K10],
                          r1=r1, r2=r1 ** 2, rv_t2=rv_t2, rv_t2_1m=rv_t2_1m, lr_t3=lr_t3, move4=move4,
                          sigma_base=sigma_base), index=np.arange(S))
    for thr in (1.5, 2.0, 2.5):
        P[f"event_{thr}"] = (np.abs(move4) >= thr * sigma_base).astype(float)
    P["rvA"] = full_session_rv(fm, days).values                         # H23 T1 input: 18:00 (d-1) -> 16:00 (d)
    for c in ("rv20", "vol_exp", "gap", "or_width", "relvol30"):
        P[c] = f[c].values
    P["r2_floor"] = np.maximum(P.r2, (EN.TICK / C[:, -1]) ** 2)         # T1 proxy floor: one tick (log r^2 defined)
    P.loc[P.r1.isna(), "r2_floor"] = np.nan
    return P.set_index("day")
