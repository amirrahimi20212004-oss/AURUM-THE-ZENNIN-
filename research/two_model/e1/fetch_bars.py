"""Gated BILLABLE download of DEV-period CME NQ 1m bars ONLY (owner approval 2026-11-08).
Refuses unless APPROVAL_DEV_BARS.json matches this exact request; re-quotes (free) and aborts above the cap.
Validation/holdout ranges and any other schema are structurally impossible from this script."""
import json
import sys
import time
from pathlib import Path

import databento as db

from dbquote import call

HERE = Path(__file__).resolve().parent
OUT = Path("/home/user/aurum_data/databento/ohlcv-1m/NQ_c0_ohlcv1m_DEV_20170402_20220101.dbn.zst")
REQ = dict(dataset="GLBX.MDP3", start="2017-04-02", end="2022-01-01", symbols="NQ.c.0", schema="ohlcv-1m",
           stype_in="continuous")
ap = HERE / "APPROVAL_DEV_BARS.json"
if not ap.exists():
    sys.exit("REFUSED: no APPROVAL_DEV_BARS.json")
a = json.loads(ap.read_text())
if a.get("request") != REQ:
    sys.exit("REFUSED: approved request differs from the hard-coded DEV-bars request")
if REQ["end"] > "2022-01-01" or REQ["schema"] != "ohlcv-1m":
    sys.exit("REFUSED: outside DEV bars")
if OUT.exists():
    sys.exit(f"REFUSED: already downloaded ({OUT}); not re-billing")
q = float(call("get_cost", **REQ, stype_out="instrument_id"))
print(f"re-quote ${q:.4f} (cap ${a['max_usd']:.2f})", flush=True)
if q > a["max_usd"]:
    sys.exit("REFUSED: re-quote exceeds cap")
OUT.parent.mkdir(parents=True, exist_ok=True)
t0 = time.time()
db.Historical("proxy-injected").timeseries.get_range(path=str(OUT), **REQ)
print(f"FETCH DONE {OUT.name} {OUT.stat().st_size} bytes in {time.time()-t0:.1f}s; quoted ${q:.4f}", flush=True)
