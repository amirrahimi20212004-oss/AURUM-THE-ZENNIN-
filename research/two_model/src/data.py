"""Load and prepare LSE NASDAQ100 continuous 1m futures bars (causal, ET-sessioned)."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path("/home/user/aurum_data/raw")
FILES = ["NQ_1m_2017_2021.parquet", "NQ_1m_2022_2026.parquet"]
ET = "America/New_York"


def load_raw() -> pd.DataFrame:
    d = pd.concat([pd.read_parquet(RAW / f) for f in FILES], ignore_index=True)
    d = d.sort_values("time").drop_duplicates("time", keep="first").reset_index(drop=True)
    d["time_et"] = d["time"].dt.tz_convert(ET)
    return d


def integrity_report(d: pd.DataFrame) -> dict:
    bad_ohlc = ((d.high < d[["open", "close"]].max(axis=1)) | (d.low > d[["open", "close"]].min(axis=1))
                | (d.high < d.low)).sum()
    dt = d["time"].diff().dt.total_seconds()
    return dict(rows=len(d), first=str(d.time.iloc[0]), last=str(d.time.iloc[-1]),
                bad_ohlc=int(bad_ohlc), nonpositive=int((d[["open", "high", "low", "close"]] <= 0).any(axis=1).sum()),
                zero_volume=int((d.volume <= 0).sum()), off_tick=int(((d[["open", "high", "low", "close"]] * 4) % 1 != 0).any(axis=1).sum()),
                gaps_gt_1m_intrasession=int(((dt > 60) & (dt < 3600)).sum()))


def second_thursday(year: int, month: int) -> pd.Timestamp:
    first = pd.Timestamp(year=year, month=month, day=1)
    offset = (3 - first.weekday()) % 7
    return first + pd.Timedelta(days=offset + 7)


def roll_dates(start_year=2017, end_year=2026) -> list[pd.Timestamp]:
    return [second_thursday(y, m) for y in range(start_year, end_year + 1) for m in (3, 6, 9, 12)]


def add_sessions(d: pd.DataFrame) -> pd.DataFrame:
    t = d["time_et"]
    d["date_et"] = t.dt.tz_localize(None).dt.normalize()
    d["mins"] = t.dt.hour * 60 + t.dt.minute
    d["rth"] = (d.mins >= 570) & (d.mins < 960)
    # Globex trading day: bars at/after 18:00 ET belong to the next calendar trading day
    gd = d["date_et"] + pd.to_timedelta((d.mins >= 1080).astype(int), unit="D")
    d["gday"] = gd
    return d
