"""Relationship Discovery (`docs/74` §6, ADR-0058) -- candidate
conditional statements, and the proof they stay conditional."""

import pytest

from aurum_core.hypothesis_generation.identifiers import derive_relationship_id
from aurum_core.hypothesis_generation.patterns import discover_patterns
from aurum_core.hypothesis_generation.relationships import (
    ALL_RELATIONSHIP_FORMS,
    RELATIONSHIP_FORM_ORDER,
    CandidateRelationship,
    RelationshipForm,
    build_co_movement_relationships,
    build_divergence_relationships,
    build_regime_relationships,
    build_sequence_relationships,
    discover_relationships,
    relationships_of_form,
)
from support.hypothesis_generation_fixtures import (
    make_diverging_observations,
    make_relationships,
    make_repeated,
)

_FORMS: list[RelationshipForm] = [
    "divergence_conditional",
    "co_movement_conditional",
    "regime_conditional",
    "sequence_conditional",
]


def _rich() -> tuple[object, ...]:
    return (
        *make_diverging_observations(),
        *make_repeated(
            count=2, domain="macro_event", subject="CPI", direction="stable"
        ),
        *make_repeated(
            count=2, subject="feature_c", direction="strengthening", regime="trending"
        ),
    )


# --- vocabulary --------------------------------------------------------------------


def test_there_are_four_forms() -> None:
    assert len(ALL_RELATIONSHIP_FORMS) == 4


@pytest.mark.parametrize("form", _FORMS)
def test_form_is_known(form: str) -> None:
    assert form in ALL_RELATIONSHIP_FORMS


def test_form_order_covers_every_form() -> None:
    assert set(RELATIONSHIP_FORM_ORDER) == ALL_RELATIONSHIP_FORMS


@pytest.mark.parametrize("form", _FORMS)
def test_every_form_is_conditional_by_name(form: str) -> None:
    """The conditional form is load-bearing: a proposal, not a claim."""
    assert form.endswith("_conditional")


# --- statements stay conditional ---------------------------------------------------


def test_every_statement_is_conditional() -> None:
    relationships = discover_relationships(
        discover_patterns(_rich()),  # type: ignore[arg-type]
        observations=_rich(),  # type: ignore[arg-type]
    )
    assert relationships
    assert all(r.statement.startswith("If ") for r in relationships)


def test_every_statement_proposes_examination_not_conclusion() -> None:
    relationships = discover_relationships(
        discover_patterns(_rich()),  # type: ignore[arg-type]
        observations=_rich(),  # type: ignore[arg-type]
    )
    assert all("worth examining" in r.statement for r in relationships)


@pytest.mark.parametrize(
    "term", ["causes", "drives", "because", "proves", "guarantees"]
)
def test_no_statement_asserts_causation(term: str) -> None:
    relationships = discover_relationships(
        discover_patterns(_rich()),  # type: ignore[arg-type]
        observations=_rich(),  # type: ignore[arg-type]
    )
    assert all(term not in r.statement.lower() for r in relationships)


# --- divergence --------------------------------------------------------------------


def test_divergence_relationship_matches_the_worked_example() -> None:
    patterns = discover_patterns(make_diverging_observations())
    relationships = build_divergence_relationships(patterns)
    assert len(relationships) == 1
    assert relationships[0].antecedent == "feature_a strengthening"
    assert relationships[0].consequent == "feature_b weakening"


def test_divergence_relationship_carries_its_subjects() -> None:
    """Subjects are carried explicitly so downstream matching is exact,
    never a substring match against rendered prose."""
    patterns = discover_patterns(make_diverging_observations())
    relationship = build_divergence_relationships(patterns)[0]
    assert relationship.subjects == ("feature_a", "feature_b")


# --- sequence ----------------------------------------------------------------------


def test_sequence_relationship_includes_the_macro_subject() -> None:
    """Without this the queue entry would omit the macro dataset a
    researcher needs to start the work."""
    observations = _rich()
    patterns = discover_patterns(observations)  # type: ignore[arg-type]
    relationships = build_sequence_relationships(
        patterns, observations=observations  # type: ignore[arg-type]
    )
    assert relationships
    assert all("CPI" in r.subjects for r in relationships)


def test_sequence_relationship_requires_a_macro_event() -> None:
    patterns = discover_patterns(make_diverging_observations())
    assert (
        build_sequence_relationships(
            patterns, observations=make_diverging_observations()
        )
        == ()
    )


