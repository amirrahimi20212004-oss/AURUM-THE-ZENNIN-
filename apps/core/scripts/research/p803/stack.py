"""P803 phases 6-8: the market-state allocation, the gap, and one stack.

**The brief asks for a primary, a backup and an avoid strategy per market
state.** That table can be written. Whether it should be ACTED on is a
different question, and this file answers both rather than only the
first.

Two measurements from earlier in this milestone bound it:

* `portfolio.py` measured that diversification is worth a real amount at
  low correlation and almost nothing at high correlation.
* `coverage.py` measured that the strategies genuinely independent of the
  ORB are exactly the ones that fail the venue or frequency screen - not
  by coincidence, but because they differ from it BY trading different
  instruments at different horizons, which is what makes them
  unavailable.

So the allocation table below is populated where evidence supports it and
left UNKNOWN where it does not, and the deployment stack that follows has
one live tier and two contingency tiers rather than three live ones.

**Dependency note.** Stdlib plus the JSON the other P803 and P802 scripts
wrote.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal, NamedTuple

ROOT = Path(__file__).resolve().parents[5]
EV = ROOT / "docs" / "evidence"
OUT = EV / "p803"

Confidence = Literal["DOCUMENTED", "INFERRED", "UNKNOWN"]


class Allocation(NamedTuple):
    state: str
    primary: str
    backup: str
    avoid: str
    confidence: Confidence
    basis: str


ALLOCATIONS: tuple[Allocation, ...] = (
    Allocation(
        state="Trending + high volatility",
        primary="5-minute ORB",
        backup="stand down",
        avoid="cross-sectional momentum",
        confidence="DOCUMENTED",
        basis=(
            "the ORB's own paper measures +0.38 R above 3,000% relative "
            "volume against -0.02 R below 100%; Daniel & Moskowitz (2016) "
            "measure momentum crashes when market volatility is high"
        ),
    ),
    Allocation(
        state="Trending + low volatility",
        primary="5-minute ORB",
        backup="stand down",
        avoid="none identified",
        confidence="INFERRED",
        basis=(
            "the ORB is the only deployable rule; low volatility is the "
            "weaker half of its one documented conditional"
        ),
    ),
    Allocation(
        state="Range bound + high volatility",
        primary="5-minute ORB, reduced size",
        backup="stand down",
        avoid="none identified",
        confidence="INFERRED",
        basis=(
            "a range day closes inside the opening range, which is where "
            "the ORB's stop sits; the mechanism implies it and no paper "
            "measures the conditional"
        ),
    ),
    Allocation(
        state="Range bound + low volatility",
        primary="stand down",
        backup="none",
        avoid="5-minute ORB",
        confidence="INFERRED",
        basis=(
            "the only state where the single deployable strategy's own "
            "mechanism argues against trading it, and nothing else is "
            "available to replace it"
        ),
    ),
    Allocation(
        state="Gap up / gap down",
        primary="5-minute ORB",
        backup="stand down",
        avoid="none identified",
        confidence="UNKNOWN",
        basis=(
            "the ORB takes the gap's direction by construction. No source "
            "measures gap days separately, and 'opening drive continuation' "
            "is the same rule under another name with no paper behind it"
        ),
    ),
    Allocation(
        state="Scheduled macro release day",
        primary="5-minute ORB",
        backup="stand down",
        avoid="none identified",
        confidence="DOCUMENTED",
        basis=(
            "Gao et al. (2018) measure intraday momentum stronger on major "
            "release days. Aurum's own release effect is NOT a substitute: "
            "M108 measured its signed excess at essentially zero"
        ),
    ),
    Allocation(
        state="Compression day",
        primary="5-minute ORB",
        backup="stand down",
        avoid="none identified",
        confidence="UNKNOWN",
        basis=(
            "'volatility compression breakout' is folklore: no "
            "peer-reviewed measurement was located, and structurally it is "
            "the ORB again"
        ),
    ),
    Allocation(
        state="Expansion day",
        primary="5-minute ORB",
        backup="market intraday momentum",
        avoid="none identified",
        confidence="DOCUMENTED",
        basis=(
            "Gao et al. (2018) measure intraday momentum stronger on higher "
            "volume days; it is the one named backup with a paper, and it "
            "is NOT executable as written -- no stop, no sizing rule"
        ),
    ),
)


class Gap(NamedTuple):
    rank: int
    item: str
    state: str
    impact: str
    basis: str


GAPS: tuple[Gap, ...] = (
    Gap(
        rank=1,
        item="Validate the ORB on the held universe",
        state="TESTABLE NOW",
        impact="0.2658 in payout probability (P802's replication sweep)",
        basis=(
            "P802 measured 99.7% power from 13 held instruments at M105's "
            "effective N of 9.25. It is the decision P802 already took and "
            "nothing in P803 displaces it"
        ),
    ),
    Gap(
        rank=2,
        item="Measured round-trip cost on MNQ",
        state="MISSING",
        impact="0.6922 to 0.7990 across plausible stop widths (P802)",
        basis=(
            "the ORB's stop IS the opening range, so its width is given "
            "rather than chosen, and the cost follows from it"
        ),
    ),
    Gap(
        rank=3,
        item="Return series for any second deployable strategy",
        state="MISSING, AND THE BLOCKER IS NOT DATA",
        impact=(
            "up to +0.14 on payout probability at zero correlation "
            "(P803 phase 5) -- and unreachable"
        ),
        basis=(
            "correlation cannot be measured without two deployable "
            "strategies, and P802's screens returned one. Acquiring the "
            "series would not help: the constraint is that nothing else "
            "passes the venue and frequency screens"
        ),
    ),
    Gap(
        rank=4,
        item="A stop and sizing rule for market intraday momentum",
        state="MISSING FROM THE LITERATURE",
        impact=(
            "it is the only named backup with a paper behind it; without "
            "those two rules it cannot be traded in a prop account at all"
        ),
        basis="Gao et al. (2018) report significance, not a trade spec",
    ),
    Gap(
        rank=5,
        item="Peer-reviewed replication of the ORB",
        state="MISSING",
        impact="would move it from MODERATE to STRONG; changes no action",
        basis=(
            "the one located replication is not peer-reviewed and does not "
            "reproduce the paper in-sample"
        ),
    ),
)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    portfolio = json.loads((OUT / "portfolio.json").read_text(encoding="utf-8"))
    coverage = json.loads((OUT / "coverage.json").read_text(encoding="utf-8"))
    result: dict[str, object] = {}
    grid = portfolio["portfolio_grid"]

    print("=" * 96)
    print("P803 PHASE 5 - WHAT THE PORTFOLIO IS WORTH, AND WHY IT IS")
    print("UNREACHABLE")
    print("=" * 96)
    solo = float(str(grid["solo"]))
    best = grid["best_portfolio"]
    print(f"  ORB alone:        {solo:.4f}")
    print(
        f"  best portfolio:   {float(str(best['p_payout_budget'])):.4f} "
        f"at N={best['count']}, rho={best['rho']}"
    )
    print(
        f"  gain:             {float(str(grid['gain'])):+.4f}  "
        f"(two-sigma band {float(str(grid['two_sigma_band'])):.4f}, "
        f"{'resolvable' if grid['resolvable'] else 'NOT resolvable'})"
    )
    print()
    print("  Diversification helps here for the reason P802's shape test")
    print("  predicted: it pushes toward LOWER variance at the same drift,")
    print("  and at a positive expectancy the low-variance shape wins a")
    print("  barrier race. At high correlation the gain disappears, which is")
    print("  the same statement in reverse.")
    print()
    funnel = coverage["candidate_funnel"]
    correlation = coverage["phase4_correlation"]
    print("  AND THERE IS NOTHING TO DIVERSIFY INTO. P802's screens returned")
    print(
        f"  {funnel['deployable']} deployable strateg(ies). The brief's "
        f"{correlation['named_strategies']} named candidates"
    )
    print(
        f"  contain about {correlation['distinct_edges']} distinct edges "
        "once renames collapse, and every"
    )
    print("  pair that is genuinely independent of the ORB has at least one")
    print("  member that fails the venue or frequency screen.")
    print()
    dilution = portfolio["dilution"]
    print("=" * 96)
    print("AND THE HEADLINE DOES NOT SURVIVE DILUTION, WHICH IS THE REAL")
    print("FINDING")
    print("=" * 96)
    print("  The sweep above gave every leg the ORB's own +0.13 R. That is")
    print("  not the realistic case: you add strategies BECAUSE the good one")
    print("  is already in, so the additions are weaker by construction.")
    print()
    print(f"{'N':>4}{'others R':>11}{'book R':>10}{'P(any)':>10}{'vs solo':>10}")
    print("-" * 96)
    for cell in dilution["cells"]:
        print(
            f"{int(str(cell['count'])):>4}"
            f"{float(str(cell['others_expectancy_r'])):>11.2f}"
            f"{float(str(cell['book_expectancy_r'])):>10.4f}"
            f"{float(str(cell['p_payout_budget'])):>10.4f}"
            f"{float(str(cell['vs_solo'])):>+10.4f}"
        )
    # Derived here rather than read, so this file works against a
    # portfolio.json written before the field existed.
    orb_expectancy = float(str(grid["shape"]["expectancy_r"]))
    paying = [
        c
        for c in dilution["cells"]
        if float(str(c["vs_solo"])) > float(str(grid["two_sigma_band"]))
    ]
    lowest = (
        min(float(str(c["others_expectancy_r"])) for c in paying) if paying else None
    )
    ever_pays = lowest is not None and lowest < orb_expectancy - 1e-9
    print()
    print(f"  Dilution ever pays: {ever_pays}")
    print("  THE ONLY BOOK THAT BEATS THE SOLO STRATEGY IS THE ONE WHOSE")
    print("  ADDITIONS ARE AS GOOD AS IT IS. Every dilution loses, and it")
    print("  loses MORE the bigger the book: a +0.05 R addition is breakeven")
    print("  at three legs and costs 0.064 at five.")
    print()
    print("  So diversification here does not buy robustness. It buys")
    print("  variance reduction, and variance reduction is worth less than")
    print("  the drift it dilutes. P802's census found exactly ONE strategy")
    print("  with a computable expectancy at all -- so every candidate")
    print("  addition is weaker by an UNKNOWN amount, against a measured")
    print("  penalty for guessing wrong.")
    print()
    print("  THAT IS NOT A COINCIDENCE AND IT IS THE FINDING. A strategy is")
    print("  independent of the ORB because it trades a different instrument")
    print("  at a different horizon -- and trading a different instrument at")
    print("  a different horizon is exactly what makes it unavailable at a")
    print("  futures prop firm on a 90-day clock. The property that would")
    print("  make it useful is the property that makes it unreachable.")
    result["phase5_verdict"] = {
        "solo": solo,
        "best_portfolio": best,
        "gain": grid["gain"],
        "resolvable": grid["resolvable"],
        "deployable_strategies": funnel["deployable"],
        "distinct_edges_in_brief": correlation["distinct_edges"],
        "dilution": portfolio["dilution"],
        "dilution_ever_pays": ever_pays,
        "lowest_paying_addition_r": lowest,
        "verdict": (
            "diversification is worth a measurable amount ONLY when every "
            "member is as good as the best member; every dilution loses and "
            "loses more the bigger the book. Aurum also has nothing "
            "uncorrelated and deployable to spend it on"
        ),
    }

    print()
    print("=" * 96)
    print("P803 PHASE 6 - MARKET STATE ALLOCATION")
    print("=" * 96)
    print(f"{'state':<32}{'primary':<28}{'avoid':<24}{'conf'}")
    print("-" * 96)
    for row in ALLOCATIONS:
        print(
            f"{row.state[:31]:<32}{row.primary[:27]:<28}"
            f"{row.avoid[:23]:<24}{row.confidence}"
        )
    print()
    for row in ALLOCATIONS:
        print(f"  {row.state}")
        print(f"      primary {row.primary}   backup {row.backup}")
        print(f"      basis   {row.basis}")
    print()
    documented = sum(1 for a in ALLOCATIONS if a.confidence == "DOCUMENTED")
    same = sum(1 for a in ALLOCATIONS if a.primary.startswith("5-minute ORB"))
    print(f"  {documented} of {len(ALLOCATIONS)} states have a DOCUMENTED basis.")
    print(f"  {same} of {len(ALLOCATIONS)} name the SAME primary strategy.")
    print()
    print("  A table whose primary column is one value repeated is not an")
    print("  allocation. It is a single strategy with a size rule and one")
    print("  stand-down condition, and calling it an allocation would give")
    print("  it an authority the evidence does not support.")
    result["phase6_allocation"] = {
        "rows": [a._asdict() for a in ALLOCATIONS],
        "documented": documented,
        "states": len(ALLOCATIONS),
        "same_primary": same,
    }

    print()
    print("=" * 96)
    print("P803 PHASE 7 - MISSING DATA, RANKED BY PAYOUT IMPACT")
    print("=" * 96)
    for gap in GAPS:
        print(f"  {gap.rank}. [{gap.state}] {gap.item}")
        print(f"     impact: {gap.impact}")
        print(f"     basis:  {gap.basis}")
    print()
    print("  RANK 3 IS THE ONE THIS MILESTONE ADDS, AND ITS ENTRY IS THAT IT")
    print("  CANNOT BE BOUGHT. Every other gap here is closed by a")
    print("  measurement or a dataset. That one is closed only by a second")
    print("  strategy passing screens that no documented strategy passes.")
    result["phase7_gaps"] = [g._asdict() for g in GAPS]

    print()
    print("=" * 96)
    print("P803 PHASE 8 - THE DEPLOYMENT STACK")
    print("=" * 96)
    stack = (
        (
            1,
            "5-minute Opening Range Breakout on MNQ",
            "LIVE",
            "the only strategy of thirteen that is executable as written, "
            "offered by a ranked firm, frequent enough and directional",
        ),
        (
            2,
            "The same ORB at reduced size",
            "CONTINGENCY",
            "if tier 1 is unavailable it is because the venue or the "
            "instrument is, not because the rule failed -- so the tier-2 "
            "response is a size change, not a different strategy. There is "
            "no second strategy to promote",
        ),
        (
            3,
            "Stand down",
            "CONTINGENCY",
            "if the ORB cannot be traded at all, the measured alternative "
            "is P800's zero-edge configuration, which is the SAME "
            "instrument and firm with no signal. Nothing in the census "
            "outranks it",
        ),
    )
    for tier, name, state, why in stack:
        print(f"  TIER {tier} [{state}]  {name}")
        print(f"      {why}")
    print()
    answers = {
        "1_deploy_first": "5-minute Opening Range Breakout on MNQ",
        "2_if_first_unavailable": (
            "the same rule at reduced size. NOT a different strategy -- "
            "there is no second one that passes the screens"
        ),
        "3_if_first_two_unavailable": (
            "stand down to P800's zero-edge configuration: same instrument, "
            "same firm, no signal"
        ),
        "4_prop_firm": "FundedNext Futures Rapid Pro 50K, unchanged from P800",
        "5_market": "MNQ, CME Micro E-mini Nasdaq-100, US cash session",
        "6_conditions": (
            "trade the ORB in every state except range-bound-and-quiet, "
            "where its own mechanism argues against it. Reduce size on "
            "range days. The allocation table has one primary strategy "
            "because the census has one deployable strategy"
        ),
        "portfolio_verdict": (
            "No, on two independent measurements. (1) A portfolio helps by "
            "up to +0.14 ONLY if every member is as good as the best one; "
            "a +0.05 R addition to a +0.13 R book costs 0.064 at five legs, "
            "and P802 found exactly one strategy with a computable "
            "expectancy, so every addition is weaker by an unknown amount. "
            "(2) Even if dilution were free, the strategies uncorrelated "
            "with the ORB are uncorrelated BECAUSE they trade other "
            "instruments at other horizons, which is what makes them "
            "unavailable at a futures prop firm on a 90-day clock"
        ),
        "does_this_change_p802": (
            "No. P802 decided to VALIDATE the ORB before deploying it, and "
            "P803 finds no second strategy to validate alongside it. The "
            "decision stands unchanged"
        ),
    }
    for key, value in answers.items():
        print(f"  {key}: {value}")
    result["phase8_stack"] = {
        "tiers": [{"tier": t, "name": n, "state": s, "why": w} for t, n, s, w in stack],
        "answers": answers,
    }

    path = OUT / "stack.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
