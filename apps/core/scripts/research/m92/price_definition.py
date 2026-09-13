"""M92 Part 3 -- price-definition robustness on LIVE-SPREAD data only.

M86 Phase 1 built BID, MID and ASK series from the same ticks and found the IC
changed by 0.1-0.2%, concluding the effect is a property of the price process
rather than the quote side, and falsifying M83's Roll-bounce mechanism.

That test ran on 2026-04-27 -> 2026-08-07. M91 later established that the LSE
spread field was HOUR-STAMPED on every day through 2026-07-17: one value held
constant across whole hours. Where the spread is constant,

    mid_t - mid_{t-1} == bid_t - bid_{t-1}   exactly

so `distance_from_prev_low = C_t - L_{t-1}` is IDENTICAL between the bid and mid
series by construction, not by finding. Roughly 84% of M86 Phase 1's window was
hour-stamped, so its near-zero attenuation is largely mechanical.

This script re-runs the test on the live-spread era only (2026-07-23 onward),
where the spread changes on ~91% of ticks and the three series genuinely differ.

Pre-registered kill rule KR-3: a change in |IC| of more than 20% between any two
of bid, mid and ask on identical rows, or any sign change, archives the finding.
"""

from __future__ import annotations

import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

import pyarrow.parquet as pq

OUT = Path(sys.argv[1])
FILES = [Path(p) for p in sys.argv[2].split(",") if p]
LIVE_FROM = "2026-07-23"  # first fully-live day; 07-22 is the mixed day
HORIZONS = (3, 12)
BAR_SECONDS = 60
N_PERM = 400
SEED = 20260913


def build_bars(files, which: str):
    """1-minute OHLC from ticks, for one price definition."""
    bars: dict[int, list[float]] = {}
    order: list[int] = []
    for f in sorted(files):
        pf = pq.ParquetFile(f)
        names = set(pf.schema_arrow.names)
        bid_col = "bid" if "bid" in names else "price"
        for rg in range(pf.num_row_groups):
            tb = pf.read_row_group(rg, columns=["ts", bid_col, "ask"]).to_pydict()
            for t, b, a in zip(tb["ts"], tb[bid_col], tb["ask"], strict=True):
                if a is None or b is None:
                    continue
                if t.strftime("%Y-%m-%d") < LIVE_FROM:
                    continue
                px = b if which == "bid" else (a if which == "ask" else (a + b) / 2.0)
                k = int(t.timestamp()) // BAR_SECONDS
                row = bars.get(k)
                if row is None:
                    bars[k] = [px, px, px, px]
                    order.append(k)
                else:
                    if px > row[1]:
                        row[1] = px
                    if px < row[2]:
                        row[2] = px
                    row[3] = px
    order.sort()
    return order, bars


