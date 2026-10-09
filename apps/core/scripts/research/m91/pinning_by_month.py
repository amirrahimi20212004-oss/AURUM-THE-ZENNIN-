"""M91 -- when is the LSE XAU/USD spread hour-stamped, and when is it live?

The validation folds showed the varying subset is almost entirely July and
August: June contributes 32 ticks and May none. If the pinned encoding covers
whole months, Artifact B is not scattered noise but a change in how the feed
reports spread, and the date of that change bounds every tick-level spread
study Aurum can run.
"""

from __future__ import annotations

import json
import sys
from array import array
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

import pyarrow.parquet as pq

XAU_DIR = Path(sys.argv[1])
OUT = Path(sys.argv[2])
SEG_GAP_US = 3600 * 1_000_000
PIN_MIN_TICKS = 1000


def main() -> None:
    ts = array("q")
    sp = array("h")
    for f in sorted(XAU_DIR.glob("ticks_*.parquet")):
        pf = pq.ParquetFile(f)
        for rg in range(pf.num_row_groups):
            tb = pf.read_row_group(rg, columns=["ts", "price", "ask"]).to_pydict()
            for t, b, a in zip(tb["ts"], tb["price"], tb["ask"], strict=True):
                if a is None or b is None:
                    continue
                ts.append(int(t.timestamp() * 1_000_000))
                sp.append(round((a - b) * 100))
    n = len(ts)
    segs = []
    s = 0
    for i in range(1, n):
        if ts[i] - ts[i - 1] > SEG_GAP_US:
            segs.append((s, i))
            s = i
    segs.append((s, n))

    pinned = bytearray(n)
    for a, b in segs:
        i = a
        while i < b:
            j = i + 1
            while j < b and sp[j] == sp[i]:
                j += 1
            if j - i >= PIN_MIN_TICKS:
                for t in range(i, j):
                    pinned[t] = 1
            i = j

    day = defaultdict(lambda: [0, 0])  # [total, pinned]
    for i in range(n):
        d = datetime.fromtimestamp(ts[i] / 1e6, UTC).strftime("%Y-%m-%d")
        day[d][0] += 1
        day[d][1] += pinned[i]

    month = defaultdict(lambda: [0, 0])
    for d, (t, p) in day.items():
        month[d[:7]][0] += t
        month[d[:7]][1] += p

    out = {
        "by_day": {
            d: {"ticks": t, "pinned": p, "pinned_frac": p / t}
            for d, (t, p) in sorted(day.items())
        },
        "by_month": {
            m: {"ticks": t, "pinned": p, "pinned_frac": p / t}
            for m, (t, p) in sorted(month.items())
        },
    }
    OUT.write_text(json.dumps(out, indent=1, default=float))
    print(f"{'month':>9} {'ticks':>10} {'pinned':>10} {'pinned %':>9}")
    for m, v in out["by_month"].items():
        print(
            f"{m:>9} {v['ticks']:>10,} {v['pinned']:>10,} {100*v['pinned_frac']:>8.2f}%"
        )
    print(f"\n{'day':>12} {'ticks':>9} {'pinned %':>9}")
    for d, v in out["by_day"].items():
        print(f"{d:>12} {v['ticks']:>9,} {100*v['pinned_frac']:>8.2f}%")


if __name__ == "__main__":
    main()
