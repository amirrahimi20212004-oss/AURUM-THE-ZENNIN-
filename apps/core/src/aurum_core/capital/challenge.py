"""Simulating a funded-account challenge, path by path.

The closed form for a single absorbing-barrier pair is elementary — a
driftless walk touches the upper barrier first with probability
`lower / (upper + lower)` — and if that were the whole problem this module
would be one line. It is not, for three reasons, each of which lowers the
real pass probability below that ratio:

1. **The daily drawdown limit is a second absorbing barrier** that resets
   every day. A path can respect the total limit all the way and still die
   on one bad session.
2. **A minimum-trading-day rule forces exposure.** A trader who reaches the
   target on day two must keep trading, and every extra trade is another
   chance to touch a barrier.
3. **A time limit turns an unresolved path into a failure**, not a
   continuation.

So the outcome is simulated. Everything the simulation consumes is either
the firm's published rule or a disclosed property of the trader; nothing is
fitted, and no parameter here was chosen to make an answer come out.

**The generator is deterministic and disclosed.** A linear congruential
sequence, seeded explicitly, with the seed recorded on every result. There
is no hidden randomness and a replay reproduces every figure exactly —
which matters more here than usual, because a Monte Carlo result that
cannot be replayed is an anecdote with a decimal point.
"""

from __future__ import annotations

from decimal import Decimal

from aurum_core.capital.models import (
    AccountRules,
    CapitalError,
    ChallengeOutcome,
    TradeProfile,
)

DEFAULT_PATHS = 20000
"""Enough that the standard error on a probability near 0.5 is about 0.0035
— below the third decimal place this package reports. More paths buy
precision the inputs do not support: the rules are exact but the trade
profile is an estimate, and no amount of simulation improves that."""

DEFAULT_SEED = 20260920
DEFAULT_MAX_DAYS = 120
"""Used when a firm sets no time limit. An unresolved path has to end
somewhere, and the choice is disclosed rather than buried: it makes the
reported pass probability slightly *conservative*, since a path still alive
at 120 days counts as expired rather than as an eventual pass."""

_LCG_A = 6364136223846793005
_LCG_C = 1442695040888963407
_LCG_M = 1 << 64


def _uniform(state: int) -> tuple[float, int]:
    """One deterministic uniform draw in [0, 1) and the next state."""
    state = (_LCG_A * state + _LCG_C) % _LCG_M
    return (state >> 11) / float(1 << 53), state


