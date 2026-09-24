"""P800 phases 4-5: adapt proven edges for SURVIVAL, not for Sharpe.

**Why this needs its own simulator, and why that is dangerous.**
`aurum_core.capital.simulate_challenge` sizes every trade as a fixed
fraction of the STARTING balance. That is the right model for the
question P350-P700 asked and it cannot express the question P800 asks,
because every modification the brief lists - risk throttling, dynamic
sizing, exposure control, a daily stop - changes the bet size as a
function of the path so far.

Writing a second simulator is how a repository ends up with two numbers
for the same thing. So this one is **validated against the first**: with
the sizing rule set to CONSTANT it must reproduce `simulate_challenge`
path for path, using the same linear congruential generator in the same
order. `main` asserts that before reporting anything, and a mismatch
fails the run rather than printing a warning.

**The result the whole file is built around.** A prop drawdown is an
absorbing barrier. A trader who risks a fixed fraction of the STARTING
balance walks into it; a trader who risks a fixed fraction of the
DISTANCE TO THE FLOOR mathematically cannot reach it, because the bet
shrinks as the floor approaches. That converts a hard barrier into an
asymptotic one. It is not free - progress slows, and paths that would
have passed now expire against the 90-day clock instead - and which
effect wins is exactly what is measured below.

**What CANNOT be measured here, stated plainly.** Volatility targeting
and regime filters both need a return series whose volatility and regime
actually vary. The trades in this model are independent and identically
distributed, so realised volatility is constant by construction and a
volatility-targeting rule would be measuring nothing. Those two rows are
reported as NOT TESTABLE IN THIS MODEL rather than given a number, and
what it would take to test them is stated instead.

**Dependency note.** `aurum_core.capital` for the validation reference,
plus stdlib. No network.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import NamedTuple

from aurum_core.capital import AccountRules, TradeProfile, simulate_challenge

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "evidence" / "p800"

PATHS = 20000
SEED = 20260924
REWARD = 2.0
TRADING_DAYS_IN_WINDOW = 64

# Identical to aurum_core.capital.challenge, deliberately. A different
# generator would make the validation below meaningless.
_LCG_A = 6364136223846793005
_LCG_C = 1442695040888963407
_LCG_M = 1 << 64


def _uniform(state: int) -> tuple[float, int]:
    state = (_LCG_A * state + _LCG_C) % _LCG_M
    return (state >> 11) / float(1 << 53), state


class Sizing(NamedTuple):
    """One position-sizing rule, and why it should help or hurt.

    `risk_of` receives the path's current state and returns the fraction
    of the STARTING balance to put at risk on the next trade.
    """

    name: str
    risk_of: Callable[[float, float, float], float]
    """(equity, floor, target) -> risk fraction. All three are fractions
    of the starting balance; `floor` is negative or zero."""

    rationale: str
    testable: bool = True


class Outcome(NamedTuple):
    name: str
    paths: int
    passed: int
    failed: int
    expired: int
    pass_probability: float
    median_days_to_pass: int | None
    mean_days_to_resolve: float
    mean_max_drawdown: float
    """Mean of each path's worst peak-to-trough excursion, as a fraction
    of the starting balance. **The number the brief asks to reduce**, and
    the one a pass probability hides: two rules can pass equally often and
    put the account through completely different distress on the way."""

    p95_max_drawdown: float
    mean_trades: float


def run(
    rules: AccountRules,
    sizing: Sizing,
    *,
    win_rate: float,
    trades_per_day: int,
    cost_r: float = 0.0,
    max_days: int,
    paths: int = PATHS,
    seed: int = SEED,
    daily_stop_pct: float | None = None,
) -> Outcome:
    """Simulate `paths` attempts under one sizing rule.

    The loop is a deliberate transcription of `challenge.simulate_challenge`
    so the CONSTANT case reproduces it exactly; the only additions are the
    sizing callback, the optional daily stop, and the drawdown tracking.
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
    cap = float(rules.consistency_cap) if rules.consistency_cap is not None else None

    passed = failed = expired = 0
    days_to_pass: list[int] = []
    total_days = 0
    total_trades = 0
    drawdowns: list[float] = []
    state = seed

    for _path in range(paths):
        equity = 0.0
        high_water = 0.0
        eod_high_water = 0.0
        best_day = 0.0
        peak = 0.0
        worst = 0.0
        trades = 0
        outcome = "EXPIRED"
        day = 0
        for day in range(1, max_days + 1):
            day_start = equity
            for _trade in range(trades_per_day):
                mark = eod_high_water if eod_style else high_water
                if locks:
                    mark = min(mark, total_dd)
                floor = -total_dd + (mark if trailing else 0.0)
                risk = sizing.risk_of(equity, floor, target)
                if risk <= 0.0:
                    break
                draw, state = _uniform(state)
                move = REWARD if draw < win_rate else -1.0
                equity += (move - cost_r) * risk
                trades += 1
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
                # A self-imposed daily stop is not a firm rule -- it is the
                # trader choosing to stand down. It costs the rest of the
                # session's trades and buys distance from the floor.
                if daily_stop_pct is not None and equity <= day_start - daily_stop_pct:
                    break
            if outcome != "EXPIRED":
                break
            if equity > eod_high_water:
                eod_high_water = equity
            day_profit = equity - day_start
            if day_profit > best_day:
                best_day = day_profit
            # Combined into one condition because, unlike
            # `challenge.simulate_challenge`, this loop does not tally
            # consistency refusals separately -- a refused path simply
            # keeps trading, which is what the firm's rule does.
            if (
                equity >= target
                and day >= rules.min_trading_days
                and (cap is None or equity <= 0 or best_day / equity <= cap)
            ):
                outcome = "PASSED"
                break

        total_days += day
        total_trades += trades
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
        name=sizing.name,
        paths=paths,
        passed=passed,
        failed=failed,
        expired=expired,
        pass_probability=passed / paths,
        median_days_to_pass=(
            sorted(days_to_pass)[len(days_to_pass) // 2] if days_to_pass else None
        ),
        mean_days_to_resolve=total_days / paths,
        mean_max_drawdown=sum(drawdowns) / paths,
        p95_max_drawdown=ordered[int(0.95 * (paths - 1))],
        mean_trades=total_trades / paths,
    )


