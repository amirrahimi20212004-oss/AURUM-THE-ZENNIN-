"""M91 Section 3 -- the correct null for execution-state persistence.

The fixed-length block permutation used in the first pass is not a fair null
here. The identical-spread run length has median 1, p90 1, p99 3 but a maximum
of 47,262: the 74% quote-unchanged rate is produced by a small number of very
long constant-spread stretches, not by typical stickiness. A block length of 3
shreds those stretches, so the null sits far too low and any observed
persistence clears it trivially.

The null used here permutes the ORDER OF RUNS. It preserves exactly:
  - the marginal distribution of spread values,
  - the full run-length distribution, including the long stretches,
and destroys only the arrangement of runs relative to one another. If observed
persistence exceeds this null, the persistence is a property of how execution
states are sequenced, not of quote stickiness.

Also reports how much of the sample sits inside long constant-spread stretches,
and where those stretches are.
"""

from __future__ import annotations

import json
import random
import sys
from array import array
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pyarrow.parquet as pq

XAU_DIR = Path(sys.argv[1])
OUT = Path(sys.argv[2])

BAD_START, BAD_END = "2026-06-22", "2026-06-26"
SEG_GAP_US = 3600 * 1_000_000
STATES = ("NORMAL", "ELEVATED", "STRESSED")
HORIZONS = (1, 5, 30, 60)
N_PERM = 20
SEED = 20260912


def load():
    ts = array("q")
    sp = array("h")
    for f in sorted(XAU_DIR.glob("ticks_*.parquet")):
        pf = pq.ParquetFile(f)
        for rg in range(pf.num_row_groups):
            tb = pf.read_row_group(rg, columns=["ts", "price", "ask"]).to_pydict()
            for t, b, a in zip(tb["ts"], tb["price"], tb["ask"], strict=True):
                if a is None or b is None:
                    continue
                if BAD_START <= t.strftime("%Y-%m-%d") < BAD_END:
                    continue
                ts.append(int(t.timestamp() * 1_000_000))
                sp.append(int(round((a - b) * 100)))
    return ts, sp


def main() -> None:
    ts, sp = load()
    n = len(ts)

    segs = []
    s = 0
    for i in range(1, n):
        if ts[i] - ts[i - 1] > SEG_GAP_US:
            segs.append((s, i))
            s = i
    segs.append((s, n))

    srt = sorted(sp)
    t75, t90 = srt[int(0.75 * n)], srt[int(0.90 * n)]
    del srt
    st = array("b", (0 if c <= t75 else (1 if c <= t90 else 2) for c in sp))
    occ = Counter(st)

    # ---- long constant-spread stretches ----------------------------------
    long_runs = []
    inside_long = 0
    LONG = 1000
    for a, b in segs:
        i = a
        while i < b:
            j = i + 1
            while j < b and sp[j] == sp[i]:
                j += 1
            ln = j - i
            if ln >= LONG:
                long_runs.append(
                    {
                        "start": datetime.fromtimestamp(
                            ts[i] / 1e6, timezone.utc
                        ).isoformat(),
                        "end": datetime.fromtimestamp(
                            ts[j - 1] / 1e6, timezone.utc
                        ).isoformat(),
                        "ticks": ln,
                        "spread": sp[i] / 100.0,
                        "minutes": (ts[j - 1] - ts[i]) / 6e7,
                    }
                )
                inside_long += ln
            i = j

    # ---- runs, as (value, length) ----------------------------------------
    runs_per_seg = []
    for a, b in segs:
        rr = []
        i = a
        while i < b:
            j = i + 1
            while j < b and sp[j] == sp[i]:
                j += 1
            rr.append((st[i], j - i))
            i = j
        runs_per_seg.append(rr)

    def diag_from_states(seq: array, bounds) -> list[float]:
        out = []
        for k in HORIZONS:
            m = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]
            for a, b in bounds:
                for i in range(a, b - k):
                    m[seq[i]][seq[i + k]] += 1
            row = []
            for i in range(3):
                tot = sum(m[i])
                row.append(m[i][i] / tot if tot else float("nan"))
            out.append(row)
        return out

    obs = diag_from_states(st, segs)

    rnd = random.Random(SEED)
    null: list[list[list[float]]] = []
    for _ in range(N_PERM):
        perm = array("b")
        bounds = []
        off = 0
        for rr in runs_per_seg:
            shuffled = rr[:]
            rnd.shuffle(shuffled)
            ln = 0
            for v, c in shuffled:
                perm.extend(array("b", [v]) * c)
                ln += c
            bounds.append((off, off + ln))
            off += ln
        null.append(diag_from_states(perm, bounds))

    def band(hi: int, si: int) -> dict[str, float]:
        v = sorted(x[hi][si] for x in null)
        return {"min": v[0], "median": v[len(v) // 2], "max": v[-1]}

    result = {
        "n": n,
        "thresholds_cents": {"p75": t75, "p90": t90},
        "occupancy": {STATES[i]: occ[i] / n for i in range(3)},
        "long_runs": {
            "definition": f"constant spread for >= {LONG} consecutive ticks",
            "count": len(long_runs),
            "ticks_inside": inside_long,
            "fraction_of_sample": inside_long / n,
            "largest": sorted(long_runs, key=lambda r: -r["ticks"])[:15],
        },
        "run_permutation_null": {
            HORIZONS[hi]: {
                STATES[si]: {
                    "observed": obs[hi][si],
                    "null": band(hi, si),
                    "exceeds_null": obs[hi][si] > band(hi, si)["max"],
                }
                for si in range(3)
            }
            for hi in range(len(HORIZONS))
        },
        "n_permutations": N_PERM,
    }
    OUT.write_text(json.dumps(result, indent=1, default=float))
    print(f"n={n:,} long_runs={len(long_runs)} inside={inside_long:,} "
          f"({100*inside_long/n:.2f}%)")
    for hi, k in enumerate(HORIZONS):
        for si, s in enumerate(STATES):
            b = band(hi, si)
            flag = "ABOVE" if obs[hi][si] > b["max"] else "inside"
            print(f"  k={k:>3} {s:>9}: obs={obs[hi][si]:.4f} "
                  f"null[{b['min']:.4f},{b['max']:.4f}] -> {flag}")


if __name__ == "__main__":
    main()
