"""M108 — the market-data layer for the diffusion study.

Three facts about this vendor decide whether the whole study measures
anything, and all three were established by probe rather than assumed.

**1. Candle `ts` is the bar's OPEN.** SPY's 5-minute bars for a session run
13:30 to 19:55, not 13:35 to 20:00. So the `close` of the bar labelled `T`
is the price at `T + interval`, and feeding `(T, close)` to an event study
places a price one interval *before* the moment it existed — a look-ahead
leak of exactly one bar at every anchor, which at a one-minute horizon is
the entire measurement. `candles` relabels every close to the time it
actually occurred.

**2. The economic calendar's UTC offset is not constant — the vendor
changed it partway through the archive. Candle `ts` is UTC throughout.**
Probing one year says the calendar is stamped at a fixed UTC+1 with no
daylight saving, and that is true for 2024 and false for 2026. Measured
against US Initial Jobless Claims (08:30 America/New_York every Thursday,
fixed by statute, so its true UTC time is known exactly) across 109 release
days: offset +1 on all 65 days from 2024-07-03 to 2025-09-17, an ambiguous
span where two days carry both +1 and 0 for the same release and 2025-11-18
carries minus 2, then offset 0 on all 41 days from 2025-12-04 onward — correctly
tracking US daylight saving, which the earlier regime did not.

Applying one correction across the whole window misplaces every release on
one side of the change by an hour, which at a one-minute horizon is sixty
bars. **The first M108 run did exactly that** and a filter for 08:30 ET
releases returned twelve to fourteen a month through 2025-11 and then about
one a month; the collapse looked like missing data and was a wrong
correction. `OFFSET_REGIMES` carries the measured regimes,
`release_time_utc` refuses any release inside the ambiguous span rather
than guessing at it, and `offset_regimes.py` re-derives the whole table.

**3. Every endpoint caps at 5,000 rows and says nothing about it.** M107
was caught twice by this — an options-flow pull that returned only the most
recent rows, and an economic-calendar pull that silently truncated a decade
to 5,000 and left an effective sample of 29. `candles` pages forward until
the vendor stops returning full pages.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.error
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "m107"))

from adapters import api_key, fetch

PAGE_LIMIT = 5000

OFFSET_REGIMES: tuple[tuple[str, str, int], ...] = (
    ("2024-07-01", "2025-09-18", 1),
    ("2025-12-04", "2027-01-01", 0),
)
"""`(inclusive start, exclusive end, hours to subtract)`, derived by
`offset_regimes.py` from a statutorily fixed release. The gap between them
— 2025-09-18 to 2025-12-03 — is **deliberately not covered**: the anchor
gives contradictory offsets inside it, and ten weeks of guessed timestamps
would be indistinguishable from data everywhere they were wrong."""

AMBIGUOUS_SPAN = ("2025-09-18", "2025-12-04")

SESSION_INSTRUMENTS = ("SPY", "QQQ", "TLT", "HYG", "GLD")
"""US cash-session ETFs. 390 one-minute bars a day, 13:30-19:59 UTC in
summer. **These are shut for the 08:30 ET releases** — CPI, payrolls and
jobless claims all land an hour before the equity open — which is not a
limitation to work around but one of the study's findings."""

CONTINUOUS_INSTRUMENTS = ("EUR/USD", "USD/JPY", "XAU/USD", "BTC/USD")
"""1,440 one-minute bars a day. The only instruments that can be measured
at an 08:30 ET release, because they are the only ones open."""

Bar = tuple[datetime, Decimal]


def _parse_ts(raw: str) -> datetime:
    return datetime.fromisoformat(str(raw)[:19]).replace(tzinfo=UTC)


