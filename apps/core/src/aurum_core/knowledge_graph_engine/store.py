"""`GraphStore`/`KnowledgeStore` (`docs/79` §17, ADR-0063) -- "storage
must depend only upon Protocol interfaces. Concrete implementations
must remain replaceable. Every graph implementation must satisfy
`GraphStore` Protocol" (the milestone's own words, verbatim). Every
downstream package (Symbolic Reasoning, Domain Model Engine,
Hypothesis Generation) that consumes graph storage is expected to
depend on `GraphStore`, never on the concrete `KnowledgeStore` --
proved in this package's own boundary tests the same way `aurum_core.
symbolic_reasoning.knowledge_base.KnowledgeSource` is proved (Milestone
60): no reasoning-facing module in this package even mentions
`KnowledgeStore` by name.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from aurum_core.knowledge_graph_engine.graph import Graph
from aurum_core.knowledge_graph_engine.temporal import (
    TemporalGraph,
    build_temporal_graph,
)
from aurum_core.knowledge_graph_engine.versioning import Version


class GraphStore(Protocol):
    """What every consumer of graph storage is allowed to depend on:
    the current graph, its full version history, and the ability to
    reconstruct any historical version by id. `KnowledgeStore` below
    is the only implementation this package ships, but nothing
    requires it to be the only one that will ever exist."""

    def current_graph(self) -> Graph:
        """The graph at the most recent committed version."""

    def versions(self) -> tuple[Version, ...]:
        """Every version committed, oldest first."""

    def graph_at(self, version_id: str) -> Graph:
        """The graph exactly as it was at `version_id`."""


@dataclass(frozen=True, slots=True, kw_only=True)
class KnowledgeStore:
    """The concrete, immutable `GraphStore` -- wraps one
    `TemporalGraph`. `commit` returns a *new* `KnowledgeStore`, `self`
    untouched, the same immutability discipline every other mutator in
    this package follows."""

    history: TemporalGraph

    def current_graph(self) -> Graph:
        return self.history.current()

    def versions(self) -> tuple[Version, ...]:
        return self.history.versions()

    def graph_at(self, version_id: str) -> Graph:
        return self.history.at(version_id)

    def commit(
        self, graph: Graph, *, version_id: str, created_at: datetime, description: str
    ) -> "KnowledgeStore":
        """`docs/79` §17. A new `KnowledgeStore` whose history has
        `graph` committed as one more version -- `self` is untouched."""
        return KnowledgeStore(
            history=self.history.commit(
                graph,
                version_id=version_id,
                created_at=created_at,
                description=description,
            )
        )


def build_knowledge_store() -> KnowledgeStore:
    """`docs/79` §17. The one constructor every caller should use --
    an empty store, ready for its first `commit`."""
    return KnowledgeStore(history=build_temporal_graph())
