"""P800 phases 2, 6, 7 and 8: the audit, the power answer, the value of
information, and one deployment recommendation.

**Phase 2 re-grades P700's mechanical inventory into the brief's four
classes**, and the re-grading is not cosmetic. P700 asked what survived
a family correction. The brief asks something sharper - whether a result
was UNSUPPORTED (tested with power, nothing found) or INVALIDATED (a
later test in this repository refuted it) - and two of Aurum's results
are in the second class, which no previous milestone said out loud.

**Phase 6 answers the question P600 raised and could not close.** Are
the repository's nulls evidence of absence, or evidence of no power? It
is answerable today, without running anything, because P500 MEASURED the
held universe's minimum detectable effect at 7.86%/yr. Power against any
smaller effect follows from that measurement and the same normal
approximation P600 used. The synthetic experiment is still worth
running, but for a different reason than P600 thought: not to learn the
answer, but to CHECK the power model that produces it.

**Phase 8 refuses to publish a probability at zero trading cost.** The
headline from phase 3 - 0.72 at a $500 fee budget - assumes the round
trip costs nothing. P350 put the minimum viable edge at -0.027 R and
P700 showed `cost_r = round-trip cost / stop distance`, which on a
micro future is an arithmetic question with a concrete answer. It is
computed here, and it moves the recommendation from "deploy" to "deploy
behind a stop-distance rule".

**Dependency note.** `aurum_core.capital` plus the JSON the other P800
scripts wrote. No network.
"""

from __future__ import annotations

import json
import math
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Literal, NamedTuple

from aurum_core.capital import AccountRules, TradeProfile, simulate_challenge

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "evidence" / "p800"
P700 = ROOT / "docs" / "evidence" / "p700"

TODAY = date(2026, 9, 24)
WINDOW_DAYS = 90
DEADLINE = TODAY + timedelta(days=WINDOW_DAYS)
TRADING_DAYS_IN_WINDOW = 64
PATHS = 20000
SEED = 20260924
REWARD = Decimal(2)

# P500 measured this on the held 13-instrument universe: the smallest
# annualised effect the test could detect 80% of the time.
P500_MDE_PCT_YR = 7.85757
ALPHA = 0.05

AuditClass = Literal["SUPPORTED", "UNSUPPORTED", "INCONCLUSIVE", "INVALIDATED"]


