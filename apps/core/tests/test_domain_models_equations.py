"""The Equation (`docs/77` §6, ADR-0061) -- a deterministic
relationship between variables."""

from collections.abc import Mapping
from decimal import Decimal
from typing import Any

import pytest

from aurum_core.domain_models.equations import (
    Equation,
    InvalidEquationError,
    build_equation,
    validate_equation,
)
from aurum_core.domain_models.protocols import EquationEvaluator
from support.domain_models_fixtures import sum_evaluator

D = Decimal


def _evaluator() -> EquationEvaluator:
    return sum_evaluator(("x", "y"))


# --- build_equation ----------------------------------------------------------------


def test_build_equation_derives_equation_id() -> None:
    equation = build_equation(
        identifier="eq",
        name="Eq",
        description="d",
        expression="z = x + y",
        inputs=("x", "y"),
        outputs=("z",),
        evaluator=_evaluator(),
    )
    assert equation.equation_id.startswith("dmq-")


def test_build_equation_is_deterministic() -> None:
    args: dict[str, Any] = {
        "identifier": "eq",
        "name": "Eq",
        "description": "d",
        "expression": "z = x + y",
        "inputs": ("x", "y"),
        "outputs": ("z",),
        "evaluator": _evaluator(),
    }
    first = build_equation(**args)
    second = build_equation(**args)
    assert first.equation_id == second.equation_id


def test_build_equation_sorts_inputs() -> None:
    equation = build_equation(
        identifier="eq",
        name="Eq",
        description="d",
        expression="z = x + y",
        inputs=("y", "x"),
        outputs=("z",),
        evaluator=_evaluator(),
    )
    assert equation.inputs == ("x", "y")


def test_build_equation_id_is_input_order_independent() -> None:
    forward = build_equation(
        identifier="eq",
        name="Eq",
        description="d",
        expression="z = x + y",
        inputs=("x", "y"),
        outputs=("z",),
        evaluator=_evaluator(),
    )
    backward = build_equation(
        identifier="eq",
        name="Eq",
        description="d",
        expression="z = x + y",
        inputs=("y", "x"),
        outputs=("z",),
        evaluator=_evaluator(),
    )
    assert forward.equation_id == backward.equation_id


# --- validate_equation ---------------------------------------------------------------


def test_valid_equation_passes_through_unchanged() -> None:
    equation = build_equation(
        identifier="eq",
        name="Eq",
        description="d",
        expression="z = x + y",
        inputs=("x", "y"),
        outputs=("z",),
        evaluator=_evaluator(),
    )
    assert validate_equation(equation) == equation


def test_validate_rejects_empty_identifier() -> None:
    equation = Equation(
        identifier="",
        name="Eq",
        description="d",
        expression="z = x + y",
        inputs=("x", "y"),
        outputs=("z",),
        evaluator=_evaluator(),
    )
    with pytest.raises(InvalidEquationError):
        validate_equation(equation)


def test_validate_rejects_empty_name() -> None:
    equation = Equation(
        identifier="eq",
        name="",
        description="d",
        expression="z = x + y",
        inputs=("x", "y"),
        outputs=("z",),
        evaluator=_evaluator(),
    )
    with pytest.raises(InvalidEquationError):
        validate_equation(equation)


def test_validate_rejects_empty_expression() -> None:
    equation = Equation(
        identifier="eq",
        name="Eq",
        description="d",
        expression="",
        inputs=("x", "y"),
        outputs=("z",),
        evaluator=_evaluator(),
    )
    with pytest.raises(InvalidEquationError):
        validate_equation(equation)


def test_validate_rejects_empty_inputs() -> None:
    equation = Equation(
        identifier="eq",
        name="Eq",
        description="d",
        expression="z = 1",
        inputs=(),
        outputs=("z",),
        evaluator=_evaluator(),
    )
    with pytest.raises(InvalidEquationError):
        validate_equation(equation)


def test_validate_rejects_empty_outputs() -> None:
    equation = Equation(
        identifier="eq",
        name="Eq",
        description="d",
        expression="z = x + y",
        inputs=("x", "y"),
        outputs=(),
        evaluator=_evaluator(),
    )
    with pytest.raises(InvalidEquationError):
        validate_equation(equation)


def test_validate_rejects_more_than_one_output() -> None:
    """`EquationEvaluator` returns a single `Decimal` -- exactly one
    output is required (module docstring)."""
    equation = Equation(
        identifier="eq",
        name="Eq",
        description="d",
        expression="z, w = x, y",
        inputs=("x", "y"),
        outputs=("z", "w"),
        evaluator=_evaluator(),
    )
    with pytest.raises(InvalidEquationError):
        validate_equation(equation)


def test_validate_rejects_duplicate_inputs() -> None:
    equation = Equation(
        identifier="eq",
        name="Eq",
        description="d",
        expression="z = x + x",
        inputs=("x", "x"),
        outputs=("z",),
        evaluator=_evaluator(),
    )
    with pytest.raises(InvalidEquationError):
        validate_equation(equation)


