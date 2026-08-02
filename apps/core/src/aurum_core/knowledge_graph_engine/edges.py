"""`Edge` (`docs/79` §8, ADR-0063) -- a directed connection between two
`Node`s, typed by a `Relationship`, carrying its own `Attribute`s and
`Provenance`. `source_id`/`target_id` reference `Node.id` values --
`Edge` itself does not hold the `Node`s, only their ids, the same
"reference by id, not by embedding" shape `Fact`/`Relation` in
`aurum_core.symbolic_reasoning` never needed (there, terms *are* their
own identity) but a mutable-graph model does: two `Edge`s naming the
same `source_id` must see the *same* node, not two independent copies.
Referential integrity (`source_id`/`target_id` actually resolve to a
known `Node`) is enforced by `Graph`, not by `Edge` in isolation --
`Edge` has no way to see the rest of the graph.
"""

from dataclasses import dataclass

from aurum_core.knowledge_graph_engine.properties import Attribute, attributes_by_name
from aurum_core.knowledge_graph_engine.provenance import Provenance
from aurum_core.knowledge_graph_engine.relationships import Relationship


class InvalidEdgeError(ValueError):
    """Raised when a caller-supplied `Edge` is internally inconsistent
    -- never silently repaired. Covers an empty `id`/`source_id`/
    `target_id` and a duplicate attribute name. Does **not** cover
    referential integrity against a `Graph`'s own nodes -- that is
    `Graph`'s own responsibility, since `Edge` alone cannot see them."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Edge:
    """One directed, typed connection between two nodes. `id` is the
    edge's own stable identity, independent of `source_id`/
    `target_id`/`relationship` -- two edges may connect the same pair
    of nodes with the same relationship type and still be two distinct
    edges (e.g. two separately-provenanced assertions of the same
    claim)."""

    id: str
    relationship: Relationship
    source_id: str
    target_id: str
    attributes: tuple[Attribute, ...]
    provenance: Provenance

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise InvalidEdgeError("Edge id must not be empty")
        if not self.source_id.strip():
            raise InvalidEdgeError("Edge source_id must not be empty")
        if not self.target_id.strip():
            raise InvalidEdgeError("Edge target_id must not be empty")
        by_name = attributes_by_name(self.attributes)
        if len(by_name) != len(self.attributes):
            raise InvalidEdgeError(
                f"Edge {self.id!r} has more than one Attribute with the same name"
            )

    def attribute_value(self, name: str) -> str | None:
        """`docs/79` §8. The value of the attribute named `name`, or
        `None` if this edge carries no such attribute."""
        for attribute in self.attributes:
            if attribute.name == name:
                return attribute.value
        return None

    def with_attribute(self, attribute: Attribute) -> "Edge":
        """`docs/79` §8. A new `Edge`, identical to `self` except
        `attribute` is added (or replaces any existing attribute of
        the same name) -- `self` is untouched."""
        remaining = tuple(a for a in self.attributes if a.name != attribute.name)
        return Edge(
            id=self.id,
            relationship=self.relationship,
            source_id=self.source_id,
            target_id=self.target_id,
            attributes=(*remaining, attribute),
            provenance=self.provenance,
        )

    def is_self_loop(self) -> bool:
        """`docs/79` §8. `True` when `source_id == target_id` -- a
        node related to itself. Structurally legal; several traversal
        algorithms (cycle detection especially) must handle this as
        the smallest possible cycle, not a special-cased error."""
        return self.source_id == self.target_id


def edge_sort_key(edge: Edge) -> str:
    """`docs/79` §8. The canonical order `Edge` sequences are iterated
    in -- `id`, the one field guaranteed unique within a `Graph`."""
    return edge.id


def build_edge(
    *,
    id: str,
    relationship: Relationship,
    source_id: str,
    target_id: str,
    provenance: Provenance,
    attributes: tuple[Attribute, ...] = (),
) -> Edge:
    """`docs/79` §8. The one constructor every caller should use --
    validates id/source_id/target_id/attribute-uniqueness in one step."""
    return Edge(
        id=id,
        relationship=relationship,
        source_id=source_id,
        target_id=target_id,
        attributes=attributes,
        provenance=provenance,
    )
