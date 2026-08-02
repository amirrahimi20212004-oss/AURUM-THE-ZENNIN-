"""`GraphStore`/`KnowledgeStore` (`docs/79` §17, ADR-0063) -- the
Protocol storage seam and its one concrete implementation."""

from datetime import UTC, datetime, timedelta

import pytest

from aurum_core.knowledge_graph_engine.graph import build_graph
from aurum_core.knowledge_graph_engine.nodes import Node, build_node
from aurum_core.knowledge_graph_engine.provenance import Provenance, build_provenance
from aurum_core.knowledge_graph_engine.store import (
    GraphStore,
    KnowledgeStore,
    build_knowledge_store,
)

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _prov() -> Provenance:
    return build_provenance(origin="test", created_at=NOW, source_id="test")


def _node(node_id: str) -> Node:
    return build_node(id=node_id, label="n", provenance=_prov())


ALICE = _node("alice")
BOB = _node("bob")
GRAPH_V1 = build_graph(nodes=[ALICE])
GRAPH_V2 = build_graph(nodes=[ALICE, BOB])


# --- empty store -------------------------------------------------------------------------


def test_build_knowledge_store_is_empty() -> None:
    store = build_knowledge_store()
    assert store.current_graph() == build_graph()
    assert store.versions() == ()


# --- commit --------------------------------------------------------------------------------


def test_commit_returns_a_new_store() -> None:
    store = build_knowledge_store()
    updated = store.commit(
        GRAPH_V1, version_id="v1", created_at=NOW, description="initial"
    )
    assert updated is not store


def test_commit_does_not_mutate_the_original() -> None:
    store = build_knowledge_store()
    store.commit(GRAPH_V1, version_id="v1", created_at=NOW, description="initial")
    assert store.current_graph() == build_graph()


def test_commit_updates_current_graph() -> None:
    store = build_knowledge_store().commit(
        GRAPH_V1, version_id="v1", created_at=NOW, description="initial"
    )
    assert store.current_graph() == GRAPH_V1


def test_commit_appends_to_versions() -> None:
    store = (
        build_knowledge_store()
        .commit(GRAPH_V1, version_id="v1", created_at=NOW, description="initial")
        .commit(
            GRAPH_V2,
            version_id="v2",
            created_at=NOW + timedelta(days=1),
            description="added bob",
        )
    )
    assert [v.version_id for v in store.versions()] == ["v1", "v2"]


# --- graph_at ----------------------------------------------------------------------------


def test_graph_at_returns_the_historical_graph() -> None:
    store = (
        build_knowledge_store()
        .commit(GRAPH_V1, version_id="v1", created_at=NOW, description="initial")
        .commit(
            GRAPH_V2,
            version_id="v2",
            created_at=NOW + timedelta(days=1),
            description="added bob",
        )
    )
    assert store.graph_at("v1") == GRAPH_V1
    assert store.graph_at("v2") == GRAPH_V2


def test_graph_at_unknown_version_raises() -> None:
    store = build_knowledge_store()
    with pytest.raises(ValueError, match="v1"):
        store.graph_at("v1")


# --- equality, hashing, dataclass shape -----------------------------------------------------


def test_knowledge_store_equality_by_value() -> None:
    a = build_knowledge_store().commit(
        GRAPH_V1, version_id="v1", created_at=NOW, description="d"
    )
    b = build_knowledge_store().commit(
        GRAPH_V1, version_id="v1", created_at=NOW, description="d"
    )
    assert a == b


def test_knowledge_store_is_hashable() -> None:
    store = build_knowledge_store().commit(
        GRAPH_V1, version_id="v1", created_at=NOW, description="d"
    )
    assert hash(store) == hash(store)


def test_knowledge_store_is_frozen() -> None:
    store = build_knowledge_store()
    with pytest.raises(AttributeError):
        store.history = build_knowledge_store().history  # type: ignore[misc]


def test_knowledge_store_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        KnowledgeStore(build_knowledge_store().history)  # type: ignore[misc]


# --- GraphStore Protocol conformance ----------------------------------------------------------


def test_knowledge_store_conforms_to_graph_store_structurally() -> None:
    store: GraphStore = build_knowledge_store().commit(
        GRAPH_V1, version_id="v1", created_at=NOW, description="d"
    )
    assert store.current_graph() == GRAPH_V1
    assert [v.version_id for v in store.versions()] == ["v1"]
    assert store.graph_at("v1") == GRAPH_V1


class _FakeGraphStore:
    """A minimal, independent `GraphStore` implementation -- proof
    that consumers depending on the Protocol (not `KnowledgeStore`)
    can be satisfied by any conforming type, "concrete implementations
    must remain replaceable" (the milestone's own words)."""

    def current_graph(self) -> object:
        return GRAPH_V1

    def versions(self) -> tuple[object, ...]:
        return ()

    def graph_at(self, version_id: str) -> object:
        return GRAPH_V1


def test_a_non_knowledge_store_type_satisfies_the_protocol() -> None:
    fake: GraphStore = _FakeGraphStore()  # type: ignore[assignment]
    assert fake.current_graph() == GRAPH_V1


def test_fake_graph_store_is_not_a_knowledge_store() -> None:
    fake = _FakeGraphStore()
    assert not isinstance(fake, KnowledgeStore)
