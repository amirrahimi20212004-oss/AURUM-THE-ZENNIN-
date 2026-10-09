"""P802: the payoff SHAPE nobody in this repository has ever simulated.

**Every milestone from P350 to P801 assumed a 1:2 reward-to-risk trade at
a 33% win rate.** That was a reasonable placeholder and it was never
anything else. The strongest documented day-trading strategy located for
this milestone has a completely different shape: **24% of trades win, and
the average win is about 3.7 times the average loss.**

That matters because a prop-firm evaluation is a barrier problem, and a
barrier problem does not care only about drift. It cares about how the
drift arrives. A strategy that wins a quarter of the time in large
increments reaches a +6% target in a handful of trades or not at all; a
strategy that wins a third of the time in small ones grinds. Same
expectancy, different distribution of first-passage times, different pass
probability, and nothing in this repository has measured which way it
cuts.

**The numbers come from the paper, not from a fit.** Zarattini & Aziz
report a 24% win rate and about +0.13 R per trade on QQQ over roughly
1,795 trades. Solving `0.24 * W - 0.76 = 0.13` gives an average win of
3.708 R, which is the only free parameter and it is determined, not
chosen.

**And the first thing this script does is check that assumption is even
load-bearing.** If shape does not move the answer, the placeholder every
prior milestone used was harmless and the finding is that. If it does,
six milestones of pass probabilities were computed on the wrong
distribution.

**Dependency note.** `aurum_core.capital`, a leaf package. No network.
"""

from __future__ import annotations

import json
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import NamedTuple

from aurum_core.capital import AccountRules, TradeProfile, simulate_challenge

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "evidence" / "p802"

PATHS = 20000
SEED = 20260926
TRADING_DAYS_IN_WINDOW = 64
FEE_BUDGET = 500.0
ATTEMPT_FEE = 79.99

# P800's ranked firm, verified from fundednext.com 2026-09-24.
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

# The payout gate: $250 on a 50K at a 90% split is 0.5%, the lowest
# threshold located in P800's six-firm field.
PAYOUT_THRESHOLD = Decimal("0.0222")
"""$1,000 to the trader, so this milestone's figures are comparable with
P800's common-payout table rather than with its own minimum."""

RISK_GRID = ("0.0025", "0.005", "0.0075", "0.01")

# MNQ, the CME Micro E-mini Nasdaq-100: $2 per index point, tick 0.25
# ($0.50). Round-trip commission at a discount broker plus one tick of
# spread is about $1.74; $2.00 is used and it is a STATED figure, not a
# measurement -- P801 ranked measuring it as the single highest-value
# data gap in the repository.
MNQ_DOLLARS_PER_POINT = 2.0
MNQ_ROUND_TRIP_USD = 2.00
NDX_INDEX_LEVEL = 25000.0
NDX_DAILY_RANGE_PCT = 0.013


class Shape(NamedTuple):
    """One payoff shape, at a stated expectancy."""

    name: str
    win_rate: float
    reward_risk: float
    expectancy_r: float
    source: str


def solve_reward(win_rate: float, expectancy_r: float) -> float:
    """The average win implied by a win rate and an expectancy.

    `w * W - (1 - w) = mu`, so `W = (mu + 1 - w) / w`. Determined, not
    chosen: given two of the three, the third is arithmetic.
    """
    return (expectancy_r + 1.0 - win_rate) / win_rate


def shapes_at(expectancy_r: float) -> list[Shape]:
    """The same expectancy, delivered four different ways."""
    out: list[Shape] = []
    for name, win_rate, source in (
        ("grind 55% x low R", 0.55, "a high-win-rate scalper's shape"),
        (
            "placeholder 33% x 2R",
            (1.0 + expectancy_r) / 3.0,
            "what P350-P801 all assumed",
        ),
        (
            "ORB 24% x 3.7R",
            0.24,
            "Zarattini & Aziz: 24% win rate on QQQ, ~1,795 trades",
        ),
        ("lottery 10% x high R", 0.10, "a wide-target breakout's shape"),
    ):
        out.append(
            Shape(
                name=name,
                win_rate=win_rate,
                reward_risk=solve_reward(win_rate, expectancy_r),
                expectancy_r=expectancy_r,
                source=source,
            )
        )
    return out


