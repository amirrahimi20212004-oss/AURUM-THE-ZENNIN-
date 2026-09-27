"""P809 second run — the assumptions P808 did not know it was making.

The first stress run varied how the walk is monitored and what its
increments look like. This one varies the two things that are read off
the tape and were fed to the simulator as constants: when in the session
the drift arrives, and whether it is the same drift for every session.

P808 measured a ramp - more than half the day's drift has landed by the
first hour - and then handed the simulator one flat number. That is the
largest single misspecification available, and it is corrected here with
the measured shape and nothing fitted.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import reconcile as rc
import simulator as sm
from state import loaded, mean

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p809"
SEED = 20260929
PATHS = 300


def show(name, out, v, t0, note=""):
    row = {
        "name": name,
        "note": note,
        "theorem_error": v["worst_absolute_error"],
        "theorem_passes": v["passes"],
        "wide_r": round(out["wide"]["mean_r"], 6),
        "narrow_r": round(out["narrow"]["mean_r"], 6),
        "gap": round(out["gap"], 6),
        "gap_stop": round(out["gap_stop"], 6),
        "gap_target": round(out["gap_target"], 6),
        "gap_close": round(out["gap_close"], 6),
        "narrow_p_stop": round(out["narrow"]["p_stop"], 6),
        "narrow_p_target": round(out["narrow"]["p_target"], 6),
        "narrow_p_close": round(out["narrow"]["p_close"], 6),
        "wide_p_target": round(out["wide"]["p_target"], 6),
        "wide_p_close": round(out["wide"]["p_close"], 6),
        "seconds": round(time.time() - t0, 1),
    }
    print(
        f'{name:30s} gap {row["gap"]:+.4f}  narrow {row["narrow_r"]:+.4f}  '
        f'nT {row["narrow_p_target"]:.4f}  thm {row["theorem_error"]:.4f} '
        f'{"ok" if row["theorem_passes"] else "FAIL"}  {row["seconds"]:5.1f}s',
        flush=True,
    )
    return row


def main() -> int:
    pop = loaded()
    profile = rc.volatility_profile(pop)
    pool = rc.increment_pool(pop)
    donors = rc.donors(pop, pop.by_day)
    shape = rc.drift_shape(pop)
    print(
        f"drift in the first hour: {sum(shape[:12]):.3f} of the total "
        f"(uniform would be {12 / 77:.3f})",
        flush=True,
    )

    rows = []
    configs = [
        ("measured drift ramp", sm.Config(drift_shape=shape),
         "the drift arrives when the tape says it arrives"),
        ("ramp + vol shape", sm.Config(drift_shape=shape, profile=profile),
         "both measured shapes"),
        ("ramp + vol + empirical",
         sm.Config(drift_shape=shape, profile=profile, increments="empirical", pool=pool),
         "both shapes and real increment tails"),
        ("ramp + donor extremes",
         sm.Config(drift_shape=shape, increments="session_ohlc", donors=donors),
         "real paths, real intrabar extremes, drift re-centred on the ramp"),
    ]
    for name, cfg, note in configs:
        t0 = time.time()
        v = sm.validate(cfg, paths=6000, seed=SEED)
        out = rc.simulate(pop, cfg, paths_each=PATHS, seed=SEED)
        rows.append(show(name, out, v, t0, note))

    # --- state-dependent drift: each quintile carries its own measure ---
    buckets, edges = rc.range_buckets(pop, 5)
    drift_by_day: dict[str, float] = {}
    bucket_rows = []
    for name in sorted(buckets):
        g = buckets[name]
        d = mean(r.path[-1] for r in g)
        bucket_rows.append(
            {
                "bucket": name,
                "sessions": len(g),
                "mean_width_pct": round(
                    mean(
                        abs(r.wide.risk_per_share + r.narrow.risk_per_share) / r.entry
                        for r in g
                    )
                    * 100,
                    4,
                ),
                "drift_bps": round(d * 1e4, 4),
            }
        )
        for r in g:
            drift_by_day[r.day] = d
    t0 = time.time()
    cfg = sm.Config(drift_shape=shape)
    v = sm.validate(cfg, paths=6000, seed=SEED)
    out = rc.simulate_problems(
        rc.problems_per_session(pop, "wide", drift_by_day),
        rc.problems_per_session(pop, "narrow", drift_by_day),
        cfg,
        paths_each=PATHS,
        seed=SEED,
    )
    rows.append(
        show("ramp + per-quintile drift", out, v, t0,
             "each opening-range width quintile carries its own measured drift")
    )

    payload = {
        "drift_shape": [round(x, 6) for x in shape],
        "drift_share_first_hour": round(sum(shape[:12]), 4),
        "range_buckets": bucket_rows,
        "range_edges_pct": [round(e * 100, 4) for e in edges],
        "rows": rows,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "mechanism.json").write_text(json.dumps(payload, indent=2))
    print("written", OUT / "mechanism.json", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
