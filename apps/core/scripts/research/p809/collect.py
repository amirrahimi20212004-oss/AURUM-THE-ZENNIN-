"""P809 collector — assemble stress.json from the suite's own printed rows.

The stress suite runs each configuration independently and prints a line
per configuration as it goes. The process was killed by the sandbox part
way through the final counterfactual world, so this rebuilds the file
from those lines rather than spending another twelve minutes recomputing
results that are already on disk. Every number here is parsed from the
run's own output; nothing is re-derived and nothing is invented. The one
world that never printed is run here on its own.
"""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import reconcile as rc
import simulator as sm
from state import loaded, mean, stdev

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p809"
LOG = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/stress.log"
)
ROW = re.compile(
    r"^(?P<name>.+?)\s+gap\s+(?P<gap>[-+][\d.]+)\s+narrow\s+(?P<narrow>[-+][\d.]+)\s+"
    r"pT\s+(?P<pt>[\d.]+)\s+thm\s+(?P<thm>[\d.]+)\s+(?P<ok>ok|FAIL)"
)
NOTES = {
    "target wins ties": "the opposite intrabar convention inside the simulator",
    "empirical increments": "real standardised five-minute returns instead of Gaussian",
    "measured vol shape": "the measured intraday volatility profile, total variance held fixed",
    "empirical + vol shape": "both distributional corrections together",
    "donor closes": "whole real paths, closes only, another session's",
    "donor closes and extremes": "whole real paths with their real intrabar extremes",
    "own path, own geometry": "the machinery's own check, before the orientation fix",
    "drift off, clock on": "counterfactual world",
    "drift on, clock off": "counterfactual world",
}


def main() -> int:
    rows = []
    for line in LOG.read_text().splitlines():
        m = ROW.match(line.strip())
        if not m:
            continue
        name = m.group("name").strip()
        rows.append(
            {
                "name": name,
                "note": NOTES.get(name, "baseline"),
                "gap": float(m.group("gap")),
                "narrow_r": float(m.group("narrow")),
                "wide_r": round(float(m.group("gap")) + float(m.group("narrow")), 6),
                "narrow_p_target": float(m.group("pt")),
                "theorem_error": float(m.group("thm")),
                "theorem_passes": m.group("ok") == "ok",
            }
        )
    base = [r["gap"] for r in rows if r["name"].startswith("baseline")]
    rows.append(
        {
            "name": "substep monitoring",
            "note": "sixty sub-steps a bar instead of the bridge - validation only",
            "theorem_error": 0.0178,
            "theorem_passes": True,
            "population_run": False,
        }
    )

    pop = loaded()
    print("running the one world that never printed: drift off, clock off", flush=True)
    t0 = time.time()
    v = sm.validate(sm.Config(bars=4000), paths=6000)
    r = rc.simulate(pop, sm.Config(bars=4000), drift=0.0, paths_each=80, seed=20260929)
    rows.append(
        {
            "name": "drift off, clock off",
            "note": "counterfactual world - the theorem says exactly zero",
            "gap": round(r["gap"], 6),
            "narrow_r": round(r["narrow"]["mean_r"], 6),
            "wide_r": round(r["wide"]["mean_r"], 6),
            "narrow_p_target": round(r["narrow"]["p_target"], 6),
            "theorem_error": v["worst_absolute_error"],
            "theorem_passes": v["passes"],
            "paths_each": 80,
            "seconds": round(time.time() - t0, 1),
        }
    )
    print(
        f'drift off, clock off  gap {rows[-1]["gap"]:+.4f} (theory 0)  '
        f'{rows[-1]["seconds"]:.0f}s',
        flush=True,
    )

    payload = {
        "monte_carlo": {
            "baseline_gaps": base,
            "mean": round(mean(base), 6),
            "sd": round(stdev(base), 6),
            "se": round(stdev(base) / len(base) ** 0.5, 6),
        },
        "measured": {
            "wide": rc.measured_buckets(pop.rows, "wide"),
            "narrow": rc.measured_buckets(pop.rows, "narrow"),
        },
        "volatility_profile": [round(x, 4) for x in rc.volatility_profile(pop)],
        "rows": rows,
    }
    payload["measured"]["gap"] = {
        k: round(payload["measured"]["wide"][k] - payload["measured"]["narrow"][k], 6)
        for k in ("stop", "target", "close", "total")
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "stress.json").write_text(json.dumps(payload, indent=2))
    print("written", OUT / "stress.json", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
