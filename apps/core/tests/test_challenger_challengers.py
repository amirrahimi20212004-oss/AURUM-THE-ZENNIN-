"""Challenger one-variable-diff enforcement (task brief "Challenger"/
"Scientific Method": "Exactly ONE variable may differ... Reject any
experiment that changes more than one independent variable"). Requires
a real Postgres with migrations applied.
"""

from uuid import uuid4

import pytest
from aurum_contracts import DecimalValue

from aurum_core.challenger import (
    ChallengerError,
    create_challenger,
    get_challenger,
    list_challengers_for_champion,
    seed_initial_champion,
    validate_single_variable_diff,
)
from aurum_core.research.hypotheses import register_hypothesis


def _strategy_id() -> str:
    return f"challenger-test-strategy-{uuid4().hex[:12]}"


def _registered_hypothesis_id() -> str:
    hypothesis_id = f"challenger-test-hyp-{uuid4().hex[:12]}"
    register_hypothesis(
        hypothesis_id=hypothesis_id,
        family_id=hypothesis_id,
        statement="Raising the ATR multiplier reduces stop-outs during volatile regimes.",
        mechanism_reasoning="A wider stop gives price more room before the structural invalidation level is reached.",
        source="human",
        registered_by="test-suite",
    )
    return hypothesis_id


def _seed_champion(*, atr: str = "0.40", stop: str = "1.5") -> str:
    strategy_id = _strategy_id()
    champion = seed_initial_champion(
        strategy_id=strategy_id,
        strategy_version="v1",
        parameter_values={
            "FP-ATR": DecimalValue.from_str(atr),
            "FP-STOP": DecimalValue.from_str(stop),
        },
        created_by="test-suite",
    )
    return champion.champion_id


def test_create_challenger_varies_exactly_the_named_parameter() -> None:
    champion_id = _seed_champion()
    hypothesis_id = _registered_hypothesis_id()
    challenger = create_challenger(
        champion_id=champion_id,
        hypothesis_id=hypothesis_id,
        varied_parameter_id="FP-ATR",
        varied_parameter_display_alias="atr_multiplier",
        new_value=DecimalValue.from_str("0.55"),
        rationale="Increasing sweep depth from 0.40 to 0.55 may improve expectancy during Bull Trend regimes.",
        author="researcher-a",
    )
    assert challenger.varied_parameter_id == "FP-ATR"
    assert (
        challenger.base_value.to_decimal() == DecimalValue.from_str("0.40").to_decimal()
    )
    assert (
        challenger.challenger_value.to_decimal()
        == DecimalValue.from_str("0.55").to_decimal()
    )
    # Every other parameter is copied verbatim from the champion.
    assert (
        challenger.parameter_values["FP-STOP"].to_decimal()
        == DecimalValue.from_str("1.5").to_decimal()
    )
    assert (
        challenger.parameter_values["FP-ATR"].to_decimal()
        == DecimalValue.from_str("0.55").to_decimal()
    )


def test_create_challenger_refuses_an_unregistered_hypothesis() -> None:
    champion_id = _seed_champion()
    with pytest.raises(ChallengerError, match="unregistered hypothesis_id"):
        create_challenger(
            champion_id=champion_id,
            hypothesis_id="never-registered-hypothesis",
            varied_parameter_id="FP-ATR",
            varied_parameter_display_alias="atr_multiplier",
            new_value=DecimalValue.from_str("0.55"),
            rationale="test",
            author="researcher-a",
        )


def test_create_challenger_refuses_unknown_parameter_id() -> None:
    champion_id = _seed_champion()
    hypothesis_id = _registered_hypothesis_id()
    with pytest.raises(ChallengerError, match="not one of champion"):
        create_challenger(
            champion_id=champion_id,
            hypothesis_id=hypothesis_id,
            varied_parameter_id="FP-DOES-NOT-EXIST",
            varied_parameter_display_alias="mystery",
            new_value=DecimalValue.from_str("1"),
            rationale="test",
            author="researcher-a",
        )


def test_create_challenger_refuses_a_value_equal_to_the_champions() -> None:
    champion_id = _seed_champion(atr="0.40")
    hypothesis_id = _registered_hypothesis_id()
    with pytest.raises(ChallengerError, match="equals the champion's current value"):
        create_challenger(
            champion_id=champion_id,
            hypothesis_id=hypothesis_id,
            varied_parameter_id="FP-ATR",
            varied_parameter_display_alias="atr_multiplier",
            new_value=DecimalValue.from_str("0.40"),
            rationale="test",
            author="researcher-a",
        )