def _phi(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _ppf(p: float) -> float:
    """Inverse normal CDF by bisection. Slow and obviously correct, which
    is the right trade for a table of four numbers."""
    low, high = -10.0, 10.0
    for _ in range(200):
        mid = (low + high) / 2.0
        if _phi(mid) < p:
            low = mid
        else:
            high = mid
    return (low + high) / 2.0


def power_against(effect_pct_yr: float, mde_pct_yr: float = P500_MDE_PCT_YR) -> float:
    """Probability the existing test detects an effect of this size.

    Derived from a MEASURED minimum detectable effect rather than from a
    guessed variance: `mde = (z_alpha + z_beta) * se` at 80% power fixes
    `se`, and power at any other effect follows.
    """
    z_alpha = _ppf(1.0 - ALPHA)
    z_beta = _ppf(0.80)
    se = mde_pct_yr / (z_alpha + z_beta)
    return 1.0 - _phi(z_alpha - effect_pct_yr / se)


def binomial_tail(k: int, n: int, p: float) -> float:
    return sum(math.comb(n, i) * p**i * (1.0 - p) ** (n - i) for i in range(k, n + 1))


# --------------------------------------------------------------- phase 2


class Audited(NamedTuple):
    name: str
    milestone: str
    origin: str
    introduced: str
    methodology: str
    sample: str
    in_sample: str
    out_of_sample: str
    audit_class: AuditClass
    why: str


AUDIT: tuple[Audited, ...] = (
    Audited(
        name="Probabilistic baselines (102 cells)",
        milestone="M102",
        origin="internal - forecast skill battery",
        introduced="2025",
        methodology="log loss, Brier, CRPS and skill score against a random walk",
        sample="3,466 observations per cell, 13 instruments x horizons",
        in_sample="0 of 102 cells beat the baseline",
        out_of_sample="n/a - no cell survived to be tested",
        audit_class="UNSUPPORTED",
        why=(
            "tested with adequate sample and nothing found; this is a real "
            "negative, not a power failure"
        ),
    ),
    Audited(
        name="Causal drivers (11 drivers)",
        milestone="M104",
        origin="internal - hypothesis registry",
        introduced="2025",
        methodology="parametric z-test, then a placebo gate of rotation nulls",
        sample="up to 14,673 observations per driver",
        in_sample="2 of 11 cleared the parametric Bonferroni bar",
        out_of_sample=(
            "the placebo gate REVERSED both: regime_transition "
            "REJECTED_BY_PLACEBO, volatility_compression demoted to "
            "CANDIDATE at the floor of a 24-rotation test needing 1,039"
        ),
        audit_class="INVALIDATED",
        why=(
            "a later test inside the same milestone refuted the earlier "
            "one. Every driver's lift is also NEGATIVE - they anti-predict "
            "their declared direction"
        ),
    ),
    Audited(
        name="Signal census (145 signal x horizon cells)",
        milestone="M105",
        origin="internal - systematic screen of 31 signals x 5 horizons",
        introduced="2025",
        methodology="rotation nulls, Bonferroni across the declared family",
        sample="2,513 observations, 13 instruments",
        in_sample="2 CANDIDATE, 0 SUPPORTED, 143 DEAD",
        out_of_sample=(
            "none - and the family bar of 0.000345 was BELOW the empirical "
            "p floor the rotation count could reach, so no cell could have "
            "passed however real"
        ),
        audit_class="INCONCLUSIVE",
        why=(
            "the only study in the repository whose gate was arithmetically "
            "out of reach. Its nulls carry no information either way"
        ),
    ),
    Audited(
        name="Information value (24 feature x target cells)",
        milestone="M107",
        origin="internal - external data sources against price",
        introduced="2026",
        methodology="mutual information and recoverability against rotation nulls",
        sample="2,898 observations",
        in_sample="5 CANDIDATE, 13 DEAD, 6 INSUFFICIENT",
        out_of_sample="none",
        audit_class="INCONCLUSIVE",
        why="5 candidates in a family of 24 is close to what chance produces",
    ),
    Audited(
        name="Scheduled macro release reaction",
        milestone="M108 / M109",
        origin="internal - event calendar against minute bars",
        introduced="2026",
        methodology=(
            "rotation nulls with control placements on release-free days at "
            "the same clock time; train and test windows separated"
        ),
        sample="87 measured 08:30 ET releases; 28 tier-A events out of sample",
        in_sample=(
            "one-minute ABSOLUTE volatility raised 2.0x to 4.1x; clears the "
            "milestone's own Bonferroni bar on BTC/USD at p=0.005525"
        ),
        out_of_sample=(
            "alive in every measured half-year on all four instruments, and "
            "fading in all four; M109 grades tier A DECAYING"
        ),
        audit_class="SUPPORTED",
        why=(
            "THE strongest evidence packet in the repository, and it is a "
            "VOLATILITY effect: M108's own signed excess is -0.05 to +0.82 "
            "bps against absolute moves of 3.8 to 12.0 bps. Supported as "
            "measured; not tradeable as a direction"
        ),
    ),
    Audited(
        name="Time-series momentum, pre-registered",
        milestone="P500",
        origin="external - Moskowitz/Ooi/Pedersen 2012, Hurst et al. 2017",
        introduced="2026",
        methodology="single pre-registered hypothesis, 2,000 rotations, one-sided",
        sample="2,567 non-overlapping 21-day blocks, 13 instruments",
        in_sample="44.22 bps observed against a 27.58 bps null, p=0.2309",
        out_of_sample="n/a - the test IS the out-of-sample test of the literature",
        audit_class="INCONCLUSIVE",
        why=(
            "the observed excess is 0.198%/yr against a measured minimum "
            "detectable effect of 7.86%/yr. The null is uninformative: the "
            "test had 0.155 power against its own documented effect"
        ),
    ),
)


# --------------------------------------------------------------- phase 8

RANKED_FIRM = AccountRules(
    name="FundedNext Rapid Pro 50K",
    account_size=Decimal(50000),
    fee=Decimal(0),
    profit_target_pct=Decimal("0.06"),
    max_drawdown_pct=Decimal("0.04"),
    daily_drawdown_pct=None,
    trailing_drawdown=True,
    trailing_end_of_day=True,
    trailing_locks_at_start=True,
    min_trading_days=1,
    max_days=None,
    profit_split=Decimal("0.90"),
    evidence="VENDOR_PUBLISHED",
)
ATTEMPT_FEE = 79.99
FEE_BUDGET = 500.0
PAYOUT_THRESHOLD = Decimal("0.0222")
"""$1,000 to the trader on a 50K account at a 90% split."""

# MES, the CME Micro E-mini S&P 500. $5 per index point, so a tick
# (0.25 points) is $1.25. Round-trip commission at a discount broker is
# about $1.24 per contract; one tick of spread is $1.25. Both figures are
# STATED INDUSTRY NUMBERS, not measured here, and the sweep below exists
# precisely because they are not.
MES_DOLLARS_PER_POINT = 5.0
MES_ROUND_TRIP_USD = 2.50

# The index level and its typical daily range. Both STATED, not measured
# here, and they exist to catch an inconsistency the simulator cannot:
# `simulate_challenge` counts trades, not clock, so it will happily price
# three trades a day whose targets are each a two-day move. A stop is only
# usable intraday if its 2R target fits inside a session's range.
SPX_INDEX_LEVEL = 6700.0
SPX_DAILY_RANGE_PCT = 0.011


class CostCell(NamedTuple):
    stop_points: float
    contracts_exact: float
    contracts: int
    """Whole contracts. **A futures position is quantised and the sizing
    grid is not continuous**: one MES contract with a 20-point stop risks
    $100, which is 0.20% of a 50K account, so the achievable risk
    fractions are multiples of that and 0.75% is not among them. Rounding
    DOWN is the only safe direction, and it silently reduces the risk
    actually taken -- which the sweep then prices."""

    realised_risk_pct: float
    round_trip_usd: float
    cost_r: float
    pass_probability: float
    p_payout_budget: float
    trades_per_day: int
    target_pct_of_index: float
    session_coherent: bool
    """Whether a 2R target fits inside a session, given the index's daily
    range and three trades a day.

    **The check the simulator cannot do for itself.** It prices ticks, not
    time: nothing in it prevents three trades a day whose targets are each
    a two-day move. A stop whose target needs more than a third of the
    daily range cannot fire three times in that day, so the row that wins
    on cost may be arithmetically unreachable."""


def cost_sweep(risk_pct: float, trades_per_day: int) -> list[CostCell]:
    """What the stop distance does to the cost, and the cost to the answer.

    Risk per trade in dollars is fixed by the account and the risk
    fraction. The stop distance then fixes how many contracts carry that
    risk, and the cost is the round trip times that many contracts. So a
    tighter stop does not reduce risk; it multiplies cost.
    """
    account = float(RANKED_FIRM.account_size)
    risk_usd = account * risk_pct
    cells: list[CostCell] = []
    for stop_points in (5.0, 10.0, 20.0, 40.0, 80.0):
        per_contract = stop_points * MES_DOLLARS_PER_POINT
        exact = risk_usd / per_contract
        whole = max(1, int(exact))
        realised_usd = whole * per_contract
        realised_risk = realised_usd / account
        cost_usd = whole * MES_ROUND_TRIP_USD
        # cost_r is measured against the risk ACTUALLY taken, not the risk
        # intended -- rounding down to whole contracts changes both the
        # numerator and the denominator, and only one of them obviously.
        cost_r = cost_usd / realised_usd
        # A 1:2 payoff means the target is twice the stop.
        target_pct = 2.0 * stop_points / SPX_INDEX_LEVEL
        coherent = target_pct <= SPX_DAILY_RANGE_PCT / trades_per_day
        profile = TradeProfile(
            win_rate=Decimal(1) / (Decimal(1) + REWARD),
            reward_risk=REWARD,
            risk_pct=Decimal(str(round(realised_risk, 6))),
            trades_per_day=trades_per_day,
            cost_r=Decimal(str(round(cost_r, 6))),
        )
        rules = replace(RANKED_FIRM, max_days=TRADING_DAYS_IN_WINDOW)
        evaluation = simulate_challenge(rules, profile, paths=PATHS, seed=SEED)
        p_eval = evaluation.passed / PATHS
        used = evaluation.median_days_to_pass
        if used is None or used >= TRADING_DAYS_IN_WINDOW:
            cells.append(
                CostCell(
                    stop_points,
                    exact,
                    whole,
                    realised_risk,
                    cost_usd,
                    cost_r,
                    p_eval,
                    0.0,
                )
            )
            continue
        gate = simulate_challenge(
            replace(
                RANKED_FIRM,
                profit_target_pct=PAYOUT_THRESHOLD,
                min_trading_days=1,
                max_days=TRADING_DAYS_IN_WINDOW - used,
            ),
            profile,
            paths=PATHS,
            seed=SEED + 1,
        )
        p_attempt = p_eval * (gate.passed / PATHS)
        mean_days = float(evaluation.mean_days_to_resolve)
        attempts = max(
            0,
            min(
                int(TRADING_DAYS_IN_WINDOW // max(mean_days, 1.0)),
                int(FEE_BUDGET / ATTEMPT_FEE),
            ),
        )
        cells.append(
            CostCell(
                stop_points,
                exact,
                whole,
                realised_risk,
                cost_usd,
                cost_r,
                p_eval,
                1.0 - (1.0 - p_attempt) ** attempts,
                trades_per_day,
                target_pct,
                coherent,
            )
        )
    return cells


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {}

    print("=" * 92)
    print("P800 PHASE 2 - AURUM STRATEGY AUDIT, RE-GRADED")
    print("=" * 92)
    print("  P700 asked what survived a family correction. The brief asks a")
    print("  sharper question: UNSUPPORTED means tested with power and")
    print("  nothing found; INVALIDATED means a later test refuted it.")
    print()
    counts: dict[str, int] = {}
    for row in AUDIT:
        counts[row.audit_class] = counts.get(row.audit_class, 0) + 1
    for name in ("SUPPORTED", "INCONCLUSIVE", "UNSUPPORTED", "INVALIDATED"):
        print(f"    {name:<14} {counts.get(name, 0)}")
    print()
    for row in AUDIT:
        print(f"  [{row.audit_class}] {row.name}  ({row.milestone})")
        print(f"      method   {row.methodology}")
        print(f"      sample   {row.sample}")
        print(f"      in       {row.in_sample}")
        print(f"      out      {row.out_of_sample}")
        print(f"      why      {row.why}")
        print()
    strongest = next(r for r in AUDIT if r.audit_class == "SUPPORTED")
    print(f"  STRONGEST EVIDENCE PACKET: {strongest.name} ({strongest.milestone})")
    print("  And it is a volatility effect with no directional content, so")
    print("  the strongest thing Aurum owns is not a thing Aurum can trade.")
    result["phase2_audit"] = [r._asdict() for r in AUDIT]
    result["phase2_counts"] = counts
    result["strongest_packet"] = strongest.name

    print()
    print("=" * 92)
    print("P800 PHASE 6 - ABSENCE OR NO POWER? ANSWERED FROM A MEASUREMENT")
    print("=" * 92)
    print("  P500 MEASURED the held universe's minimum detectable effect at")
    print(f"  {P500_MDE_PCT_YR:.2f}%/yr at 80% power. Power against any smaller")
    print("  effect follows from that, with no new run required.")
    print()
    print(
        f"{'planted effect':>16}{'power':>9}{'expected 20 seeds':>20}"
        f"{'clears 4-of-20?':>18}"
    )
    print("-" * 92)
    ladder: list[dict[str, object]] = []
    for effect in (1.0, 2.0, 3.0, 5.0):
        power = power_against(effect)
        expected = power * 20
        clears = binomial_tail(4, 20, power) >= 0.80
        ladder.append(
            {
                "effect_pct_yr": effect,
                "power": round(power, 4),
                "expected_detections_of_20": round(expected, 2),
                "reliably_clears_4_of_20": clears,
            }
        )
        print(
            f"{effect:>15.0f}%{power:>9.3f}{expected:>20.1f}"
            f"{('yes' if clears else 'NO'):>18}"
        )
    print()
    print("  ANSWER. The nulls are evidence of NO POWER, not of absence, for")
    print("  every effect size a real edge plausibly has. At 3%/yr the")
    print("  existing test finds the planted effect under a quarter of the")
    print("  time; at 5%/yr it is a coin flip.")
    print()
    print("  SO WHY STILL RUN THE SYNTHETIC EXPERIMENT? Not to learn the")
    print("  answer -- the table above IS the answer. To CHECK it. The power")
    print("  model rests on P500's MDE being correct, and the experiment")
    print("  makes a sharp prediction the model can fail: about 9 or 10")
    print("  detections in 20 seeds at 5%, about 2 at 1%. A run that comes")
    print("  back 19 of 20 at 1% means the MDE is wrong and every power")
    print("  claim in this repository with it.")
    print()
    print("  DESIGN (not implemented here, and unchanged from P700's):")
    print("    * the EXISTING test, unmodified -- a test adjusted until it")
    print("      finds a planted effect has been fitted, not validated")
    print("    * >= 20 seeds per strength; strengths 1, 2, 3, 5 %/yr")
    print("    * s = 0 as the negative control; if it detects above 0.15 the")
    print("      planting harness leaks and the whole run is discarded")
    result["phase6_power"] = {
        "mde_pct_yr": P500_MDE_PCT_YR,
        "alpha": ALPHA,
        "ladder": ladder,
        "answer": (
            "the nulls are evidence of insufficient power, not of absence, "
            "at every plausible effect size"
        ),
        "experiment_purpose": (
            "to falsify the power model, not to learn the answer; it makes "
            "a sharp prediction that a real run can contradict"
        ),
        "implemented": False,
    }

    print()
    print("=" * 92)
    print("P800 PHASE 8 - THE COST THE HEADLINE IGNORES")
    print("=" * 92)
    print("  Phase 3's 0.72 assumes the round trip is free. On MES at $5 a")
    print("  point, risk per trade fixes the DOLLARS at risk, the stop fixes")
    print("  how many contracts carry them, and the cost is the round trip")
    print("  times that many contracts. A tighter stop does not reduce risk.")
    print("  It multiplies cost.")
    print()
    print(
        f"{'t/day':>6}{'stop':>7}{'want':>7}{'whole':>7}{'risk':>8}"
        f"{'round trip':>12}{'cost_r':>9}{'P(eval)':>9}{'P(payout)':>11}"
        f"{'2R/index':>10}{'usable?':>9}"
    )
    print("-" * 92)
    cells = [cell for tpd in (1, 2, 3) for cell in cost_sweep(0.0075, tpd)]
    for cell in cells:
        ok = cell.session_coherent and cell.cost_r <= 0.027
        print(
            f"{cell.trades_per_day:>6}{cell.stop_points:>7.0f}"
            f"{cell.contracts_exact:>7.1f}"
            f"{cell.contracts:>7}{cell.realised_risk_pct:>8.2%}"
            f"{cell.round_trip_usd:>12,.2f}{cell.cost_r:>9.4f}"
            f"{cell.pass_probability:>9.4f}{cell.p_payout_budget:>11.4f}"
            f"{cell.target_pct_of_index:>10.2%}"
            f"{('YES' if ok else '-'):>9}"
        )
    print()
    print("  THE `want` AND `whole` COLUMNS ARE THE PRACTICAL CONSTRAINT.")
    print("  A 0.75% intention is not available at most stops: one MES")
    print("  contract at a 20-point stop already risks 0.20% of a 50K")
    print("  account, so the achievable fractions are multiples of that.")
    print("  Rounding DOWN is the only safe direction and it changes the")
    print("  risk actually taken, which is what the `risk` column reports.")
    viable = [c for c in cells if c.cost_r <= 0.027]
    min_stop = min(c.stop_points for c in viable) if viable else None
    print()
    print("  P350's minimum viable edge is -0.027 R. The smallest stop that")
    print(f"  keeps cost_r under it is {min_stop:.0f} MES points.")
    print("  Below that the trade is paying more in costs than the whole")
    print("  programme's margin, whatever the firm's geometry.")
    print()
    print()
    print("  AND THE WIDEST STOPS ARE NOT AVAILABLE, WHICH THE SIMULATOR")
    print("  CANNOT SEE. It counts trades, not clock. An 80-point stop")
    print("  implies a 160-point target -- 2.4% of the index against a daily")
    print("  range near 1.1% -- so it is a multi-day move and it cannot fire")
    print("  three times a day whatever the tick arithmetic says.")
    print()
    print("  THE TWO CONSTRAINTS ALMOST EXCLUDE EACH OTHER, AND THAT IS")
    print("  THE FINDING. Cheap enough needs a WIDE stop, because cost")
    print("  scales with contracts and contracts scale inversely with the")
    print("  stop. Completable inside a session needs a NARROW one. On a")
    print("  50K account the two windows overlap in exactly one cell of")
    print("  fifteen, and only by trading ONCE a day: at three trades a day")
    print("  a session affords a 0.37% target, which is 12 MES points, and")
    print("  12 points costs about 0.042 R -- above the minimum viable edge.")
    print("  Trade frequency was never a free parameter; it is set by the")
    print("  interaction of the tick, the spread and the daily range.")
    usable = [c for c in cells if c.cost_r <= 0.027 and c.session_coherent]
    if not usable:
        print()
        print("  NO CELL SATISFIES BOTH CONSTRAINTS. The venue is not viable")
        print("  for this account size at any stop or frequency tested.")
        return 1
    best = max(usable, key=lambda c: c.p_payout_budget)
    print()
    print(
        f"  USABLE ROWS (cost under the MVE and a target that fits a "
        f"session): {len(usable)} of {len(cells)}"
    )
    print(
        f"  CHOSEN: a {best.stop_points:.0f}-point stop, {best.contracts} "
        f"contract(s), realised risk {best.realised_risk_pct:.2%}, "
        f"P(payout) {best.p_payout_budget:.4f}"
    )

    result["phase8_costs"] = {
        "instrument": "MES (CME Micro E-mini S&P 500), $5/point",
        "round_trip_usd_per_contract": MES_ROUND_TRIP_USD,
        "round_trip_grade": "STATED INDUSTRY FIGURE, not measured here",
        "risk_pct_intended": 0.0075,
        "cells": [c._asdict() for c in cells],
        "usable_cells": [c._asdict() for c in usable],
        "mve_r": -0.027,
        "minimum_stop_points": min_stop,
        "index_level": SPX_INDEX_LEVEL,
        "daily_range_pct": SPX_DAILY_RANGE_PCT,
        "index_grade": "STATED, not measured here",
        "chosen_cell": best._asdict(),
    }

    print()
    print("=" * 92)
    print("P800 PHASE 7 - VALUE OF INFORMATION")
    print("=" * 92)
    voi = (
        (
            "What is the real round-trip cost at the chosen firm?",
            True,
            "one funded-simulator session, free",
            f"moves P(payout) from {cells[-1].p_payout_budget:.4f} at a "
            f"wide stop to {cells[0].p_payout_budget:.4f} at a tight one",
            True,
        ),
        (
            "Does intraday momentum hold on ES since 2013?",
            True,
            "the data are NOT held; acquisition plus a study",
            "it is the only census survivor that is directional, in "
            "futures and fires often enough; without it the plan has no "
            "signal at all",
            False,
        ),
        (
            "Is the pipeline blind, or is there no edge?",
            False,
            "compute only",
            "already answered from P500's measured MDE (phase 6). The "
            "experiment checks the model; it does not change a deployment",
            True,
        ),
        (
            "What are Tradeify's profit targets?",
            False,
            "one retrieval that has already failed",
            "Tradeify ranks fifth of seven on figures that already assume "
            "its target; a verified target would not move it to first",
            True,
        ),
        (
            "Would more rotations rescue M105?",
            False,
            "substantial compute",
            "P600 recomputed that M105's observed z-scores are nowhere "
            "near its bar; fixing the floor does not reach it",
            True,
        ),
    )
    print(f"{'question':<52}{'changes it?':>13}{'in window?':>12}")
    print("-" * 92)
    for question, changes, cost, swing, fits in voi:
        print(
            f"{question[:51]:<52}{('YES' if changes else 'no'):>13}"
            f"{('yes' if fits else 'NO'):>12}"
        )
        print(f"      cost:  {cost}")
        print(f"      swing: {swing}")
    result["phase7_voi"] = [
        {
            "question": q,
            "changes_the_decision": c,
            "cost": cost,
            "swing": s,
            "fits_in_window": f,
        }
        for q, c, cost, s, f in voi
    ]

    print()
    print("=" * 92)
    print("P800 PHASE 8 - THE FIRST PAYOUT BLUEPRINT")
    print("=" * 92)
    blueprint = {
        "strategy": (
            "NO SIGNAL. The census returned two survivors, both graded WEAK, "
            "and neither has ever been tested in this repository. The "
            "deployable object is a RISK PROCESS, not an edge: enter on the "
            "session's opening range in the direction of the first "
            "half-hour's move (Gao et al. 2018, the one census survivor "
            "that is directional, in futures and fires often enough), sized "
            "and stopped as below, and expect ZERO edge from it until it is "
            "measured"
        ),
        "market": "CME equity index futures, US session",
        "trades_per_day": (
            f"{best.trades_per_day}. NOT a preference: exactly one cell of "
            "fifteen (stop x frequency) is both affordable and completable "
            "inside a session, and it is this one. At three trades a day a "
            "session affords a 12-point stop, which costs 0.042 R"
        ),
        "instrument": "MES (Micro E-mini S&P 500), $5 per index point",
        "prop_firm": "FundedNext Futures Rapid Pro 50K",
        "why_that_firm": (
            "one phase, $79.99 one time, a 6% target against a 4% "
            "end-of-day trailing limit that LOCKS at the starting balance, "
            "no daily loss limit, and a $250 first-payout threshold -- the "
            "lowest gate located in the field"
        ),
        "risk_model": (
            f"fixed 0.75% of the starting balance per trade INTENDED, "
            f"{best.realised_risk_pct:.2%} realised after contract rounding"
        ),
        "stop_distance": (
            f"{best.stop_points:.0f} MES points, giving a "
            f"{2 * best.stop_points:.0f}-point target, which is "
            f"{best.target_pct_of_index:.2%} of the index and fits inside a "
            f"session at {best.trades_per_day} trade(s) a day"
        ),
        "position_sizing": (
            "whole contracts only: floor(risk in dollars / (stop in points "
            f"x $5)), never rounded up. At {best.stop_points:.0f} points "
            f"that is {best.contracts} contract(s), a realised "
            f"{best.realised_risk_pct:.2%} rather than the 0.75% intended"
        ),
        "granularity_warning": (
            "the 40-point row in the cost table is the trap: 1.9 contracts "
            "rounds to 1, realised risk falls to 0.40%, and P(payout) "
            "COLLAPSES to 0.3330 -- worse than every neighbouring stop. "
            "Contract quantisation is not a rounding detail on a 50K "
            "account; it is a hole in the sizing grid"
        ),
        "sizing_modification": (
            "RATCHET: halve the risk once the account is past 70% of the "
            "target. Measured +0.0264 on the pass probability, the largest "
            "of any rule tested and the only one that does not trade "
            "probability for protection"
        ),
        "daily_risk_limit": (
            "stand down for the session after -1.5%. Measured worth only "
            "+0.0018, so this is discipline insurance, not an edge"
        ),
        "drawdown_limit": "the firm's: 4% end-of-day trailing, locking at start",
        "minimum_stop": (
            f"{min_stop:.0f} MES points, a HARD RULE: below it the round "
            "trip alone exceeds the programme's whole margin"
        ),
        "maximum_stop": (
            f"{best.stop_points:.0f} MES points, a HARD RULE for the "
            "opposite reason: a wider target does not complete inside a "
            "session, so the trade frequency the plan rests on disappears"
        ),
        "attempts": f"up to {int(FEE_BUDGET / ATTEMPT_FEE)} at a ${FEE_BUDGET:,.0f} budget",
        "capital_required": f"${FEE_BUDGET:,.0f} in evaluation fees, none at risk",
        "timeline": (
            f"{TODAY.isoformat()} to {DEADLINE.isoformat()}; a median "
            "attempt resolves in days, not weeks"
        ),
        "failure_conditions": [
            f"measured round-trip cost forces cost_r above 0.027 at a "
            f"{best.stop_points:.0f}-point stop -> STOP, the venue is not "
            "viable at any stop this account can size",
            "the fee budget is exhausted -> STOP, do not add capital",
            "a funded account is reached -> the plan ENDS; withdrawing at "
            "$250 and re-entering is the whole objective",
        ],
        "expected_payout_probability": round(best.p_payout_budget, 4),
        "expected_payout_probability_caveats": [
            "zero edge assumed; the signal is unmeasured and may be negative",
            "attempts treated as independent, which they are not if the "
            "trader is the cause of failure",
            "the round-trip cost is a stated industry figure, not measured",
            "FundedNext's minimum trading days were not located",
        ],
    }
    for key, value in blueprint.items():
        if isinstance(value, list):
            print(f"  {key}:")
            for item in value:
                print(f"      - {item}")
        else:
            print(f"  {key}: {value}")
    result["phase8_blueprint"] = blueprint

    path = OUT / "blueprint.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
