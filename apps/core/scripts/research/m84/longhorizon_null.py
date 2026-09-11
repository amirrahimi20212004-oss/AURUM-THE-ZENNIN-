"""M84 Phase 4c — are the long-horizon cells real, or overlap noise?

The horizon sweep shows the friction shortfall falling below 1.0 at multi-day
horizons. Before that can mean anything, the estimator must be calibrated AT
THOSE HORIZONS, where n is small and forward windows overlap almost completely.

M77 once asserted an n/h effective-sample correction and RETRACTED it: for a
correlation, what matters is the joint dependence of X and Y, established
empirically by block permutation, not by an analytic n/h guess. That method is
used here rather than repeating the retracted shortcut.

Y is permuted in contiguous blocks of length L >= h, which preserves the
overlap structure within a block and destroys the X-Y pairing across blocks.
The ceiling is the 95th percentile of |IC| over permutations.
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

from aurum_core.common.rng import SeededRng
from aurum_core.research_runner.state_sampler import sample_states

SC = _SC
HOLDOUT = datetime(2024, 7, 1, tzinfo=UTC)
FROM = datetime(2021, 1, 1, tzinfo=UTC)
SEED = 79079
PERMS = 400
FEAT = "distance_from_prev_low"
# every cell the sweep reported at shortfall < 1.0, plus the sign-flip control
CELLS = [
    ("15m", 72),
    ("1h", 24),
    ("1h", 72),
    ("4h", 6),
    ("4h", 12),
    ("4h", 24),
    ("4h", 72),
    ("5m", 72),
]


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


def block_permute(y, block, rng):
    blocks = [y[i : i + block] for i in range(0, len(y), block)]
    order = rng.shuffled(list(range(len(blocks))))
    out = []
    for i in order:
        out.extend(blocks[i])
    return out[: len(y)]


def lag_autocorr(v, lag):
    if len(v) <= lag + 3:
        return None
    a, b = v[:-lag], v[lag:]
    return spearman(a, b)


cache = {}
out = {}
for tf, h in CELLS:
    if tf not in cache:
        st = []
        for a, b in quarters(FROM, HOLDOUT):
            st.extend(
                sample_states(
                    instrument="XAU/USD",
                    timeframe=tf,
                    start=a,
                    end=b,
                    holdout_start=HOLDOUT,
                    label_start_offset=1,
                )
            )
        cache[tf] = st
    states = cache[tf]
    rows = [(s, s.outcomes.get(h)) for s in states]
    rows = [
        (s, o)
        for s, o in rows
        if o is not None and o.forward_return_atr is not None and FEAT in s.features
    ]
    if len(rows) < 300:
        continue
    x = [float(s.features[FEAT]) for s, _ in rows]
    y = [float(o.forward_return_atr) for _, o in rows]
    ic = spearman(x, y)
    # how autocorrelated is the FEATURE at this timeframe? (the M77 question)
    ax = lag_autocorr(x, max(1, h))
    t0 = time.time()
    ceilings = {}
    for block in (h, 2 * h, 4 * h):
        if block >= len(y) // 4:
            continue
        rng = SeededRng(seed=SEED + block)
        vals = sorted(
            abs(spearman(x, block_permute(y, block, rng))) for _ in range(PERMS)
        )
        ceilings[block] = vals[int(0.95 * len(vals))]
    worst = max(ceilings.values()) if ceilings else None
    ratio = (abs(ic) / worst) if worst else None
    out[f"{tf}|h={h}"] = {
        "n": len(rows),
        "ic": ic,
        "feature_autocorr_lag_h": ax,
        "ceilings": ceilings,
        "worst_ceiling": worst,
        "ratio": ratio,
    }
    cs = "  ".join(f"L={b}:{c:.5f}" for b, c in sorted(ceilings.items()))
    print(
        f"{tf:>4} h={h:<3} n={len(rows):>7,} IC={ic:+.5f}  rho_X(lag {h})="
        f"{(f'{ax:+.3f}' if ax is not None else ' n/a '):>7}  {cs}  "
        f"|IC|/ceiling={ratio:.2f}x  ({time.time()-t0:.0f}s)",
        flush=True,
    )

with open(f"{SC}/m84_longnull.json", "w") as fh:
    json.dump(out, fh, indent=1)
print("\nLONG-HORIZON NULL COMPLETE", flush=True)
