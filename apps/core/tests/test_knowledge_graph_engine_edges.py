"""`Edge` (`docs/79` §8, ADR-0063) -- a directed, typed connection
between two nodes."""

import pickle
from datetime import UTC, datetime

import pytest

from aurum_core.knowledge_graph_engine.edges import (
    Edge,
    InvalidEdgeError,
    build_edge,
    edge_sort_key,
)
from aurum_core.knowledge_graph_engine.properties import Attribute
from aurum_core.knowledge_graph_engine.provenance import Provenance, build_provenance
from aurum_core.knowledge_graph_engine.relationships import build_relationship

NOW = datetime(2026, 1, 1, tzinfo=UTC)
KNOWS = build_relationship("knows")


def _prov() -> Provenance:
    return build_provenance(origin="test", created_at=NOW, source_id="test")


# --- construction and validation ----------------------------------------------------------


def test_edge_holds_its_fields() -> None:
    edge = build_edge(
        id="e1",
        relationship=KNOWS,
        source_id="alice",
        target_id="bob",
        provenance=_prov(),
    )
    assert edge.id == "e1"
    assert edge.relationship == KNOWS
    assert edge.source_id == "alice"
    assert edge.target_id == "bob"
    assert edge.attributes == ()


@pytest.mark.parametrize("edge_id", ["", " ", "\t"])
def test_edge_rejects_blank_id(edge_id: str) -> None:
    with pytest.raises(InvalidEdgeError):
        build_edge(
            id=edge_id,
            relationship=KNOWS,
            source_id="alice",
            target_id="bob",
            provenance=_prov(),
        )


@pytest.mark.parametrize("source_id", ["", " "])
def test_edge_rejects_blank_source_id(source_id: str) -> None:
    with pytest.raises(InvalidEdgeError):
        build_edge(
            id="e1",
            relationship=KNOWS,
            source_id=source_id,
            target_id="bob",
            provenance=_prov(),
        )


@pytest.mark.parametrize("target_id", ["", " "])
def test_edge_rejects_blank_target_id(target_id: str) -> None:
    with pytest.raises(InvalidEdgeError):
        build_edge(
            id="e1",
            relationship=KNOWS,
            source_id="alice",
            target_id=target_id,
            provenance=_prov(),
        )


def test_edge_accepts_attributes() -> None:
    attribute = Attribute(name="since", value="2020")
    edge = build_edge(
        id="e1",
        relationship=KNOWS,
        source_id="alice",
        target_id="bob",
        provenance=_prov(),
        attributes=(attribute,),
    )
    assert edge.attributes == (attribute,)


def test_edge_rejects_duplicate_attribute_names() -> None:
    attributes = (
        Attribute(name="since", value="2020"),
        Attribute(name="since", value="2021"),
    )
    with pytest.raises(InvalidEdgeError):
        build_edge(
            id="e1",
            relationship=KNOWS,
            source_id="alice",
            target_id="bob",
            provenance=_prov(),
            attributes=attributes,
        )


def test_edge_rejects_duplicate_attribute_names_error_names_the_edge() -> None:
    attributes = (
        Attribute(name="since", value="2020"),
        Attribute(name="since", value="2021"),
    )
    with pytest.raises(InvalidEdgeError, match="e1"):
        build_edge(
            id="e1",
            relationship=KNOWS,
            source_id="alice",
            target_id="bob",
            provenance=_prov(),
            attributes=attributes,
        )


def test_edge_allows_source_and_target_to_be_the_same() -> None:
    """A self-loop is structurally legal at the `Edge` level."""
    edge = build_edge(
        id="e1",
        relationship=KNOWS,
        source_id="alice",
        target_id="alice",
        provenance=_prov(),
    )
    assert edge.source_id == edge.target_id


# --- attribute_value -----------------------------------------------------------------------


def test_attribute_value_returns_the_value() -> None:
    edge = build_edge(
        id="e1",
        relationship=KNOWS,
        source_id="alice",
        target_id="bob",
        provenance=_prov(),
        attributes=(Attribute(name="since", value="2020"),),
    )
    assert edge.attribute_value("since") == "2020"


def test_attribute_value_returns_none_when_absent() -> None:
    edge = build_edge(
        id="e1",
        relationship=KNOWS,
        source_id="alice",
        target_id="bob",
        provenance=_prov(),
    )
    assert edge.attribute_value("since") is None


# --- with_attribute ----------------------------------------------------------------------


def test_with_attribute_adds_a_new_attribute() -> None:
    edge = build_edge(
        id="e1",
        relationship=KNOWS,
        source_id="alice",
        target_id="bob",
        provenance=_prov(),
    )
    updated = edge.with_attribute(Attribute(name="since", value="2020"))
    assert updated.attribute_value("since") == "2020"