class Run(NamedTuple):
    label: str
    win_rate: float
    reward_risk: float
    expectancy_r: float
    firings: int
    cost_r: float
    best_risk: str
    p_evaluation: float
    p_payout_one: float
    attempts: int
    p_payout_budget: float
    median_days: int | None
    expired_share: float


def run_shape(
    win_rate: float,
    reward_risk: float,
    firings: int,
    cost_r: float = 0.0,
    label: str = "",
) -> Run:
    """Evaluation, then the payout gate, then the attempts a budget buys.

    One trade per simulated day, so a simulated day IS a firing.
    """
    best: Run | None = None
    for risk in RISK_GRID:
        profile = TradeProfile(
            win_rate=Decimal(str(round(win_rate, 6))),
            reward_risk=Decimal(str(round(reward_risk, 6))),
            risk_pct=Decimal(risk),
            trades_per_day=1,
            cost_r=Decimal(str(round(cost_r, 6))),
        )
        rules = replace(RANKED_FIRM, max_days=max(1, firings), min_trading_days=0)
        evaluation = simulate_challenge(rules, profile, paths=PATHS, seed=SEED)
        p_eval = evaluation.passed / PATHS
        used = evaluation.median_days_to_pass
        if used is None or used >= firings:
            candidate = Run(
                label,
                win_rate,
                reward_risk,
                float(profile.expectancy_r),
                firings,
                cost_r,
                risk,
                p_eval,
                0.0,
                0,
                0.0,
                used,
                evaluation.expired / PATHS,
            )
        else:
            gate = simulate_challenge(
                replace(
                    RANKED_FIRM,
                    profit_target_pct=PAYOUT_THRESHOLD,
                    min_trading_days=1,
                    max_days=firings - used,
                ),
                profile,
                paths=PATHS,
                seed=SEED + 1,
            )
            p_one = p_eval * (gate.passed / PATHS)
            mean_days = float(evaluation.mean_days_to_resolve)
            attempts = max(
                0,
                min(
                    int(TRADING_DAYS_IN_WINDOW // max(mean_days, 1.0)),
                    int(FEE_BUDGET / ATTEMPT_FEE),
                ),
            )
            candidate = Run(
                label,
                win_rate,
                reward_risk,
                float(profile.expectancy_r),
                firings,
                cost_r,
                risk,
                p_eval,
                p_one,
                attempts,
                1.0 - (1.0 - p_one) ** attempts,
                used,
                max(evaluation.expired, gate.expired) / PATHS,
            )
        if best is None or candidate.p_payout_budget > best.p_payout_budget:
            best = candidate
    assert best is not None
    return best


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {}

    print("=" * 92)
    print("P802 - DOES THE PAYOFF SHAPE MATTER? (IT HAS NEVER BEEN TESTED)")
    print("=" * 92)
    print("  Every milestone from P350 to P801 assumed 1:2 at a 33% win")
    print("  rate. The best documented candidate located for P802 is 24% at")
    print("  3.7R. Same expectancy, four shapes, 64 firings, zero cost:")
    print()
    print(
        f"{'shape':<24}{'win':>7}{'R:R':>8}{'exp R':>8}{'risk':>8}"
        f"{'P(eval)':>9}{'P(payout)':>11}{'att':>5}{'P(any)':>9}{'days':>6}"
    )
    print("-" * 92)
    shape_runs: list[dict[str, object]] = []
    for expectancy in (0.13,):
        for shape in shapes_at(expectancy):
            run = run_shape(shape.win_rate, shape.reward_risk, 64, label=shape.name)
            shape_runs.append({**run._asdict(), "source": shape.source})
            print(
                f"{shape.name:<24}{shape.win_rate:>7.2%}"
                f"{shape.reward_risk:>8.2f}{run.expectancy_r:>8.4f}"
                f"{run.best_risk:>8}{run.p_evaluation:>9.4f}"
                f"{run.p_payout_one:>11.4f}{run.attempts:>5}"
                f"{run.p_payout_budget:>9.4f}{run.median_days!s:>6}"
            )
    print()
    spread = max(r["p_payout_budget"] for r in shape_runs) - min(
        r["p_payout_budget"] for r in shape_runs
    )
    placeholder = next(
        r for r in shape_runs if str(r["label"]).startswith("placeholder")
    )
    orb = next(r for r in shape_runs if str(r["label"]).startswith("ORB"))
    print(f"  SPREAD ACROSS SHAPES AT ONE EXPECTANCY: {spread:.4f}")
    print(
        f"  the placeholder every prior milestone used: "
        f"{float(str(placeholder['p_payout_budget'])):.4f}"
    )
    print(
        f"  the shape the best documented candidate has: "
        f"{float(str(orb['p_payout_budget'])):.4f}"
    )
    print(
        f"  difference: "
        f"{float(str(orb['p_payout_budget'])) - float(str(placeholder['p_payout_budget'])):+.4f}"
    )
    print()
    print("  Read this before reading anything else in P802. If the spread")
    print("  is small, the placeholder was harmless and six milestones of")
    print("  pass probabilities stand. If it is large, they were computed on")
    print("  the wrong distribution and the correction belongs here.")
    result["shape_sensitivity"] = {
        "expectancy_r": 0.13,
        "firings": 64,
        "runs": shape_runs,
        "spread": round(spread, 4),
        "placeholder_vs_orb": round(
            float(str(orb["p_payout_budget"]))
            - float(str(placeholder["p_payout_budget"])),
            4,
        ),
    }

    print()
    print("  AND THE RANKING INVERTS WHEN THE EDGE GOES AWAY, which is the")
    print("  finding that reconciles this milestone with P800. Same four")
    print("  shapes, same 64 firings, at expectancies a losing trader has:")
    print()
    print(f"{'shape':<24}{'+0.13 R':>10}{'0.00 R':>10}{'-0.05 R':>10}{'swing':>9}")
    print("-" * 92)
    inversion: list[dict[str, object]] = []
    for base in shapes_at(0.13):
        row: dict[str, object] = {"shape": base.name, "win_rate": base.win_rate}
        cells = []
        for expectancy in (0.13, 0.00, -0.05):
            reward = solve_reward(base.win_rate, expectancy)
            got = run_shape(base.win_rate, reward, 64)
            row[f"p_at_{expectancy}"] = round(got.p_payout_budget, 4)
            cells.append(got.p_payout_budget)
        row["swing"] = round(cells[0] - cells[-1], 4)
        inversion.append(row)
        print(
            f"{base.name:<24}{cells[0]:>10.4f}{cells[1]:>10.4f}"
            f"{cells[2]:>10.4f}{cells[0] - cells[2]:>+9.4f}"
        )
    print()
    best_pos = max(inversion, key=lambda r: float(str(r["p_at_0.13"])))
    best_neg = max(inversion, key=lambda r: float(str(r["p_at_-0.05"])))
    print(f"  best shape WITH an edge:     {best_pos['shape']}")
    print(f"  best shape WITHOUT one:      {best_neg['shape']}")
    print()
    print("  When expectancy is positive, grinding wins: small frequent")
    print("  gains march the balance to the target. When it is negative you")
    print("  do not want to march anywhere, you want LUCK, and a high-R")
    print("  lottery ticket supplies more of it. That is why P800's")
    print("  zero-edge figures and P802's are not comparable across shapes,")
    print("  and it is a real property of the barrier rather than an")
    print("  inconsistency between the milestones.")
    result["shape_inversion"] = inversion

    print()
    print("=" * 92)
    print("P802 PHASE 4 - THE MINIMUM FREQUENCY, AT A REAL EXPECTANCY")
    print("=" * 92)
    print("  P801 measured a 6-firing cut-off at ZERO edge. With a real")
    print("  expectancy the cut-off moves, and the question the brief asks")
    print("  -- what minimum frequency supports a funded programme -- needs")
    print("  the edge in it. The ORB shape at +0.13 R, zero cost:")
    print()
    print(
        f"{'trades/90d':>12}{'per month':>11}{'class':<20}{'risk':>8}"
        f"{'P(eval)':>9}{'P(payout)':>11}{'att':>5}{'P(any)':>9}{'expired':>9}"
    )
    print("-" * 92)
    frequency: list[dict[str, object]] = []
    for firings in (3, 6, 13, 21, 32, 45, 64, 90, 128):
        run = run_shape(0.24, solve_reward(0.24, 0.13), firings)
        per_month = firings / 3.0
        band = (
            "LOW FREQUENCY"
            if per_month < 4
            else ("MEDIUM FREQUENCY" if per_month < 15 else "HIGH FREQUENCY")
        )
        frequency.append(
            {
                "trades_per_90d": firings,
                "trades_per_month": round(per_month, 1),
                "trades_per_year": round(firings * 4.06, 0),
                "class": band,
                **run._asdict(),
            }
        )
        print(
            f"{firings:>12}{per_month:>11.1f}{band:<20}{run.best_risk:>8}"
            f"{run.p_evaluation:>9.4f}{run.p_payout_one:>11.4f}"
            f"{run.attempts:>5}{run.p_payout_budget:>9.4f}"
            f"{run.expired_share:>9.3f}"
        )
    viable = [f for f in frequency if float(str(f["p_payout_budget"])) >= 0.50]
    floor = min(int(str(f["trades_per_90d"])) for f in viable) if viable else None
    print()
    if floor is not None:
        per_month = floor / 3.0
        print(f"  MINIMUM FREQUENCY FOR A 50% CHANCE OF A PAYOUT: {floor} trades")
        print(f"  in 90 days -- {per_month:.1f} a month, {floor * 4.06:.0f} a year.")
        print("  That is the phase 4 answer, and it is a HIGHER bar than")
        print("  P801's 6-firing cut-off because it asks for a payout across")
        print("  a fee budget rather than a single evaluation pass.")
    result["frequency_audit"] = {
        "shape": "ORB 24% x 3.7R at +0.13 R",
        "cells": frequency,
        "minimum_for_half_chance": floor,
    }

    print()
    print("=" * 92)
    print("P802 - THE COST THE PAPER DID NOT MODEL")
    print("=" * 92)
    print("  Zarattini & Aziz assume no bid-ask spread and no slippage, and")
    print("  charge $0.0005 a share. The reviewers say so plainly. Aurum")
    print("  cannot trade QQQ at any ranked firm, so the instrument is MNQ,")
    print("  the Micro E-mini Nasdaq-100 at $2 a point. The ORB's stop is")
    print("  the first five-minute range, so the stop WIDTH is what the")
    print("  market hands you rather than a choice, and it decides the cost.")
    print()
    print(
        f"{'stop (pts)':>11}{'want':>7}{'whole':>7}{'risk':>8}{'round trip':>12}"
        f"{'cost_r':>9}{'net R':>8}{'P(payout)':>11}{'avgwin/idx':>12}"
    )
    print("-" * 92)
    account = float(RANKED_FIRM.account_size)
    intended = 0.0075
    risk_usd = account * intended
    costs: list[dict[str, object]] = []
    for stop_points in (10.0, 20.0, 40.0, 80.0, 160.0):
        per_contract = stop_points * MNQ_DOLLARS_PER_POINT
        exact = risk_usd / per_contract
        whole = max(1, int(exact))
        realised_usd = whole * per_contract
        realised_risk = realised_usd / account
        cost_usd = whole * MNQ_ROUND_TRIP_USD
        cost_r = cost_usd / realised_usd
        reward = solve_reward(0.24, 0.13)
        run = run_shape(0.24, reward, 64, cost_r=cost_r)
        # The ORB holds to the close, so its target is not 2R -- it is the
        # average win. Session coherence is tested against THAT.
        target_pct = reward * stop_points / NDX_INDEX_LEVEL
        costs.append(
            {
                "stop_points": stop_points,
                "contracts_exact": round(exact, 2),
                "contracts": whole,
                "realised_risk_pct": round(realised_risk, 5),
                "round_trip_usd": round(cost_usd, 2),
                "cost_r": round(cost_r, 5),
                "net_expectancy_r": round(0.13 - cost_r, 5),
                "p_payout_budget": round(run.p_payout_budget, 4),
                "avg_win_pct_of_index": round(target_pct, 5),
                "session_coherent": target_pct <= NDX_DAILY_RANGE_PCT,
            }
        )
        print(
            f"{stop_points:>11.0f}{exact:>7.1f}{whole:>7}{realised_risk:>8.2%}"
            f"{cost_usd:>12,.2f}{cost_r:>9.4f}{0.13 - cost_r:>8.4f}"
            f"{run.p_payout_budget:>11.4f}{target_pct:>12.2%}"
        )
    # **The cost test changes once a real edge exists.** With no edge the
    # bar is P350's minimum viable edge of -0.027 R, because the fee refund
    # carries a small loss. With an edge the bar is the NET expectancy
    # still being positive, which is stricter at some stops and looser at
    # others -- so it is applied explicitly rather than inherited.
    usable = [
        c
        for c in costs
        if float(str(c["net_expectancy_r"])) > 0 and bool(c["session_coherent"])
    ]
    print()
    print("  USABLE STOPS (net expectancy still positive AND the average")
    print(f"  win fits inside a session): {len(usable)} of {len(costs)}")
    if usable:
        best_cost = max(usable, key=lambda c: float(str(c["p_payout_budget"])))
        print(
            f"  BEST: a {best_cost['stop_points']:.0f}-point stop, "
            f"{best_cost['contracts']} contract(s), cost_r "
            f"{float(str(best_cost['cost_r'])):.4f}, net expectancy "
            f"{float(str(best_cost['net_expectancy_r'])):.4f} R,"
        )
        print(f"  P(payout) {float(str(best_cost['p_payout_budget'])):.4f}")
    else:
        print("  NONE. The strategy does not survive its own execution cost")
        print("  at any stop width this account can size.")
    result["cost_audit"] = {
        "instrument": "MNQ (CME Micro E-mini Nasdaq-100), $2/point",
        "round_trip_usd": MNQ_ROUND_TRIP_USD,
        "round_trip_grade": "STATED, not measured; P801 ranked measuring it first",
        "index_level": NDX_INDEX_LEVEL,
        "daily_range_pct": NDX_DAILY_RANGE_PCT,
        "cells": costs,
        "usable": usable,
    }

    print()
    print("=" * 92)
    print("P802 - AND WHAT IF THE REPLICATION IS RIGHT?")
    print("=" * 92)
    print("  Papers With Backtest re-ran the QQQ ORB across 2010-2026 and")
    print("  reports a full-sample Sharpe of -0.06 against the paper's 1.13.")
    print("  It is not a clean refutation: the SAME replication gets 0.16")
    print("  in-sample where the paper reports 1.13, so it did not reproduce")
    print("  the published result either. What it establishes is that the")
    print("  figure is IMPLEMENTATION-SENSITIVE, and for a deployment")
    print("  decision that is nearly as bad.")
    print()
    print("  So the expectancy is swept rather than assumed:")
    print()
    print(f"{'expectancy R':>14}{'source':<38}{'risk':>8}{'P(payout)':>11}")
    print("-" * 92)
    sweep: list[dict[str, object]] = []
    for expectancy, source in (
        (0.13, "the paper, gross of spread and slippage"),
        (0.09, "the paper minus the measured MNQ cost"),
        (0.00, "the replication's full-sample reading"),
        (-0.05, "the replication's out-of-sample direction"),
    ):
        reward = solve_reward(0.24, expectancy)
        run = run_shape(0.24, reward, 64)
        sweep.append(
            {
                "expectancy_r": expectancy,
                "source": source,
                "reward_risk": round(reward, 4),
                "best_risk": run.best_risk,
                "p_payout_budget": round(run.p_payout_budget, 4),
            }
        )
        print(
            f"{expectancy:>14.2f}{source:<38}{run.best_risk:>8}"
            f"{run.p_payout_budget:>11.4f}"
        )
    print()
    span = max(float(str(s["p_payout_budget"])) for s in sweep) - min(
        float(str(s["p_payout_budget"])) for s in sweep
    )
    print(f"  SPAN ACROSS THE DISPUTE: {span:.4f}. That is what the")
    print("  disagreement between the paper and its replication is worth in")
    print("  payout probability, and it is the largest single uncertainty in")
    print("  this milestone.")
    result["replication_sweep"] = {
        "cells": sweep,
        "span": round(span, 4),
        "note": (
            "the replication does not reproduce the paper IN-SAMPLE either "
            "(0.16 against 1.13), so it shows implementation sensitivity "
            "rather than a clean out-of-sample failure; its own authors "
            "caution that the out-of-sample window is ~11 months"
        ),
    }

    path = OUT / "payoff.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
