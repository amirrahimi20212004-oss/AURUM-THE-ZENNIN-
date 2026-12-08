"""Structural check of the 1-minute bar timestamp convention (timestamps only; no prices)."""
import json
from pathlib import Path
import pandas as pd
import databento as db
import fomc_events as FE
df = db.DBNStore.from_file(str(FE.DATA_1M)).to_df(map_symbols=True).reset_index()
print(list(df.columns))
df = df[["ts_event", "symbol"]]
et = df.ts_event.dt.tz_convert(FE.ET)
hm = et.dt.strftime("%H:%M")
yrs = et.dt.year
res = {}
for y in (2014, 2015, 2016):
    c = hm[yrs == y].value_counts()
    res[y] = {k: int(c.get(k, 0)) for k in ("16:13", "16:14", "16:15", "16:16", "16:29", "16:30", "17:59", "18:00", "18:01")}
res["seconds_nonzero"] = int((df.ts_event.dt.second != 0).sum())
Path("bar_timestamp_check.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
