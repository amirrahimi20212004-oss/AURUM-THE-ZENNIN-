"""P400 - Capital Geometry Intelligence: price real firms, rank real edges.

Run: .venv/bin/python scripts/research/p400/geometry.py

Phases, in the order the brief sets them:

  2  Prop firm geometry ranking, against terms retrieved 2026-09-20
  4  Minimum viable edge per firm, scanned rather than solved
  6  Learning velocity, measured against Aurum's own nine milestones
  8  Capital allocation across firms, with concentration priced
  9  Falsification sweeps on every conclusion above

Phases 0, 1, 3, 5, 7 and 10 are registries, audits and prose; they live in
the evidence document because they are not computations.
"""

from __future__ import annotations

import json
import sys
import time
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from edges import registry  # noqa: E402
from registry import ALL_FIRMS  # noqa: E402

from aurum_core.capital import TradeProfile, simulate_challenge  # noqa: E402
from aurum_core.geometry import (  # noqa: E402
    ResearchActivity,
    allocate,
    minimum_viable_edge_for,
    portfolio_efficiency,
    price_firm,
    rank_by_efficiency,
    rank_by_survival,
    rank_firms,
    testable_here,
    wasted_fraction,
)

OUT = ROOT.parent.parent / "docs" / "evidence" / "p400"
PATHS = 5000
REWARD = Decimal(2)


def log(message: str) -> None:
    print(message, flush=True)


def profile(net: str, tpd: int = 3, risk: str = "0.005") -> TradeProfile:
    """A trade profile at a stated NET expectancy, costs already inside it.

    Solving the win rate to hold net expectancy fixed is what makes a cost
    sweep meaningful; it is also the harness bug P350 shipped twice, so it
    is stated here rather than implied.
    """
    return TradeProfile(
        win_rate=(Decimal(1) + Decimal(net)) / (Decimal(1) + REWARD),
        reward_risk=REWARD,
        risk_pct=Decimal(risk),
        trades_per_day=tpd,
    )


def aurum_history() -> list[ResearchActivity]:
    """Aurum's own milestones, scored from their evidence documents.

    Costs are calendar days between the first and last commit of each
    milestone. Decisions-changed and assumptions-falsified are counted from
    what each evidence document actually concluded, not from its length.
    """
    return [
        ResearchActivity(
            name="Feature/edge discovery studies",
            milestone="M102/M104/M105/M107",
            cost_days=Decimal(28),
            decisions_changed=0,
            assumptions_falsified=1,
            edges_validated=0,
            reusable_capability=True,
            notes="333 DEAD statuses, 0 ACTIVE. Falsified 'an edge is findable "
            "in this data with these methods'; changed no downstream decision.",
        ),
        ResearchActivity(
            name="Information diffusion engine",
            milestone="M108",
            cost_days=Decimal(6),
            decisions_changed=0,
            assumptions_falsified=2,
            edges_validated=0,
            reusable_capability=True,
            notes="Falsified the rotation null and the constant-calendar-offset "
            "assumption. Built reusable event-study machinery.",
        ),
        ResearchActivity(
            name="Information persistence",
            milestone="M109",
            cost_days=Decimal(4),
            decisions_changed=0,
            assumptions_falsified=2,
            edges_validated=0,
            reusable_capability=True,
            notes="Falsified the shared-offset permutation null and its own "
            "power budget. No persistence signal survived.",
        ),
        ResearchActivity(
            name="Capital extraction pricing",
            milestone="P350",
            cost_days=Decimal(2),
            decisions_changed=2,
            assumptions_falsified=1,
            edges_validated=0,
            reusable_capability=True,
            notes="Falsified 'the programme needs a positive edge'. Changed the "
            "research direction and the definition of the bottleneck.",
        ),
        ResearchActivity(
            name="Capital reality falsification",
            milestone="P351",
            cost_days=Decimal(1),
            decisions_changed=3,
            assumptions_falsified=4,
            edges_validated=0,
            reusable_capability=True,
            notes="Falsified P350's counterparty warning, the daily-limit "
            "assumption, and its own consistency docstring. Produced the "
            "read-the-terms instruction this milestone acted on.",
        ),
        ResearchActivity(
            name="Reading three firms' published terms",
            milestone="P400",
            cost_days=Decimal("0.2"),
            decisions_changed=4,
            assumptions_falsified=5,
            edges_validated=0,
            reusable_capability=False,
            notes="Falsified the 0.556 barrier ratio, the one-time fee, the "
            "uncapped payout, the 20-30% consistency band, and the "
            "unlimited payout count. Four hours of reading.",
        ),
    ]


