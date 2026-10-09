"""P911 — fetch Dukascopy one-minute BID and ASK candles for the index CFDs.

Source: https://datafeed.dukascopy.com/datafeed/<SYM>/<YYYY>/<MM0>/<DD>/
{BID,ASK}_candles_min_1.bi5 -- the public historical feed behind
Dukascopy's own JForex/"Historical Data Feed" tools. MM0 is the 0-based
month. Each file is LZMA-compressed 24-byte big-endian records:
(uint32 seconds from 00:00 UTC of the file's day, uint32 open, uint32
close, uint32 low, uint32 high, float32 volume); prices are integers
scaled by POINT[sym].

Raw files stay in the session scratchpad and are NOT committed: they are
~250 MB and Dukascopy's terms allow personal use, not redistribution.
What is committed is the manifest (one sha256 per file) so a re-fetch
can be compared byte for byte.

Usage: python3 fetch.py [start YYYY-MM-DD] [end YYYY-MM-DD]
"""

from __future__ import annotations

import hashlib
import http.client
import json
import os
import queue
import ssl
import sys
import threading
import time
import urllib.parse
from datetime import date, timedelta
from pathlib import Path

SCRATCH = Path("/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
               "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/duka")
EV = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p911"
URL = "https://datafeed.dukascopy.com/datafeed/{s}/{y}/{m:02d}/{d:02d}/{side}_candles_min_1.bi5"
SYMBOLS = {"USA500IDXUSD": "US500", "USATECHIDXUSD": "US100",
           "DEUIDXEUR": "GER40"}
PACE = 0.35            # seconds between requests on one connection
BACKOFF_503 = 60       # the feed throttles bursts with HTTP 503
SIDES = ("BID", "ASK")
START, END = date(2015, 1, 1), date(2026, 9, 30)


def path_for(sym, day, side):
    return SCRATCH / sym / f"{day:%Y}" / f"{day:%m}" / f"{day:%d}_{side}.bi5"


HOST = "datafeed.dukascopy.com"
CA = "/root/.ccr/ca-bundle.crt"


def _conn():
    """One persistent HTTPS connection (through HTTPS_PROXY when set): the
    feed drops bursts of new connections, but serves a kept-alive one."""
    ctx = ssl.create_default_context(cafile=CA if os.path.exists(CA) else None)
    px = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    if px:
        u = urllib.parse.urlparse(px)
        c = http.client.HTTPSConnection(u.hostname, u.port, timeout=30, context=ctx)
        c.set_tunnel(HOST, 443)
        return c
    return http.client.HTTPSConnection(HOST, 443, timeout=30, context=ctx)


def get(c, sym, day, side, tries=8):
    """Fetch one file on connection c; returns (conn, status)."""
    p = path_for(sym, day, side)
    if p.exists():
        return c, "cached"
    url = URL.format(s=sym, y=day.year, m=day.month - 1, d=day.day, side=side)
    path = url.split(HOST, 1)[1]
    for k in range(tries):
        try:
            c.request("GET", path, headers={"User-Agent": "Mozilla/5.0"})
            r = c.getresponse()
            b = r.read()
            if r.status == 404:
                return c, "404"
            if r.status == 503:
                time.sleep(BACKOFF_503)
                continue
            if r.status != 200:
                raise OSError(f"HTTP {r.status}")
            time.sleep(PACE)
            p.parent.mkdir(parents=True, exist_ok=True)
            tmp = p.with_suffix(".part")
            tmp.write_bytes(b)
            tmp.rename(p)
            return c, "ok"
        except (OSError, http.client.HTTPException):
            c.close()
            time.sleep(min(30, 2 ** k))
            c = _conn()
    return c, "failed"


def days(a, b):
    d = a
    while d <= b:
        if d.weekday() < 5:            # sessions are Monday-Friday local
            yield d
        d += timedelta(days=1)


def main(a=START, b=END, workers=2):
    q = queue.Queue()
    for sym in SYMBOLS:
        for d in days(a, b):
            for side in SIDES:
                q.put((sym, d, side))
    status = {}
    lock = threading.Lock()

    def work():
        c = _conn()
        while True:
            try:
                sym, d, side = q.get_nowait()
            except queue.Empty:
                return
            c, st = get(c, sym, d, side)
            with lock:
                status[f"{sym}/{d}/{side}"] = st
                if len(status) % 500 == 0:
                    print(len(status), "done", flush=True)

    ts = [threading.Thread(target=work) for _ in range(workers)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    jobs = status
    bad = {k: v for k, v in status.items() if v in ("failed",)}
    print("jobs", len(jobs), "failed", len(bad), flush=True)
    man = {}
    for s in SYMBOLS:
        for p in sorted((SCRATCH / s).rglob("*.bi5")):
            man[str(p.relative_to(SCRATCH))] = hashlib.sha256(p.read_bytes()).hexdigest()
    EV.mkdir(parents=True, exist_ok=True)
    (EV / "raw_manifest.json").write_text(json.dumps(
        {"source": URL, "range": [str(a), str(b)], "n_files": len(man),
         "failed": sorted(bad), "files": man}, indent=0))


if __name__ == "__main__":
    args = [date.fromisoformat(x) for x in sys.argv[1:3]]
    main(*args) if args else main()
