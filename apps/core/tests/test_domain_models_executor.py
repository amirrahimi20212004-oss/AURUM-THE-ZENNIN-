"""The Domain Model Executor (`docs/77` §10, ADR-0061) -- deterministic
forward evaluation. No optimisation."""

from collections.abc import Mapping
from datetime import datetime
from decimal import Decimal

import pytest

from aurum_core.domain_models.executor import (
    ConstraintCheckResult,
    DomainModelExecutionError,
    execute,
)
from aurum_core.domain_models.model import build_domain_model
from support.domain_models_fixtures import (
    NOW,
    D,
    make_constraint,
    make_equation,
    make_simple_cost_model,
    make_variable,
    sum_evaluator,
)

_NAIVE = datetime(2026, 1, 1)


# --- happy path -------------------------------------------------------------------------


def test_execute_resolves_the_declared_output() -> None:
    model = make_simple_cost_model()
    evaluation = execute(
        model, {"quantity": D("10"), "unit_price": D("2.5")}, evaluated_at=NOW
    )
    assert dict(evaluation.outputs) == {"cost": D("25.0")}


def test_execute_carries_the_domain_model_id() -> None:
    model = make_simple_cost_model()
    evaluation = execute(
        model, {"quantity": D("10"), "unit_price": D("2.5")}, evaluated_at=NOW
    )
    assert evaluation.domain_model_id == model.domain_model_id


def test_execute_carries_evaluated_at() -> None:
    model = make_simple_cost_model()
    evaluation = execute(
        model, {"quantity": D("10"), "unit_price": D("2.5")}, evaluated_at=NOW
    )
    assert evaluation.evaluated_at == NOW


def test_execute_records_the_inputs_sorted() -> None:
    model = make_simple_cost_model()
    evaluation = execute(
        model, {"unit_price": D("2.5"), "quantity": D("10")}, evaluated_at=NOW
    )
    assert evaluation.inputs == (("quantity", D("10")), ("unit_price", D("2.5")))


def test_execute_derives_a_deterministic_evaluation_id() -> None:
    model = make_simple_cost_model()
    inputs = {"quantity": D("10"), "unit_price": D("2.5")}
    first = execute(model, inputs, evaluated_at=NOW)
    second = execute(model, inputs, evaluated_at=NOW)
    assert first.evaluation_id == second.evaluation_id
    assert first.evaluation_id.startswith("dme-")


def test_execute_checks_constraints_and_reports_pass() -> None:
    model = make_simple_cost_model()
    evaluation = execute(
        model, {"quantity": D("10"), "unit_price": D("2.5")}, evaluated_at=NOW
    )
    assert len(evaluation.constraint_results) == 1
    assert evaluation.constraint_results[0].satisfied is True


def test_execute_reports_a_failed_constraint_without_raising() -> None:
    """Constraints are checked, never enforced (module docstring) --
    a failed constraint is reported, execution still succeeds."""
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
    evaluation = execute(model, {"x": D("1")}, evaluated_at=NOW)
    assert evaluation.constraint_results[0].satisfied is False
    assert "violated" in evaluation.constraint_results[0].detail


def test_execute_resolves_a_multi_equation_chain() -> None:
    """Equations declared out of dependency order still resolve --
    `_resolve_equations` is a fixed-point iteration, not a single
    linear pass (module docstring)."""
    a = make_variable(identifier="a", name="A")
    b = make_variable(identifier="b", name="B")
    c = make_variable(identifier="c", name="C")
    d = make_variable(identifier="d", name="D")

    eq_c_from_d = make_equation(
        identifier="eq2",
        inputs=("c",),
        outputs=("d",),
        evaluator=lambda i: i["c"] * D("2"),
    )
    eq_a_b_to_c = make_equation(
        identifier="eq1",
        inputs=("a", "b"),
        outputs=("c",),
        evaluator=sum_evaluator(("a", "b")),
    )
    model = build_domain_model(
        identifier="m",
        name="M",
        description="d",
        variables=(a, b, c, d),
        equations=(eq_c_from_d, eq_a_b_to_c),  # deliberately out of dependency order
        inputs=("a", "b"),
        outputs=("d",),
        provenance="p",
        confidence=D("0.5"),
    )
    evaluation = execute(model, {"a": D("1"), "b": D("2")}, evaluated_at=NOW)
    assert dict(evaluation.outputs) == {"d": D("6")}


# --- failure paths ------------------------------------------------------------------


