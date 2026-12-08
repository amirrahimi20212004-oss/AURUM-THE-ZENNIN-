"""Official free quotes (get_cost + get_billable_size) for every E1 request window, tbbo and mbp-1. Resumable."""
import json
from pathlib import Path

import pandas as pd

from dbquote import call

OUT = Path(__file__).resolve().parent
mg = pd.read_csv(OUT / "e1_request_windows.csv")
ck = OUT / "e1_quotes.jsonl"
done = set()
if ck.exists():
    for line in ck.read_text().splitlines():
        r = json.loads(line); done.add((r["i"], r["schema"]))
from concurrent.futures import ThreadPoolExecutor
import threading
lock = threading.Lock()


def one(job):
    i, r, schema = job
    p = dict(dataset="GLBX.MDP3", start=pd.Timestamp(r.start).isoformat(), end=pd.Timestamp(r.end).isoformat(),
             symbols="NQ.c.0", schema=schema, stype_in="continuous", stype_out="instrument_id")
    return dict(i=int(i), s=int(r.s), split=r.split, schema=schema, start=p["start"], end=p["end"],
                cost=float(call("get_cost", **p)), bytes=int(call("get_billable_size", **p)))


jobs = [(i, r, sc) for i, r in mg.iterrows() for sc in ("tbbo", "mbp-1") if (i, sc) not in done]
with open(ck, "a") as fh, ThreadPoolExecutor(8) as ex:
    for n, rec in enumerate(ex.map(one, jobs)):
        with lock:
            fh.write(json.dumps(rec) + "\n"); fh.flush()
        if n % 500 == 0:
            print("progress", n, "of", len(jobs), flush=True)
print("QUOTES DONE", flush=True)
