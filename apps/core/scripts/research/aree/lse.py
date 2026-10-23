"""AREE data layer: LSE Vault 1-minute candles, with a partition guard.

The guard runs BEFORE any request. A window that touches a reserved,
consumed or forward period is refused, so this module cannot read data
the pilot's preregistration forbids, even by accident.

* Credentials: none are read here. In the cloud container the egress
  proxy authenticates `api.londonstrategicedge.com`; locally, set
  `LSE_API_KEY` in the environment (never in a file, never committed).
* Cache: AREE's own directory only (`AREE_CACHE`, default under the
  session scratchpad). It is never shared with another programme
  (PEI-Q1 isolation, docs/evidence/aree/00).
* Throttle: at most `MAX_CALLS_PER_MIN` requests, well under the vendor's
  200/min, because the API key's quota is shared with other Aurum work.
* Nothing is corrected, filled or repaired here. Raw vendor rows only.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

BASE_URL = "https://api.londonstrategicedge.com/vault"
USER_AGENT = "aurum-aree-pilot/1.0 (+research, historical-only, read-only)"
PAGE_LIMIT = 5000
MAX_CALLS_PER_MIN = 30

# Periods the pilot may NOT read. [start, end) in UTC dates.
FORBIDDEN = (
    (
        date(1990, 1, 1),
        date(2008, 1, 1),
        "RESERVED: pre-sample 2005-2007, never read "
        "by the open-drift family; use needs an ADR-0016 human unlock",
    ),
    (
        date(2023, 1, 1),
        date(2026, 10, 1),
        "CONSUMED: P911 holdout calendar " "(holdout_lock.json, 2026-10-09)",
    ),
    (date(2026, 10, 1), date(2100, 1, 1), "FORWARD: untouched confirmation data"),
)

DEFAULT_CACHE = Path(
    "/tmp/claude-0/-home-user/545a0fa5-9849-5066-ac60-532e375ba56e/scratchpad/aree-cache"
)


class ForbiddenPartitionError(RuntimeError):
    pass


def guard(start: date, end: date) -> None:
    """Raise if [start, end) overlaps any forbidden period."""
    for lo, hi, why in FORBIDDEN:
        if start < hi and end > lo:
            raise ForbiddenPartitionError(f"{start}..{end} overlaps {lo}..{hi}: {why}")


_calls: list[float] = []


def _throttle() -> None:
    now = time.monotonic()
    while _calls and now - _calls[0] > 60:
        _calls.pop(0)
    if len(_calls) >= MAX_CALLS_PER_MIN:
        time.sleep(60 - (now - _calls[0]) + 0.1)
    _calls.append(time.monotonic())


def _request(params: dict[str, str]) -> list[dict[str, object]]:
    url = f"{BASE_URL}/candles?{urllib.parse.urlencode(params)}"
    headers = {"User-Agent": USER_AGENT}
    key = os.environ.get("LSE_API_KEY")
    if key:
        headers["x-api-key"] = key
    delay = 2.0
    for attempt in range(6):
        _throttle()
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=120) as resp:
                payload = json.loads(resp.read().decode())
            if not isinstance(payload, list):
                raise RuntimeError(f"unexpected payload: {str(payload)[:200]}")
            return payload
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError):
            if attempt == 5:
                raise
            time.sleep(delay)
            delay = min(delay * 2, 120.0)
    raise AssertionError("unreachable")


def fetch_year(symbol: str, year: int) -> list[dict[str, object]]:
    start, end = date(year, 1, 1), date(year + 1, 1, 1)
    guard(start, end)
    rows: list[dict[str, object]] = []
    cursor = datetime(year, 1, 1, tzinfo=UTC)
    stop = datetime(year + 1, 1, 1, tzinfo=UTC)
    while cursor < stop:
        page = _request(
            {
                "symbol": symbol,
                "timeframe": "1m",
                "start": cursor.strftime("%Y-%m-%dT%H:%M:%S"),
                "end": stop.strftime("%Y-%m-%dT%H:%M:%S"),
                "order": "asc",
                "limit": str(PAGE_LIMIT),
            }
        )
        if not page:
            break
        rows.extend(page)
        if len(page) < PAGE_LIMIT:
            break
        last = max(str(r["ts"]) for r in page)[:19].replace("T", " ")
        cursor = datetime.strptime(last, "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC)
        cursor += timedelta(seconds=1)
    return rows


def load(
    symbol: str, years: range, cache: Path = DEFAULT_CACHE
) -> list[dict[str, object]]:
    """Year-by-year cached load; writes a sha256 manifest beside the cache."""
    cache = Path(os.environ.get("AREE_CACHE", cache))
    cache.mkdir(parents=True, exist_ok=True)
    out: list[dict[str, object]] = []
    for y in years:
        guard(date(y, 1, 1), date(y + 1, 1, 1))
        f = cache / f"{symbol.replace('/', '')}_1m_{y}.json"
        if not f.exists():
            rows = fetch_year(symbol, y)
            tmp = f.with_suffix(".tmp")
            tmp.write_text(json.dumps(rows))
            tmp.rename(f)
        out.extend(json.loads(f.read_text()))
    return out


def manifest(cache: Path = DEFAULT_CACHE) -> dict[str, dict[str, object]]:
    cache = Path(os.environ.get("AREE_CACHE", cache))
    return {
        f.name: {
            "sha256": hashlib.sha256(f.read_bytes()).hexdigest(),
            "bytes": f.stat().st_size,
        }
        for f in sorted(cache.glob("*_1m_*.json"))
    }