def test_execute_raises_for_missing_required_input() -> None:
    model = make_simple_cost_model()
    with pytest.raises(DomainModelExecutionError):
        execute(model, {"quantity": D("10")}, evaluated_at=NOW)


def test_execute_raises_for_input_below_lower_bound() -> None:
    model = make_simple_cost_model()
    with pytest.raises(DomainModelExecutionError):
        execute(model, {"quantity": D("-1"), "unit_price": D("2.5")}, evaluated_at=NOW)


def test_execute_raises_for_input_above_upper_bound() -> None:
    x = make_variable(identifier="x", name="X", upper_bound=D("10"))
    model = build_domain_model(
        identifier="m",
        name="M",
        description="d",
        variables=(x,),
        inputs=("x",),
        provenance="p",
        confidence=D("0.5"),
    )
    with pytest.raises(DomainModelExecutionError):
        execute(model, {"x": D("11")}, evaluated_at=NOW)


def test_execute_raises_when_an_output_cannot_be_resolved() -> None:
    """No equation produces the declared output -- the model's own
    outputs cannot all be resolved."""
    x = make_variable(identifier="x", name="X")
    y = make_variable(identifier="y", name="Y")
    model = build_domain_model(
        identifier="m",
        name="M",
        description="d",
        variables=(x, y),
        inputs=("x",),
        outputs=("y",),
        provenance="p",
        confidence=D("0.5"),
    )
    with pytest.raises(DomainModelExecutionError):
        execute(model, {"x": D("1")}, evaluated_at=NOW)


def test_execute_raises_for_a_circular_equation_dependency() -> None:
    """Two equations each depending on the other's output can never
    make progress -- the fixed-point iteration stalls and the
    unresolved output is reported, never an infinite loop."""
    a = make_variable(identifier="a", name="A")
    b = make_variable(identifier="b", name="B")
    c = make_variable(identifier="c", name="C")

    eq1 = make_equation(
        identifier="eq1",
        inputs=("a", "c"),
        outputs=("b",),
        evaluator=sum_evaluator(("a", "c")),
    )
    eq2 = make_equation(
        identifier="eq2",
        inputs=("a", "b"),
        outputs=("c",),
        evaluator=sum_evaluator(("a", "b")),
    )
    model = build_domain_model(
        identifier="m",
        name="M",
        description="d",
        variables=(a, b, c),
        equations=(eq1, eq2),
        inputs=("a",),
        outputs=("b", "c"),
        provenance="p",
        confidence=D("0.5"),
    )
    with pytest.raises(DomainModelExecutionError):
        execute(model, {"a": D("1")}, evaluated_at=NOW)


def test_execute_rejects_a_naive_evaluated_at() -> None:
    model = make_simple_cost_model()
    with pytest.raises(ValueError):
        execute(
            model,
            {"quantity": D("10"), "unit_price": D("2.5")},
            evaluated_at=_NAIVE,
        )


# --- determinism ----------------------------------------------------------------------


def test_execute_is_reproducible() -> None:
    model = make_simple_cost_model()
    inputs = {"quantity": D("10"), "unit_price": D("2.5")}
    first = execute(model, inputs, evaluated_at=NOW)
    second = execute(model, inputs, evaluated_at=NOW)
    assert first == second


def test_execute_with_no_equations_still_resolves_pass_through_outputs() -> None:
    """A model whose declared outputs are themselves declared inputs
    resolves trivially -- no equation is required."""
    x = make_variable(identifier="x", name="X")
    model = build_domain_model(
        identifier="m",
        name="M",
        description="d",
        variables=(x,),
        inputs=("x",),
        outputs=(),
        provenance="p",
        confidence=D("0.5"),
    )
    evaluation = execute(model, {"x": D("1")}, evaluated_at=NOW)
    assert dict(evaluation.resolved_values) == {"x": D("1")}


def test_constraint_check_result_sorts_by_identifier() -> None:
    a = ConstraintCheckResult(
        identifier="a", constraint_id="dmc-1", satisfied=True, detail="d"
    )
    b = ConstraintCheckResult(
        identifier="b", constraint_id="dmc-2", satisfied=True, detail="d"
    )
    assert sorted([b, a]) == [a, b]


def test_execute_input_at_exact_lower_bound_is_accepted() -> None:
    x = make_variable(identifier="x", name="X", lower_bound=D("0"))
    model = build_domain_model(
        identifier="m",
        name="M",
        description="d",
        variables=(x,),
        inputs=("x",),
        provenance="p",
        confidence=D("0.5"),
    )
    evaluation = execute(model, {"x": D("0")}, evaluated_at=NOW)
    assert dict(evaluation.resolved_values) == {"x": D("0")}


