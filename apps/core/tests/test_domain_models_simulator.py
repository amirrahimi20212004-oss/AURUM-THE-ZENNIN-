"""The Simulator (`docs/77` §11, ADR-0061) -- named-scenario framing
over `executor.execute`. No stochastic behaviour."""

from collections.abc import Mapping
from decimal import Decimal

import pytest

from aurum_core.domain_models.executor import DomainModelExecutionError, execute
from aurum_core.domain_models.model import build_domain_model
from aurum_core.domain_models.simulator import (
    simulate,
    simulate_scenarios,
)
from support.domain_models_fixtures import (
    NOW,
    D,
    make_constraint,
    make_simple_cost_model,
    make_variable,
)


def test_simulate_produces_the_scenario_name() -> None:
    model = make_simple_cost_model()
    result = simulate(
        model,
        {"quantity": D("5"), "unit_price": D("3")},
        scenario_name="base",
        evaluated_at=NOW,
    )
    assert result.scenario_name == "base"


def test_simulate_evaluation_matches_direct_execute() -> None:
    """`simulate` is a thin wrapper -- same computation as `execute`
    (module docstring)."""
    model = make_simple_cost_model()
    inputs = {"quantity": D("5"), "unit_price": D("3")}
    direct = execute(model, inputs, evaluated_at=NOW)
    simulated = simulate(model, inputs, scenario_name="base", evaluated_at=NOW)
    assert simulated.evaluation == direct


def test_simulate_propagates_execution_errors() -> None:
    model = make_simple_cost_model()
    with pytest.raises(DomainModelExecutionError):
        simulate(
            model, {"quantity": D("5")}, scenario_name="incomplete", evaluated_at=NOW
        )


# --- simulate_scenarios ---------------------------------------------------------------


def test_simulate_scenarios_of_empty_is_empty() -> None:
    model = make_simple_cost_model()
    assert simulate_scenarios(model, {}, evaluated_at=NOW) == ()


def test_simulate_scenarios_evaluates_every_named_scenario() -> None:
    model = make_simple_cost_model()
    results = simulate_scenarios(
        model,
        {
            "low": {"quantity": D("1"), "unit_price": D("1")},
            "high": {"quantity": D("100"), "unit_price": D("50")},
        },
        evaluated_at=NOW,
    )
    assert {r.scenario_name for r in results} == {"low", "high"}


def test_simulate_scenarios_is_sorted_by_name() -> None:
    model = make_simple_cost_model()
    results = simulate_scenarios(
        model,
        {
            "zebra": {"quantity": D("1"), "unit_price": D("1")},
            "alpha": {"quantity": D("2"), "unit_price": D("2")},
        },
        evaluated_at=NOW,
    )
    assert [r.scenario_name for r in results] == ["alpha", "zebra"]


def test_simulate_scenarios_each_scenario_is_independently_evaluated() -> None:
    """One scenario's own inputs never leak into another's (module
    docstring)."""
    model = make_simple_cost_model()
    results = simulate_scenarios(
        model,
        {
            "low": {"quantity": D("1"), "unit_price": D("1")},
            "high": {"quantity": D("100"), "unit_price": D("50")},
        },
        evaluated_at=NOW,
    )
    by_name = {r.scenario_name: r for r in results}
    assert dict(by_name["low"].evaluation.outputs) == {"cost": D("1")}
    assert dict(by_name["high"].evaluation.outputs) == {"cost": D("5000")}


def test_simulate_scenarios_is_deterministic() -> None:
    model = make_simple_cost_model()
    scenarios = {"base": {"quantity": D("5"), "unit_price": D("3")}}
    first = simulate_scenarios(model, scenarios, evaluated_at=NOW)
    second = simulate_scenarios(model, scenarios, evaluated_at=NOW)
    assert first == second


def test_simulation_result_sorts_by_scenario_name() -> None:
    model = make_simple_cost_model()
    inputs = {"quantity": D("5"), "unit_price": D("3")}
    a = simulate(model, inputs, scenario_name="a", evaluated_at=NOW)
    b = simulate(model, inputs, scenario_name="b", evaluated_at=NOW)
    assert sorted([b, a]) == [a, b]


def test_simulation_result_lt_returns_notimplemented_for_other_types() -> None:
    model = make_simple_cost_model()
    result = simulate(
        model,
        {"quantity": D("5"), "unit_price": D("3")},
        scenario_name="a",
        evaluated_at=NOW,
    )
    assert result.__lt__(object()) is NotImplemented


def test_simulate_scenarios_with_a_single_scenario() -> None:
    model = make_simple_cost_model()
    results = simulate_scenarios(
        model, {"only": {"quantity": D("1"), "unit_price": D("1")}}, evaluated_at=NOW
    )
    assert len(results) == 1
    assert results[0].scenario_name == "only"


def test_simulate_scenarios_with_many_scenarios() -> None:
    model = make_simple_cost_model()
    scenarios = {
        f"scenario_{i}": {"quantity": D(i), "unit_price": D("1")} for i in range(1, 11)
    }
    results = simulate_scenarios(model, scenarios, evaluated_at=NOW)
    assert len(results) == 10
    assert [r.scenario_name for r in results] == sorted(scenarios)


def test_simulation_result_carries_the_full_evaluation() -> None:
    model = make_simple_cost_model()
    result = simulate(
        model,
        {"quantity": D("5"), "unit_price": D("3")},
        scenario_name="base",
        evaluated_at=NOW,
    )
    assert dict(result.evaluation.outputs) == {"cost": D("15")}


def test_simulate_with_a_failing_constraint_still_returns_a_result() -> None:
    """`simulate` does not filter or reject on constraint failure --
    same "check, never enforce" discipline as `execute`."""
    x = make_variable(identifier="x", name="X")

    def always_fails(values: Mapping[str, Decimal]) -> bool:
        return False

    constraint = make_constraint(identifier="c", variables=("x",), checker=always_fails)
    model = build_domain_model(
        identifier="m",
        name="M",
        description="d",
        variables=(x,),
        constraints=(constraint,),
        inputs=("x",),
        provenance="p",
        confidence=D("0.5"),
    )
    result = simulate(model, {"x": D("1")}, scenario_name="failing", evaluated_at=NOW)
    assert result.evaluation.constraint_results[0].satisfied is False


def test_two_scenarios_with_the_same_name_do_not_crash_sorting() -> None:
    """Ties in `scenario_name` are legitimate (a caller error, not a
    reason to raise) -- `sorted()` must not crash on them."""
    model = make_simple_cost_model()
    inputs = {"quantity": D("5"), "unit_price": D("3")}
    a = simulate(model, inputs, scenario_name="same", evaluated_at=NOW)
    b = simulate(model, inputs, scenario_name="same", evaluated_at=NOW)
    result = sorted([b, a])
    assert len(result) == 2
