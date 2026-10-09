"""M91 -- does the hour-stamped spread encoding affect instruments other than
XAU/USD, and does it change on the same date?

Generic version of pinning_by_month.py: takes any LSE tick parquet in either
schema (metals/index use price+ask, fx uses bid+ask) and reports, per day, the
fraction of ticks sitting inside a constant-spread stretch of >= 1000 ticks and
how closely those stretches align to an integer number of hours.
"""

from __future__ import annotations

import json
import sys
from array import array
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path

import pyarrow.parquet as pq

OUT = Path(sys.argv[1])
FILES = [Path(p) for p in sys.argv[2:]]
SEG_GAP_US = 3600 * 1_000_000
PIN_MIN_TICKS = 1000


def load(path: Path):
    pf = pq.ParquetFile(path)
    names = set(pf.schema_arrow.names)
    bid_col = "bid" if "bid" in names else "price"
    ts = array("q")
    sp = array("q")  # spread in 1e-7 units so fx pips survive as integers
    sym = None
    for rg in range(pf.num_row_groups):
        tb = pf.read_row_group(rg, columns=["ts", bid_col, "ask", "symbol"]).to_pydict()
        for t, b, a, s in zip(
            tb["ts"], tb[bid_col], tb["ask"], tb["symbol"], strict=True
        ):
            if a is None or b is None:
                continue
            sym = s
            ts.append(int(t.timestamp() * 1_000_000))
            sp.append(round((a - b) * 1e7))
    return sym, ts, sp


def main() -> None:
    res = {}
    for f in FILES:
        sym, ts, sp = load(f)
        n = len(ts)
        if n == 0:
            continue
        segs = []
        s = 0
        for i in range(1, n):
            if ts[i] - ts[i - 1] > SEG_GAP_US:
                segs.append((s, i))
                s = i
        segs.append((s, n))

        pinned = bytearray(n)
        align: Counter[str] = Counter()
        for a, b in segs:
            i = a
            while i < b:
                j = i + 1
                while j < b and sp[j] == sp[i]:
                    j += 1
                if j - i >= PIN_MIN_TICKS:
                    for t in range(i, j):
                        pinned[t] = 1
                    mins = (ts[j - 1] - ts[i]) / 6e7
                    nearest = round(mins / 60.0)
                    if nearest >= 1:
                        err = abs(mins - nearest * 60.0)
                        align[
                            (
                                "within_6s"
                                if err <= 0.1
                                else ("within_5min" if err <= 5 else "other")
                            )
                        ] += 1
                    else:
                        align["under_1h"] += 1
                i = j

        day = defaultdict(lambda: [0, 0])
        for i in range(n):
            d = datetime.fromtimestamp(ts[i] / 1e6, UTC).strftime("%Y-%m-%d")
            day[d][0] += 1
            day[d][1] += pinned[i]

        res[f.stem] = {
            "symbol": sym,
            "ticks": n,
            "pinned": sum(pinned),
            "pinned_frac": sum(pinned) / n,
            "stretch_alignment": dict(align),
            "by_day": {
                d: {"ticks": t, "pinned_frac": p / t}
                for d, (t, p) in sorted(day.items())
            },
        }
        print(
            f"{f.stem:>12} {sym:>11}  n={n:>9,}  pinned={100*sum(pinned)/n:>6.2f}%  "
            f"align={dict(align)}"
        )
        for d, v in res[f.stem]["by_day"].items():
            print(f"     {d}  n={v['ticks']:>8,}  pinned={100*v['pinned_frac']:>6.2f}%")
    OUT.write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
