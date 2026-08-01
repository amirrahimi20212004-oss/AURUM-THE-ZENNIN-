"""The Constraint (`docs/77` §7, ADR-0061) -- a physical, mathematical
or logical limit."""

from decimal import Decimal
from typing import Any

import pytest

from aurum_core.domain_models.constraints import (
    KNOWN_CONSTRAINT_KINDS,
    Constraint,
    InvalidConstraintError,
    build_constraint,
    validate_constraint,
)
from support.domain_models_fixtures import always_false_checker, always_true_checker

D = Decimal


def test_known_constraint_kinds_names_four_common_kinds() -> None:
    assert set(KNOWN_CONSTRAINT_KINDS) == {
        "accounting_identity",
        "capacity_limit",
        "conservation",
        "physical_bound",
    }


def test_kind_is_an_open_string() -> None:
    constraint = build_constraint(
        identifier="c",
        name="C",
        description="d",
        kind="a_future_kind_not_yet_named",
        expression="x >= 0",
        variables=("x",),
        checker=always_true_checker(),
    )
    assert constraint.kind == "a_future_kind_not_yet_named"


# --- build_constraint ----------------------------------------------------------------


def test_build_constraint_derives_constraint_id() -> None:
    constraint = build_constraint(
        identifier="c",
        name="C",
        description="d",
        kind="physical_bound",
        expression="x >= 0",
        variables=("x",),
        checker=always_true_checker(),
    )
    assert constraint.constraint_id.startswith("dmc-")


def test_build_constraint_is_deterministic() -> None:
    args: dict[str, Any] = {
        "identifier": "c",
        "name": "C",
        "description": "d",
        "kind": "physical_bound",
        "expression": "x >= 0",
        "variables": ("x",),
        "checker": always_true_checker(),
    }
    first = build_constraint(**args)
    second = build_constraint(**args)
    assert first.constraint_id == second.constraint_id


def test_build_constraint_sorts_variables() -> None:
    constraint = build_constraint(
        identifier="c",
        name="C",
        description="d",
        kind="conservation",
        expression="x + y == total",
        variables=("y", "x"),
        checker=always_true_checker(),
    )
    assert constraint.variables == ("x", "y")


# --- validate_constraint ---------------------------------------------------------------


def test_valid_constraint_passes_through_unchanged() -> None:
    constraint = build_constraint(
        identifier="c",
        name="C",
        description="d",
        kind="physical_bound",
        expression="x >= 0",
        variables=("x",),
        checker=always_true_checker(),
    )
    assert validate_constraint(constraint) == constraint


def test_validate_rejects_empty_identifier() -> None:
    constraint = Constraint(
        identifier="",
        name="C",
        description="d",
        kind="physical_bound",
        expression="x >= 0",
        variables=("x",),
        checker=always_true_checker(),
    )
    with pytest.raises(InvalidConstraintError):
        validate_constraint(constraint)


def test_validate_rejects_empty_name() -> None:
    constraint = Constraint(
        identifier="c",
        name="",
        description="d",
        kind="physical_bound",
        expression="x >= 0",
        variables=("x",),
        checker=always_true_checker(),
    )
    with pytest.raises(InvalidConstraintError):
        validate_constraint(constraint)


def test_validate_rejects_empty_kind() -> None:
    constraint = Constraint(
        identifier="c",
        name="C",
        description="d",
        kind="",
        expression="x >= 0",
        variables=("x",),
        checker=always_true_checker(),
    )
    with pytest.raises(InvalidConstraintError):
        validate_constraint(constraint)


def test_validate_rejects_empty_expression() -> None:
    constraint = Constraint(
        identifier="c",
        name="C",
        description="d",
        kind="physical_bound",
        expression="",
        variables=("x",),
        checker=always_true_checker(),
    )
    with pytest.raises(InvalidConstraintError):
        validate_constraint(constraint)


def test_validate_rejects_empty_variables() -> None:
    constraint = Constraint(
        identifier="c",
        name="C",
        description="d",
        kind="physical_bound",
        expression="1 >= 0",
        variables=(),
        checker=always_true_checker(),
    )
    with pytest.raises(InvalidConstraintError):
        validate_constraint(constraint)


def test_validate_rejects_duplicate_variables() -> None:
    constraint = Constraint(
        identifier="c",
        name="C",
        description="d",
        kind="physical_bound",
        expression="x >= x",
        variables=("x", "x"),
        checker=always_true_checker(),
    )
    with pytest.raises(InvalidConstraintError):
        validate_constraint(constraint)


