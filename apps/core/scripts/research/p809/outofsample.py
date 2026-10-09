"""P809 out-of-sample check — is the drift ramp a measurement or a fit?

The correction that closes the residual is the drift's shape, read off
the same 4,000 sessions whose gap is being explained. A seventy-seven
element vector read from the data it then explains is exactly the shape
of an overfit, so it has to be tested out of sample.

The sample is split in half by date. Each half's drift level and shape
are measured on that half alone and then used to simulate the other
half, which contributes nothing to either number. A one-parameter
version - all the drift in the first hour at the measured share, flat
after - is run alongside, because if that recovers most of the gain
then the seventy-seven elements were never doing the work.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import reconcile as rc
import simulator as sm
from state import BARS, Population, loaded, mean

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p809"
SEED = 20260929
PATHS = 300


def subpop(pop: Population, rows) -> Population:
    return Population(
        rows=rows,
        by_day=pop.by_day,
        drift_to_close=mean(r.path[-1] for r in rows),
    )


def blunt_shape(share_first_hour: float, bars: int = BARS, cut: int = 12):
    """All the front-loading, none of the detail: two flat segments."""
    head = share_first_hour / cut
    tail = (1.0 - share_first_hour) / (bars - cut)
    return tuple([head] * cut + [tail] * (bars - cut))


def main() -> int:
    pop = loaded()
    rows = sorted(pop.rows, key=lambda r: r.day)
    half = len(rows) // 2
    halves = {"early": subpop(pop, rows[:half]), "late": subpop(pop, rows[half:])}
    out: dict[str, object] = {}
    for trained_on, applied_to in (("early", "late"), ("late", "early")):
        src, dst = halves[trained_on], halves[applied_to]
        shape = rc.drift_shape(src)
        level = src.drift_to_close
        blunt = blunt_shape(sum(shape[:12]))
        observed = mean(r.wide.gross_r - r.narrow.gross_r for r in dst.rows)
        block: dict[str, object] = {
            "trained_on": trained_on,
            "applied_to": applied_to,
            "sessions_trained": len(src.rows),
            "sessions_applied": len(dst.rows),
            "drift_level_bps_from_the_other_half": round(level * 1e4, 4),
            "share_first_hour_from_the_other_half": round(sum(shape[:12]), 4),
            "observed_gap": round(observed, 6),
        }
        for name, cfg in (
            ("flat drift", sm.Config()),
            ("measured ramp", sm.Config(drift_shape=shape)),
            ("front-loaded, two segments", sm.Config(drift_shape=blunt)),
        ):
            t0 = time.time()
            r = rc.simulate(dst, cfg, drift=level, paths_each=PATHS, seed=SEED)
            block[name] = {
                "gap": round(r["gap"], 6),
                "share_of_observed": round(r["gap"] / observed, 4) if observed else None,
                "seconds": round(time.time() - t0, 1),
            }
            print(
                f'{trained_on:>5s} -> {applied_to:<5s} {name:28s} '
                f'sim {r["gap"]:+.4f}  obs {observed:+.4f}  '
                f'share {block[name]["share_of_observed"]}',
                flush=True,
            )
        out[f"{trained_on}_to_{applied_to}"] = block
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "outofsample.json").write_text(json.dumps(out, indent=2))
    print("written", OUT / "outofsample.json", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
