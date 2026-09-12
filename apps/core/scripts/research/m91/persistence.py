"""M91 Sections 1-3 -- execution state occupancy, persistence and transitions.

Runs on the CLEAN XAU/USD sample: the 2026-06-22..2026-06-25 window is excluded
because M91 Section 0 established it is a data artifact and not a market
condition (see docs/evidence/m91/01-section0-integrity.md).

Two things this script is careful about:

1.  MECHANICAL PERSISTENCE. A quote that has not changed produces an identical
    spread on the next tick. Any P(S_{t+1}=S_t) therefore starts near 1 for
    reasons that have nothing to do with market state. The script measures the
    quote-change rate first, and reports persistence against a null that
    preserves it.

2.  DATA GAPS. The sample contains a 65-minute daily break, weekend closures
    and three multi-day holes. Transitions are computed only WITHIN contiguous
    segments, never across a break.
"""

from __future__ import annotations

import json
import math
import random
import sys
from array import array
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow.parquet as pq

XAU_DIR = Path(sys.argv[1])
OUT = Path(sys.argv[2])

BAD_START, BAD_END = "2026-06-22", "2026-06-26"
SEG_GAP_US = 3600 * 1_000_000  # segment at gaps > 1 hour (see gap histogram)

STATES = ("NORMAL", "ELEVATED", "STRESSED")
TICK_HORIZONS = (1, 5, 30, 60)
TIME_HORIZONS_S = (1, 10, 60, 300)
SEED = 20260912


def load(clean: bool = True):
    ts = array("q")
    sp = array("h")  # spread in 1/100 units
    for f in sorted(XAU_DIR.glob("ticks_*.parquet")):
        pf = pq.ParquetFile(f)
        for rg in range(pf.num_row_groups):
            tb = pf.read_row_group(rg, columns=["ts", "price", "ask"]).to_pydict()
            for t, b, a in zip(tb["ts"], tb["price"], tb["ask"], strict=True):
                if a is None or b is None:
                    continue
                if clean and BAD_START <= t.strftime("%Y-%m-%d") < BAD_END:
                    continue
                ts.append(int(t.timestamp() * 1_000_000))
                sp.append(int(round((a - b) * 100)))
    return ts, sp


def segments(ts: array) -> list[tuple[int, int]]:
    """[start, end) index pairs of contiguous runs."""
    out = []
    s = 0
    for i in range(1, len(ts)):
        if ts[i] - ts[i - 1] > SEG_GAP_US:
            out.append((s, i))
            s = i
    out.append((s, len(ts)))
    return out


def classify(cents: int, t75: int, t90: int) -> int:
    if cents <= t75:
        return 0
    if cents <= t90:
        return 1
    return 2


def matrix(st: array, segs, k: int) -> list[list[int]]:
    m = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]
    for a, b in segs:
        for i in range(a, b - k):
            m[st[i]][st[i + k]] += 1
    return m


def norm(m: list[list[int]]) -> list[list[float | None]]:
    out = []
    for row in m:
        s = sum(row)
        out.append([c / s if s else None for c in row])
    return out


