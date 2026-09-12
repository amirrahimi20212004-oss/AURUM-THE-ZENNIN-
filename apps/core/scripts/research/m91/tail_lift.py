"""M91 Section 5 -- the quantity that survives at long horizons.

Section 5 found that Bayes accuracy conditioned on the current execution state
decays to the naive majority baseline by roughly 60 seconds, while mutual
information stays far above its permutation null. Both are true: the MODAL
prediction stops changing (NORMAL is always the best single guess) while the
TAIL PROBABILITY keeps shifting. For cost modelling the tail is the part that
matters -- what a trade costs depends on P(STRESSED), not on the modal state.

This script reports, for each wall-clock horizon, the full conditional
distribution P(S_{t+dt} | S_t) and the lift of P(STRESSED) over its base rate.
"""

from __future__ import annotations

import json
import sys
from array import array
from bisect import bisect_left
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq

XAU_DIR = Path(sys.argv[1])
OUT = Path(sys.argv[2])

BAD_START, BAD_END = "2026-06-22", "2026-06-26"
SEG_GAP_US = 3600 * 1_000_000
PIN_MIN_TICKS = 1000
STATES = ("NORMAL", "ELEVATED", "STRESSED")
TIME_HORIZONS_S = (1, 5, 10, 30, 60, 120, 300, 600)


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
                sp.append(int(round((a - b) * 100)))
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
    vts = array("q", (ts[i] for i in keep))
    vsp = array("h", (sp[i] for i in keep))
    m = len(vsp)
    srt = sorted(vsp)
    t75, t90 = srt[int(0.75 * m)], srt[int(0.90 * m)]
    del srt
    st = array("b", (0 if c <= t75 else (1 if c <= t90 else 2) for c in vsp))

    breaks = [0]
    for x in range(1, len(keep)):
        if keep[x] != keep[x - 1] + 1 or ts[keep[x]] - ts[keep[x - 1]] > SEG_GAP_US:
            breaks.append(x)
    breaks.append(len(keep))
    bounds = [
        (breaks[i], breaks[i + 1])
        for i in range(len(breaks) - 1)
        if breaks[i + 1] - breaks[i] > 400
    ]

    # Mean spread per state, for the cost interpretation.
    ssum = [0.0, 0.0, 0.0]
    scnt = [0, 0, 0]
    for i in range(m):
        ssum[st[i]] += vsp[i]
        scnt[st[i]] += 1
    mean_spread = [ssum[i] / scnt[i] / 100.0 for i in range(3)]

    out = {
        "n_varying": m,
        "thresholds_cents": {"p75": t75, "p90": t90},
        "mean_spread_by_state": dict(zip(STATES, mean_spread, strict=True)),
        "horizons": {},
    }
    for dt in TIME_HORIZONS_S:
        d = dt * 1_000_000
        mat = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]
        for a, b in bounds:
            for i in range(a, b):
                target = vts[i] + d
                if vts[b - 1] < target:
                    break
                j = bisect_left(vts, target, i, b)
                if j >= b:
                    break
                mat[st[i]][st[j]] += 1
        tot = sum(sum(r) for r in mat)
        if tot == 0:
            continue
        base = [sum(mat[i][j] for i in range(3)) / tot for j in range(3)]
        P = [[c / sum(r) if sum(r) else None for c in r] for r in mat]
        # expected spread conditional on the starting state
        exp_spread = [
            sum(P[i][j] * mean_spread[j] for j in range(3)) if all(
                x is not None for x in P[i]
            ) else None
            for i in range(3)
        ]
        out["horizons"][dt] = {
            "n": tot,
            "counts": mat,
            "P": P,
            "base_rate": dict(zip(STATES, base, strict=True)),
            "P_stressed_given": {
                STATES[i]: P[i][2] for i in range(3)
            },
            "stressed_lift": {
                STATES[i]: (P[i][2] / base[2] if base[2] else None) for i in range(3)
            },
            "expected_spread_given_state": dict(
                zip(STATES, exp_spread, strict=True)
            ),
            "expected_spread_spread": (
                max(x for x in exp_spread if x is not None)
                - min(x for x in exp_spread if x is not None)
            ),
        }

    OUT.write_text(json.dumps(out, indent=1, default=float))
    print(f"n={m:,}  mean spread by state: "
          f"{ {s: round(x,4) for s, x in zip(STATES, mean_spread, strict=True)} }")
    print(f"\n{'dt(s)':>6} {'base P(STR)':>12} "
          f"{'P(STR|NORM)':>12} {'P(STR|ELEV)':>12} {'P(STR|STR)':>12} "
          f"{'lift(STR)':>10} {'E[sp|NORM]':>11} {'E[sp|STR]':>10} {'delta':>7}")
    for dt, h in out["horizons"].items():
        g = h["P_stressed_given"]
        e = h["expected_spread_given_state"]
        print(f"{dt:>6} {h['base_rate']['STRESSED']:>12.4f} "
              f"{g['NORMAL']:>12.4f} {g['ELEVATED']:>12.4f} {g['STRESSED']:>12.4f} "
              f"{h['stressed_lift']['STRESSED']:>10.2f} "
              f"{e['NORMAL']:>11.4f} {e['STRESSED']:>10.4f} "
              f"{h['expected_spread_spread']:>7.4f}")


if __name__ == "__main__":
    main()
