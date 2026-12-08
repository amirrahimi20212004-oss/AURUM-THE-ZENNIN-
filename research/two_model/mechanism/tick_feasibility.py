"""Feasibility only (no outcome/return analysis): what order-flow information does the free LSE NQ tick
slice carry? Uses the 20 DEV/VAL sessions already downloaded for F1 (outside the holdout)."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

TICK = 0.25
rows = []
for f in sorted(Path("/home/user/aurum_data/tick").glob("NQ_tick_*.parquet")):
    t = pd.read_parquet(f)
    ts = pd.to_datetime(t["time"], utc=True).astype("int64").values
    px, sz = t.price.values, t["size"].values
    same_ts = np.r_[False, ts[1:] == ts[:-1]]
    grp = np.cumsum(~same_ts)                       # one group = prints sharing a timestamp (one match event?)
    g = pd.DataFrame({"g": grp, "px": px, "sz": sz}).groupby("g").agg(n=("px", "size"), pmin=("px", "min"),
                                                                       pmax=("px", "max"), first=("px", "first"),
                                                                       last=("px", "last"), vol=("sz", "sum"))
    multi_price = (g.pmax > g.pmin)
    # tick test on event groups: compare group's first price with the previous group's last price
    prev_last = g["last"].shift(1)
    up, dn = (g["first"] > prev_last), (g["first"] < prev_last)
    sweep_dir_known = multi_price & ((g["last"] != g["first"]))
    rows.append(dict(day=f.stem[8:], prints=int(len(t)), kinds=sorted(set(t["kind"])), size1_share=float((sz == 1).mean()),
                     ts_resolution_ns_min_gap=int(np.min(np.diff(ts)[np.diff(ts) > 0])) if len(ts) > 1 else None,
                     groups=int(len(g)), prints_per_group=float(len(t) / len(g)),
                     multi_price_group_share=float(multi_price.mean()), sweep_direction_identifiable_share=float(sweep_dir_known.mean()),
                     tick_up_share=float(up.mean()), tick_down_share=float(dn.mean()), zero_tick_share=float(1 - up.mean() - dn.mean()),
                     vol_in_zero_tick_groups=float(g.vol[~up & ~dn].sum() / g.vol.sum())))
d = pd.DataFrame(rows)
summary = {c: float(d[c].median()) for c in d.columns if d[c].dtype.kind in "fi"}
summary["kinds"] = sorted({k for ks in d.kinds for k in ks})
json.dump(dict(per_day=rows, median=summary), open(Path(__file__).with_name("tick_feasibility.json"), "w"), indent=1, default=str)
print(json.dumps(summary, indent=1))
