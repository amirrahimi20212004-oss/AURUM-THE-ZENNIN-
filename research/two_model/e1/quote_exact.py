"""Free official quotes (get_cost only) for exact windows, mbp-1. Usage: quote_exact.py <windows.csv> <out.jsonl>"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from dbquote import call

src, dst = sys.argv[1], sys.argv[2]
w = pd.read_csv(src)


def one(r):
    p = dict(dataset="GLBX.MDP3", start=pd.Timestamp(r.start).isoformat(), end=pd.Timestamp(r.end).isoformat(),
             symbols="NQ.c.0", schema="mbp-1", stype_in="continuous", stype_out="instrument_id")
    return dict(s=int(r.s), split=r.split, start=p["start"], end=p["end"], cost=float(call("get_cost", **p)))


with ThreadPoolExecutor(8) as ex, open(dst, "w") as fh:
    for n, rec in enumerate(ex.map(one, list(w.itertuples()))):
        fh.write(json.dumps(rec) + "\n")
        if n % 500 == 0:
            print("progress", n, len(w), flush=True)
q = pd.read_json(dst, lines=True)
print("TOTAL", round(q.cost.sum(), 4), q.groupby("split").cost.sum().round(4).to_dict(), flush=True)
