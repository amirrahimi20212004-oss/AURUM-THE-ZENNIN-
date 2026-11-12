"""Shared data layer for the joint MMF + M-R2 validation on CME NQ 2010-2016 (NQ.FUT ohlcv-1m, every outright).

This is the ONLY code both studies share. It turns raw 1-minute bars into
  * M-R2's hourly bars (exactly the columns mr2.prepare_bars expects: ts = UTC bar START, symbol, OHLCV);
  * MMF's calendar-front 1-minute series (the rule Databento NQ.c.0 uses, verified on DEV in e1/cme_rebuild.json:
    the expiring contract stays front through its expiry Friday; the next contract is front from the next session),
    with contract-change sessions flagged so no return or feature spans two contracts.
It reads no outcome, writes nothing, and imports neither study's code.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

ET = "America/New_York"
OUTRIGHT = r"NQ[HMUZ]\d"


def contract_expiry(symbol: str) -> pd.Timestamp:
    """Third Friday of the contract month. Identical to mr2.contract_expiry (tested), copied so the shared layer imports
    neither study."""
    month = "HMUZ".index(symbol[2]) * 3 + 3
    year = 2010 + int(symbol[3])
    assert len(symbol) == 4 and symbol[:2] == "NQ" and 2010 <= year <= 2017, symbol
    d = pd.Timestamp(year=year, month=month, day=1)
    return d + pd.Timedelta(days=(4 - d.weekday()) % 7 + 14)


def trading_day(ts_utc: pd.Series) -> pd.Series:
    """CME trading day: a bar starting at or after 18:00 ET belongs to the next calendar day (M-R2 rule; identical to
    engine.add_sessions' gday rule, tested)."""
    et = ts_utc.dt.tz_convert(ET)
    return (et + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize()


def outrights(min_df: pd.DataFrame) -> pd.DataFrame:
    return min_df[min_df.symbol.str.fullmatch(OUTRIGHT)].copy()


def aggregate_hourly(min_df: pd.DataFrame) -> pd.DataFrame:
    """1-minute -> hourly bars per contract. Hour = the UTC hour containing the minute's START (ET offsets are whole
    hours, so UTC hour boundaries are ET hour boundaries in both EST and EDT). O = first minute's open, H = max high,
    L = min low, C = last minute's close, V = sum of volume. Hours without any minute bar produce no row, exactly like
    an exchange-trade-based hourly bar. Deterministic: rows sorted by (ts, symbol)."""
    m = outrights(min_df).sort_values(["symbol", "ts"])
    m["hour"] = m.ts.dt.floor("h")
    g = m.groupby(["symbol", "hour"], sort=True)
    h = pd.DataFrame(dict(open=g.open.first(), high=g.high.max(), low=g.low.min(), close=g.close.last(),
                          volume=g.volume.sum())).reset_index().rename(columns={"hour": "ts"})
    return h[["ts", "symbol", "open", "high", "low", "close", "volume"]].sort_values(["ts", "symbol"]).reset_index(drop=True)


def calendar_front(min_df: pd.DataFrame) -> pd.DataFrame:
    """Per trading day: the outright with the nearest expiry on or after that day (calendar roll). Returns columns
    day, front, expiry, contract_change (front differs from the previous trading day's front)."""
    m = outrights(min_df)
    m["day"] = trading_day(m.ts)
    syms = sorted(m.symbol.unique())
    exp = {s: contract_expiry(s) for s in syms}
    rows = []
    for d, g in m.groupby("day", sort=True):
        live = [s for s in g.symbol.unique() if exp[s] >= d]
        if not live:
            continue
        f = min(live, key=lambda s: exp[s])
        rows.append(dict(day=d, front=f, expiry=exp[f]))
    out = pd.DataFrame(rows)
    out["contract_change"] = out.front.ne(out.front.shift()) & out.front.shift().notna()
    return out


def front_minutes(min_df: pd.DataFrame, fronts: pd.DataFrame) -> pd.DataFrame:
    """The calendar-front contract's minute bars, in the column layout engine.Market expects."""
    m = outrights(min_df)
    m["day"] = trading_day(m.ts)
    key = fronts.set_index("day").front
    m = m[m.symbol.values == key.reindex(m.day).values]
    out = m.rename(columns={"ts": "time"})[["time", "open", "high", "low", "close", "volume"]].copy()
    out["trades"] = 0
    return out.sort_values("time").reset_index(drop=True)
