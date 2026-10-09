"""M89 — build the first participant-aware discovery corpus.

Takes the M81 contamination-free state corpus (XAU/USD 5m, 2021-01 .. 2024-07,
243,676 states) and attaches participant state to every sampled state.

What is attachable to THIS corpus, and what is not, is decided by history
coverage rather than preference:

  COT             2015-2026  -> covers it        ATTACHED
  tick activity   2006-      -> covers it        ATTACHED
  cross-market    2021-2024  -> covers it        ATTACHED (EUR/USD, NAS100)
  spread          2026-04-27 -> DOES NOT COVER IT    NOT ATTACHED

The spread gap is the central structural fact of this corpus: XAU/USD tick
bid/ask begins 2026-04-27, four and a half months of history, and the state
corpus ends 2024-07-01. They do not overlap at all. Dealer-quote features
therefore cannot be attached to the deep corpus, and a separate short corpus is
required for them (see SECTION A).
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parent))
from participant_features import (
    CotAttacher,
    CrossMarketAttacher,
    trailing_percentile,
)

WORK = os.environ["WORK"]
DSN = os.environ.get("AURUM_DSN", "postgresql://postgres:postgres@localhost:5432/aurum")
TICK_WINDOW = 5760  # 20 sessions of 5m bars


def main() -> None:
    print("loading M81 state corpus...", flush=True)
    with open(f"{WORK}/m81_corpus.json") as fh:
        states = json.load(fh)["rows"]
    print(f"  {len(states):,} states", flush=True)

    with open(f"{WORK}/p1/cot_data.json") as fh:
        cot_raw = json.load(fh)["GC"]["cot"]
    cot = CotAttacher(cot_raw)
    print(
        f"  COT: {len(cot_raw):,} rows, {cot.dropped_no_release} lacking release_date",
        flush=True,
    )

    with psycopg.connect(DSN) as conn:
        vol = {
            ct.isoformat(): float(v)
            for ct, v in conn.execute(
                "SELECT close_time, volume FROM marketdata.candles "
                "WHERE instrument='XAU/USD' AND timeframe='5m' AND volume IS NOT NULL"
            ).fetchall()
        }
        xm = CrossMarketAttacher()
        for inst, name in (("EUR/USD", "eurusd"), ("NAS100", "nas100")):
            closes = {
                ct.isoformat(): float(m) / (10**s)
                for ct, m, s in conn.execute(
                    "SELECT close_time, close_mantissa, close_scale "
                    "FROM marketdata.candles WHERE instrument=%s AND timeframe='5m'",
                    (inst,),
                ).fetchall()
            }
            xm.add(name, closes)
            print(f"  cross-market {name}: {len(closes):,} bars", flush=True)

    # tick activity as a strictly trailing percentile, in corpus order
    raw_vol = [vol.get(s["t"]) for s in states]
    present = [v if v is not None else 0.0 for v in raw_vol]
    tick_pct = trailing_percentile(present, TICK_WINDOW)

    out = []
    counters = {"cot_attached": 0, "tick_attached": 0, "xm_full": 0}
    for i, s in enumerate(states):
        ts = s["t"]
        rec = {
            "t": ts,
            "session": s["session"],
            "regime": s["regime"],
            "f": s["f"],
            "y": s["y"],
        }
        c = cot.at(ts[:10])
        rec.update(c)
        if c.get("cot_available"):
            counters["cot_attached"] += 1
        rec["tick_volume_raw"] = raw_vol[i]
        rec["tick_activity_pct"] = tick_pct[i] if raw_vol[i] is not None else None
        if rec["tick_activity_pct"] is not None:
            counters["tick_attached"] += 1
        x = xm.at(ts)
        rec.update(x)
        if all(v is not None for v in x.values()):
            counters["xm_full"] += 1
        out.append(rec)

    n = len(out)
    print("\n=== ATTACHMENT COVERAGE ===")
    for k, v in counters.items():
        print(f"  {k:16} {v:>8,} / {n:,}  ({100*v/n:.2f}%)")

    path = f"{WORK}/m89_participant_corpus.json"
    with open(path, "w") as fh:
        json.dump({"n": n, "coverage": counters, "rows": out}, fh)
    print(f"\nwrote {path} ({os.path.getsize(path)/1e6:.1f} MB)")
    print("PARTICIPANT CORPUS COMPLETE")


if __name__ == "__main__":
    main()
