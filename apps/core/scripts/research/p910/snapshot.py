"""P910 Phase 2 — fetch the raw inputs once and freeze them with hashes.

Two sources, never mixed:
    FTMO   https://ftmo.com/wp-json/ftmo/symbols  (official; the JSON that
           ftmo.com/en/symbols/ renders) -- contract specs, commission,
           published swap rates. Fetched once before the preregistration
           and stored; this script does not refetch it unless asked.
    Yahoo  query1.finance.yahoo.com chart API, 1y daily (AGGREGATOR) --
           reference prices for notional, volatility and ATR only.

Writes docs/evidence/p910/raw/ and raw/manifest.json (UTC fetch time,
URL, sha256, byte count). Re-running overwrites the Yahoo files; the
analysis reads whatever the manifest pins, so a re-fetch is a new
observation and must be recorded as such.
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

RAW = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p910" / "raw"
FTMO_URL = "https://ftmo.com/wp-json/ftmo/symbols"
FTMO_FILE = "ftmo_symbols_20261009T013702Z.json"
FTMO_FETCHED = "2026-10-09T01:37:02Z"
YAHOO = "https://query1.finance.yahoo.com/v8/finance/chart/{}?range=1y&interval=1d"

# FTMO symbol -> Yahoo reference ticker (frozen in 01-preregistration.md)
INSTRUMENTS = {
    "EUR/USD": "EURUSD=X", "GBP/USD": "GBPUSD=X", "USD/JPY": "JPY=X",
    "AUD/USD": "AUDUSD=X", "USD/CAD": "CAD=X", "USD/CHF": "CHF=X",
    "NZD/USD": "NZDUSD=X", "EUR/JPY": "EURJPY=X", "EUR/GBP": "EURGBP=X",
    "GBP/JPY": "GBPJPY=X", "XAU/USD": "GC=F", "XAG/USD": "SI=F",
    "US500.cash": "^GSPC", "US100.cash": "^NDX", "US30.cash": "^DJI",
    "US2000.cash": "^RUT", "GER40.cash": "^GDAXI", "EU50.cash": "^STOXX50E",
    "UK100.cash": "^FTSE", "JP225.cash": "^N225", "AUS200.cash": "^AXJO",
    "USOIL.cash": "CL=F", "UKOIL.cash": "BZ=F", "BTCUSD": "BTC-USD",
    "ETHUSD": "ETH-USD",
}


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def main(refetch_ftmo=False):
    RAW.mkdir(parents=True, exist_ok=True)
    man = {"ftmo": {"url": FTMO_URL, "file": FTMO_FILE, "fetched_utc": FTMO_FETCHED}}
    if refetch_ftmo:
        b = fetch(FTMO_URL)
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        man["ftmo"] = {"url": FTMO_URL, "file": f"ftmo_symbols_{stamp}.json",
                       "fetched_utc": stamp}
        (RAW / man["ftmo"]["file"]).write_bytes(b)
    fb = (RAW / man["ftmo"]["file"]).read_bytes()
    man["ftmo"].update(sha256=_sha(fb), bytes=len(fb))
    man["yahoo"] = {}
    for sym, tic in INSTRUMENTS.items():
        url = YAHOO.format(urllib.parse.quote(tic))
        name = "yahoo_" + "".join(c if c.isalnum() else "_" for c in tic) + ".json"
        for attempt in range(4):
            try:
                b = fetch(url)
                break
            except OSError as e:
                if attempt == 3:
                    man["yahoo"][sym] = {"ticker": tic, "error": str(e)}
                    b = None
                    break
                time.sleep(2 ** (attempt + 1))
        if b is None:
            continue
        (RAW / name).write_bytes(b)
        man["yahoo"][sym] = {"ticker": tic, "url": url, "file": name,
                             "fetched_utc": datetime.now(UTC).isoformat(timespec="seconds"),
                             "sha256": _sha(b), "bytes": len(b)}
        print(sym, tic, len(b))
    (RAW / "manifest.json").write_text(json.dumps(man, indent=1))


if __name__ == "__main__":
    main(refetch_ftmo="--refetch-ftmo" in sys.argv)
