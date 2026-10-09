"""P804 fetch driver — pull and cache every 5-minute bar the run needs."""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from data import api_key, load

REPO = Path(__file__).resolve().parents[5]
CACHE = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/p804/cache"
)

# The paper's own instruments first, then the rest of Aurum's held
# universe that has a regular-session open at all.
SYMBOLS = ["QQQ", "TQQQ", "SPY", "GLD", "TLT", "HYG"]
YEARS = range(2008, 2027)


def main() -> int:
    key = api_key(REPO / "apps" / "core" / ".env")
    for symbol in SYMBOLS:
        started = time.time()
        rows = load(key, symbol, YEARS, CACHE)
        print(
            f"{symbol:6s} {len(rows):>9,} rows  {time.time() - started:6.1f}s",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
