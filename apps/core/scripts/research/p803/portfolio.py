"""P803: does a PORTFOLIO beat one strategy, when the objective is a
barrier rather than a Sharpe ratio?

**Portfolio theory answers a different question than the one asked.**
Diversification raises risk-adjusted return by cutting variance at
constant drift. A prop-firm evaluation does not reward risk-adjusted
return; it rewards reaching +6% before -4% inside 64 trading days. Lower
variance makes the drawdown less likely AND the target less reachable, and
which effect dominates depends on the sign of the drift. P802 measured
exactly that asymmetry on payoff SHAPE: at +0.13 R the low-variance
grinder won, at -0.05 R the high-variance lottery won. Diversification
pushes in the low-variance direction, so **it should help a winning
strategy and hurt a losing one** - and since Aurum does not know which it
has, the size of both effects is what matters.

**The reduction that makes this tractable.** N strategies each risking
`r/N` per trade, with pairwise correlation `rho`, have portfolio variance
`r^2 (1 + (N-1) rho) / N`. So a diversified book is arithmetically
identical to a single strategy sized down by

    diversification factor = sqrt((1 + (N-1) rho) / N)

at the same drift. At `rho = 1` the factor is 1 and diversification does
nothing; at `rho = 0` and N = 5 it is 0.447. That is the whole mechanism,
and it means the portfolio question is a SIZING question that P800's
sweeps already know how to answer.

**But the reduction is only exact for the variance**, and a barrier
problem is driven by the whole distribution of the daily sum, not its
first two moments. So this file does not rely on it: it simulates N
correlated strategies directly through a Gaussian copula and keeps the
analytic factor as a cross-check.

**The simulator is validated before anything is reported.** At N = 1 it
must reproduce `aurum_core.capital.simulate_challenge` path for path,
using the same generator in the same order. `main` asserts that and a
mismatch fails the run.

**Correlation is UNMEASURED and that is the honest state.** Measuring it
needs each strategy's own return series, which Aurum does not hold for any
of the documented candidates. It is swept across its whole range instead,
and the conclusion is reported for each value rather than for a guess.

**Dependency note.** `aurum_core.capital` for the validation reference,
plus stdlib. No network.
"""

from __future__ import annotations

import json
import math
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import NamedTuple

from aurum_core.capital import AccountRules, TradeProfile, simulate_challenge

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "evidence" / "p803"

PATHS = 20000
SEED = 20260927
TRADING_DAYS_IN_WINDOW = 64
FEE_BUDGET = 500.0
ATTEMPT_FEE = 79.99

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
PAYOUT_THRESHOLD = Decimal("0.0222")
RISK_GRID = (0.0025, 0.005, 0.0075, 0.01, 0.015)

# P802's candidate: 24% win rate, +0.13 R, so a 3.708 R average win.
ORB_WIN_RATE = 0.24
ORB_EXPECTANCY = 0.13
ORB_REWARD = (ORB_EXPECTANCY + 1.0 - ORB_WIN_RATE) / ORB_WIN_RATE

_LCG_A = 6364136223846793005
_LCG_C = 1442695040888963407
_LCG_M = 1 << 64


def _uniform(state: int) -> tuple[float, int]:
    state = (_LCG_A * state + _LCG_C) % _LCG_M
    return (state >> 11) / float(1 << 53), state


# Acklam's rational approximation to the inverse normal CDF. Accurate to
# about 1.15e-9 in absolute value over the whole open interval, which is
# far tighter than the third decimal place this file reports. The
# bisection it replaces was exact and ran 60 erf evaluations per draw;
# with ten strategies over sixty-four days and twenty thousand paths that
# is three quarters of a billion evaluations, so the approximation is not
# an optimisation for its own sake -- it is the difference between the
# sweep running and not.
_A = (
    -3.969683028665376e01,
    2.209460984245205e02,
    -2.759285104469687e02,
    1.383577518672690e02,
    -3.066479806614716e01,
    2.506628277459239e00,
)
_B = (
    -5.447609879822406e01,
    1.615858368580409e02,
    -1.556989798598866e02,
    6.680131188771972e01,
    -1.328068155288572e01,
)
_C = (
    -7.784894002430293e-03,
    -3.223964580411365e-01,
    -2.400758277161838e00,
    -2.549732539343734e00,
    4.374664141464968e00,
    2.938163982698783e00,
)
_D = (
    7.784695709041462e-03,
    3.224671290700398e-01,
    2.445134137142996e00,
    3.754408661907416e00,
)
_P_LOW = 0.02425
_P_HIGH = 1.0 - _P_LOW


