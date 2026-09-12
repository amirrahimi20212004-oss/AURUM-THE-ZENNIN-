"""M91 Section 0 (post-hoc) -- density between the two spread modes.

NOTE ON PROVENANCE: this test was NOT pre-registered. It was added after the
pre-registered tests T3/T4 were found to be structurally uninformative, because
the mode boundary coincides with a 10.25-day hole in the data
(2026-06-11 17:57 UTC -> 2026-06-22 00:00 UTC) that the pre-registration did
not anticipate. It is reported as post-hoc throughout.

Logic: a continuously-quoted market that widens from ~0.6 to ~2.5 must pass
through the intermediate values. If the pooled distribution of 9.5M spreads
contains a region of exactly zero density between the modes, the two modes
cannot have been produced by one quoting process.
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow.parquet as pq

TICK_DIR = Path(sys.argv[1])
OUT = Path(sys.argv[2])

EPISODE_START = "2026-06-22"
EPISODE_END = "2026-06-26"  # exclusive


def main() -> None:
    hist: Counter[int] = Counter()  # spread in 1/100 units
    hist_in: Counter[int] = Counter()
    hist_out: Counter[int] = Counter()
    # Intraday profile: mean spread by UTC hour, inside vs outside the episode.
    prof_in: dict[int, list[float]] = defaultdict(lambda: [0.0, 0.0])
    prof_out: dict[int, list[float]] = defaultdict(lambda: [0.0, 0.0])
    # Tick-rate and price-granularity fingerprints.
    px_grid_in: Counter[int] = Counter()
    px_grid_out: Counter[int] = Counter()
    vol_in: Counter[float] = Counter()
    vol_out: Counter[float] = Counter()
    n_in = n_out = 0

    for f in sorted(TICK_DIR.glob("ticks_*.parquet")):
        pf = pq.ParquetFile(f)
        for rg in range(pf.num_row_groups):
            tb = pf.read_row_group(
                rg, columns=["ts", "price", "ask", "volume"]
            ).to_pydict()
            for ts, bid, ask, vol in zip(
                tb["ts"], tb["price"], tb["ask"], tb["volume"], strict=True
            ):
                if ask is None or bid is None:
                    continue
                cents = int(round((ask - bid) * 100))
                hist[cents] += 1
                day = ts.strftime("%Y-%m-%d")
                inside = EPISODE_START <= day < EPISODE_END
                # last two decimal digits of the bid -- the price grid
                pg = int(round(bid * 100)) % 100
                if inside:
                    n_in += 1
                    hist_in[cents] += 1
                    p = prof_in[ts.hour]
                    px_grid_in[pg] += 1
                    vol_in[vol] += 1
                else:
                    n_out += 1
                    hist_out[cents] += 1
                    p = prof_out[ts.hour]
                    px_grid_out[pg] += 1
                    vol_out[vol] += 1
                p[0] += ask - bid
                p[1] += 1

    lo, hi = min(hist), max(hist)
    empty = [c for c in range(lo, hi + 1) if hist[c] == 0]
    # Longest run of consecutive empty bins.
    best_run: list[int] = []
    run: list[int] = []
    for c in range(lo, hi + 1):
        if hist[c] == 0:
            run.append(c)
        else:
            if len(run) > len(best_run):
                best_run = run
            run = []
    if len(run) > len(best_run):
        best_run = run

    def prof(d: dict[int, list[float]]) -> dict[int, float | None]:
        return {h: (d[h][0] / d[h][1] if d[h][1] else None) for h in range(24)}

    pi, po = prof(prof_in), prof(prof_out)
    # Coefficient of variation of the intraday mean-spread profile.
    def cv(p: dict[int, float | None]) -> float | None:
        v = [x for x in p.values() if x is not None]
        if len(v) < 4:
            return None
        m = sum(v) / len(v)
        sd = (sum((x - m) ** 2 for x in v) / len(v)) ** 0.5
        return sd / m if m else None

    result = {
        "n_inside_episode": n_in,
        "n_outside_episode": n_out,
        "episode": f"{EPISODE_START} .. {EPISODE_END} (exclusive)",
        "spread_cents_range": [lo, hi],
        "n_empty_bins": len(empty),
        "longest_empty_run_cents": [min(best_run), max(best_run)] if best_run else [],
        "longest_empty_run_len": len(best_run),
        "longest_empty_run_units": len(best_run) / 100.0,
        "max_spread_outside": max(hist_out) / 100.0 if hist_out else None,
        "min_spread_inside": min(hist_in) / 100.0 if hist_in else None,
        "overlap_outside_above_min_inside": sum(
            v for k, v in hist_out.items() if hist_in and k >= min(hist_in)
        ),
        "overlap_inside_below_max_outside": sum(
            v for k, v in hist_in.items() if hist_out and k <= max(hist_out)
        ),
        "intraday_profile_inside": pi,
        "intraday_profile_outside": po,
        "intraday_cv_inside": cv(pi),
        "intraday_cv_outside": cv(po),
        "price_grid_distinct_inside": len(px_grid_in),
        "price_grid_distinct_outside": len(px_grid_out),
        "volume_values_inside": sorted(vol_in.items(), key=lambda kv: -kv[1])[:6],
        "volume_values_outside": sorted(vol_out.items(), key=lambda kv: -kv[1])[:6],
        "hist_full": sorted(hist.items()),
    }
    OUT.write_text(json.dumps(result, indent=1))
    print(
        f"wrote {OUT}  in={n_in:,} out={n_out:,} "
        f"empty_bins={len(empty)} longest_run={len(best_run)}"
    )


if __name__ == "__main__":
    main()
