"""The Variable (`docs/77` §5, ADR-0061) -- a measurable quantity."""

from decimal import Decimal
from typing import Any

import pytest

from aurum_core.domain_models.variables import (
    KNOWN_DATATYPES,
    InvalidVariableError,
    Variable,
    build_variable,
    is_within_bounds,
    validate_variable,
)

D = Decimal


def test_known_datatypes_names_four_common_kinds() -> None:
    assert set(KNOWN_DATATYPES) == {"continuous", "discrete", "boolean", "categorical"}


def test_datatype_is_an_open_string() -> None:
    """`Variable.datatype` accepts any non-empty string -- a value
    outside `KNOWN_DATATYPES` is not rejected."""
    variable = build_variable(
        identifier="x",
        name="X",
        units="u",
        datatype="a_future_datatype_not_yet_named",
        description="d",
    )
    assert variable.datatype == "a_future_datatype_not_yet_named"


# --- build_variable / identity --------------------------------------------------------


def test_build_variable_derives_variable_id() -> None:
    variable = build_variable(
        identifier="x", name="X", units="u", datatype="continuous", description="d"
    )
    assert variable.variable_id.startswith("dmv-")


def test_build_variable_is_deterministic() -> None:
    args: dict[str, Any] = {
        "identifier": "x",
        "name": "X",
        "units": "u",
        "datatype": "continuous",
        "description": "d",
    }
    first = build_variable(**args)
    second = build_variable(**args)
    assert first.variable_id == second.variable_id
    assert first == second


def test_build_variable_defaults_to_unbounded() -> None:
    variable = build_variable(
        identifier="x", name="X", units="u", datatype="continuous", description="d"
    )
    assert variable.lower_bound is None
    assert variable.upper_bound is None


def test_build_variable_accepts_bounds() -> None:
    variable = build_variable(
        identifier="x",
        name="X",
        units="u",
        datatype="continuous",
        description="d",
        lower_bound=D("0"),
        upper_bound=D("100"),
    )
    assert variable.lower_bound == D("0")
    assert variable.upper_bound == D("100")


# --- validate_variable -----------------------------------------------------------------


def test_valid_variable_passes_through_unchanged() -> None:
    variable = build_variable(
        identifier="x", name="X", units="u", datatype="continuous", description="d"
    )
    assert validate_variable(variable) == variable


def test_validate_rejects_empty_identifier() -> None:
    variable = Variable(
        identifier="", name="X", units="u", datatype="continuous", description="d"
    )
    with pytest.raises(InvalidVariableError):
        validate_variable(variable)


def test_validate_rejects_empty_name() -> None:
    variable = Variable(
        identifier="x", name="", units="u", datatype="continuous", description="d"
    )
    with pytest.raises(InvalidVariableError):
        validate_variable(variable)


def test_validate_rejects_empty_datatype() -> None:
    variable = Variable(
        identifier="x", name="X", units="u", datatype="", description="d"
    )
    with pytest.raises(InvalidVariableError):
        validate_variable(variable)


def test_validate_rejects_empty_description() -> None:
    variable = Variable(
        identifier="x", name="X", units="u", datatype="continuous", description=""
    )
    with pytest.raises(InvalidVariableError):
        validate_variable(variable)


def test_validate_allows_empty_units() -> None:
    """A dimensionless quantity (a ratio, a probability) legitimately
    has no units -- an empty string is not an error."""
    variable = build_variable(
        identifier="x", name="X", units="", datatype="continuous", description="d"
    )
    assert validate_variable(variable) == variable


def test_validate_rejects_non_finite_lower_bound() -> None:
    variable = Variable(
        identifier="x",
        name="X",
        units="u",
        datatype="continuous",
        description="d",
        lower_bound=Decimal("NaN"),
    )
    with pytest.raises(InvalidVariableError):
        validate_variable(variable)


def test_validate_rejects_non_finite_upper_bound() -> None:
    variable = Variable(
        identifier="x",
        name="X",
        units="u",
        datatype="continuous",
        description="d",
        upper_bound=Decimal("Infinity"),
    )
    with pytest.raises(InvalidVariableError):
        validate_variable(variable)