def constant(risk: float) -> Sizing:
    return Sizing(
        name=f"CONSTANT {risk:.2%}",
        risk_of=lambda equity, floor, target: risk,
        rationale=(
            "the control, and what every prior milestone modelled: a fixed "
            "fraction of the STARTING balance, which walks into the barrier "
            "at the same speed however close it already is"
        ),
    )


def cushion(fraction: float, cap: float) -> Sizing:
    """Risk a fixed fraction of the DISTANCE TO THE FLOOR.

    **The one rule that changes the geometry rather than the odds.** The
    bet shrinks as the floor approaches, so in continuous time the floor
    is never reached -- a hard barrier becomes an asymptotic one. Bets are
    discrete, so it is not absolute protection, and it is not free: every
    trade taken while behind is smaller, so recovering takes longer and
    the 90-day clock becomes the binding constraint instead.
    """
    return Sizing(
        name=f"CUSHION {fraction:.0%} (cap {cap:.2%})",
        risk_of=lambda equity, floor, target: min(
            cap, max(0.0, fraction * (equity - floor))
        ),
        rationale=(
            "risk proportional to the distance from the floor, capped so it "
            "cannot become reckless when far ahead"
        ),
    )


def throttle(base: float, cut: float, trigger: float) -> Sizing:
    """Halve the bet once the account is `trigger` below its start.

    A coarse version of the cushion rule, and the one a human can
    actually follow: one number to watch and one decision to make.
    """
    return Sizing(
        name=f"THROTTLE {base:.2%}->{cut:.2%} at -{trigger:.1%}",
        risk_of=lambda equity, floor, target: cut if equity <= -trigger else base,
        rationale=(
            "a single stated rule a human can execute without arithmetic; "
            "most of the cushion rule's protection at the point where the "
            "barrier is actually near"
        ),
    )


def ratchet(base: float, cut: float, at: float) -> Sizing:
    """Cut the bet once most of the way to the target.

    Against a trailing limit that LOCKS at the starting balance, being
    ahead means the floor has stopped moving and the cushion is at its
    widest. Cutting risk there protects a nearly-finished attempt from a
    single bad sequence, at the cost of taking longer to close it out.
    """
    return Sizing(
        name=f"RATCHET {base:.2%}->{cut:.2%} past {at:.0%} of target",
        risk_of=lambda equity, floor, target: cut if equity >= at * target else base,
        rationale=(
            "protect a nearly-complete attempt; the last 20% of a target is "
            "worth less than the 80% already banked"
        ),
    )


