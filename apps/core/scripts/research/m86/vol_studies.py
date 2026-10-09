"""M86 Tier 0 — volume-based participant studies V-1, V-2, V-3.

PRE-REGISTERED in docs/evidence/m85-reset/03-first-measurements.md (commit
b393fcf), before any volume result was seen:

  V-1  "if the effect is microstructural, |IC| falls monotonically with volume.
        If it is a market property, |IC| is flat across volume deciles."
  V-2  "if the hump is two populations, one partition is monotone."
  V-3  report IC and mutual information separately; never let MI stand in for
        tradeability.

TWO DESIGN CONSTRAINTS forced by the semantics probe, both recorded before
these results were produced:

1. XAU/USD volume is severely NON-STATIONARY (monthly medians 87 -> 1,251 ->
   172 -> 686 against 1.26x price drift). Ranking volume globally would make
   "high volume" mean "2024" and re-run EDC-01's `close_price` Simpson's
   paradox. Volume is therefore converted to a TRAILING-WINDOW PERCENTILE
   (20 sessions, no look-ahead) before any partition is taken.

2. Volume correlates with range (spearman +0.684), and `distance_from_prev_low`
   scales with range. Conditioning on volume therefore partly conditions on
   volatility -- the exact confound that dissolved H-M76-1. An ATR percentile
   built the same way is carried as a CONTROL throughout.
"""

import json
import math
import os
import pathlib
import sys

import psycopg

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "m83"))
from lib import spearman

SC = os.environ.get("AURUM_M86_WORKDIR", "/tmp/m86")
CORPUS = os.environ.get("AURUM_M83_WORKDIR", SC)
DSN = os.environ.get("AURUM_DSN", "postgresql://postgres:postgres@localhost:5432/aurum")
WINDOW = 5760  # 20 sessions of 5m bars — the trailing percentile window
FEAT = "distance_from_prev_low"
HS = ("3", "12")


def trailing_pct(values, window=WINDOW):
    """Percentile of each value within the preceding `window` values.

    Strictly trailing: index i is ranked against [i-window, i-1]. No
    look-ahead, and no dependence on anything after i.
    """
    out = [None] * len(values)
    from collections import deque

    buf: deque = deque()
    for i, v in enumerate(values):
        if len(buf) >= 200:
            below = sum(1 for x in buf if x < v)
            out[i] = below / len(buf)
        buf.append(v)
        if len(buf) > window:
            buf.popleft()
    return out