def candles(
    key: str,
    symbol: str,
    *,
    start: str,
    end: str,
    timeframe: str = "1m",
    cache: Path | None = None,
) -> list[Bar]:
    """Every bar between `start` and `end`, paged past the 5,000-row cap.

    Returns `(time_the_close_occurred, close)`, not `(bar_open, close)`.
    """
    if cache is not None:
        stamp = cache / f"{symbol.replace('/', '')}_{timeframe}_{start}_{end}.json"
        if stamp.exists():
            raw = json.loads(stamp.read_text())
            return [(_parse_ts(t), Decimal(p)) for t, p in raw]

    interval = int(timeframe.rstrip("m")) if timeframe.endswith("m") else 1
    seen: dict[datetime, Decimal] = {}
    cursor = start
    pages = 0
    while True:
        for attempt in range(4):
            try:
                rows = fetch(
                    key,
                    "/candles",
                    symbol=symbol,
                    timeframe=timeframe,
                    start=cursor,
                    end=end,
                    limit=PAGE_LIMIT,
                )
                break
            except (urllib.error.URLError, TimeoutError):
                if attempt == 3:
                    raise
                time.sleep(2**attempt)
        pages += 1
        if not rows:
            break
        for row in rows:
            close = row.get("close")
            if close is None:
                continue
            opened = _parse_ts(str(row["ts"]))
            # The close of a bar that OPENED at `opened` is the price at
            # `opened + interval`. Labelling it `opened` back-dates every
            # price by one bar.
            seen[opened + timedelta(minutes=interval)] = Decimal(str(close))
        if len(rows) < PAGE_LIMIT:
            break
        last = _parse_ts(str(rows[-1]["ts"]))
        nxt = (last + timedelta(minutes=interval)).strftime("%Y-%m-%d %H:%M:%S")
        if nxt == cursor:
            break
        cursor = nxt

    bars = sorted(seen.items())
    if cache is not None:
        cache.mkdir(parents=True, exist_ok=True)
        stamp = cache / f"{symbol.replace('/', '')}_{timeframe}_{start}_{end}.json"
        stamp.write_text(json.dumps([[t.isoformat(), str(p)] for t, p in bars]))
    return bars


def calendar_rows(
    key: str, *, start: str, end: str, region: str = "US"
) -> list[dict[str, object]]:
    """Economic releases, paged month by month past the 5,000-row cap."""
    out: list[dict[str, object]] = []
    seen: set[object] = set()
    cursor = datetime.fromisoformat(start).replace(tzinfo=UTC)
    stop = datetime.fromisoformat(end).replace(tzinfo=UTC)
    while cursor < stop:
        nxt = (cursor.replace(day=1) + timedelta(days=32)).replace(day=1)
        rows = fetch(
            key,
            "/ref/economic_calendar",
            start=cursor.strftime("%Y-%m-%d"),
            end=min(nxt, stop).strftime("%Y-%m-%d"),
            limit=PAGE_LIMIT,
        )
        if len(rows) >= PAGE_LIMIT:
            print(
                f"    WARNING: {cursor:%Y-%m} hit the {PAGE_LIMIT}-row cap; "
                "the month is truncated",
                file=sys.stderr,
            )
        for row in rows:
            if region and str(row.get("region_code") or "") != region:
                continue
            key_ = row.get("id")
            if key_ in seen:
                continue
            seen.add(key_)
            out.append(row)
        cursor = nxt
    return out


def release_time_utc(row: dict[str, object]) -> datetime | None:
    """The moment a release became public, in UTC.

    `None` in two cases, both of which must stay `None` rather than become a
    best guess:

    * the row carries no intraday stamp — a release dated but not timed
      cannot enter an event study at minute resolution, and placing it at
      midnight would put every one of them in the same fictitious minute;
    * the row falls in `AMBIGUOUS_SPAN`, where the vendor was changing its
      offset convention and the anchor release gives contradictory answers.
    """
    raw = str(row.get("datetime") or "")
    if len(raw) < 19:
        return None
    try:
        stamped = datetime.fromisoformat(raw[:19]).replace(tzinfo=UTC)
    except ValueError:
        return None
    offset = offset_for(stamped)
    if offset is None:
        return None
    return stamped - timedelta(hours=offset)


def offset_for(stamped: datetime) -> int | None:
    """Hours to subtract from a vendor stamp, or `None` if unknowable."""
    for start, end, hours in OFFSET_REGIMES:
        low = datetime.fromisoformat(start).replace(tzinfo=UTC)
        high = datetime.fromisoformat(end).replace(tzinfo=UTC)
        if low <= stamped < high:
            return hours
    return None


__all__ = [
    "AMBIGUOUS_SPAN",
    "CONTINUOUS_INSTRUMENTS",
    "OFFSET_REGIMES",
    "PAGE_LIMIT",
    "SESSION_INSTRUMENTS",
    "api_key",
    "calendar_rows",
    "candles",
    "offset_for",
    "release_time_utc",
]