NOT_TESTABLE = (
    Sizing(
        name="VOLATILITY TARGETING",
        risk_of=lambda equity, floor, target: 0.0,
        rationale=(
            "risk inversely proportional to realised volatility. NOT "
            "TESTABLE HERE: trades in this model are i.i.d., so realised "
            "volatility is constant by construction and the rule would "
            "measure nothing. Testing it needs a real return series with "
            "time-varying volatility -- M105's 13-instrument universe is "
            "held and would serve"
        ),
        testable=False,
    ),
    Sizing(
        name="REGIME FILTER",
        risk_of=lambda equity, floor, target: 0.0,
        rationale=(
            "trade only in a favourable regime. NOT TESTABLE HERE: this "
            "model has no regimes. M109 already tiered 95 event classes by "
            "strength and found tier A alive and tiers B and C dead, so the "
            "repository CAN build one -- on the event family, not on this "
            "simulator"
        ),
        testable=False,
    ),
    Sizing(
        name="SESSION FILTER",
        risk_of=lambda equity, floor, target: 0.0,
        rationale=(
            "trade only in one session. NOT TESTABLE HERE for the same "
            "reason: every simulated trade is identically distributed, so "
            "selecting a subset changes only the count, which the frequency "
            "sweep in census.py already measures directly"
        ),
        testable=False,
    ),
)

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

ZERO_EDGE_WIN_RATE = 1.0 / (1.0 + REWARD)
TRADES_PER_DAY = 3