def main() -> None:
    ts, sp = load(clean=True)
    n = len(ts)
    segs = segments(ts)
    seg_ticks = sum(b - a for a, b in segs)

    # ---- gap histogram: justifies the 1-hour segmentation cut -------------
    gapbuckets: Counter[str] = Counter()
    for i in range(1, n):
        g = (ts[i] - ts[i - 1]) / 1_000_000
        if g <= 1:
            gapbuckets["<=1s"] += 1
        elif g <= 60:
            gapbuckets["1s-1m"] += 1
        elif g <= 600:
            gapbuckets["1m-10m"] += 1
        elif g <= 3600:
            gapbuckets["10m-1h"] += 1
        elif g <= 86400:
            gapbuckets["1h-1d"] += 1
        else:
            gapbuckets[">1d"] += 1

    # ---- thresholds from the CLEAN empirical distribution -----------------
    srt = sorted(sp)
    t75 = srt[int(0.75 * n)]
    t90 = srt[int(0.90 * n)]
    del srt

    st = array("b", (classify(c, t75, t90) for c in sp))
    occ = Counter(st)
    occupancy = {STATES[i]: occ[i] / n for i in range(3)}

    # ---- mechanical baseline ---------------------------------------------
    same = 0
    pairs = 0
    for a, b in segs:
        for i in range(a, b - 1):
            pairs += 1
            if sp[i] == sp[i + 1]:
                same += 1
    quote_unchanged_rate = same / pairs if pairs else None

    # dwell: consecutive runs of identical spread value
    runs: list[int] = []
    cur = 1
    for a, b in segs:
        cur = 1
        for i in range(a + 1, b):
            if sp[i] == sp[i - 1]:
                cur += 1
            else:
                runs.append(cur)
                cur = 1
        runs.append(cur)
    runs.sort()

    # ---- tick-time transitions -------------------------------------------
    tick_tr = {}
    for k in TICK_HORIZONS:
        m = matrix(st, segs, k)
        p = norm(m)
        tick_tr[k] = {
            "counts": m,
            "P": p,
            "diag": [p[i][i] for i in range(3)],
            "lift_vs_occupancy": [
                (p[i][i] / occupancy[STATES[i]]) if p[i][i] is not None else None
                for i in range(3)
            ],
        }

    # ---- wall-clock transitions ------------------------------------------
    time_tr = {}
    for dt in TIME_HORIZONS_S:
        d = dt * 1_000_000
        m = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]
        for a, b in segs:
            hi = b
            for i in range(a, b):
                target = ts[i] + d
                if ts[b - 1] < target:
                    break
                j = bisect_left(ts, target, i, hi)
                if j >= b:
                    break
                m[st[i]][st[j]] += 1
        p = norm(m)
        time_tr[dt] = {
            "counts": m,
            "P": p,
            "diag": [p[i][i] for i in range(3)],
            "lift_vs_occupancy": [
                (p[i][i] / occupancy[STATES[i]]) if p[i][i] is not None else None
                for i in range(3)
            ],
        }

    # ---- block-permutation null ------------------------------------------
    # Blocks preserve local quote stickiness; shuffling them destroys any
    # longer-range state structure. Block length is set to the 99th percentile
    # of the identical-spread run length, so a block is long enough to contain
    # a whole quote-stable episode.
    blen = runs[int(0.99 * len(runs))] if runs else 1
    blen = max(blen, 2)
    rnd = random.Random(SEED)
    null_diag: dict[int, list[list[float]]] = {k: [] for k in TICK_HORIZONS}
    for _ in range(20):
        perm = array("b")
        for a, b in segs:
            blocks = [st[i : i + blen] for i in range(a, b, blen)]
            rnd.shuffle(blocks)
            for bl in blocks:
                perm.extend(bl)
        psegs = []
        off = 0
        for a, b in segs:
            psegs.append((off, off + (b - a)))
            off += b - a
        for k in TICK_HORIZONS:
            p = norm(matrix(perm, psegs, k))
            null_diag[k].append([p[i][i] for i in range(3)])

    def band(vals: list[list[float]], i: int) -> dict[str, float]:
        v = sorted(x[i] for x in vals)
        return {"min": v[0], "median": v[len(v) // 2], "max": v[-1]}

    null_summary = {
        k: {STATES[i]: band(null_diag[k], i) for i in range(3)} for k in TICK_HORIZONS
    }

    result = {
        "n_clean_ticks": n,
        "n_segments": len(segs),
        "ticks_in_segments": seg_ticks,
        "gap_histogram": dict(gapbuckets),
        "segment_cut_seconds": SEG_GAP_US / 1_000_000,
        "thresholds_cents": {"p75": t75, "p90": t90},
        "thresholds_units": {"p75": t75 / 100, "p90": t90 / 100},
        "occupancy": occupancy,
        "mechanical": {
            "quote_unchanged_rate": quote_unchanged_rate,
            "n_consecutive_pairs": pairs,
            "identical_run_len_median": runs[len(runs) // 2],
            "identical_run_len_p90": runs[int(0.90 * len(runs))],
            "identical_run_len_p99": runs[int(0.99 * len(runs))],
            "identical_run_len_max": runs[-1],
            "n_runs": len(runs),
        },
        "block_len_used": blen,
        "tick_time": tick_tr,
        "wall_clock": time_tr,
        "permutation_null": null_summary,
    }
    OUT.write_text(json.dumps(result, indent=1, default=float))
    print(f"n={n:,} segments={len(segs)} t75={t75} t90={t90}")
    print(f"occupancy={ {k: round(v,4) for k,v in occupancy.items()} }")
    print(f"quote_unchanged_rate={quote_unchanged_rate:.4f} block_len={blen}")
    for k in TICK_HORIZONS:
        print(f"  k={k:>3} diag={[round(x,4) for x in tick_tr[k]['diag']]}")
    for dt in TIME_HORIZONS_S:
        print(f"  {dt:>4}s diag={[round(x,4) for x in time_tr[dt]['diag']]}")


if __name__ == "__main__":
    main()
