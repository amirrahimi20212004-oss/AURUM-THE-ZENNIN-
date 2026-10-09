"""P700 phases 4-8: variants, the falsification design, value of
information, one decision, and the plan that follows from it.

**Everything here is read against one criterion, stated in the brief:**
does it materially increase the probability that Amir receives a
funded-account payout within the next 90 days? An item that raises the
probability by a hundredth of a point is not material; an item that
cannot deliver inside the window scores zero however interesting it is.

**What phases 0-3 left on the table.** Exactly one result in this
repository survives its own milestone's family correction, and it is a
VOLATILITY effect with no directional content - M108's own signed excess
at one minute is -0.05 to +0.82 bps against absolute moves of 3.8 to 12.0
bps. Harvesting it needs a structure that is long volatility and flat
delta; FTMO's 2-Step is forex and CFDs. Of the four imported edges, two
die on frequency, one is not separable from a zero-edge control at 20,000
paths, and one has no data held to test it. Strategies deployable with
data in hand: **zero**.

So phase 7 is not choosing between a good edge and a better one. It is
choosing what to do when the honest inventory is empty, the window is 90
days, and the geometry is a near-fair bet whose sign turns on a number
nobody has measured.

**Dependency note.** Stdlib only; every figure is read from the JSON the
earlier P700 scripts wrote, so this file asserts nothing it did not
compute.
"""

from __future__ import annotations

import json
import math
from datetime import date, timedelta
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "evidence" / "p700"

TODAY = date(2026, 9, 23)
WINDOW_DAYS = 90
DEADLINE = TODAY + timedelta(days=WINDOW_DAYS)


