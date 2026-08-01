"""The Research Intelligence adapter (`docs/77` §13, ADR-0061) -- a
one-directional bridge, not an integration."""

from decimal import Decimal

import pytest

from aurum_core.domain_models.adapters.research_intelligence import (
    UnboundResearchOpportunityError,
    evaluate_domain_model_from_research,
    opportunities_to_inputs,
)
from aurum_core.domain_models.model import build_domain_model
from aurum_core.research_intelligence.opportunities import ResearchOpportunity
from support.domain_models_fixtures import NOW, D, make_simple_cost_model, make_variable

_TWO = D("2")


def _make_opportunity(
    *,
    opportunity_id: str = "rop-1",
    confidence: Decimal = Decimal("0.7"),
    source_kind: str = "pattern",
) -> ResearchOpportunity:
    return ResearchOpportunity(
        opportunity_id=opportunity_id,
        title="Test opportunity",
        description="d",
        source_kind=source_kind,  # type: ignore[arg-type]
        provenance="p",
        supporting_observations=(),
        supporting_features=(),
        confidence=confidence,
        priority="high",
        generated_at=NOW,
        evidence_count=1,
        window_start=None,
        window_end=None,
    )


# --- opportunities_to_inputs -----------------------------------------------------------


def test_opportunities_to_inputs_binds_confidence_to_the_named_variable() -> None:
    opportunity = _make_opportunity(opportunity_id="rop-1", confidence=D("0.7"))
    inputs = opportunities_to_inputs((opportunity,), variable_bindings={"x": "rop-1"})
    assert inputs == {"x": D("0.7")}


def test_opportunities_to_inputs_with_no_bindings_is_empty() -> None:
    opportunity = _make_opportunity()
    assert opportunities_to_inputs((opportunity,), variable_bindings={}) == {}


def test_opportunities_to_inputs_binds_multiple_variables() -> None:
    first = _make_opportunity(opportunity_id="rop-1", confidence=D("0.3"))
    second = _make_opportunity(opportunity_id="rop-2", confidence=D("0.9"))
    inputs = opportunities_to_inputs(
        (first, second), variable_bindings={"x": "rop-1", "y": "rop-2"}
    )
    assert inputs == {"x": D("0.3"), "y": D("0.9")}


def test_opportunities_to_inputs_raises_for_an_unbound_opportunity_id() -> None:
    opportunity = _make_opportunity(opportunity_id="rop-1")
    with pytest.raises(UnboundResearchOpportunityError):
        opportunities_to_inputs(
            (opportunity,), variable_bindings={"x": "rop-does-not-exist"}
        )


def test_opportunities_to_inputs_ignores_opportunities_not_bound_to_anything() -> None:
    """Only opportunities named in `variable_bindings` contribute an
    input -- extra opportunities in the tuple are simply unused, never
    an error."""
    bound = _make_opportunity(opportunity_id="rop-1", confidence=D("0.5"))
    unbound = _make_opportunity(opportunity_id="rop-2", confidence=D("0.9"))
    inputs = opportunities_to_inputs((bound, unbound), variable_bindings={"x": "rop-1"})
    assert inputs == {"x": D("0.5")}


# --- evaluate_domain_model_from_research -------------------------------------------------


def test_evaluate_domain_model_from_research_produces_an_evaluation() -> None:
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
    opportunity = _make_opportunity(opportunity_id="rop-1", confidence=D("0.7"))
    evaluation = evaluate_domain_model_from_research(
        model,
        (opportunity,),
        variable_bindings={"x": "rop-1"},
        evaluated_at=NOW,
    )
    assert dict(evaluation.resolved_values) == {"x": D("0.7")}


def test_evaluate_domain_model_from_research_carries_the_domain_model_id() -> None:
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
    opportunity = _make_opportunity(opportunity_id="rop-1")
    evaluation = evaluate_domain_model_from_research(
        model, (opportunity,), variable_bindings={"x": "rop-1"}, evaluated_at=NOW
    )
    assert evaluation.domain_model_id == model.domain_model_id


def test_evaluate_domain_model_from_research_propagates_unbound_errors() -> None:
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
    opportunity = _make_opportunity(opportunity_id="rop-1")
    with pytest.raises(UnboundResearchOpportunityError):
        evaluate_domain_model_from_research(
            model,
            (opportunity,),
            variable_bindings={"x": "rop-does-not-exist"},
            evaluated_at=NOW,
        )


