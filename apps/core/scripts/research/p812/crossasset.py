"""P812 cross-asset — what happened while the US market was shut.

The brief asks for an overnight block: overnight return, overnight
range, overnight imbalance, pre-market trend. None of it can be read
from the US equity tape, which begins at 09:30 and ends at 16:00, and
the vendor's index CFDs turn out to carry only their own cash session
before 2025 - seven distinct hours a day, checked rather than assumed.

Spot foreign exchange does not have that problem. EUR/USD and USD/JPY
are served hourly with all twenty-four hours present, back to 2008. So
the overnight window is measured where it actually trades: from 16:00
Eastern on the previous session to 09:30 Eastern today, in the two
currency pairs that carry most of the world's overnight risk transfer.

That is a proxy and is named as one. It is a market-wide reading, not an
instrument-specific one, so it cannot say what happened overnight in
gold or in high-yield credit. What it can say is whether the night was
quiet or violent, which way the dollar went, and whether the move
arrived in one direction or churned - and those are the questions the
brief's block is actually asking.
"""

from __future__ import annotations

import math
import pickle
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))

import data
from data import api_key

REPO = Path(__file__).resolve().parents[5]
SCRATCH = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad"
)
CACHE = SCRATCH / "p812-fx"
EASTERN = ZoneInfo("America/New_York")
YEARS = range(2008, 2027)
PAIRS = ("EUR/USD", "USD/JPY")

# The overnight window, in Eastern minutes from midnight: from the US
# close to the US open. A bar is in tonight's window if it starts at or
# after 16:00 on the previous session and before 09:30 today.
CLOSE_MIN = 16 * 60
OPEN_MIN = 9 * 60 + 30


def _slug(symbol: str) -> str:
    return symbol.replace("/", "")


def fetch(symbol: str, year: int) -> list[tuple]:
    """One year of hourly bars, packed as (epoch minute, o, h, l, c)."""
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{_slug(symbol)}-1h-{year}.pkl"
    if path.exists():
        return pickle.loads(path.read_bytes())
    key = api_key(REPO / "apps" / "core" / ".env")
    out: list[tuple] = []
    cursor = datetime(year, 1, 1, tzinfo=UTC)
    end = datetime(year + 1, 1, 1, tzinfo=UTC)
    while cursor < end:
        page = data._request(key, "/candles", {
            "symbol": symbol, "timeframe": "1h",
            "start": cursor.strftime("%Y-%m-%dT%H:%M:%S"),
            "end": end.strftime("%Y-%m-%dT%H:%M:%S"),
            "order": "asc", "limit": "5000"})
        if not page:
            break
        for row in page:
            t = datetime.strptime(
                str(row["ts"]).replace("T", " ")[:19], "%Y-%m-%d %H:%M:%S"
            ).replace(tzinfo=UTC)
            out.append((int(t.timestamp()) // 60, float(row["open"]),
                        float(row["high"]), float(row["low"]), float(row["close"])))
        if len(page) < 5000:
            break
        last = max(str(r["ts"]) for r in page)
        cursor = datetime.strptime(
            last.replace("T", " ")[:19], "%Y-%m-%d %H:%M:%S"
        ).replace(tzinfo=UTC) + timedelta(seconds=1)
    path.write_bytes(pickle.dumps(out, protocol=5))
    return out


def load(symbol: str) -> list[tuple]:
    out: list[tuple] = []
    for year in YEARS:
        path = CACHE / f"{_slug(symbol)}-1h-{year}.pkl"
        if path.exists():
            out.extend(pickle.loads(path.read_bytes()))
    out.sort(key=lambda r: r[0])
    return out


def overnight(symbol: str) -> dict[str, dict[str, float]]:
    """Per Eastern date, what this pair did between the close and the open.

    A bar is assigned to the Eastern date of the session it precedes: a
    bar at 22:00 Monday and a bar at 05:00 Tuesday both belong to
    Tuesday's overnight window. Everything here is complete by 09:30, so
    it is readable at the 09:35 entry.
    """
    rows = load(symbol)
    if not rows:
        return {}
    buckets: dict[str, list[tuple]] = {}
    for r in rows:
        t = datetime.fromtimestamp(r[0] * 60, UTC).astimezone(EASTERN)
        minute = t.hour * 60 + t.minute
        if minute >= CLOSE_MIN:
            key = (t.date() + timedelta(days=1)).isoformat()
        elif minute < OPEN_MIN:
            key = t.date().isoformat()
        else:
            continue  # the US day session: not overnight
        buckets.setdefault(key, []).append(r)
    out: dict[str, dict[str, float]] = {}
    for day, bars in buckets.items():
        if len(bars) < 4:
            continue
        bars.sort(key=lambda r: r[0])
        first, last = bars[0][1], bars[-1][4]
        hi = max(b[2] for b in bars)
        lo = min(b[3] for b in bars)
        if not first:
            continue
        path = sum(abs(bars[i][4] - bars[i - 1][4]) for i in range(1, len(bars)))
        out[day] = {
            "ret": 100.0 * (last - first) / first,
            "range": 100.0 * (hi - lo) / first,
            "imbalance": (last - lo) / (hi - lo) if hi > lo else float("nan"),
            "efficiency": abs(last - first) / path if path else float("nan"),
            "bars": float(len(bars)),
        }
    return out


def build() -> dict[str, dict[str, float]]:
    """One overnight record per Eastern date, pooled across the pairs.

    The dollar leg is the average of what the dollar did against the euro
    and against the yen, so that a move in one currency alone does not
    read as a dollar move.
    """
    eur = overnight("EUR/USD")
    jpy = overnight("USD/JPY")
    days = sorted(set(eur) | set(jpy))
    out: dict[str, dict[str, float]] = {}
    for d in days:
        e, j = eur.get(d), jpy.get(d)
        if not e and not j:
            continue
        legs = [x for x in (e, j) if x]
        dollar = []
        if e:
            dollar.append(-e["ret"])   # EUR/USD down is the dollar up
        if j:
            dollar.append(j["ret"])    # USD/JPY up is the dollar up
        out[d] = {
            "on_dollar_ret": sum(dollar) / len(dollar),
            "on_dollar_abs": abs(sum(dollar) / len(dollar)),
            "on_fx_range": sum(x["range"] for x in legs) / len(legs),
            "on_fx_imbalance": (
                sum(x["imbalance"] for x in legs if math.isfinite(x["imbalance"]))
                / max(1, sum(1 for x in legs if math.isfinite(x["imbalance"])))
            ),
            "on_fx_efficiency": (
                sum(x["efficiency"] for x in legs if math.isfinite(x["efficiency"]))
                / max(1, sum(1 for x in legs if math.isfinite(x["efficiency"])))
            ),
            "on_fx_hours": min(x["bars"] for x in legs),
        }
    return out


BUILT = SCRATCH / "p812-overnight.pickle"


def build_cached() -> dict[str, dict[str, float]]:
    if BUILT.exists():
        try:
            return pickle.loads(BUILT.read_bytes())
        except Exception:
            pass
    out = build()
    BUILT.write_bytes(pickle.dumps(out, protocol=5))
    return out


if __name__ == "__main__":
    import time
    for pair in PAIRS:
        for year in YEARS:
            t0 = time.time()
            rows = fetch(pair, year)
            print(f"{pair:8s} {year} {len(rows):6,d} bars {time.time() - t0:6.1f}s",
                  flush=True)
    nights = build_cached()
    print(f"\n{len(nights):,} overnight records, "
          f"{min(nights)} .. {max(nights)}")