def main() -> int:
    started = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {}
    zero = profile("0.00")
    records = [build() for build in ALL_FIRMS]

    # -------------------------------------- PHASE 2: firm geometry ranking ---
    log("PHASE 2 - PROP FIRM GEOMETRY: what are the real terms worth?\n")
    log(
        f"{'firm':<14}{'ratio':>7}{'pass':>8}{'attempts':>10}{'fee':>9}"
        f"{'payout':>9}{'cycles':>8}{'ELCE':>11}  evidence"
    )
    ranked = rank_firms(records, zero, paths=PATHS)
    geometry: list[dict[str, object]] = []
    for firm in ranked:
        geometry.append(
            {
                "firm": firm.firm,
                "barrier_ratio": str(round(firm.zero_edge_barrier_ratio, 4)),
                "combined_pass": str(round(firm.combined_pass, 4)),
                "expected_attempts": str(round(firm.expected_attempts, 2)),
                "expected_fee": str(round(firm.expected_fee, 0)),
                "payout_size": str(round(firm.payout_size, 0)),
                "expected_cycles": str(round(firm.expected_payouts, 3)),
                "elce": str(round(firm.elce, 0)),
                "mean_days_per_attempt": str(round(firm.mean_days_per_attempt, 1)),
                "evidence": firm.evidence,
                "unmodelled": list(firm.unmodelled),
            }
        )
        log(
            f"  {firm.firm:<12}{float(firm.zero_edge_barrier_ratio):>7.3f}"
            f"{float(firm.combined_pass):>8.4f}{float(firm.expected_attempts):>10.2f}"
            f"{float(firm.expected_fee):>9,.0f}{float(firm.payout_size):>9,.0f}"
            f"{float(firm.expected_payouts):>8.3f}{float(firm.elce):>11,.0f}"
            f"  {firm.evidence}"
        )
    result["phase2_geometry"] = geometry

    # -------------------------------- PHASE 4: minimum viable edge per firm ---
    log("\nPHASE 4 - MINIMUM VIABLE EDGE: how much edge does each firm demand?\n")
    log(f"{'firm':<14}{'breakeven R':>14}{'ELCE at 0':>12}{'ELCE at +0.20R':>16}")
    mve: list[dict[str, object]] = []
    for record in records:
        breakeven, curve = minimum_viable_edge_for(
            record,
            reward_risk=REWARD,
            risk_pct=Decimal("0.005"),
            trades_per_day=3,
            paths=2000,
            steps=20,
        )
        at_zero = next((v for e, v in curve if abs(e) < Decimal("0.013")), None)
        at_high = curve[-1][1] if curve else None
        mve.append(
            {
                "firm": record.name,
                "breakeven_expectancy_r": (
                    str(round(breakeven, 4)) if breakeven else None
                ),
                "curve": [[str(round(e, 4)), str(round(v, 0))] for e, v in curve],
            }
        )
        shown = (
            f"{float(breakeven):>14.4f}" if breakeven is not None else f"{'none':>14}"
        )
        log(
            f"  {record.name:<12}{shown}"
            f"{float(at_zero) if at_zero is not None else 0:>12,.0f}"
            f"{float(at_high) if at_high is not None else 0:>16,.0f}"
        )
    result["phase4_minimum_viable_edge"] = mve

    # --------------------------- PHASE 4B: sizing under a trailing limit ---
    # `capital` documents that shrinking the bet raises the zero-edge pass
    # probability toward the barrier ratio. That was measured against a
    # FLAT drawdown. A trailing limit ratchets once per new high, and the
    # number of new highs grows with the number of trades, so the same
    # advice should reverse. This checks it, with the day limit lifted so
    # expiries cannot be mistaken for the effect.
    log("\nPHASE 4B - SIZING: does 'size down' survive a trailing drawdown?\n")
    combine = records[0].phases[0]
    log(f"{'risk/trade':>12}{'flat dd':>10}{'trailing':>10}{'expired':>10}")
    sizing: list[dict[str, object]] = []
    for risk in ("0.0025", "0.005", "0.01", "0.02"):
        prof = profile("0.00", risk=risk)
        base = replace(combine, max_days=2000, consistency_cap=None)
        flat = simulate_challenge(
            replace(base, trailing_drawdown=False), prof, paths=PATHS
        )
        trail = simulate_challenge(base, prof, paths=PATHS)
        sizing.append(
            {
                "risk_per_trade": risk,
                "pass_flat": str(round(flat.pass_probability, 4)),
                "pass_trailing": str(round(trail.pass_probability, 4)),
                "expiry_share": str(round(Decimal(trail.expired) / Decimal(PATHS), 4)),
            }
        )
        log(
            f"{risk:>12}{float(flat.pass_probability):>10.4f}"
            f"{float(trail.pass_probability):>10.4f}"
            f"{trail.expired / PATHS:>10.4f}"
        )
    result["phase4b_sizing"] = sizing

    # ------------------------------------------ PHASE 6: learning velocity ---
    log("\nPHASE 6 - LEARNING VELOCITY: what did each activity cost and buy?\n")
    history = aurum_history()
    log(f"{'activity':<34}{'days':>7}{'gain':>7}{'RE':>8}")
    velocity: list[dict[str, object]] = []
    for activity in rank_by_efficiency(history):
        velocity.append(
            {
                "activity": activity.name,
                "milestone": activity.milestone,
                "cost_days": str(activity.cost_days),
                "information_gain": str(activity.information_gain),
                "research_efficiency": str(round(activity.research_efficiency, 3)),
                "decisions_changed": activity.decisions_changed,
                "assumptions_falsified": activity.assumptions_falsified,
                "notes": activity.notes,
            }
        )
        log(
            f"  {activity.name:<32}{float(activity.cost_days):>7.1f}"
            f"{float(activity.information_gain):>7.1f}"
            f"{float(activity.research_efficiency):>8.2f}"
        )
    overall = portfolio_efficiency(history)
    wasted = wasted_fraction(history)
    log(f"\n  programme-wide RE: {float(overall):.3f} gain/day")
    log(f"  calendar on activities that changed nothing: {float(wasted):.1%}")
    result["phase6_velocity"] = velocity
    result["phase6_portfolio_efficiency"] = str(round(overall, 4))
    result["phase6_wasted_fraction"] = str(round(wasted, 4))

    # ------------------------------------ PHASE 3: edge survival registry ---
    # Ranked lexicographically by post-publication survival, then evidence
    # quality, then decay risk - never by reported return, which is the one
    # property a data-mined result always has.
    log("\nPHASE 3 - EDGE SURVIVAL: which effects have actually lasted?\n")
    log(f"{'edge':<42}{'yrs':>5}{'decay':>8}{'testable here':>15}")
    survival: list[dict[str, object]] = []
    edges = registry()
    for edge in rank_by_survival(edges):
        survival.append(
            {
                "edge": edge.name,
                "family": edge.family,
                "years_post_publication": edge.years_post_publication.value,
                "evidence_quality": edge.evidence_quality,
                "decay_risk": edge.decay_risk,
                "aurum_can_test": edge.aurum_can_test,
                "markets": edge.markets.value,
                "notes": edge.notes,
                "sources": list(edge.sources),
            }
        )
        years = edge.years_post_publication.value
        log(
            f"  {edge.name:<40}{years if years else '-':>5}{edge.decay_risk:>8}"
            f"{'yes' if edge.aurum_can_test else 'no':>15}"
        )
    here = testable_here(edges)
    log(f"\n  testable with data Aurum holds: {len(here)} of {len(edges)}")
    log("  " + "; ".join(e.name for e in here))

    # The interaction the brief predicts: an edge is only worth what a
    # venue will let you hold. Topstep's own help centre states that all
    # positions must be flat by 3:10pm CT, with no swing trading.
    intraday_only = [e for e in edges if e.family in ("momentum", "risk premium")]
    log(
        f"\n  of the {len(intraday_only)} best-surviving effects, "
        f"{sum(1 for e in intraday_only if not e.aurum_can_test)} need holding "
        "periods a flat-by-3:10pm futures account forbids"
    )
    result["phase3_edge_survival"] = survival
    result["phase3_testable_here"] = [e.name for e in here]

    # ---------------------------------------- PHASE 8: capital allocation ---
    log("\nPHASE 8 - CAPITAL ALLOCATION: concentrate or spread?\n")
    allocations: list[dict[str, object]] = []
    for budget in (Decimal(1000), Decimal(5000)):
        for cap in (Decimal(1), Decimal("0.60")):
            plan = allocate(ranked, budget=budget, max_share=cap)
            allocations.append(
                {
                    "budget": str(budget),
                    "max_share": str(cap),
                    "expected_value": str(round(plan.expected_value, 0)),
                    "concentration": str(round(plan.concentration, 3)),
                    "slices": [
                        {
                            "firm": s.firm,
                            "accounts": s.accounts,
                            "outlay": str(round(s.outlay, 0)),
                            "expected_value": str(round(s.expected_value, 0)),
                        }
                        for s in plan.slices
                    ],
                    "rationale": plan.rationale,
                }
            )
            log(f"  budget ${budget}, cap {cap}: {plan.rationale}")
    result["phase8_allocation"] = allocations

    # ------------------------------------------- PHASE 9: falsification ---
    log("\nPHASE 9 - FALSIFICATION: what would overturn the ranking?\n")
    log(f"{'perturbation':<46}{'firm':<14}{'ELCE':>11}")
    falsification: list[dict[str, object]] = []
    topstep = records[0]
    for label, prof in (
        ("base: zero edge, 0.5% risk, 3 trades/day", zero),
        ("edge +0.05 R", profile("0.05")),
        ("edge +0.10 R", profile("0.10")),
        ("edge -0.03 R", profile("-0.03")),
        ("risk 0.25% per trade", profile("0.00", risk="0.0025")),
        ("risk 1.00% per trade", profile("0.00", risk="0.01")),
        ("12 trades per day at 0.25%", profile("0.00", tpd=12, risk="0.0025")),
    ):
        priced = price_firm(topstep, prof, paths=PATHS)
        falsification.append(
            {
                "perturbation": label,
                "firm": priced.firm,
                "combined_pass": str(round(priced.combined_pass, 4)),
                "elce": str(round(priced.elce, 0)),
            }
        )
        log(f"  {label:<44}{priced.firm:<14}{float(priced.elce):>11,.0f}")
    result["phase9_falsification"] = falsification

    # ----------------------------- PHASE 9B: structural falsification ---
    # The ranking is only as good as the terms behind it, and the
    # top-ranked firm has the weakest evidence in the file. These are the
    # specific assumptions whose failure would reorder it.
    log("\nPHASE 9B - STRUCTURAL: which sourced terms is the ranking resting on?\n")
    log(f"{'assumption removed':<46}{'firm':<14}{'ELCE':>11}{'delta':>11}")
    structural: list[dict[str, object]] = []
    baseline = {p.firm: p.elce for p in ranked}

    ftmo = records[2]
    no_refund = replace(ftmo, fees=replace(ftmo.fees, refunded_on_pass=False))
    topstep_rec = records[0]
    tighter = replace(
        topstep_rec,
        phases=(replace(topstep_rec.phases[0], consistency_cap=Decimal("0.50")),),
    )
    apex_rec = records[1]
    uncapped = replace(apex_rec, payouts=replace(apex_rec.payouts, max_payouts=None))
    no_payout_cap = replace(
        topstep_rec,
        payouts=replace(
            topstep_rec.payouts, per_payout_cap=None, balance_fraction_cap=None
        ),
    )

    for label, record in (
        ("FTMO fee refund is not real", no_refund),
        ("Topstep consistency is 50% not 55%", tighter),
        ("Apex payout count is not capped at 6", uncapped),
        ("Topstep payout caps do not exist (P351's model)", no_payout_cap),
    ):
        priced = price_firm(record, zero, paths=PATHS)
        delta = priced.elce - baseline.get(priced.firm, Decimal(0))
        structural.append(
            {
                "assumption_removed": label,
                "firm": priced.firm,
                "elce": str(round(priced.elce, 0)),
                "delta": str(round(delta, 0)),
            }
        )
        log(
            f"  {label:<44}{priced.firm:<14}{float(priced.elce):>11,.0f}"
            f"{float(delta):>+11,.0f}"
        )
    result["phase9b_structural"] = structural

    # The payout-cycle target is the largest *unsourced* lever in the
    # model. None of these firms gates a payout on a profit percentage -
    # they gate on qualifying days - so the cycle target is a modelling
    # choice standing in for a rule that does not exist in that shape.
    # If the ranking moves with it, the ranking is partly an artifact.
    log("\nPHASE 9C - THE UNSOURCED LEVER: how much rests on the cycle target?\n")
    log(f"{'cycle target':<16}" + "".join(f"{r.name:>16}" for r in records))
    cycle_sweep: list[dict[str, object]] = []
    for target in ("0.01", "0.02", "0.03", "0.05", "0.08"):
        row: dict[str, object] = {"payout_cycle_target_pct": target}
        cells = []
        for record in records:
            moved = replace(
                record,
                funded=replace(record.funded, profit_target_pct=Decimal(target)),
            )
            priced = price_firm(moved, zero, paths=PATHS)
            row[record.name] = str(round(priced.elce, 0))
            cells.append(f"{float(priced.elce):>16,.0f}")
        cycle_sweep.append(row)
        log(f"  {target:<14}" + "".join(cells))
    result["phase9c_cycle_target"] = cycle_sweep

    result["provenance"] = [
        "All firm terms retrieved from the web on 2026-09-20 and graded by "
        "retrieval, not plausibility: VENDOR_PUBLISHED only where read from "
        "the firm's own help centre, ASSUMED where read from an aggregator.",
        "Nothing here is graded MEASURED. Aurum has not opened an account at "
        "any of these firms, so no term has been verified against reality.",
        "Aggregator sites were observed contradicting each other and the "
        "primary source during retrieval, notably on Topstep's consistency "
        "denominator (profit target vs total net profit).",
        "Dollar parameters for Topstep and Apex come from aggregators; only "
        "the consistency and payout mechanics were read from primary pages.",
        "Every FirmRecord declares the rules it does NOT model. Each of them "
        "can only reduce the ELCE reported.",
    ]
    result["seconds"] = round(time.time() - started, 1)
    target = OUT / "geometry.json"
    target.write_text(json.dumps(result, indent=1))
    log(f"\nwrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
