"""`ImpactAnalysis`/`impact_analysis` (`docs/80` §12, ADR-0064)."""

import pytest

from aurum_core.causal_reasoning.entities import Cause, as_effect
from aurum_core.causal_reasoning.impact import ImpactAnalysis, impact_analysis
from aurum_core.causal_reasoning.model import CausalModel, build_causal_model
from aurum_core.causal_reasoning.propagation import UnknownEntityError
from aurum_core.causal_reasoning.relations import build_causal_relation

A = Cause(id="a", label="A")
B = Cause(id="b", label="B")
C = Cause(id="c", label="C")


def _chain() -> CausalModel:
    r_ab = build_causal_relation(id="r_ab", cause=A, effect=as_effect(B), mechanism="m")
    r_bc = build_causal_relation(id="r_bc", cause=B, effect=as_effect(C), mechanism="m")
    return build_causal_model(entities=(A, B, C), relations=(r_ab, r_bc))


def test_impact_analysis_returns_affected_ids() -> None:
    result = impact_analysis(_chain(), "a")
    assert result.affected_ids == ("b", "c")


def test_impact_analysis_records_the_source() -> None:
    result = impact_analysis(_chain(), "a")
    assert result.source_id == "a"


def test_impact_analysis_from_a_sink_has_no_affected_entities() -> None:
    result = impact_analysis(_chain(), "c")
    assert result.affected_ids == ()


def test_impact_analysis_influences_length_matches_affected_ids() -> None:
    result = impact_analysis(_chain(), "a")
    assert len(result.influences) == len(result.affected_ids)


def test_impact_analysis_influences_target_ids_match_affected_ids() -> None:
    result = impact_analysis(_chain(), "a")
    assert tuple(sorted(i.target.id for i in result.influences)) == result.affected_ids


def test_impact_analysis_raises_for_unknown_entity() -> None:
    with pytest.raises(UnknownEntityError):
        impact_analysis(_chain(), "nope")


def test_impact_analysis_is_deterministic() -> None:
    assert impact_analysis(_chain(), "a") == impact_analysis(_chain(), "a")


def test_impact_analysis_affected_ids_are_sorted() -> None:
    result = impact_analysis(_chain(), "a")
    assert result.affected_ids == tuple(sorted(result.affected_ids))


def test_impact_analysis_is_frozen() -> None:
    result = impact_analysis(_chain(), "a")
    with pytest.raises(AttributeError):
        result.affected_ids = ()  # type: ignore[misc]


def test_impact_analysis_equality_is_structural() -> None:
    first = impact_analysis(_chain(), "a")
    second = impact_analysis(_chain(), "a")
    assert first == second


def test_impact_analysis_returns_an_impact_analysis_instance() -> None:
    assert isinstance(impact_analysis(_chain(), "a"), ImpactAnalysis)


def test_impact_analysis_on_an_isolated_entity_is_empty() -> None:
    isolated = Cause(id="z", label="Z")
    model = build_causal_model(entities=(A, isolated))
    result = impact_analysis(model, "z")
    assert result.affected_ids == ()
