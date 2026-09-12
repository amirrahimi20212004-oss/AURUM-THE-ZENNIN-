"""M91 Sections 1-3, final -- persistence on the genuinely-varying subset.

The LSE XAU/USD spread series is a mixture of two encodings:

  (a) 531 stretches in which the spread is pinned to one value for a duration
      that is an exact integer number of hours (60.0 min x368, 120.0 x70,
      180.0 x24, 240.0 x7, 300.0 x3, plus weekend-spanning blocks and a few
      hour-multiples offset by the 65-minute daily break). These hold 71.45%
      of all ticks. Within them the spread cannot change by construction, so
      any persistence measured there is a property of the encoding.

  (b) the remaining ~28.5% of ticks, in which the spread varies tick by tick.

Only (b) can carry information about execution-state dynamics. This script
measures occupancy, transition matrices and the run-permutation null on (b)
alone, and reports (a) separately so the difference is visible.
"""

from __future__ import annotations

import json
import random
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


def raw_segments(ts: array) -> list[tuple[int, int]]:
    out = []
    s = 0
    for i in range(1, len(ts)):
        if ts[i] - ts[i - 1] > SEG_GAP_US:
            out.append((s, i))
            s = i
    out.append((s, len(ts)))
    return out


def diag(seq, bounds, horizons=HORIZONS):
    res = []
    for k in horizons:
        m = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]
        for a, b in bounds:
            for i in range(a, b - k):
                m[seq[i]][seq[i + k]] += 1
        res.append(
            {
                "counts": m,
                "P": [
                    [c / sum(r) if sum(r) else None for c in r] for r in m
                ],
                "diag": [
                    m[i][i] / sum(m[i]) if sum(m[i]) else None for i in range(3)
                ],
            }
        )
    return res


def run_perm_null(states, bounds, rnd):
    """Permute the order of identical-state runs, preserving run lengths."""
    perm = array("b")
    nb = []
    off = 0
    for a, b in bounds:
        rr = []
        i = a
        while i < b:
            j = i + 1
            while j < b and states[j] == states[i]:
                j += 1
            rr.append((states[i], j - i))
            i = j
        rnd.shuffle(rr)
        ln = 0
        for v, c in rr:
            perm.extend(array("b", [v]) * c)
            ln += c
        nb.append((off, off + ln))
        off += ln
    return perm, nb


def main() -> None:
    ts, sp = load()
    n = len(ts)
    segs = raw_segments(ts)

    # ---- locate pinned stretches -----------------------------------------
    pinned = bytearray(n)  # 1 = inside a pinned stretch
    pin_info = []
    for a, b in segs:
        i = a
        while i < b:
            j = i + 1
            while j < b and sp[j] == sp[i]:
                j += 1
            if j - i >= PIN_MIN_TICKS:
                for t in range(i, j):
                    pinned[t] = 1
                pin_info.append(
                    {
                        "ticks": j - i,
                        "minutes": (ts[j - 1] - ts[i]) / 6e7,
                        "spread": sp[i] / 100.0,
                    }
                )
            i = j
    n_pinned = sum(pinned)

    # Duration alignment of pinned stretches: how close to an integer hour?
    align = Counter()
    for p in pin_info:
        m = p["minutes"]
        nearest = round(m / 60.0)
        if nearest >= 1:
            err = abs(m - nearest * 60.0)
            align["within_6s" if err <= 0.1 else ("within_5min" if err <= 5 else "other")] += 1
        else:
            align["under_1h"] += 1

    # ---- varying subset ---------------------------------------------------
    keep = [i for i in range(n) if not pinned[i]]
    vsp = array("h", (sp[i] for i in keep))
    m = len(vsp)
    srt = sorted(vsp)
    t75, t90 = srt[int(0.75 * m)], srt[int(0.90 * m)]
    del srt

    # Segments of the varying subset: break wherever the original indices are
    # not consecutive (i.e. a pinned stretch or a data gap sits between).
    vbounds = []
    s = 0
    for x in range(1, m):
        if keep[x] != keep[x - 1] + 1 or ts[keep[x]] - ts[keep[x - 1]] > SEG_GAP_US:
            vbounds.append((s, x))
            s = x
    vbounds.append((s, m))
    vbounds = [(a, b) for a, b in vbounds if b - a > max(HORIZONS)]

    vst = array("b", (0 if c <= t75 else (1 if c <= t90 else 2) for c in vsp))
    vocc = Counter(vst)
    usable = sum(b - a for a, b in vbounds)

    obs = diag(vst, vbounds)
    rnd = random.Random(SEED)
    nulls = []
    for _ in range(N_PERM):
        perm, nb = run_perm_null(vst, vbounds, rnd)
        nulls.append(diag(perm, nb))

    def band(hi, si):
        v = sorted(x[hi]["diag"][si] for x in nulls)
        return {"min": v[0], "median": v[len(v) // 2], "max": v[-1]}

    # Quote-unchanged rate inside the varying subset.
    same = tot = 0
    for a, b in vbounds:
        for i in range(a, b - 1):
            tot += 1
            if vsp[i] == vsp[i + 1]:
                same += 1

    result = {
        "n_clean": n,
        "pinned": {
            "definition": f"constant spread for >= {PIN_MIN_TICKS} consecutive ticks",
            "n_stretches": len(pin_info),
            "ticks": n_pinned,
            "fraction_of_clean_sample": n_pinned / n,
            "duration_alignment_to_integer_hour": dict(align),
        },
        "varying_subset": {
            "ticks": m,
            "fraction_of_clean_sample": m / n,
            "n_segments": len(vbounds),
            "usable_ticks_in_segments": usable,
            "thresholds_cents": {"p75": t75, "p90": t90},
            "thresholds_units": {"p75": t75 / 100, "p90": t90 / 100},
            "occupancy": {STATES[i]: vocc[i] / m for i in range(3)},
            "quote_unchanged_rate": same / tot if tot else None,
        },
        "transitions": {
            HORIZONS[hi]: {
                "P": obs[hi]["P"],
                "counts": obs[hi]["counts"],
                "by_state": {
                    STATES[si]: {
                        "observed_diag": obs[hi]["diag"][si],
                        "null": band(hi, si),
                        "exceeds_null": obs[hi]["diag"][si] > band(hi, si)["max"],
                        "occupancy": vocc[si] / m,
                        "lift_vs_occupancy": obs[hi]["diag"][si] / (vocc[si] / m),
                    }
                    for si in range(3)
                },
            }
            for hi in range(len(HORIZONS))
        },
        "n_permutations": N_PERM,
    }
    OUT.write_text(json.dumps(result, indent=1, default=float))
    v = result["varying_subset"]
    print(f"clean={n:,}  pinned={n_pinned:,} ({100*n_pinned/n:.2f}%)  "
          f"varying={m:,} in {len(vbounds)} segments")
    print(f"alignment: {dict(align)}")
    print(f"thresholds p75={t75} p90={t90}  occupancy="
          f"{ {k: round(x,4) for k,x in v['occupancy'].items()} }")
    print(f"quote_unchanged_rate(varying)={v['quote_unchanged_rate']:.4f}")
    for hi, k in enumerate(HORIZONS):
        for si, s in enumerate(STATES):
            c = result["transitions"][k]["by_state"][s]
            flag = "ABOVE" if c["exceeds_null"] else "INSIDE"
            print(f"  k={k:>3} {s:>9}: obs={c['observed_diag']:.4f} "
                  f"null[{c['null']['min']:.4f},{c['null']['max']:.4f}] -> {flag}")


if __name__ == "__main__":
    main()
