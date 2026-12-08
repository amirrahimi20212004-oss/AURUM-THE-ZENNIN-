"""Event-rate check for F2 design (no future outcome used): rate of 1-second 'sweeps' in held DEV mbp-1 windows.
Sweep = within one second, aggressor volume on one side >= displayed best-level size at the start of that second
AND the best price on that side moves >= 2 ticks in the aggressor direction."""
import json, re
from pathlib import Path
import databento as db, numpy as np, pandas as pd
MBP = Path("/home/user/aurum_data/databento/mbp-1")
files = sorted(p for p in MBP.glob("*.dbn.zst") if int(re.search(r"_(\d{4})\d{4}T", p.name).group(1)) <= 2021)
rows = []
for f in files:
    a = db.DBNStore.from_file(str(f)).to_ndarray()
    ts = a["ts_recv"].astype("int64"); sec = (ts - ts[0]) // 1_000_000_000
    bp, ap = a["bid_px_00"].astype("int64") / 1e9, a["ask_px_00"].astype("int64") / 1e9
    bs, as_ = a["bid_sz_00"].astype("int64"), a["ask_sz_00"].astype("int64")
    act, side, sz = a["action"].astype("U1"), a["side"].astype("U1"), a["size"].astype("int64")
    d = pd.DataFrame(dict(sec=sec, bp=bp, ap=ap, bs=bs, as_=as_, buy=np.where((act == "T") & (side == "B"), sz, 0),
                          sell=np.where((act == "T") & (side == "A"), sz, 0)))
    g = d.groupby("sec").agg(ap0=("ap", "first"), as0=("as_", "first"), ap1=("ap", "last"), bp0=("bp", "first"),
                             bs0=("bs", "first"), bp1=("bp", "last"), buy=("buy", "sum"), sell=("sell", "sum"))
    up = (g.buy >= g.as0) & (g.ap1 - g.ap0 >= 0.5)
    dn = (g.sell >= g.bs0) & (g.bp0 - g.bp1 >= 0.5)
    rows.append(dict(year=re.search(r"_(\d{4})\d{4}T", f.name).group(1), minutes=(ts[-1] - ts[0]) / 6e10, events=int(up.sum() + dn.sum())))
R = pd.DataFrame(rows)
g = R.groupby("year")[["minutes", "events"]].sum()
g["per_min"] = (g.events / g.minutes).round(3)
out = dict(per_min_by_year=g.per_min.to_dict(), per_session_390min_by_year=(g.per_min * 390).round(0).to_dict(),
           overall_per_min=round(float(R.events.sum() / R.minutes.sum()), 3))
json.dump(out, open("event_rate_check.json", "w"), indent=1); print(out)