def test_create_challenger_refuses_out_of_range_value() -> None:
    champion_id = _seed_champion(atr="0.40")
    hypothesis_id = _registered_hypothesis_id()
    with pytest.raises(ChallengerError, match="allowed_max"):
        create_challenger(
            champion_id=champion_id,
            hypothesis_id=hypothesis_id,
            varied_parameter_id="FP-ATR",
            varied_parameter_display_alias="atr_multiplier",
            new_value=DecimalValue.from_str("10.0"),
            rationale="test",
            author="researcher-a",
            allowed_min=DecimalValue.from_str("0.1"),
            allowed_max=DecimalValue.from_str("1.0"),
        )


def test_get_challenger_roundtrips() -> None:
    champion_id = _seed_champion()
    hypothesis_id = _registered_hypothesis_id()
    created = create_challenger(
        champion_id=champion_id,
        hypothesis_id=hypothesis_id,
        varied_parameter_id="FP-ATR",
        varied_parameter_display_alias="atr_multiplier",
        new_value=DecimalValue.from_str("0.55"),
        rationale="test",
        author="researcher-a",
    )
    reloaded = get_challenger(created.challenger_id)
    assert reloaded.challenger_id == created.challenger_id
    assert reloaded.fingerprint == created.fingerprint


def test_list_challengers_for_champion_returns_every_challenger_ever_proposed() -> None:
    champion_id = _seed_champion()
    hypothesis_id = _registered_hypothesis_id()
    first = create_challenger(
        champion_id=champion_id,
        hypothesis_id=hypothesis_id,
        varied_parameter_id="FP-ATR",
        varied_parameter_display_alias="atr_multiplier",
        new_value=DecimalValue.from_str("0.55"),
        rationale="test one",
        author="researcher-a",
    )
    second = create_challenger(
        champion_id=champion_id,
        hypothesis_id=hypothesis_id,
        varied_parameter_id="FP-STOP",
        varied_parameter_display_alias="stop_distance",
        new_value=DecimalValue.from_str("2.0"),
        rationale="test two",
        author="researcher-b",
    )
    listed_ids = {c.challenger_id for c in list_challengers_for_champion(champion_id)}
    assert listed_ids == {first.challenger_id, second.challenger_id}


def test_validate_single_variable_diff_accepts_exactly_one_difference() -> None:
    champion_values = {
        "FP-ATR": DecimalValue.from_str("0.40"),
        "FP-STOP": DecimalValue.from_str("1.5"),
    }
    challenger_values = {
        "FP-ATR": DecimalValue.from_str("0.55"),
        "FP-STOP": DecimalValue.from_str("1.5"),
    }
    assert (
        validate_single_variable_diff(
            champion_values=champion_values, challenger_values=challenger_values
        )
        == "FP-ATR"
    )


def test_validate_single_variable_diff_rejects_two_independent_variables() -> None:
    """Task brief's own adversarial example: "Never allow ATR + Stop +
    Session in the same challenger"."""
    champion_values = {
        "FP-ATR": DecimalValue.from_str("0.40"),
        "FP-STOP": DecimalValue.from_str("1.5"),
    }
    challenger_values = {
        "FP-ATR": DecimalValue.from_str("0.55"),
        "FP-STOP": DecimalValue.from_str("2.0"),
    }
    with pytest.raises(ChallengerError, match="varies 2 parameters"):
        validate_single_variable_diff(
            champion_values=champion_values, challenger_values=challenger_values
        )


def test_validate_single_variable_diff_rejects_zero_differences() -> None:
    champion_values = {"FP-ATR": DecimalValue.from_str("0.40")}
    with pytest.raises(ChallengerError, match="identical to its champion"):
        validate_single_variable_diff(
            champion_values=champion_values, challenger_values=dict(champion_values)
        )


def test_validate_single_variable_diff_rejects_mismatched_parameter_sets() -> None:
    champion_values = {"FP-ATR": DecimalValue.from_str("0.40")}
    challenger_values = {
        "FP-ATR": DecimalValue.from_str("0.40"),
        "FP-EXTRA": DecimalValue.from_str("1"),
    }
    with pytest.raises(ChallengerError, match="exactly the same parameter_ids"):
        validate_single_variable_diff(
            champion_values=champion_values, challenger_values=challenger_values
        )
