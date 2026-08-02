"""`TemporalGraph` (`docs/79` §16, ADR-0063) -- the append-only version
history of one graph's evolution."""

from datetime import UTC, datetime, timedelta

import pytest

from aurum_core.knowledge_graph_engine.graph import build_graph
from aurum_core.knowledge_graph_engine.nodes import Node, build_node
from aurum_core.knowledge_graph_engine.provenance import Provenance, build_provenance
from aurum_core.knowledge_graph_engine.temporal import (
    DuplicateVersionError,
    TemporalGraph,
    UnknownVersionError,
    build_temporal_graph,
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


# --- empty history -------------------------------------------------------------------------


def test_build_temporal_graph_is_empty() -> None:
    history = build_temporal_graph()
    assert history.snapshots == ()


def test_current_on_empty_history_is_an_empty_graph() -> None:
    history = build_temporal_graph()
    assert history.current() == build_graph()


def test_current_version_on_empty_history_is_none() -> None:
    assert build_temporal_graph().current_version() is None


def test_versions_on_empty_history_is_empty() -> None:
    assert build_temporal_graph().versions() == ()


def test_at_on_empty_history_raises() -> None:
    with pytest.raises(UnknownVersionError):
        build_temporal_graph().at("v1")


# --- commit ----------------------------------------------------------------------------------


def test_commit_returns_a_new_temporal_graph() -> None:
    history = build_temporal_graph()
    updated = history.commit(
        GRAPH_V1, version_id="v1", created_at=NOW, description="initial"
    )
    assert updated is not history


def test_commit_does_not_mutate_the_original() -> None:
    history = build_temporal_graph()
    history.commit(GRAPH_V1, version_id="v1", created_at=NOW, description="initial")
    assert history.snapshots == ()


def test_commit_becomes_the_current_graph() -> None:
    history = build_temporal_graph().commit(
        GRAPH_V1, version_id="v1", created_at=NOW, description="initial"
    )
    assert history.current() == GRAPH_V1


def test_commit_first_version_has_no_parent() -> None:
    history = build_temporal_graph().commit(
        GRAPH_V1, version_id="v1", created_at=NOW, description="initial"
    )
    version = history.current_version()
    assert version is not None
    assert version.parent_version_id is None


def test_commit_second_version_parents_the_first() -> None:
    history = (
        build_temporal_graph()
        .commit(GRAPH_V1, version_id="v1", created_at=NOW, description="initial")
        .commit(
            GRAPH_V2,
            version_id="v2",
            created_at=NOW + timedelta(days=1),
            description="added bob",
        )
    )
    version = history.current_version()
    assert version is not None
    assert version.parent_version_id == "v1"


def test_commit_rejects_a_duplicate_version_id() -> None:
    history = build_temporal_graph().commit(
        GRAPH_V1, version_id="v1", created_at=NOW, description="initial"
    )
    with pytest.raises(DuplicateVersionError):
        history.commit(GRAPH_V2, version_id="v1", created_at=NOW, description="dup")


def test_commit_allows_recommitting_an_identical_graph_as_a_new_version() -> None:
    """A no-op content change is still a legitimate new version entry
    (e.g. a timestamped checkpoint)."""
    history = build_temporal_graph().commit(
        GRAPH_V1, version_id="v1", created_at=NOW, description="initial"
    )
    updated = history.commit(
        GRAPH_V1,
        version_id="v2",
        created_at=NOW + timedelta(days=1),
        description="checkpoint",
    )
    assert len(updated.versions()) == 2


# --- at / historical reconstruction -----------------------------------------------------------


def test_at_returns_the_historical_graph() -> None:
    history = (
        build_temporal_graph()
        .commit(GRAPH_V1, version_id="v1", created_at=NOW, description="initial")
        .commit(
            GRAPH_V2,
            version_id="v2",
            created_at=NOW + timedelta(days=1),
            description="added bob",
        )
    )
    assert history.at("v1") == GRAPH_V1
    assert history.at("v2") == GRAPH_V2


def test_at_unknown_version_raises() -> None:
    history = build_temporal_graph().commit(
        GRAPH_V1, version_id="v1", created_at=NOW, description="initial"
    )
    with pytest.raises(UnknownVersionError):
        history.at("nonexistent")


def test_at_remains_queryable_after_further_commits() -> None:
    """Historical versions remain queryable forever, not just the most
    recent."""
    history = build_temporal_graph().commit(
        GRAPH_V1, version_id="v1", created_at=NOW, description="initial"
    )
    for i in range(5):
        history = history.commit(
            build_graph(nodes=[ALICE]),
            version_id=f"v{i + 2}",
            created_at=NOW + timedelta(days=i + 1),
            description="noop",
        )
    assert history.at("v1") == GRAPH_V1


# --- versions ----------------------------------------------------------------------------------


def test_versions_returns_oldest_first() -> None:
    history = (
        build_temporal_graph()
        .commit(GRAPH_V1, version_id="v1", created_at=NOW, description="initial")
        .commit(
            GRAPH_V2,
            version_id="v2",
            created_at=NOW + timedelta(days=1),
            description="added bob",
        )
    )
    assert [v.version_id for v in history.versions()] == ["v1", "v2"]


# --- diff_between ------------------------------------------------------------------------------


def test_diff_between_reflects_the_actual_change() -> None:
    history = (
        build_temporal_graph()
        .commit(GRAPH_V1, version_id="v1", created_at=NOW, description="initial")
        .commit(
            GRAPH_V2,
            version_id="v2",
            created_at=NOW + timedelta(days=1),
            description="added bob",
        )
    )
    diff = history.diff_between("v1", "v2")
    assert diff.added_nodes == (BOB,)


def test_diff_between_unknown_version_raises() -> None:
    history = build_temporal_graph().commit(
        GRAPH_V1, version_id="v1", created_at=NOW, description="initial"
    )
    with pytest.raises(UnknownVersionError):
        history.diff_between("v1", "nonexistent")


def test_diff_between_same_version_is_empty() -> None:
    history = build_temporal_graph().commit(
        GRAPH_V1, version_id="v1", created_at=NOW, description="initial"
    )
    diff = history.diff_between("v1", "v1")
    assert diff.is_empty()


# --- equality, hashing, dataclass shape -----------------------------------------------------


def test_temporal_graph_equality_by_value() -> None:
    a = build_temporal_graph().commit(
        GRAPH_V1, version_id="v1", created_at=NOW, description="d"
    )
    b = build_temporal_graph().commit(
        GRAPH_V1, version_id="v1", created_at=NOW, description="d"
    )
    assert a == b


def test_temporal_graph_is_hashable() -> None:
    history = build_temporal_graph().commit(
        GRAPH_V1, version_id="v1", created_at=NOW, description="d"
    )
    assert hash(history) == hash(history)


def test_temporal_graph_is_frozen() -> None:
    history = build_temporal_graph()
    with pytest.raises(AttributeError):
        history.snapshots = ()  # type: ignore[misc]


def test_temporal_graph_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        TemporalGraph(())  # type: ignore[misc]


def test_temporal_graph_is_deterministic_across_repeated_construction() -> None:
    history1 = (
        build_temporal_graph()
        .commit(GRAPH_V1, version_id="v1", created_at=NOW, description="d")
        .commit(
            GRAPH_V2,
            version_id="v2",
            created_at=NOW + timedelta(days=1),
            description="d",
        )
    )
    history2 = (
        build_temporal_graph()
        .commit(GRAPH_V1, version_id="v1", created_at=NOW, description="d")
        .commit(
            GRAPH_V2,
            version_id="v2",
            created_at=NOW + timedelta(days=1),
            description="d",
        )
    )
    assert history1 == history2
