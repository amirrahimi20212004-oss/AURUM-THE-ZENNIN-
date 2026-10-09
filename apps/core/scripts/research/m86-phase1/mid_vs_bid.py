"""Phase 1 — settle M83's mechanism: does the effect survive on MID prices?

M83 concluded the surviving OHLC effect was Roll (1984) bid-ask bounce. The LSE
audit then proved Aurum's corpus is a pure BID series — and a bid-only tape
cannot bounce, because bounce requires transaction prices alternating between
bid and ask. So M83's mechanism cannot be right as stated.

This test uses real bid AND ask ticks to decide between the two candidates:

  BOUNCE-LIKE (spread-driven)  -> the effect lives in the quote side and should
                                  WEAKEN materially on mid prices.
  QUOTE-REVISION (bid dynamics) -> the effect is in the bid process itself and
                                  should SURVIVE on mid, since mid inherits it.

Both series are built from the SAME ticks over the SAME window, so nothing but
the price definition differs.
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "m83"))

import glob
import json
import math
import os
import sys
from collections import defaultdict

import pyarrow.parquet as pq
from lib import spearman

from aurum_core.common.rng import SeededRng

WORK = os.environ["WORK"]
BAR_SEC = 60  # 1-minute bars: the finest resolution with enough bars
HORIZONS = (3, 12)  # matches M83's pre-registered pair, in bars
SEED = 79079

rows = []
for f in sorted(glob.glob(f"{WORK}/*.parquet")) + sorted(
    glob.glob(f"{WORK}/extra/*.parquet")
):
    t = pq.read_table(f, columns=["ts", "price", "ask"])
    rows.append(t)
    print(f"  loaded {os.path.basename(f)}: {t.num_rows:,} ticks", flush=True)

ts, bid, ask = [], [], []
for t in rows:
    ts += t.column("ts").to_pylist()
    bid += t.column("price").to_pylist()
    ask += t.column("ask").to_pylist()
order = sorted(range(len(ts)), key=lambda i: ts[i])
seen = set()
ts2, bid2, ask2 = [], [], []
for i in order:
    k = (ts[i], bid[i])
    if k in seen or ask[i] is None:
        continue
    seen.add(k)
    ts2.append(ts[i])
    bid2.append(bid[i])
    ask2.append(ask[i])
print(f"\n{len(ts2):,} unique ticks, {ts2[0]} .. {ts2[-1]}", flush=True)


def build_bars(times, prices):
    """OHLC bars of BAR_SEC seconds from a tick series."""
    buckets = defaultdict(list)
    for t, p in zip(times, prices, strict=True):
        buckets[int(t.timestamp()) // BAR_SEC].append(p)
    keys = sorted(buckets)
    out = []
    for k in keys:
        v = buckets[k]
        out.append(
            {"k": k, "o": v[0], "h": max(v), "l": min(v), "c": v[-1], "n": len(v)}
        )
    return out


def feature_and_label(bars, h):
    """M83's subject: distance_from_prev_low = C_t - L_{t-1}, contamination-free
    label anchored at C_{t+1} (M81 convention)."""
    x, y = [], []
    for i in range(1, len(bars) - h - 1):
        if bars[i]["k"] != bars[i - 1]["k"] + 1:
            continue  # no gap across a bar discontinuity
        if bars[i + h + 1]["k"] != bars[i + 1]["k"] + h:
            continue
        f = bars[i]["c"] - bars[i - 1]["l"]
        c0, c1 = bars[i + 1]["c"], bars[i + 1 + h]["c"]
        if c0 <= 0:
            continue
        x.append(f)
        y.append(math.log(c1 / c0))
    return x, y


def block_ceiling(x, y, block, perms=400):
    rng = SeededRng(seed=SEED)
    blocks = [y[i : i + block] for i in range(0, len(y), block)]
    vals = []
    for _ in range(perms):
        out = []
        for b in rng.shuffled(list(range(len(blocks)))):
            out.extend(blocks[b])
        s = spearman(x, out[: len(y)])
        if s is not None:
            vals.append(abs(s))
    vals.sort()
    return vals[int(0.95 * len(vals))]


mid = [(b + a) / 2 for b, a in zip(bid2, ask2, strict=True)]
spread = [a - b for b, a in zip(bid2, ask2, strict=True)]
sp = sorted(spread)
print(
    f"spread: median {sp[len(sp)//2]:.4f}  p05 {sp[int(.05*len(sp))]:.4f}  "
    f"p95 {sp[int(.95*len(sp))]:.4f}\n"
)

series = {"BID (what Aurum's corpus is)": bid2, "MID (bid+ask)/2": mid, "ASK": ask2}
res = {}
print(
    f"{'series':30} {'h':>3} {'bars':>8} {'n':>8} {'IC':>10} {'ceiling':>9} {'ratio':>7}"
)
for name, px in series.items():
    bars = build_bars(ts2, px)
    for h in HORIZONS:
        x, y = feature_and_label(bars, h)
        if len(x) < 2000:
            print(f"{name:30} {h:>3} {len(bars):>8,} {len(x):>8,}  INSUFFICIENT")
            continue
        ic = spearman(x, y)
        ceil = block_ceiling(x, y, h)
        res[f"{name}|{h}"] = {
            "bars": len(bars),
            "n": len(x),
            "ic": ic,
            "ceiling": ceil,
            "ratio": abs(ic) / ceil if ceil else None,
        }
        print(
            f"{name:30} {h:>3} {len(bars):>8,} {len(x):>8,} {ic:>+10.5f} "
            f"{ceil:>9.5f} {abs(ic)/ceil:>7.2f}"
        )

with open(f"{WORK}/mid_vs_bid.json", "w") as fh:
    json.dump(res, fh, indent=1)
print("\nMID-VS-BID COMPLETE")
