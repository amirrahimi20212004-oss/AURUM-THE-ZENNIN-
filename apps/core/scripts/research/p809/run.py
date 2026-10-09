"""P809 — the residual, attributed. Assembly of every measured piece.

Reads what the other modules wrote, reconciles the accounting exactly,
and produces the evidence file. Nothing here computes a new result; it
exists so that every number in the report has one place it comes from.
"""

from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import tape
from state import loaded, mean, stdev

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p809"
TARGET_R = 11.0  # a flipped narrow trade moves from -1 R to +10 R


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1.0 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def load(name: str):
    p = OUT / name
    return json.loads(p.read_text()) if p.exists() else None


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    for src in ("resolution-1m.json", "resolution-1s.json", "resolution-by-year.json"):
        s = tape.SCRATCH / src
        if s.exists():
            shutil.copy(s, OUT / src)

    pop = loaded()
    n = len(pop.rows)
    gaps = [r.wide.gross_r - r.narrow.gross_r for r in pop.rows]
    observed = mean(gaps)
    se = stdev(gaps) / math.sqrt(n)

    stress = load("stress.json")
    mech = load("mechanism.json")
    paired = load("paired.json")
    adv = load("adversarial.json")
    res1m = load("resolution-1m.json")
    res1s = load("resolution-1s.json")
    byyear = load("resolution-by-year.json")

    result: dict[str, object] = {
        "sessions": n,
        "window": [pop.rows[0].day, pop.rows[-1].day],
        "observed_gap": round(observed, 6),
        "observed_gap_se": round(se, 6),
        "observed_gap_ci95": [round(observed - 1.96 * se, 6), round(observed + 1.96 * se, 6)],
        "frame": (
            "P808 reported that a drift-driven simulation reproduced 52.2% of "
            "the wide-versus-narrow gap. Everything below asks what the other "
            "47.8% is, and the answer is assembled from the observed side and "
            "the simulated side separately."
        ),
    }

    # ---- the measured side: how much of the gap is convention ---------
    if byyear:
        flips = sum(v["resolved_to_target_at_1m"] for v in byyear["per_year"].values())
        still = sum(v["still_ambiguous_1m"] for v in byyear["per_year"].values())
        amb5 = sum(v["ambiguous_5m"] for v in byyear["per_year"].values())
        resolved = amb5 - still
        lo, hi = wilson(flips, resolved)
        one_min = observed - flips * TARGET_R / n
        result["resolution"] = {
            "what": (
                "A five-minute candle records four prices and no order, so when "
                "both barriers sit inside one candle the backtest has to guess. "
                "At one minute most of those candles resolve; at one second, on "
                "the window where the vendor serves it, all of them do."
            ),
            "ambiguous_narrow_trades_5m": amb5,
            "ambiguous_narrow_trades_1m": still,
            "ambiguous_wide_trades_5m": 0,
            "resolved_between_5m_and_1m": resolved,
            "of_those_target_came_first": flips,
            "flip_rate": round(flips / resolved, 6),
            "flip_rate_wilson95": [round(lo, 6), round(hi, 6)],
            "gap_at_5m": round(observed, 6),
            "gap_at_1m": round(one_min, 6),
            "measured_correction": round(one_min - observed, 6),
            "extrapolated_gap": round(one_min - still * (flips / resolved) * TARGET_R / n, 6),
            "extrapolated_ci95": [
                round(one_min - still * hi * TARGET_R / n, 6),
                round(one_min - still * lo * TARGET_R / n, 6),
            ],
            "hard_bounds": [round(one_min - still * TARGET_R / n, 6), round(one_min, 6)],
            "per_year": byyear["per_year"],
        }
    if res1m:
        result["resolution_one_minute_detail"] = res1m
    if res1s:
        result["resolution_one_second_detail"] = res1s

    # ---- the simulated side -------------------------------------------
    if stress:
        result["simulator_validation"] = {
            "monte_carlo": stress["monte_carlo"],
            "volatility_profile": stress["volatility_profile"],
            "rows": stress["rows"],
        }
        result["measured_buckets"] = stress["measured"]
    if mech:
        result["misspecification"] = mech
    if paired:
        result["paired_residual"] = paired["rows"]
    if adv:
        result["adversarial"] = adv

    (OUT / "residual.json").write_text(json.dumps(result, indent=2))
    print(f"written {OUT / 'residual.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
