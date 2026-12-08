"""Resume of the approved Stage-1 fetch after a mid-stream connection reset (owner cap $10.50 TOTAL).

Cumulative accounting (worst case): every completed piece at its official quote + every interrupted attempt at
its full official quote (streaming bills bytes already sent) + a fresh re-quote of all remaining pieces must be
<= cap before starting, and before every retry. Downloads go to a temp file, renamed only on success."""
import json
import sys
import time
from pathlib import Path

import databento as db
import pandas as pd

from dbquote import call

HERE = Path(__file__).resolve().parent
RAW = Path("/home/user/aurum_data/databento/mbp-1")
a = json.loads((HERE / "APPROVAL.json").read_text())
assert a["request"] == "stage1"
CAP = float(a["max_usd"])
P = pd.read_csv(HERE / "e1_stage1_pieces.csv", parse_dates=["start", "end"])
q = {(x["s"], x["start"]): x["cost"] for x in map(json.loads, open(HERE / "final_missing_quotes.jsonl")) if True}
P["name"] = [f"NQ_mbp-1_{s}_{pd.Timestamp(t).strftime('%Y%m%dT%H%M')}.dbn.zst" for s, t in zip(P.s, P.start)]
P["quote"] = [q[(int(s), pd.Timestamp(t).isoformat())] for s, t in zip(P.s, P.start)]
done = P[[(RAW / n).exists() for n in P.name]]
todo = P[[not (RAW / n).exists() for n in P.name]]
interrupted = [n for n in ["NQ_mbp-1_529_20190530T1556.dbn.zst"]]
spent = float(done.quote.sum()) + float(P[P.name.isin(interrupted)].quote.sum())


def pq(r):
    return dict(dataset="GLBX.MDP3", start=r.start.isoformat(), end=r.end.isoformat(), symbols="NQ.c.0", schema="mbp-1",
                stype_in="continuous")


remaining = sum(float(call("get_cost", **pq(r), stype_out="instrument_id")) for r in todo.itertuples())
print(f"completed {len(done)} (official ${done.quote.sum():.4f}); interrupted worst-case ${spent - done.quote.sum():.4f}; "
      f"remaining {len(todo)} re-quote ${remaining:.4f}; worst-case total ${spent + remaining:.4f} vs cap ${CAP:.2f}", flush=True)
if spent + remaining > CAP:
    sys.exit("REFUSED: worst-case cumulative cost would exceed the approved cap")
client = db.Historical("proxy-injected")
left = remaining
for r in todo.itertuples():
    out = RAW / r.name
    tmp = out.with_suffix(".part")
    for attempt in range(3):
        try:
            client.timeseries.get_range(path=str(tmp), **pq(r))
            tmp.rename(out)
            spent += r.quote; left -= r.quote
            print(f"fetched {r.name}  worst-case cumulative ${spent:.4f}", flush=True)
            break
        except Exception as e:  # interrupted stream: count the attempt at full quote (worst case), retry only within cap
            if tmp.exists():
                tmp.unlink()
            spent += r.quote
            print(f"interrupted {r.name} attempt {attempt + 1}: {type(e).__name__}; worst-case cumulative ${spent:.4f}", flush=True)
            if spent + left > CAP:
                sys.exit("ABORT: a further retry could exceed the approved cap")
            time.sleep(10 * (attempt + 1))
    else:
        sys.exit(f"ABORT: {r.name} failed 3 times")
print(f"FETCH DONE worst-case cumulative ${spent:.4f} (cap ${CAP:.2f})", flush=True)
