"""`adapters/knowledge_graph_engine.py` (`docs/80` §20, ADR-0064) --
the one-directional bridge from `knowledge_graph_engine.Graph` into a
`CausalModel`."""

from datetime import UTC, datetime

from aurum_core.causal_reasoning.adapters.knowledge_graph_engine import (
    UnresolvedNodeError,
    graph_to_causal_model,
    node_to_cause,
)
from aurum_core.knowledge_graph_engine import (
    Provenance,
    build_edge,
    build_graph,
    build_node,
    build_provenance,
    build_relationship,
)

_NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _provenance() -> Provenance:
    return build_provenance(origin="test", created_at=_NOW, source_id="src-1")


# --- node_to_cause -------------------------------------------------------------------------


def test_node_to_cause_preserves_id_and_label() -> None:
    node = build_node(id="n1", label="Node One", provenance=_provenance())
    cause = node_to_cause(node)
    assert cause.id == "n1"
    assert cause.label == "Node One"


# --- graph_to_causal_model -------------------------------------------------------------------


def test_graph_to_causal_model_converts_every_node_to_an_entity() -> None:
    prov = _provenance()
    node1 = build_node(id="n1", label="One", provenance=prov)
    node2 = build_node(id="n2", label="Two", provenance=prov)
    graph = build_graph(nodes=(node1, node2))
    model = graph_to_causal_model(graph)
    assert model.has_entity("n1")
    assert model.has_entity("n2")


def test_graph_to_causal_model_converts_every_edge_to_a_relation() -> None:
    prov = _provenance()
    node1 = build_node(id="n1", label="One", provenance=prov)
    node2 = build_node(id="n2", label="Two", provenance=prov)
    edge = build_edge(
        id="e1",
        relationship=build_relationship("causes"),
        source_id="n1",
        target_id="n2",
        provenance=prov,
    )
    graph = build_graph(nodes=(node1, node2), edges=(edge,))
    model = graph_to_causal_model(graph)
    relation = model.relation_by_id("e1")
    assert relation is not None
    assert relation.cause.id == "n1"
    assert relation.effect.id == "n2"


def test_graph_to_causal_model_relation_mechanism_is_the_relationship_name() -> None:
    prov = _provenance()
    node1 = build_node(id="n1", label="One", provenance=prov)
    node2 = build_node(id="n2", label="Two", provenance=prov)
    edge = build_edge(
        id="e1",
        relationship=build_relationship("triggers"),
        source_id="n1",
        target_id="n2",
        provenance=prov,
    )
    graph = build_graph(nodes=(node1, node2), edges=(edge,))
    model = graph_to_causal_model(graph)
    relation = model.relation_by_id("e1")
    assert relation is not None
    assert relation.mechanism == "triggers"


def test_graph_to_causal_model_preserves_node_labels_on_both_sides() -> None:
    prov = _provenance()
    node1 = build_node(id="n1", label="Rain", provenance=prov)
    node2 = build_node(id="n2", label="Wet Ground", provenance=prov)
    edge = build_edge(
        id="e1",
        relationship=build_relationship("causes"),
        source_id="n1",
        target_id="n2",
        provenance=prov,
    )
    graph = build_graph(nodes=(node1, node2), edges=(edge,))
    model = graph_to_causal_model(graph)
    relation = model.relation_by_id("e1")
    assert relation is not None
    assert relation.cause.label == "Rain"
    assert relation.effect.label == "Wet Ground"


def test_graph_to_causal_model_of_an_empty_graph_is_an_empty_model() -> None:
    model = graph_to_causal_model(build_graph())
    assert model.entities == ()
    assert model.relations == ()


def test_graph_to_causal_model_preserves_relation_id() -> None:
    prov = _provenance()
    node1 = build_node(id="n1", label="One", provenance=prov)
    node2 = build_node(id="n2", label="Two", provenance=prov)
    edge = build_edge(
        id="edge-42",
        relationship=build_relationship("m"),
        source_id="n1",
        target_id="n2",
        provenance=prov,
    )
    graph = build_graph(nodes=(node1, node2), edges=(edge,))
    model = graph_to_causal_model(graph)
    assert model.has_relation("edge-42")


def test_graph_to_causal_model_never_reads_edge_attributes_as_assumptions() -> None:
    """No `assumption_ids` linkage is invented -- the bridge carries
    only structure."""
    prov = _provenance()
    node1 = build_node(id="n1", label="One", provenance=prov)
    node2 = build_node(id="n2", label="Two", provenance=prov)
    edge = build_edge(
        id="e1",
        relationship=build_relationship("m"),
        source_id="n1",
        target_id="n2",
        provenance=prov,
    )
    graph = build_graph(nodes=(node1, node2), edges=(edge,))
    model = graph_to_causal_model(graph)
    relation = model.relation_by_id("e1")
    assert relation is not None
    assert relation.assumption_ids == ()
    assert model.assumptions == ()


def test_graph_to_causal_model_is_deterministic() -> None:
    prov = _provenance()
    node1 = build_node(id="n1", label="One", provenance=prov)
    graph = build_graph(nodes=(node1,))
    assert graph_to_causal_model(graph) == graph_to_causal_model(graph)


def test_graph_to_causal_model_supports_causal_reasoning_algorithms_afterward() -> None:
    """The converted model is a genuine, usable `CausalModel` -- not
    just structurally shaped like one."""
    from aurum_core.causal_reasoning.propagation import cause_propagation

    prov = _provenance()
    node1 = build_node(id="n1", label="One", provenance=prov)
    node2 = build_node(id="n2", label="Two", provenance=prov)
    edge = build_edge(
        id="e1",
        relationship=build_relationship("m"),
        source_id="n1",
        target_id="n2",
        provenance=prov,
    )
    graph = build_graph(nodes=(node1, node2), edges=(edge,))
    model = graph_to_causal_model(graph)
    steps = cause_propagation(model, "n1")
    assert [s.effect_id for s in steps] == ["n2"]


def test_unresolved_node_error_is_a_value_error() -> None:
    assert issubclass(UnresolvedNodeError, ValueError)