def test_with_attribute_does_not_mutate_the_original() -> None:
    edge = build_edge(
        id="e1",
        relationship=KNOWS,
        source_id="alice",
        target_id="bob",
        provenance=_prov(),
    )
    edge.with_attribute(Attribute(name="since", value="2020"))
    assert edge.attribute_value("since") is None


def test_with_attribute_replaces_an_existing_attribute() -> None:
    edge = build_edge(
        id="e1",
        relationship=KNOWS,
        source_id="alice",
        target_id="bob",
        provenance=_prov(),
        attributes=(Attribute(name="since", value="2020"),),
    )
    updated = edge.with_attribute(Attribute(name="since", value="2021"))
    assert updated.attribute_value("since") == "2021"
    assert len(updated.attributes) == 1


def test_with_attribute_preserves_relationship_and_endpoints() -> None:
    edge = build_edge(
        id="e1",
        relationship=KNOWS,
        source_id="alice",
        target_id="bob",
        provenance=_prov(),
    )
    updated = edge.with_attribute(Attribute(name="since", value="2020"))
    assert updated.relationship == KNOWS
    assert updated.source_id == "alice"
    assert updated.target_id == "bob"


# --- is_self_loop ------------------------------------------------------------------------


def test_is_self_loop_true() -> None:
    edge = build_edge(
        id="e1",
        relationship=KNOWS,
        source_id="alice",
        target_id="alice",
        provenance=_prov(),
    )
    assert edge.is_self_loop() is True


def test_is_self_loop_false() -> None:
    edge = build_edge(
        id="e1",
        relationship=KNOWS,
        source_id="alice",
        target_id="bob",
        provenance=_prov(),
    )
    assert edge.is_self_loop() is False


# --- edge_sort_key -----------------------------------------------------------------------


def test_edge_sort_key_is_the_id() -> None:
    edge = build_edge(
        id="e1",
        relationship=KNOWS,
        source_id="alice",
        target_id="bob",
        provenance=_prov(),
    )
    assert edge_sort_key(edge) == "e1"


def test_edges_sortable_via_edge_sort_key() -> None:
    edges = [
        build_edge(
            id="e3",
            relationship=KNOWS,
            source_id="a",
            target_id="b",
            provenance=_prov(),
        ),
        build_edge(
            id="e1",
            relationship=KNOWS,
            source_id="a",
            target_id="b",
            provenance=_prov(),
        ),
        build_edge(
            id="e2",
            relationship=KNOWS,
            source_id="a",
            target_id="b",
            provenance=_prov(),
        ),
    ]
    ordered = sorted(edges, key=edge_sort_key)
    assert [e.id for e in ordered] == ["e1", "e2", "e3"]


# --- equality, hashing, dataclass shape -----------------------------------------------------


def test_edge_equality_by_value() -> None:
    provenance = _prov()
    a = build_edge(
        id="e1",
        relationship=KNOWS,
        source_id="alice",
        target_id="bob",
        provenance=provenance,
    )
    b = build_edge(
        id="e1",
        relationship=KNOWS,
        source_id="alice",
        target_id="bob",
        provenance=provenance,
    )
    assert a == b


def test_edge_inequality_by_id() -> None:
    provenance = _prov()
    a = build_edge(
        id="e1",
        relationship=KNOWS,
        source_id="alice",
        target_id="bob",
        provenance=provenance,
    )
    b = build_edge(
        id="e2",
        relationship=KNOWS,
        source_id="alice",
        target_id="bob",
        provenance=provenance,
    )
    assert a != b


def test_edge_is_hashable() -> None:
    edge = build_edge(
        id="e1",
        relationship=KNOWS,
        source_id="alice",
        target_id="bob",
        provenance=_prov(),
    )
    assert hash(edge) == hash(edge)


def test_edge_is_frozen() -> None:
    edge = build_edge(
        id="e1",
        relationship=KNOWS,
        source_id="alice",
        target_id="bob",
        provenance=_prov(),
    )
    with pytest.raises(AttributeError):
        edge.source_id = "carol"  # type: ignore[misc]


def test_edge_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        Edge("e1", KNOWS, "alice", "bob", (), _prov())  # type: ignore[misc]


def test_edge_pickle_round_trip() -> None:
    edge = build_edge(
        id="e1",
        relationship=KNOWS,
        source_id="alice",
        target_id="bob",
        provenance=_prov(),
        attributes=(Attribute(name="since", value="2020"),),
    )
    restored = pickle.loads(pickle.dumps(edge))
    assert restored == edge
