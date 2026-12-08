"""Stage 0 purchase (NOT RUN; requires APPROVAL_STAGE0_PURCHASE.json from the owner).

Refuses unless: the approval file names the cap and the owner-confirmed credit / monthly allowance; every frozen file
matches FREEZE_RECORD_STAGE0.json; a fresh re-quote of exactly the frozen requests (eligible_and_quote.json) is within
min(cap, credit, allowance). One attempt per request, no retries, write-once, 09:58-10:03 ET windows only.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DEST = Path("/home/user/aurum_data/databento/opra/qqq_cbbo1m_stage0")
REQ = HERE / "eligible_and_quote.json"


def frozen_ok():
    frz = json.loads((HERE / "FREEZE_RECORD_STAGE0.json").read_text())
    for rel, h in frz["files"].items():
        if hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != h:
            sys.exit(f"REFUSED: {rel} changed after the freeze")
    return frz


def requests():
    q = json.loads(REQ.read_text())
    out = []
    for r in q["requests"]:
        s = pd.Timestamp(f"{r['date']} 09:58").tz_localize("America/New_York").tz_convert("UTC")
        e = pd.Timestamp(f"{r['date']} 10:03").tz_localize("America/New_York").tz_convert("UTC")
        assert r["date"] <= "2016-12-30"
        out.append((r["date"], r["expiry"], dict(dataset="OPRA.PILLAR", symbols=r["symbols"], stype_in="raw_symbol",
                                                 schema="cbbo-1m", start=s.isoformat(), end=e.isoformat())))
    return out


def main():
    ap = HERE / "APPROVAL_STAGE0_PURCHASE.json"
    if not ap.exists():
        sys.exit("REFUSED: no APPROVAL_STAGE0_PURCHASE.json")
    a = json.loads(ap.read_text())
    for k in ("cap_usd", "owner_confirmed_available_credit_usd", "owner_confirmed_monthly_allowance_remaining_usd"):
        if not isinstance(a.get(k), (int, float)):
            sys.exit(f"REFUSED: approval lacks {k}")
    frozen_ok()
    if DEST.exists() and any(DEST.iterdir()):
        sys.exit("REFUSED: destination not empty (write-once)")
    import databento as db
    c = db.Historical("proxy-injected")
    reqs = requests()
    total = sum(float(c.metadata.get_cost(**r)) for _, _, r in reqs)
    limit = min(a["cap_usd"], a["owner_confirmed_available_credit_usd"], a["owner_confirmed_monthly_allowance_remaining_usd"])
    log = dict(started_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"), requote_usd=total, limit_usd=limit,
               n_requests=len(reqs), downloads=[])
    if total > limit:
        (HERE / "fetch_log_stage0.json").write_text(json.dumps(dict(log, refused="re-quote exceeds limit"), indent=1))
        sys.exit("REFUSED: re-quote exceeds limit")
    DEST.mkdir(parents=True, exist_ok=True)
    for d, ex, r in reqs:
        p = DEST / f"QQQ_cbbo1m_{d}_{ex}.dbn.zst"
        try:
            c.timeseries.get_range(path=str(p), **r)
            log["downloads"].append(dict(date=d, expiry=ex, bytes=p.stat().st_size,
                                         sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
        except Exception as e:                                   # no retry: recorded and the run continues
            log["downloads"].append(dict(date=d, expiry=ex, error=f"{type(e).__name__}: {str(e)[:200]}"))
    (HERE / "fetch_log_stage0.json").write_text(json.dumps(log, indent=1))
    print(f"re-quote ${total:.4f}; downloads {sum('sha256' in x for x in log['downloads'])}/{len(reqs)}")


if __name__ == "__main__":
    main()
