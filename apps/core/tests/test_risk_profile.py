"""`risk.profile` — `RiskProfile` validation/derived fractions (pure)
and `research_risk_profile`'s registry round-trip (`docs/09` §3/§4;
requires a real Postgres with migrations applied for the registry
registration).
"""

import pytest
from aurum_contracts import DecimalValue

from aurum_core.risk.profile import (
    RESEARCH_RISK_PROFILE_VERSION,
    RiskProfile,
    research_risk_profile,
    with_assigned_capital_budget,
)


def _profile(**overrides: object) -> RiskProfile:
    base: dict[str, object] = {
        "version": "test-v1",
        "risk_per_trade_fraction": DecimalValue.from_str("0.0025"),
        "max_risk_per_trade_fraction_post_validation": DecimalValue.from_str("0.005"),
        "daily_loss_limit_fraction": DecimalValue.from_str("0.0075"),
        "weekly_loss_limit_fraction": DecimalValue.from_str("0.02"),
        "max_full_risk_losses_per_day": 2,
        "max_simultaneous_positions": 1,
        "min_reward_risk_ratio": DecimalValue.from_str("1.5"),
        "min_stop_distance_fraction": DecimalValue.from_str("0.0005"),
        "max_stop_distance_fraction": DecimalValue.from_str("0.05"),
        "max_entry_cost_fraction_of_planned_risk": DecimalValue.from_str("0.10"),
        "max_account_state_age_seconds": 300,
        "max_cost_data_age_seconds": 300,
    }
    base.update(overrides)
    return RiskProfile(**base)  # type: ignore[arg-type]


def test_derived_fractions_equal_simultaneous_positions_times_per_trade_fraction() -> (
    None
):
    profile = _profile(max_simultaneous_positions=4)
    expected = "0.0100"
    assert profile.max_total_open_risk_fraction.as_decimal_string() == expected
    assert profile.max_risk_per_strategy_fraction.as_decimal_string() == expected
    assert profile.max_risk_per_direction_fraction.as_decimal_string() == expected
    assert profile.max_instrument_exposure_fraction.as_decimal_string() == expected


def test_rejects_empty_version() -> None:
    with pytest.raises(ValueError, match="version"):
        _profile(version="")


def test_rejects_zero_max_simultaneous_positions() -> None:
    with pytest.raises(ValueError, match="max_simultaneous_positions"):
        _profile(max_simultaneous_positions=0)


def test_emergency_halt_defaults_false() -> None:
    assert _profile().emergency_halt_active is False


def test_research_risk_profile_matches_docs_09_defaults() -> None:
    profile = research_risk_profile()
    assert profile.version == RESEARCH_RISK_PROFILE_VERSION
    assert profile.risk_per_trade_fraction == DecimalValue.from_str("0.0025")
    assert profile.max_risk_per_trade_fraction_post_validation == DecimalValue.from_str(
        "0.005"
    )
    assert profile.daily_loss_limit_fraction == DecimalValue.from_str("0.0075")
    assert profile.weekly_loss_limit_fraction == DecimalValue.from_str("0.02")
    assert profile.max_full_risk_losses_per_day == 2
    assert profile.max_simultaneous_positions == 1
    assert profile.min_reward_risk_ratio == DecimalValue.from_str("1.5")
    assert profile.min_stop_distance_fraction == DecimalValue.from_str("0.0005")
    assert profile.max_stop_distance_fraction == DecimalValue.from_str("0.05")
    assert profile.max_entry_cost_fraction_of_planned_risk == DecimalValue.from_str(
        "0.10"
    )
    assert profile.max_account_state_age_seconds == 300
    assert profile.max_cost_data_age_seconds == 300
    assert profile.emergency_halt_active is False


def test_research_risk_profile_is_idempotent_to_construct() -> None:
    first = research_risk_profile()
    second = research_risk_profile()
    assert first == second


def test_with_assigned_capital_budget_replaces_only_risk_per_trade_fraction() -> None:
    """`docs/09` §9a (Milestone 24, ADR-0026): every other field is
    untouched -- this is a pure substitution, not a second constructor
    with its own defaults."""
    base = _profile()
    budgeted = with_assigned_capital_budget(
        base, risk_per_trade_fraction=DecimalValue.from_str("0.00125")
    )
    assert budgeted.risk_per_trade_fraction == DecimalValue.from_str("0.00125")
    assert budgeted.version == base.version
    assert budgeted.max_risk_per_trade_fraction_post_validation == (
        base.max_risk_per_trade_fraction_post_validation
    )
    assert budgeted.daily_loss_limit_fraction == base.daily_loss_limit_fraction
    assert budgeted.weekly_loss_limit_fraction == base.weekly_loss_limit_fraction
    assert budgeted.max_full_risk_losses_per_day == base.max_full_risk_losses_per_day
    assert budgeted.max_simultaneous_positions == base.max_simultaneous_positions
    assert budgeted.min_reward_risk_ratio == base.min_reward_risk_ratio


def test_with_assigned_capital_budget_does_not_mutate_the_original_profile() -> None:
    base = _profile()
    with_assigned_capital_budget(
        base, risk_per_trade_fraction=DecimalValue.from_str("0.001")
    )
    assert base.risk_per_trade_fraction == DecimalValue.from_str("0.0025")


def test_with_assigned_capital_budget_derived_fractions_use_the_new_value() -> None:
    base = _profile(max_simultaneous_positions=1)
    budgeted = with_assigned_capital_budget(
        base, risk_per_trade_fraction=DecimalValue.from_str("0.001")
    )
    assert budgeted.max_total_open_risk_fraction == DecimalValue.from_str("0.001")
