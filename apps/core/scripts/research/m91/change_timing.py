"""M91 Section 0 -- at what clock times does the XAU/USD spread actually change?

The 15 longest constant-spread stretches all begin exactly on an hour boundary
and last exactly 180, 240 or 300 minutes. If spread changes cluster on hour
boundaries, the spread field has an hourly encoding and carries no tick-level
information, which would make every tick-level persistence statistic a
measurement of the encoding rather than of the market.

Reports the within-hour position of every spread change, and how many ticks sit
in blocks whose boundaries are exact hours.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pyarrow.parquet as pq

XAU_DIR = Path(sys.argv[1])
OUT = Path(sys.argv[2])
BAD_START, BAD_END = "2026-06-22", "2026-06-26"


def main() -> None:
    prev_sp = None
    prev_ts = None
    minute_of_change: Counter[int] = Counter()
    second_of_change: Counter[int] = Counter()
    on_hour = 0
    off_hour = 0
    changes = 0
    # Block lengths in whole minutes, for blocks bounded by two changes.
    block_minutes: Counter[float] = Counter()
    block_start_min: Counter[int] = Counter()
    block_open_ts = None
    off_hour_examples: list[dict[str, object]] = []

    for f in sorted(XAU_DIR.glob("ticks_*.parquet")):
        pf = pq.ParquetFile(f)
        for rg in range(pf.num_row_groups):
            tb = pf.read_row_group(rg, columns=["ts", "price", "ask"]).to_pydict()
            for t, b, a in zip(tb["ts"], tb["price"], tb["ask"], strict=True):
                if a is None or b is None:
                    continue
                if BAD_START <= t.strftime("%Y-%m-%d") < BAD_END:
                    continue
                c = int(round((a - b) * 100))
                if prev_sp is not None and c != prev_sp:
                    changes += 1
                    minute_of_change[t.minute] += 1
                    second_of_change[t.second] += 1
                    if t.minute == 0 and t.second < 60:
                        on_hour += 1
                    else:
                        off_hour += 1
                        if len(off_hour_examples) < 10:
                            off_hour_examples.append(
                                {
                                    "ts": t.isoformat(),
                                    "from": prev_sp / 100.0,
                                    "to": c / 100.0,
                                    "gap_s": (t - prev_ts).total_seconds(),
                                }
                            )
                    if block_open_ts is not None:
                        dur = (t - block_open_ts).total_seconds() / 60.0
                        block_minutes[round(dur, 1)] += 1
                        block_start_min[block_open_ts.minute] += 1
                    block_open_ts = t
                elif prev_sp is None:
                    block_open_ts = t
                prev_sp = c
                prev_ts = t

    result = {
        "n_spread_changes": changes,
        "changes_at_minute_00": on_hour,
        "changes_off_hour": off_hour,
        "fraction_on_hour": on_hour / changes if changes else None,
        "minute_of_change_top": sorted(
            minute_of_change.items(), key=lambda kv: -kv[1]
        )[:15],
        "second_of_change_top": sorted(
            second_of_change.items(), key=lambda kv: -kv[1]
        )[:15],
        "block_duration_minutes_top": sorted(
            block_minutes.items(), key=lambda kv: -kv[1]
        )[:25],
        "block_start_minute_top": sorted(
            block_start_min.items(), key=lambda kv: -kv[1]
        )[:10],
        "n_blocks": sum(block_minutes.values()),
        "off_hour_examples": off_hour_examples,
    }
    OUT.write_text(json.dumps(result, indent=1, default=float))
    print(f"changes={changes:,}  on_minute_00={on_hour:,} "
          f"({100*on_hour/changes:.2f}%)  off={off_hour:,}")
    print("top minutes:", result["minute_of_change_top"][:8])
    print("top block durations (min):", result["block_duration_minutes_top"][:10])


if __name__ == "__main__":
    main()
