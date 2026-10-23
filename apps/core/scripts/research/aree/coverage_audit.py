"""Unread-data coverage audit: BAR PRESENCE ONLY (owner Decision C).

    python3 coverage_audit.py   # writes docs/evidence/aree/coverage_audit.json

The vendor candle API cannot return timestamps alone, so every response
carries OHLC. This script keeps ONLY each bar's timestamp and the count;
prices are discarded inside `_timestamps` and never stored, printed or
aggregated.

Probe design (fixed before running):
* Instruments with no registry cell before 2016, and so possibly unread:
  FX majors and crosses; EU and JP index futures and CFDs.
* Not probed: gold (2009-2015 is RESERVED, C06); US indices (every
  2008-2022 period is SEEN, C04). Their coverage comes from the record.
* (1) The first 1m bar at or after 2008-01-01 (one request).
* (2) Density: 1m bar counts on the Monday-Friday of the first full June
  week of each year 2008-2015, 00:00-14:00 UTC only, so the request
  never touches the 15:30-16:30 London fix window (C10, C11) in any DST
  regime.
* Every request passes `lse.guard` and `guard2.check` (purpose
  discovery, intraday, fix window declared excluded).
"""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import c3_guard
import guard2
import lse

EV = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "aree"
FX = [
    "EUR/USD",
    "GBP/USD",
    "USD/JPY",
    "AUD/USD",
    "USD/CHF",
    "USD/CAD",
    "NZD/USD",
    "EUR/GBP",
    "EUR/JPY",
    "GBP/JPY",
]
INDEX = ["FDAX.F", "FESX.F", "DE30/EUR", "EU50/EUR", "UK100/GBP", "JP225/USD"]
YEARS = range(2008, 2016)


def _timestamps(params: dict[str, str]) -> list[str]:
    rows = lse._request(params)
    return [str(r["ts"])[:19] for r in rows]  # prices dropped here


def _guarded(symbol: str, start: datetime, end: datetime) -> str | None:
    lse.guard(start.date(), end.date() + timedelta(days=1))
    try:
        d = guard2.check(
            family="COVERAGE",
            instrument=symbol,
            start=start.date(),
            end=end.date() + timedelta(days=1),
            purpose="discovery",
            resolution="intraday",
            tod_excluded=[c3_guard.REGISTRY_MASK],
        )
    except guard2.UnknownInstrumentError:
        return "UNKNOWN_CLASS"  # not in the registry: refused, not probed
    return d.ceiling


def first_week_of_june(y: int) -> date:
    d = date(y, 6, 1)
    return d + timedelta(days=(7 - d.weekday()) % 7)


def probe(symbol: str) -> dict[str, object]:
    out: dict[str, object] = {"symbol": symbol}
    s0, e0 = datetime(2008, 1, 1, tzinfo=UTC), datetime(2015, 12, 31, tzinfo=UTC)
    ceiling = _guarded(symbol, s0, e0)
    out["guard2_ceiling_2008_2015"] = ceiling
    if ceiling == "UNKNOWN_CLASS":
        return out
    ts = _timestamps(
        {
            "symbol": symbol,
            "timeframe": "1m",
            "start": "2008-01-01T00:00:00",
            "end": "2016-01-01T00:00:00",
            "order": "asc",
            "limit": "1",
        }
    )
    out["first_1m_bar_2008_2015"] = ts[0] if ts else None
    dens = {}
    if ts:
        for y in YEARS:
            mon = first_week_of_june(y)
            n = 0
            for k in range(5):
                d = mon + timedelta(days=k)
                a = datetime(d.year, d.month, d.day, 0, 0, tzinfo=UTC)
                b = a + timedelta(hours=14)
                _guarded(symbol, a, b)
                n += len(
                    _timestamps(
                        {
                            "symbol": symbol,
                            "timeframe": "1m",
                            "start": a.strftime("%Y-%m-%dT%H:%M:%S"),
                            "end": b.strftime("%Y-%m-%dT%H:%M:%S"),
                            "order": "asc",
                            "limit": "1000",
                        }
                    )
                )
            dens[str(y)] = n
    out["june_week_1m_bars_00_14utc_by_year (max 4200)"] = dens
    return out


def main() -> None:
    res = {"note": "bar presence and counts only; prices discarded", "probes": []}
    for s in FX + INDEX:
        r = probe(s)
        print(json.dumps(r), flush=True)
        res["probes"].append(r)  # type: ignore[attr-defined]
    (EV / "coverage_audit.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
