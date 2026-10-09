"""M84 Phase 4b — the friction barrier as a function of wall-clock horizon.

M76-M83 never measured beyond a 6-hour forward window (5m x h=72). The Phase 5
arithmetic shows the IC required to break even FALLS with horizon (0.176 at 5
minutes, 0.017 at 6 hours) because sd(forward return) grows while friction stays
fixed in price units. Whether the observed IC falls faster is the whole
timescale question, and it is unmeasured past 6 hours.

This is not new discovery: same instrument, same feature, same estimator,
extended to horizons the programme never looked at.
"""

import pathlib
import sys

# the M83 scripts hold the shared statistical primitives and the workdir
# resolution; importing them keeps one definition of `spearman` rather than
# a second copy that could silently diverge from the one that produced M83.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "m83"))
import json
import sys
import time
from datetime import UTC, datetime

from lib import SC as _SC
from lib import spearman

from aurum_core.research_runner.state_sampler import HORIZONS, sample_states

SC = _SC
HOLDOUT = datetime(2024, 7, 1, tzinfo=UTC)
FROM = datetime(2021, 1, 1, tzinfo=UTC)
FRICTION = 0.25
E_Z = 1.7549
TF_MIN = {"5m": 5, "15m": 15, "1h": 60, "4h": 240}
FEAT = "distance_from_prev_low"


def med(v):
    s = sorted(v)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def sd(v):
    if len(v) < 2:
        return 0.0
    m = sum(v) / len(v)
    return (sum((x - m) ** 2 for x in v) / (len(v) - 1)) ** 0.5


def quarters(a, b):
    cur = a
    while cur < b:
        y, m = cur.year, cur.month + 3
        while m > 12:
            m -= 12
            y += 1
        nxt = min(cur.replace(year=y, month=m), b)
        yield cur, nxt
        cur = nxt


out = {}
print(
    f"{'tf':>4} {'h':>3} {'minutes':>8} {'days':>6} {'n':>8} {'ATRmed':>9} "
    f"{'sd(y)':>8} {'obs IC':>9} {'req IC':>9} {'shortfall':>10}",
    flush=True,
)
for tf, minutes in TF_MIN.items():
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
    atr_med = med([float(s.features["atr"]) for s in states if "atr" in s.features])
    for h in HORIZONS:
        rows = [(s, s.outcomes.get(h)) for s in states]
        rows = [
            (s, o)
            for s, o in rows
            if o is not None and o.forward_return_atr is not None and FEAT in s.features
        ]
        if len(rows) < 300:
            print(
                f"{tf:>4} {h:>3} {h*minutes:>8} {h*minutes/1440:>6.2f} "
                f"{len(rows):>8,}  INSUFFICIENT",
                flush=True,
            )
            continue
        x = [float(s.features[FEAT]) for s, _ in rows]
        y = [float(o.forward_return_atr) for _, o in rows]
        ic = spearman(x, y)
        sdy = sd(y)
        req = FRICTION / (sdy * E_Z * atr_med)
        out[f"{tf}|h={h}"] = {
            "tf": tf,
            "h": h,
            "minutes": h * minutes,
            "n": len(rows),
            "atr_median": atr_med,
            "sd_y": sdy,
            "observed_ic": ic,
            "required_ic": req,
            "shortfall_x": (req / abs(ic)) if ic else None,
        }
        print(
            f"{tf:>4} {h:>3} {h*minutes:>8} {h*minutes/1440:>6.2f} {len(rows):>8,} "
            f"{atr_med:>9.4f} {sdy:>8.4f} {ic:>+9.5f} {req:>9.5f} "
            f"{req/abs(ic):>9.1f}x",
            flush=True,
        )
    print(f"  ({tf} sampled in {time.time()-t0:.0f}s)", flush=True)

with open(f"{SC}/m84_horizon.json", "w") as fh:
    json.dump(out, fh, indent=1)
print("\nHORIZON SWEEP COMPLETE", flush=True)
