"""Guarded candle fetch at any vendor timeframe (S03, C3 provenance).

Every request goes through `lse.guard` first, so the reserved (pre-2008),
consumed (2023-01 .. 2026-09) and forward windows are refused before any
call. Families can be stricter (never looser) through `family_floor`.
C3 passes 2016 so that XAU/USD 2009-2015, proposed as its reserved
confirmation set, is never fetched by AREE. Cache: AREE-only, per
timeframe. Vendor rows only; nothing is filled or adjusted.
"""

from __future__ import annotations

import json
import os
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import lse

CACHE = Path(os.environ.get("AREE_CACHE", lse.DEFAULT_CACHE))


def fetch(
    symbol: str, timeframe: str, years: range, family_floor: int = 2008
) -> list[dict[str, object]]:
    if years.start < family_floor:
        raise lse.ForbiddenPartitionError(
            f"{symbol} {years}: family floor {family_floor} (reserved for this family)"
        )
    out: list[dict[str, object]] = []
    d = CACHE / timeframe
    d.mkdir(parents=True, exist_ok=True)
    for y in years:
        lse.guard(date(y, 1, 1), date(y + 1, 1, 1))
        f = d / f"{symbol.replace('/', '')}_{timeframe}_{y}.json"
        if not f.exists():
            rows: list[dict[str, object]] = []
            cursor = datetime(y, 1, 1, tzinfo=UTC)
            stop = datetime(y + 1, 1, 1, tzinfo=UTC)
            while cursor < stop:
                page = lse._request(
                    {
                        "symbol": symbol,
                        "timeframe": timeframe,
                        "start": cursor.strftime("%Y-%m-%dT%H:%M:%S"),
                        "end": stop.strftime("%Y-%m-%dT%H:%M:%S"),
                        "order": "asc",
                        "limit": str(lse.PAGE_LIMIT),
                    }
                )
                if not page:
                    break
                rows.extend(page)
                if len(page) < lse.PAGE_LIMIT:
                    break
                last = max(str(r["ts"]) for r in page)[:19].replace("T", " ")
                cursor = datetime.strptime(last, "%Y-%m-%d %H:%M:%S").replace(
                    tzinfo=UTC
                )
                cursor += timedelta(seconds=1)
            tmp = f.with_suffix(".tmp")
            tmp.write_text(json.dumps(rows))
            tmp.rename(f)
        out.extend(json.loads(f.read_text()))
    return out
