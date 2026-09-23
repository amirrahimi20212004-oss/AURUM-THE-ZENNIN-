"""P700 phase 1: what has this repository actually measured, and is any of
it deployable tomorrow?

**This script does not open a data file or run a backtest.** Every number
below is lifted out of an evidence JSON that a previous milestone wrote
and committed. That is deliberate: P700 asks which existing result could
be traded on Monday, and a result that has to be recomputed to be quoted
is a result nobody can trade on Monday either.

**The grading ladder, fixed before reading anything.** A strategy is
placed by what its own milestone did to it, not by how promising it
sounds:

* `SURVIVES_FAMILY` - beat the multiplicity bar its own milestone set.
* `SURVIVES_OWN_NULL` - beat its own rotation null and nothing wider. In
  a family of 145 this is what roughly seven candidates get by chance.
* `UNDERPOWERED` - the test could not have detected a realistic effect,
  so its null carries no information either way.
* `DEAD` - tested and not separable from the null.
* `INSUFFICIENT` - not enough data to score.

**The second axis is the one P700 actually needs.** An edge that
survives is worthless to a funded-account application if it cannot be
traded inside the rules. So every survivor is also tagged with the
holding period it requires and the execution latency its measured decay
implies, both read from the milestone's own output. `half_life_minutes`
is the decisive field: an effect that halves in six minutes is not a
strategy a human runs, whatever its p-value.

**What the counts are and are not.** The family sizes here are the
milestones' own declared families. Summing them across milestones would
be wrong - M102's 102 cells and M105's 145 cells overlap in universe -
so this script reports them separately and never adds them up.

**Dependency note.** Stdlib only, plus files already in the repository.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[5]
EV = ROOT / "docs" / "evidence"
OUT = EV / "p700"

Grade = str


class Record(NamedTuple):
    """One tested hypothesis, as its own milestone left it."""

    milestone: str
    family: str
    hypothesis: str
    n: int | None
    """Observations behind the estimate, as the milestone reported it."""

    effect: str
    """The effect in the milestone's own units. Units differ between
    milestones and are never compared across them without conversion."""

    effect_units: str
    p_value: str | None
    family_size: int | None
    multiplicity: str
    grade: Grade
    holding: str
    """How long a position implied by this signal would be held."""

    half_life_minutes: str | None
    """Measured decay, where the milestone measured one. `None` means the
    milestone did not measure decay, NOT that the effect is persistent."""

    source: str


def _d(value: object) -> str:
    return str(value)


def _load(relative: str) -> object:
    return json.loads((EV / relative).read_text(encoding="utf-8"))


def m102_records() -> list[Record]:
    """M102: can any baseline forecaster beat a random walk?

    The battery is a skill test, not an edge test: every cell asks whether
    a probabilistic forecast is better calibrated than the trivial one.
    Nothing here was ever a trading rule, which is why the whole milestone
    contributes a single record.
    """
    rows = _load("m102/battery_result.json")
    assert isinstance(rows, list)
    statuses = Counter(str(r["status"]) for r in rows)
    beats = sum(1 for r in rows if r.get("beats_baseline"))
    scored = [r for r in rows if "skill_z" in r]
    best = max(scored, key=lambda r: float(r["skill_z"]))
    return [
        Record(
            milestone="M102",
            family="Probabilistic baselines",
            hypothesis=(
                f"any of {len(rows)} instrument x horizon x producer cells "
                "forecasts better than a random walk"
            ),
            n=int(best["n"]),
            effect=f"{beats} of {len(rows)} cells beat the baseline",
            effect_units="cells",
            p_value=None,
            family_size=len(rows),
            multiplicity=(
                f"none needed: {statuses['DEAD']} DEAD, "
                f"{statuses['INSUFFICIENT']} INSUFFICIENT, 0 alive"
            ),
            grade="DEAD",
            holding="1d-20d",
            half_life_minutes=None,
            source="docs/evidence/m102/battery_result.json",
        )
    ]


def m104_records() -> list[Record]:
    """M104: eleven causal drivers, screened twice.

    **`survives_bonferroni` in this file is the PARAMETRIC test and it is
    not the milestone's verdict.** M104 then ran a placebo gate - rotation
    nulls on the same design - and the gate demoted both parametric
    survivors. Reading the first field that looks like an answer gives
    two family survivors where the milestone recorded none, so this
    function takes `placebo_gate.final_status` as authoritative wherever
    the gate ran.

    The gate's own limit matters as much as its verdict: it ran **24
    rotations**, so its empirical p cannot go below 1/25 = 0.0400, while
    the family bar is 0.000962. The milestone recorded that certifying any
    driver would need 1,039 rotations, and they were never run. So the one
    surviving driver sits exactly at the floor of a test too coarse to
    certify it - censored, not confirmed.

    Every driver's lift is also NEGATIVE or zero. A negative lift is not a
    long signal held upside-down for free; it is a driver that
    anti-predicts its own declared direction, and inverting it re-uses the
    same data that selected it.
    """
    data = _load("m104/discovery_result.json")
    assert isinstance(data, dict)
    gate = data["placebo_gate"]
    out: list[Record] = []
    for driver in data["drivers"]:
        name = str(driver["driver_id"])
        gated = gate.get(name)
        if gated is not None:
            status = str(gated["final_status"])
            grade = {
                "CERTIFIED": "SURVIVES_FAMILY",
                "CANDIDATE": "SURVIVES_OWN_NULL",
                "REJECTED_BY_PLACEBO": "DEAD",
            }.get(status, status)
            p_value = _d(gated["empirical_p"])
            multiplicity = (
                f"placebo gate, {gated['rotations']} rotations (p floor "
                f"{1 / (int(gated['rotations']) + 1):.4f}); family bar "
                f"{gated['family_bonferroni_alpha']}; "
                f"{gated['rotations_needed_to_certify']} rotations needed "
                "to certify and never run"
            )
        else:
            grade = "DEAD"
            p_value = _d(driver["p_value"])
            multiplicity = (
                "parametric Bonferroni only; not carried to the placebo "
                "gate because it did not reach it"
            )
        out.append(
            Record(
                milestone="M104",
                family="Causal drivers",
                hypothesis=name,
                n=int(driver["sample_count"]),
                effect=_d(driver["lift"]),
                effect_units="lift (probability), signed",
                p_value=p_value,
                family_size=int(driver["family_size"]),
                multiplicity=multiplicity,
                grade=grade,
                holding="1d-5d",
                half_life_minutes=None,
                source="docs/evidence/m104/discovery_result.json",
            )
        )
    return out


def m105_records() -> list[Record]:
    """M105: the census. 145 signal x horizon cells, 2 survivors of their
    own nulls, 0 survivors of the family bar."""
    data = _load("m105/census_result.json")
    assert isinstance(data, dict)
    out: list[Record] = []
    for row in data["ranked"]:
        status = str(row["status"])
        grade = {
            "SUPPORTED": "SURVIVES_FAMILY",
            "CANDIDATE": "SURVIVES_OWN_NULL",
            "DEAD": "DEAD",
        }.get(status, status)
        if grade == "DEAD":
            continue
        out.append(
            Record(
                milestone="M105",
                family=str(row["family"]),
                hypothesis=f"{row['signal']} @ {row['horizon']}",
                n=int(row["n"]),
                effect=_d(row["economic_bps"]),
                effect_units="bps per trade, net of round-trip cost",
                p_value=_d(row["empirical_p"]),
                family_size=int(data["family_size"]),
                multiplicity=(
                    f"Bonferroni alpha {data['bonferroni_alpha']}; "
                    f"empirical p floor {data['empirical_p_floor']}"
                ),
                grade=grade,
                holding=f"{row['horizon']}",
                half_life_minutes=None,
                source="docs/evidence/m105/census_result.json",
            )
        )
    return out


def m107_records() -> list[Record]:
    """M107: does any external information source carry value price does
    not already contain?"""
    data = _load("m107/information_value_result.json")
    assert isinstance(data, dict)
    out: list[Record] = []
    for row in data["results"]:
        status = str(row.get("status", "UNKNOWN"))
        if status == "DEAD":
            continue
        out.append(
            Record(
                milestone="M107",
                family="Information value",
                hypothesis=f"{row['feature']} -> {row['target']}",
                n=int(row["n"]),
                effect=_d(row.get("mutual_information")),
                effect_units="mutual information (nats)",
                p_value=_d(row.get("recoverability_p")),
                family_size=int(data["family_size"]),
                multiplicity=f"Bonferroni alpha {data['bonferroni_alpha']}",
                grade="SURVIVES_OWN_NULL" if status == "CANDIDATE" else status,
                holding=f"{data['horizon_days']}d",
                half_life_minutes=None,
                source="docs/evidence/m107/information_value_result.json",
            )
        )
    return out


def m108_records() -> list[Record]:
    """M108: scheduled macro releases, minute-resolution reactions.

    **This is the only milestone in the repository that measured decay**,
    and the decay is what disqualifies the effect from manual trading
    while qualifying it as the single strongest measured result.
    """
    data = _load("m108/diffusion_result.json")
    assert isinstance(data, dict)
    mult = data["multiplicity"]["reaction_confirmatory"]
    survivors = set(mult["survives_bonferroni"])
    bh = set(mult["survives_bh"])
    out: list[Record] = []
    for row in data["reactions"]:
        key = f"{row['source']}|{row['instrument']}"
        if key not in bh:
            continue
        grade = "SURVIVES_FAMILY" if key in survivors else "SURVIVES_OWN_NULL"
        out.append(
            Record(
                milestone="M108",
                family="Event diffusion",
                hypothesis=key,
                n=int(row["events_measured"]),
                effect=_d(row["peak_excess"]),
                effect_units="peak excess move (multiples of the control sd)",
                p_value=_d(row["empirical_p"])[:8],
                family_size=int(mult["family_size"]),
                multiplicity=(
                    f"Bonferroni alpha {mult['bonferroni_alpha']}; "
                    f"reachable={mult['bonferroni_gate_reachable']}"
                ),
                grade=grade,
                holding=f"{row['absorption_minutes']} minutes",
                half_life_minutes=_d(row["half_life_minutes"]),
                source="docs/evidence/m108/diffusion_result.json",
            )
        )
    return out


def m109_records() -> list[Record]:
    """M109: does the M108 reaction persist out of sample, and in which
    regimes?"""
    data = _load("m109/persistence_result.json")
    assert isinstance(data, dict)
    tiers = data["phase4_tiers"]["tiers"]
    out: list[Record] = []
    for name, tier in tiers.items():
        out.append(
            Record(
                milestone="M109",
                family="Event persistence",
                hypothesis=f"tier {name} releases -> EUR/USD",
                n=int(tier["events"]),
                effect=_d(tier["reference_excess"]),
                effect_units="excess move (multiples of the control sd)",
                p_value=_d(tier["p_floor"]),
                family_size=len(tiers),
                multiplicity=(
                    "p floor is the rotation floor 1/(shifts+1); a p at the "
                    "floor is the strongest statement the design can make"
                ),
                grade=("SURVIVES_OWN_NULL" if tier["status"] == "DECAYING" else "DEAD"),
                holding="minutes",
                half_life_minutes=_d(tier["half_life_minutes"]),
                source="docs/evidence/m109/persistence_result.json",
            )
        )
    return out


def p500_records() -> list[Record]:
    """P500: the one pre-registered, literature-sourced hypothesis."""
    data = _load("p500/tsmom.json")
    assert isinstance(data, dict)
    prereg = data["preregistration"]
    breadth = _load("p500/breadth.json")
    assert isinstance(breadth, dict)
    held = next(
        r for r in breadth["mde_ladder"] if r["scenario"].startswith("held today")
    )
    excess = float(data["observed_mean_bps"]) - float(data["null_mean_bps"])
    # bps per 21-day block -> percent per year, at 252/21 blocks.
    per_year = excess / 100.0 * (252.0 / float(prereg["hold_days"]))
    return [
        Record(
            milestone="P500",
            family="Time-series momentum",
            hypothesis=str(prereg["hypothesis"]),
            n=int(data["blocks"]),
            effect=f"{per_year:.3f}",
            effect_units="percent per year in excess of the rotation null",
            p_value=_d(data["empirical_p_one_sided"]),
            family_size=1,
            multiplicity=str(prereg["multiplicity_correction"]),
            grade="UNDERPOWERED",
            holding=f"{prereg['hold_days']}d",
            half_life_minutes=None,
            source="docs/evidence/p500/tsmom.json",
        ),
        Record(
            milestone="P500",
            family="Breadth ceiling",
            hypothesis=(
                "the held universe can detect a literature-sized momentum effect"
            ),
            n=int(breadth["breadth"][0]["symbols"]),
            effect=f"{held['mde_pct_yr']:.3f}",
            effect_units="minimum detectable effect, percent per year",
            p_value=None,
            family_size=None,
            multiplicity="not a hypothesis test - a power calculation",
            grade="MEASURED_CEILING",
            holding="n/a",
            half_life_minutes=None,
            source="docs/evidence/p500/breadth.json",
        ),
    ]


def build() -> list[Record]:
    records: list[Record] = []
    for fn in (
        m102_records,
        m104_records,
        m105_records,
        m107_records,
        m108_records,
        m109_records,
        p500_records,
    ):
        records.extend(fn())
    return records


def deployability(record: Record) -> tuple[str, str]:
    """Can a human trade this in a funded account, and why not?

    Mechanical, from two fields only: `half_life_minutes` and `grade`.
    """
    if record.grade in {"DEAD", "MEASURED_CEILING"}:
        return "NO", "nothing to deploy"
    if record.grade == "INSUFFICIENT":
        return "NO", "not enough data to score; no effect estimate exists"
    if record.effect_units.endswith("signed") and float(record.effect) <= 0:
        return (
            "NO",
            f"lift {record.effect} is not positive: the driver "
            "anti-predicts its declared direction, and inverting it re-uses "
            "the data that selected it",
        )
    if record.half_life_minutes not in (None, "None"):
        hl = float(record.half_life_minutes or 0)
        if hl < 60:
            return (
                "MACHINE_ONLY",
                f"half-life {hl:.1f} min: the move is half gone before a "
                "human reads the print",
            )
        return "YES", f"half-life {hl:.1f} min is within manual reach"
    if record.grade == "UNDERPOWERED":
        return (
            "UNTESTED",
            "the null carries no information; deploying is a bet on the "
            "literature, not on this measurement",
        )
    if record.grade == "SURVIVES_OWN_NULL":
        return (
            "SPECULATIVE",
            f"1 of {record.family_size} in a family that corrected to "
            "nothing; expected false positives exceed the survivor count",
        )
    return "YES", "survives its family correction and has no measured decay"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    records = build()
    grades = Counter(r.grade for r in records)

    print("P700 PHASE 1 - STRATEGY INVENTORY")
    print("=" * 78)
    print(f"{len(records)} surviving or notable records from 7 milestones")
    for grade, count in grades.most_common():
        print(f"  {grade:<20} {count}")
    print()

    print(f"{'milestone':<10} {'hypothesis':<34} {'grade':<18} {'deploy':<14}")
    print("-" * 78)
    rows: list[dict[str, object]] = []
    for record in sorted(records, key=lambda r: (r.grade, r.milestone)):
        verdict, why = deployability(record)
        print(
            f"{record.milestone:<10} {record.hypothesis[:33]:<34} "
            f"{record.grade:<18} {verdict:<14}"
        )
        rows.append({**record._asdict(), "deployable": verdict, "reason": why})

    family_survivors = [r for r in records if r.grade == "SURVIVES_FAMILY"]
    print()
    print("SURVIVES ITS FAMILY CORRECTION")
    print("-" * 78)
    if not family_survivors:
        print("  none")
    for record in family_survivors:
        verdict, why = deployability(record)
        print(f"  {record.milestone} {record.hypothesis}")
        print(f"    effect  {record.effect} {record.effect_units}")
        print(f"    n={record.n}  p={record.p_value}  family={record.family_size}")
        print(f"    deployable: {verdict} - {why}")

    # The count that decides phase 7: how many things could be traded on
    # Monday without first acquiring data or building an execution stack.
    manual = [r for r in records if deployability(r)[0] == "YES"]
    machine = [r for r in records if deployability(r)[0] == "MACHINE_ONLY"]
    print()
    print(f"manually deployable today: {len(manual)}")
    print(f"machine-only (sub-hour decay): {len(machine)}")

    payload = {
        "records": rows,
        "grade_counts": dict(grades),
        "manually_deployable": len(manual),
        "machine_only": len(machine),
        "family_survivors": len(family_survivors),
        "note": (
            "family sizes are each milestone's own declared family and are "
            "never summed across milestones; the universes overlap"
        ),
    }
    path = OUT / "inventory.json"
    path.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    print(f"\nwrote {path}")


if __name__ == "__main__":
    main()
