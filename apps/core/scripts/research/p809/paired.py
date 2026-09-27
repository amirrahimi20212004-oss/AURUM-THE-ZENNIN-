"""P809 paired residual test — is the residual bigger than the noise?

The simulation runs on the same sessions with the same geometry, so the
residual can be formed session by session rather than as a difference of
two population means. That pairing removes the variance the geometry
itself contributes and gives the sharpest test available of whether
there is anything left to explain.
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
from state import BARS, loaded, mean, stdev, two_sided_p

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p809"
SEED = 20260929


def per_session(pop, cfg, *, paths=400, seed=SEED):
    """The simulated expectancy of each side of each session."""
    rng = random.Random(seed)
    out = []
    for r in pop.rows:
        if r.sigma <= 0:
            out.append(None)
            continue
        per_bar = (pop.drift_to_close / BARS) / r.sigma
        w_ratio = (r.wide.risk_per_share / r.entry) / r.sigma
        n_ratio = (r.narrow.risk_per_share / r.entry) / r.sigma
        wd = per_bar if r.wide_follows_signal else -per_bar
        w = sm.walk(w_ratio, wd, paths=paths, cfg=cfg, rng=rng)
        n = sm.walk(n_ratio, -wd, paths=paths, cfg=cfg, rng=rng)
        out.append(w.mean_r - n.mean_r)
    return out


def report(name, pop, sim_gaps, *, seed=SEED):
    obs = [r.wide.gross_r - r.narrow.gross_r for r in pop.rows]
    pairs = [
        (o, s) for o, s in zip(obs, sim_gaps, strict=False) if s is not None
    ]
    o = [x for x, _ in pairs]
    res = [x - y for x, y in pairs]
    n = len(res)
    m = mean(res)
    se = stdev(res) / math.sqrt(n)
    rng = random.Random(seed)
    draws = sorted(mean(rng.choices(res, k=n)) for _ in range(4000))
    t = m / se if se else 0.0
    row = {
        "configuration": name,
        "sessions": n,
        "observed_gap": round(mean(o), 6),
        "simulated_gap": round(mean(y for _, y in pairs), 6),
        "residual": round(m, 6),
        "residual_se": round(se, 6),
        "residual_t": round(t, 3),
        "residual_p": round(two_sided_p(t), 5),
        "residual_ci95": [round(draws[100], 6), round(draws[3900], 6)],
        "share_explained": round(mean(y for _, y in pairs) / mean(o), 4),
        "unpaired_se": round(stdev(o) / math.sqrt(n), 6),
    }
    print(
        f'{name:26s} obs {row["observed_gap"]:+.4f}  sim {row["simulated_gap"]:+.4f}  '
        f'residual {row["residual"]:+.4f} ± {row["residual_se"]:.4f}  '
        f't {row["residual_t"]:+.2f}  p {row["residual_p"]:.3f}',
        flush=True,
    )
    return row


def main() -> int:
    pop = loaded()
    shape = rc.drift_shape(pop)
    profile = rc.volatility_profile(pop)
    rows = []
    for name, cfg in (
        ("P808 flat drift", sm.Config()),
        ("measured drift ramp", sm.Config(drift_shape=shape)),
        ("ramp + vol shape", sm.Config(drift_shape=shape, profile=profile)),
    ):
        rows.append(report(name, pop, per_session(pop, cfg), seed=SEED))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "paired.json").write_text(json.dumps({"rows": rows}, indent=2))
    print("written", OUT / "paired.json", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
