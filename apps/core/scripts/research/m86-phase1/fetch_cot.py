"""Fetch COT + weekly candles for the pre-registered instrument set.

Paced at ~1 request/second. The vendor allows 200/min; a tight loop earned a
403, so this stays well inside the budget of a small provider.
"""

import json
import os
import time
import urllib.parse
import urllib.request

KEY = os.environ["LSE_KEY"]
B = "https://api.londonstrategicedge.com/vault"
OUT = os.environ["OUT"]
UA = "aurum-core-research-m86/1.0 (+internal, research-only)"


def get(path, **params):
    q = urllib.parse.urlencode(params)
    # Cloudflare (error 1010) rejects the default urllib User-Agent; the repo's
    # own _lse_http client sets one for the same reason.
    r = urllib.request.Request(
        f"{B}{path}?{q}",
        headers={"x-api-key": KEY, "User-Agent": UA},
    )
    for attempt in range(5):
        try:
            with urllib.request.urlopen(r, timeout=90) as resp:
                time.sleep(1.0)
                return json.loads(resp.read())
        except Exception:
            if attempt == 4:
                raise
            time.sleep(3 * (attempt + 1))


PAIRS = [
    ("GC", "XAU/USD"),
    ("SI", "XAG/USD"),
    ("CL", "WTICO/USD"),
    ("E6", "EUR/USD"),
    ("B6", "GBP/USD"),
    ("ES", "SPX500/USD"),
]
out = {}
for cot_sym, px in PAIRS:
    cot = get("/ref/cot", symbol=cot_sym, limit=5000)
    cot.sort(key=lambda r: r["date"])
    candles = get("/candles", symbol=px, timeframe="1w", start="2010-01-01", limit=5000)
    candles.sort(key=lambda c: c["ts"])
    out[cot_sym] = {"price_symbol": px, "cot": cot, "candles": candles}
    print(
        f"  {cot_sym:3} -> {px:12} cot={len(cot):>4} "
        f"({cot[0]['date']} .. {cot[-1]['date']})  weekly={len(candles):>4} "
        f"({candles[0]['ts'][:10]} .. {candles[-1]['ts'][:10]})",
        flush=True,
    )

with open(OUT, "w") as fh:
    json.dump(out, fh)
print("FETCH COMPLETE")
