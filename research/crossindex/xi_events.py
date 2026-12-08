"""PSP / SMT event detection (Stage 0; definitions per PSP_SMT_DESIGN_AUDIT.md §2 + STAGE0_DESIGN_CORRECTIONS.md).

Only same-hour and previous-hour information is used. Nothing here computes a forward return.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

ET = "America/New_York"
MIN_BARS = 50                          # valid hour: >= 50 of 60 one-minute bars in BOTH instruments
RTH_SIGNAL_HOURS = range(9, 14)        # primary: PSP hour t in 09..13 ET, so t+1 <= 14 and the outcome hour t+2 <= 15


def hourly(min_df: pd.DataFrame) -> pd.DataFrame:
    """min_df: columns time (UTC), open, high, low, close. Returns clock-hour candles on the ET clock with bar counts.
    Trading day = ET date of (time + 6 h) (18:00 ET boundary)."""
    t = pd.to_datetime(min_df["time"], utc=True).dt.tz_convert(ET)
    d = min_df.assign(et=t, hour_start=t.dt.floor("h"))
    g = d.groupby("hour_start", sort=True)
    H = pd.DataFrame(dict(open=g.open.first(), high=g.high.max(), low=g.low.min(), close=g.close.last(), n_bars=g.close.size()))
    H["tday"] = (H.index + pd.Timedelta(hours=6)).tz_localize(None).normalize()
    return H


def pair(hq: pd.DataFrame, he: pd.DataFrame, roll_hours: set | None = None) -> pd.DataFrame:
    """Align NQ (hq) and ES (he) hourly candles; validity, colour, breaks. roll_hours: hour starts to exclude."""
    idx = hq.index.union(he.index)
    P = pd.concat({"N": hq.reindex(idx), "E": he.reindex(idx)}, axis=1)
    P["valid"] = (P[("N", "n_bars")] >= MIN_BARS) & (P[("E", "n_bars")] >= MIN_BARS)
    if roll_hours:
        P.loc[P.index.isin(roll_hours), "valid"] = False
    for k in ("N", "E"):
        P[(k, "colour")] = np.sign(P[(k, "close")] - P[(k, "open")])            # +1 bull, -1 bear, 0 doji
    # previous VALID hour in the same trading day and exactly one hour earlier (immediately consecutive)
    tday = P[("N", "tday")].fillna(P[("E", "tday")])
    prev_ok = P["valid"] & P["valid"].shift(1, fill_value=False) & (pd.Series(P.index, index=P.index).diff() == pd.Timedelta(hours=1)) \
        & (tday == tday.shift(1))
    P["prev_ok"] = prev_ok
    for k in ("N", "E"):
        P[(k, "brk_low")] = P[(k, "low")] < P[(k, "low")].shift(1)                 # strict; equality = protected
        P[(k, "brk_high")] = P[(k, "high")] > P[(k, "high")].shift(1)
        P[(k, "eq_low")] = P[(k, "low")] == P[(k, "low")].shift(1)
        P[(k, "eq_high")] = P[(k, "high")] == P[(k, "high")].shift(1)
    P.columns = [c if isinstance(c, str) else f"{c[0]}_{c[1]}" if c[1] else c[0] for c in P.columns]
    return P


def signals(P: pd.DataFrame) -> pd.DataFrame:
    """PSP, SMT and combined-aligned flags; strong index codes: 'N' or 'E'."""
    S = pd.DataFrame(index=P.index)
    nc, ec = P["N_colour"], P["E_colour"]
    S["doji_any"] = P["valid"] & ((nc == 0) | (ec == 0))
    S["psp"] = P["valid"] & (nc * ec == -1)
    S["psp_strong"] = np.where(S.psp, np.where(nc > 0, "N", "E"), None)
    ok = P["prev_ok"]
    lowx = P["N_brk_low"] != P["E_brk_low"]                 # exactly one breaks its low
    highx = P["N_brk_high"] != P["E_brk_high"]
    # strong index: on the low side the one that PROTECTED its low; on the high side the one that MADE the break
    s_low = pd.Series(np.where(P["N_brk_low"], "E", "N"), index=P.index)
    s_high = pd.Series(np.where(P["N_brk_high"], "N", "E"), index=P.index)
    both = ok & lowx & highx
    agree = both & (s_low == s_high)                        # both sides name the same strong index -> valid SMT
    S["outside_ambiguous"] = both & ~agree                  # the two sides name different strong indices -> excluded
    S["smt_low"] = ok & lowx & (~highx | agree)
    S["smt_high"] = ok & highx & (~lowx | agree)
    S["smt_two_sided"] = agree
    S["smt"] = (S.smt_low | S.smt_high) & ~S.outside_ambiguous
    S["smt_strong"] = np.where(S.smt, np.where(lowx & S.smt_low, s_low, s_high), None)
    S["eq_low_any"] = ok & (P["N_eq_low"] | P["E_eq_low"])
    S["eq_high_any"] = ok & (P["N_eq_high"] | P["E_eq_high"])
    # combined: PSP at t and SMT at t+1, immediately consecutive (prev_ok at t+1), same strong index
    nxt = S.shift(-1)
    consecutive = P["prev_ok"].shift(-1, fill_value=False)
    S["combined"] = S.psp & consecutive & nxt["smt"].fillna(False).astype(bool)
    S["combined_aligned"] = S.combined & (S.psp_strong == nxt["smt_strong"])
    S["combined_strong"] = np.where(S.combined_aligned, S.psp_strong, None)
    hr = pd.DatetimeIndex(S.index).hour
    S["rth_primary_window"] = np.isin(hr, list(RTH_SIGNAL_HOURS))
    return S
