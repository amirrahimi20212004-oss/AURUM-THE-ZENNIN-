"""`Node` (`docs/79` §6, ADR-0063) -- one entity or concept in the
graph. Domain-agnostic by construction: `label` (what kind of thing
this is -- `"concept"`, `"entity"`, `"claim"`, anything a caller
names) is an open string, never a closed ontology.
"""

from dataclasses import dataclass

from aurum_core.knowledge_graph_engine.properties import Property, properties_by_name
from aurum_core.knowledge_graph_engine.provenance import Provenance


class InvalidNodeError(ValueError):
    """Raised when a caller-supplied `Node` is internally inconsistent
    -- never silently repaired. Covers an empty `id`/`label` and a
    duplicate property name."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Node:
    """One graph entity. `id` is the caller-assigned, stable identity
    "entity identity resolution" operates over -- two `Node`s with the
    same `id` are the *same* node at different points in its own
    history, never two coexisting facts about it (unlike `Fact` in
    `aurum_core.symbolic_reasoning`, whose identity *is* its content).
    `properties` is validated to carry at most one `Property` per
    name -- genuine key-value data, not an append-only log."""

    id: str
    label: str
    properties: tuple[Property, ...]
    provenance: Provenance

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise InvalidNodeError("Node id must not be empty")
        if not self.label.strip():
            raise InvalidNodeError("Node label must not be empty")
        by_name = properties_by_name(self.properties)
        if len(by_name) != len(self.properties):
            raise InvalidNodeError(
                f"Node {self.id!r} has more than one Property with the same name"
            )

    def property_value(self, name: str) -> str | None:
        """`docs/79` §6. The value of the property named `name`, or
        `None` if this node carries no such property."""
        for prop in self.properties:
            if prop.name == name:
                return prop.value
        return None

    def with_property(self, prop: Property) -> "Node":
        """`docs/79` §6. A new `Node`, identical to `self` except
        `prop` is added (or replaces any existing property of the same
        name) -- `self` is untouched. This is a "property update"
        (the milestone's own testing category): a `Node`'s own
        properties are immutable, updating one produces a new `Node`
        value, never a mutation."""
        remaining = tuple(p for p in self.properties if p.name != prop.name)
        return Node(
            id=self.id,
            label=self.label,
            properties=(*remaining, prop),
            provenance=self.provenance,
        )

    def without_property(self, name: str) -> "Node":
        """`docs/79` §6. A new `Node` with the property named `name`
        removed, if present -- a no-op (still a new object) if absent."""
        remaining = tuple(p for p in self.properties if p.name != name)
        return Node(
            id=self.id,
            label=self.label,
            properties=remaining,
            provenance=self.provenance,
        )


def node_sort_key(node: Node) -> str:
    """`docs/79` §6. The canonical order `Node` sequences are iterated
    in -- `id`, the one field guaranteed unique within a `Graph`."""
    return node.id


def build_node(
    *,
    id: str,
    label: str,
    provenance: Provenance,
    properties: tuple[Property, ...] = (),
) -> Node:
    """`docs/79` §6. The one constructor every caller should use --
    validates id/label/property-uniqueness in one step."""
    return Node(id=id, label=label, properties=properties, provenance=provenance)