def test_execute_input_at_exact_upper_bound_is_accepted() -> None:
    x = make_variable(identifier="x", name="X", upper_bound=D("10"))
    model = build_domain_model(
        identifier="m",
        name="M",
        description="d",
        variables=(x,),
        inputs=("x",),
        provenance="p",
        confidence=D("0.5"),
    )
    evaluation = execute(model, {"x": D("10")}, evaluated_at=NOW)
    assert dict(evaluation.resolved_values) == {"x": D("10")}


def test_execute_extra_supplied_inputs_beyond_model_inputs_are_ignored() -> None:
    """Only the model's own declared `inputs` are consumed -- an extra
    key in the caller-supplied mapping is not an error."""
    model = make_simple_cost_model()
    evaluation = execute(
        model,
        {"quantity": D("10"), "unit_price": D("2.5"), "extra_unused_key": D("999")},
        evaluated_at=NOW,
    )
    assert dict(evaluation.outputs) == {"cost": D("25.0")}


def test_execute_with_zero_quantity_produces_zero_cost() -> None:
    model = make_simple_cost_model()
    evaluation = execute(
        model, {"quantity": D("0"), "unit_price": D("2.5")}, evaluated_at=NOW
    )
    assert dict(evaluation.outputs) == {"cost": D("0")}


def test_execute_resolved_values_include_both_inputs_and_outputs() -> None:
    model = make_simple_cost_model()
    evaluation = execute(
        model, {"quantity": D("10"), "unit_price": D("2.5")}, evaluated_at=NOW
    )
    resolved = dict(evaluation.resolved_values)
    assert resolved["quantity"] == D("10")
    assert resolved["unit_price"] == D("2.5")
    assert resolved["cost"] == D("25.0")


def test_execute_a_chain_of_three_dependent_equations() -> None:
    a = make_variable(identifier="a", name="A")
    b = make_variable(identifier="b", name="B")
    c = make_variable(identifier="c", name="C")
    d = make_variable(identifier="d", name="D")

    eq1 = make_equation(
        identifier="eq1",
        inputs=("a",),
        outputs=("b",),
        evaluator=lambda i: i["a"] + D("1"),
    )
    eq2 = make_equation(
        identifier="eq2",
        inputs=("b",),
        outputs=("c",),
        evaluator=lambda i: i["b"] * D("2"),
    )
    eq3 = make_equation(
        identifier="eq3",
        inputs=("c",),
        outputs=("d",),
        evaluator=lambda i: i["c"] - D("1"),
    )
    model = build_domain_model(
        identifier="m",
        name="M",
        description="d",
        variables=(a, b, c, d),
        equations=(eq3, eq1, eq2),  # deliberately unordered
        inputs=("a",),
        outputs=("d",),
        provenance="p",
        confidence=D("0.5"),
    )
    evaluation = execute(model, {"a": D("1")}, evaluated_at=NOW)
    # b = 2, c = 4, d = 3
    assert dict(evaluation.outputs) == {"d": D("3")}


def test_execute_a_model_with_no_declared_outputs_still_resolves_equations() -> None:
    model = make_simple_cost_model()
    unbound = build_domain_model(
        identifier=model.identifier,
        name=model.name,
        description=model.description,
        variables=model.variables,
        equations=model.equations,
        constraints=model.constraints,
        inputs=model.inputs,
        outputs=(),
        provenance=model.provenance,
        confidence=model.confidence,
    )
    evaluation = execute(
        unbound, {"quantity": D("10"), "unit_price": D("2.5")}, evaluated_at=NOW
    )
    assert evaluation.outputs == ()
    assert dict(evaluation.resolved_values)["cost"] == D("25.0")


def test_execute_with_fractional_decimal_inputs() -> None:
    model = make_simple_cost_model()
    evaluation = execute(
        model, {"quantity": D("3.33"), "unit_price": D("1.5")}, evaluated_at=NOW
    )
    assert dict(evaluation.outputs) == {"cost": D("4.995")}


def test_execute_with_large_decimal_inputs() -> None:
    model = make_simple_cost_model()
    evaluation = execute(
        model, {"quantity": D("1000000"), "unit_price": D("999.99")}, evaluated_at=NOW
    )
    assert dict(evaluation.outputs) == {"cost": D("999990000")}


