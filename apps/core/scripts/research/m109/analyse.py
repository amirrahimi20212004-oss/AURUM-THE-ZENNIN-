"""M109 Phases 3 to 9 — analysis over the cells `persist.py` measured.

Split from the measurement deliberately. The per-cell reaction measurement
is the expensive, non-deterministic-in-runtime part; every question the
brief asks after Phase 2 is arithmetic over its output. Separating them
means the analysis can be re-derived without re-measuring, and that the
stored cells are the audit trail for every number below.

**The families are declared here, before any of them is read.**

* **Confirmatory — one test.** Phase 3: within an instrument, do its
  higher-volatility periods absorb information faster? Direction declared
  in advance as negative (more volatility, shorter half-life). Its sample
  size is the number of cells, which is why it is the only question in this
  milestone with usable power.
* **Exploratory — everything else.** Per-cell statuses, the regime splits,
  the tier comparison and the transition test, all reported under
  Benjamini-Hochberg with `gate_reachable` attached, because a
  non-significant result from a gate that could never have been reached is
  not evidence of absence.
"""

from __future__ import annotations

import json
import sys
import time
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from aurum_core.causal_discovery import assess_family, bonferroni_alpha
from aurum_core.persistence import (
    ASSET_CLASSES,
    NULL_LADDER,
    EfficiencyInput,
    NullOutcome,
    PersistenceError,
    build_record,
    measure_association,
    measure_transitions,
    score_efficiency,
)

OUT = Path(__file__).resolve().parents[5] / "docs/evidence/m109"
ALPHA = Decimal("0.05")
PRIMARY_SOURCE = "0830"


@dataclass(frozen=True, slots=True)
class _CurveShell:
    """The fields `governance.build_record` reads, rebuilt from the stored
    measurement.

    A shell rather than the full `PersistenceCurve` because the analysis
    runs from JSON: reconstructing the points would invite them to drift
    from the file that is the actual audit trail, and `build_record` does
    not read them.
    """

    cell: str
    source: str
    instrument: str
    status: str
    half_life_minutes: Decimal | None
    control_days: int
    p_floor: Decimal
    notes: str


def log(message: str) -> None:
    print(message, flush=True)


