"""Phase 1 — COT positioning study, per the pre-registration.

Holdout (2024-01-01 onward) is NOT read by this script.
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "m83"))

import json
import math
import os
import sys

from lib import spearman

from aurum_core.common.rng import SeededRng

SC = os.environ["WORK"]
WIN = 156  # trailing weeks for the COT index — fixed in pre-registration
HORIZONS = (1, 2, 4, 13)
SEED = 79079
PERMS = 2000
BLOCK = 13
DISCOVERY = ("2015-01-01", "2019-12-31")
VALIDATION = ("2020-01-01", "2023-12-31")

with open(f"{SC}/cot_data.json") as fh:
    D = json.load(fh)


def build(sym):
    d = D[sym]
    candles = [
        (c["ts"][:10], float(c["close"]), float(c["high"]), float(c["low"]))
        for c in d["candles"]
    ]
    closes = {t: c for t, c, _, _ in candles}
    order = [t for t, *_ in candles]
    # trailing realised vol: sd of the last 13 weekly log returns
    rets, vol = {}, {}
    for i in range(1, len(order)):
        p0, p1 = closes[order[i - 1]], closes[order[i]]
        rets[order[i]] = math.log(p1 / p0) if p0 > 0 and p1 > 0 else 0.0
    for i in range(len(order)):
        w = [
            rets.get(order[j], 0.0)
            for j in range(max(0, i - 13), i)
            if order[j] in rets
        ]
        vol[order[i]] = (sum(x * x for x in w) / len(w)) ** 0.5 if len(w) >= 5 else None

    rows = []
    cot = d["cot"]
    for i, r in enumerate(cot):
        if i < WIN:
            continue
        hist = [c["noncomm_long"] - c["noncomm_short"] for c in cot[i - WIN : i]]
        net = r["noncomm_long"] - r["noncomm_short"]
        idx = sum(1 for x in hist if x < net) / len(hist)  # trailing percentile
        rel = r.get("release_date") or r["date"]  # LOOK-AHEAD CONTROL
        fwd = [t for t in order if t >= rel]
        if not fwd:
            continue
        t0 = fwd[0]
        i0 = order.index(t0)
        lab = {}
        for h in HORIZONS:
            if i0 + h < len(order):
                p0, p1 = closes[order[i0]], closes[order[i0 + h]]
                if p0 > 0 and p1 > 0:
                    lab[h] = math.log(p1 / p0)
        if not lab:
            continue
        rows.append(
            {
                "release": rel,
                "snapshot": r["date"],
                "cot_index": idx,
                "vol": vol.get(t0),
                "labels": lab,
            }
        )
    return rows


def in_window(rows, w):
    return [r for r in rows if w[0] <= r["release"] <= w[1]]


def block_ceiling(x, y, block, perms=PERMS):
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


def boot_ci(x, y, reps=2000):
    rng = SeededRng(seed=SEED + 1)
    n = len(x)
    out = []
    idx = list(range(n))
    for _ in range(reps):
        s = rng.choices_with_replacement(idx, n)
        v = spearman([x[i] for i in s], [y[i] for i in s])
        if v is not None:
            out.append(v)
    out.sort()
    return out[int(0.025 * len(out))], out[int(0.975 * len(out))]


PAIRS = [
    ("GC", "XAU/USD"),
    ("SI", "XAG/USD"),
    ("CL", "WTICO/USD"),
    ("E6", "EUR/USD"),
    ("B6", "GBP/USD"),
    ("ES", "SPX500/USD"),
]
res = {}
print(
    f"{'sym':4} {'h':>3} {'n_disc':>7} {'IC_disc':>9} {'ceiling':>9} {'ratio':>7} "
    f"{'boot95':>20} {'n_val':>6} {'IC_val':>9} {'sign':>6}"
)
for sym, px in PAIRS:
    rows = build(sym)
    res[sym] = {"price_symbol": px, "n_total": len(rows), "cells": {}}
    disc, val = in_window(rows, DISCOVERY), in_window(rows, VALIDATION)
    for h in HORIZONS:
        dx = [r["cot_index"] for r in disc if h in r["labels"]]
        dy = [r["labels"][h] for r in disc if h in r["labels"]]
        vx = [r["cot_index"] for r in val if h in r["labels"]]
        vy = [r["labels"][h] for r in val if h in r["labels"]]
        if len(dx) < 60 or len(vx) < 40:
            continue
        ic_d = spearman(dx, dy)
        ic_v = spearman(vx, vy)
        ceil = block_ceiling(dx, dy, BLOCK)
        lo, hi = boot_ci(dx, dy)
        same = (ic_d > 0) == (ic_v > 0)
        res[sym]["cells"][h] = {
            "n_disc": len(dx),
            "ic_disc": ic_d,
            "ceiling": ceil,
            "ratio": abs(ic_d) / ceil if ceil else None,
            "boot_lo": lo,
            "boot_hi": hi,
            "n_val": len(vx),
            "ic_val": ic_v,
            "sign_preserved": same,
        }
        print(
            f"{sym:4} {h:>3} {len(dx):>7} {ic_d:>+9.4f} {ceil:>9.4f} "
            f"{abs(ic_d)/ceil:>7.2f} [{lo:>+7.4f},{hi:>+7.4f}] {len(vx):>6} "
            f"{ic_v:>+9.4f} {'SAME' if same else 'FLIP':>6}"
        )

with open(f"{SC}/cot_results.json", "w") as fh:
    json.dump(res, fh, indent=1)
print("\nCOT STUDY COMPLETE (holdout not read)")