# --- checker behaviour and equality excludes checker -----------------------------------


def test_checker_actually_evaluates() -> None:
    passing = build_constraint(
        identifier="c",
        name="C",
        description="d",
        kind="physical_bound",
        expression="x >= 0",
        variables=("x",),
        checker=always_true_checker(),
    )
    failing = build_constraint(
        identifier="c2",
        name="C2",
        description="d",
        kind="physical_bound",
        expression="x < 0",
        variables=("x",),
        checker=always_false_checker(),
    )
    assert passing.checker({"x": D("1")}) is True
    assert failing.checker({"x": D("1")}) is False


def test_constraints_with_different_checkers_but_same_declared_shape_are_equal() -> (
    None
):
    args: dict[str, Any] = {
        "identifier": "c",
        "name": "C",
        "description": "d",
        "kind": "physical_bound",
        "expression": "x >= 0",
        "variables": ("x",),
    }
    first = build_constraint(**args, checker=always_true_checker())
    second = build_constraint(**args, checker=always_true_checker())
    assert first == second


def test_sorting_constraints_with_identical_declared_shape_never_raises() -> None:
    args: dict[str, Any] = {
        "identifier": "c",
        "name": "C",
        "description": "d",
        "kind": "physical_bound",
        "expression": "x >= 0",
        "variables": ("x",),
    }
    first = build_constraint(**args, checker=always_true_checker())
    second = build_constraint(**args, checker=always_true_checker())
    result = sorted([second, first])
    assert len(result) == 2


def test_build_constraint_accepts_multiple_variables() -> None:
    constraint = build_constraint(
        identifier="c",
        name="C",
        description="d",
        kind="conservation",
        expression="a + b == total",
        variables=("total", "a", "b"),
        checker=always_true_checker(),
    )
    assert constraint.variables == ("a", "b", "total")


def test_known_constraint_kind_values_are_all_usable() -> None:
    for kind in KNOWN_CONSTRAINT_KINDS:
        constraint = build_constraint(
            identifier=f"c_{kind}",
            name="C",
            description="d",
            kind=kind,
            expression="x >= 0",
            variables=("x",),
            checker=always_true_checker(),
        )
        assert constraint.kind == kind


def test_constraint_id_is_variable_order_independent() -> None:
    """`variables` is sorted before the id is derived (module
    docstring's `build_constraint`), so the same variable set in a
    different declared order derives the same id."""
    forward = build_constraint(
        identifier="c",
        name="C",
        description="d",
        kind="conservation",
        expression="a + b == total",
        variables=("a", "b"),
        checker=always_true_checker(),
    )
    backward = build_constraint(
        identifier="c",
        name="C",
        description="d",
        kind="conservation",
        expression="a + b == total",
        variables=("b", "a"),
        checker=always_true_checker(),
    )
    assert forward.constraint_id == backward.constraint_id


def test_constraint_id_differs_when_expression_differs() -> None:
    first = build_constraint(
        identifier="c",
        name="C",
        description="d",
        kind="physical_bound",
        expression="x >= 0",
        variables=("x",),
        checker=always_true_checker(),
    )
    second = build_constraint(
        identifier="c",
        name="C",
        description="d",
        kind="physical_bound",
        expression="x >= 1",
        variables=("x",),
        checker=always_true_checker(),
    )
    assert first.constraint_id != second.constraint_id


def test_constraint_id_differs_when_kind_differs() -> None:
    first = build_constraint(
        identifier="c",
        name="C",
        description="d",
        kind="physical_bound",
        expression="x >= 0",
        variables=("x",),
        checker=always_true_checker(),
    )
    second = build_constraint(
        identifier="c",
        name="C",
        description="d",
        kind="conservation",
        expression="x >= 0",
        variables=("x",),
        checker=always_true_checker(),
    )
    assert first.constraint_id != second.constraint_id


def test_constraints_sort_by_identifier() -> None:
    a = build_constraint(
        identifier="a",
        name="A",
        description="d",
        kind="physical_bound",
        expression="x >= 0",
        variables=("x",),
        checker=always_true_checker(),
    )
    b = build_constraint(
        identifier="b",
        name="B",
        description="d",
        kind="physical_bound",
        expression="x >= 0",
        variables=("x",),
        checker=always_true_checker(),
    )
    assert sorted([b, a]) == [a, b]