def test_evaluate_domain_model_from_research_is_deterministic() -> None:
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
    opportunity = _make_opportunity(opportunity_id="rop-1")
    first = evaluate_domain_model_from_research(
        model, (opportunity,), variable_bindings={"x": "rop-1"}, evaluated_at=NOW
    )
    second = evaluate_domain_model_from_research(
        model, (opportunity,), variable_bindings={"x": "rop-1"}, evaluated_at=NOW
    )
    assert first == second


def test_opportunities_to_inputs_with_confidence_at_zero() -> None:
    opportunity = _make_opportunity(opportunity_id="rop-1", confidence=D("0"))
    inputs = opportunities_to_inputs((opportunity,), variable_bindings={"x": "rop-1"})
    assert inputs == {"x": D("0")}


def test_opportunities_to_inputs_with_confidence_at_one() -> None:
    opportunity = _make_opportunity(opportunity_id="rop-1", confidence=D("1"))
    inputs = opportunities_to_inputs((opportunity,), variable_bindings={"x": "rop-1"})
    assert inputs == {"x": D("1")}


def test_opportunities_to_inputs_works_across_every_source_kind() -> None:
    for kind in (
        "pattern",
        "relationship",
        "regime",
        "anomaly",
        "feature",
        "external_research",
    ):
        opportunity = _make_opportunity(
            opportunity_id=f"rop-{kind}", confidence=D("0.6"), source_kind=kind
        )
        inputs = opportunities_to_inputs(
            (opportunity,), variable_bindings={"x": f"rop-{kind}"}
        )
        assert inputs == {"x": D("0.6")}


def test_opportunities_to_inputs_is_deterministic() -> None:
    opportunity = _make_opportunity(opportunity_id="rop-1", confidence=D("0.5"))
    first = opportunities_to_inputs((opportunity,), variable_bindings={"x": "rop-1"})
    second = opportunities_to_inputs((opportunity,), variable_bindings={"x": "rop-1"})
    assert first == second


def test_unbound_error_names_the_variable_and_opportunity_id() -> None:
    opportunity = _make_opportunity(opportunity_id="rop-1")
    try:
        opportunities_to_inputs(
            (opportunity,), variable_bindings={"my_variable": "rop-missing"}
        )
    except UnboundResearchOpportunityError as error:
        assert "my_variable" in str(error)
        assert "rop-missing" in str(error)
    else:
        raise AssertionError("expected UnboundResearchOpportunityError")


def test_opportunities_to_inputs_with_three_bound_variables() -> None:
    opportunities = tuple(
        _make_opportunity(opportunity_id=f"rop-{i}", confidence=D(f"0.{i}"))
        for i in (1, 2, 3)
    )
    inputs = opportunities_to_inputs(
        opportunities,
        variable_bindings={"a": "rop-1", "b": "rop-2", "c": "rop-3"},
    )
    assert inputs == {"a": D("0.1"), "b": D("0.2"), "c": D("0.3")}


def test_evaluate_domain_model_from_research_with_no_bindings_and_no_inputs() -> None:
    x = make_variable(identifier="x", name="X")
    model = build_domain_model(
        identifier="m",
        name="M",
        description="d",
        variables=(x,),
        provenance="p",
        confidence=D("0.5"),
    )
    evaluation = evaluate_domain_model_from_research(
        model, (), variable_bindings={}, evaluated_at=NOW
    )
    assert evaluation.inputs == ()


def test_evaluate_domain_model_from_research_composes_with_the_full_cost_model() -> (
    None
):
    """Confidence flows through into equation evaluation like any other
    input -- no special-casing for how the value arrived."""
    model = make_simple_cost_model()
    quantity_opportunity = _make_opportunity(
        opportunity_id="rop-q", confidence=D("0.5")
    )
    price_opportunity = _make_opportunity(opportunity_id="rop-p", confidence=D("0.8"))
    evaluation = evaluate_domain_model_from_research(
        model,
        (quantity_opportunity, price_opportunity),
        variable_bindings={"quantity": "rop-q", "unit_price": "rop-p"},
        evaluated_at=NOW,
    )
    assert dict(evaluation.outputs) == {"cost": D("0.5") * D("0.8")}
