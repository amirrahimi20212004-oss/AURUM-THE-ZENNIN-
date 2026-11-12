"""BILLABLE download of the approved joint data ONLY (owner: "AURUM — JOINT MMF + M-R2 DATA AUTHORIZATION").

Hard rules:
* exactly three hard-coded requests (NQ.FUT ohlcv-1m 2010-06-06..2017-01-01; two NQ.FUT ohlcv-1h samples);
* refuses unless APPROVAL_JOINT_PURCHASE.json matches them, records the owner's confirmation of available credits
  and of the remaining monthly allowance, and states a cap;
* refuses unless FREEZE_RECORD.json exists and every frozen file still matches its hash;
* re-quotes every request (free) immediately before downloading; refuses if the sum exceeds the cap or the confirmed
  credit/allowance;
* refuses to re-download any file that exists; NO automatic retries: any error stops the script and is logged, so
  a failure cannot create a second charge.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "research/two_model/e1"))
from dbquote import call  # noqa: E402  (free metadata endpoints only)

DATA = Path("/home/user/aurum_data/databento")
REQUESTS = {
    "m1": dict(dataset="GLBX.MDP3", start="2010-06-06", end="2017-01-01", symbols="NQ.FUT", schema="ohlcv-1m", stype_in="parent"),
    "h1a": dict(dataset="GLBX.MDP3", start="2013-02-24", end="2013-04-08", symbols="NQ.FUT", schema="ohlcv-1h", stype_in="parent"),
    "h1b": dict(dataset="GLBX.MDP3", start="2016-11-27", end="2016-12-20", symbols="NQ.FUT", schema="ohlcv-1h", stype_in="parent"),
}
PATHS = {"m1": DATA / "ohlcv-1m/NQ_FUT_ohlcv1m_20100606_20170101.dbn.zst",
         "h1a": DATA / "ohlcv-1h/NQ_FUT_ohlcv1h_sample_20130224_20130408.dbn.zst",
         "h1b": DATA / "ohlcv-1h/NQ_FUT_ohlcv1h_sample_20161127_20161220.dbn.zst"}


def frozen_ok():
    frz = json.load(open(HERE / "FREEZE_RECORD.json"))
    for rel, h in frz["files"].items():
        if hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != h:
            sys.exit(f"REFUSED: {rel} changed after the freeze")


def main():
    ap = HERE / "APPROVAL_JOINT_PURCHASE.json"
    if not ap.exists():
        sys.exit("REFUSED: no APPROVAL_JOINT_PURCHASE.json")
    a = json.loads(ap.read_text())
    if a.get("requests") != REQUESTS:
        sys.exit("REFUSED: approved requests differ from the hard-coded requests")
    for k in ("cap_usd", "owner_confirmed_available_credit_usd", "owner_confirmed_monthly_allowance_remaining_usd"):
        if not isinstance(a.get(k), (int, float)):
            sys.exit(f"REFUSED: approval lacks {k}")
    frozen_ok()
    if any(p.exists() for p in PATHS.values()):
        sys.exit("REFUSED: a target file already exists; not re-billing")
    quotes = {k: dict(cost=float(call("get_cost", **r, stype_out="instrument_id")),
                      records=int(call("get_record_count", **r, stype_out="instrument_id"))) for k, r in REQUESTS.items()}
    total = sum(q["cost"] for q in quotes.values())
    limit = min(a["cap_usd"], a["owner_confirmed_available_credit_usd"], a["owner_confirmed_monthly_allowance_remaining_usd"])
    log = dict(started_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"), quotes=quotes, total_quoted_usd=total,
               limit_usd=limit, requests={k: dict(**r, quoted_records=quotes[k]["records"], quoted_usd=quotes[k]["cost"]) for k, r in REQUESTS.items()},
               downloads={})
    print(f"re-quoted total ${total:.4f}; limit ${limit:.2f}", flush=True)
    if total > limit:
        json.dump(dict(log, refused="quote exceeds limit"), open(HERE / "fetch_log.json", "w"), indent=1)
        sys.exit("REFUSED: re-quote exceeds the cap or the confirmed credit/allowance")
    import databento as db
    client = db.Historical("proxy-injected")
    for k in ("h1a", "h1b", "m1"):                              # small samples first
        PATHS[k].parent.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        try:
            client.timeseries.get_range(path=str(PATHS[k]), **REQUESTS[k])
        except Exception as e:                                   # no retry: record and stop
            log["downloads"][k] = dict(error=repr(e)[:500])
            json.dump(log, open(HERE / "fetch_log.json", "w"), indent=1)
            sys.exit(f"STOPPED on {k}: {e!r}. No retry made.")
        log["downloads"][k] = dict(path=str(PATHS[k]), bytes=PATHS[k].stat().st_size, seconds=round(time.time() - t0, 1),
                                   sha256=hashlib.sha256(PATHS[k].read_bytes()).hexdigest())
        json.dump(log, open(HERE / "fetch_log.json", "w"), indent=1)
        print(k, log["downloads"][k], flush=True)
    log["finished_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    json.dump(log, open(HERE / "fetch_log.json", "w"), indent=1)


if __name__ == "__main__":
    main()