def test_sequence_relationship_excludes_macro_concentrations() -> None:
    """A macro event paired with itself is not a relationship."""
    observations = _rich()
    patterns = discover_patterns(observations)  # type: ignore[arg-type]
    relationships = build_sequence_relationships(
        patterns, observations=observations  # type: ignore[arg-type]
    )
    assert all("macro_event" not in r.domains for r in relationships)


# --- regime and co-movement --------------------------------------------------------


def test_regime_relationship_is_built_from_regime_patterns() -> None:
    observations = make_repeated(count=3, regime="trending", direction="strengthening")
    relationships = build_regime_relationships(discover_patterns(observations))
    assert relationships
    assert all(r.form == "regime_conditional" for r in relationships)


def test_co_movement_relationship_is_built_from_co_occurrences() -> None:
    observations = make_repeated(
        count=2, subject="a", direction="strengthening"
    ) + make_repeated(count=2, subject="b", direction="strengthening")
    relationships = build_co_movement_relationships(discover_patterns(observations))
    assert relationships
    assert all(r.form == "co_movement_conditional" for r in relationships)


# --- identity ----------------------------------------------------------------------


def test_relationship_id_is_derived() -> None:
    relationship = make_relationships()[0]
    assert relationship.relationship_id == derive_relationship_id(
        antecedent=relationship.antecedent,
        consequent=relationship.consequent,
        condition=relationship.condition,
    )


def test_relationship_id_is_deterministic() -> None:
    first = make_relationships()
    second = make_relationships()
    assert [r.relationship_id for r in first] == [r.relationship_id for r in second]


def test_relationship_ids_are_unique_within_a_run() -> None:
    relationships = discover_relationships(
        discover_patterns(_rich()),  # type: ignore[arg-type]
        observations=_rich(),  # type: ignore[arg-type]
    )
    ids = [r.relationship_id for r in relationships]
    assert len(set(ids)) == len(ids)


# --- ordering and determinism ------------------------------------------------------


def test_relationships_are_sorted() -> None:
    relationships = discover_relationships(
        discover_patterns(_rich()),  # type: ignore[arg-type]
        observations=_rich(),  # type: ignore[arg-type]
    )
    assert list(relationships) == sorted(relationships)


def test_discover_relationships_is_deterministic() -> None:
    patterns = discover_patterns(_rich())  # type: ignore[arg-type]
    first = discover_relationships(patterns, observations=_rich())  # type: ignore[arg-type]
    second = discover_relationships(patterns, observations=_rich())  # type: ignore[arg-type]
    assert first == second


def test_discover_relationships_handles_empty_patterns() -> None:
    assert discover_relationships(()) == ()


def test_discover_relationships_without_observations() -> None:
    """Sequence relationships need observations; the others do not."""
    patterns = discover_patterns(make_diverging_observations())
    relationships = discover_relationships(patterns)
    assert all(r.form != "sequence_conditional" for r in relationships)


@pytest.mark.parametrize("form", _FORMS)
def test_relationships_of_form_filters(form: RelationshipForm) -> None:
    relationships = discover_relationships(
        discover_patterns(_rich()),  # type: ignore[arg-type]
        observations=_rich(),  # type: ignore[arg-type]
    )
    assert all(r.form == form for r in relationships_of_form(relationships, form=form))


def test_relationship_support_count_aggregates_patterns() -> None:
    relationship = make_relationships()[0]
    assert relationship.support_count > 0


def test_relationship_cites_its_source_patterns() -> None:
    relationship = make_relationships()[0]
    assert relationship.source_pattern_ids


def test_relationship_source_pattern_ids_are_sorted() -> None:
    for relationship in make_relationships():
        assert list(relationship.source_pattern_ids) == sorted(
            relationship.source_pattern_ids
        )


def test_relationship_domains_are_sorted() -> None:
    for relationship in make_relationships():
        assert list(relationship.domains) == sorted(relationship.domains)


def test_relationship_subjects_are_sorted() -> None:
    for relationship in make_relationships():
        assert list(relationship.subjects) == sorted(relationship.subjects)


def test_relationship_is_frozen() -> None:
    relationship = make_relationships()[0]
    with pytest.raises(AttributeError):
        relationship.antecedent = "other"  # type: ignore[misc]


def test_relationship_type_is_exported() -> None:
    assert CandidateRelationship is not None


@pytest.mark.parametrize(
    "field",
    [
        "form",
        "antecedent",
        "consequent",
        "condition",
        "statement",
        "relationship_id",
        "support_count",
        "source_pattern_ids",
        "domains",
        "subjects",
    ],
)
def test_relationship_carries_field(field: str) -> None:
    assert hasattr(make_relationships()[0], field)
