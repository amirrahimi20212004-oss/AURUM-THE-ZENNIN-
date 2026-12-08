"""Official FREE Databento quotes (metadata endpoints only, via e1/dbquote.py) for the proposed F1/F2 pilot:
a representative, year-stratified random sample of tradeable DEV sessions, full RTH 09:30-16:00 ET.
Nothing is downloaded. Sessions are drawn with a fixed seed before any outcome is computed.
"""
from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "e1"))
sys.path.insert(0, str(HERE.parent / "src"))
import dbquote  # noqa: E402

SEED, PER_YEAR = 2026, 12          # draw 12/year; stage A = first 4/year (20), stage B = first 8/year (40), max 60


def draw(m):
    ok = np.flatnonzero(m.tradeable & (m.split == "DEV"))
    rng = np.random.default_rng(SEED)
    rows = []
    for y in range(2017, 2022):
        cand = [s for s in ok if m.days[s].year == y]
        pick = rng.permutation(cand)[:PER_YEAR]
        for rank, s in enumerate(pick):
            rows.append(dict(s=int(s), day=str(m.days[s].date()), year=y, rank_in_year=rank))
    return pd.DataFrame(rows)


def window(day):
    d = pd.Timestamp(day)
    a = pd.Timestamp(f"{day} 09:30", tz="America/New_York").tz_convert("UTC")
    b = pd.Timestamp(f"{day} 16:00", tz="America/New_York").tz_convert("UTC")
    return a.strftime("%Y-%m-%dT%H:%M:%SZ"), b.strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    m = pickle.load(open("/home/user/aurum_data/market_cme_dev.pkl", "rb"))
    S = draw(m)
    q = []
    for r in S.itertuples():
        a, b = window(r.day)
        row = dict(r._asdict()); row.pop("Index")
        row.update(start=a, end=b)
        for schema in ("mbp-1", "trades", "bbo-1s"):
            p = dict(dataset="GLBX.MDP3", start=a, end=b, symbols="NQ.c.0", schema=schema, stype_in="continuous",
                     stype_out="instrument_id")
            row[f"{schema}_usd"] = float(dbquote.call("get_cost", **p))
            row[f"{schema}_bytes"] = int(dbquote.call("get_billable_size", **p))
        q.append(row)
        print(row["day"], row["mbp-1_usd"], row["trades_usd"], row["bbo-1s_usd"], flush=True)
    Q = pd.DataFrame(q)
    Q.to_csv(HERE / "pilot_session_quotes.csv", index=False)
    out = {}
    for name, k in (("stage_A_20", 4), ("stage_B_40", 8), ("max_60", 12)):
        sub = Q[Q.rank_in_year < k]
        out[name] = {c: round(float(sub[c].sum()), 4) for c in ("mbp-1_usd", "trades_usd", "bbo-1s_usd")}
        out[name]["sessions"] = int(len(sub))
        out[name]["mbp-1_gb"] = round(float(sub["mbp-1_bytes"].sum()) / 1e9, 3)
    out["mbp-1_usd_per_session_by_year"] = Q.groupby("year")["mbp-1_usd"].mean().round(4).to_dict()
    out["unit_prices_note"] = "official get_cost per session window; billed on bytes actually sent"
    json.dump(out, open(HERE / "pilot_quote_summary.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
