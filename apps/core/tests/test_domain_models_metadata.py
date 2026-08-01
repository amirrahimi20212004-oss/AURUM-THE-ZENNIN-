"""Domain model metadata inspection (`docs/77` §9, ADR-0061) -- a
lightweight registry-browsing projection."""

from decimal import Decimal

from aurum_core.domain_models.metadata import (
    DomainModelMetadata,
    summarise_domain_model,
)
from aurum_core.domain_models.model import build_domain_model
from support.domain_models_fixtures import D, make_simple_cost_model, make_variable


def test_summarise_copies_identity_fields() -> None:
    model = make_simple_cost_model()
    metadata = summarise_domain_model(model)
    assert metadata.identifier == model.identifier
    assert metadata.name == model.name
    assert metadata.description == model.description
    assert metadata.domain_model_id == model.domain_model_id
    assert metadata.provenance == model.provenance


def test_summarise_counts_variables() -> None:
    model = make_simple_cost_model()
    metadata = summarise_domain_model(model)
    assert metadata.variable_count == len(model.variables) == 3


def test_summarise_counts_equations() -> None:
    model = make_simple_cost_model()
    metadata = summarise_domain_model(model)
    assert metadata.equation_count == len(model.equations) == 1


def test_summarise_counts_constraints() -> None:
    model = make_simple_cost_model()
    metadata = summarise_domain_model(model)
    assert metadata.constraint_count == len(model.constraints) == 1


def test_summarise_renders_confidence_as_a_string() -> None:
    model = make_simple_cost_model()
    metadata = summarise_domain_model(model)
    assert metadata.confidence == str(model.confidence)
    assert isinstance(metadata.confidence, str)


def test_summarise_is_deterministic() -> None:
    model = make_simple_cost_model()
    first = summarise_domain_model(model)
    second = summarise_domain_model(model)
    assert first == second


def test_metadata_sorts_by_identifier_then_name_then_domain_model_id() -> None:
    a = DomainModelMetadata(
        identifier="a",
        name="A",
        description="d",
        domain_model_id="dmm-1",
        variable_count=1,
        equation_count=0,
        constraint_count=0,
        provenance="p",
        confidence=str(D("0.5")),
    )
    b = DomainModelMetadata(
        identifier="b",
        name="B",
        description="d",
        domain_model_id="dmm-2",
        variable_count=1,
        equation_count=0,
        constraint_count=0,
        provenance="p",
        confidence=str(D("0.5")),
    )
    assert sorted([b, a]) == [a, b]


def test_summarise_of_a_model_with_no_equations_or_constraints() -> None:
    x = make_variable(identifier="x", name="X")
    model = build_domain_model(
        identifier="m",
        name="M",
        description="d",
        variables=(x,),
        provenance="p",
        confidence=D("0.5"),
    )
    metadata = summarise_domain_model(model)
    assert metadata.equation_count == 0
    assert metadata.constraint_count == 0
    assert metadata.variable_count == 1


def test_metadata_confidence_string_round_trips_through_decimal() -> None:
    model = make_simple_cost_model()
    metadata = summarise_domain_model(model)
    assert Decimal(metadata.confidence) == model.confidence


def test_summarise_never_recomputes_counts_from_a_different_source() -> None:
    """Every field is copied directly from `model` -- a summary can
    never drift from the model it describes (module docstring)."""
    model = make_simple_cost_model()
    metadata = summarise_domain_model(model)
    assert metadata.variable_count == len(model.variables)
    assert metadata.equation_count == len(model.equations)
    assert metadata.constraint_count == len(model.constraints)
