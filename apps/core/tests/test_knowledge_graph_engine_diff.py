"""`GraphDiff` (`docs/79` §15, ADR-0063) -- the deterministic
difference between two graphs, and its exact inverse."""

from datetime import UTC, datetime

import pytest

from aurum_core.knowledge_graph_engine.diff import GraphDiff, apply_diff, diff_graphs
from aurum_core.knowledge_graph_engine.edges import build_edge
from aurum_core.knowledge_graph_engine.graph import build_graph
from aurum_core.knowledge_graph_engine.nodes import Node, build_node
from aurum_core.knowledge_graph_engine.properties import Attribute, Property
from aurum_core.knowledge_graph_engine.provenance import Provenance, build_provenance
from aurum_core.knowledge_graph_engine.relationships import build_relationship

NOW = datetime(2026, 1, 1, tzinfo=UTC)
REL = build_relationship("r")


def _prov() -> Provenance:
    return build_provenance(origin="test", created_at=NOW, source_id="test")


def _node(node_id: str, **props: str) -> Node:
    properties = tuple(Property(name=k, value=v) for k, v in props.items())
    return build_node(id=node_id, label="n", provenance=_prov(), properties=properties)


ALICE = _node("alice", age="30")
BOB = _node("bob")
CAROL = _node("carol")
EDGE_AB = build_edge(
    id="e1", relationship=REL, source_id="alice", target_id="bob", provenance=_prov()
)
EDGE_BC = build_edge(
    id="e2", relationship=REL, source_id="bob", target_id="carol", provenance=_prov()
)


# --- diff_graphs: nodes --------------------------------------------------------------------


def test_diff_identical_graphs_is_empty() -> None:
    graph = build_graph(nodes=[ALICE, BOB])
    diff = diff_graphs(graph, graph)
    assert diff.is_empty()


def test_diff_detects_an_added_node() -> None:
    old = build_graph(nodes=[ALICE])
    new = build_graph(nodes=[ALICE, BOB])
    diff = diff_graphs(old, new)
    assert diff.added_nodes == (BOB,)
    assert diff.removed_nodes == ()
    assert diff.changed_nodes == ()


def test_diff_detects_a_removed_node() -> None:
    old = build_graph(nodes=[ALICE, BOB])
    new = build_graph(nodes=[ALICE])
    diff = diff_graphs(old, new)
    assert diff.removed_nodes == (BOB,)
    assert diff.added_nodes == ()


def test_diff_detects_a_changed_node() -> None:
    alice_v2 = ALICE.with_property(Property(name="age", value="31"))
    old = build_graph(nodes=[ALICE])
    new = build_graph(nodes=[alice_v2])
    diff = diff_graphs(old, new)
    assert diff.changed_nodes == ((ALICE, alice_v2),)
    assert diff.added_nodes == ()
    assert diff.removed_nodes == ()


def test_diff_unchanged_node_not_reported() -> None:
    old = build_graph(nodes=[ALICE, BOB])
    new = build_graph(nodes=[ALICE, BOB])
    diff = diff_graphs(old, new)
    assert diff.changed_nodes == ()


def test_diff_multiple_added_nodes_are_canonically_ordered() -> None:
    old = build_graph(nodes=[])
    new = build_graph(nodes=[CAROL, ALICE, BOB])
    diff = diff_graphs(old, new)
    assert [n.id for n in diff.added_nodes] == ["alice", "bob", "carol"]


# --- diff_graphs: edges --------------------------------------------------------------------


def test_diff_detects_an_added_edge() -> None:
    old = build_graph(nodes=[ALICE, BOB])
    new = build_graph(nodes=[ALICE, BOB], edges=[EDGE_AB])
    diff = diff_graphs(old, new)
    assert diff.added_edges == (EDGE_AB,)


def test_diff_detects_a_removed_edge() -> None:
    old = build_graph(nodes=[ALICE, BOB], edges=[EDGE_AB])
    new = build_graph(nodes=[ALICE, BOB])
    diff = diff_graphs(old, new)
    assert diff.removed_edges == (EDGE_AB,)


def test_diff_detects_a_changed_edge() -> None:
    edge_v2 = EDGE_AB.with_attribute(Attribute(name="since", value="2020"))
    old = build_graph(nodes=[ALICE, BOB], edges=[EDGE_AB])
    new = build_graph(nodes=[ALICE, BOB], edges=[edge_v2])
    diff = diff_graphs(old, new)
    assert diff.changed_edges == ((EDGE_AB, edge_v2),)


