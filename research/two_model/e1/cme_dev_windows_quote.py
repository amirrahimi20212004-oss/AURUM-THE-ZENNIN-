"""Touch windows (E1 v1.3 = v1.1 window rule) for CME-based DEV BV2-VA signals, merged per session; official free
quotes (aligned 10-min = accurate upper bound for exact requests). Windows already held from the pilot are netted out."""
import json
import pickle
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0] / "src"))
from signals import model_b2_candidates  # noqa: E402
from dbquote import call  # noqa: E402

mc = pickle.load(open("/home/user/aurum_data/market_cme_dev.pkl", "rb"))
c = model_b2_candidates(mc, "VA")
c = c[mc.split[c.s.values] == "DEV"]
val, vah = mc.prior(mc.vp["val"]), mc.prior(mc.vp["vah"])
rows = []
for s, k, d in zip(c.s, c.k, c.dir):
    lv = val[s] if d > 0 else vah[s]
    H, L = mc.H[s], mc.L[s]
    hit = [j for j in range(k - 5, k) if (L[j] <= lv - 0.25 if d > 0 else H[j] >= lv + 0.25)]
    a = hit[-1]
    while a - 1 >= max(k - 30, 0) and (L[a - 1] <= lv if d > 0 else H[a - 1] >= lv):
        a -= 1
    base = pd.Timestamp(mc.days[s]).tz_localize("America/New_York") + pd.Timedelta(minutes=570)
    rows.append(dict(s=int(s), date=str(mc.days[s].date()), k=int(k), dir=int(d), level=float(lv),
                     start=(base + pd.Timedelta(minutes=int(a))).tz_convert("UTC"), end=(base + pd.Timedelta(minutes=int(k))).tz_convert("UTC")))
w = pd.DataFrame(rows)
w.to_csv(HERE / "cme_dev_signal_windows.csv", index=False)


def merge(df, a="start", b="end"):
    out = []
    for s, g in df.sort_values(["s", a]).groupby("s"):
        cs = ce = None
        for x, y in zip(g[a], g[b]):
            if cs is None or x > ce:
                if cs is not None:
                    out.append((s, cs, ce))
                cs, ce = x, y
            else:
                ce = max(ce, y)
        out.append((s, cs, ce))
    return pd.DataFrame(out, columns=["s", "start", "end"])


ex = merge(w)
ex["minutes"] = (ex.end - ex.start).dt.total_seconds() / 60
w2 = w.assign(qs=w.start.dt.floor("10min"), qe=w.end.dt.ceil("10min"))
al = merge(w2, "qs", "qe")
al["minutes"] = (al.end - al.start).dt.total_seconds() / 60
# held pilot coverage (exact windows on disk), by UTC interval
held = pd.read_csv(HERE / "e1_pilot_exact_windows.csv", parse_dates=["start", "end"])


def covered(r):
    h = held[(held.start <= r.start) & (held.end >= r.end)]
    return len(h) > 0


ex["held"] = [covered(r) for r in ex.itertuples()]
ex.to_csv(HERE / "cme_dev_exact_windows.csv", index=False)
al.to_csv(HERE / "cme_dev_aligned_windows.csv", index=False)


def q(r):
    p = dict(dataset="GLBX.MDP3", start=pd.Timestamp(r.start).isoformat(), end=pd.Timestamp(r.end).isoformat(), symbols="NQ.c.0",
             schema="mbp-1", stype_in="continuous", stype_out="instrument_id")
    return float(call("get_cost", **p))


ck = HERE / "cme_dev_window_quotes.jsonl"
done = {}
if ck.exists():
    for line in ck.read_text().splitlines():
        if line.strip():
            x = json.loads(line); done[(x["s"], x["start"])] = x["cost"]
todo = [r for r in al.itertuples() if (int(r.s), pd.Timestamp(r.start).isoformat()) not in done]
with ThreadPoolExecutor(4) as pool, open(ck, "a") as fh:
    for r, cost in zip(todo, pool.map(q, todo)):
        done[(int(r.s), pd.Timestamp(r.start).isoformat())] = cost
        fh.write(json.dumps(dict(s=int(r.s), start=pd.Timestamp(r.start).isoformat(), cost=cost)) + "\n"); fh.flush()
al["cost"] = [done[(int(r.s), pd.Timestamp(r.start).isoformat())] for r in al.itertuples()]
# attribute aligned cost to exact windows by minutes share, to net out held pilot windows (estimate)
held_minutes = ex.minutes[ex.held].sum()
out = dict(signals=len(w), sessions=int(w.s.nunique()), exact_windows=len(ex), exact_minutes=float(ex.minutes.sum()),
           aligned_windows=len(al), aligned_minutes=float(al.minutes.sum()),
           official_quote_aligned_usd=round(float(al.cost.sum()), 4),
           exact_windows_already_held=int(ex.held.sum()), held_minutes=float(held_minutes),
           expected_bill_exact_usd_estimate=round(float(al.cost.sum() * (ex.minutes.sum() - held_minutes) / al.minutes.sum()), 2))
json.dump(out, open(HERE / "cme_dev_windows_quote.json", "w"), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