def ranks(vals):
    n = len(vals)
    idx = sorted(range(n), key=lambda i: vals[i])
    r = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and vals[idx[j + 1]] == vals[idx[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            r[idx[k]] = avg
        i = j + 1
    return r


def pearson(x, y):
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    num = sxx = syy = 0.0
    for i in range(n):
        dx, dy = x[i] - mx, y[i] - my
        num += dx * dy
        sxx += dx * dx
        syy += dy * dy
    return num / math.sqrt(sxx * syy) if sxx > 0 and syy > 0 else float("nan")


def mutual_information(x, y, bins=10):
    n = len(x)
    xr, yr = ranks(x), ranks(y)
    xb = [min(bins - 1, int((v - 1) * bins / n)) for v in xr]
    yb = [min(bins - 1, int((v - 1) * bins / n)) for v in yr]
    joint, px, py = defaultdict(int), defaultdict(int), defaultdict(int)
    for a, b in zip(xb, yb, strict=True):
        joint[(a, b)] += 1
        px[a] += 1
        py[b] += 1
    return sum(
        (c / n) * math.log2((c / n) / ((px[a] / n) * (py[b] / n)))
        for (a, b), c in joint.items()
    )


def measure(order, bars, h, rnd):
    """distance_from_prev_low vs the h-bar forward move anchored at C_{t+1}."""
    feat, label = [], []
    for i in range(1, len(order) - h - 1):
        # contiguity: this bar, the previous one, and the whole forward window
        if order[i] - order[i - 1] != 1:
            continue
        if order[i + 1 + h] - order[i + 1] != h:
            continue
        c_t = bars[order[i]][3]
        low_prev = bars[order[i - 1]][2]
        feat.append(c_t - low_prev)
        anchor = bars[order[i + 1]][3]
        label.append(bars[order[i + 1 + h]][3] - anchor)
    if len(feat) < 5000:
        return None
    fr, lr = ranks(feat), ranks(label)
    ic = pearson(fr, lr)
    # block permutation, block = h
    blocks = [lr[j : j + h] for j in range(0, len(lr), h)]
    null = []
    for _ in range(N_PERM):
        rnd.shuffle(blocks)
        perm = [v for b in blocks for v in b][: len(lr)]
        null.append(abs(pearson(fr, perm)))
    null.sort()
    ceiling = null[int(0.95 * len(null))]
    more_extreme = sum(1 for v in null if v >= abs(ic))
    return {
        "n": len(feat),
        "ic": ic,
        "abs_ic": abs(ic),
        "block_ceiling_95": ceiling,
        "ratio_to_ceiling": abs(ic) / ceiling if ceiling > 0 else None,
        "permutation_p": (more_extreme + 1) / (N_PERM + 1),
        "mutual_information_bits": mutual_information(feat, label),
    }


def main() -> None:
    rnd = random.Random(SEED)
    res: dict[str, object] = {
        "live_from": LIVE_FROM,
        "bar_seconds": BAR_SECONDS,
        "n_permutations": N_PERM,
        "kill_rule": "KR-3: >20% change in |IC| between any two series, or a sign change",
        "series": {},
    }
    for which in ("bid", "mid", "ask"):
        order, bars = build_bars(FILES, which)
        per_h = {}
        for h in HORIZONS:
            per_h[h] = measure(order, bars, h, rnd)
        res["series"][which] = {"bars": len(order), "by_horizon": per_h}
        print(
            f"{which.upper():>4} bars={len(order):,} "
            + "  ".join(
                f"h={h}: IC={per_h[h]['ic']:+.5f} ratio={per_h[h]['ratio_to_ceiling']:.3f}"
                for h in HORIZONS
                if per_h[h]
            ),
            flush=True,
        )

    # attenuation, relative to BID (what Aurum's corpus actually is)
    att = {}
    for h in HORIZONS:
        base = res["series"]["bid"]["by_horizon"][h]
        if not base:
            continue
        row = {}
        for which in ("mid", "ask"):
            v = res["series"][which]["by_horizon"][h]
            if not v:
                continue
            row[which] = {
                "ic": v["ic"],
                "pct_change_vs_bid": 100
                * (v["abs_ic"] - base["abs_ic"])
                / base["abs_ic"],
                "sign_changed": (v["ic"] > 0) != (base["ic"] > 0),
            }
        worst = max((abs(r["pct_change_vs_bid"]) for r in row.values()), default=0.0)
        row["max_abs_pct_change"] = worst
        row["kr3_breached"] = bool(
            worst > 20
            or any(r.get("sign_changed") for r in row.values() if isinstance(r, dict))
        )
        att[h] = row
    res["attenuation_vs_bid"] = att

    OUT.write_text(json.dumps(res, indent=1, default=float))
    print(f"\nwrote {OUT}")
    print(
        f"\n{'h':>4} {'bid IC':>10} {'mid IC':>10} {'ask IC':>10} "
        f"{'max |Δ%|':>9} {'KR-3':>10}"
    )
    for h in HORIZONS:
        if h not in att:
            continue
        b = res["series"]["bid"]["by_horizon"][h]["ic"]
        m = att[h]["mid"]["ic"]
        a = att[h]["ask"]["ic"]
        print(
            f"{h:>4} {b:>+10.5f} {m:>+10.5f} {a:>+10.5f} "
            f"{att[h]['max_abs_pct_change']:>8.2f}% "
            f"{'BREACHED' if att[h]['kr3_breached'] else 'pass':>10}"
        )


if __name__ == "__main__":
    main()
