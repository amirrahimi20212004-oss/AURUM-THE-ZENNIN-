"""P811 tape — one-minute candles for every asset class, aggregated on read.

The vendor's catalogue turns out to be much wider than the six ETFs P804
started from: index CFDs, futures, spot FX, spot metals, energy and
crypto all carry candle history back to 2008 or close to it. This module
fetches one minute for each of them once and builds every coarser
timeframe from it by aggregation, so that a cell of the map differs from
its neighbour only in bar size and never in provenance.

Storage is a packed tuple per bar rather than the vendor's JSON, because
a hundred million bars of JSON does not fit on this disk and the same
bars as floats do.
"""

from __future__ import annotations

import pickle
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.error import HTTPError, URLError
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))

from data import _request, api_key

REPO = Path(__file__).resolve().parents[5]
CACHE = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/p811"
)
EASTERN = ZoneInfo("America/New_York")
PAGE = 5000

# The map is drawn on one window for every cell, so that a comparison
# between two cells is a comparison of rule geometry and not of era.
# Five and three quarter years is short against P810's nineteen; it is
# what the vendor's rate limit allows across forty timeframe-and-session
# cells per instrument, and it still gives every cell about fourteen
# hundred sessions and six calendar years.
START_YEAR = 2021
END_YEAR = 2026

# Six timeframes. Each is built by aggregating the coarsest base the
# vendor serves that divides it, because a five-minute fetch is a fifth
# of the requests of a one-minute one and four of the six timeframes
# divide by five. Only the one- and three-minute cells need their own
# base, and those are the two that cost the most to fetch.
TIMEFRAMES = [1, 3, 5, 15, 30, 60]
BASES = [1, 3, 5]


def base_for(size: int) -> int:
    """The coarsest cached base that divides this timeframe exactly."""
    for b in sorted(BASES, reverse=True):
        if size % b == 0:
            return b
    return 1

# Three session anchors, each six and a half hours long so that the
# window is the same length everywhere and only its start moves. New
# York is the published rule's own session; the other two exist only for
# instruments that trade through them.
SESSIONS = {
    "new york": (9, 30),
    "london": (3, 0),
    "tokyo": (19, 0),
}
SESSION_MINUTES = 390


UNIVERSE: list[tuple[str, str, str, bool]] = [
    # symbol, asset class, market, trades round the clock
    ("QQQ", "equity index ETF", "US equity", False),
    ("SPY", "equity index ETF", "US equity", False),
    ("IWM", "equity index ETF", "US equity", False),
    ("DIA", "equity index ETF", "US equity", False),
    ("TQQQ", "leveraged ETF", "US equity", False),
    ("SOXL", "leveraged ETF", "US equity", False),
    ("SMH", "sector ETF", "US equity", False),
    ("XLF", "sector ETF", "US equity", False),
    ("XLE", "sector ETF", "US equity", False),
    ("EEM", "international ETF", "US equity", False),
    ("TLT", "bond ETF", "US equity", False),
    ("HYG", "credit ETF", "US equity", False),
    ("GLD", "metal ETF", "US equity", False),
    ("SLV", "metal ETF", "US equity", False),
    ("GDX", "metal ETF", "US equity", False),
    ("SPX500/USD", "equity index", "cash index", True),
    ("NAS100/USD", "equity index", "cash index", True),
    ("US30/USD", "equity index", "cash index", True),
    ("US2000/USD", "equity index", "cash index", True),
    ("DE30/EUR", "equity index", "cash index", True),
    ("UK100/GBP", "equity index", "cash index", True),
    ("ES.F", "futures", "futures", True),
    ("NQ.F", "futures", "futures", True),
    ("GC.F", "futures", "futures", True),
    ("SI.F", "futures", "futures", True),
    ("EUR/USD", "FX major", "FX", True),
    ("GBP/USD", "FX major", "FX", True),
    ("USD/JPY", "FX major", "FX", True),
    ("AUD/USD", "FX major", "FX", True),
    ("EUR/JPY", "FX cross", "FX", True),
    ("XAU/USD", "metal", "commodity", True),
    ("XAG/USD", "metal", "commodity", True),
    ("WTICO/USD", "energy", "commodity", True),
    ("NATGAS/USD", "energy", "commodity", True),
    ("CORN/USD", "agricultural", "commodity", True),
    ("BTC/USD", "crypto", "crypto", True),
]


