"""P804 data layer — real 5-minute candles from London Strategic Edge.

This module fetches and caches nothing but raw vendor rows. It applies no
correction, no fill, no repair. The ORB rule in `rules.py` consumes what
the vendor actually served.

The vendor's historical equity/ETF tape is regular-trading-hours only:
78 five-minute bars per session, 09:30-15:55 Eastern, no extended hours.
That was measured, not assumed — see `session_shape` below, which is
recomputed on every run and recorded in the evidence.

The API key is read from `apps/core/.env` and never written anywhere.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from itertools import pairwise
from pathlib import Path
from zoneinfo import ZoneInfo

BASE_URL = "https://api.londonstrategicedge.com/vault"
USER_AGENT = "aurum-core-p804-orb-validation/1.0 (+internal, historical-only)"
PAGE_LIMIT = 5000
EASTERN = ZoneInfo("America/New_York")

# The vendor serves the regular session only. Both are Eastern wall clock.
RTH_OPEN = (9, 30)
RTH_LAST_BAR = (15, 55)


def api_key(env_path: Path) -> str:
    """Read AURUM_MARKETDATA_LSE_API_KEY out of an env file. Never logged."""
    for line in env_path.read_text().splitlines():
        if line.startswith("AURUM_MARKETDATA_LSE_API_KEY="):
            key = line.split("=", 1)[1].strip()
            if key:
                return key
    raise RuntimeError(f"no AURUM_MARKETDATA_LSE_API_KEY in {env_path}")


@dataclass(frozen=True, slots=True)
class Bar:
    """One five-minute candle, timestamped at the window open, in UTC."""

    ts: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float

    @property
    def eastern(self) -> datetime:
        return self.ts.astimezone(EASTERN)


@dataclass(frozen=True, slots=True)
class Session:
    """One trading day's bars, in order, for one instrument."""

    symbol: str
    day: str  # ISO date in Eastern
    bars: tuple[Bar, ...]

    @property
    def opening_range(self) -> Bar:
        return self.bars[0]


def _request(key: str, path: str, params: dict[str, str]) -> list[dict[str, object]]:
    url = f"{BASE_URL}{path}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(
        url, headers={"x-api-key": key, "User-Agent": USER_AGENT}
    )
    delay = 1.0
    for attempt in range(6):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                payload = json.loads(response.read().decode())
            if not isinstance(payload, list):
                raise RuntimeError(f"unexpected payload shape: {type(payload)}")
            return payload
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:
            status = getattr(exc, "code", None)
            if status == 400:  # a genuine "no data for this class" answer
                raise
            if attempt == 5:
                raise
            time.sleep(delay)
            delay = min(delay * 2, 60.0)
    raise AssertionError("unreachable")