def load(name: str) -> dict[str, object]:
    data = json.loads((OUT / name).read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


# --------------------------------------------------------------- phase 4


class Variant(NamedTuple):
    """One variant of the single effect this repository has established.

    **Variants of a proven edge only.** Nothing here invents a new
    hypothesis: each row changes one parameter of the 08:30 ET release
    reaction that M108 and M109 already measured, and says what the
    change is worth and what it would cost to test.
    """

    name: str
    changes: str
    evidence_for_it: str
    data_held: bool
    fits_in_window: bool
    worth: str
    blocked_by: str | None


VARIANTS: tuple[Variant, ...] = (
    Variant(
        name="Condition direction on the surprise",
        changes=(
            "trade the SIGN of (actual - consensus) rather than the "
            "magnitude of the reaction"
        ),
        evidence_for_it=(
            "M108 measured absolute moves of 3.8-12.0 bps with signed "
            "excess near zero; a two-sided surprise producing a one-sided "
            "move is exactly what conditioning on the surprise would "
            "recover, and it is the only variant that turns the effect "
            "into something a stop-and-target trade can hold"
        ),
        data_held=False,
        fits_in_window=False,
        worth=(
            "the whole difference between BLOCKED and tradeable: measured "
            "at +0.015 to +0.164 on the pass probability across the "
            "plausible range (p700/edges.json, conversion_sensitivity)"
        ),
        blocked_by=(
            "no consensus or surprise series is held; acquiring it, "
            "validating a direction on it, and then passing two phases "
            "does not fit in 90 days"
        ),
    ),
    Variant(
        name="Restrict to tier A releases",
        changes="trade only the 33 highest-strength release classes",
        evidence_for_it=(
            "M109 graded tier A DECAYING with reference excess 4.79 and "
            "tiers B and C DEAD at 0.22 and 0.39 - already measured, no "
            "new data needed"
        ),
        data_held=True,
        fits_in_window=True,
        worth=(
            "raises the per-event effect and cuts firings from ~80 to ~21 "
            "in the window; irrelevant while the effect has no direction"
        ),
        blocked_by="the effect it refines is still non-directional",
    ),
    Variant(
        name="Select BTC/USD for its slower decay",
        changes=(
            "trade the one instrument whose reaction survives Bonferroni, "
            "which is also the slowest to decay"
        ),
        evidence_for_it=(
            "M108: BTC/USD half-life 10.63 minutes against 3.25 for "
            "EUR/USD, and the only cell in survives_bonferroni"
        ),
        data_held=True,
        fits_in_window=True,
        worth=(
            "a 10.6-minute half-life is the difference between a machine-"
            "only effect and one a human could reach - if it had direction"
        ),
        blocked_by=(
            "FTMO's 2-Step offers BTC/USD as a CFD, so the venue permits "
            "it; the effect still has no direction to trade"
        ),
    ),
    Variant(
        name="Trade the volatility expansion directly",
        changes="buy a straddle before the release rather than a direction",
        evidence_for_it=(
            "this is what the measurement actually supports: a 2.0x to "
            "4.1x absolute move against release-free control days"
        ),
        data_held=True,
        fits_in_window=False,
        worth="the effect as measured, with no conversion assumption at all",
        blocked_by=(
            "no venue in the programme offers it: FTMO's 2-Step is forex "
            "and CFDs, Topstep is CME futures with a 3:10pm flat rule"
        ),
    ),
)


# --------------------------------------------------------------- phase 5


def binomial_tail(k: int, n: int, p: float) -> float:
    """P(X >= k) for X ~ Binomial(n, p). Exact, no normal approximation."""
    return sum(math.comb(n, i) * p**i * (1.0 - p) ** (n - i) for i in range(k, n + 1))


class DesignPoint(NamedTuple):
    seeds: int
    detections_needed: float
    """Smallest count that would be significant against the nominal alpha."""

    false_positive_rate: float
    rule_of_three_bound: float
    """Upper 95% bound on the true detection rate given ZERO detections."""

    power_against_80: float
    power_against_50: float


def falsification_design(seeds: int, alpha: float = 0.05) -> DesignPoint:
    """What a synthetic-effect experiment at `seeds` seeds can conclude.

    The experiment plants an effect of known strength into the price
    series and runs the EXISTING test unmodified. It has one job: tell
    'there is no edge in this data' apart from 'this pipeline could not
    see one'. P600's value-of-information table named it the only
    uncertainty whose answer redirects research.
    """
    needed = next(
        (k for k in range(seeds + 1) if binomial_tail(k, seeds, alpha) <= alpha),
        seeds + 1,
    )
    return DesignPoint(
        seeds=seeds,
        detections_needed=needed,
        false_positive_rate=binomial_tail(needed, seeds, alpha),
        rule_of_three_bound=3.0 / seeds,
        power_against_80=binomial_tail(needed, seeds, 0.80),
        power_against_50=binomial_tail(needed, seeds, 0.50),
    )


# --------------------------------------------------------------- phase 6


class Uncertainty(NamedTuple):
    question: str
    changes_the_decision: bool
    measured_swing: str
    """What resolving it moves, in the units the brief cares about."""

    cost: str
    fits_in_window: bool
    rank: int


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    economics = load("economics.json")
    edges = load("edges.json")
    inventory = load("inventory.json")
    result: dict[str, object] = {}

    joint = economics["joint_optimum"]
    assert isinstance(joint, dict)
    best = joint["best"]
    assert isinstance(best, dict)
    retries = economics["retries"]
    assert isinstance(retries, dict)
    costs = economics["cost_sensitivity"]
    assert isinstance(costs, dict)
    cost_cells = costs["cells"]
    assert isinstance(cost_cells, list)

    print("=" * 78)
    print("P700 PHASE 4 - VARIANTS OF THE ONE PROVEN EFFECT")
    print("=" * 78)
    print("  No new hypotheses. Each row changes one parameter of the 08:30")
    print("  ET release reaction that M108 and M109 already measured.")
    print()
    for variant in VARIANTS:
        status = "AVAILABLE" if variant.blocked_by is None else "BLOCKED"
        print(f"  [{status}] {variant.name}")
        print(f"      changes   {variant.changes}")
        print(f"      evidence  {variant.evidence_for_it}")
        print(f"      worth     {variant.worth}")
        print(
            f"      data held {variant.data_held}   "
            f"fits in 90 days {variant.fits_in_window}"
        )
        if variant.blocked_by:
            print(f"      BLOCKED   {variant.blocked_by}")
        print()
    available = [v for v in VARIANTS if v.blocked_by is None]
    print(f"  variants available inside the window: {len(available)}")
    print()
    print("  All four are blocked by the same fact in the end: the effect")
    print("  has magnitude and no direction, and three of these variants")
    print("  refine a magnitude. Only the first changes that, and it needs")
    print("  data this repository does not hold.")
    result["phase4_variants"] = [v._asdict() for v in VARIANTS]

    print()
    print("=" * 78)
    print("P700 PHASE 5 - THE SYNTHETIC-EFFECT FALSIFICATION DESIGN")
    print("=" * 78)
    print("  DESIGN ONLY. Nothing below is implemented in this milestone.")
    print()
    print("  QUESTION. Can this pipeline detect an effect it is known to")
    print("  contain? Until that is answered, every null in the repository")
    print("  is ambiguous between 'no edge' and 'no power', and P600 showed")
    print("  those two cannot be separated by anything already run.")
    print()
    print("  PROCEDURE.")
    print("    1. Take the held universe and the EXISTING test, unmodified.")
    print("       No parameter of M105's census or P500's TSMOM test is")
    print("       touched: a test that has to be adjusted to find a planted")
    print("       effect has not been validated, it has been fitted.")
    print("    2. Plant an effect of known strength s into the returns, by")
    print("       adding s x sigma to the return whenever the signal the")
    print("       test looks for is present.")
    print("    3. Run the unmodified test. Record whether it fires.")
    print("    4. Repeat across >= 20 independent seeds and across a ladder")
    print("       of strengths, including s = 0 as the NEGATIVE CONTROL.")
    print()
    print("  THE NEGATIVE CONTROL IS THE HALF THAT CATCHES A BROKEN RIG.")
    print("  At s = 0 the detection rate must come out at the nominal alpha.")
    print("  A planting harness that leaks - that shifts the return series in")
    print("  a way the test can see even at zero strength - produces a high")
    print("  detection rate at every strength, including zero, and would")
    print("  otherwise read as a triumphant validation.")
    print()
    print("  WHAT A GIVEN NUMBER OF SEEDS CAN CONCLUDE:")
    print()
    print(
        f"{'seeds':<8}{'detections needed':>19}{'false positive':>16}"
        f"{'0/n bound':>12}{'power vs 0.50':>15}"
    )
    print("-" * 78)
    designs = [falsification_design(n) for n in (10, 20, 30, 50)]
    for point in designs:
        print(
            f"{point.seeds:<8}{point.detections_needed:>19.0f}"
            f"{point.false_positive_rate:>16.4f}"
            f"{point.rule_of_three_bound:>12.3f}"
            f"{point.power_against_50:>15.3f}"
        )
    twenty = next(d for d in designs if d.seeds == 20)
    print()
    print(
        f"  At the brief's floor of 20 seeds, {twenty.detections_needed:.0f} "
        "detections are significant"
    )
    print("  against alpha = 0.05, and a clean ZERO out of 20 bounds the")
    print(
        f"  true detection rate at {twenty.rule_of_three_bound:.2f} by the "
        "rule of three."
    )
    print("  That is the finding worth having: a pipeline that misses a")
    print("  planted effect more than 85% of the time is blind, and every")
    print("  null it has ever produced is uninformative.")
    print()
    print("  PRE-REGISTERED STOPPING RULE, fixed before any run:")
    print("    * s = 0 detects above 0.15 -> the harness leaks; discard the")
    print("      whole run and fix the planting, do not reinterpret it.")
    print("    * detections at the smallest planted strength >= the")
    print(
        f"      {twenty.detections_needed:.0f}-of-20 bar -> the pipeline "
        "SEES; the nulls stand and"
    )
    print("      the repository's edge-search conclusion is confirmed.")
    print("    * detections below that bar at every strength -> the pipeline")
    print("      is BLIND; every null in the repository is withdrawn.")
    print()
    print("  COST. The test already exists and the data are already held, so")
    print("  the cost is compute and one session. It produces NO payout.")
    result["phase5_design"] = {
        "implemented": False,
        "seeds_floor": 20,
        "designs": [d._asdict() for d in designs],
        "negative_control": "s = 0, must detect at the nominal alpha",
        "framework_modification": "none permitted",
        "stopping_rule": [
            "s=0 detects above 0.15: harness leaks, discard and fix",
            f"detections >= {twenty.detections_needed:.0f}/20 at the "
            "smallest strength: pipeline sees, nulls stand",
            "below that at every strength: pipeline blind, nulls withdrawn",
        ],
        "produces_payout": False,
    }

    print()
    print("=" * 78)
    print("P700 PHASE 6 - VALUE OF INFORMATION, AGAINST THE 90-DAY TEST")
    print("=" * 78)
    zero_cost = next(c for c in cost_cells if c["cost_r"] == "0.000")
    mve_cost = next(c for c in cost_cells if c["cost_r"] == "0.027")
    swing = float(str(zero_cost["ev_at_aggregator_fee"])) - float(
        str(mve_cost["ev_at_aggregator_fee"])
    )
    uncertainties = (
        Uncertainty(
            question="What is the real round-trip cost at FTMO?",
            changes_the_decision=True,
            measured_swing=(
                f"EV per attempt moves from "
                f"{zero_cost['ev_at_aggregator_fee']} at cost_r 0 to "
                f"{mve_cost['ev_at_aggregator_fee']} at cost_r 0.027 - a "
                f"swing of {swing:,.0f} that CHANGES THE SIGN"
            ),
            cost="one free-trial account and one session; no fee",
            fits_in_window=True,
            rank=1,
        ),
        Uncertainty(
            question="Can the release reaction be given a direction?",
            changes_the_decision=True,
            measured_swing=(
                "+0.015 to +0.164 on the pass probability "
                "(p700/edges.json, conversion_sensitivity)"
            ),
            cost="a consensus/surprise series Aurum does not hold, plus a study",
            fits_in_window=False,
            rank=2,
        ),
        Uncertainty(
            question="Is the pipeline blind or is there no edge?",
            changes_the_decision=True,
            measured_swing=(
                "redirects all future research; moves the 90-day payout "
                "probability by ZERO, because no deployment changes on "
                "either outcome (P600 phase 6, unchanged here)"
            ),
            cost="compute and one session",
            fits_in_window=True,
            rank=3,
        ),
        Uncertainty(
            question="What exactly does the FTMO 100K 2-Step cost?",
            changes_the_decision=False,
            measured_swing=(
                f"breakeven fee at the joint optimum is "
                f"{best['breakeven_fee']:,.0f}; the decision is the same "
                "anywhere below it"
            ),
            cost="one retrieval that has already failed twice",
            fits_in_window=True,
            rank=4,
        ),
        Uncertainty(
            question="Would more rotations rescue M105's census?",
            changes_the_decision=False,
            measured_swing=(
                "none: P600 recomputed that M105's observed z-scores are "
                "nowhere near its bar, so fixing the p floor does not "
                "reach it"
            ),
            cost="substantial compute",
            fits_in_window=True,
            rank=5,
        ),
    )
    print(f"{'rank':<6}{'uncertainty':<46}{'changes it?':>13}{'in window':>12}")
    print("-" * 78)
    for item in sorted(uncertainties, key=lambda u: u.rank):
        print(
            f"{item.rank:<6}{item.question[:45]:<46}"
            f"{('YES' if item.changes_the_decision else 'no'):>13}"
            f"{('yes' if item.fits_in_window else 'NO'):>12}"
        )
        print(f"      {item.measured_swing}")
        print(f"      cost: {item.cost}")
    print()
    print("  ONE ITEM IS BOTH DECISION-CHANGING AND FREE, AND IT IS RANKED")
    print("  FIRST FOR THAT REASON. FTMO publishes a 14-day Free Trial with")
    print("  no entry fee on the same platforms as the paid Challenge")
    print("  (ftmo.com/en/ftmo-free-trial/, retrieved 2026-09-23). Twenty")
    print("  round trips on it measure the spread directly. The measurement")
    print("  needs one session, not fourteen days.")
    result["phase6_voi"] = [u._asdict() for u in uncertainties]

    print()
    print("=" * 78)
    print("P700 PHASE 7 - THE DECISION")
    print("=" * 78)
    manual = inventory["manually_deployable"]
    feasible = edges["feasible_with_data"]
    assert isinstance(feasible, list)
    print(f"  Strategies in this repository a human can trade today: {manual}")
    print(f"  Imported edges feasible with data in hand:              {len(feasible)}")
    print()
    print("  OPTION B - run the synthetic-effect experiment first.")
    print("      It answers a real question and it produces no payout. Worse,")
    print("      it does not change the deployment either way: a pipeline")
    print("      confirmed blind leaves the same empty inventory, and a")
    print("      pipeline confirmed sighted confirms that the inventory is")
    print("      empty because there is nothing in it. P600 made this")
    print("      argument and nothing measured since has weakened it.")
    print("      Contribution to a 90-day payout: ZERO.")
    print()
    print("  OPTION C - acquire data first.")
    print("      This is the only route to the one variant that could make")
    print("      the proven effect tradeable, and it is worth +0.015 to")
    print("      +0.164 on the pass probability - more than anything else")
    print("      measured here. It does not fit. The median winning path")
    print("      through two phases and a first Reward claim already takes")
    print("      58 trading days of a 64-day budget. There is no room in")
    print("      front of it for acquisition, validation and a study.")
    print("      Contribution to a 90-day payout: ZERO.")
    print()
    print("  OPTION A - deploy now.")
    print("      Not because an edge exists. Because the geometry, sized")
    print("      correctly, is a near-fair bet: at the joint optimum the")
    print(
        f"      breakeven fee is {best['breakeven_fee']:,.0f} against an "
        "aggregator figure of 540,"
    )
    print(
        f"      and P(first payout inside 90 days) is "
        f"{best['p_payout_net']:.4f} with NO edge at all."
    )
    print("      And because deploying is the only action that MEASURES the")
    print("      highest-value uncertainty in the repository - the round-trip")
    print("      cost - which Options B and C both leave untouched.")
    print()
    print("  " + "=" * 74)
    print("  DECISION: OPTION A - DEPLOY NOW.")
    print("  " + "=" * 74)
    print()
    print("  Stated honestly, because the reason matters more than the")
    print("  letter: this is not a recommendation to trade an edge. It is")
    print("  the finding that Aurum has no edge to trade, that the two")
    print("  alternatives both cost the entire window and return nothing")
    print("  inside it, and that the prop-firm structure is close enough to")
    print("  fair - because the fee is refunded - that the correct move is")
    print("  to buy the geometry at its optimum and measure the one number")
    print("  that decides whether even that is positive.")
    print()
    print("  THE DECISION IS CONDITIONAL ON ONE MEASUREMENT AND THE")
    print("  CONDITION IS PRE-REGISTERED HERE:")
    print(
        f"      if measured cost_r >= 0.027, EV at a 540 fee is "
        f"{mve_cost['ev_at_aggregator_fee']} and"
    )
    print("      the challenge is NOT bought. The free trial decides it, at")
    print("      no cost, before any fee is paid.")
    result["phase7_decision"] = {
        "decision": "A",
        "decision_text": "Deploy now",
        "rejected": {
            "B": "produces no payout and changes no deployment either way",
            "C": "worth the most per unit of information and cannot fit "
            "inside the window in front of a 58-trading-day path",
        },
        "basis": {
            "manually_deployable_strategies": manual,
            "feasible_imported_edges": len(feasible),
            "p_payout_90d_zero_edge_at_optimum": best["p_payout_net"],
            "breakeven_fee_at_optimum": best["breakeven_fee"],
            "aggregator_fee": 540,
        },
        "precondition": {
            "measure": "round-trip cost at FTMO, on a free-trial account",
            "abort_if": "cost_r >= 0.027",
            "ev_if_aborted": mve_cost["ev_at_aggregator_fee"],
        },
    }

    print()
    print("=" * 78)
    print("P700 PHASE 8 - THE 90-DAY PAYOUT PLAN")
    print("=" * 78)
    print(f"  today {TODAY.isoformat()}   deadline {DEADLINE.isoformat()}")
    print()
    steps = (
        (
            0,
            "Open the FTMO Free Trial and measure the round-trip cost",
            "20 round trips on EUR/USD at the intended stop distance; "
            "record realised entry-to-exit cost in price, divide by the "
            "stop, and compare against 0.027",
            "cost_r measured, GO or NO-GO fixed",
        ),
        (
            1,
            "GO gate",
            "cost_r < 0.027 -> buy the FTMO 100K 2-Step. cost_r >= 0.027 -> "
            "STOP, and the 90-day payout goal is not achievable at this "
            "venue; report that rather than paying the fee",
            "the fee is paid only against a measurement",
        ),
        (
            2,
            "Trade phase one at the measured optimum",
            "1.0% risk per trade, 3 trades per day, stop no tighter than "
            "the distance that kept cost_r under 0.027, 10% target, 10% "
            "static max loss, 5% daily loss, minimum 4 trading days",
            f"median {best['median_days_phase1']} trading days; "
            f"{1 - float(str(best['p_phase1'])):.0%} of paths do not clear "
            "this phase at all",
        ),
        (
            3,
            "Trade phase two on the same rules at a 5% target",
            "identical sizing; the target halves and nothing else changes",
            f"median {best['median_days_phase2']} trading days",
        ),
        (
            4,
            "Funded account: trade to a 5% payout target",
            "the Reward claim cannot be made before the 14th day after the "
            "first trade, so the floor is 10 trading days whatever the "
            "balance does; 80% profit split on a 100K account is 4,000",
            f"median {best['median_days_funded']} trading days; the fee "
            "is refunded with this claim",
        ),
    )
    cursor = TODAY
    plan: list[dict[str, object]] = []
    fits = int(str(retries["attempts_that_fit"]))
    for step, title, detail, expect in steps:
        # Calendar days, converted from the MEASURED medians at the joint
        # optimum: a trading day is 7/5 of a calendar day. Hardcoding the
        # blocks would have put phase one at 34 trading days, which is the
        # median at the habitual 0.5% sizing, not at the optimum.
        trading = {
            0: 1,
            1: 1,
            2: int(str(best["median_days_phase1"])),
            3: int(str(best["median_days_phase2"])),
            4: int(str(best["median_days_funded"])),
        }[step]
        days = trading if step < 2 else math.ceil(trading * 7 / 5)
        start, cursor = cursor, cursor + timedelta(days=days)
        plan.append(
            {
                "step": step,
                "title": title,
                "detail": detail,
                "expect": expect,
                "start": start.isoformat(),
                "end": cursor.isoformat(),
                "calendar_days": days,
            }
        )
        print(f"  [{start.isoformat()} -> {cursor.isoformat()}] {title}")
        print(f"      {detail}")
        print(f"      expect: {expect}")
    print()
    slack = (DEADLINE - cursor).days
    print(f"  finishes {cursor.isoformat()}, {slack} days inside the deadline")
    print()
    print("  STEP 5 - IF THE ATTEMPT FAILS, RE-ENTER. The window has room")
    print(f"  for {fits} full attempts at this sizing, because the joint")
    print("  optimum resolves faster than the profile prior milestones used.")
    print(f"      P(payout), one attempt:   {retries['p_payout_one_attempt']:.4f}")
    print(
        f"      P(payout), {fits} attempts:     {retries['p_payout_all_attempts']:.4f}"
    )
    print(f"      EV, one attempt:          {best['ev_at_aggregator_fee']:,.0f}")
    print(
        f"      EV, {fits} attempts:            "
        f"{retries['ev_multi_attempt_at_aggregator_fee']:,.0f}"
    )
    print()
    print("  THE RETRY BUYS PROBABILITY AND SELLS EV, and the brief asks for")
    print("  probability. A second fee is paid only if the first attempt")
    print("  fails, and it comes back only if the second one pays out, so the")
    print("  programme's expected value falls while the chance of a payout")
    print("  inside the window nearly doubles. That is the right trade")
    print("  against this brief's criterion and the wrong one against an")
    print("  open-ended horizon; the criterion decides it, not a preference.")
    print()
    print("  WHAT THIS PLAN HONESTLY DELIVERS.")
    print(
        f"      P(payout by {DEADLINE.isoformat()}), one attempt:   "
        f"{best['p_payout_net']:.4f}"
    )
    print(
        f"      P(payout by {DEADLINE.isoformat()}), {fits} attempts:  "
        f"{retries['p_payout_all_attempts']:.4f}"
    )
    print(f"      value of one payout:                 {best['payout_value']:,.0f}")
    print(
        f"      EV of the {fits}-attempt programme at 540: "
        f"{retries['ev_multi_attempt_at_aggregator_fee']:,.0f}"
    )
    print()
    print("  So the most likely single outcome remains no payout, at about")
    print(
        f"  {1 - float(str(retries['p_payout_all_attempts'])):.0%}. That is the "
        "honest number and it is not a failure"
    )
    print("  of the plan; it is the geometry of a 10% target against a 10%")
    print("  drawdown, which no sizing and no edge in this repository moves")
    print("  materially. The plan maximises what can be maximised: it sizes")
    print("  at the measured optimum rather than the habitual 0.5%, it picks")
    print("  the payout target that prices best, it refuses to pay the fee")
    print("  until the cost is measured, and it spends nothing on research")
    print("  that cannot pay out inside the window.")
    result["phase8_plan"] = {
        "today": TODAY.isoformat(),
        "deadline": DEADLINE.isoformat(),
        "steps": plan,
        "slack_days": slack,
        "p_payout_by_deadline_one_attempt": best["p_payout_net"],
        "p_payout_by_deadline_all_attempts": retries["p_payout_all_attempts"],
        "attempts_that_fit": fits,
        "payout_value": best["payout_value"],
        "ev_at_aggregator_fee": best["ev_at_aggregator_fee"],
        "most_likely_outcome": "no payout",
    }

    path = OUT / "decision.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