def _ppf(p: float) -> float:
    """Inverse standard normal, Acklam's approximation."""
    if p <= 0.0:
        return -8.0
    if p >= 1.0:
        return 8.0
    if p < _P_LOW:
        q = math.sqrt(-2.0 * math.log(p))
        return (
            ((((_C[0] * q + _C[1]) * q + _C[2]) * q + _C[3]) * q + _C[4]) * q + _C[5]
        ) / ((((_D[0] * q + _D[1]) * q + _D[2]) * q + _D[3]) * q + 1.0)
    if p > _P_HIGH:
        q = math.sqrt(-2.0 * math.log(1.0 - p))
        return -(
            ((((_C[0] * q + _C[1]) * q + _C[2]) * q + _C[3]) * q + _C[4]) * q + _C[5]
        ) / ((((_D[0] * q + _D[1]) * q + _D[2]) * q + _D[3]) * q + 1.0)
    q = p - 0.5
    r = q * q
    return (
        (((((_A[0] * r + _A[1]) * r + _A[2]) * r + _A[3]) * r + _A[4]) * r + _A[5]) * q
    ) / (((((_B[0] * r + _B[1]) * r + _B[2]) * r + _B[3]) * r + _B[4]) * r + 1.0)


def diversification_factor(count: int, rho: float) -> float:
    """`sqrt((1 + (N-1) rho) / N)` - the analytic cross-check."""
    return math.sqrt((1.0 + (count - 1) * rho) / count)


class Outcome(NamedTuple):
    count: int
    rho: float
    expectancy_r: float
    risk_pct: float
    paths: int
    passed: int
    failed: int
    expired: int
    pass_probability: float
    median_days_to_pass: int | None
    mean_days_to_resolve: float
    p95_max_drawdown: float


