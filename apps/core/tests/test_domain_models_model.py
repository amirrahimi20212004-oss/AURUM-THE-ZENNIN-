"""The DomainModel (`docs/77` §8, ADR-0061) -- composition and internal
consistency checking."""

import pytest

from aurum_core.domain_models.model import (
    DomainModel,
    InvalidDomainModelError,
    build_domain_model,
    validate_domain_model,
    variable_by_identifier,
)
from support.domain_models_fixtures import (
    D,
    make_constraint,
    make_equation,
    make_variable,
)

_X = make_variable(identifier="x", name="X")
_Y = make_variable(identifier="y", name="Y")
_Z = make_variable(identifier="z", name="Z")


def _minimal_model(**overrides: object) -> DomainModel:
    defaults: dict[str, object] = {
        "identifier": "m",
        "name": "M",
        "description": "d",
        "variables": (_X, _Y),
        "provenance": "p",
        "confidence": D("0.5"),
    }
    defaults.update(overrides)
    return build_domain_model(**defaults)  # type: ignore[arg-type]


# --- build_domain_model / identity ----------------------------------------------------


def test_build_domain_model_derives_domain_model_id() -> None:
    model = _minimal_model()
    assert model.domain_model_id.startswith("dmm-")


def test_build_domain_model_is_deterministic() -> None:
    first = _minimal_model()
    second = _minimal_model()
    assert first.domain_model_id == second.domain_model_id


def test_build_domain_model_sorts_variables() -> None:
    model = _minimal_model(variables=(_Y, _X))
    assert [v.identifier for v in model.variables] == ["x", "y"]


def test_build_domain_model_id_is_variable_order_independent() -> None:
    forward = _minimal_model(variables=(_X, _Y))
    backward = _minimal_model(variables=(_Y, _X))
    assert forward.domain_model_id == backward.domain_model_id


def test_build_domain_model_defaults_are_empty() -> None:
    model = _minimal_model()
    assert model.equations == ()
    assert model.assumptions == ()
    assert model.constraints == ()
    assert model.inputs == ()
    assert model.outputs == ()


# --- validate_domain_model --------------------------------------------------------------


def test_valid_model_passes_through_unchanged() -> None:
    model = _minimal_model()
    assert validate_domain_model(model) == model


def test_validate_rejects_empty_identifier() -> None:
    with pytest.raises(InvalidDomainModelError):
        _minimal_model(identifier="")


def test_validate_rejects_empty_name() -> None:
    with pytest.raises(InvalidDomainModelError):
        _minimal_model(name="")


def test_validate_rejects_empty_description() -> None:
    with pytest.raises(InvalidDomainModelError):
        _minimal_model(description="")


def test_validate_rejects_empty_provenance() -> None:
    with pytest.raises(InvalidDomainModelError):
        _minimal_model(provenance="")


def test_validate_rejects_no_variables() -> None:
    with pytest.raises(InvalidDomainModelError):
        _minimal_model(variables=())


def test_validate_rejects_confidence_below_zero() -> None:
    with pytest.raises(InvalidDomainModelError):
        _minimal_model(confidence=D("-0.1"))


def test_validate_rejects_confidence_above_one() -> None:
    with pytest.raises(InvalidDomainModelError):
        _minimal_model(confidence=D("1.1"))


def test_validate_accepts_confidence_at_zero() -> None:
    model = _minimal_model(confidence=D("0"))
    assert model.confidence == D("0")


def test_validate_accepts_confidence_at_one() -> None:
    model = _minimal_model(confidence=D("1"))
    assert model.confidence == D("1")


def test_validate_rejects_duplicate_variable_identifiers() -> None:
    duplicate = make_variable(identifier="x", name="Duplicate X")
    with pytest.raises(InvalidDomainModelError):
        _minimal_model(variables=(_X, duplicate))


def test_validate_rejects_duplicate_equation_identifiers() -> None:
    eq1 = make_equation(identifier="eq", inputs=("x", "y"), outputs=("z",))
    eq2 = make_equation(identifier="eq", inputs=("x", "y"), outputs=("z",))
    with pytest.raises(InvalidDomainModelError):
        _minimal_model(variables=(_X, _Y, _Z), equations=(eq1, eq2))


def test_validate_rejects_duplicate_constraint_identifiers() -> None:
    c1 = make_constraint(identifier="c", variables=("x",))
    c2 = make_constraint(identifier="c", variables=("y",))
    with pytest.raises(InvalidDomainModelError):
        _minimal_model(constraints=(c1, c2))


def test_validate_rejects_equation_referencing_undeclared_input_variable() -> None:
    equation = make_equation(
        identifier="eq", inputs=("x", "undeclared"), outputs=("z",)
    )
    with pytest.raises(InvalidDomainModelError):
        _minimal_model(variables=(_X, _Z), equations=(equation,))


def test_validate_rejects_equation_referencing_undeclared_output_variable() -> None:
    equation = make_equation(
        identifier="eq", inputs=("x", "y"), outputs=("undeclared",)
    )
    with pytest.raises(InvalidDomainModelError):
        _minimal_model(variables=(_X, _Y), equations=(equation,))


def test_validate_rejects_constraint_referencing_undeclared_variable() -> None:
    constraint = make_constraint(identifier="c", variables=("undeclared",))
    with pytest.raises(InvalidDomainModelError):
        _minimal_model(constraints=(constraint,))


def test_validate_rejects_two_equations_producing_the_same_variable() -> None:
    eq1 = make_equation(identifier="eq1", inputs=("x", "y"), outputs=("z",))
    eq2 = make_equation(identifier="eq2", inputs=("y", "x"), outputs=("z",))
    with pytest.raises(InvalidDomainModelError):
        _minimal_model(variables=(_X, _Y, _Z), equations=(eq1, eq2))


