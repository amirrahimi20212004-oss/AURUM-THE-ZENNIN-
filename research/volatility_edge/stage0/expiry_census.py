"""Stage 0 structural census, $0: free Databento symbology only (no market data, no prices, no outcomes).

QQQ: OSI symbols ('QQQ   YYMMDDCPSSSSSSSS') -> listed expiry dates and strikes on every date in 2013-04-01 .. 2021-12-31.
NQ: GLBX raw symbols of NQ.OPT per sampled week and year -> option roots (weekly expiry dates need definitions).
Never requests 2022 or later (VAL / holdout protected).
"""
from __future__ import annotations
import json, re, sys
from collections import defaultdict
from pathlib import Path
import pandas as pd
import databento as db

HERE = Path(__file__).resolve().parent
OUT = HERE / "expiry_census.json"
OSI = re.compile(r"^(?P<root>[A-Z0-9]{1,6})\s*(?P<ymd>\d{6})(?P<cp>[CP])(?P<k>\d{8})$")


def resolve(c, **kw):
    import time
    for i in range(6):
        try:
            return c.symbology.resolve(**kw)
        except Exception as e:                                # transient 5xx from the free symbology endpoint
            print("retry", i, type(e).__name__, flush=True)
            time.sleep(5 * (i + 1))
    raise SystemExit("symbology unavailable")


def months(a, b):
    return [(s.strftime("%Y-%m-%d"), min(s + pd.offsets.MonthEnd(0) + pd.Timedelta(days=1), pd.Timestamp(b)).strftime("%Y-%m-%d"))
            for s in pd.date_range(a, b, freq="MS")]


def main():
    c = db.Historical("proxy-injected")
    exp_live = defaultdict(set)          # expiry date -> set of strikes listed (root QQQ only)
    exp_first_seen = {}
    roots = defaultdict(int)
    for s, e in months("2013-04-01", "2021-12-31"):
        assert e <= "2022-01-01"
        r = resolve(c, dataset="OPRA.PILLAR", symbols=["QQQ.OPT"], stype_in="parent", stype_out="instrument_id",
                                start_date=s, end_date=e)
        for sym in r["result"]:
            m = OSI.match(sym.replace(" ", " "))
            if not m:
                continue
            roots[m["root"]] += 1
            if m["root"] != "QQQ":
                continue                                      # adjusted / non-standard deliverables excluded
            ex = pd.Timestamp("20" + m["ymd"]).strftime("%Y-%m-%d")
            exp_live[ex].add(int(m["k"]) / 1000)
            exp_first_seen.setdefault(ex, s)
        print(s, len(r["result"]), flush=True)
    nq = {}
    for y in range(2010, 2022):
        s = f"{y}-06-07" if y > 2010 else "2010-06-14"
        r = resolve(c, dataset="GLBX.MDP3", symbols=["NQ.OPT"], stype_in="parent", stype_out="instrument_id",
                                start_date=s, end_date=(pd.Timestamp(s) + pd.Timedelta(days=7)).strftime("%Y-%m-%d"))
        rts = defaultdict(int)
        for sym in r["result"]:
            if sym.startswith("UD:"):
                continue
            rts[sym.split(" ")[0][:-2] if " " in sym else sym] += 1
        nq[y] = dict(sample_week=s, roots=dict(sorted(rts.items())))
        print(y, dict(sorted(rts.items())), flush=True)
    OUT.write_text(json.dumps(dict(qqq_expiries={k: sorted(v) for k, v in sorted(exp_live.items())},
                                   qqq_first_seen=exp_first_seen, osi_roots=dict(roots), nq_roots=nq), indent=0))


if __name__ == "__main__":
    main()