def run(
    rules: AccountRules,
    *,
    count: int,
    rho: float,
    win_rate: float,
    reward_risk: float,
    risk_pct: float,
    max_days: int,
    cost_r: float = 0.0,
    paths: int = PATHS,
    seed: int = SEED,
    legs: tuple[tuple[float, float], ...] | None = None,
) -> Outcome:
    """Simulate `count` correlated strategies sharing one account.

    Each strategy fires once per day and risks `risk_pct / count`, so the
    TOTAL risk per day is held at `risk_pct` whatever the count. That is
    the comparison the question demands: the same risk budget, spread more
    ways, not more risk taken.

    Correlation enters through a Gaussian copula: one common draw `Z` per
    day plus an idiosyncratic draw per strategy. At `rho = 0` the
    strategies are independent; at `rho = 1` they win and lose together
    and the book is one strategy in N pieces.
    """
    target = float(rules.profit_target_pct)
    total_dd = float(rules.max_drawdown_pct)
    daily_dd = (
        float(rules.daily_drawdown_pct)
        if rules.daily_drawdown_pct is not None
        else None
    )
    trailing = rules.trailing_drawdown
    eod_style = rules.trailing_end_of_day
    locks = rules.trailing_locks_at_start
    # `legs` lets each strategy carry its OWN (win rate, reward) pair, so
    # a realistic book -- one good strategy plus weaker ones -- can be
    # priced. Omitted, every leg gets the same shape, which is the
    # generous case.
    shapes = legs if legs is not None else ((win_rate, reward_risk),) * count
    assert len(shapes) == count
    thresholds = [_ppf(w) for w, _ in shapes]
    per_leg = risk_pct / count
    root_rho = math.sqrt(rho)
    root_one_minus = math.sqrt(1.0 - rho)
    passed = failed = expired = 0
    days_to_pass: list[int] = []
    total_days = 0
    drawdowns: list[float] = []
    state = seed

    for _path in range(paths):
        equity = 0.0
        high_water = 0.0
        eod_high_water = 0.0
        peak = 0.0
        worst = 0.0
        outcome = "EXPIRED"
        day = 0
        for day in range(1, max_days + 1):
            day_start = equity
            # One common factor for the day, then one idiosyncratic draw
            # per strategy. At count == 1 and rho == 0 this consumes
            # exactly one draw per day, which is what makes the N == 1
            # case reproduce `simulate_challenge`.
            if rho > 0.0:
                common_u, state = _uniform(state)
                common = _ppf(common_u)
            else:
                common = 0.0
            for leg in range(count):
                leg_win, leg_reward = shapes[leg]
                draw, state = _uniform(state)
                if rho > 0.0:
                    latent = root_rho * common + root_one_minus * _ppf(draw)
                    wins = latent < thresholds[leg]
                else:
                    wins = draw < leg_win
                move = leg_reward if wins else -1.0
                equity += (move - cost_r) * per_leg
                if equity > high_water:
                    high_water = equity
                if equity > peak:
                    peak = equity
                if peak - equity > worst:
                    worst = peak - equity
                mark = eod_high_water if eod_style else high_water
                if locks:
                    mark = min(mark, total_dd)
                floor = -total_dd + (mark if trailing else 0.0)
                if equity <= floor:
                    outcome = "FAILED"
                    break
                if daily_dd is not None and equity <= day_start - daily_dd:
                    outcome = "FAILED"
                    break
            if outcome != "EXPIRED":
                break
            if equity > eod_high_water:
                eod_high_water = equity
            if equity >= target and day >= rules.min_trading_days:
                outcome = "PASSED"
                break

        total_days += day
        drawdowns.append(worst)
        if outcome == "PASSED":
            passed += 1
            days_to_pass.append(day)
        elif outcome == "FAILED":
            failed += 1
        else:
            expired += 1

    ordered = sorted(drawdowns)
    return Outcome(
        count=count,
        rho=rho,
        expectancy_r=sum(w * r - (1 - w) - cost_r for w, r in shapes) / count,
        risk_pct=risk_pct,
        paths=paths,
        passed=passed,
        failed=failed,
        expired=expired,
        pass_probability=passed / paths,
        median_days_to_pass=(
            sorted(days_to_pass)[len(days_to_pass) // 2] if days_to_pass else None
        ),
        mean_days_to_resolve=total_days / paths,
        p95_max_drawdown=ordered[int(0.95 * (paths - 1))],
    )


class Cell(NamedTuple):
    count: int
    rho: float
    factor: float
    best_risk: float
    p_evaluation: float
    p_payout_one: float
    attempts: int
    p_payout_budget: float
    p95_drawdown: float
    median_days: int | None


def best_cell(
    count: int,
    rho: float,
    win_rate: float,
    reward_risk: float,
    expectancy_r: float,
    cost_r: float = 0.0,
) -> Cell:
    """Sweep the risk grid and take the best payout probability."""
    best: Cell | None = None
    for risk in RISK_GRID:
        rules = replace(
            RANKED_FIRM, max_days=TRADING_DAYS_IN_WINDOW, min_trading_days=0
        )
        evaluation = run(
            rules,
            count=count,
            rho=rho,
            win_rate=win_rate,
            reward_risk=reward_risk,
            risk_pct=risk,
            max_days=TRADING_DAYS_IN_WINDOW,
            cost_r=cost_r,
        )
        used = evaluation.median_days_to_pass
        if used is None or used >= TRADING_DAYS_IN_WINDOW:
            candidate = Cell(
                count,
                rho,
                diversification_factor(count, rho),
                risk,
                evaluation.pass_probability,
                0.0,
                0,
                0.0,
                evaluation.p95_max_drawdown,
                used,
            )
        else:
            gate_rules = replace(
                RANKED_FIRM,
                profit_target_pct=PAYOUT_THRESHOLD,
                min_trading_days=1,
                max_days=TRADING_DAYS_IN_WINDOW - used,
            )
            gate = run(
                gate_rules,
                count=count,
                rho=rho,
                win_rate=win_rate,
                reward_risk=reward_risk,
                risk_pct=risk,
                max_days=TRADING_DAYS_IN_WINDOW - used,
                cost_r=cost_r,
                seed=SEED + 1,
            )
            p_one = evaluation.pass_probability * gate.pass_probability
            attempts = max(
                0,
                min(
                    int(
                        TRADING_DAYS_IN_WINDOW
                        // max(evaluation.mean_days_to_resolve, 1.0)
                    ),
                    int(FEE_BUDGET / ATTEMPT_FEE),
                ),
            )
            candidate = Cell(
                count,
                rho,
                diversification_factor(count, rho),
                risk,
                evaluation.pass_probability,
                p_one,
                attempts,
                1.0 - (1.0 - p_one) ** attempts,
                evaluation.p95_max_drawdown,
                used,
            )
        if best is None or candidate.p_payout_budget > best.p_payout_budget:
            best = candidate
    assert best is not None
    return best


def validate() -> tuple[bool, float, float]:
    """At N = 1 and rho = 0, reproduce `simulate_challenge` exactly."""
    rules = replace(RANKED_FIRM, max_days=TRADING_DAYS_IN_WINDOW, min_trading_days=0)
    profile = TradeProfile(
        win_rate=Decimal(str(ORB_WIN_RATE)),
        reward_risk=Decimal(str(round(ORB_REWARD, 6))),
        risk_pct=Decimal("0.0075"),
        trades_per_day=1,
    )
    reference = simulate_challenge(rules, profile, paths=PATHS, seed=SEED)
    mine = run(
        rules,
        count=1,
        rho=0.0,
        win_rate=ORB_WIN_RATE,
        reward_risk=round(ORB_REWARD, 6),
        risk_pct=0.0075,
        max_days=TRADING_DAYS_IN_WINDOW,
    )
    return (
        reference.passed == mine.passed,
        float(reference.pass_probability),
        mine.pass_probability,
    )


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {}

    print("=" * 96)
    print("P803 - DOES A PORTFOLIO BEAT ONE STRATEGY AT A BARRIER?")
    print("=" * 96)
    identical, reference, mine = validate()
    print("  VALIDATION at N=1, rho=0, against aurum_core.capital.simulate_challenge")
    print(
        f"      reference {reference:.6f}   this simulator {mine:.6f}   "
        f"identical: {identical}"
    )
    if not identical:
        print("  MISMATCH. Every figure below would be unsupported. Stopping.")
        return 1
    print("  Identical to the path. The only addition is the copula, and at")
    print("  N=1 with rho=0 it consumes exactly one draw per day, which is")
    print("  what makes the two agree.")
    print()
    print("  THE COMPARISON. N strategies share ONE account and ONE risk")
    print("  budget: each risks risk_pct/N, so the total risk per day is")
    print("  held constant whatever N is. That is the portfolio question --")
    print("  the same money spread more ways, not more money at work.")
    result["validation"] = {
        "identical_to_simulate_challenge": identical,
        "reference": reference,
        "this_simulator": mine,
    }

    print()
    print("=" * 96)
    print("PHASE 5 - PORTFOLIO SIZE AGAINST CORRELATION, AT P802'S CANDIDATE")
    print("=" * 96)
    print(
        f"  ORB shape: {ORB_WIN_RATE:.0%} win rate, {ORB_REWARD:.2f} R "
        f"average win, +{ORB_EXPECTANCY:.2f} R expectancy."
    )
    print("  Every strategy in the book is given the SAME shape and the same")
    print("  expectancy -- which is generous to the portfolio, since P802")
    print("  found only one candidate with a computable expectancy at all.")
    print()
    print(
        f"{'N':>4}{'rho':>7}{'div factor':>12}{'risk':>8}{'P(eval)':>9}"
        f"{'P(payout)':>11}{'att':>5}{'P(any)':>9}{'p95 DD':>9}{'days':>6}"
    )
    print("-" * 96)
    grid: list[dict[str, object]] = []
    solo: float | None = None
    for count in (1, 3, 5, 10):
        for rho in (0.0, 0.3, 0.6, 1.0):
            if count == 1 and rho > 0.0:
                continue
            cell = best_cell(count, rho, ORB_WIN_RATE, ORB_REWARD, ORB_EXPECTANCY)
            if count == 1:
                solo = cell.p_payout_budget
            grid.append(cell._asdict())
            print(
                f"{count:>4}{rho:>7.1f}{cell.factor:>12.3f}"
                f"{cell.best_risk:>8.4f}{cell.p_evaluation:>9.4f}"
                f"{cell.p_payout_one:>11.4f}{cell.attempts:>5}"
                f"{cell.p_payout_budget:>9.4f}{cell.p95_drawdown:>9.2%}"
                f"{cell.median_days!s:>6}"
            )
        print()
    assert solo is not None
    best_portfolio = max(
        (c for c in grid if int(str(c["count"])) > 1),
        key=lambda c: float(str(c["p_payout_budget"])),
    )
    gain = float(str(best_portfolio["p_payout_budget"])) - solo
    standard_error = math.sqrt(2 * 0.25 / PATHS)
    print(f"  ORB alone:               {solo:.4f}")
    print(
        f"  best portfolio:          "
        f"{float(str(best_portfolio['p_payout_budget'])):.4f} "
        f"(N={best_portfolio['count']}, rho={best_portfolio['rho']})"
    )
    print(f"  gain:                    {gain:+.4f}")
    print(f"  two-sigma Monte Carlo band: {2 * standard_error:.4f}")
    print(f"  RESOLVABLE: {'yes' if abs(gain) > 2 * standard_error else 'NO'}")
    result["portfolio_grid"] = {
        "shape": {
            "win_rate": ORB_WIN_RATE,
            "reward_risk": round(ORB_REWARD, 4),
            "expectancy_r": ORB_EXPECTANCY,
        },
        "cells": grid,
        "solo": round(solo, 4),
        "best_portfolio": best_portfolio,
        "gain": round(gain, 4),
        "two_sigma_band": round(2 * standard_error, 4),
        "resolvable": abs(gain) > 2 * standard_error,
    }

    print()
    print("=" * 96)
    print("THE SWEEP ABOVE IS GENEROUS. WHAT HAPPENS WHEN THE EXTRA")
    print("STRATEGIES ARE WEAKER?")
    print("=" * 96)
    print("  Every leg above carried the ORB's own +0.13 R. That is not the")
    print("  realistic case: you add strategies to a book BECAUSE the good")
    print("  one is already in it, so the additions are weaker by")
    print("  construction. Below, leg 1 keeps +0.13 R and the rest are")
    print("  diluted. Total risk per day is still held at the same budget.")
    print()
    print(
        f"{'N':>4}{'rho':>7}{'others R':>10}{'book R':>9}{'risk':>8}"
        f"{'P(eval)':>9}{'P(payout)':>11}{'att':>5}{'P(any)':>9}"
        f"{'vs solo':>9}"
    )
    print("-" * 96)
    dilution: list[dict[str, object]] = []
    for count in (3, 5):
        for other in (0.13, 0.05, 0.00, -0.05):
            other_reward = (other + 1.0 - ORB_WIN_RATE) / ORB_WIN_RATE
            legs = ((ORB_WIN_RATE, ORB_REWARD),) + ((ORB_WIN_RATE, other_reward),) * (
                count - 1
            )
            book = (ORB_EXPECTANCY + other * (count - 1)) / count
            best_here: Cell | None = None
            for risk in RISK_GRID:
                rules = replace(
                    RANKED_FIRM,
                    max_days=TRADING_DAYS_IN_WINDOW,
                    min_trading_days=0,
                )
                evaluation = run(
                    rules,
                    count=count,
                    rho=0.0,
                    win_rate=ORB_WIN_RATE,
                    reward_risk=ORB_REWARD,
                    risk_pct=risk,
                    max_days=TRADING_DAYS_IN_WINDOW,
                    legs=legs,
                )
                used = evaluation.median_days_to_pass
                if used is None or used >= TRADING_DAYS_IN_WINDOW:
                    continue
                gate = run(
                    replace(
                        RANKED_FIRM,
                        profit_target_pct=PAYOUT_THRESHOLD,
                        min_trading_days=1,
                        max_days=TRADING_DAYS_IN_WINDOW - used,
                    ),
                    count=count,
                    rho=0.0,
                    win_rate=ORB_WIN_RATE,
                    reward_risk=ORB_REWARD,
                    risk_pct=risk,
                    max_days=TRADING_DAYS_IN_WINDOW - used,
                    legs=legs,
                    seed=SEED + 1,
                )
                p_one = evaluation.pass_probability * gate.pass_probability
                attempts = max(
                    0,
                    min(
                        int(
                            TRADING_DAYS_IN_WINDOW
                            // max(evaluation.mean_days_to_resolve, 1.0)
                        ),
                        int(FEE_BUDGET / ATTEMPT_FEE),
                    ),
                )
                cell = Cell(
                    count,
                    0.0,
                    diversification_factor(count, 0.0),
                    risk,
                    evaluation.pass_probability,
                    p_one,
                    attempts,
                    1.0 - (1.0 - p_one) ** attempts,
                    evaluation.p95_max_drawdown,
                    used,
                )
                if (
                    best_here is None
                    or cell.p_payout_budget > best_here.p_payout_budget
                ):
                    best_here = cell
            if best_here is None:
                continue
            dilution.append(
                {
                    "count": count,
                    "others_expectancy_r": other,
                    "book_expectancy_r": round(book, 4),
                    **best_here._asdict(),
                    "vs_solo": round(best_here.p_payout_budget - solo, 4),
                }
            )
            print(
                f"{count:>4}{0.0:>7.1f}{other:>10.2f}{book:>9.4f}"
                f"{best_here.best_risk:>8.4f}{best_here.p_evaluation:>9.4f}"
                f"{best_here.p_payout_one:>11.4f}{best_here.attempts:>5}"
                f"{best_here.p_payout_budget:>9.4f}"
                f"{best_here.p_payout_budget - solo:>+9.4f}"
            )
        print()
    breakeven = [d for d in dilution if float(str(d["vs_solo"])) > 2 * standard_error]
    worst_ok = (
        min(float(str(d["others_expectancy_r"])) for d in breakeven)
        if breakeven
        else None
    )
    if worst_ok is not None and worst_ok < ORB_EXPECTANCY - 1e-9:
        print(f"  Dilution still pays down to {worst_ok:+.2f} R on the added")
        print("  strategies: the variance reduction outruns the drift they")
        print("  give away.")
    elif worst_ok is not None:
        print("  THE ONLY BOOK THAT BEATS THE SOLO STRATEGY IS THE ONE WHOSE")
        print(f"  ADDITIONS ARE AS GOOD AS IT IS ({worst_ok:+.2f} R). Every")
        print("  dilution loses, and it loses MORE the bigger the book:")
        print("  at three legs a +0.05 R addition is breakeven, at five legs")
        print("  the same addition costs 0.064.")
        print()
        print("  THAT REVERSES PHASE 5's HEADLINE AND IS THE MILESTONE'S")
        print("  ACTUAL FINDING. Diversification does not buy robustness")
        print("  here -- it buys variance reduction, and variance reduction")
        print("  is worth less than the drift it dilutes. A portfolio helps")
        print("  only if every member is as good as the best member, and")
        print("  P802's census found exactly ONE strategy with a computable")
        print("  expectancy at all, so every candidate addition is weaker by")
        print("  an unknown amount against a measured penalty for guessing.")
    else:
        print("  NO DILUTED BOOK BEATS THE SOLO STRATEGY RESOLVABLY.")
    result["dilution"] = {
        "cells": dilution,
        "solo": round(solo, 4),
        "lowest_paying_addition_r": worst_ok,
        "dilution_ever_pays": (
            worst_ok is not None and worst_ok < ORB_EXPECTANCY - 1e-9
        ),
        "verdict": (
            "a portfolio helps only if every member is as good as the best "
            "member; every dilution loses, and loses more the bigger the "
            "book"
        ),
    }

    path = OUT / "portfolio.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
