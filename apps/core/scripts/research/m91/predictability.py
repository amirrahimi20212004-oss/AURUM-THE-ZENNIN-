"""M91 Section 5 -- how predictable is execution state, and what is the ceiling?

Measurement only. No model is fitted, no parameter is searched, no threshold is
tuned. Every number is either a count, an entropy, or the accuracy of a rule
that has no free parameters:

  majority      always predict the most common state (the naive floor)
  persistence   predict S_{t+k} = S_t
  markov1       predict argmax_j P(S_{t+k}=j | S_t)
  markov_h      predict argmax_j P(S_{t+k}=j | S_t, ..., S_{t-h+1})

The ceiling is information-theoretic. Given the conditioning variable X, no
predictor of S_{t+k} can beat the Bayes accuracy sum_x max_j P(x, j), and
Fano's inequality bounds the error rate from below via H(S_{t+k} | X). Both are
reported: the Bayes accuracy is the exact ceiling for that conditioning set,
Fano is the classical bound.

Run on the clean varying subset (2026-07-22 -> 2026-08-07).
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
SEG_GAP_US = 3600 * 1_000_000
PIN_MIN_TICKS = 1000
STATES = ("NORMAL", "ELEVATED", "STRESSED")
TICK_HORIZONS = (1, 5, 30, 60)
TIME_HORIZONS_S = (1, 10, 60, 300)
HISTORIES = (1, 2, 3, 5)
N_PERM = 20
SEED = 20260912


def load_varying():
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
    vts = array("q", (ts[i] for i in keep))
    vsp = array("h", (sp[i] for i in keep))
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
    return vts, vsp, bounds


def entropy(counts) -> float:
    tot = sum(counts)
    if tot == 0:
        return 0.0
    h = 0.0
    for c in counts:
        if c:
            p = c / tot
            h -= p * math.log2(p)
    return h


def analyse(joint: dict, n: int) -> dict:
    """joint: {context -> Counter(target)}. Returns accuracy and entropies."""
    bayes_hits = 0
    hcond = 0.0
    tgt = Counter()
    for cnt in joint.values():
        tot = sum(cnt.values())
        bayes_hits += max(cnt.values())
        hcond += (tot / n) * entropy(list(cnt.values()))
        tgt.update(cnt)
    hy = entropy(list(tgt.values()))
    mi = hy - hcond
    bayes_acc = bayes_hits / n
    # Fano: H(Y|X) <= H_b(Pe) + Pe*log2(|Y|-1); invert numerically for Pe.
    lo, hi = 0.0, 1.0 - 1.0 / 3
    for _ in range(60):
        mid = (lo + hi) / 2
        hb = 0.0
        if 0 < mid < 1:
            hb = -mid * math.log2(mid) - (1 - mid) * math.log2(1 - mid)
        if hb + mid * math.log2(2) < hcond:
            lo = mid
        else:
            hi = mid
    return {
        "n": n,
        "H_target_bits": hy,
        "H_conditional_bits": hcond,
        "mutual_information_bits": mi,
        "mi_fraction_of_H": mi / hy if hy else None,
        "bayes_accuracy": bayes_acc,
        "fano_error_lower_bound": lo,
        "fano_accuracy_upper_bound": 1 - lo,
        "n_contexts": len(joint),
    }


def main() -> None:
    ts, sp, bounds = load_varying()
    m = len(sp)
    srt = sorted(sp)
    t75, t90 = srt[int(0.75 * m)], srt[int(0.90 * m)]
    del srt
    st = array("b", (0 if c <= t75 else (1 if c <= t90 else 2) for c in sp))
    occ = Counter(st)
    majority = max(occ, key=lambda k: occ[k])
    usable = sum(b - a for a, b in bounds)

    res: dict[str, object] = {
        "n_varying": m,
        "n_segments": len(bounds),
        "occupancy": {STATES[i]: occ[i] / m for i in range(3)},
        "majority_state": STATES[majority],
        "majority_accuracy": occ[majority] / m,
        "thresholds_cents": {"p75": t75, "p90": t90},
        "tick_horizons": {},
        "wall_clock": {},
    }

    rnd = random.Random(SEED)
    for k in TICK_HORIZONS:
        entry: dict[str, object] = {}
        # persistence rule
        hit = tot = 0
        for a, b in bounds:
            for i in range(a, b - k):
                tot += 1
                if st[i] == st[i + k]:
                    hit += 1
        entry["persistence_rule_accuracy"] = hit / tot
        entry["n_pairs"] = tot
        # conditioning on h ticks of history
        for h in HISTORIES:
            joint: dict[tuple, Counter] = defaultdict(Counter)
            nn = 0
            for a, b in bounds:
                for i in range(a + h - 1, b - k):
                    ctx = tuple(st[i - h + 1 : i + 1])
                    joint[ctx][st[i + k]] += 1
                    nn += 1
            entry[f"history_{h}"] = analyse(joint, nn)
        # permutation null on the h=1 mutual information
        mis = []
        for _ in range(N_PERM):
            perm = list(st)
            rnd.shuffle(perm)
            joint = defaultdict(Counter)
            nn = 0
            for a, b in bounds:
                for i in range(a, b - k):
                    joint[(perm[i],)][perm[i + k]] += 1
                    nn += 1
            mis.append(analyse(joint, nn)["mutual_information_bits"])
        mis.sort()
        entry["mi_permutation_null"] = {
            "min": mis[0],
            "median": mis[len(mis) // 2],
            "max": mis[-1],
        }
        entry["mi_exceeds_null"] = (
            entry["history_1"]["mutual_information_bits"] > mis[-1]
        )
        res["tick_horizons"][k] = entry

    # ---- wall-clock horizons on the same subset --------------------------
    for dt in TIME_HORIZONS_S:
        d = dt * 1_000_000
        joint: dict[tuple, Counter] = defaultdict(Counter)
        hit = nn = 0
        for a, b in bounds:
            for i in range(a, b):
                target = ts[i] + d
                if ts[b - 1] < target:
                    break
                j = bisect_left(ts, target, i, b)
                if j >= b:
                    break
                joint[(st[i],)][st[j]] += 1
                nn += 1
                if st[i] == st[j]:
                    hit += 1
        if nn:
            res["wall_clock"][dt] = {
                "persistence_rule_accuracy": hit / nn,
                **analyse(joint, nn),
            }

    OUT.write_text(json.dumps(res, indent=1, default=float))

    print(
        f"n={m:,} usable={usable:,} majority={STATES[majority]} "
        f"acc={occ[majority]/m:.4f}"
    )
    print(
        f"\n{'k':>4} {'persist':>8} {'bayes|1':>8} {'bayes|3':>8} {'bayes|5':>8} "
        f"{'MI|1':>7} {'null max':>9} {'>null':>6}"
    )
    for k in TICK_HORIZONS:
        e = res["tick_horizons"][k]
        print(
            f"{k:>4} {e['persistence_rule_accuracy']:>8.4f} "
            f"{e['history_1']['bayes_accuracy']:>8.4f} "
            f"{e['history_3']['bayes_accuracy']:>8.4f} "
            f"{e['history_5']['bayes_accuracy']:>8.4f} "
            f"{e['history_1']['mutual_information_bits']:>7.4f} "
            f"{e['mi_permutation_null']['max']:>9.6f} "
            f"{e['mi_exceeds_null']!s:>6}"
        )
    print(f"\n{'sec':>5} {'persist':>8} {'bayes':>8} {'MI bits':>8} {'MI/H':>7}")
    for dt in TIME_HORIZONS_S:
        w = res["wall_clock"].get(dt)
        if w:
            print(
                f"{dt:>5} {w['persistence_rule_accuracy']:>8.4f} "
                f"{w['bayes_accuracy']:>8.4f} "
                f"{w['mutual_information_bits']:>8.4f} "
                f"{w['mi_fraction_of_H']:>7.4f}"
            )


if __name__ == "__main__":
    main()
