"""The Edge Registry (`docs/73` §4, ADR-0057) -- canonical edge
definitions projected from the shipped Milestone 44 rows, never a second
store."""

from datetime import UTC, datetime

import pytest

from aurum_core.edge_intelligence.identifiers import derive_edge_id
from aurum_core.edge_intelligence.registry import (
    EdgeDefinition,
    build_edge_definition,
    build_edge_definitions,
    filter_by_status,
)
from aurum_core.edge_intelligence.statuses import EdgeIntelligenceStatus
from aurum_core.research.edge_lifecycle.lifecycle import ALL_EDGE_STATUSES
from support.edge_intelligence_fixtures import NOW, D, make_definition, make_edge

_REQUIRED_FIELDS = [
    "edge_id",
    "name",
    "description",
    "originating_hypothesis",
    "supporting_evidence",
    "created_at",
    "version",
    "status",
]


@pytest.mark.parametrize("field", _REQUIRED_FIELDS)
def test_definition_carries_required_field(field: str) -> None:
    """Every field Milestone 55's Edge Registry section names."""
    assert hasattr(make_definition(), field)


# --- the two identifiers -----------------------------------------------------------


def test_edge_id_is_the_persisted_identifier() -> None:
    """The persisted Milestone 44 id is preserved -- rewriting it would
    break every existing reference."""
    assert make_definition(edge=make_edge(edge_id="edge-xyz")).edge_id == "edge-xyz"


def test_canonical_edge_id_is_derived() -> None:
    definition = make_definition(
        edge=make_edge(edge_type="orb", regime_context="trending"),
        originating_hypothesis="hyp-1",
    )
    assert definition.canonical_edge_id == derive_edge_id(
        edge_type="orb", hypothesis_reference="hyp-1", regime_context="trending"
    )


def test_canonical_edge_id_is_deterministic() -> None:
    assert make_definition().canonical_edge_id == make_definition().canonical_edge_id


def test_canonical_edge_id_is_independent_of_the_persisted_id() -> None:
    """Two rows describing the same edge share a canonical id even
    though their UUID4s differ."""
    first = make_definition(edge=make_edge(edge_id="a"))
    second = make_definition(edge=make_edge(edge_id="b"))
    assert first.canonical_edge_id == second.canonical_edge_id
    assert first.edge_id != second.edge_id


@pytest.mark.parametrize(
    ("field", "value"),
    [("edge_type", "different"), ("regime_context", "ranging")],
)
def test_canonical_edge_id_changes_with_identity(field: str, value: str) -> None:
    baseline = make_definition().canonical_edge_id
    edge = (
        make_edge(edge_type=value)
        if field == "edge_type"
        else make_edge(regime_context=value)
    )
    assert make_definition(edge=edge).canonical_edge_id != baseline


def test_canonical_edge_id_changes_with_the_hypothesis() -> None:
    baseline = make_definition(originating_hypothesis="h1").canonical_edge_id
    assert make_definition(originating_hypothesis="h2").canonical_edge_id != baseline


def test_canonical_edge_id_is_derivable_without_a_hypothesis() -> None:
    """An edge with no recorded hypothesis is still one edge, and must
    still hash to one identifier."""
    definition = make_definition(originating_hypothesis=None)
    assert definition.canonical_edge_id.startswith("edg-")
    assert definition.originating_hypothesis == "unspecified"


# --- status projection -------------------------------------------------------------


@pytest.mark.parametrize("lifecycle_status", sorted(ALL_EDGE_STATUSES))
def test_every_lifecycle_status_projects(lifecycle_status: str) -> None:
    definition = make_definition(edge=make_edge(status=lifecycle_status))
    assert definition.status
    assert definition.lifecycle_status == lifecycle_status


def test_definition_keeps_the_persisted_status_alongside_the_projection() -> None:
    """Both are reported, so a reader can always see what was actually
    stored."""
    definition = make_definition(edge=make_edge(status="under_review"))
    assert definition.lifecycle_status == "under_review"
    assert definition.status == "quarantined"


# --- defaults ----------------------------------------------------------------------


def test_name_defaults_to_type_and_regime() -> None:
    definition = make_definition(
        edge=make_edge(edge_type="orb", regime_context="trend")
    )
    assert definition.name == "orb (trend)"


def test_name_can_be_supplied() -> None:
    assert make_definition(name="My Edge").name == "My Edge"