def test_validate_rejects_inputs_referencing_undeclared_variable() -> None:
    with pytest.raises(InvalidDomainModelError):
        _minimal_model(inputs=("undeclared",))


def test_validate_rejects_outputs_referencing_undeclared_variable() -> None:
    with pytest.raises(InvalidDomainModelError):
        _minimal_model(outputs=("undeclared",))


def test_validate_rejects_inputs_and_outputs_overlap() -> None:
    with pytest.raises(InvalidDomainModelError):
        _minimal_model(inputs=("x",), outputs=("x",))


def test_validate_accepts_a_model_with_disjoint_inputs_and_outputs() -> None:
    equation = make_equation(identifier="eq", inputs=("x", "y"), outputs=("z",))
    model = _minimal_model(
        variables=(_X, _Y, _Z),
        equations=(equation,),
        inputs=("x", "y"),
        outputs=("z",),
    )
    assert model.inputs == ("x", "y")
    assert model.outputs == ("z",)


def test_validate_accepts_a_constraint_referencing_a_declared_variable() -> None:
    constraint = make_constraint(identifier="c", variables=("x",))
    model = _minimal_model(constraints=(constraint,))
    assert model.constraints == (constraint,)


# --- variable_by_identifier ----------------------------------------------------------


def test_variable_by_identifier_finds_a_declared_variable() -> None:
    model = _minimal_model()
    found = variable_by_identifier(model, identifier="x")
    assert found.identifier == "x"


def test_variable_by_identifier_raises_key_error_for_unknown() -> None:
    model = _minimal_model()
    with pytest.raises(KeyError):
        variable_by_identifier(model, identifier="nonexistent")


# --- ordering ----------------------------------------------------------------------------


def test_build_domain_model_sorts_equations() -> None:
    eq_b = make_equation(identifier="eq_b", inputs=("x", "y"), outputs=("z",))
    eq_a = make_equation(identifier="eq_a", inputs=("x", "y"), outputs=("w",))
    model = _minimal_model(
        variables=(_X, _Y, _Z, make_variable(identifier="w", name="W")),
        equations=(eq_b, eq_a),
    )
    assert [e.identifier for e in model.equations] == ["eq_a", "eq_b"]


def test_build_domain_model_sorts_constraints() -> None:
    c_b = make_constraint(identifier="c_b", variables=("x",))
    c_a = make_constraint(identifier="c_a", variables=("y",))
    model = _minimal_model(constraints=(c_b, c_a))
    assert [c.identifier for c in model.constraints] == ["c_a", "c_b"]


def test_build_domain_model_preserves_assumptions_order() -> None:
    """Assumptions are prose, not a set with a canonical order --
    `build_domain_model` does not sort them."""
    model = _minimal_model(assumptions=("second one", "first one"))
    assert model.assumptions == ("second one", "first one")


def test_a_model_can_declare_zero_constraints() -> None:
    model = _minimal_model(constraints=())
    assert model.constraints == ()


def test_a_model_can_declare_zero_equations() -> None:
    model = _minimal_model(equations=())
    assert model.equations == ()


def test_a_model_with_only_inputs_and_no_outputs_is_valid() -> None:
    model = _minimal_model(inputs=("x", "y"), outputs=())
    assert model.inputs == ("x", "y")
    assert model.outputs == ()


def test_a_model_can_declare_no_inputs_and_no_outputs() -> None:
    model = _minimal_model(inputs=(), outputs=())
    assert model.inputs == ()
    assert model.outputs == ()


def test_validate_rejects_a_model_where_two_equations_chain_correctly() -> None:
    """A sanity counter-test: a genuinely valid multi-equation chain
    must NOT raise, distinguishing this from the "same output twice"
    rejection test above."""
    eq1 = make_equation(identifier="eq1", inputs=("x", "y"), outputs=("z",))
    eq2 = make_equation(
        identifier="eq2",
        inputs=("z",),
        outputs=("w",),
        evaluator=lambda i: i["z"] * D("2"),
    )
    model = _minimal_model(
        variables=(_X, _Y, _Z, make_variable(identifier="w", name="W")),
        equations=(eq1, eq2),
    )
    assert len(model.equations) == 2


def test_validate_rejects_confidence_far_below_zero() -> None:
    with pytest.raises(InvalidDomainModelError):
        _minimal_model(confidence=D("-100"))


def test_validate_rejects_confidence_far_above_one() -> None:
    with pytest.raises(InvalidDomainModelError):
        _minimal_model(confidence=D("100"))


def test_a_model_can_declare_many_assumptions() -> None:
    model = _minimal_model(
        assumptions=("assumption one", "assumption two", "assumption three")
    )
    assert len(model.assumptions) == 3


def test_variable_by_identifier_returns_the_full_variable_object() -> None:
    model = _minimal_model()
    found = variable_by_identifier(model, identifier="y")
    assert found == _Y


def test_domain_model_id_differs_for_models_with_different_names() -> None:
    first = _minimal_model(identifier="m", name="First Name")
    second = _minimal_model(identifier="m", name="Second Name")
    assert first.domain_model_id != second.domain_model_id


def test_domain_model_id_differs_for_models_with_different_variable_sets() -> None:
    first = _minimal_model(variables=(_X,))
    second = _minimal_model(variables=(_X, _Y))
    assert first.domain_model_id != second.domain_model_id


def test_models_sort_by_identifier() -> None:
    a = _minimal_model(identifier="a", name="A")
    b = _minimal_model(identifier="b", name="B")
    assert sorted([b, a]) == [a, b]
