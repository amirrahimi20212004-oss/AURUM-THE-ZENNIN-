"""Shared constructors for `domain_models` unit tests.

Every input this package consumes is caller-supplied -- variables,
equations, constraints, inputs -- so the whole test suite runs without
a database, mirroring `research_intelligence`/`validation_
intelligence`'s own "all tests remain pure" precedent.
"""

from collections.abc import Mapping
from datetime import UTC, datetime
from decimal import Decimal

from aurum_core.domain_models.constraints import Constraint, build_constraint
from aurum_core.domain_models.equations import Equation, build_equation
from aurum_core.domain_models.model import DomainModel, build_domain_model
from aurum_core.domain_models.protocols import ConstraintChecker, EquationEvaluator
from aurum_core.domain_models.variables import Variable, build_variable

D = Decimal
NOW = datetime(2026, 1, 1, tzinfo=UTC)

__all__ = [
    "NOW",
    "D",
    "always_false_checker",
    "always_true_checker",
    "make_constraint",
    "make_equation",
    "make_simple_cost_model",
    "make_variable",
    "product_evaluator",
    "sum_evaluator",
]


def sum_evaluator(names: tuple[str, str]) -> EquationEvaluator:
    def _evaluate(inputs: Mapping[str, Decimal]) -> Decimal:
        return inputs[names[0]] + inputs[names[1]]

    return _evaluate


def product_evaluator(names: tuple[str, str]) -> EquationEvaluator:
    def _evaluate(inputs: Mapping[str, Decimal]) -> Decimal:
        return inputs[names[0]] * inputs[names[1]]

    return _evaluate


def always_true_checker() -> ConstraintChecker:
    def _check(values: Mapping[str, Decimal]) -> bool:
        return True

    return _check


def always_false_checker() -> ConstraintChecker:
    def _check(values: Mapping[str, Decimal]) -> bool:
        return False

    return _check


def make_variable(
    *,
    identifier: str = "x",
    name: str = "X",
    units: str = "units",
    datatype: str = "continuous",
    description: str = "A test variable",
    lower_bound: Decimal | None = None,
    upper_bound: Decimal | None = None,
) -> Variable:
    return build_variable(
        identifier=identifier,
        name=name,
        units=units,
        datatype=datatype,
        description=description,
        lower_bound=lower_bound,
        upper_bound=upper_bound,
    )


def make_equation(
    *,
    identifier: str = "eq",
    name: str = "Equation",
    description: str = "A test equation",
    expression: str = "z = x + y",
    inputs: tuple[str, ...] = ("x", "y"),
    outputs: tuple[str, ...] = ("z",),
    evaluator: EquationEvaluator | None = None,
) -> Equation:
    resolved_evaluator = evaluator or sum_evaluator((inputs[0], inputs[1]))
    return build_equation(
        identifier=identifier,
        name=name,
        description=description,
        expression=expression,
        inputs=inputs,
        outputs=outputs,
        evaluator=resolved_evaluator,
    )


def make_constraint(
    *,
    identifier: str = "c",
    name: str = "Constraint",
    description: str = "A test constraint",
    kind: str = "physical_bound",
    expression: str = "z >= 0",
    variables: tuple[str, ...] = ("z",),
    checker: ConstraintChecker | None = None,
) -> Constraint:
    resolved_checker = checker or always_true_checker()
    return build_constraint(
        identifier=identifier,
        name=name,
        description=description,
        kind=kind,
        expression=expression,
        variables=variables,
        checker=resolved_checker,
    )


def make_simple_cost_model() -> DomainModel:
    """`quantity`/`unit_price` -> `cost = quantity * unit_price`, with a
    non-negative-cost constraint -- the one worked example used
    throughout this test suite."""
    quantity = make_variable(
        identifier="quantity",
        name="Quantity",
        units="units",
        description="Units sold",
        lower_bound=D("0"),
    )
    unit_price = make_variable(
        identifier="unit_price",
        name="Unit Price",
        units="USD",
        description="Price per unit",
        lower_bound=D("0"),
    )
    cost = make_variable(
        identifier="cost",
        name="Cost",
        units="USD",
        description="Total cost",
        lower_bound=D("0"),
    )
    cost_eq = make_equation(
        identifier="cost_equation",
        name="Cost Equation",
        description="cost = quantity * unit_price",
        expression="cost = quantity * unit_price",
        inputs=("quantity", "unit_price"),
        outputs=("cost",),
        evaluator=product_evaluator(("quantity", "unit_price")),
    )

    def non_negative_cost(values: Mapping[str, Decimal]) -> bool:
        return values["cost"] >= D("0")

    cost_constraint = make_constraint(
        identifier="non_negative_cost",
        name="Non-negative cost",
        description="Cost must not be negative",
        kind="physical_bound",
        expression="cost >= 0",
        variables=("cost",),
        checker=non_negative_cost,
    )
    return build_domain_model(
        identifier="simple_cost_model",
        name="Simple Cost Model",
        description="A minimal cost model",
        variables=(quantity, unit_price, cost),
        equations=(cost_eq,),
        assumptions=("Prices are constant over the period",),
        constraints=(cost_constraint,),
        inputs=("quantity", "unit_price"),
        outputs=("cost",),
        provenance="test fixture",
        confidence=D("0.9"),
    )
