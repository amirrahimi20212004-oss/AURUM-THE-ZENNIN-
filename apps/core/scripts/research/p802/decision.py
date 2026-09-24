"""P802 phases 6-9: the ranking, the gap, and one decision.

**The brief inverted the burden of proof, and the inversion is right.**
It is not Aurum's job to prove a documented strategy works; it is Aurum's
job to prove the documented ones are insufficient before spending another
milestone on novel discovery. This file answers that directly, and the
answer is narrower than "insufficient".

Thirteen strategies were registered and several have decades of
replication. **One survives four screens applied in the order that
matters** - executable as written, offered by a ranked firm, frequent
enough, directional. The census does not fail on quality. It fails on
FIT, and the four best-evidenced strategies fail it four different ways:
one fires twelve times a year, one is unavailable at every ranked firm,
one has zero directional content, and one is dead.

**And then the survivor turns out to be testable here, which nothing
before it was.** Every previous milestone ended with "deploy, because
validating costs the window". That was true of a 24-year regime study. It
is not true of this: Aurum holds two years of minute bars on the thirteen
instruments M105 measured, QQQ among them, and the ORB rule is fully
specified. So this file computes the one thing that decides between
deploying and testing first - **the power of the test Aurum can actually
run** - and lets that decide phase 9 rather than a preference.

**Dependency note.** Stdlib plus the JSON the other P802 scripts wrote.
No network, no data access; the power figures are analytic.
"""

from __future__ import annotations

import json
import math
from datetime import date, timedelta
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[5]
EV = ROOT / "docs" / "evidence"
OUT = EV / "p802"

TODAY = date(2026, 9, 26)
DEADLINE = TODAY + timedelta(days=90)

ALPHA = 0.05
POWER_TARGET = 0.80

# The ORB shape, from Zarattini & Aziz: 24% win rate, +0.13 R expectancy,
# so an average win of 3.708 R. Per-trade variance follows and is
# arithmetic rather than an estimate.
ORB_WIN_RATE = 0.24
ORB_EXPECTANCY = 0.13
ORB_AVERAGE_WIN = (ORB_EXPECTANCY + 1.0 - ORB_WIN_RATE) / ORB_WIN_RATE

# M105 measured this on the held 13-instrument universe, and P500 used it
# for exactly this purpose: 13 correlated instruments carry the
# information of about 9.25 independent ones.
HELD_INSTRUMENTS = 13
EFFECTIVE_N = 9.246898017105647
SESSIONS_HELD = 504
"""Two years of minute bars, 2024-07-01 to 2026-07-01, about 252 sessions
a year. The ORB fires once per session by construction."""


