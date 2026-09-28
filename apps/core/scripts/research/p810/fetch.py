"""P810 universe fetch — every instrument the vendor serves at five minutes.

Durability is partly a question of whether the rule works anywhere else,
and the six instruments P804 held are not enough to answer it. These
nine were found by probing the vendor and are added so the edge can be
re-estimated on markets that had no part in anything measured so far:
other index trackers, sectors, a leveraged pair, commodities and
credit.

Nothing about the rule changes. The same reconstruction runs on each.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))

from data import api_key, load

REPO = Path(__file__).resolve().parents[5]
CACHE = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/p804/cache"
)

# P804's six, then the nine P810 adds.
HELD = ["QQQ", "TQQQ", "SPY", "GLD", "TLT", "HYG"]
ADDED = ["IWM", "DIA", "EEM", "XLF", "XLE", "SLV", "SMH", "SOXL", "GDX"]
YEARS = range(2008, 2027)


def main() -> int:
    key = api_key(REPO / "apps" / "core" / ".env")
    for symbol in ADDED:
        started = time.time()
        rows = load(key, symbol, YEARS, CACHE)
        print(
            f"{symbol:6s} {len(rows):>9,} rows  {time.time() - started:6.1f}s",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
