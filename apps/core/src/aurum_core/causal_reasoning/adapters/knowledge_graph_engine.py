"""One-directional bridge from `aurum_core.knowledge_graph_engine`'s
own `Graph` into this package's `CausalModel` (`docs/80` §20,
ADR-0064). `knowledge_graph_engine` does not import `causal_reasoning`
back -- removing this file would not break it in any way. Mirrors
`domain_models.adapters.research_intelligence`'s identical
one-directional-adapter shape (Milestone 59/61).

`Node.id`/`Edge.id` are already stable, caller-assigned identities
(`knowledge_graph_engine.nodes.Node`'s own docstring) and are reused
directly as `Cause.id`/`CausalRelation.id` here -- never re-derived,
unlike `adapters/symbolic_reasoning.py`, whose upstream types carry no
native string id of their own.

Carries only structure (label, mechanism) -- an `Edge`'s own
`attributes`, if a caller happened to attach something probability- or
confidence-shaped, are never read here, consistent with this package's
own no-probabilistic-branching discipline throughout.
"""

from aurum_core.causal_reasoning.entities import Cause, as_effect
from aurum_core.causal_reasoning.model import CausalModel, build_causal_model
from aurum_core.causal_reasoning.relations import build_causal_relation
from aurum_core.knowledge_graph_engine.graph import Graph
from aurum_core.knowledge_graph_engine.nodes import Node


class UnresolvedNodeError(ValueError):
    """Raised only if `graph` itself is internally inconsistent --
    `Graph.__post_init__` already guarantees every `Edge`'s own
    `source_id`/`target_id` resolves to a known `Node`, so this should
    be unreachable for any `graph` that was legally constructed."""


def node_to_cause(node: Node) -> Cause:
    """`docs/80` §20. A `Node` reused, unmodified in identity, as a
    `Cause` -- `Cause`/`Effect` are positionally distinguished only
    (`entities.py`), so the same value doubles as either depending on
    which side of a `CausalRelation` it lands in."""
    return Cause(id=node.id, label=node.label)


def _require_node(graph: Graph, node_id: str) -> Node:
    node = graph.node_by_id(node_id)
    if node is None:
        raise UnresolvedNodeError(f"graph has no node {node_id!r}")
    return node


def graph_to_causal_model(graph: Graph) -> CausalModel:
    """`docs/80` §20. Converts a full `Graph` into a `CausalModel`:
    every `Node` becomes one entity, every `Edge` becomes one
    `CausalRelation` between its own connected nodes'
    `node_to_cause`-derived values, with `relationship.name` as
    `mechanism`."""
    entities = tuple(node_to_cause(node) for node in graph.nodes)
    relations = tuple(
        build_causal_relation(
            id=edge.id,
            cause=node_to_cause(_require_node(graph, edge.source_id)),
            effect=as_effect(node_to_cause(_require_node(graph, edge.target_id))),
            mechanism=edge.relationship.name,
        )
        for edge in graph.edges
    )
    return build_causal_model(entities=entities, relations=relations)
