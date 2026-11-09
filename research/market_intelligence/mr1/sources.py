"""M-R1 source adapters: cached raw files -> point-in-time facts. No network access here.

Availability rules (each documented; assumptions are tagged in `quality` and listed in ASSUMPTIONS):
* CME NQ 1-min bars (held Databento DEV file): available at bar end + 1 s.
* RTH session calendar: from the two_model CME grid (>= 380 RTH bars; DST via zoneinfo). Exchange calendars are
  published in advance -> available 30 days before the session (ASSUMED_AVAILABILITY).
* ALFRED vintages: the first date a vintage appears = publication date (verified to the day by bisection).
  Release time-of-day is NOT in ALFRED; BLS releases CPI / Employment Situation at 08:30 ET -> published_at =
  08:30 ET, available_at = 08:31 ET (ASSUMED_TIME). The scan-start vintage has unknown publication time ->
  available from the scan start (BASELINE_VINTAGE).
* FOMC: meeting dates from federalreserve.gov historical pages; statement 14:00 ET on the last meeting day
  (ASSUMED_TIME). The schedule is announced well in advance -> available at min(Jan 1 of the year, statement - 28 d)
  (ASSUMED_AVAILABILITY). Statement content (the decision) is not parsed -> payload decision UNAVAILABLE.
* Blocked / unavailable sources -> `source_status.*` facts (quality BLOCKED / UNAVAILABLE), never substituted.
"""
from __future__ import annotations

import hashlib
import json
import pickle
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from pit_store import NS, BarTable, Fact, PITStore, canon

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = HERE.parent / "mr1_data"
RAW = DATA / "raw"
BARS_FILE = Path("/home/user/aurum_data/databento/ohlcv-1m/NQ_c0_ohlcv1m_DEV_20170402_20220101.dbn.zst")
MARKET_PKL = Path("/home/user/aurum_data/market_cme_dev.pkl")
ET = ZoneInfo("America/New_York")
UTC = ZoneInfo("UTC")
ASSUMPTIONS = {
    "bars_latency": "1-min bar usable 1 s after its end (capture latency); no bid/ask in bars",
    "calendar_lead": "CME RTH session calendar known >= 30 days ahead",
    "bls_release_time": "BLS CPI / Employment Situation released 08:30 ET (time not in ALFRED; BLS site blocked)",
    "alfred_publication_date": "ALFRED vintage first-appearance date = publication date",
    "fomc_statement_time": "FOMC statement at 14:00 ET on the last meeting day (2017-2019)",
    "fomc_schedule_lead": "FOMC schedule known by min(Jan 1 of the year, statement - 28 days)",
}


def et_ns(d: date, hh: int, mm: int, ss: int = 0) -> int:
    return int(pd.Timestamp(datetime(d.year, d.month, d.day, hh, mm, ss, tzinfo=ET)).tz_convert("UTC").value)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ------------------------------------------------------------------ bars + sessions
def load_bars(path: Path = BARS_FILE) -> BarTable:
    import databento as db
    df = db.DBNStore.from_file(str(path)).to_df()
    df = df[df.index < pd.Timestamp("2022-01-01", tz="UTC")]
    ts = df.index.values.astype("datetime64[ns]").astype(np.int64)
    return BarTable(ts, df.open.values.astype(float), df.high.values.astype(float), df.low.values.astype(float),
                    df.close.values.astype(float), df.volume.values.astype(float), df.instrument_id.values.astype(np.int64))


def session_facts(bars: BarTable) -> list[Fact]:
    sys.path.insert(0, str(ROOT / "research" / "two_model" / "src"))
    m = pickle.load(open(MARKET_PKL, "rb"))
    days = [d.date() for d in m.days]
    # actual RTH dates in the raw feed (any bar at 09:30 ET) -> detects early-close / short sessions between grid days
    et = pd.to_datetime(bars.ts_start, utc=True).tz_convert(ET)
    rth_dates = sorted({t.date() for t in et[(et.hour == 9) & (et.minute == 30)]})
    pos = {d: i for i, d in enumerate(rth_dates)}
    out = []
    for i, d in enumerate(days):
        t0 = et_ns(d, 9, 30)
        nxt = days[i + 1] if i + 1 < len(days) else None
        nxt_actual = rth_dates[pos[d] + 1] if d in pos and pos[d] + 1 < len(rth_dates) else None
        payload = dict(tradeable=bool(m.tradeable[i]), split=str(m.split[i]), next_session=str(nxt) if nxt else None,
                       overnight_valid=bool(nxt is not None and nxt == nxt_actual and m.tradeable[i]),
                       next_t0=et_ns(nxt, 9, 30) if nxt else None)
        out.append(Fact(source="cme_calendar", series="cme.rth_session", event_time=d.isoformat(),
                        available_at=t0 - 30 * 86400 * NS, published_at=None, value=float(t0),
                        quality="ASSUMED_AVAILABILITY", payload=canon(payload),
                        provenance=canon(dict(derived_from="research/two_model CME DEV grid + raw 1m bars",
                                              assumption="calendar_lead"))))
    return out


