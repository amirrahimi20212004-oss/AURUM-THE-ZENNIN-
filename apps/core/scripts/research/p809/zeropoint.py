"""P809 zero-point calibration — each configuration's own bias.

Optional stopping says a driftless price gives the same expectancy at
every stop width, so the driftless wide-versus-narrow gap must be
exactly zero for every configuration. It is a theorem, it holds on this
exact problem set rather than on a grid of round numbers, and whatever
a configuration returns instead of zero is its own bias.

Reporting that bias next to each configuration's answer is the
difference between "this reproduces 93% of the gap" and "this
reproduces 93% of the gap, and here is how much of that its own
arithmetic could be inventing."
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import reconcile as rc
import simulator as sm
from state import loaded

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p809"
SEED = 20260929
PATHS = 300


def main() -> int:
    pop = loaded()
    shape = rc.drift_shape(pop)
    profile = rc.volatility_profile(pop)
    pool = rc.increment_pool(pop)
    configs = [
        ("P808 baseline", sm.Config()),
        ("measured drift ramp", sm.Config(drift_shape=shape)),
        ("ramp + vol shape", sm.Config(drift_shape=shape, profile=profile)),
        (
            "ramp + vol + empirical",
            sm.Config(
                drift_shape=shape, profile=profile, increments="empirical", pool=pool
            ),
        ),
        ("target wins ties", sm.Config(order="target_first")),
    ]
    rows = []
    for name, cfg in configs:
        t0 = time.time()
        zero = rc.simulate(pop, cfg, drift=0.0, paths_each=PATHS, seed=SEED)
        rows.append(
            {
                "name": name,
                "driftless_gap": round(zero["gap"], 6),
                "driftless_wide_r": round(zero["wide"]["mean_r"], 6),
                "driftless_narrow_r": round(zero["narrow"]["mean_r"], 6),
                "driftless_gap_target_bucket": round(zero["gap_target"], 6),
                "theory": 0.0,
                "seconds": round(time.time() - t0, 1),
            }
        )
        print(
            f'{name:24s} driftless gap {rows[-1]["driftless_gap"]:+.4f}  '
            f'(theory 0)  wide {rows[-1]["driftless_wide_r"]:+.4f}  '
            f'narrow {rows[-1]["driftless_narrow_r"]:+.4f}  {rows[-1]["seconds"]:.1f}s',
            flush=True,
        )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "zeropoint.json").write_text(json.dumps({"rows": rows}, indent=2))
    print("written", OUT / "zeropoint.json", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
