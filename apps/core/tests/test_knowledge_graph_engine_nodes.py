"""`Node` (`docs/79` §6, ADR-0063) -- one entity or concept."""

import pickle
from datetime import UTC, datetime

import pytest

from aurum_core.knowledge_graph_engine.nodes import (
    InvalidNodeError,
    Node,
    build_node,
    node_sort_key,
)
from aurum_core.knowledge_graph_engine.properties import Property
from aurum_core.knowledge_graph_engine.provenance import Provenance, build_provenance

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _prov() -> Provenance:
    return build_provenance(origin="test", created_at=NOW, source_id="test")


# --- construction and validation ----------------------------------------------------------


def test_node_holds_its_fields() -> None:
    node = build_node(id="alice", label="person", provenance=_prov())
    assert node.id == "alice"
    assert node.label == "person"
    assert node.properties == ()


@pytest.mark.parametrize("node_id", ["", " ", "\t"])
def test_node_rejects_blank_id(node_id: str) -> None:
    with pytest.raises(InvalidNodeError):
        build_node(id=node_id, label="person", provenance=_prov())


@pytest.mark.parametrize("label", ["", " ", "\t"])
def test_node_rejects_blank_label(label: str) -> None:
    with pytest.raises(InvalidNodeError):
        build_node(id="alice", label=label, provenance=_prov())


def test_node_label_is_an_open_string() -> None:
    node = build_node(
        id="alice", label="a_totally_novel_kind_of_thing", provenance=_prov()
    )
    assert node.label == "a_totally_novel_kind_of_thing"


def test_node_accepts_properties() -> None:
    prop = Property(name="age", value="30")
    node = build_node(
        id="alice", label="person", provenance=_prov(), properties=(prop,)
    )
    assert node.properties == (prop,)


def test_node_rejects_duplicate_property_names() -> None:
    props = (Property(name="age", value="30"), Property(name="age", value="31"))
    with pytest.raises(InvalidNodeError):
        build_node(id="alice", label="person", provenance=_prov(), properties=props)


def test_node_rejects_duplicate_property_names_error_names_the_node() -> None:
    props = (Property(name="age", value="30"), Property(name="age", value="31"))
    with pytest.raises(InvalidNodeError, match="alice"):
        build_node(id="alice", label="person", provenance=_prov(), properties=props)


def test_node_accepts_multiple_distinct_properties() -> None:
    props = (Property(name="age", value="30"), Property(name="city", value="paris"))
    node = build_node(id="alice", label="person", provenance=_prov(), properties=props)
    assert len(node.properties) == 2


# --- property_value ----------------------------------------------------------------------


def test_property_value_returns_the_value() -> None:
    node = build_node(
        id="alice",
        label="person",
        provenance=_prov(),
        properties=(Property(name="age", value="30"),),
    )
    assert node.property_value("age") == "30"


def test_property_value_returns_none_when_absent() -> None:
    node = build_node(id="alice", label="person", provenance=_prov())
    assert node.property_value("age") is None


# --- with_property / without_property -----------------------------------------------------


def test_with_property_adds_a_new_property() -> None:
    node = build_node(id="alice", label="person", provenance=_prov())
    updated = node.with_property(Property(name="age", value="30"))
    assert updated.property_value("age") == "30"


def test_with_property_does_not_mutate_the_original() -> None:
    node = build_node(id="alice", label="person", provenance=_prov())
    node.with_property(Property(name="age", value="30"))
    assert node.property_value("age") is None


def test_with_property_replaces_an_existing_property() -> None:
    node = build_node(
        id="alice",
        label="person",
        provenance=_prov(),
        properties=(Property(name="age", value="30"),),
    )
    updated = node.with_property(Property(name="age", value="31"))
    assert updated.property_value("age") == "31"
    assert len(updated.properties) == 1