# ------------------------------------------------------------------ ALFRED
def _parse(txt: str) -> dict[str, float]:
    rows = {}
    for line in txt.strip().splitlines()[1:]:
        k, v = line.split(",")
        if v not in (".", ""):
            rows[k] = float(v)
    return rows


def alfred_facts() -> list[Fact]:
    man = json.load(open(DATA / "manifest.json"))
    out = []
    for s in ("CPIAUCSL", "PAYEMS", "UNRATE"):
        vds = man[s]["vintage_first_dates"]
        prev: dict[str, float] = {}
        prev_v = None
        for j, vd in enumerate(vds):
            p = RAW / "alfred" / s / f"{vd}.csv"
            rows = _parse(p.read_text())
            d = date.fromisoformat(vd)
            baseline = j == 0
            pub = None if baseline else et_ns(d, 8, 30)
            avail = et_ns(d, 0, 0) if baseline else et_ns(d, 8, 31)
            for obs, val in rows.items():
                if obs in prev and prev[obs] == val:
                    continue
                out.append(Fact(source="alfred", series=f"alfred.{s}", event_time=obs, available_at=avail,
                                published_at=pub, vintage=vd, value=val,
                                quality="BASELINE_VINTAGE" if baseline else "ASSUMED_TIME",
                                revision_of=prev_v if obs in prev else None,
                                provenance=canon(dict(file=str(p.relative_to(DATA)), sha256=sha(p),
                                                      url="https://alfred.stlouisfed.org/graph/alfredgraph.csv",
                                                      params=dict(id=s, vintage_date=vd)))))
            prev.update(rows)
            prev_v = vd
    return out


def release_dates() -> dict[str, list[str]]:
    man = json.load(open(DATA / "manifest.json"))
    return {s: man[s]["vintage_first_dates"][1:] for s in ("CPIAUCSL", "PAYEMS", "UNRATE")}


# ------------------------------------------------------------------ FOMC
MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                      "September", "October", "November", "December"], 1)}


def _month(tok: str) -> int:
    for name, i in MONTHS.items():
        if name.lower().startswith(tok.lower()[:3]):
            return i
    raise ValueError(tok)


def fomc_meetings(year: int) -> list[date]:
    """Meeting end dates; accepts full and abbreviated month names ('July 30-31', 'Jan/Feb 31-1', 'April/May 30-1')."""
    p = RAW / "fomc" / f"fomchistorical{year}.htm"
    html = p.read_text()
    out = set()
    mon = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
    for m in re.finditer(rf"({mon})(?:/({mon}))?\s+(\d{{1,2}})(?:-(\d{{1,2}}))?\s+(?:\(unscheduled\)\s+)?Meeting\s*-\s*(\d{{4}})", html):
        m1, m2, d1, d2, y = m.groups()
        if int(y) != year:
            continue
        out.add(date(year, _month(m2 or m1), int(d2 or d1)))
    return sorted(out)


def fomc_facts() -> list[Fact]:
    out = []
    for y in (2017, 2018, 2019):
        p = RAW / "fomc" / f"fomchistorical{y}.htm"
        for d in fomc_meetings(y):
            st = et_ns(d, 14, 0)
            known = min(et_ns(date(y, 1, 1), 0, 0), st - 28 * 86400 * NS)
            prov = canon(dict(file=str(p.relative_to(DATA)), sha256=sha(p),
                              url=f"https://www.federalreserve.gov/monetarypolicy/fomchistorical{y}.htm"))
            out.append(Fact(source="federalreserve", series="fomc.statement_scheduled", event_time=d.isoformat(),
                            available_at=known, value=float(st), quality="ASSUMED_AVAILABILITY",
                            payload=canon(dict(statement_time_et="14:00", assumption="fomc_statement_time")),
                            provenance=prov))
            out.append(Fact(source="federalreserve", series="fomc.statement_released", event_time=d.isoformat(),
                            available_at=st + 60 * NS, published_at=st, value=None, quality="ASSUMED_TIME",
                            payload=canon(dict(decision="UNAVAILABLE (statement text not ingested)")), provenance=prov))
    return out


# ------------------------------------------------------------------ source status
def status_facts() -> list[Fact]:
    st = json.load(open(DATA / "source_status.json"))
    out = []
    for k, v in st.items():
        q = "OK" if v == "OK" else ("BLOCKED" if v.startswith("BLOCKED") else "UNAVAILABLE")
        out.append(Fact(source="mr1", series=f"source_status.{k}", event_time="1970-01-01", available_at=0,
                        value=None, quality=q, payload=canon(dict(status=v))))
    return out


def build_store() -> PITStore:
    s = PITStore()
    bars = load_bars()
    s.set_bars(bars)
    for f in session_facts(bars) + alfred_facts() + fomc_facts() + status_facts():
        s.add(f)
    return s.seal()