def mi_bits(x, y, bins=8):
    n = len(x)
    if n < bins * 20:
        return None

    def binned(v):
        order = sorted(range(n), key=lambda i: v[i])
        lab = [0] * n
        for pos, i in enumerate(order):
            lab[i] = min(bins - 1, pos * bins // n)
        return lab

    bx, by = binned(x), binned(y)
    joint, px, py = {}, {}, {}
    for a, b in zip(bx, by, strict=True):
        joint[(a, b)] = joint.get((a, b), 0) + 1
        px[a] = px.get(a, 0) + 1
        py[b] = py.get(b, 0) + 1
    mi = 0.0
    for (a, b), c in joint.items():
        pxy = c / n
        mi += pxy * math.log2(pxy / ((px[a] / n) * (py[b] / n)))
    return mi


print("loading corpus...", flush=True)
with open(f"{CORPUS}/m81_corpus.json") as fh:
    rows = json.load(fh)["rows"]
print(f"  {len(rows):,} states", flush=True)

print("joining volume on close_time...", flush=True)
with psycopg.connect(DSN) as conn:
    vol = {
        ct.isoformat(): v
        for ct, v in conn.execute(
            "SELECT close_time, volume FROM marketdata.candles "
            "WHERE instrument='XAU/USD' AND timeframe='5m' AND volume IS NOT NULL"
        ).fetchall()
    }
matched = sum(1 for r in rows if r["t"] in vol)
print(
    f"  {matched:,} of {len(rows):,} states matched ({100*matched/len(rows):.2f}%)",
    flush=True,
)

S = [r for r in rows if r["t"] in vol]
raw_vol = [float(vol[r["t"]]) for r in S]
atr = [float(r["f"]["atr"]) for r in S]
vpct = trailing_pct(raw_vol)
apct = trailing_pct(atr)
X = [float(r["f"][FEAT]) for r in S]
Y = {h: [float(r["y"][h]) if h in r["y"] else None for r in S] for h in HS}

out = {"n_states": len(S), "matched_pct": 100 * matched / len(rows), "window": WINDOW}

# ---- V-1: does |IC| fall with participation? --------------------------------
print("\n=== V-1 — IC of distance_from_prev_low by TRAILING volume percentile ===")
print("    (ATR percentile carried as the volatility control)")
for label, pct in (("volume", vpct), ("ATR-control", apct)):
    print(f"\n  -- partitioned by {label} percentile --")
    rec = {}
    for h in HS:
        cells = []
        for d in range(5):
            lo_, hi_ = d / 5, (d + 1) / 5
            idx = [
                i
                for i in range(len(S))
                if pct[i] is not None and lo_ <= pct[i] < hi_ and Y[h][i] is not None
            ]
            ic = (
                spearman([X[i] for i in idx], [Y[h][i] for i in idx])
                if len(idx) > 500
                else None
            )
            cells.append({"quintile": d + 1, "n": len(idx), "ic": ic})
            print(
                f"    h={h:>2} Q{d+1} n={len(idx):>7,} "
                f"IC={(f'{ic:+.5f}') if ic is not None else '   n/a  '}"
            )
        rec[h] = cells
        ics = [c["ic"] for c in cells if c["ic"] is not None]
        if len(ics) == 5:
            mono = sum(1 for k in range(4) if abs(ics[k + 1]) < abs(ics[k]))
            print(
                f"    h={h:>2} |IC| falls in {mono}/4 steps  "
                f"(Q1 {abs(ics[0]):.5f} -> Q5 {abs(ics[4]):.5f}, "
                f"ratio {abs(ics[4])/abs(ics[0]):.2f}x)"
            )
            rec[f"{h}_monotone_steps"] = mono
            rec[f"{h}_q5_over_q1"] = abs(ics[4]) / abs(ics[0])
    out[f"v1_{label}"] = rec

# ---- V-2: does the hump decompose by participation? -------------------------
print("\n=== V-2 — decile profile of the feature, low vs high volume ===")
v2 = {}
for name, sel in (
    ("low_volume", lambda p: p is not None and p < 0.33),
    ("high_volume", lambda p: p is not None and p >= 0.67),
):
    for h in HS:
        idx = [i for i in range(len(S)) if sel(vpct[i]) and Y[h][i] is not None]
        if len(idx) < 5000:
            continue
        xs = sorted(idx, key=lambda i: X[i])
        k = len(xs) // 10
        prof = [
            sum(Y[h][i] for i in xs[d * k : (d + 1) * k if d < 9 else len(xs)])
            / len(xs[d * k : (d + 1) * k if d < 9 else len(xs)])
            for d in range(10)
        ]
        desc = sum(1 for d in range(9) if prof[d + 1] < prof[d])
        v2[f"{name}|{h}"] = {"n": len(idx), "profile": prof, "descending_steps": desc}
        print(
            f"  {name:12} h={h:>2} n={len(idx):>7,} "
            + " ".join(f"{v:+.4f}" for v in prof)
            + f"  desc={desc}/9"
        )
out["v2"] = v2

# ---- V-3: volume as an observable in its own right --------------------------
print("\n=== V-3 — volume's own IC and mutual information ===")
v3 = {}
for name, series in (("volume_pct", vpct), ("atr_pct", apct)):
    for h in HS:
        idx = [
            i for i in range(len(S)) if series[i] is not None and Y[h][i] is not None
        ]
        xs = [series[i] for i in idx]
        ys = [Y[h][i] for i in idx]
        ic = spearman(xs, ys)
        mi = mi_bits(xs, ys)
        absys = [abs(v) for v in ys]
        ic_abs = spearman(xs, absys)
        v3[f"{name}|{h}"] = {
            "n": len(idx),
            "ic": ic,
            "mi_bits": mi,
            "ic_vs_abs": ic_abs,
        }
        print(
            f"  {name:11} h={h:>2} n={len(idx):>7,} IC={ic:+.5f}  "
            f"MI={mi:.6f} bits  IC(vs |return|)={ic_abs:+.5f}"
        )
out["v3"] = v3

os.makedirs(SC, exist_ok=True)
with open(f"{SC}/vol_studies.json", "w") as fh:
    json.dump(out, fh, indent=1)
print("\nVOLUME STUDIES COMPLETE")