def test_with_property_preserves_other_properties() -> None:
    node = build_node(
        id="alice",
        label="person",
        provenance=_prov(),
        properties=(
            Property(name="age", value="30"),
            Property(name="city", value="paris"),
        ),
    )
    updated = node.with_property(Property(name="age", value="31"))
    assert updated.property_value("city") == "paris"


def test_with_property_preserves_id_label_and_provenance() -> None:
    provenance = _prov()
    node = build_node(id="alice", label="person", provenance=provenance)
    updated = node.with_property(Property(name="age", value="30"))
    assert updated.id == "alice"
    assert updated.label == "person"
    assert updated.provenance == provenance


def test_without_property_removes_it() -> None:
    node = build_node(
        id="alice",
        label="person",
        provenance=_prov(),
        properties=(Property(name="age", value="30"),),
    )
    updated = node.without_property("age")
    assert updated.property_value("age") is None


def test_without_property_does_not_mutate_the_original() -> None:
    node = build_node(
        id="alice",
        label="person",
        provenance=_prov(),
        properties=(Property(name="age", value="30"),),
    )
    node.without_property("age")
    assert node.property_value("age") == "30"


def test_without_property_absent_name_is_a_no_op() -> None:
    node = build_node(id="alice", label="person", provenance=_prov())
    updated = node.without_property("nonexistent")
    assert updated.properties == ()


def test_with_property_then_without_property_round_trips() -> None:
    node = build_node(id="alice", label="person", provenance=_prov())
    round_tripped = node.with_property(
        Property(name="age", value="30")
    ).without_property("age")
    assert round_tripped.properties == node.properties


# --- node_sort_key -----------------------------------------------------------------------


def test_node_sort_key_is_the_id() -> None:
    node = build_node(id="alice", label="person", provenance=_prov())
    assert node_sort_key(node) == "alice"


def test_node_sort_key_orders_nodes_by_id() -> None:
    a = build_node(id="a", label="person", provenance=_prov())
    z = build_node(id="z", label="person", provenance=_prov())
    assert node_sort_key(a) < node_sort_key(z)


def test_nodes_sortable_via_node_sort_key() -> None:
    nodes = [
        build_node(id="c", label="person", provenance=_prov()),
        build_node(id="a", label="person", provenance=_prov()),
        build_node(id="b", label="person", provenance=_prov()),
    ]
    ordered = sorted(nodes, key=node_sort_key)
    assert [n.id for n in ordered] == ["a", "b", "c"]


# --- equality, hashing, dataclass shape -----------------------------------------------------


def test_node_equality_by_value() -> None:
    a = build_node(id="alice", label="person", provenance=_prov())
    b = build_node(id="alice", label="person", provenance=_prov())
    assert a == b


def test_node_inequality_by_id() -> None:
    a = build_node(id="alice", label="person", provenance=_prov())
    b = build_node(id="bob", label="person", provenance=_prov())
    assert a != b


def test_node_inequality_by_properties() -> None:
    provenance = _prov()
    a = build_node(
        id="alice",
        label="person",
        provenance=provenance,
        properties=(Property(name="age", value="30"),),
    )
    b = build_node(id="alice", label="person", provenance=provenance)
    assert a != b


def test_node_is_hashable() -> None:
    node = build_node(id="alice", label="person", provenance=_prov())
    assert hash(node) == hash(node)


def test_node_usable_in_a_set() -> None:
    provenance = _prov()
    assert (
        len(
            {
                build_node(id="alice", label="person", provenance=provenance),
                build_node(id="alice", label="person", provenance=provenance),
            }
        )
        == 1
    )


def test_node_is_frozen() -> None:
    node = build_node(id="alice", label="person", provenance=_prov())
    with pytest.raises(AttributeError):
        node.label = "robot"  # type: ignore[misc]


def test_node_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        Node("alice", "person", (), _prov())  # type: ignore[misc]


def test_node_pickle_round_trip() -> None:
    node = build_node(
        id="alice",
        label="person",
        provenance=_prov(),
        properties=(Property(name="age", value="30"),),
    )
    restored = pickle.loads(pickle.dumps(node))
    assert restored == node