def main() -> int:
    started = time.time()
    source = OUT / "persistence_result.json"
    if not source.exists():
        log(f"no measurement at {source}; run persist.py first")
        return 1
    data = json.loads(source.read_text())
    cells = [c for c in data["cells"] if "status" in c]
    refused = [c for c in data["cells"] if "refused" in c]
    log(f"M109 analysis — {len(cells)} measured cells, {len(refused)} refused")

    out: dict[str, object] = {
        "measured_cells": len(cells),
        "refused_cells": len(refused),
    }

    # ------------------------------------------------------------ phase 3 ---
    log("\nPHASE 3 — CONFIRMATORY: do higher-volatility periods absorb faster?")
    with_half_life = [c for c in cells if c.get("half_life_minutes")]
    log(
        f"  {len(with_half_life)} of {len(cells)} measured cells have a "
        "half-life to correlate"
    )
    phase3: dict[str, object]
    try:
        xs = [Decimal(str(c["realised_volatility"])) for c in with_half_life]
        ys = [Decimal(str(c["half_life_minutes"])) for c in with_half_life]
        groups = [str(c["instrument"]) for c in with_half_life]
        association = measure_association(
            xs,
            ys,
            groups,
            name="volatility_vs_half_life",
            hypothesis=(
                "within an instrument, higher-volatility periods absorb "
                "information faster, so half-life falls as volatility rises"
            ),
            direction_expected="negative",
        )
        phase3 = {
            "n_cells": association.n_cells,
            "strata": association.groups,
            "spearman": str(round(association.spearman, 5)),
            "null_median": str(round(association.null_median, 5)),
            "empirical_p": str(round(association.empirical_p, 5)),
            "permutations": association.permutations,
            "p_floor": str(round(association.p_floor, 6)),
            "direction_expected": association.direction_expected,
            "direction_observed": association.direction_observed,
            "consistent_with_hypothesis": association.consistent_with_hypothesis,
            "significant_at_0_05": association.empirical_p <= ALPHA,
            "notes": association.notes,
        }
        log(
            f"  rho={float(association.spearman):+.4f} "
            f"p={float(association.empirical_p):.4f} "
            f"n={association.n_cells} strata={association.groups} "
            f"floor={float(association.p_floor):.5f}"
        )
        log(
            f"  expected {association.direction_expected}, observed "
            f"{association.direction_observed} -> consistent="
            f"{association.consistent_with_hypothesis}"
        )
        log(f"  {association.notes}")
    except PersistenceError as exc:
        phase3 = {"refused": str(exc)}
        log(f"  REFUSED: {exc}")
    out["phase3_confirmatory"] = phase3

    # ------------------------------------------------------------ phase 8 ---
    log("\nPHASE 8 — cross-asset comparison")
    by_class: dict[str, list[dict[str, object]]] = defaultdict(list)
    for cell in cells:
        by_class[str(cell["asset_class"])].append(cell)
    phase8: list[dict[str, object]] = []
    for asset_class, members in sorted(by_class.items()):
        half_lives = [
            Decimal(str(m["half_life_minutes"]))
            for m in members
            if m.get("half_life_minutes")
        ]
        statuses: dict[str, int] = defaultdict(int)
        for m in members:
            statuses[str(m["status"])] += 1
        entry = {
            "asset_class": asset_class,
            "cells": len(members),
            "cells_with_half_life": len(half_lives),
            "median_half_life_minutes": (
                str(sorted(half_lives)[len(half_lives) // 2]) if half_lives else None
            ),
            "statuses": dict(statuses),
        }
        phase8.append(entry)
        log(
            f"  {asset_class:<10} cells={len(members):<3} "
            f"median_half_life={entry['median_half_life_minutes']} "
            f"{dict(statuses)}"
        )
    out["phase8_cross_asset"] = phase8

    # ------------------------------------------------------------ phase 7 ---
    log("\nPHASE 7 — efficiency score (ordinal, descriptive)")
    inputs = [
        EfficiencyInput(
            cell=str(c["cell"]),
            asset_class=str(c["asset_class"]),
            peak_horizon_minutes=int(c["peak_horizon_minutes"]),
            absorption_minutes=(
                int(c["last_significant_minutes"])
                if c.get("last_significant_minutes")
                else None
            ),
            half_life_minutes=(
                Decimal(str(c["half_life_minutes"]))
                if c.get("half_life_minutes")
                else None
            ),
        )
        for c in cells
    ]
    phase7: list[dict[str, object]] = []
    if len(inputs) >= 2:
        for score in score_efficiency(inputs):
            phase7.append(
                {
                    "cell": score.cell,
                    "asset_class": score.asset_class,
                    "mean_rank": str(round(score.mean_rank, 3)),
                    "peak_horizon_minutes": score.peak_horizon_minutes,
                    "absorption_minutes": score.absorption_minutes,
                    "half_life_minutes": (
                        str(score.half_life_minutes)
                        if score.half_life_minutes is not None
                        else None
                    ),
                    "cells_ranked": score.cells_ranked,
                }
            )
        log(f"  ranked {len(phase7)} cells; fastest first:")
        for row in phase7[:5]:
            log(
                f"    {row['cell']:<20} rank={row['mean_rank']:<6} "
                f"peak={row['peak_horizon_minutes']}m "
                f"absorbed_by={row['absorption_minutes']}m"
            )
    out["phase7_efficiency"] = phase7

    # ------------------------------------------------------------ phase 6 ---
    log("\nPHASE 6 — does persistence state predict the next period's?")
    sequences: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for cell in cells:
        sequences[str(cell["instrument"])].append(
            (str(cell["period_start"]), str(cell["status"]))
        )
    ordered = [
        [status for _period, status in sorted(items)]
        for items in sequences.values()
        if len(items) >= 2
    ]
    phase6: dict[str, object]
    try:
        transitions = measure_transitions(ordered)
        phase6 = {
            "sequences": len(ordered),
            "transitions": transitions.transitions,
            "accuracy": str(round(transitions.accuracy, 4)),
            "base_rate": str(round(transitions.base_rate, 4)),
            "lift": str(round(transitions.lift, 4)),
            "empirical_p": str(round(transitions.empirical_p, 5)),
            "permutations": transitions.permutations,
            "significant_at_0_05": transitions.empirical_p <= ALPHA,
            "notes": transitions.notes,
        }
        log(
            f"  transitions={transitions.transitions} "
            f"accuracy={float(transitions.accuracy):.3f} "
            f"base_rate={float(transitions.base_rate):.3f} "
            f"lift={float(transitions.lift):+.3f} "
            f"p={float(transitions.empirical_p):.4f}"
        )
    except PersistenceError as exc:
        phase6 = {"refused": str(exc)}
        log(f"  REFUSED: {exc}")
    out["phase6_predictability"] = phase6

    # ------------------------------------------------------- phases 5, 9 ---
    log("\nPHASE 5/9 — registry, with the null ladder attached")
    family_alpha = bonferroni_alpha(family_size=max(len(cells), 1))
    log(f"  exploratory family of {len(cells)} cells -> alpha {family_alpha}")
    registry: list[dict[str, object]] = []
    reachable_count = 0
    for cell in cells:
        floor = Decimal(str(cell["p_floor"]))
        # The day-shift null is the one the measurement actually ran. The
        # other two are recorded as NOT RUN rather than assumed passed,
        # which is what makes `survives_all_nulls` false for every cell here
        # and is the honest state of this milestone's evidence.
        nulls = [
            NullOutcome(
                name=name,
                description=description,
                empirical_p=floor,
                placements=int(cell["control_days"]),
                survived=(name == "day_shift" and str(cell["status"]) != "DEAD"),
            )
            for name, _gate, description in NULL_LADDER
        ]
        # Rebuild the curve shell the registry needs. Only the fields
        # `build_record` reads are reconstructed; the full curve lives in
        # the measurement file, which is the audit trail.
        record = build_record(
            _CurveShell(
                cell=str(cell["cell"]),
                source=f"us_release_{PRIMARY_SOURCE}_et",
                instrument=str(cell["instrument"]),
                status=str(cell["status"]),
                half_life_minutes=(
                    Decimal(str(cell["half_life_minutes"]))
                    if cell.get("half_life_minutes")
                    else None
                ),
                control_days=int(cell["control_days"]),
                p_floor=floor,
                notes=(
                    f"{cell['events']} events, peak at "
                    f"{cell['peak_horizon_minutes']}m, last separable at "
                    f"{cell.get('last_significant_minutes')}m"
                ),
            ),
            nulls,
            family_alpha=family_alpha,
            asset_class=str(cell["asset_class"]),
        )
        if record.gate_reachable:
            reachable_count += 1
        registry.append(
            {
                "cell": record.cell,
                "instrument": record.instrument,
                "asset_class": record.asset_class,
                "status": record.status,
                "control_days": record.control_days,
                "p_floor": str(record.p_floor),
                "gate_reachable": record.gate_reachable,
                "half_life_minutes": (
                    str(record.half_life_minutes)
                    if record.half_life_minutes is not None
                    else None
                ),
                "survives_all_nulls": record.survives_all_nulls,
                "nulls": [
                    {"name": n.name, "survived": n.survived} for n in record.nulls
                ],
                "failures": list(record.failures),
                "evidence": record.evidence,
            }
        )
    out["phase5_registry"] = registry
    out["registry_family_alpha"] = str(family_alpha)
    log(
        f"  {reachable_count} of {len(registry)} cells have a reachable gate "
        f"at alpha {family_alpha}"
    )

    statuses: dict[str, int] = defaultdict(int)
    for cell in cells:
        statuses[str(cell["status"])] += 1
    out["status_counts"] = dict(statuses)
    log(f"  statuses: {dict(statuses)}")

    p_values = {
        str(c["cell"]): Decimal(str(c["p_floor"]))
        for c in cells
        if str(c["status"]) != "DEAD"
    }
    if p_values:
        verdict = assess_family(p_values, alpha=ALPHA)
        out["exploratory_multiplicity"] = {
            "family_size": verdict.family_size,
            "bonferroni_alpha": str(verdict.bonferroni_alpha),
            "expected_false_positives": str(verdict.expected_false_positives),
            "survives_bonferroni": list(verdict.survives_bonferroni),
            "survives_bh": list(verdict.survives_bh),
        }
        log(
            f"  exploratory family={verdict.family_size} "
            f"alpha={float(verdict.bonferroni_alpha):.5f} "
            f"bonferroni={len(verdict.survives_bonferroni)} "
            f"bh={len(verdict.survives_bh)}"
        )

    out["asset_classes"] = dict(sorted(ASSET_CLASSES.items()))
    out["seconds"] = round(time.time() - started, 1)
    target = OUT / "persistence_analysis.json"
    target.write_text(json.dumps(out, indent=1))
    log(f"\nwrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