def test_execute_same_inputs_different_model_instance_same_result() -> None:
    """Two independently-constructed but declaratively-identical models
    (same `domain_model_id`) produce identical evaluations."""
    first_model = make_simple_cost_model()
    second_model = make_simple_cost_model()
    inputs = {"quantity": D("10"), "unit_price": D("2.5")}
    first = execute(first_model, inputs, evaluated_at=NOW)
    second = execute(second_model, inputs, evaluated_at=NOW)
    assert first.outputs == second.outputs
    assert first.domain_model_id == second.domain_model_id


def test_execute_evaluation_id_differs_for_different_domain_models() -> None:
    x = make_variable(identifier="x", name="X")
    model_a = build_domain_model(
        identifier="a",
        name="A",
        description="d",
        variables=(x,),
        inputs=("x",),
        provenance="p",
        confidence=D("0.5"),
    )
    model_b = build_domain_model(
        identifier="b",
        name="B",
        description="d",
        variables=(x,),
        inputs=("x",),
        provenance="p",
        confidence=D("0.5"),
    )
    first = execute(model_a, {"x": D("1")}, evaluated_at=NOW)
    second = execute(model_b, {"x": D("1")}, evaluated_at=NOW)
    assert first.evaluation_id != second.evaluation_id


def test_domain_model_execution_error_message_names_missing_inputs() -> None:
    model = make_simple_cost_model()
    try:
        execute(model, {}, evaluated_at=NOW)
    except DomainModelExecutionError as error:
        assert "quantity" in str(error)
        assert "unit_price" in str(error)
    else:
        raise AssertionError("expected DomainModelExecutionError")


def test_domain_model_execution_error_message_names_the_violated_bound() -> None:
    model = make_simple_cost_model()
    try:
        execute(model, {"quantity": D("-5"), "unit_price": D("1")}, evaluated_at=NOW)
    except DomainModelExecutionError as error:
        assert "quantity" in str(error)
    else:
        raise AssertionError("expected DomainModelExecutionError")


def test_execute_with_a_bound_variable_that_is_not_a_declared_input() -> None:
    """A variable declared with bounds but never used as a model input
    or equation participant is simply unused -- not an error."""
    x = make_variable(identifier="x", name="X")
    unused = make_variable(identifier="unused", name="Unused", lower_bound=D("0"))
    model = build_domain_model(
        identifier="m",
        name="M",
        description="d",
        variables=(x, unused),
        inputs=("x",),
        provenance="p",
        confidence=D("0.5"),
    )
    evaluation = execute(model, {"x": D("1")}, evaluated_at=NOW)
    assert "unused" not in dict(evaluation.resolved_values)


def test_execute_constraint_detail_names_the_constraint() -> None:
    model = make_simple_cost_model()
    evaluation = execute(
        model, {"quantity": D("10"), "unit_price": D("2.5")}, evaluated_at=NOW
    )
    assert "Non-negative cost" in evaluation.constraint_results[0].detail


def test_execute_with_no_constraints_returns_empty_constraint_results() -> None:
    x = make_variable(identifier="x", name="X")
    model = build_domain_model(
        identifier="m",
        name="M",
        description="d",
        variables=(x,),
        inputs=("x",),
        provenance="p",
        confidence=D("0.5"),
    )
    evaluation = execute(model, {"x": D("1")}, evaluated_at=NOW)
    assert evaluation.constraint_results == ()


def test_evaluation_id_is_stable_across_repeated_calls_with_identical_arguments() -> (
    None
):
    model = make_simple_cost_model()
    inputs = {"quantity": D("10"), "unit_price": D("2.5")}
    ids = {execute(model, inputs, evaluated_at=NOW).evaluation_id for _ in range(5)}
    assert len(ids) == 1


def test_multiple_constraints_are_all_checked() -> None:
    x = make_variable(identifier="x", name="X")

    def is_positive(values: Mapping[str, Decimal]) -> bool:
        return values["x"] > D("0")

    def is_small(values: Mapping[str, Decimal]) -> bool:
        return values["x"] < D("100")

    c1 = make_constraint(identifier="c1", variables=("x",), checker=is_positive)
    c2 = make_constraint(identifier="c2", variables=("x",), checker=is_small)
    model = build_domain_model(
        identifier="m",
        name="M",
        description="d",
        variables=(x,),
        constraints=(c1, c2),
        inputs=("x",),
        provenance="p",
        confidence=D("0.5"),
    )
    evaluation = execute(model, {"x": D("50")}, evaluated_at=NOW)
    assert len(evaluation.constraint_results) == 2
    assert all(r.satisfied for r in evaluation.constraint_results)