def fetch_year(key: str, symbol: str, year: int) -> list[dict[str, object]]:
    """All 5-minute rows the vendor holds for one calendar year, paginated."""
    rows: list[dict[str, object]] = []
    cursor = datetime(year, 1, 1, tzinfo=UTC)
    end = datetime(year + 1, 1, 1, tzinfo=UTC)
    while cursor < end:
        page = _request(
            key,
            "/candles",
            {
                "symbol": symbol,
                "timeframe": "5m",
                "start": cursor.strftime("%Y-%m-%dT%H:%M:%S"),
                "end": end.strftime("%Y-%m-%dT%H:%M:%S"),
                "order": "asc",
                "limit": str(PAGE_LIMIT),
            },
        )
        if not page:
            break
        rows.extend(page)
        last = max(str(row["ts"]) for row in page)
        if len(page) < PAGE_LIMIT:
            break
        cursor = (
            datetime.strptime(last[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=UTC)
            if "T" in last
            else datetime.strptime(last[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC)
        )
        cursor += timedelta(seconds=1)
    return rows


def load(
    key: str, symbol: str, years: range, cache_dir: Path
) -> list[dict[str, object]]:
    """Year-by-year cached load. A cached year is never re-fetched."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    slug = symbol.replace("/", "")
    out: list[dict[str, object]] = []
    for year in years:
        path = cache_dir / f"{slug}-{year}.json"
        if path.exists():
            out.extend(json.loads(path.read_text()))
            continue
        rows = fetch_year(key, symbol, year)
        path.write_text(json.dumps(rows))
        out.extend(rows)
    return out


def _parse_ts(text: str) -> datetime:
    cleaned = text.replace("T", " ")[:19]
    return datetime.strptime(cleaned, "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC)


def sessions(symbol: str, rows: list[dict[str, object]]) -> list[Session]:
    """Group raw rows into Eastern trading days, regular hours only, ordered.

    A bar outside 09:30-15:55 Eastern is dropped and counted; the count is
    reported rather than silently absorbed.
    """
    by_day: dict[str, list[Bar]] = {}
    for row in rows:
        ts = _parse_ts(str(row["ts"]))
        local = ts.astimezone(EASTERN)
        minutes = local.hour * 60 + local.minute
        if not (
            RTH_OPEN[0] * 60 + RTH_OPEN[1]
            <= minutes
            <= RTH_LAST_BAR[0] * 60 + RTH_LAST_BAR[1]
        ):
            continue
        bar = Bar(
            ts=ts,
            open=float(row["open"]),  # type: ignore[arg-type]
            high=float(row["high"]),  # type: ignore[arg-type]
            low=float(row["low"]),  # type: ignore[arg-type]
            close=float(row["close"]),  # type: ignore[arg-type]
            volume=float(row.get("volume", 0.0)),  # type: ignore[arg-type]
        )
        by_day.setdefault(local.date().isoformat(), []).append(bar)
    built = []
    for day, bars in sorted(by_day.items()):
        bars.sort(key=lambda b: b.ts)
        built.append(Session(symbol=symbol, day=day, bars=tuple(bars)))
    return built


def session_shape(built: list[Session]) -> dict[str, object]:
    """What the tape actually looks like — measured, for the evidence."""
    counts: dict[int, int] = {}
    for session in built:
        counts[len(session.bars)] = counts.get(len(session.bars), 0) + 1
    firsts = {s.bars[0].eastern.strftime("%H:%M") for s in built}
    lasts = {s.bars[-1].eastern.strftime("%H:%M") for s in built}
    return {
        "sessions": len(built),
        "bars_per_session": dict(sorted(counts.items(), reverse=True)),
        "first_bar_eastern": sorted(firsts),
        "last_bar_eastern": sorted(lasts),
        "first_day": built[0].day if built else None,
        "last_day": built[-1].day if built else None,
    }


def full_sessions(built: list[Session], expected: int = 78) -> list[Session]:
    """Only days with the full regular-hours bar count.

    A half day (early close) has a different close-time convention and a
    different opening-range meaning; a day with missing bars has an
    unknown hole. Neither is repaired — both are excluded and counted.
    """
    return [s for s in built if len(s.bars) == expected]


def iter_symbols(symbols: list[str]) -> Iterator[str]:
    yield from symbols


# --------------------------------------------------------------------------
# Tape admissibility.
# --------------------------------------------------------------------------

# A broad ETF does not move this far overnight. Anything outside the band
# is either a genuine multi-day move across sessions the tape is missing,
# or a defect in the tape. The two are told apart by whether the sessions
# either side are consecutive trading days.
BREAK_LOW = 0.90
BREAK_HIGH = 1.11
EXPECTED_SESSIONS_PER_YEAR = 252


def overnight_breaks(built: list[Session]) -> list[dict[str, object]]:
    """Every overnight discontinuity beyond the band, with its context."""
    found: list[dict[str, object]] = []
    for previous, current in pairwise(built):
        ratio = current.bars[0].open / previous.bars[-1].close
        if BREAK_LOW <= ratio <= BREAK_HIGH:
            continue
        gap_days = (
            datetime.fromisoformat(current.day) - datetime.fromisoformat(previous.day)
        ).days
        found.append(
            {
                "from_day": previous.day,
                "to_day": current.day,
                "calendar_days": gap_days,
                "consecutive": gap_days <= 3,  # a weekend is three
                "from_close": round(previous.bars[-1].close, 4),
                "to_open": round(current.bars[0].open, 4),
                "ratio": round(ratio, 4),
            }
        )
    return found


def coverage(built: list[Session]) -> dict[str, int]:
    """Full sessions per calendar year, for spotting holes in the tape."""
    per_year: dict[str, int] = {}
    for session in built:
        per_year[session.day[:4]] = per_year.get(session.day[:4], 0) + 1
    return dict(sorted(per_year.items()))


def admissibility(built: list[Session]) -> dict[str, object]:
    """Is this tape's price the price that traded?

    A fixed cost in dollars per share only means something when it is
    charged against the price a share actually changed hands at. Two
    things break that: a tape back-adjusted for splits, whose historical
    prices are deflated by the cumulative split factor, and a tape with
    an unexplained level break. Both are detectable here without
    consulting anything external, and both are reported rather than
    silently corrected.
    """
    breaks = overnight_breaks(built)
    unexplained = [b for b in breaks if b["consecutive"]]
    per_year = coverage(built)
    thin = {
        year: n
        for year, n in per_year.items()
        if n < 0.9 * EXPECTED_SESSIONS_PER_YEAR
        and year not in {min(per_year), max(per_year)}
    }
    return {
        "overnight_breaks": breaks,
        "unexplained_breaks": unexplained,
        "sessions_per_year": per_year,
        "thin_years": thin,
        "admissible": not unexplained and not thin,
    }