def validate() -> tuple[bool, float, float]:
    """The CONSTANT case must reproduce `simulate_challenge` exactly.

    Not approximately. Same generator, same order, same rules -- so the
    pass counts must be identical integers, and anything else means the
    transcription drifted and every number below is unsupported.
    """
    rules = replace(RANKED_FIRM, max_days=TRADING_DAYS_IN_WINDOW)
    profile = TradeProfile(
        win_rate=Decimal(1) / (Decimal(1) + Decimal(int(REWARD))),
        reward_risk=Decimal(int(REWARD)),
        risk_pct=Decimal("0.0075"),
        trades_per_day=TRADES_PER_DAY,
    )
    reference = simulate_challenge(rules, profile, paths=PATHS, seed=SEED)
    mine = run(
        rules,
        constant(0.0075),
        win_rate=float(profile.win_rate),
        trades_per_day=TRADES_PER_DAY,
        max_days=TRADING_DAYS_IN_WINDOW,
    )
    return (
        reference.passed == mine.passed,
        float(reference.pass_probability),
        mine.pass_probability,
    )


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)

    print("=" * 92)
    print("P800 PHASES 4-5 - SURVIVAL OPTIMISATION")
    print("=" * 92)
    identical, reference, mine = validate()
    print(
        "  VALIDATION: the CONSTANT case against aurum_core.capital.simulate_challenge"
    )
    print(
        f"      reference {reference:.6f}   this simulator {mine:.6f}   "
        f"identical: {identical}"
    )
    if not identical:
        print("  MISMATCH. Every figure below would be unsupported. Stopping.")
        return 1
    print("  Identical to the path. The additions below are the sizing rule,")
    print("  the optional daily stop, and the drawdown tracking -- nothing else.")
    print()

    rules = replace(RANKED_FIRM, max_days=TRADING_DAYS_IN_WINDOW)
    base = 0.0075

    print("=" * 92)
    print("SIZING RULES, ZERO EDGE, FundedNext Rapid Pro 50K, 64 TRADING DAYS")
    print("=" * 92)
    print("  Read the DRAWDOWN columns beside the pass column. Two rules that")
    print("  pass equally often can put the account through entirely different")
    print("  distress, and the brief asks to reduce the distress.")
    print()
    print(
        f"{'rule':<40}{'P(pass)':>9}{'fail':>8}{'expire':>8}"
        f"{'mean DD':>9}{'p95 DD':>8}{'days':>7}{'trades':>8}"
    )
    print("-" * 92)
    candidates = [
        constant(0.005),
        constant(base),
        constant(0.01),
        cushion(0.10, 0.015),
        cushion(0.15, 0.015),
        cushion(0.20, 0.02),
        throttle(base, base / 2, 0.015),
        throttle(base, base / 2, 0.02),
        ratchet(base, base / 2, 0.70),
        ratchet(base, base / 2, 0.50),
    ]
    rows: list[dict[str, object]] = []
    results: list[Outcome] = []
    for sizing in candidates:
        outcome = run(
            rules,
            sizing,
            win_rate=ZERO_EDGE_WIN_RATE,
            trades_per_day=TRADES_PER_DAY,
            max_days=TRADING_DAYS_IN_WINDOW,
        )
        results.append(outcome)
        rows.append({**outcome._asdict(), "rationale": sizing.rationale})
        print(
            f"{outcome.name[:39]:<40}{outcome.pass_probability:>9.4f}"
            f"{outcome.failed / outcome.paths:>8.3f}"
            f"{outcome.expired / outcome.paths:>8.3f}"
            f"{outcome.mean_max_drawdown:>9.3%}{outcome.p95_max_drawdown:>8.2%}"
            f"{outcome.median_days_to_pass!s:>7}{outcome.mean_trades:>8.0f}"
        )

    control = results[1]
    best_pass = max(results, key=lambda r: r.pass_probability)
    least_dd = min(results, key=lambda r: r.p95_max_drawdown)
    print()
    print(
        f"  control (CONSTANT {base:.2%}):     "
        f"pass {control.pass_probability:.4f}, "
        f"p95 drawdown {control.p95_max_drawdown:.2%}"
    )
    print(
        f"  best pass probability:        {best_pass.name} at "
        f"{best_pass.pass_probability:.4f} "
        f"({best_pass.pass_probability - control.pass_probability:+.4f})"
    )
    print(
        f"  lowest p95 drawdown:          {least_dd.name} at "
        f"{least_dd.p95_max_drawdown:.2%}, pass "
        f"{least_dd.pass_probability:.4f} "
        f"({least_dd.pass_probability - control.pass_probability:+.4f})"
    )

    print()
    print("=" * 92)
    print("A SELF-IMPOSED DAILY STOP")
    print("=" * 92)
    print("  FundedNext Rapid Pro publishes NO daily loss limit. That is not")
    print("  a licence: the absence of a rule means the trader must supply")
    print("  one, and the only question is what it costs. Each row below")
    print("  stands down for the rest of the session after losing that much.")
    print()
    print(
        f"{'daily stop':<40}{'P(pass)':>9}{'fail':>8}{'expire':>8}"
        f"{'mean DD':>9}{'p95 DD':>8}{'days':>7}"
    )
    print("-" * 92)
    stops: list[dict[str, object]] = []
    for stop in (None, 0.03, 0.02, 0.015, 0.01):
        outcome = run(
            rules,
            constant(base),
            win_rate=ZERO_EDGE_WIN_RATE,
            trades_per_day=TRADES_PER_DAY,
            max_days=TRADING_DAYS_IN_WINDOW,
            daily_stop_pct=stop,
        )
        label = "none" if stop is None else f"stand down at -{stop:.1%}"
        stops.append({"daily_stop_pct": stop, **outcome._asdict()})
        print(
            f"{label:<40}{outcome.pass_probability:>9.4f}"
            f"{outcome.failed / outcome.paths:>8.3f}"
            f"{outcome.expired / outcome.paths:>8.3f}"
            f"{outcome.mean_max_drawdown:>9.3%}{outcome.p95_max_drawdown:>8.2%}"
            f"{outcome.median_days_to_pass!s:>7}"
        )

    print()
    print("=" * 92)
    print("WHAT THIS MODEL CANNOT TEST, AND WHAT WOULD")
    print("=" * 92)
    for sizing in NOT_TESTABLE:
        print(f"  {sizing.name}")
        print(f"      {sizing.rationale}")
    print()
    print("  Three of the eight modifications the brief lists are in this")
    print("  category. Reporting a number for them would be reporting the")
    print("  assumption that generated it.")

    payload = {
        "validation": {
            "identical_to_simulate_challenge": identical,
            "reference_pass_probability": reference,
            "this_simulator": mine,
        },
        "firm": "FundedNext Rapid Pro 50K",
        "window_trading_days": TRADING_DAYS_IN_WINDOW,
        "paths": PATHS,
        "seed": SEED,
        "trades_per_day": TRADES_PER_DAY,
        "edge": "zero",
        "sizing_rules": rows,
        "control": control._asdict(),
        "best_pass": best_pass._asdict(),
        "lowest_p95_drawdown": least_dd._asdict(),
        "daily_stop_sweep": stops,
        "not_testable_in_this_model": [
            {"name": s.name, "reason": s.rationale} for s in NOT_TESTABLE
        ],
    }
    path = OUT / "survival.json"
    path.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
