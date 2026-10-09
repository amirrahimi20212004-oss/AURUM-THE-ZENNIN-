"""Tests for the challenge simulator and the ELCE function.

The simulator's job is to price a structure, so the test that matters most
is the one against a known answer: a driftless walk between two absorbing
barriers touches the upper one first with probability
`lower / (upper + lower)`. If the simulator cannot reproduce that, nothing
else it produces is worth reading.

The second group of tests pins the properties the whole P350 conclusion
rests on — that without an edge the outcome is fixed by the rules and not
by style, that lumpy bets make it worse rather than better, and that
leaving out the second evaluation phase overstates a programme by a large
and specific factor.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from aurum_core.capital import (
    AccountRules,
    CapitalError,
    TradeProfile,
    compute_elce,
    expected_payouts,
    minimum_viable_edge,
    simulate_challenge,
    zero_edge_profile,
)


def _rules(
    target: str = "0.08",
    drawdown: str = "0.10",
    daily: str | None = None,
    *,
    trailing: bool = False,
    min_days: int = 0,
    fee: str = "500",
    max_days: int | None = 2000,
) -> AccountRules:
    return AccountRules(
        name=f"T{target}/D{drawdown}",
        account_size=Decimal(100000),
        fee=Decimal(fee),
        profit_target_pct=Decimal(target),
        max_drawdown_pct=Decimal(drawdown),
        daily_drawdown_pct=Decimal(daily) if daily else None,
        trailing_drawdown=trailing,
        min_trading_days=min_days,
        max_days=max_days,
        profit_split=Decimal("0.8"),
        evidence="ASSUMED",
    )


def test_the_simulator_reproduces_the_closed_form() -> None:
    """**The test everything else depends on.**

    Small steps, no daily limit, no minimum days, generous horizon — the
    conditions the closed form assumes. The simulated pass probability must
    land on `D / (T + D)`.
    """
    rules = _rules("0.08", "0.10")
    profile = zero_edge_profile(Decimal(1), Decimal("0.002"), 10)
    outcome = simulate_challenge(rules, profile, paths=20000)

    assert rules.barrier_ratio == Decimal("0.10") / Decimal("0.18")
    assert abs(outcome.pass_probability - rules.barrier_ratio) < Decimal("0.02")


def test_a_symmetric_structure_is_a_coin_flip() -> None:
    rules = _rules("0.10", "0.10")
    profile = zero_edge_profile(Decimal(1), Decimal("0.002"), 10)
    outcome = simulate_challenge(rules, profile, paths=20000)
    assert abs(outcome.pass_probability - Decimal("0.5")) < Decimal("0.02")


def test_without_an_edge_style_does_not_change_the_outcome() -> None:
    """Reward-to-risk and win rate trade off exactly, leaving the barrier
    problem untouched. Only drift moves a barrier probability."""
    rules = _rules("0.08", "0.10")
    results = [
        simulate_challenge(
            rules,
            zero_edge_profile(Decimal(reward), Decimal("0.002"), 10),
            paths=12000,
        ).pass_probability
        for reward in ("0.5", "1", "2", "3")
    ]
    assert max(results) - min(results) < Decimal("0.05")


def test_lumpy_bets_lower_the_pass_probability() -> None:
    """Overshooting a barrier wastes the distance beyond it, and the loss
    barrier is the nearer one in the cases that decide the outcome. So
    betting bigger makes a zero-edge trader worse off, not merely faster."""
    rules = _rules("0.06", "0.12")
    small = simulate_challenge(
        rules, zero_edge_profile(Decimal(1), Decimal("0.001"), 20), paths=12000
    ).pass_probability
    large = simulate_challenge(
        rules, zero_edge_profile(Decimal(1), Decimal("0.01"), 20), paths=12000
    ).pass_probability
    assert small > large
    assert abs(small - rules.barrier_ratio) < abs(large - rules.barrier_ratio)


def test_an_edge_raises_the_pass_probability_monotonically() -> None:
    rules = _rules("0.08", "0.10", "0.05", min_days=5)
    previous = Decimal(0)
    for expectancy in ("0.00", "0.05", "0.10", "0.20"):
        win_rate = (Decimal(1) + Decimal(expectancy)) / Decimal(3)
        profile = TradeProfile(
            win_rate=win_rate,
            reward_risk=Decimal(2),
            risk_pct=Decimal("0.005"),
            trades_per_day=3,
        )
        result = simulate_challenge(rules, profile, paths=6000).pass_probability
        assert result > previous
        previous = result


def test_a_daily_limit_can_only_lower_the_pass_probability() -> None:
    """A second absorbing barrier cannot help."""
    profile = TradeProfile(
        win_rate=Decimal(1) / Decimal(3),
        reward_risk=Decimal(2),
        risk_pct=Decimal("0.02"),
        trades_per_day=4,
    )
    without = simulate_challenge(_rules("0.08", "0.10"), profile, paths=8000)
    with_daily = simulate_challenge(_rules("0.08", "0.10", "0.04"), profile, paths=8000)
    assert with_daily.pass_probability <= without.pass_probability
    assert with_daily.failed_daily > 0


def test_a_trailing_drawdown_is_strictly_harsher() -> None:
    profile = zero_edge_profile(Decimal(2), Decimal("0.005"), 3)
    flat = simulate_challenge(_rules("0.08", "0.10"), profile, paths=8000)
    trailing = simulate_challenge(
        _rules("0.08", "0.10", trailing=True), profile, paths=8000
    )
    assert trailing.pass_probability < flat.pass_probability


def test_omitting_the_second_phase_overstates_the_programme() -> None:
    """The single largest modelling error available here.

    Two evaluations must both be passed, and the product is far below
    either one. A model that prices one phase reports a programme that
    does not exist.
    """
    profile = zero_edge_profile(Decimal(2), Decimal("0.005"), 3)
    one = compute_elce(
        _rules("0.08", "0.10", "0.05", min_days=5),
        profile,
        payout_cycle_target_pct=Decimal("0.08"),
        paths=4000,
    )
    two = compute_elce(
        _rules("0.08", "0.10", "0.05", min_days=5),
        profile,
        payout_cycle_target_pct=Decimal("0.08"),
        second_phase=_rules("0.05", "0.10", "0.05", min_days=5),
        paths=4000,
    )
    assert two.pass_probability < one.pass_probability
    assert two.elce < one.elce


def test_the_programme_is_positive_at_zero_edge_because_payouts_dwarf_fees() -> None:
    """The finding that inverts the brief's premise.

    A payout is many times the fee, so a disciplined trader with no edge at
    all is not in a losing game. This is what makes the binding constraint
    cost control rather than prediction.
    """
    profile = zero_edge_profile(Decimal(2), Decimal("0.005"), 3)
    result = compute_elce(
        _rules("0.08", "0.10", "0.05", min_days=5),
        profile,
        payout_cycle_target_pct=Decimal("0.08"),
        second_phase=_rules("0.05", "0.10", "0.05", min_days=5),
        funded_trailing=True,
        paths=4000,
    )
    assert result.elce > 0
    assert result.expected_attempts > 1


def test_the_breakeven_expectancy_is_negative() -> None:
    """The Minimum Viable Edge, and the reason the scan must start below
    zero: a search beginning at zero would find no crossing and report the
    wrong constraint."""
    breakeven, curve = minimum_viable_edge(
        _rules("0.08", "0.10", "0.05", min_days=5),
        second_phase=_rules("0.05", "0.10", "0.05", min_days=5),
        funded_trailing=True,
        reward_risk=Decimal(2),
        risk_pct=Decimal("0.005"),
        trades_per_day=3,
        payout_cycle_target_pct=Decimal("0.08"),
        paths=1500,
        steps=12,
    )
    assert breakeven is not None
    assert breakeven < 0
    assert len(curve) == 13
    # ELCE must be monotone increasing in expectancy.
    values = [v for _e, v in curve]
    assert values[0] < values[-1]


def test_expected_payouts_is_a_truncated_series() -> None:
    """Truncated rather than infinite, because an infinite series assumes
    the firm, the rules and the edge all last forever."""
    assert expected_payouts(Decimal(0)) == Decimal(0)
    truncated = expected_payouts(Decimal("0.5"), max_cycles=4)
    assert truncated < Decimal(1)
    assert truncated < expected_payouts(Decimal("0.5"), max_cycles=24)


def test_a_daily_limit_above_the_total_limit_is_refused() -> None:
    """A rule that can never bind is a sign the terms were transcribed
    wrongly, and silently accepting it would price the wrong instrument."""
    with pytest.raises(CapitalError, match="can never bind"):
        _rules("0.08", "0.05", "0.10")


def test_evidence_grade_defaults_to_unknown() -> None:
    """A rule set with no stated provenance must not look verified."""
    rules = AccountRules(
        name="x",
        account_size=Decimal(1000),
        fee=Decimal(1),
        profit_target_pct=Decimal("0.1"),
        max_drawdown_pct=Decimal("0.1"),
        daily_drawdown_pct=None,
        trailing_drawdown=False,
        min_trading_days=0,
        max_days=10,
        profit_split=Decimal("0.8"),
    )
    assert rules.evidence == "UNKNOWN"


def test_expectancy_is_net_of_cost() -> None:
    gross = TradeProfile(
        win_rate=Decimal(1) / Decimal(3),
        reward_risk=Decimal(2),
        risk_pct=Decimal("0.005"),
        trades_per_day=3,
    )
    with_cost = TradeProfile(
        win_rate=Decimal(1) / Decimal(3),
        reward_risk=Decimal(2),
        risk_pct=Decimal("0.005"),
        trades_per_day=3,
        cost_r=Decimal("0.05"),
    )
    assert abs(gross.expectancy_r) < Decimal("0.0001")
    assert with_cost.expectancy_r == gross.expectancy_r - Decimal("0.05")


def test_a_replay_reproduces_the_result_exactly() -> None:
    rules = _rules("0.08", "0.10", "0.05")
    profile = zero_edge_profile(Decimal(2), Decimal("0.005"), 3)
    first = simulate_challenge(rules, profile, paths=3000, seed=42)
    second = simulate_challenge(rules, profile, paths=3000, seed=42)
    assert first.pass_probability == second.pass_probability
    third = simulate_challenge(rules, profile, paths=3000, seed=43)
    assert third.pass_probability != first.pass_probability
