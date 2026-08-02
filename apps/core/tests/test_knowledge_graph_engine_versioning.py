"""`Version`/`Snapshot` (`docs/79` §14, ADR-0063) -- one immutable
point in a graph's history, and its full capture."""

import pickle
from datetime import UTC, datetime, timedelta

import pytest

from aurum_core.knowledge_graph_engine.graph import build_graph
from aurum_core.knowledge_graph_engine.versioning import (
    InvalidVersionError,
    Snapshot,
    Version,
    build_snapshot,
    build_version,
    version_sort_key,
)

NOW = datetime(2026, 1, 1, tzinfo=UTC)


# --- Version -------------------------------------------------------------------------------


def test_version_holds_its_fields() -> None:
    version = build_version(
        version_id="v1", parent_version_id=None, created_at=NOW, description="initial"
    )
    assert version.version_id == "v1"
    assert version.parent_version_id is None
    assert version.created_at == NOW
    assert version.description == "initial"


def test_version_accepts_a_parent() -> None:
    version = build_version(
        version_id="v2", parent_version_id="v1", created_at=NOW, description="update"
    )
    assert version.parent_version_id == "v1"


@pytest.mark.parametrize("version_id", ["", " ", "\t"])
def test_version_rejects_blank_version_id(version_id: str) -> None:
    with pytest.raises(InvalidVersionError):
        build_version(
            version_id=version_id,
            parent_version_id=None,
            created_at=NOW,
            description="d",
        )


@pytest.mark.parametrize("parent_version_id", ["", " "])
def test_version_rejects_blank_parent_version_id_when_set(
    parent_version_id: str,
) -> None:
    with pytest.raises(InvalidVersionError):
        build_version(
            version_id="v1",
            parent_version_id=parent_version_id,
            created_at=NOW,
            description="d",
        )


@pytest.mark.parametrize("description", ["", " "])
def test_version_rejects_blank_description(description: str) -> None:
    with pytest.raises(InvalidVersionError):
        build_version(
            version_id="v1",
            parent_version_id=None,
            created_at=NOW,
            description=description,
        )


def test_version_equality_by_value() -> None:
    a = build_version(
        version_id="v1", parent_version_id=None, created_at=NOW, description="d"
    )
    b = build_version(
        version_id="v1", parent_version_id=None, created_at=NOW, description="d"
    )
    assert a == b


def test_version_is_hashable() -> None:
    version = build_version(
        version_id="v1", parent_version_id=None, created_at=NOW, description="d"
    )
    assert hash(version) == hash(version)


def test_version_is_frozen() -> None:
    version = build_version(
        version_id="v1", parent_version_id=None, created_at=NOW, description="d"
    )
    with pytest.raises(AttributeError):
        version.description = "x"  # type: ignore[misc]


def test_version_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        Version("v1", None, NOW, "d")  # type: ignore[misc]


def test_version_pickle_round_trip() -> None:
    version = build_version(
        version_id="v1", parent_version_id="v0", created_at=NOW, description="d"
    )
    assert pickle.loads(pickle.dumps(version)) == version


def test_version_has_no_lt_operator() -> None:
    """`order=True` was deliberately removed -- `parent_version_id` may
    be `None`, and `None < "x"` raises `TypeError` in Python."""
    a = build_version(
        version_id="v1", parent_version_id=None, created_at=NOW, description="d"
    )
    b = build_version(
        version_id="v2", parent_version_id="v1", created_at=NOW, description="d"
    )
    with pytest.raises(TypeError):
        _ = a < b  # type: ignore[operator]


# --- version_sort_key --------------------------------------------------------------------


def test_version_sort_key_orders_by_created_at() -> None:
    earlier = build_version(
        version_id="v1", parent_version_id=None, created_at=NOW, description="d"
    )
    later = build_version(
        version_id="v2",
        parent_version_id="v1",
        created_at=NOW + timedelta(days=1),
        description="d",
    )
    assert version_sort_key(earlier) < version_sort_key(later)


def test_version_sort_key_tie_breaks_by_version_id() -> None:
    a = build_version(
        version_id="a", parent_version_id=None, created_at=NOW, description="d"
    )
    b = build_version(
        version_id="b", parent_version_id=None, created_at=NOW, description="d"
    )
    assert version_sort_key(a) < version_sort_key(b)


def test_versions_sortable_via_version_sort_key_regardless_of_parent() -> None:
    """The exact hazard `version_sort_key` exists to avoid: a bare
    `sorted()` over versions with and without a parent would raise."""
    with_parent = build_version(
        version_id="v2", parent_version_id="v1", created_at=NOW, description="d"
    )
    without_parent = build_version(
        version_id="v1", parent_version_id=None, created_at=NOW, description="d"
    )
    ordered = sorted([with_parent, without_parent], key=version_sort_key)
    assert [v.version_id for v in ordered] == ["v1", "v2"]


def test_version_sort_key_is_deterministic() -> None:
    version = build_version(
        version_id="v1", parent_version_id=None, created_at=NOW, description="d"
    )
    assert version_sort_key(version) == version_sort_key(version)


# --- Snapshot --------------------------------------------------------------------------------


def test_snapshot_holds_version_and_graph() -> None:
    version = build_version(
        version_id="v1", parent_version_id=None, created_at=NOW, description="d"
    )
    graph = build_graph()
    snapshot = build_snapshot(version=version, graph=graph)
    assert snapshot.version == version
    assert snapshot.graph == graph


def test_snapshot_equality_by_value() -> None:
    version = build_version(
        version_id="v1", parent_version_id=None, created_at=NOW, description="d"
    )
    graph = build_graph()
    a = build_snapshot(version=version, graph=graph)
    b = build_snapshot(version=version, graph=graph)
    assert a == b


def test_snapshot_is_hashable() -> None:
    version = build_version(
        version_id="v1", parent_version_id=None, created_at=NOW, description="d"
    )
    snapshot = build_snapshot(version=version, graph=build_graph())
    assert hash(snapshot) == hash(snapshot)


def test_snapshot_is_frozen() -> None:
    version = build_version(
        version_id="v1", parent_version_id=None, created_at=NOW, description="d"
    )
    snapshot = build_snapshot(version=version, graph=build_graph())
    with pytest.raises(AttributeError):
        snapshot.graph = build_graph()  # type: ignore[misc]


def test_snapshot_is_keyword_only() -> None:
    version = build_version(
        version_id="v1", parent_version_id=None, created_at=NOW, description="d"
    )
    with pytest.raises(TypeError):
        Snapshot(version, build_graph())  # type: ignore[misc]


def test_snapshot_pickle_round_trip() -> None:
    version = build_version(
        version_id="v1", parent_version_id=None, created_at=NOW, description="d"
    )
    snapshot = build_snapshot(version=version, graph=build_graph())
    assert pickle.loads(pickle.dumps(snapshot)) == snapshot
