"""P809 adversarial review — break the residual, or fail to.

Everything here attacks the same quantity: the per-session difference
between what the tape paid and what the simulation says it should have
paid. If that difference is a real effect it should survive era splits,
resampling, trimming and window shifts. If it is noise, it should not.
"""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import reconcile as rc
import simulator as sm
from paired import per_session
from state import loaded, mean, stdev, two_sided_p

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p809"
SEED = 20260929


def block(v: list[float], seed: int = SEED) -> dict[str, object]:
    n = len(v)
    if n < 2:
        return {"n": n}
    m = mean(v)
    se = stdev(v) / math.sqrt(n)
    rng = random.Random(seed)
    draws = sorted(mean(rng.choices(v, k=n)) for _ in range(4000))
    t = m / se if se else 0.0
    return {
        "n": n,
        "mean": round(m, 6),
        "se": round(se, 6),
        "t": round(t, 3),
        "p": round(two_sided_p(t), 5),
        "ci95": [round(draws[100], 6), round(draws[3900], 6)],
    }


def main() -> int:
    pop = loaded()
    shape = rc.drift_shape(pop)
    out: dict[str, object] = {}
    for label, cfg in (
        ("flat_drift", sm.Config()),
        ("measured_ramp", sm.Config(drift_shape=shape)),
    ):
        sim = per_session(pop, cfg, paths=400, seed=SEED)
        res = []
        years: dict[str, list[float]] = {}
        for r, s in zip(pop.rows, sim, strict=False):
            if s is None:
                continue
            x = (r.wide.gross_r - r.narrow.gross_r) - s
            res.append(x)
            years.setdefault(r.day[:4], []).append(x)

        whole = block(res)
        loo = {}
        for y in sorted(years):
            rest = [x for k, v in years.items() if k != y for x in v]
            loo[y] = round(mean(rest), 6)
        ordered = sorted(res)
        cut = max(1, len(ordered) // 100)
        trimmed = ordered[cut:-cut]
        halves = sorted(years)
        first = [x for y in halves[: len(halves) // 2] for x in years[y]]
        second = [x for y in halves[len(halves) // 2 :] for x in years[y]]
        out[label] = {
            "whole_sample": whole,
            "per_year": {y: round(mean(v), 6) for y, v in sorted(years.items())},
            "years_positive": sum(1 for v in years.values() if mean(v) > 0),
            "years": len(years),
            "leave_one_year_out": {
                "min": round(min(loo.values()), 6),
                "max": round(max(loo.values()), 6),
                "values": loo,
            },
            "trimmed_1pct": block(trimmed, seed=SEED + 1),
            "first_half": block(first, seed=SEED + 2),
            "second_half": block(second, seed=SEED + 3),
        }
        print(
            f'{label:14s} residual {whole["mean"]:+.4f} ± {whole["se"]:.4f}  '
            f't {whole["t"]:+.2f}  p {whole["p"]:.3f}  '
            f'years positive {out[label]["years_positive"]}/{out[label]["years"]}  '
            f'trimmed {out[label]["trimmed_1pct"]["mean"]:+.4f}',
            flush=True,
        )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "adversarial.json").write_text(json.dumps(out, indent=2))
    print("written", OUT / "adversarial.json", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
