"""M92 Part 4 -- horizon expansion and the decay-rate question.

The M92 brief asks the question this script exists to answer:

    Does the required significance ceiling decay faster than the observed
    predictive decay?

M84 measured signal-to-noise flat at ~1.97x its block-permutation ceiling from
5 to 60 minutes, collapsing to 1.05x at six hours (h=72). M92 extends the same
measurement to h=144, 288 and 720 (12, 24 and 60 hours on 5m candles).

Two decay rates are reported and compared:

    observed(h)  = |IC| of the feature against the h-bar forward move
    ceiling(h)   = 95th percentile of |IC| under block permutation, block = h

Both are fitted as power laws in h. If the ceiling falls faster than the
effect, long horizons become reachable; if not, they do not.

Labels use the M81 contamination-free convention: the outcome is anchored at
C_{t+1}, which no feature computed at t touches (label_start_offset=1). Raw
price moves are used, not ATR-normalised ones, because M86 established that
dividing by ATR at the state couples the label scale to any volatility-
correlated feature. The ATR-normalised reading is reported alongside for
comparability with M76-M84, never as the headline.
"""

from __future__ import annotations

import json
import math
import random
import sys
from array import array
from collections import defaultdict
from datetime import datetime
from pathlib import Path

CORPUS = Path(sys.argv[1])
OUT = Path(sys.argv[2])
MODE = sys.argv[3] if len(sys.argv) > 3 else "strict"

# Two ways to define "h bars forward", and they answer different questions.
#
#   strict    the h-bar window must be gap-free: ts[i+h] - ts[i] == h * 300s.
#             This is the right definition for anything assuming uniform
#             sampling. It makes h >= 288 UNMEASURABLE on 5m gold candles,
#             because 288 bars is 24 hours and the instrument has a ~65-minute
#             daily break, so no 24-hour window is gap-free.
#
#   calendar  h bars forward in corpus order regardless of session breaks. This
#             is what a position actually experiences — you hold through the
#             break — but it mixes windows of different elapsed time, so the
#             elapsed-time distribution is reported alongside.
if MODE not in ("strict", "calendar"):
    raise SystemExit(f"mode must be strict or calendar; got {MODE!r}")

HORIZONS = (1, 3, 6, 12, 24, 72, 144, 288, 720)
BAR_SECONDS = 300
N_PERM = 100
SEED = 20260912

FEATURES = (
    "distance_from_prev_low",
    "distance_from_prev_high",
    "candle_return",
    "atr",
    "true_range",
    "rolling_range",
)