def _phi(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _ppf(p: float) -> float:
    low, high = -10.0, 10.0
    for _ in range(200):
        mid = (low + high) / 2.0
        if _phi(mid) < p:
            low = mid
        else:
            high = mid
    return (low + high) / 2.0


def orb_variance() -> float:
    """Per-trade variance of the ORB shape, in R squared.

    `p (W - mu)^2 + (1 - p) (-1 - mu)^2`, with W the average win. Every
    power figure below rests on this one line.
    """
    mean = ORB_EXPECTANCY
    return (
        ORB_WIN_RATE * (ORB_AVERAGE_WIN - mean) ** 2
        + (1 - ORB_WIN_RATE) * (-1.0 - mean) ** 2
    )


def power_at(n: float, effect: float, variance: float) -> float:
    """One-sided power to detect `effect` from `n` trades."""
    if n <= 0:
        return 0.0
    se = math.sqrt(variance / n)
    return 1.0 - _phi(_ppf(1.0 - ALPHA) - effect / se)


def trades_for_power(effect: float, variance: float) -> int:
    z = _ppf(1.0 - ALPHA) + _ppf(POWER_TARGET)
    return math.ceil(z * z * variance / (effect * effect))


class Ranked(NamedTuple):
    rank: int
    strategy: str
    evidence: str
    trades_per_year: float
    executable: bool
    venue: str
    expectancy: str
    justification: str


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    census = json.loads((OUT / "census.json").read_text(encoding="utf-8"))
    payoff = json.loads((OUT / "payoff.json").read_text(encoding="utf-8"))
    result: dict[str, object] = {}

    print("=" * 96)
    print("P802 PHASE 6 - THE RANKING, AND WHY IT COLLAPSES SO FAST")
    print("=" * 96)
    print("  The brief asks for a top 20, then 10, then 5, then 3. Thirteen")
    print("  strategies were registered, so there is no top 20 to give, and")
    print("  saying so is more useful than padding the list to length.")
    print()
    order = {"STRONG": 0, "MODERATE": 1, "WEAK": 2, "DEAD": 3}
    rows = sorted(
        census["strategies"],
        key=lambda s: (
            0 if s["executable"] else 1,
            0 if s["venue"] in {"CME_FUTURES", "FOREX_CFD"} else 1,
            -float(s["trades_per_year"]),
            order[s["evidence"]],
        ),
    )
    ranked: list[Ranked] = []
    for index, row in enumerate(rows, start=1):
        reasons = next(
            s["failed_screens"]
            for s in census["screens"]
            if s["strategy"] == row["name"]
        )
        ranked.append(
            Ranked(
                rank=index,
                strategy=str(row["name"]),
                evidence=str(row["evidence"]),
                trades_per_year=float(row["trades_per_year"]),
                executable=bool(row["executable"]),
                venue=str(row["venue"]),
                expectancy=(
                    f"{row['expectancy_r']:+.4f} R"
                    if row["expectancy_r"] is not None
                    else "UNKNOWN"
                ),
                justification=(
                    "passes every screen"
                    if not reasons
                    else "; ".join(str(r) for r in reasons)
                ),
            )
        )
    print(f"{'#':<4}{'strategy':<42}{'evid':<10}{'tr/yr':>7}{'exp R':>10}")
    print("-" * 96)
    for row in ranked:
        print(
            f"{row.rank:<4}{row.strategy[:41]:<42}{row.evidence:<10}"
            f"{row.trades_per_year:>7.0f}{row.expectancy:>10}"
        )
        print(f"    {row.justification}")
    print()
    print("  TOP 3, with the justification the brief asks for:")
    for row in ranked[:3]:
        print(f"    {row.rank}. {row.strategy}")
        print(f"       {row.justification}")
    print()
    print("  Ranks 2 and 3 are NOT deployable. They are ranked above the")
    print("  rest because they fail fewer screens, not because they are")
    print("  alternatives. A ranking whose second entry cannot be traded is")
    print("  an honest ranking of a shallow field, and calling it a")
    print("  shortlist would not make it one.")
    result["phase6_ranking"] = [r._asdict() for r in ranked]

    print()
    print("=" * 96)
    print("P802 PHASE 8 - THE GAP, AND THE ONE THAT CLOSED")
    print("=" * 96)
    variance = orb_variance()
    print(f"  The ORB's per-trade variance is {variance:.3f} R squared, from")
    print(f"  a {ORB_WIN_RATE:.0%} win rate and a {ORB_AVERAGE_WIN:.2f} R average win.")
    print("  That is arithmetic, and it sizes every test below.")
    print()
    needed = trades_for_power(ORB_EXPECTANCY, variance)
    print(
        f"  Trades to detect the paper's own +{ORB_EXPECTANCY:.2f} R at "
        f"{POWER_TARGET:.0%} power: {needed:,}"
    )
    print()
    print(f"{'test':<46}{'trades':>10}{'power vs +0.13':>17}{'verdict':>16}")
    print("-" * 96)
    tests: list[dict[str, object]] = []
    for label, n in (
        ("QQQ alone, held minute bars, 2 years", SESSIONS_HELD),
        (
            f"all {HELD_INSTRUMENTS} held instruments, effective N {EFFECTIVE_N:.2f}",
            SESSIONS_HELD * EFFECTIVE_N,
        ),
        ("QQQ alone, 10 years (data NOT held)", 2520),
    ):
        power = power_at(n, ORB_EXPECTANCY, variance)
        verdict = "POWERED" if power >= POWER_TARGET else "underpowered"
        tests.append(
            {
                "test": label,
                "trades": round(n),
                "power_vs_paper_effect": round(power, 4),
                "powered": power >= POWER_TARGET,
            }
        )
        print(f"{label:<46}{n:>10,.0f}{power:>17.3f}{verdict:>16}")
    print()
    powered = [t for t in tests if t["powered"]]
    print("  THE GAP THAT CLOSED. Every milestone since P600 has ended with")
    print("  'validating costs the window'. That was true of a 24-year")
    print("  regime study. It is NOT true here: the effect is ten times")
    print("  larger than the ones P500 and P801 were chasing, and sample")
    print("  size scales with 1/delta squared, so the test collapses from")
    print("  decades to data already on disk.")
    if powered:
        best = max(powered, key=lambda t: float(str(t["power_vs_paper_effect"])))
        print()
        print(f"  Aurum can run '{best['test']}'")
        print(
            f"  at {float(str(best['power_vs_paper_effect'])):.1%} power "
            "against the paper's claimed effect, on data it already holds."
        )
    print()
    print("  WHAT REMAINS MISSING, ranked by payout impact:")
    gaps = (
        (
            1,
            "Measured round-trip cost on MNQ",
            "MISSING",
            "the ORB's stop is the opening range, so its width is given "
            "rather than chosen, and P802's cost sweep spans 0.6922 to "
            "0.8057 in payout probability across stop widths",
        ),
        (
            2,
            "Whether the ORB rule holds on the held universe",
            "TESTABLE NOW",
            f"the paper-against-replication dispute is worth "
            f"{payoff['replication_sweep']['span']:.4f} in payout "
            "probability -- the largest single uncertainty in this "
            "milestone, and now the cheapest to resolve",
        ),
        (
            3,
            "CME futures bars for MNQ",
            "MISSING",
            "the rule would be validated on QQQ and traded on MNQ; they "
            "track the same index and are not the same instrument",
        ),
        (
            4,
            "An independent peer-reviewed replication of the ORB",
            "MISSING",
            "the one replication located is non-peer-reviewed and fails to "
            "reproduce the paper IN-SAMPLE, so it settles nothing",
        ),
    )
    for rank, name, state, why in gaps:
        print(f"    {rank}. [{state}] {name}")
        print(f"       {why}")
    result["phase8_gaps"] = {
        "orb_variance_r2": round(variance, 4),
        "trades_for_80pc_power": needed,
        "tests": tests,
        "gaps": [{"rank": r, "name": n, "state": s, "why": w} for r, n, s, w in gaps],
    }

    print()
    print("=" * 96)
    print("P802 PHASE 7 - IF AMIR STARTS TOMORROW")
    print("=" * 96)
    cost_cells = payoff["cost_audit"]["usable"]
    best_cost = max(cost_cells, key=lambda c: float(str(c["p_payout_budget"])))
    packet = {
        "strategy": "5-minute Opening Range Breakout",
        "evidence_packet": (
            "Zarattini & Aziz (2023), SSRN 4416622: 24% win rate, +0.13 R "
            "per trade, ~1,795 trades on QQQ 2016-2023, Sharpe 1.13, max "
            "drawdown 22%. The ONLY strategy in a 13-strategy census with a "
            "fully specified rule set, a computable expectancy, daily "
            "frequency and an instrument a ranked firm offers. It assumes "
            "no bid-ask spread and no slippage, and its one located "
            "replication does not reproduce it in-sample"
        ),
        "market": "CME equity index futures, US cash session",
        "instrument": "MNQ (Micro E-mini Nasdaq-100), $2 per index point",
        "timeframe": "5-minute bars; one trade per session",
        "entry": (
            "if MNQ rises (falls) in the first 5-minute bar of the US cash "
            "session, buy (sell) at the open of the second 5-minute bar"
        ),
        "exit": (
            "liquidate at the session close if neither the stop nor the "
            "target is reached"
        ),
        "stop": "the low (high) of that first 5-minute bar",
        "stop_width": (
            "NOT A CHOICE. The stop IS the opening range, so the market "
            "sets its width every session -- typically 20 to 80 MNQ points "
            "on a 25,000 index. Across that range the cost runs from "
            + ", ".join(
                f"{float(str(c['cost_r'])):.4f} R at {c['stop_points']:.0f} points"
                for c in sorted(cost_cells, key=lambda c: c["stop_points"])
            )
            + ". The sizing rule below absorbs the variation; the trader "
            "does not select it"
        ),
        "stop_width_consequence": (
            f"payout probability runs from "
            f"{min(float(str(c['p_payout_budget'])) for c in cost_cells):.4f} "
            f"to {max(float(str(c['p_payout_budget'])) for c in cost_cells):.4f} "
            "across the plausible stop widths, which is why measuring the "
            "real round trip ranks first among the remaining gaps"
        ),
        "risk_model": (
            "0.75% of the starting balance per trade INTENDED; "
            f"{float(str(best_cost['realised_risk_pct'])):.2%} realised at "
            "a typical opening-range width after contract rounding"
        ),
        "position_sizing": (
            "whole contracts only: floor(risk in dollars / (stop in points "
            "x $2)), never rounded up"
        ),
        "prop_firm": "FundedNext Futures Rapid Pro 50K",
        "capital": "$500 in evaluation fees, up to 6 attempts",
        "p_payout_if_paper_is_right": payoff["replication_sweep"]["cells"][0][
            "p_payout_budget"
        ],
        "p_payout_if_replication_is_right": payoff["replication_sweep"]["cells"][-1][
            "p_payout_budget"
        ],
    }
    for key, value in packet.items():
        print(f"  {key}: {value}")
    result["phase7_packet"] = packet

    print()
    print("=" * 96)
    print("P802 PHASE 9 - THE DECISION")
    print("=" * 96)
    span = float(str(payoff["replication_sweep"]["span"]))
    print("  OPTION A - deploy the ORB immediately.")
    print("      Defensible, and it was the right answer in P800 and P801")
    print("      when validating cost the whole window. It is not the right")
    print("      answer now, because the thing that made A correct -- that")
    print("      testing was unaffordable -- stopped being true. Deploying")
    print(f"      untested accepts a {span:.4f} swing in payout probability")
    print("      that two days of compute would resolve.")
    print()
    print("  OPTION C - continue research because nothing meets the bar.")
    print("      The brief set the burden of proof at demonstrating that")
    print("      documented strategies are insufficient. They are not")
    print("      insufficient -- one passes every screen this milestone")
    print("      could construct. C would be choosing novel discovery over")
    print("      a candidate that has not yet been tested, which is the")
    print("      error P800 and P801 were written to stop.")
    print()
    print("  OPTION B - validate the highest-ranked documented strategy")
    print("  before deployment.")
    print("      It is cheap: the data are on disk. It is POWERED: the")
    if powered:
        best = max(powered, key=lambda t: float(str(t["power_vs_paper_effect"])))
        print(
            f"      held universe gives {float(str(best['power_vs_paper_effect'])):.1%} "
            "power against the paper's own"
        )
        print("      claimed effect, where P801's regime test had none. And it")
    print("      is DECISION-CHANGING: a null sends the plan back to P800's")
    print("      zero-edge configuration, a confirmation roughly triples the")
    print("      payout probability, and those are different deployments.")
    print()
    print("  " + "=" * 90)
    print("  DECISION: OPTION B - VALIDATE FIRST.")
    print("  " + "=" * 90)
    print()
    print("  Stated with its own pre-registration, because a test designed")
    print("  after seeing its result is not a test:")
    print("    * RULE: exactly as published. First 5-minute bar of the US")
    print("      cash session sets direction and stop; enter at the open of")
    print("      the second; exit at the close. No parameter search -- the")
    print("      reviewers named parameter search as the paper's own risk.")
    print("    * UNIVERSE: the 13 held instruments, reported per instrument")
    print("      AND pooled at the measured effective N of 9.25.")
    print("    * COSTS: subtracted at the measured MNQ round trip, not at")
    print("      the zero the paper assumed.")
    print(
        f"    * GO if the pooled net expectancy exceeds 0 with the "
        f"one-sided {ALPHA:.2f}"
    )
    print("      bound clear of it. NO-GO otherwise, and NO-GO means deploy")
    print("      P800's zero-edge configuration rather than this one.")
    print("    * The test runs on held data and costs no calendar. If it")
    print(
        f"      cannot be completed by {(TODAY + timedelta(days=3)).isoformat()}, "
        "abandon it and deploy A."
    )
    result["phase9_decision"] = {
        "decision": "B",
        "decision_text": "Validate the highest-ranked documented strategy first",
        "why_not_a": (
            f"deploying untested accepts a {span:.4f} swing that two days "
            "of compute resolves; A was right only while testing was "
            "unaffordable"
        ),
        "why_not_c": (
            "one strategy passes every screen; choosing novel discovery "
            "over an untested candidate is the error P800 and P801 exist "
            "to stop"
        ),
        "preregistration": {
            "rule": "exactly as published; no parameter search",
            "universe": "the 13 held instruments, per instrument and pooled "
            "at effective N 9.25",
            "costs": "subtracted at the measured MNQ round trip",
            "go_condition": "pooled net expectancy above zero with the "
            f"one-sided {ALPHA} bound clear of it",
            "no_go_action": "deploy P800's zero-edge configuration",
            "deadline": (TODAY + timedelta(days=3)).isoformat(),
        },
        "window": {"today": TODAY.isoformat(), "deadline": DEADLINE.isoformat()},
    }

    path = OUT / "decision.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
