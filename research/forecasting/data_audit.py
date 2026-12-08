"""Market Movement Forecasting: free data-coverage and cost audit (Databento metadata endpoints only; no purchase).
Uses research/two_model/e1/dbquote.py, whose hard guard refuses every non-metadata endpoint."""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0] / "two_model/e1"))
import dbquote as Q  # noqa: E402

START, END = "2010-06-06", "2017-01-01"
out = dict(note="free metadata only; quotes are not purchases", window=[START, END])
out["dataset_range"] = Q.call("get_dataset_range", method="GET", dataset="GLBX.MDP3")
cond = Q.call("get_dataset_condition", method="GET", dataset="GLBX.MDP3", start_date=START, end_date="2016-12-31")
out["condition_counts"] = dict(Counter(c["condition"] for c in cond))
out["degraded_or_missing_days"] = [c for c in cond if c["condition"] != "available"]
quotes = {}
for name, sym, stype, schema in (
        ("ohlcv-1m NQ.c.0 (calendar front month; same as held DEV)", "NQ.c.0", "continuous", "ohlcv-1m"),
        ("ohlcv-1m NQ.v.0 (volume-roll front month)", "NQ.v.0", "continuous", "ohlcv-1m"),
        ("ohlcv-1m NQ.FUT (all contracts, parent)", "NQ.FUT", "parent", "ohlcv-1m"),
        ("ohlcv-1h NQ.c.0", "NQ.c.0", "continuous", "ohlcv-1h"),
        ("ohlcv-1d NQ.c.0", "NQ.c.0", "continuous", "ohlcv-1d")):
    quotes[name] = Q.quote(START, END, schema, symbols=sym, stype_in=stype)
out["quotes_usd"] = quotes
# DEV reference: what the held DEV bars cost (same schema/symbol), to check consistency with the 2026-11-08 purchase
out["dev_reference_quote"] = Q.quote("2017-04-02", "2022-01-01", "ohlcv-1m", symbols="NQ.c.0")
json.dump(out, open(HERE / "data_audit.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "degraded_or_missing_days"}, indent=1))
print("non-available days:", len(out["degraded_or_missing_days"]), out["degraded_or_missing_days"][:12])
