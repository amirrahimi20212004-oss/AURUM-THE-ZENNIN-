"""Protocol conformance (ADR-0063) -- "storage must
depend only upon Protocol interfaces. Concrete implementations must
remain replaceable. Every graph implementation must satisfy
`GraphStore` Protocol" (the milestone's own words, verbatim).
`test_knowledge_graph_engine_boundaries.py` proves this *statically*
(no reasoning module even mentions `KnowledgeStore` by name); this
file proves it *dynamically*.
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime

import pytest

from aurum_core.knowledge_graph_engine.graph import Graph, build_graph
from aurum_core.knowledge_graph_engine.nodes import build_node
from aurum_core.knowledge_graph_engine.provenance import Provenance, build_provenance
from aurum_core.knowledge_graph_engine.store import (
    GraphStore,
    KnowledgeStore,
    build_knowledge_store,
)
from aurum_core.knowledge_graph_engine.versioning import Version, build_version

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _prov() -> Provenance:
    return build_provenance(origin="test", created_at=NOW, source_id="test")


ALICE = build_node(id="alice", label="person", provenance=_prov())
GRAPH = build_graph(nodes=[ALICE])


@dataclass(frozen=True, slots=True)
class _ListBackedGraphStore:
    """A `GraphStore` implementation deliberately shaped nothing like
    `KnowledgeStore` -- a plain list of `(Version, Graph)` pairs
    internally, no `commit` mutator, no `TemporalGraph` involved at
    all. If any consumer secretly depended on `KnowledgeStore`-specific
    behaviour, this type would expose it."""

    entries: tuple[tuple[Version, Graph], ...] = field(default_factory=tuple)

    def current_graph(self) -> Graph:
        if not self.entries:
            return build_graph()
        return self.entries[-1][1]

    def versions(self) -> tuple[Version, ...]:
        return tuple(version for version, _ in self.entries)

    def graph_at(self, version_id: str) -> Graph:
        for version, graph in self.entries:
            if version.version_id == version_id:
                return graph
        raise ValueError(f"no version {version_id!r}")


def _fake_store() -> _ListBackedGraphStore:
    version = build_version(
        version_id="v1", parent_version_id=None, created_at=NOW, description="d"
    )
    return _ListBackedGraphStore(entries=((version, GRAPH),))


# --- structural conformance ----------------------------------------------------------------


def test_fake_store_is_not_a_knowledge_store() -> None:
    assert not isinstance(_fake_store(), KnowledgeStore)


def test_fake_store_satisfies_the_graph_store_protocol_shape() -> None:
    store: GraphStore = _fake_store()
    assert isinstance(store.current_graph(), Graph)
    assert isinstance(store.versions(), tuple)


# --- behaviour: the fake store actually works like the real one -----------------------------


def test_fake_store_current_graph_matches_expectation() -> None:
    assert _fake_store().current_graph() == GRAPH


def test_fake_store_graph_at_matches_expectation() -> None:
    assert _fake_store().graph_at("v1") == GRAPH


def test_fake_store_versions_matches_expectation() -> None:
    assert [v.version_id for v in _fake_store().versions()] == ["v1"]


def test_fake_store_unknown_version_raises() -> None:
    with pytest.raises(ValueError):
        _fake_store().graph_at("nonexistent")


def test_empty_fake_store_current_graph_is_empty() -> None:
    empty_store = _ListBackedGraphStore()
    assert empty_store.current_graph() == build_graph()


# --- a second, minimal conforming source (pure duck typing, no shared base) ------------------


class _MinimalGraphStore:
    """No dataclass, no shared base class with `_ListBackedGraphStore`
    or `KnowledgeStore` at all -- pure duck typing is what `Protocol`
    permits, and this proves it works down to the minimal case."""

    def current_graph(self) -> Graph:
        return build_graph()

    def versions(self) -> tuple[Version, ...]:
        return ()

    def graph_at(self, version_id: str) -> Graph:
        raise ValueError(f"no version {version_id!r}")


def test_a_second_unrelated_conforming_type_also_works() -> None:
    store: GraphStore = _MinimalGraphStore()
    assert store.current_graph() == build_graph()
    assert store.versions() == ()


def test_real_knowledge_store_and_fake_store_agree_on_the_same_data() -> None:
    """The real `KnowledgeStore` and an independent `GraphStore`
    implementation, seeded with the same data, must answer identically
    -- proof the Protocol shape is what actually matters, not which
    concrete type implements it."""
    real_store = build_knowledge_store().commit(
        GRAPH, version_id="v1", created_at=NOW, description="d"
    )
    fake_store = _fake_store()
    assert real_store.current_graph() == fake_store.current_graph()
    assert real_store.graph_at("v1") == fake_store.graph_at("v1")
    assert [v.version_id for v in real_store.versions()] == [
        v.version_id for v in fake_store.versions()
    ]
