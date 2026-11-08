"""Minimal LSE Data 3.0 export client (download.londonstrategicedge.com/v3).

Authentication is supplied ONLY by the environment's network proxy, which
injects the X-API-Key header. This module never reads, stores or logs a key;
it sends a fixed placeholder that the proxy overwrites.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "https://download.londonstrategicedge.com/v3"
HEADERS = {"X-API-Key": "proxy-injected", "User-Agent": "aurum-research (lse3-export)"}


def get(path: str, params: dict | None = None, timeout: float = 120.0):
    url = f"{BASE}{path}" + (("?" + urllib.parse.urlencode(params)) if params else "")
    for attempt in range(6):
        req = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, dict(r.headers), r.read()
        except urllib.error.HTTPError as e:
            body = e.read()
            if e.code in (429, 503) and attempt < 5:
                wait = float(e.headers.get("Retry-After") or 2 ** (attempt + 1))
                time.sleep(min(wait, 60))
                continue
            return e.code, dict(e.headers), body
    raise RuntimeError("unreachable")


def export(market: str, symbol: str, timeframe: str, start: str, end: str, dest: Path,
           data: str = "candles", fmt: str = "parquet") -> dict:
    params = dict(market=market, symbol=symbol, timeframe=timeframe, data=data,
                  format=fmt, prepare=1, adjusted=1)
    params["from"], params["to"] = start, end
    status, headers, body = get("/export", params, timeout=1800)
    if status not in (200, 202):
        raise RuntimeError(f"export refused HTTP {status}: {body[:400]!r}")
    if status == 200 and "json" not in (headers.get("Content-Type") or headers.get("content-type") or ""):
        return _save(body, headers, dest, market, symbol, timeframe, data, start, end,
                     headers.get("x-export-job") or headers.get("X-Export-Job"))
    job = json.loads(body)
    jid = job["job_id"]
    while job.get("status") not in ("ready", "done", "complete", "completed"):
        if job.get("status") in ("failed", "expired"):
            raise RuntimeError(f"job {jid} {job.get('status')}: {job.get('error')}")
        time.sleep(3)
        status, _, body = get(f"/jobs/{jid}")
        job = json.loads(body)
        print(f"  job {jid[:8]} {job.get('status')} {job.get('progress')}", file=sys.stderr)
    status, headers, blob = get(f"/jobs/{jid}/file", timeout=1800)
    if status != 200:
        raise RuntimeError(f"file HTTP {status}: {blob[:300]!r}")
    return _save(blob, headers, dest, market, symbol, timeframe, data, start, end, jid)


def _save(blob, headers, dest, market, symbol, timeframe, data, start, end, jid):
    sha = hashlib.sha256(blob).hexdigest()
    expect = headers.get("x-checksum-sha256") or headers.get("X-Checksum-Sha256")
    if expect and expect != sha:
        raise RuntimeError(f"checksum mismatch {sha} != {expect}")
    dest.write_bytes(blob)
    meta = dict(market=market, symbol=symbol, timeframe=timeframe, data=data, start=start, end=end,
                bytes=len(blob), sha256=sha, vendor_checksum=expect, job_id=jid,
                retrieved_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    dest.with_suffix(dest.suffix + ".json").write_text(json.dumps(meta, indent=2))
    return meta


if __name__ == "__main__":
    m, s, tf, a, b, out = sys.argv[1:7]
    print(json.dumps(export(m, s, tf, a, b, Path(out))))
