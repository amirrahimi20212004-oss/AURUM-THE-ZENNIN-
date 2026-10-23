"""S02 data layer: daily candles, distributions, splits, and an NYSE calendar.

* Candles: LSE `/candles` timeframe `1d`, through `lse.guard`, so the
  reserved (pre-2008), consumed (2023-01 .. 2026-09) and forward windows
  are refused before any request. The cache is AREE's own `aree-cache/s02`.
* Reference: LSE `/ref/dividends` and `/ref/stock_splits`. Rows are kept
  only for effective dates inside the readable window. These are corporate
  actions, not prices.
* Calendar: NYSE full-day closures computed from rules, so the event dates
  (last session of the month, D = E - k) are known ex ante and never
  inferred from which bars the vendor happened to serve.
"""

from __future__ import annotations

import json
import os
from datetime import date, timedelta
from pathlib import Path

import lse

CACHE = Path(os.environ.get("AREE_CACHE", lse.DEFAULT_CACHE)) / "s02"
SYMBOLS = ("SPY", "TLT", "IEF", "GLD")
FIRST, LAST = date(2008, 1, 1), date(2022, 12, 31)


# ------------------------------------------------------------- NYSE calendar
def _easter(y: int) -> date:
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * m) // 451
    month = (h + m - 7 * n + 114) // 31
    day = (h + m - 7 * n + 114) % 31 + 1
    return date(y, month, day)


def _observed(d: date) -> date:
    if d.weekday() == 5:
        return d - timedelta(days=1)
    if d.weekday() == 6:
        return d + timedelta(days=1)
    return d


def _nth(y: int, m: int, wd: int, n: int) -> date:
    d = date(y, m, 1)
    d += timedelta(days=(wd - d.weekday()) % 7)
    return d + timedelta(weeks=n - 1)


def _last(y: int, m: int, wd: int) -> date:
    d = date(y, m + 1, 1) - timedelta(days=1) if m < 12 else date(y, 12, 31)
    return d - timedelta(days=(d.weekday() - wd) % 7)


# Unscheduled full-day closures, 2008-2022 (NYSE notices).
SPECIAL_CLOSURES = {date(2012, 10, 29), date(2012, 10, 30), date(2018, 12, 5)}


def nyse_holidays(y: int) -> set[date]:
    h = {
        _nth(y, 1, 0, 3),  # Martin Luther King Jr. Day
        _nth(y, 2, 0, 3),  # Washington's Birthday
        _easter(y) - timedelta(days=2),  # Good Friday
        _last(y, 5, 0),  # Memorial Day
        _observed(date(y, 7, 4)),
        _nth(y, 9, 0, 1),  # Labor Day
        _nth(y, 11, 3, 4),  # Thanksgiving
        _observed(date(y, 12, 25)),
    }
    ny = date(y, 1, 1)
    if ny.weekday() == 6:
        h.add(date(y, 1, 2))
    elif ny.weekday() < 5:
        h.add(ny)  # NYSE does not observe Jan 1 on the prior Friday
    if y >= 2022:
        h.add(_observed(date(y, 6, 19)))  # Juneteenth, from 2022
    return {d for d in h if d.year == y} | {d for d in SPECIAL_CLOSURES if d.year == y}


def sessions(first: date, last: date) -> list[date]:
    hol: set[date] = set()
    for y in range(first.year, last.year + 1):
        hol |= nyse_holidays(y)
    out, d = [], first
    while d <= last:
        if d.weekday() < 5 and d not in hol:
            out.append(d)
        d += timedelta(days=1)
    return out


# ------------------------------------------------------------------- fetch
def candles_1d(sym: str) -> list[dict[str, object]]:
    lse.guard(FIRST, LAST + timedelta(days=1))
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{sym}_1d_{FIRST.year}_{LAST.year}.json"
    if not f.exists():
        rows: list[dict[str, object]] = []
        for y in range(FIRST.year, LAST.year + 1):
            lse.guard(date(y, 1, 1), date(y + 1, 1, 1))
            rows += lse._request(
                {
                    "symbol": sym,
                    "timeframe": "1d",
                    "start": f"{y}-01-01T00:00:00",
                    "end": f"{y + 1}-01-01T00:00:00",
                    "order": "asc",
                    "limit": "5000",
                }
            )
        f.write_text(json.dumps(rows))
    return json.loads(f.read_text())  # type: ignore[no-any-return]


def reference(dataset: str, sym: str) -> list[dict[str, object]]:
    """Corporate actions with effective_date inside [FIRST, LAST] only."""
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{sym}_{dataset}.json"
    if not f.exists():
        url_params = {"symbol": sym, "limit": "5000"}
        rows = _ref(dataset, url_params)
        keep = [
            r
            for r in rows
            if FIRST.isoformat()
            <= str(r.get("effective_date", "") or r.get("date", ""))[:10]
            <= LAST.isoformat()
        ]
        f.write_text(json.dumps(keep))
    return json.loads(f.read_text())  # type: ignore[no-any-return]


def _ref(dataset: str, params: dict[str, str]) -> list[dict[str, object]]:
    import time
    import urllib.request

    url = f"{lse.BASE_URL}/ref/{dataset}?{urllib.parse.urlencode(params)}"
    headers = {"User-Agent": lse.USER_AGENT}
    key = os.environ.get("LSE_API_KEY")
    if key:
        headers["x-api-key"] = key
    lse._throttle()
    for attempt in range(5):
        try:
            with urllib.request.urlopen(
                urllib.request.Request(url, headers=headers), timeout=120
            ) as resp:
                out = json.loads(resp.read().decode())
            return out if isinstance(out, list) else []
        except Exception:
            if attempt == 4:
                raise
            time.sleep(2 * 2**attempt)
    return []


def minute_sample(sym: str, year: int, month: int) -> list[dict[str, object]]:
    """One month of 1m bars, for the daily-vs-minute timestamp audit."""
    start = date(year, month, 1)
    end = date(year + (month == 12), month % 12 + 1, 1)
    lse.guard(start, end)
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{sym}_1m_{year}{month:02d}.json"
    if not f.exists():
        rows: list[dict[str, object]] = []
        cursor = f"{start.isoformat()}T00:00:00"
        while True:
            page = lse._request(
                {
                    "symbol": sym,
                    "timeframe": "1m",
                    "start": cursor,
                    "end": f"{end.isoformat()}T00:00:00",
                    "order": "asc",
                    "limit": "5000",
                }
            )
            rows += page
            if len(page) < 5000:
                break
            last = max(str(r["ts"]) for r in page)[:19].replace(" ", "T")
            cursor = (
                last[:-2] + f"{int(last[-2:]) + 1:02d}" if last[-2:] != "59" else last
            )
            if cursor == last:
                break
        f.write_text(json.dumps(rows))
    return json.loads(f.read_text())  # type: ignore[no-any-return]