def test_description_defaults_to_a_readable_sentence() -> None:
    """A definition stays readable even for an edge registered before
    this module existed."""
    definition = make_definition()
    assert "orb_breakout" in definition.description
    assert definition.description.endswith(".")


def test_description_can_be_supplied() -> None:
    assert make_definition(description="Custom.").description == "Custom."


def test_absent_regime_becomes_unspecified() -> None:
    definition = make_definition(edge=make_edge(regime_context=None))
    assert definition.regime_context == "unspecified"


def test_version_defaults_to_one() -> None:
    assert make_definition().version == 1


@pytest.mark.parametrize("version", [1, 2, 17])
def test_version_can_be_supplied(version: int) -> None:
    assert make_definition(version=version).version == version


def test_created_at_is_the_persisted_timestamp() -> None:
    at = datetime(2025, 6, 1, tzinfo=UTC)
    assert make_definition(edge=make_edge(created_at=at)).created_at == at


def test_health_score_defaults_to_none() -> None:
    assert make_definition().health_score is None


def test_health_score_can_be_supplied() -> None:
    assert make_definition(health_score=D("0.75")).health_score == D("0.75")


# --- supporting evidence -----------------------------------------------------------


def test_supporting_evidence_defaults_to_empty() -> None:
    assert make_definition().supporting_evidence == ()


def test_supporting_evidence_is_sorted_and_deduplicated() -> None:
    definition = make_definition(supporting_evidence=("z", "a", "a", "m"))
    assert definition.supporting_evidence == ("a", "m", "z")


# --- listings ----------------------------------------------------------------------


def test_definitions_are_sorted_by_edge_id() -> None:
    """Stable ordering regardless of the order the repository returned
    rows in."""
    edges = (make_edge(edge_id="c"), make_edge(edge_id="a"), make_edge(edge_id="b"))
    definitions = build_edge_definitions(edges)
    assert [d.edge_id for d in definitions] == ["a", "b", "c"]


def test_definitions_ordering_is_input_order_independent() -> None:
    edges = (make_edge(edge_id="a"), make_edge(edge_id="b"))
    assert build_edge_definitions(edges) == build_edge_definitions(
        tuple(reversed(edges))
    )


def test_empty_edges_yield_empty_definitions() -> None:
    assert build_edge_definitions(()) == ()


@pytest.mark.parametrize(
    ("lifecycle_status", "expected_status"),
    [
        ("candidate", "candidate"),
        ("active", "active"),
        ("monitoring", "watch"),
        ("under_review", "quarantined"),
        ("retired", "retired"),
    ],
)
def test_filter_by_status(
    lifecycle_status: str, expected_status: EdgeIntelligenceStatus
) -> None:
    edges = (
        make_edge(edge_id="a", status=lifecycle_status),
        make_edge(edge_id="b", status="active"),
    )
    definitions = build_edge_definitions(edges)
    filtered = filter_by_status(definitions, status=expected_status)
    assert all(d.status == expected_status for d in filtered)


def test_filter_preserves_order() -> None:
    edges = tuple(make_edge(edge_id=f"e{i}", status="active") for i in range(5))
    definitions = build_edge_definitions(edges)
    filtered = filter_by_status(definitions, status="active")
    assert [d.edge_id for d in filtered] == [d.edge_id for d in definitions]


def test_filter_returning_nothing_is_empty() -> None:
    definitions = build_edge_definitions((make_edge(status="active"),))
    assert filter_by_status(definitions, status="retired") == ()


# --- determinism and immutability --------------------------------------------------


def test_definition_is_deterministic() -> None:
    edge = make_edge()
    assert build_edge_definition(edge) == build_edge_definition(edge)


def test_definition_is_frozen() -> None:
    definition = make_definition()
    with pytest.raises(AttributeError):
        definition.name = "other"  # type: ignore[misc]


def test_definition_never_reads_the_clock() -> None:
    """`created_at` always comes from the persisted row."""
    assert make_definition().created_at == NOW


def test_definition_is_a_projection_not_a_copy_of_the_row() -> None:
    """The definition adds fields the shipped row does not have --
    that is the whole reason this projection exists."""
    edge = make_edge()
    definition: EdgeDefinition = build_edge_definition(edge)
    assert not hasattr(edge, "canonical_edge_id")
    assert definition.canonical_edge_id