def test_validate_rejects_inverted_bounds() -> None:
    variable = Variable(
        identifier="x",
        name="X",
        units="u",
        datatype="continuous",
        description="d",
        lower_bound=D("10"),
        upper_bound=D("5"),
    )
    with pytest.raises(InvalidVariableError):
        validate_variable(variable)


def test_validate_allows_equal_lower_and_upper_bound() -> None:
    """A fixed constant is a legitimate, if degenerate, variable."""
    variable = build_variable(
        identifier="x",
        name="X",
        units="u",
        datatype="continuous",
        description="d",
        lower_bound=D("5"),
        upper_bound=D("5"),
    )
    assert validate_variable(variable) == variable


# --- is_within_bounds -------------------------------------------------------------------


def test_is_within_bounds_true_when_unbounded() -> None:
    variable = build_variable(
        identifier="x", name="X", units="u", datatype="continuous", description="d"
    )
    assert is_within_bounds(variable, D("-999999")) is True
    assert is_within_bounds(variable, D("999999")) is True


def test_is_within_bounds_respects_lower_bound() -> None:
    variable = build_variable(
        identifier="x",
        name="X",
        units="u",
        datatype="continuous",
        description="d",
        lower_bound=D("0"),
    )
    assert is_within_bounds(variable, D("-1")) is False
    assert is_within_bounds(variable, D("0")) is True
    assert is_within_bounds(variable, D("1")) is True


def test_is_within_bounds_respects_upper_bound() -> None:
    variable = build_variable(
        identifier="x",
        name="X",
        units="u",
        datatype="continuous",
        description="d",
        upper_bound=D("100"),
    )
    assert is_within_bounds(variable, D("101")) is False
    assert is_within_bounds(variable, D("100")) is True
    assert is_within_bounds(variable, D("99")) is True


def test_is_within_bounds_respects_both() -> None:
    variable = build_variable(
        identifier="x",
        name="X",
        units="u",
        datatype="continuous",
        description="d",
        lower_bound=D("0"),
        upper_bound=D("10"),
    )
    assert is_within_bounds(variable, D("5")) is True
    assert is_within_bounds(variable, D("-1")) is False
    assert is_within_bounds(variable, D("11")) is False


# --- ordering ----------------------------------------------------------------------------


@pytest.mark.parametrize("datatype", KNOWN_DATATYPES)
def test_every_known_datatype_is_usable(datatype: str) -> None:
    variable = build_variable(
        identifier="x", name="X", units="u", datatype=datatype, description="d"
    )
    assert variable.datatype == datatype


def test_build_variable_is_deterministic_regardless_of_name_or_description() -> None:
    """`variable_id` hashes `(identifier, units, datatype)` only
    (`identifiers.derive_variable_id` docstring) -- two variables
    differing only in `name`/`description` share an id."""
    first = build_variable(
        identifier="x",
        name="First Name",
        units="u",
        datatype="continuous",
        description="d1",
    )
    second = build_variable(
        identifier="x",
        name="Second Name",
        units="u",
        datatype="continuous",
        description="d2",
    )
    assert first.variable_id == second.variable_id


def test_build_variable_id_changes_with_identifier() -> None:
    first = build_variable(
        identifier="x", name="X", units="u", datatype="continuous", description="d"
    )
    second = build_variable(
        identifier="y", name="X", units="u", datatype="continuous", description="d"
    )
    assert first.variable_id != second.variable_id


def test_build_variable_id_changes_with_units() -> None:
    first = build_variable(
        identifier="x", name="X", units="usd", datatype="continuous", description="d"
    )
    second = build_variable(
        identifier="x", name="X", units="eur", datatype="continuous", description="d"
    )
    assert first.variable_id != second.variable_id


def test_build_variable_id_changes_with_datatype() -> None:
    first = build_variable(
        identifier="x", name="X", units="u", datatype="continuous", description="d"
    )
    second = build_variable(
        identifier="x", name="X", units="u", datatype="discrete", description="d"
    )
    assert first.variable_id != second.variable_id


def test_variables_sort_by_identifier_then_units_then_datatype() -> None:
    a = build_variable(
        identifier="a", name="A", units="u", datatype="continuous", description="d"
    )
    b = build_variable(
        identifier="b", name="B", units="u", datatype="continuous", description="d"
    )
    assert sorted([b, a]) == [a, b]
