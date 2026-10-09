"""M84 Phase 4 — information density by timescale.

Not edge. Information density: bias-corrected mutual information in bits
between a state's features and its forward outcome, measured at each
timeframe's own h=1/3/6, on contamination-free labels (label_start_offset=1).

MI estimated from equal-count bins is biased upward as n falls, and n falls by
77x from 5m to 4h. The bias is removed empirically rather than analytically:
every MI is reported as MI(real) - mean MI(label-shuffled) at the same n and
the same binning, using seeded shuffles.
"""

import pathlib
import sys

# the M83 scripts hold the shared statistical primitives and the workdir
# resolution; importing them keeps one definition of `spearman` rather than
# a second copy that could silently diverge from the one that produced M83.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "m83"))
import json
import math
import sys
import time
from datetime import UTC, datetime

from lib import SC as _SC

from aurum_core.common.rng import SeededRng
from aurum_core.research_runner.state_sampler import sample_states

SC = _SC
HOLDOUT = datetime(2024, 7, 1, tzinfo=UTC)
FROM = datetime(2021, 1, 1, tzinfo=UTC)
SEED = 79079
SHUFFLES = 5
BINS = 8
FEATS = (
    "distance_from_prev_low",
    "distance_from_prev_high",
    "candle_return",
    "true_range",
    "candle_body",
    "candle_upper_wick",
    "candle_lower_wick",
    "rolling_range",
    "atr",
)
TF_MINUTES = {"5m": 5, "15m": 15, "1h": 60, "4h": 240}


def mi_bits(x, y, bins=BINS):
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


def shuffled_mi(x, y, seed):
    """Empirical MI floor at this n and binning: the estimator's own bias."""
    rng = SeededRng(seed=seed)
    out = []
    for _ in range(SHUFFLES):
        m = mi_bits(x, rng.shuffled(y))
        if m is not None:
            out.append(m)
    return sum(out) / len(out) if out else None


def quarters(a, b):
    cur = a
    while cur < b:
        yq, m = cur.year, cur.month + 3
        while m > 12:
            m -= 12
            yq += 1
        nxt = min(cur.replace(year=yq, month=m), b)
        yield cur, nxt
        cur = nxt


out = {}
for tf, minutes in TF_MINUTES.items():
    t0 = time.time()
    states = []
    for a, b in quarters(FROM, HOLDOUT):
        states.extend(
            sample_states(
                instrument="XAU/USD",
                timeframe=tf,
                start=a,
                end=b,
                holdout_start=HOLDOUT,
                label_start_offset=1,
            )
        )
    print(f"\n### {tf}  n_states={len(states):,}  ({time.time()-t0:.0f}s)", flush=True)
    for h in (1, 3, 6):
        rows = [(s, s.outcomes.get(h)) for s in states]
        rows = [
            (s, o)
            for s, o in rows
            if o is not None and o.forward_return_atr is not None
        ]
        if len(rows) < 200:
            print(f"  h={h}: n={len(rows)} INSUFFICIENT", flush=True)
            continue
        y = [float(o.forward_return_atr) for _, o in rows]
        best = None
        per_feat = {}
        for f in FEATS:
            x = [float(s.features[f]) for s, _ in rows if f in s.features]
            if len(x) != len(y):
                continue
            raw = mi_bits(x, y)
            null = shuffled_mi(x, y, SEED + FEATS.index(f))
            if raw is None or null is None:
                continue
            net = raw - null
            per_feat[f] = {"raw": raw, "null": null, "net": net}
            if best is None or net > best[1]:
                best = (f, net)
        obs_per_day = (24 * 60) / minutes
        rec = {
            "n": len(rows),
            "minutes_per_bar": minutes,
            "horizon_minutes": h * minutes,
            "best_feature": best[0] if best else None,
            "best_net_bits": best[1] if best else None,
            "mean_net_bits": (
                (sum(v["net"] for v in per_feat.values()) / len(per_feat))
                if per_feat
                else None
            ),
            "obs_per_day": obs_per_day,
            "best_net_bits_per_day": (best[1] * obs_per_day) if best else None,
            "per_feature": per_feat,
        }
        out[f"{tf}|h={h}"] = rec
        print(
            f"  h={h} ({h*minutes:>4}min) n={len(rows):>7,} "
            f"best={best[0]:<24} net={best[1]:+.6f} bits/obs  "
            f"mean={rec['mean_net_bits']:+.6f}  "
            f"bits/day={rec['best_net_bits_per_day']:+.4f}",
            flush=True,
        )

with open(f"{SC}/m84_timescale.json", "w") as fh:
    json.dump(out, fh, indent=1)
print("\nTIMESCALE COMPLETE", flush=True)
