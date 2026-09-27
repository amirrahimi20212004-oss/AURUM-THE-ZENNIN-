"""P809 simulator stress suite — one assumption changed at a time.

Each configuration is validated against the 10/11 theorem with the drift
switched off before its population result is used, and the baseline is
run at several seeds so the Monte Carlo error is reported rather than
assumed small. The self-paired donor run is the machinery's own check:
given each session its own path back and the answer must be the measured
one exactly.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import reconcile as rc
import simulator as sm
from state import loaded, mean, stdev

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p809"
SEED = 20260929
PATHS = 300


def run(pop, name, cfg, *, drift=None, paths=PATHS, seed=SEED, note=""):
    t = time.time()
    v = sm.validate(cfg, paths=6000, seed=seed)
    out = rc.simulate(pop, cfg, drift=drift, paths_each=paths, seed=seed)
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
        "wide_p_stop": round(out["wide"]["p_stop"], 6),
        "wide_p_target": round(out["wide"]["p_target"], 6),
        "wide_p_close": round(out["wide"]["p_close"], 6),
        "seconds": round(time.time() - t, 1),
    }
    print(
        f'{name:26s} gap {row["gap"]:+.4f}  narrow {row["narrow_r"]:+.4f}  '
        f'pT {row["narrow_p_target"]:.4f}  thm {row["theorem_error"]:.4f} '
        f'{"ok" if row["theorem_passes"] else "FAIL"}  {row["seconds"]:5.1f}s',
        flush=True,
    )
    return row


def main() -> int:
    pop = loaded()
    profile = rc.volatility_profile(pop)
    pool = rc.increment_pool(pop)
    donors = rc.donors(pop, pop.by_day)
    print(
        f"profile bars {len(profile)}  pool {len(pool):,}  donors {len(donors):,}",
        flush=True,
    )

    rows = []
    # --- Monte Carlo error on the baseline -----------------------------
    base_gaps = []
    for k in range(4):
        r = run(pop, f"baseline seed {k}", sm.Config(), seed=SEED + 1000 * k)
        base_gaps.append(r["gap"])
        rows.append(r)
    mc = {
        "baseline_gaps": base_gaps,
        "mean": round(mean(base_gaps), 6),
        "sd": round(stdev(base_gaps), 6),
        "se": round(stdev(base_gaps) / 2.0, 6),
    }
    print(f"monte carlo sd on the gap: {mc['sd']:.5f}", flush=True)

    # --- one assumption at a time --------------------------------------
    rows.append(
        run(pop, "target wins ties", sm.Config(order="target_first"),
            note="the opposite intrabar convention inside the simulator")
    )
    # Sub-step monitoring is validated but not run on the population: at
    # sixty sub-steps a bar its theorem error is 0.0178 against the
    # bridge's 0.0046, so it is a worse approximation at sixty times the
    # cost. The validation is kept as a row; the population run is not
    # worth the hours it takes to be less accurate.
    sub = sm.Config(monitor="substep", substeps=60)
    v = sm.validate(sub, paths=6000, seed=SEED)
    rows.append({
        "name": "substep monitoring",
        "note": "sixty sub-steps a bar instead of the bridge - validation only",
        "theorem_error": v["worst_absolute_error"],
        "theorem_passes": v["passes"],
        "population_run": False,
    })
    print(f'substep monitoring         theorem error {v["worst_absolute_error"]:.4f} '
          f'(bridge is 0.0046) - not run on the population', flush=True)
    rows.append(
        run(pop, "empirical increments", sm.Config(increments="empirical", pool=pool),
            note="real standardised five-minute returns instead of Gaussian")
    )
    rows.append(
        run(pop, "measured vol shape", sm.Config(profile=profile),
            note="the measured intraday volatility profile, total variance held fixed")
    )
    rows.append(
        run(pop, "empirical + vol shape",
            sm.Config(increments="empirical", pool=pool, profile=profile),
            note="both distributional corrections together")
    )
    rows.append(
        run(pop, "donor closes", sm.Config(increments="session", donors=donors),
            note="whole real paths, closes only, another session's")
    )
    rows.append(
        run(pop, "donor closes and extremes",
            sm.Config(increments="session_ohlc", donors=donors),
            note="whole real paths with their real intrabar extremes")
    )
    rows.append(
        run(pop, "own path, own geometry",
            sm.Config(increments="session_ohlc", donors=donors, pairing="self",
                      recentre=False),
            paths=1,
            note="the machinery's own check: this must reproduce the tape")
    )

    # --- counterfactual worlds -----------------------------------------
    worlds = [
        ("drift off, clock on", sm.Config(), 0.0),
        ("drift on, clock off", sm.Config(bars=4000), None),
        ("drift off, clock off", sm.Config(bars=4000), 0.0),
        ("real shape, drift off",
         sm.Config(increments="session_ohlc", donors=donors), 0.0),
    ]
    for name, cfg, d in worlds:
        rows.append(run(pop, name, cfg, drift=d, note="counterfactual world"))

    measured = {
        "wide": rc.measured_buckets(pop.rows, "wide"),
        "narrow": rc.measured_buckets(pop.rows, "narrow"),
    }
    measured["gap"] = {
        k: measured["wide"][k] - measured["narrow"][k]
        for k in ("stop", "target", "close", "total")
    }
    payload = {
        "monte_carlo": mc,
        "measured": measured,
        "volatility_profile": [round(x, 4) for x in profile],
        "rows": rows,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "stress.json").write_text(json.dumps(payload, indent=2))
    print("written", OUT / "stress.json", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