def test_diff_a_node_removal_also_removes_its_edges() -> None:
    old = build_graph(nodes=[ALICE, BOB, CAROL], edges=[EDGE_AB, EDGE_BC])
    new = old.without_node("bob")
    diff = diff_graphs(old, new)
    assert set(diff.removed_edges) == {EDGE_AB, EDGE_BC}
    assert diff.removed_nodes == (BOB,)


# --- is_empty --------------------------------------------------------------------------------


def test_is_empty_true_for_no_changes() -> None:
    diff = GraphDiff(
        added_nodes=(),
        removed_nodes=(),
        changed_nodes=(),
        added_edges=(),
        removed_edges=(),
        changed_edges=(),
    )
    assert diff.is_empty() is True


def test_is_empty_false_with_only_an_added_node() -> None:
    diff = GraphDiff(
        added_nodes=(ALICE,),
        removed_nodes=(),
        changed_nodes=(),
        added_edges=(),
        removed_edges=(),
        changed_edges=(),
    )
    assert diff.is_empty() is False


def test_is_empty_false_with_only_a_changed_edge() -> None:
    diff = GraphDiff(
        added_nodes=(),
        removed_nodes=(),
        changed_nodes=(),
        added_edges=(),
        removed_edges=(),
        changed_edges=((EDGE_AB, EDGE_AB),),
    )
    assert diff.is_empty() is False


# --- apply_diff: exact inverse ----------------------------------------------------------------


def test_apply_diff_reconstructs_added_node() -> None:
    old = build_graph(nodes=[ALICE])
    new = build_graph(nodes=[ALICE, BOB])
    diff = diff_graphs(old, new)
    assert apply_diff(old, diff) == new


def test_apply_diff_reconstructs_removed_node() -> None:
    old = build_graph(nodes=[ALICE, BOB])
    new = build_graph(nodes=[ALICE])
    diff = diff_graphs(old, new)
    assert apply_diff(old, diff) == new


def test_apply_diff_reconstructs_changed_node() -> None:
    alice_v2 = ALICE.with_property(Property(name="age", value="31"))
    old = build_graph(nodes=[ALICE])
    new = build_graph(nodes=[alice_v2])
    diff = diff_graphs(old, new)
    assert apply_diff(old, diff) == new


def test_apply_diff_reconstructs_a_complex_change() -> None:
    """Remove bob (and its edge), add carol, keep alice -- several
    kinds of change in one diff."""
    old = build_graph(nodes=[ALICE, BOB], edges=[EDGE_AB])
    new = build_graph(nodes=[ALICE, CAROL])
    diff = diff_graphs(old, new)
    assert apply_diff(old, diff) == new


def test_apply_diff_on_empty_diff_is_a_no_op() -> None:
    graph = build_graph(nodes=[ALICE, BOB], edges=[EDGE_AB])
    diff = diff_graphs(graph, graph)
    assert apply_diff(graph, diff) == graph


def test_diff_apply_diff_round_trip_is_the_identity_for_random_like_changes() -> None:
    old = build_graph(nodes=[ALICE, BOB, CAROL], edges=[EDGE_AB, EDGE_BC])
    new = old.without_node("bob").with_node(_node("dana"))
    diff = diff_graphs(old, new)
    assert apply_diff(old, diff) == new


def test_apply_diff_is_deterministic() -> None:
    old = build_graph(nodes=[ALICE])
    new = build_graph(nodes=[ALICE, BOB])
    diff = diff_graphs(old, new)
    assert apply_diff(old, diff) == apply_diff(old, diff)


# --- equality, hashing, dataclass shape -----------------------------------------------------


def test_graph_diff_equality_by_value() -> None:
    old = build_graph(nodes=[ALICE])
    new = build_graph(nodes=[ALICE, BOB])
    assert diff_graphs(old, new) == diff_graphs(old, new)


def test_graph_diff_is_hashable() -> None:
    old = build_graph(nodes=[ALICE])
    new = build_graph(nodes=[ALICE, BOB])
    diff = diff_graphs(old, new)
    assert hash(diff) == hash(diff)


def test_graph_diff_is_frozen() -> None:
    old = build_graph(nodes=[ALICE])
    new = build_graph(nodes=[ALICE, BOB])
    diff = diff_graphs(old, new)
    with pytest.raises(AttributeError):
        diff.added_nodes = ()  # type: ignore[misc]
