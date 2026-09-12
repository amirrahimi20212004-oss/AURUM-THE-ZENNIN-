"""M91 Section 3 -- is execution state Markov, or does it carry longer memory?

The run-permutation null used earlier is biased upward at k=1: shuffling runs of
a three-valued series can place two same-valued runs next to each other, which
merges them and raises the null's one-step persistence above the observed value.
That bias makes the k=1 comparison uninterpretable.

This script avoids it. It takes the empirical one-step transition matrix P,
raises it to the k-th power, and compares P^k against the empirically measured
k-step matrix. The comparison needs no permutation and no simulation:

  - observed k-step ~= P^k  ->  the process is first-order Markov. Persistence
    is real but fully described by one step.
  - observed k-step  >  P^k  ->  memory beyond one step: the state is more
    persistent than its own one-step dynamics imply.

Run on the varying subset only (the 28.55% of ticks that are not inside a
pinned constant-spread stretch).
"""

from __future__ import annotations

import json
import sys
from array import array
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq

XAU_DIR = Path(sys.argv[1])
OUT = Path(sys.argv[2])

BAD_START, BAD_END = "2026-06-22", "2026-06-26"
SEG_GAP_US = 3600 * 1_000_000
PIN_MIN_TICKS = 1000
STATES = ("NORMAL", "ELEVATED", "STRESSED")
HORIZONS = (1, 5, 30, 60)


def matmul(a, b):
    return [
        [sum(a[i][t] * b[t][j] for t in range(3)) for j in range(3)] for i in range(3)
    ]


def mpow(p, k):
    r = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]
    base = [row[:] for row in p]
    while k:
        if k & 1:
            r = matmul(r, base)
        base = matmul(base, base)
        k >>= 1
    return r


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
                if BAD_START <= t.strftime("%Y-%m-%d") < BAD_END:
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

    keep = [i for i in range(n) if not pinned[i]]
    vsp = array("h", (sp[i] for i in keep))
    m = len(vsp)
    srt = sorted(vsp)
    t75, t90 = srt[int(0.75 * m)], srt[int(0.90 * m)]
    del srt
    st = array("b", (0 if c <= t75 else (1 if c <= t90 else 2) for c in vsp))
    occ = Counter(st)

    bounds = []
    s = 0
    for x in range(1, m):
        if keep[x] != keep[x - 1] + 1 or ts[keep[x]] - ts[keep[x - 1]] > SEG_GAP_US:
            bounds.append((s, x))
            s = x
    bounds.append((s, m))
    bounds = [(a, b) for a, b in bounds if b - a > max(HORIZONS)]

    def emp(k):
        c = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]
        for a, b in bounds:
            for i in range(a, b - k):
                c[st[i]][st[i + k]] += 1
        return c, [[x / sum(r) if sum(r) else None for x in r] for r in c]

    c1, p1 = emp(1)
    out = {
        "n_varying": m,
        "n_segments": len(bounds),
        "thresholds_cents": {"p75": t75, "p90": t90},
        "occupancy": {STATES[i]: occ[i] / m for i in range(3)},
        "P1_counts": c1,
        "P1": p1,
        "comparison": {},
    }
    for k in HORIZONS:
        ck, pk = emp(k)
        mk = mpow(p1, k)
        out["comparison"][k] = {
            "empirical_P": pk,
            "markov_Pk": mk,
            "diag_empirical": [pk[i][i] for i in range(3)],
            "diag_markov": [mk[i][i] for i in range(3)],
            "excess_over_markov": [pk[i][i] - mk[i][i] for i in range(3)],
            "n_transitions": [sum(r) for r in ck],
        }
    OUT.write_text(json.dumps(out, indent=1, default=float))

    print(
        f"varying n={m:,}  occupancy="
        f"{ {s: round(occ[i]/m, 4) for i, s in enumerate(STATES)} }"
    )
    print("\nP (one step):")
    for i, s in enumerate(STATES):
        print(f"  {s:>9} -> " + "  ".join(f"{p1[i][j]:.4f}" for j in range(3)))
    print(
        f"\n{'k':>4} {'state':>9} {'empirical':>10} {'Markov P^k':>11} "
        f"{'excess':>9} {'occupancy':>10}"
    )
    for k in HORIZONS:
        cm = out["comparison"][k]
        for i, s in enumerate(STATES):
            print(
                f"{k:>4} {s:>9} {cm['diag_empirical'][i]:>10.4f} "
                f"{cm['diag_markov'][i]:>11.4f} "
                f"{cm['excess_over_markov'][i]:>+9.4f} {occ[i]/m:>10.4f}"
            )


if __name__ == "__main__":
    main()