def test_validate_rejects_input_output_overlap() -> None:
    equation = Equation(
        identifier="eq",
        name="Eq",
        description="d",
        expression="x = x + y",
        inputs=("x", "y"),
        outputs=("x",),
        evaluator=_evaluator(),
    )
    with pytest.raises(InvalidEquationError):
        validate_equation(equation)


# --- equality/ordering excludes evaluator ---------------------------------------------


def test_equations_with_different_evaluators_but_same_declared_shape_are_equal() -> (
    None
):
    """`equation_id` hashes the declared shape only (identifiers.py
    docstring) -- two `Equation`s built with different Python functions
    but identical declared fields compare equal."""
    args: dict[str, Any] = {
        "identifier": "eq",
        "name": "Eq",
        "description": "d",
        "expression": "z = x + y",
        "inputs": ("x", "y"),
        "outputs": ("z",),
    }
    first = build_equation(**args, evaluator=sum_evaluator(("x", "y")))
    second = build_equation(**args, evaluator=sum_evaluator(("x", "y")))
    assert first == second


def test_sorting_equations_with_identical_declared_shape_never_raises() -> None:
    """The specific bug this design avoided: comparing `evaluator` via
    `<` would raise `TypeError` since plain functions are not
    orderable -- proven here by actually sorting a tie without error."""
    args: dict[str, Any] = {
        "identifier": "eq",
        "name": "Eq",
        "description": "d",
        "expression": "z = x + y",
        "inputs": ("x", "y"),
        "outputs": ("z",),
    }
    first = build_equation(**args, evaluator=sum_evaluator(("x", "y")))
    second = build_equation(**args, evaluator=sum_evaluator(("x", "y")))
    result = sorted([second, first])
    assert len(result) == 2


def test_equations_sort_by_identifier() -> None:
    a = build_equation(
        identifier="a",
        name="A",
        description="d",
        expression="z = x + y",
        inputs=("x", "y"),
        outputs=("z",),
        evaluator=_evaluator(),
    )
    b = build_equation(
        identifier="b",
        name="B",
        description="d",
        expression="z = x + y",
        inputs=("x", "y"),
        outputs=("z",),
        evaluator=_evaluator(),
    )
    assert sorted([b, a]) == [a, b]


def test_build_equation_accepts_more_than_two_inputs() -> None:
    def evaluator(inputs: Mapping[str, Decimal]) -> Decimal:
        return inputs["a"] + inputs["b"] + inputs["c"]

    equation = build_equation(
        identifier="eq",
        name="Eq",
        description="d",
        expression="z = a + b + c",
        inputs=("c", "a", "b"),
        outputs=("z",),
        evaluator=evaluator,
    )
    assert equation.inputs == ("a", "b", "c")
    assert equation.evaluator({"a": D("1"), "b": D("2"), "c": D("3")}) == D("6")


def test_equation_expression_is_carried_verbatim_for_explanation() -> None:
    equation = build_equation(
        identifier="eq",
        name="Eq",
        description="d",
        expression="cost = quantity * unit_price",
        inputs=("x", "y"),
        outputs=("z",),
        evaluator=_evaluator(),
    )
    assert equation.expression == "cost = quantity * unit_price"


def test_equation_id_differs_when_expression_differs() -> None:
    first = build_equation(
        identifier="eq",
        name="Eq",
        description="d",
        expression="z = x + y",
        inputs=("x", "y"),
        outputs=("z",),
        evaluator=_evaluator(),
    )
    second = build_equation(
        identifier="eq",
        name="Eq",
        description="d",
        expression="z = x - y",
        inputs=("x", "y"),
        outputs=("z",),
        evaluator=_evaluator(),
    )
    assert first.equation_id != second.equation_id


def test_equation_id_differs_when_identifier_differs() -> None:
    first = build_equation(
        identifier="eq1",
        name="Eq",
        description="d",
        expression="z = x + y",
        inputs=("x", "y"),
        outputs=("z",),
        evaluator=_evaluator(),
    )
    second = build_equation(
        identifier="eq2",
        name="Eq",
        description="d",
        expression="z = x + y",
        inputs=("x", "y"),
        outputs=("z",),
        evaluator=_evaluator(),
    )
    assert first.equation_id != second.equation_id


def test_equation_name_and_description_do_not_affect_equation_id() -> None:
    first = build_equation(
        identifier="eq",
        name="First Name",
        description="first desc",
        expression="z = x + y",
        inputs=("x", "y"),
        outputs=("z",),
        evaluator=_evaluator(),
    )
    second = build_equation(
        identifier="eq",
        name="Second Name",
        description="second desc",
        expression="z = x + y",
        inputs=("x", "y"),
        outputs=("z",),
        evaluator=_evaluator(),
    )
    assert first.equation_id == second.equation_id


def test_evaluator_actually_computes() -> None:
    equation = build_equation(
        identifier="eq",
        name="Eq",
        description="d",
        expression="z = x + y",
        inputs=("x", "y"),
        outputs=("z",),
        evaluator=sum_evaluator(("x", "y")),
    )
    assert equation.evaluator({"x": D("2"), "y": D("3")}) == D("5")
