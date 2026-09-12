"""M91 Section 0 -- is the June 2026 wide spread mode a market condition or a
data artifact?

M90 reported a bimodal spread distribution on the pooled XAU/USD sample. The
month table shows the wide mode (~2.5-3.0) is absent outside June 2026, where
the maximum spread in May, July and August is 1.12. Persistence statistics
computed on the pooled sample would therefore measure the duration of whatever
the June episode is. This script runs the six discriminating tests registered
in docs/evidence/m91/00-preregistration.md section 5.

Emits JSON only. Draws no conclusion in code -- the decision rule is applied in
the report.
"""

from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

TICK_DIR = Path(sys.argv[1])
OUT = Path(sys.argv[2])

# The wide mode sits above 1.5; the narrow mode below 1.0. Both cuts are far
# from every percentile boundary used elsewhere, so neither is a tuned
# parameter -- they only separate two visually disjoint modes for diagnosis.
WIDE_CUT = 1.5
NARROW_CUT = 1.0


def hour_key(ts: datetime) -> datetime:
    return ts.replace(minute=0, second=0, microsecond=0)


def main() -> None:
    files = sorted(TICK_DIR.glob("ticks_*.parquet"))
    if not files:
        raise SystemExit(f"no tick files in {TICK_DIR}")

    # Hourly aggregates.
    hours: dict[datetime, dict[str, float]] = defaultdict(
        lambda: {
            "n": 0.0,
            "wide": 0.0,
            "spread_sum": 0.0,
            "absret_sum": 0.0,  # realised volatility proxy
            "mid_first": math.nan,
            "mid_last": math.nan,
            "mid_min": math.inf,
            "mid_max": -math.inf,
        }
    )

    # T2: value grids, counted separately for each mode.
    grid_narrow: dict[int, int] = defaultdict(int)
    grid_wide: dict[int, int] = defaultdict(int)

    # T1/T3/T4: every tick-to-tick crossing between the two modes.
    crossings: list[dict[str, object]] = []
    prev = None  # (ts, bid, ask, spread)

    total = 0
    for f in files:
        pf = pq.ParquetFile(f)
        for rg in range(pf.num_row_groups):
            tb = pf.read_row_group(rg, columns=["ts", "price", "ask"]).to_pydict()
            for ts, bid, ask in zip(tb["ts"], tb["price"], tb["ask"], strict=True):
                if ask is None or bid is None:
                    continue
                total += 1
                sp = ask - bid
                mid = (ask + bid) / 2.0
                h = hours[hour_key(ts)]
                h["n"] += 1
                h["spread_sum"] += sp
                if sp > WIDE_CUT:
                    h["wide"] += 1
                if math.isnan(h["mid_first"]):
                    h["mid_first"] = mid
                h["mid_last"] = mid
                h["mid_min"] = min(h["mid_min"], mid)
                h["mid_max"] = max(h["mid_max"], mid)

                # Spread rounded to 1/100 of a unit -- the quote grid.
                cents = int(round(sp * 100))
                if sp < NARROW_CUT:
                    grid_narrow[cents] += 1
                elif sp > WIDE_CUT:
                    grid_wide[cents] += 1

                if prev is not None:
                    pts, pbid, pask, psp = prev
                    h["absret_sum"] += abs(mid - (pask + pbid) / 2.0)
                    was_wide = psp > WIDE_CUT
                    is_wide = sp > WIDE_CUT
                    if was_wide != is_wide:
                        crossings.append(
                            {
                                "ts": ts.isoformat(),
                                "dir": "into_wide" if is_wide else "out_of_wide",
                                "gap_ms": (ts - pts).total_seconds() * 1000.0,
                                "bid_before": pbid,
                                "bid_after": bid,
                                "ask_before": pask,
                                "ask_after": ask,
                                "mid_before": (pask + pbid) / 2.0,
                                "mid_after": mid,
                                "spread_before": psp,
                                "spread_after": sp,
                            }
                        )
                prev = (ts, bid, ask, sp)

    # ---- T1 boundary sharpness -------------------------------------------
    hseries = sorted(hours.items())
    wide_hours = [(h, v) for h, v in hseries if v["wide"] > 0]
    # Contiguous episodes of wide-mode presence, allowing a 3h bridge so that
    # an overnight lull does not split one episode into many.
    episodes: list[dict[str, object]] = []
    cur_start = cur_end = None
    cur_n = cur_wide = 0
    for h, v in wide_hours:
        if cur_start is None:
            cur_start = cur_end = h
            cur_n, cur_wide = v["n"], v["wide"]
            continue
        if h - cur_end <= timedelta(hours=3):
            cur_end = h
            cur_n += v["n"]
            cur_wide += v["wide"]
        else:
            episodes.append(
                {
                    "start": cur_start.isoformat(),
                    "end": cur_end.isoformat(),
                    "hours": (cur_end - cur_start).total_seconds() / 3600.0 + 1,
                    "ticks": cur_n,
                    "wide_ticks": cur_wide,
                }
            )
            cur_start = cur_end = h
            cur_n, cur_wide = v["n"], v["wide"]
    if cur_start is not None:
        episodes.append(
            {
                "start": cur_start.isoformat(),
                "end": cur_end.isoformat(),
                "hours": (cur_end - cur_start).total_seconds() / 3600.0 + 1,
                "ticks": cur_n,
                "wide_ticks": cur_wide,
            }
        )

    # ---- T5 realised-volatility coupling ---------------------------------
    # Spearman between hourly wide-fraction and hourly mean absolute mid move,
    # over hours with enough ticks for both to be meaningful.
    pairs = [
        (v["wide"] / v["n"], v["absret_sum"] / v["n"])
        for _, v in hseries
        if v["n"] >= 200
    ]

    def spearman(xs: list[float], ys: list[float]) -> float:
        n = len(xs)
        if n < 3:
            return float("nan")

        def rank(a: list[float]) -> list[float]:
            order = sorted(range(n), key=lambda i: a[i])
            r = [0.0] * n
            i = 0
            while i < n:
                j = i
                while j + 1 < n and a[order[j + 1]] == a[order[i]]:
                    j += 1
                avg = (i + j) / 2.0 + 1.0
                for k in range(i, j + 1):
                    r[order[k]] = avg
                i = j + 1
            return r

        rx, ry = rank(xs), rank(ys)
        mx, my = sum(rx) / n, sum(ry) / n
        num = sum((rx[i] - mx) * (ry[i] - my) for i in range(n))
        dx = math.sqrt(sum((rx[i] - mx) ** 2 for i in range(n)))
        dy = math.sqrt(sum((ry[i] - my) ** 2 for i in range(n)))
        return num / (dx * dy) if dx > 0 and dy > 0 else float("nan")

    t5_all = spearman([p[0] for p in pairs], [p[1] for p in pairs])
    # Restricted to hours that actually contain wide ticks: within the episode,
    # does more wide-quoting go with more volatility?
    wpairs = [p for p in pairs if p[0] > 0]
    t5_within = spearman([p[0] for p in wpairs], [p[1] for p in wpairs])

    # ---- T4 bid/ask symmetry at crossings --------------------------------
    into = [c for c in crossings if c["dir"] == "into_wide"]
    bid_moves = [abs(float(c["bid_after"]) - float(c["bid_before"])) for c in into]
    ask_moves = [abs(float(c["ask_after"]) - float(c["ask_before"])) for c in into]
    mid_moves = [abs(float(c["mid_after"]) - float(c["mid_before"])) for c in into]

    def mean(a: list[float]) -> float:
        return sum(a) / len(a) if a else float("nan")

    def median(a: list[float]) -> float:
        if not a:
            return float("nan")
        s = sorted(a)
        m = len(s) // 2
        return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2.0

    result = {
        "ticks_read": total,
        "hours": len(hours),
        "T1_boundary": {
            "episodes": episodes,
            "n_episodes": len(episodes),
            "hours_with_any_wide": len(wide_hours),
        },
        "T2_grid": {
            "narrow_distinct_values": len(grid_narrow),
            "wide_distinct_values": len(grid_wide),
            "narrow_top": sorted(grid_narrow.items(), key=lambda kv: -kv[1])[:12],
            "wide_top": sorted(grid_wide.items(), key=lambda kv: -kv[1])[:12],
            "narrow_n": sum(grid_narrow.values()),
            "wide_n": sum(grid_wide.values()),
        },
        "T3_T4_crossings": {
            "n_crossings": len(crossings),
            "n_into_wide": len(into),
            "median_gap_ms": median([float(c["gap_ms"]) for c in into]),
            "mean_abs_bid_move": mean(bid_moves),
            "mean_abs_ask_move": mean(ask_moves),
            "median_abs_bid_move": median(bid_moves),
            "median_abs_ask_move": median(ask_moves),
            "median_abs_mid_move": median(mid_moves),
            "sample": into[:8],
        },
        "T5_vol_coupling": {
            "n_hours": len(pairs),
            "spearman_widefrac_vs_absmove_all_hours": t5_all,
            "n_hours_with_wide": len(wpairs),
            "spearman_within_wide_hours": t5_within,
        },
        "hourly": [
            {
                "hour": h.isoformat(),
                "n": v["n"],
                "wide_frac": v["wide"] / v["n"],
                "mean_spread": v["spread_sum"] / v["n"],
                "mean_abs_move": v["absret_sum"] / v["n"],
            }
            for h, v in hseries
        ],
    }
    OUT.write_text(json.dumps(result, indent=1))
    print(f"wrote {OUT}  ticks={total:,} hours={len(hours)} episodes={len(episodes)}")


if __name__ == "__main__":
    main()