def slug(symbol: str) -> str:
    return symbol.replace("/", "_").replace(".", "_")


def _page(key: str, symbol: str, start: datetime, end: datetime, base: int = 1):
    """One page, with a rate limit treated as a wait rather than a fault.

    Several shards of this fetch run at once and the vendor answers a
    burst with 429. P804's retry treats that like any other error and
    gives up after six quick attempts; here it backs off for minutes,
    because the right response to being asked to slow down is to slow
    down.
    """
    params = {
        "symbol": symbol,
        "timeframe": f"{base}m",
        "start": start.strftime("%Y-%m-%dT%H:%M:%S"),
        "end": end.strftime("%Y-%m-%dT%H:%M:%S"),
        "order": "asc",
        "limit": str(PAGE),
    }
    delay = 5.0
    for attempt in range(12):
        try:
            return _request(key, "/candles", params)
        except HTTPError as exc:
            if exc.code != 429 or attempt == 11:
                raise
        except (URLError, TimeoutError):
            if attempt == 11:
                raise
        time.sleep(delay)
        delay = min(delay * 1.6, 120.0)
    raise AssertionError("unreachable")


def fetch_year(key: str, symbol: str, year: int, base: int = 1) -> list[tuple]:
    """Every bar of one calendar year at one base timeframe, packed."""
    out: list[tuple] = []
    cursor = datetime(year, 1, 1, tzinfo=UTC)
    end = datetime(year + 1, 1, 1, tzinfo=UTC)
    while cursor < end:
        page = _page(key, symbol, cursor, end, base)
        if not page:
            break
        for row in page:
            ts = str(row["ts"]).replace("T", " ")[:19]
            t = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC)
            out.append(
                (
                    int(t.timestamp()) // 60,
                    float(row["open"]),
                    float(row["high"]),
                    float(row["low"]),
                    float(row["close"]),
                )
            )
        if len(page) < PAGE:
            break
        last = max(str(r["ts"]) for r in page)
        cursor = datetime.strptime(
            last.replace("T", " ")[:19], "%Y-%m-%d %H:%M:%S"
        ).replace(tzinfo=UTC) + timedelta(seconds=1)
    return out


def load_year(key: str, symbol: str, year: int, base: int = 1) -> list[tuple]:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{slug(symbol)}-{base}m-{year}.pkl"
    if path.exists():
        return pickle.loads(path.read_bytes())
    rows = fetch_year(key, symbol, year, base)
    path.write_bytes(pickle.dumps(rows, protocol=5))
    return rows


def have(symbol: str, base: int) -> int:
    """How many years of this base are cached."""
    return sum(
        1
        for year in range(START_YEAR, END_YEAR + 1)
        if (CACHE / f"{slug(symbol)}-{base}m-{year}.pkl").exists()
    )


def load(symbol: str, base: int = 1) -> list[tuple]:
    """Every cached bar of one base timeframe in the window, in order."""
    out: list[tuple] = []
    for year in range(START_YEAR, END_YEAR + 1):
        path = CACHE / f"{slug(symbol)}-{base}m-{year}.pkl"
        if path.exists():
            out.extend(pickle.loads(path.read_bytes()))
    out.sort(key=lambda r: r[0])
    return out


def main() -> int:
    """Fetch one base timeframe for the shard named on the command line.

    Called as `tape.py 5 QQQ SPY ...`. The five-minute pass is run
    first because it completes four of the six timeframes; the three-
    and one-minute passes follow and fill in the other two.
    """
    key = api_key(REPO / "apps" / "core" / ".env")
    base = int(sys.argv[1])
    wanted = sys.argv[2:] or [s for s, _, _, _ in UNIVERSE]
    for symbol in wanted:
        started = time.time()
        total = 0
        for year in range(START_YEAR, END_YEAR + 1):
            total += len(load_year(key, symbol, year, base))
        print(
            f"{symbol:12s} {base}m {total:>9,} bars  {time.time() - started:7.1f}s",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
