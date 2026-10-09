"""P809 higher-resolution tape — the same vendor, finer bars.

P808's residual is concentrated in one place: the simulator gives the
narrow side more ten-R target hits than the tape does. Both the tape and
the simulator resolve the barrier race inside a five-minute bar by
assumption rather than by observation - the backtest takes the stop
whenever both barriers sit inside one bar, the simulator takes it with a
Brownian-bridge probability. Neither is a measurement.

The vendor serves 1s, 5s, 15s, 30s and 1m candles as well as 5m. At a
finer resolution the ambiguity shrinks: a bar that spans both barriers at
five minutes usually resolves into an ordered sequence at one minute, and
almost always at one second. This module fetches those finer bars so the
race can be settled by observation instead of convention.

Nothing here changes the rule. The opening range, the entry, the stop,
the target and the close are exactly P804's. Only the resolution at which
the path between them is read changes.
"""

from __future__ import annotations

import json
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))

from data import EASTERN, Bar, Session, _parse_ts, _request

REPO = Path(__file__).resolve().parents[5]
SCRATCH = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/p809"
)
PAGE_LIMIT = 5000

# The vendor's regular-hours window for equities, Eastern wall clock. The
# five-minute tape stops at 15:55 because that bar covers 15:55-16:00; a
# one-minute tape's last bar is 15:59 and a one-second tape's is 15:59:59.
RTH_FIRST_MINUTE = 9 * 60 + 30
RTH_LAST_MINUTE = 15 * 60 + 59


def fetch_window(
    key: str, symbol: str, timeframe: str, start: datetime, end: datetime
) -> list[dict[str, object]]:
    """Every row in [start, end) at one timeframe, paginated."""
    rows: list[dict[str, object]] = []
    cursor = start
    while cursor < end:
        page = _request(
            key,
            "/candles",
            {
                "symbol": symbol,
                "timeframe": timeframe,
                "start": cursor.strftime("%Y-%m-%dT%H:%M:%S"),
                "end": end.strftime("%Y-%m-%dT%H:%M:%S"),
                "order": "asc",
                "limit": str(PAGE_LIMIT),
            },
        )
        if not page:
            break
        rows.extend(page)
        if len(page) < PAGE_LIMIT:
            break
        last = max(str(row["ts"]) for row in page)
        cursor = _parse_ts(last) + timedelta(seconds=1)
    return rows


def load_year(
    key: str, symbol: str, timeframe: str, year: int, cache: Path
) -> list[dict[str, object]]:
    """One calendar year, cached. A cached year is never re-fetched."""
    cache.mkdir(parents=True, exist_ok=True)
    path = cache / f"{symbol}-{timeframe}-{year}.json"
    if path.exists():
        return json.loads(path.read_text())
    rows = fetch_window(
        key,
        symbol,
        timeframe,
        datetime(year, 1, 1, tzinfo=UTC),
        datetime(year + 1, 1, 1, tzinfo=UTC),
    )
    path.write_text(json.dumps(rows))
    return rows


def load_day(
    key: str, symbol: str, timeframe: str, day: str, cache: Path
) -> list[dict[str, object]]:
    """One Eastern trading day at a fine timeframe, cached per day."""
    cache.mkdir(parents=True, exist_ok=True)
    path = cache / f"{symbol}-{timeframe}-{day}.json"
    if path.exists():
        return json.loads(path.read_text())
    d = datetime.strptime(day, "%Y-%m-%d")
    start = datetime(d.year, d.month, d.day, 0, 0, tzinfo=EASTERN).astimezone(UTC)
    end = start + timedelta(days=1)
    rows = fetch_window(key, symbol, timeframe, start, end)
    path.write_text(json.dumps(rows))
    return rows


def to_sessions(symbol: str, rows: list[dict[str, object]]) -> dict[str, Session]:
    """Group fine rows into Eastern trading days, regular hours only."""
    by_day: dict[str, list[Bar]] = {}
    for row in rows:
        ts = _parse_ts(str(row["ts"]))
        local = ts.astimezone(EASTERN)
        minutes = local.hour * 60 + local.minute
        if not (RTH_FIRST_MINUTE <= minutes <= RTH_LAST_MINUTE):
            continue
        by_day.setdefault(local.date().isoformat(), []).append(
            Bar(
                ts=ts,
                open=float(row["open"]),  # type: ignore[arg-type]
                high=float(row["high"]),  # type: ignore[arg-type]
                low=float(row["low"]),  # type: ignore[arg-type]
                close=float(row["close"]),  # type: ignore[arg-type]
                volume=float(row.get("volume", 0.0)),  # type: ignore[arg-type]
            )
        )
    out: dict[str, Session] = {}
    for day, bars in by_day.items():
        bars.sort(key=lambda b: b.ts)
        out[day] = Session(symbol=symbol, day=day, bars=tuple(bars))
    return out


def main() -> int:
    """Fetch the one-minute tape for the whole sample, year by year."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))
    from data import api_key

    key = api_key(REPO / "apps" / "core" / ".env")
    cache = SCRATCH / "cache"
    total = 0
    for year in range(2008, 2027):
        started = time.time()
        rows = load_year(key, "QQQ", "1m", year, cache)
        total += len(rows)
        print(
            f"QQQ 1m {year}  {len(rows):>8,} rows  {time.time() - started:6.1f}s",
            flush=True,
        )
    print(f"total {total:,} rows", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
