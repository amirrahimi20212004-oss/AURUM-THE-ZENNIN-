"""Regime breakdown (by year, by prior-20-session volatility tercile) of DEV+VAL trades. Report-only."""
import json
import pickle

import numpy as np
import pandas as pd

from run import FA, FB, OUT, load

m, _ = load()
tr = pickle.load(open(OUT / "trades_dev_val.pkl", "rb"))
vol = pd.Series(m.med20_range / m.C[:, 0])
q = np.nanquantile(vol[m.tradeable & np.isin(m.split, ["DEV", "VAL"])], [1 / 3, 2 / 3])
out = {}
for v in FA + FB:
    t = pd.concat([tr[("DEV", v)], tr[("VAL", v)]])
    yr = m.days[t.s.values].year
    vt = np.digitize(vol.values[t.s.values], q)
    rel = (25 if v[0] == "A" else 12.5) / m.C[t.s.values, 0] * 100
    out[v] = dict(by_year=t.groupby(yr).r.agg(["count", "mean"]).round(3).to_dict("index"),
                  by_vol_tercile=t.groupby(vt).r.agg(["count", "mean"]).round(3).to_dict("index"),
                  stop_pct_of_price_by_year=pd.Series(rel).groupby(yr).median().round(3).to_dict())
json.dump(out, open(OUT / "regime.json", "w"), indent=1, default=str)
