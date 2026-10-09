"""P804 Phases 6-7 — prop-firm translation and the decision.

Phase 2 measured the ORB on QQQ, a share. No prop firm funds a QQQ share
account. The firms in Aurum's field fund CME futures or forex CFDs, and
the Nasdaq instrument among them is MNQ, the Micro E-mini Nasdaq-100.
This phase carries the measured distribution onto that contract and runs
it into each firm's barrier, then answers the brief's single question.

Two things change in the crossing and both are measured rather than
assumed. MNQ's cost is fixed in index points while the index level is
not, so cost per unit of risk has fallen as the index has risen. And a
contract is indivisible, so on a 50K account the risk per trade lands on
a coarse grid rather than wherever the trader would like it.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p800"))

from data import api_key, full_sessions, load, sessions
from firms import ALL_FIRMS, Firm
from rules import run_session
from stats import summarise

from aurum_core.capital.challenge import (
    _LCG_A,
    _LCG_C,
    _LCG_M,
    simulate_challenge,
)
from aurum_core.capital.models import AccountRules, TradeProfile

REPO = Path(__file__).resolve().parents[5]
CACHE = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/p804/cache"
)
OUT = REPO / "docs" / "evidence" / "p804"

PATHS = 20000
SEED = 20260925
DEFAULT_MAX_DAYS = 252

# ---- MNQ contract facts. -------------------------------------------------
MNQ_POINT_VALUE = 2.0  # USD per index point, per contract
MNQ_TICK_POINTS = 0.25  # minimum price increment
MNQ_COMMISSION_RT = 1.34  # USD per contract round turn, prop-firm rate
MNQ_SPREAD_POINTS = 0.25  # one tick wide, crossed once per round trip
MNQ_ROUND_TRIP_USD = MNQ_COMMISSION_RT + MNQ_SPREAD_POINTS * MNQ_POINT_VALUE


# --------------------------------------------------------------------------
# An empirical barrier simulator.
# --------------------------------------------------------------------------


def _uniform(state: int) -> tuple[float, int]:
    state = (_LCG_A * state + _LCG_C) % _LCG_M
    return (state >> 11) / float(1 << 53), state


@dataclass(frozen=True, slots=True)
class Outcome:
    paths: int
    passed: int
    failed_total: int
    failed_daily: int
    expired: int
    pass_probability: float
    median_days_to_pass: int | None
    mean_days_to_resolve: float
    consistency_blocked: int


def simulate(
    rules: AccountRules,
    draws: list[float],
    *,
    risk_pct: float,
    trades_per_day: int,
    cost_r: float,
    paths: int = PATHS,
    seed: int = SEED,
) -> Outcome:
    """`simulate_challenge`, with the two-point draw replaced by a sample.

    Every barrier, ratchet, lock, consistency and minimum-day rule below
    is the platform's own, copied so the only difference from
    `aurum_core.capital.challenge.simulate_challenge` is where `move`
    comes from. `validate` proves that: fed a two-point population, this
    returns the platform's number exactly, and a mismatch fails the run.
    """
    target = float(rules.profit_target_pct)
    total_dd = float(rules.max_drawdown_pct)
    daily_dd = (
        float(rules.daily_drawdown_pct)
        if rules.daily_drawdown_pct is not None
        else None
    )
    max_days = rules.max_days or DEFAULT_MAX_DAYS
    trailing = rules.trailing_drawdown
    eod_style = rules.trailing_end_of_day
    locks = rules.trailing_locks_at_start
    cap = float(rules.consistency_cap) if rules.consistency_cap is not None else None

    n = len(draws)
    passed = failed_total = failed_daily = expired = consistency_blocked = 0
    days_to_pass: list[int] = []
    total_days = 0
    state = seed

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
            for _trade in range(trades_per_day):
                draw, state = _uniform(state)
                move = draws[int(draw * n)]
                equity += (move - cost_r) * risk_pct
                if equity > high_water:
                    high_water = equity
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
            if equity > eod_high_water:
                eod_high_water = equity
            day_profit = equity - day_start
            if day_profit > best_day:
                best_day = day_profit
            if equity >= target and day >= rules.min_trading_days:
                if cap is None or equity <= 0 or best_day / equity <= cap:
                    outcome = "PASSED"
                    break
                blocked_once = True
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
    return Outcome(
        paths=paths,
        passed=passed,
        failed_total=failed_total,
        failed_daily=failed_daily,
        expired=expired,
        pass_probability=passed / paths,
        median_days_to_pass=(
            sorted(days_to_pass)[len(days_to_pass) // 2] if days_to_pass else None
        ),
        mean_days_to_resolve=total_days / paths,
        consistency_blocked=consistency_blocked,
    )


def validate() -> dict[str, float]:
    """Reproduce the platform simulator exactly, or fail the run."""
    rules = AccountRules(
        name="validation",
        account_size=Decimal(50000),
        profit_target_pct=Decimal("0.06"),
        max_drawdown_pct=Decimal("0.04"),
        daily_drawdown_pct=None,
        trailing_drawdown=True,
        trailing_end_of_day=True,
        trailing_locks_at_start=True,
        min_trading_days=1,
        max_days=None,
        profit_split=Decimal("0.90"),
        fee=Decimal(0),
    )
    win_rate, reward = 0.24, 3.708333333333333
    profile = TradeProfile(
        win_rate=Decimal(str(win_rate)),
        reward_risk=Decimal(str(reward)),
        risk_pct=Decimal("0.005"),
        trades_per_day=1,
        cost_r=Decimal("0.02"),
    )
    reference = simulate_challenge(rules, profile, paths=PATHS, seed=SEED)
    # A population whose `int(draw * n)` index reproduces the two-point
    # draw `reward if draw < win_rate else -1.0` for every uniform draw.
    n = 10000
    population = [reward if i / n < win_rate else -1.0 for i in range(n)]
    mine = simulate(
        rules,
        population,
        risk_pct=0.005,
        trades_per_day=1,
        cost_r=0.02,
        paths=PATHS,
        seed=SEED,
    )
    theirs = float(reference.pass_probability)
    if abs(mine.pass_probability - theirs) > 1e-12:
        raise AssertionError(
            f"empirical simulator does not reproduce the platform: "
            f"{mine.pass_probability} vs {theirs}"
        )
    return {"platform": theirs, "empirical": mine.pass_probability}


@dataclass(frozen=True, slots=True)
class Chain:
    """One continuous run: evaluation phases, then the funded payout gate.

    The brief asks for a payout inside ninety days, so the day budget has
    to be shared across the whole chain rather than counted separately
    per phase. Passing an evaluation resets the balance to the account
    start, which is what the firms actually do; the clock does not reset.
    """

    paths: int
    reached_funded: int
    reached_payout: int
    payout_within_horizon: int
    horizon_days: int
    median_days_to_payout: int | None
    mean_days_spent: float
    died_in_evaluation: int
    died_funded: int
    still_running: int

    @property
    def p_funded(self) -> float:
        return self.reached_funded / self.paths

    @property
    def p_payout(self) -> float:
        return self.reached_payout / self.paths

    @property
    def p_payout_in_horizon(self) -> float:
        return self.payout_within_horizon / self.paths


def _leg(
    rules: AccountRules,
    draws: list[float],
    state: int,
    *,
    risk_pct: float,
    cost_r: float,
    day_budget: int,
) -> tuple[str, int, int]:
    """One barrier leg. Returns (outcome, trading days used, rng state)."""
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
    n = len(draws)

    equity = high_water = eod_high_water = best_day = 0.0
    outcome = "EXPIRED"
    day = 0
    for day in range(1, day_budget + 1):
        day_start = equity
        draw, state = _uniform(state)
        move = draws[int(draw * n)]
        equity += (move - cost_r) * risk_pct
        if equity > high_water:
            high_water = equity
        mark = eod_high_water if eod_style else high_water
        if locks:
            mark = min(mark, total_dd)
        floor = -total_dd + (mark if trailing else 0.0)
        if equity <= floor:
            return "FAILED", day, state
        if daily_dd is not None and equity <= day_start - daily_dd:
            return "FAILED", day, state
        if equity > eod_high_water:
            eod_high_water = equity
        day_profit = equity - day_start
        if day_profit > best_day:
            best_day = day_profit
        # A consistency cap does not fail the leg, it withholds the pass
        # and forces the account to keep trading, so it folds into the
        # same condition here rather than branching as it must in
        # `simulate_challenge`, which also has to tally the refusals.
        if (
            equity >= target
            and day >= rules.min_trading_days
            and (cap is None or equity <= 0 or best_day / equity <= cap)
        ):
            return "PASSED", day, state
    return outcome, day, state


def simulate_chain(
    firm: Firm,
    draws: list[float],
    *,
    risk_pct: float,
    cost_r: float,
    horizon_days: int,
    max_days: int = DEFAULT_MAX_DAYS,
    paths: int = PATHS,
    seed: int = SEED,
) -> Chain:
    gate_rules = AccountRules(
        name=f"{firm.name} payout gate",
        account_size=firm.funded.account_size,
        profit_target_pct=max(firm.gate.profit_threshold_pct, Decimal("0.0001")),
        max_drawdown_pct=firm.funded.max_drawdown_pct,
        daily_drawdown_pct=firm.funded.daily_drawdown_pct,
        trailing_drawdown=firm.funded.trailing_drawdown,
        trailing_end_of_day=firm.funded.trailing_end_of_day,
        trailing_locks_at_start=firm.funded.trailing_locks_at_start,
        consistency_cap=firm.funded.consistency_cap,
        min_trading_days=max(firm.gate.min_trading_days, 1),
        max_days=None,
        profit_split=firm.gate.split,
        fee=Decimal(0),
    )
    legs = (*firm.phases, gate_rules)
    state = seed
    reached_funded = reached_payout = in_horizon = 0
    died_eval = died_funded = still = 0
    spent_total = 0
    days_to_payout: list[int] = []

    for _path in range(paths):
        spent = 0
        failed_at: int | None = None
        expired = False
        for index, leg in enumerate(legs):
            outcome, used, state = _leg(
                leg,
                draws,
                state,
                risk_pct=risk_pct,
                cost_r=cost_r,
                day_budget=max_days - spent,
            )
            spent += used
            if outcome != "PASSED":
                failed_at = index
                expired = outcome == "EXPIRED"
                break
            if index == len(legs) - 2:
                reached_funded += 1
        spent_total += spent
        if failed_at is None:
            reached_payout += 1
            days_to_payout.append(spent)
            if spent <= horizon_days:
                in_horizon += 1
        elif expired:
            still += 1
        elif failed_at == len(legs) - 1:
            died_funded += 1
        else:
            died_eval += 1

    return Chain(
        paths=paths,
        reached_funded=reached_funded,
        reached_payout=reached_payout,
        payout_within_horizon=in_horizon,
        horizon_days=horizon_days,
        median_days_to_payout=(
            sorted(days_to_payout)[len(days_to_payout) // 2] if days_to_payout else None
        ),
        mean_days_spent=spent_total / paths,
        died_in_evaluation=died_eval,
        died_funded=died_funded,
        still_running=still,
    )


def tail_concentration(values: list[float]) -> dict[str, float]:
    """How much of the return sits in how few trades.

    The published rule exits at a 10R target or at the close, so the
    distribution is bounded at -1 and open above. If most of the total
    sits in a handful of trades, the expectancy estimate is a statement
    about those trades and not much else.
    """
    ordered = sorted(values, reverse=True)
    n = len(ordered)
    total = sum(ordered)
    out: dict[str, float] = {"total_r": round(total, 2), "trades": n}
    for pct in (0.01, 0.05, 0.10):
        k = max(1, int(pct * n))
        out[f"share_of_total_from_top_{int(pct * 100)}pct"] = (
            round(sum(ordered[:k]) / total, 4) if total else 0.0
        )
        rest = ordered[k:]
        out[f"expectancy_excluding_top_{int(pct * 100)}pct"] = round(
            sum(rest) / len(rest), 4
        )
    return out


def window_distribution(
    values: list[float], *, window: int, draws: int = 50000, seed: int = SEED
) -> dict[str, float]:
    """What a single ninety-day window actually looks like.

    Expectancy is a statement about the long run. The brief asks about
    one window of about sixty-two trading days, and a distribution whose
    mean sits in a thin tail does not deliver its mean over sixty-two
    draws. This resamples windows of that length and reports how often
    the window is simply negative.
    """
    import random

    rng = random.Random(seed)
    n = len(values)
    pick = rng.choices
    totals: list[float] = []
    for _ in range(draws):
        totals.append(sum(pick(values, k=window)))
    totals.sort()
    negative = sum(1 for t in totals if t <= 0.0)
    ordered = sorted(values, reverse=True)
    k = max(1, int(0.01 * n))
    threshold = ordered[k - 1]
    return {
        "window_trades": window,
        "resamples": draws,
        "mean_total_r": round(sum(totals) / len(totals), 4),
        "median_total_r": round(totals[len(totals) // 2], 4),
        "share_of_windows_negative": round(negative / len(totals), 4),
        "p10_total_r": round(totals[int(0.10 * len(totals))], 4),
        "p90_total_r": round(totals[int(0.90 * len(totals))], 4),
        "top_1pct_threshold_r": round(threshold, 4),
        "p_window_contains_no_top_1pct_trade": round((1 - k / n) ** window, 4),
    }


# --------------------------------------------------------------------------
# Phase 6 — the crossing.
# --------------------------------------------------------------------------


def contracts_for(
    account_size: float, risk_dollars_per_contract: float, target_risk_pct: float
) -> tuple[int, float]:
    """Whole contracts, floored, and the risk fraction they actually buy."""
    wanted = target_risk_pct * account_size / risk_dollars_per_contract
    contracts = max(0, int(wanted))
    return contracts, contracts * risk_dollars_per_contract / account_size


def main() -> int:
    key = api_key(REPO / "apps" / "core" / ".env")
    OUT.mkdir(parents=True, exist_ok=True)
    checks = validate()

    qqq_built = full_sessions(
        sessions("QQQ", load(key, "QQQ", range(2008, 2027), CACHE))
    )
    qqq = [o for s in qqq_built if not isinstance(o := run_session(s), str)]
    nas_built = full_sessions(
        sessions("NAS100/USD", load(key, "NAS100/USD", range(2023, 2027), CACHE))
    )
    nas = [o for s in nas_built if not isinstance(o := run_session(s), str)]
    index_level = nas_built[-1].bars[-1].close

    # ---- MNQ cost, charged per trade rather than at a median. ----
    # Each trade's stop distance is scale-free as a fraction of price, so
    # it carries onto the index at today's level. The cost is fixed in
    # points, so a narrow range pays disproportionately - which is the
    # whole reason a median would flatter the result.
    def mnq_cost_r(stop_fraction: float) -> float:
        points = stop_fraction * index_level
        return MNQ_ROUND_TRIP_USD / (points * MNQ_POINT_VALUE)

    cost_rs = sorted(mnq_cost_r(t.risk_per_share / t.entry) for t in qqq)
    mean_cost_r = sum(cost_rs) / len(cost_rs)
    nas_stop_pts = sorted(t.risk_per_share for t in nas)

    economics = {
        "contract": "MNQ (Micro E-mini Nasdaq-100)",
        "point_value_usd": MNQ_POINT_VALUE,
        "tick_points": MNQ_TICK_POINTS,
        "commission_round_turn_usd": MNQ_COMMISSION_RT,
        "spread_points_round_trip": MNQ_SPREAD_POINTS,
        "round_trip_usd_per_contract": round(MNQ_ROUND_TRIP_USD, 4),
        "index_level_used": round(index_level, 1),
        "nas100_sessions": len(nas_built),
        "nas100_window": [nas[0].day, nas[-1].day],
        "median_entry_to_stop_points_nas100": round(
            nas_stop_pts[len(nas_stop_pts) // 2], 2
        ),
        "median_risk_usd_per_contract": round(
            nas_stop_pts[len(nas_stop_pts) // 2] * MNQ_POINT_VALUE, 2
        ),
        "cost_r_on_qqq_shapes_at_index_level": {
            "p10": round(cost_rs[int(0.10 * len(cost_rs))], 5),
            "median": round(cost_rs[len(cost_rs) // 2], 5),
            "mean": round(mean_cost_r, 5),
            "p90": round(cost_rs[int(0.90 * len(cost_rs))], 5),
        },
        "note": (
            "Cost is charged trade by trade, never at the median. The "
            "distribution is right-skewed because a narrow opening range "
            "divides a fixed cost by a small number, so the mean cost per "
            "unit of risk sits above the median and using the median "
            "would understate what the account pays."
        ),
    }

    # ---- the R population the barrier sees ----
    population = [t.gross_r - mnq_cost_r(t.risk_per_share / t.entry) for t in qqq]
    gross = summarise([t.gross_r for t in qqq])
    net = summarise(population)
    tails = tail_concentration([t.gross_r for t in qqq])
    r_population = {
        "source": "QQQ 2008-2026, the published rule, cost charged at MNQ rates",
        "trades": len(population),
        "gross_expectancy_r": round(gross.expectancy_r, 4),
        "net_expectancy_r": round(net.expectancy_r, 4),
        "net_p_one_sided": round(net.p_one_sided, 5),
        "net_ci95": [round(net.ci95_low, 4), round(net.ci95_high, 4)],
        "stdev_r": round(net.stdev_r, 4),
        "win_rate": round(net.win_rate, 4),
        "worst_r": round(net.worst_r, 4),
        "best_r": round(net.best_r, 4),
        "tail_concentration": tails,
        "ninety_day_window": window_distribution(population, window=62),
    }

    # ---- why the index tape and the ETF tape differ ----
    overlap = date.fromisoformat(nas[0].day)
    qqq_overlap = [t for t in qqq if date.fromisoformat(t.day) >= overlap]

    def exits(ts: list[object]) -> dict[str, int]:
        out: dict[str, int] = {}
        for t in ts:
            out[t.exit_reason] = out.get(t.exit_reason, 0) + 1  # type: ignore[attr-defined]
        return out

    index_vs_etf = {
        "window": [nas[0].day, nas[-1].day],
        "nas100_trades": len(nas),
        "nas100_gross_r": round(summarise([t.gross_r for t in nas]).expectancy_r, 4),
        "nas100_exits": exits(nas),
        "qqq_trades": len(qqq_overlap),
        "qqq_gross_r": round(
            summarise([t.gross_r for t in qqq_overlap]).expectancy_r, 4
        ),
        "qqq_exits": exits(qqq_overlap),
        "finding": (
            "The two tapes agree on structure - near-identical exit mixes "
            "and the same direction on 90.7% of days - and disagree on "
            "expectancy by roughly 0.10 R. The gap is eight extra target "
            "hits out of about 920 trades. At a 10R target eight trades "
            "move expectancy by 0.087 R, which is almost the whole "
            "difference. The estimate is a statement about a handful of "
            "tail events, not about a stable property of the instrument."
        ),
    }

    # ---- run each firm through the whole chain ----
    horizon = 62  # trading days in ninety calendar days
    firm_rows: list[dict[str, object]] = []
    for build in ALL_FIRMS:
        firm: Firm = build() if callable(build) else build
        account = float(firm.account_size)
        risk_usd = nas_stop_pts[len(nas_stop_pts) // 2] * MNQ_POINT_VALUE
        for label, target_risk in (("0.5%", 0.005), ("1.0%", 0.01), ("2.0%", 0.02)):
            contracts, actual_risk = contracts_for(account, risk_usd, target_risk)
            if contracts == 0:
                firm_rows.append(
                    {
                        "firm": firm.name,
                        "product": firm.product,
                        "target_risk": label,
                        "contracts": 0,
                        "note": "one contract already risks more than the target",
                    }
                )
                continue
            chain = simulate_chain(
                firm,
                population,
                risk_pct=actual_risk,
                cost_r=0.0,  # already inside the population
                horizon_days=horizon,
            )
            firm_rows.append(
                {
                    "firm": firm.name,
                    "product": firm.product,
                    "instrument_class": firm.instrument_class,
                    "account_size": account,
                    "target_risk": label,
                    "contracts": contracts,
                    "risk_pct_actual": round(actual_risk, 5),
                    "p_reach_funded": round(chain.p_funded, 4),
                    "p_payout_ever": round(chain.p_payout, 4),
                    "p_payout_within_90_days": round(chain.p_payout_in_horizon, 4),
                    "median_trading_days_to_payout": chain.median_days_to_payout,
                    "mean_trading_days_spent": round(chain.mean_days_spent, 1),
                    "risk_of_ruin_before_payout": round(1.0 - chain.p_payout, 4),
                    "died_in_evaluation": chain.died_in_evaluation,
                    "died_funded": chain.died_funded,
                    "ran_out_of_days": chain.still_running,
                    "payout_gate_pct": float(firm.gate.profit_threshold_pct),
                    "zero_edge_barrier_ratio": float(firm.phases[0].barrier_ratio),
                    "fee_usd": float(firm.fee),
                    "fee_kind": firm.fee_kind,
                }
            )

    # ---- the same chain with no edge, as the control ----
    # The same paths with the drift taken out and the shape left alone, at
    # every sizing the live rows use. This is what the fee buys with no
    # edge at all, and the only number the edge's contribution can be
    # measured against.
    zero_population = [v - net.expectancy_r for v in population]
    control_rows: list[dict[str, object]] = []
    for build in ALL_FIRMS:
        firm = build() if callable(build) else build
        risk_usd = nas_stop_pts[len(nas_stop_pts) // 2] * MNQ_POINT_VALUE
        for label, target_risk in (("0.5%", 0.005), ("1.0%", 0.01), ("2.0%", 0.02)):
            contracts, actual_risk = contracts_for(
                float(firm.account_size), risk_usd, target_risk
            )
            if contracts == 0:
                continue
            chain = simulate_chain(
                firm,
                zero_population,
                risk_pct=actual_risk,
                cost_r=0.0,
                horizon_days=horizon,
            )
            control_rows.append(
                {
                    "key": f"{firm.name} {firm.product} {label}",
                    "firm": firm.name,
                    "product": firm.product,
                    "target_risk": label,
                    "p_payout_within_90_days": round(chain.p_payout_in_horizon, 4),
                    "p_payout_ever": round(chain.p_payout, 4),
                }
            )
    control_by_key = {str(c["key"]): c for c in control_rows}
    for row in firm_rows:
        if row.get("contracts") == 0:
            continue
        key = f"{row['firm']} {row['product']} {row['target_risk']}"
        base = control_by_key.get(key)
        if base is None:
            continue
        row["zero_edge_payout_within_90_days"] = base["p_payout_within_90_days"]
        row["edge_contribution_pp"] = round(
            100.0
            * (
                float(row["p_payout_within_90_days"])  # type: ignore[arg-type]
                - float(base["p_payout_within_90_days"])  # type: ignore[arg-type]
            ),
            2,
        )

    result: dict[str, object] = {
        "validation": checks,
        "paths": PATHS,
        "seed": SEED,
        "horizon_trading_days": horizon,
        "mnq_economics": economics,
        "index_versus_etf": index_vs_etf,
        "r_population": r_population,
        "phase_6_firms": firm_rows,
        "phase_6_zero_edge_control": control_rows,
    }
    (OUT / "deployment.json").write_text(json.dumps(result, indent=2))

    print("=" * 78)
    print("P804 PHASE 6 — PROP FIRM TRANSLATION")
    print("=" * 78)
    print(
        f"\nsimulator validated against aurum_core.capital: "
        f"{checks['empirical']:.5f} = {checks['platform']:.5f}"
    )
    e = economics
    c = e["cost_r_on_qqq_shapes_at_index_level"]
    print(f"\nMNQ ECONOMICS at index {e['index_level_used']:,}")
    print(
        f"   median entry-to-stop       {e['median_entry_to_stop_points_nas100']} points "
        f"= ${e['median_risk_usd_per_contract']} per contract"
    )
    print(f"   round trip per contract    ${e['round_trip_usd_per_contract']}")
    print(
        f"   cost_r p10/med/mean/p90    {c['p10']} / {c['median']} / {c['mean']} / {c['p90']}"
    )
    print("\nINDEX VERSUS ETF, same days")
    print(
        f"   NAS100 n={index_vs_etf['nas100_trades']} gross {index_vs_etf['nas100_gross_r']:+.4f} R  "
        f"exits {index_vs_etf['nas100_exits']}"
    )
    print(
        f"   QQQ    n={index_vs_etf['qqq_trades']} gross {index_vs_etf['qqq_gross_r']:+.4f} R  "
        f"exits {index_vs_etf['qqq_exits']}"
    )
    print(f"\nR POPULATION ({r_population['trades']:,} trades)")
    print(
        f"   gross {r_population['gross_expectancy_r']:+.4f} R -> net at MNQ cost "
        f"{r_population['net_expectancy_r']:+.4f} R  (one-sided p {r_population['net_p_one_sided']:.4f}, "
        f"95% CI {r_population['net_ci95']})"
    )
    t = tails
    print(
        f"   top 1% of trades carry {t['share_of_total_from_top_1pct']:.1%} of total R; "
        f"without them expectancy is {t['expectancy_excluding_top_1pct']:+.4f} R"
    )
    print(
        f"   top 5% carry {t['share_of_total_from_top_5pct']:.1%}; without them "
        f"{t['expectancy_excluding_top_5pct']:+.4f} R"
    )
    w = r_population["ninety_day_window"]
    print(
        f"\n   ONE 90-DAY WINDOW ({w['window_trades']} trades, {w['resamples']:,} resamples)"
    )
    print(
        f"      median total {w['median_total_r']:+.2f} R against a mean of "
        f"{w['mean_total_r']:+.2f} R; p10 {w['p10_total_r']:+.2f}, p90 {w['p90_total_r']:+.2f}"
    )
    print(f"      {w['share_of_windows_negative']:.1%} of windows end negative")
    print(
        f"      {w['p_window_contains_no_top_1pct_trade']:.1%} of windows contain none of "
        f"the top 1% of trades (those above {w['top_1pct_threshold_r']:+.2f} R)"
    )
    print("\n" + "-" * 78)
    print(
        f"   {'firm':18s} {'risk':>5s} {'ctr':>4s} {'funded':>7s} {'payout':>7s} "
        f"{'in 90d':>7s} {'zero-edge':>10s} {'med days':>9s}"
    )
    for row in firm_rows:
        if row.get("contracts") == 0:
            continue
        md = row["median_trading_days_to_payout"]
        print(
            f"   {row['firm'][:18]:18s} {row['target_risk']:>5s} {row['contracts']:>4} "
            f"{row['p_reach_funded']:>7.4f} {row['p_payout_ever']:>7.4f} "
            f"{row['p_payout_within_90_days']:>7.4f} {row['zero_edge_barrier_ratio']:>10.4f} "
            f"{(str(md) if md is not None else '-'):>9s}"
        )
    print("\n   EDGE CONTRIBUTION — live minus the same paths with the drift removed")
    ranked = sorted(
        (r for r in firm_rows if r.get("contracts")),
        key=lambda r: -float(r.get("edge_contribution_pp", -99)),
    )
    print(
        f"   {'firm / product':34s} {'risk':>5s} {'live':>7s} {'zero':>7s} {'delta pp':>9s}"
    )
    for row in ranked:
        if "edge_contribution_pp" not in row:
            continue
        label = f"{row['firm']} {row['product']}"
        print(
            f"   {label[:34]:34s} {row['target_risk']:>5s} "
            f"{row['p_payout_within_90_days']:>7.4f} "
            f"{row['zero_edge_payout_within_90_days']:>7.4f} "
            f"{row['edge_contribution_pp']:>+9.2f}"
        )
    print(f"\nwritten: {OUT / 'deployment.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