def simulate_challenge(
    rules: AccountRules,
    profile: TradeProfile,
    *,
    paths: int = DEFAULT_PATHS,
    seed: int = DEFAULT_SEED,
) -> ChallengeOutcome:
    """Run `paths` independent attempts at one challenge.

    Balances are tracked as a fraction of the starting account, so the
    account size cancels and the result depends only on the rule
    percentages and the trade profile — which is why a 10k and a 200k
    account with identical rules have identical pass probabilities and
    differ only in what a pass is worth.

    **Check `expired` before drawing any conclusion from a comparison.**
    `rules.max_days` of `None` means `DEFAULT_MAX_DAYS`, and at small risk
    per trade a path can run out of days before either barrier resolves.
    Those paths are counted as failures to pass, so a study that varies
    position size, trade frequency or target distance can attribute to its
    variable what is really the day limit. This has now been mistaken for
    a finding three times in this repository (P351 phase 4B, P400 phase 4B,
    and P400's own first test of it); a non-trivial `expired` share means
    the comparison is measuring time, and the limit should be lifted.
    """
    if paths < 100:
        raise CapitalError(
            "fewer than 100 paths cannot resolve a probability to the "
            "precision this package reports"
        )

    target = float(rules.profit_target_pct)
    total_dd = float(rules.max_drawdown_pct)
    daily_dd = (
        float(rules.daily_drawdown_pct)
        if rules.daily_drawdown_pct is not None
        else None
    )
    risk = float(profile.risk_pct)
    reward = float(profile.reward_risk)
    win_rate = float(profile.win_rate)
    cost = float(profile.cost_r)
    per_day = profile.trades_per_day
    max_days = rules.max_days or DEFAULT_MAX_DAYS
    trailing = rules.trailing_drawdown

    cap = float(rules.consistency_cap) if rules.consistency_cap is not None else None
    passed = failed_total = failed_daily = expired = consistency_blocked = 0
    days_to_pass: list[int] = []
    # Every path's duration, pass or fail. A monthly subscription is charged
    # on the calendar, not on the outcome, so a model that only knows how
    # long a *winning* attempt ran cannot price one.
    total_days = 0
    state = seed

    eod_style = rules.trailing_end_of_day
    locks = rules.trailing_locks_at_start

    for _path in range(paths):
        equity = 0.0
        high_water = 0.0
        eod_high_water = 0.0
        best_day = 0.0
        blocked_once = False
        outcome = "EXPIRED"
        day = 0
        for day in range(1, max_days + 1):
            day_start = equity
            for _trade in range(per_day):
                draw, state = _uniform(state)
                move = reward if draw < win_rate else -1.0
                equity += (move - cost) * risk
                if equity > high_water:
                    high_water = equity
                # Which high-water mark the floor follows, and whether it
                # is allowed to keep following it. Both are published rules
                # that P400 assumed away in the harsh direction.
                mark = eod_high_water if eod_style else high_water
                if locks:
                    mark = min(mark, total_dd)
                floor = -total_dd + (mark if trailing else 0.0)
                if equity <= floor:
                    outcome = "FAILED_TOTAL_DRAWDOWN"
                    break
                if daily_dd is not None and equity <= day_start - daily_dd:
                    outcome = "FAILED_DAILY_DRAWDOWN"
                    break
            if outcome != "EXPIRED":
                break
            # The session has closed: this is where an end-of-day trail
            # ratchets, and the only place it may.
            if equity > eod_high_water:
                eod_high_water = equity
            day_profit = equity - day_start
            if day_profit > best_day:
                best_day = day_profit
            # The target is only checked at day end, and only once the
            # minimum-day rule is satisfied: a trader who is ahead on day
            # two cannot stop, and must carry the risk until day N.
            if equity >= target and day >= rules.min_trading_days:
                # A consistency rule gates the payout on how the profit was
                # earned, not just how much. A target reached in a few large
                # days is refused, and the only remedy is to keep trading
                # until the best day's share dilutes — which means carrying
                # the drawdown risk for longer. That is the cost, and it
                # falls hardest on exactly the low-frequency, high-R profile
                # a pure barrier model prefers.
                if cap is None or equity <= 0 or best_day / equity <= cap:
                    outcome = "PASSED"
                    break
                blocked_once = True

        # Counted for every path the rule ever refused, whatever became of
        # it afterwards. Counting only the ones that then ran out of days
        # hides the worst case the rule produces: a path refused a payout,
        # forced to keep trading, and killed by the drawdown it then had to
        # carry. That path is the rule's doing and belongs in its tally.
        if blocked_once:
            consistency_blocked += 1
        total_days += day

        if outcome == "PASSED":
            passed += 1
            days_to_pass.append(day)
        elif outcome == "FAILED_TOTAL_DRAWDOWN":
            failed_total += 1
        elif outcome == "FAILED_DAILY_DRAWDOWN":
            failed_daily += 1
        else:
            expired += 1

    median_days = sorted(days_to_pass)[len(days_to_pass) // 2] if days_to_pass else None
    mean_days = Decimal(total_days) / Decimal(paths)
    return ChallengeOutcome(
        rules_name=rules.name,
        paths=paths,
        passed=passed,
        failed_total=failed_total,
        failed_daily=failed_daily,
        expired=expired,
        pass_probability=Decimal(passed) / Decimal(paths),
        consistency_blocked=consistency_blocked,
        median_days_to_pass=median_days,
        mean_days_to_resolve=mean_days,
        expectancy_r=profile.expectancy_r,
        zero_edge_barrier_ratio=rules.barrier_ratio,
        seed=seed,
        notes=(
            f"{profile.trades_per_day} trades/day at {profile.risk_pct} risk, "
            f"expectancy {profile.expectancy_r} R/trade, "
            f"{max_days}-day horizon"
        ),
    )


def zero_edge_profile(
    reward_risk: Decimal,
    risk_pct: Decimal,
    trades_per_day: int,
    *,
    cost_r: Decimal = Decimal(0),
) -> TradeProfile:
    """The trade profile with exactly no edge, at a given reward-to-risk.

    Solves `win_rate * R - (1 - win_rate) - cost = 0`. This is the control
    every measured result is read against: it is what a trader with a
    method, a routine and no advantage actually faces.
    """
    if reward_risk <= 0:
        raise CapitalError("reward_risk must be positive")
    win_rate = (Decimal(1) + cost_r) / (Decimal(1) + reward_risk)
    return TradeProfile(
        win_rate=win_rate,
        reward_risk=reward_risk,
        risk_pct=risk_pct,
        trades_per_day=trades_per_day,
        cost_r=cost_r,
    )
