"""M93-Zero recorder: trades + top-of-book, free, unauthenticated.

Records the two streams needed to answer the only question that decides whether
Phase 3 should exist: can any information at these horizons survive the fee?

No book reconstruction, no authentication, no persistent host, no MBO.
"""

from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path

import websockets

OUT = Path(sys.argv[1])
SECONDS = int(sys.argv[2])
PRODUCTS = sys.argv[3].split(",")

URL = "wss://ws-feed.exchange.coinbase.com"


async def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    files = {p: (OUT / f"{p}.jsonl").open("w") for p in PRODUCTS}
    counts = dict.fromkeys(PRODUCTS, 0)
    sub = {
        "type": "subscribe",
        "product_ids": PRODUCTS,
        "channels": ["matches", "ticker"],
    }
    end = time.time() + SECONDS
    while time.time() < end:
        try:
            async with websockets.connect(URL, max_size=None) as ws:
                await ws.send(json.dumps(sub))
                while time.time() < end:
                    raw = await asyncio.wait_for(ws.recv(), timeout=30)
                    m = json.loads(raw)
                    if m.get("type") not in ("match", "ticker"):
                        continue
                    p = m.get("product_id")
                    if p not in files:
                        continue
                    m["_recv"] = time.time()
                    files[p].write(json.dumps(m, separators=(",", ":")) + "\n")
                    counts[p] += 1
        except Exception as e:
            print(f"reconnect after {type(e).__name__}: {str(e)[:80]}", flush=True)
            await asyncio.sleep(2)
    for f in files.values():
        f.close()
    print(json.dumps(counts))


asyncio.run(main())