def ranks(vals: list[float]) -> list[float]:
    n = len(vals)
    order = sorted(range(n), key=lambda i: vals[i])
    r = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and vals[order[j + 1]] == vals[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            r[order[k]] = avg
        i = j + 1
    return r


def pearson(x: list[float], y: list[float]) -> float:
    n = len(x)
    if n < 3:
        return float("nan")
    mx = sum(x) / n
    my = sum(y) / n
    num = sxx = syy = 0.0
    for i in range(n):
        dx = x[i] - mx
        dy = y[i] - my
        num += dx * dy
        sxx += dx * dx
        syy += dy * dy
    return num / math.sqrt(sxx * syy) if sxx > 0 and syy > 0 else float("nan")


def mutual_information(x: list[float], y: list[float], bins: int = 10) -> float:
    """MI in bits between equal-count bins of x and y."""
    n = len(x)
    if n < bins * bins:
        return float("nan")
    xr = ranks(x)
    yr = ranks(y)
    xb = [min(bins - 1, int((v - 1) * bins / n)) for v in xr]
    yb = [min(bins - 1, int((v - 1) * bins / n)) for v in yr]
    joint: dict[tuple[int, int], int] = defaultdict(int)
    px: dict[int, int] = defaultdict(int)
    py: dict[int, int] = defaultdict(int)
    for a, b in zip(xb, yb, strict=True):
        joint[(a, b)] += 1
        px[a] += 1
        py[b] += 1
    mi = 0.0
    for (a, b), c in joint.items():
        pxy = c / n
        mi += pxy * math.log2(pxy / ((px[a] / n) * (py[b] / n)))
    return mi


def block_ceiling(fr: list[float], lr: list[float], block: int, rnd) -> float:
    """95th percentile of |IC| when the label is block-permuted.

    Both inputs are already rank vectors, so Spearman is Pearson on them and a
    permutation of the label ranks is exactly a permutation of the label.
    """
    n = len(lr)
    blocks = [lr[i : i + block] for i in range(0, n, block)]
    out = []
    for _ in range(N_PERM):
        rnd.shuffle(blocks)
        perm: list[float] = []
        for b in blocks:
            perm.extend(b)
        out.append(abs(pearson(fr, perm[:n])))
    out.sort()
    return out[int(0.95 * len(out))]


def fit_power_law(hs: list[int], ys: list[float]) -> dict[str, float]:
    """Least squares on log y = a + b log h. b is the decay exponent."""
    pts = [(math.log(h), math.log(y)) for h, y in zip(hs, ys, strict=True) if y > 0]
    if len(pts) < 3:
        return {"exponent": float("nan"), "r2": float("nan"), "n": len(pts)}
    mx = sum(p[0] for p in pts) / len(pts)
    my = sum(p[1] for p in pts) / len(pts)
    sxy = sum((p[0] - mx) * (p[1] - my) for p in pts)
    sxx = sum((p[0] - mx) ** 2 for p in pts)
    b = sxy / sxx if sxx else float("nan")
    a = my - b * mx
    ss_res = sum((p[1] - (a + b * p[0])) ** 2 for p in pts)
    ss_tot = sum((p[1] - my) ** 2 for p in pts)
    return {
        "exponent": b,
        "intercept": a,
        "r2": 1 - ss_res / ss_tot if ss_tot else float("nan"),
        "n": len(pts),
    }


def main() -> None:
    print("loading corpus...", flush=True)
    with CORPUS.open() as fh:
        doc = json.load(fh)
    rows = doc["rows"]
    n_rows = len(rows)

    ts = array("q")
    close = array("d")
    atr = array("d")
    feats: dict[str, array] = {f: array("d") for f in FEATURES}
    for r in rows:
        ts.append(int(datetime.fromisoformat(r["t"]).timestamp()))
        f = r["f"]
        close.append(float(f["close_price"]))
        atr.append(float(f.get("atr") or 0.0))
        for name in FEATURES:
            feats[name].append(float(f.get(name) or 0.0))
    del doc, rows
    print(f"  {n_rows:,} states loaded", flush=True)

    result: dict[str, object] = {
        "mode": MODE,
        "n_states": n_rows,
        "horizons": list(HORIZONS),
        "bar_seconds": BAR_SECONDS,
        "label_convention": "M81 contamination-free: outcome anchored at C_{t+1}",
        "n_permutations": N_PERM,
        "by_horizon": {},
    }

    rnd = random.Random(SEED)
    for h in HORIZONS:
        # M81 anchor: outcome measured from C_{t+1} to C_{t+1+h}.
        idx: list[int] = []
        move: list[float] = []
        move_atr: list[float] = []
        elapsed: list[int] = []
        need = h * BAR_SECONDS
        for i in range(n_rows - h - 1):
            a = i + 1
            b = a + h
            gap = ts[b] - ts[a]
            if MODE == "strict" and gap != need:
                continue  # a gap sits inside the window
            idx.append(i)
            elapsed.append(gap)
            m = close[b] - close[a]
            move.append(m)
            move_atr.append(m / atr[i] if atr[i] > 0 else 0.0)
        n = len(idx)
        if n < 5000:
            result["by_horizon"][h] = {"n": n, "note": "insufficient contiguous states"}
            print(f"h={h:>4}: n={n:,} -- insufficient", flush=True)
            continue

        lr = ranks(move)
        lr_atr = ranks(move_atr)
        per_feature = {}
        for name in FEATURES:
            fv = [feats[name][i] for i in idx]
            fr = ranks(fv)
            ic_raw = pearson(fr, lr)
            ic_atr = pearson(fr, lr_atr)
            ceil = block_ceiling(fr, lr, h, rnd)
            per_feature[name] = {
                "n": n,
                "ic_raw": ic_raw,
                "ic_atr_normalised": ic_atr,
                "abs_ic_raw": abs(ic_raw),
                "block_ceiling_95": ceil,
                "ratio_to_ceiling": abs(ic_raw) / ceil if ceil > 0 else None,
                "mutual_information_bits": mutual_information(fv, move),
                "size_matched_null": 2.888 / math.sqrt(n),
            }
        el = sorted(elapsed)
        result["by_horizon"][h] = {
            "n": n,
            "elapsed_seconds": {
                "nominal": need,
                "median": el[len(el) // 2],
                "p90": el[int(0.90 * len(el))],
                "max": el[-1],
                "fraction_exactly_nominal": sum(1 for x in elapsed if x == need) / n,
            },
            "features": per_feature,
        }
        s = per_feature["distance_from_prev_low"]
        print(
            f"h={h:>4}: n={n:>7,}  IC={s['ic_raw']:+.5f}  "
            f"ceil={s['block_ceiling_95']:.5f}  ratio={s['ratio_to_ceiling']:.3f}  "
            f"MI={s['mutual_information_bits']:.5f}",
            flush=True,
        )

    # ---- decay rates ------------------------------------------------------
    decay = {}
    for name in FEATURES:
        hs, obs, ceils, ratios = [], [], [], []
        for h in HORIZONS:
            e = result["by_horizon"].get(h)
            if not e or "features" not in e:
                continue
            v = e["features"][name]
            hs.append(h)
            obs.append(v["abs_ic_raw"])
            ceils.append(v["block_ceiling_95"])
            ratios.append(v["ratio_to_ceiling"])
        decay[name] = {
            "horizons": hs,
            "observed_abs_ic": obs,
            "ceiling": ceils,
            "ratio": ratios,
            "observed_decay": fit_power_law(hs, obs),
            "required_decay": fit_power_law(hs, ceils),
        }
        od = decay[name]["observed_decay"]["exponent"]
        rd = decay[name]["required_decay"]["exponent"]
        decay[name]["ceiling_falls_faster_than_effect"] = (
            bool(rd < od) if not (math.isnan(od) or math.isnan(rd)) else None
        )
    result["decay"] = decay

    OUT.write_text(json.dumps(result, indent=1, default=float))
    print(f"\nwrote {OUT}")
    print(
        f"\n{'feature':>26} {'observed exp':>13} {'ceiling exp':>12} "
        f"{'ceiling faster?':>16}"
    )
    for name in FEATURES:
        d = decay[name]
        print(
            f"{name:>26} {d['observed_decay']['exponent']:>13.4f} "
            f"{d['required_decay']['exponent']:>12.4f} "
            f"{d['ceiling_falls_faster_than_effect']!s:>16}"
        )


if __name__ == "__main__":
    main()
