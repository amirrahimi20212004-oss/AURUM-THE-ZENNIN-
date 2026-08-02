"""Regression guards on Milestone 61's Determinism section.

The milestone prohibits randomness, UUID4, clock reads, hidden mutable
state, and nondeterministic ordering. Prose claims about those are
unfalsifiable, so each is checked by walking the AST of every module --
the technique Milestone 54 established and Milestones 55-60 extended.

This package has no seeded procedures at all -- every function is a
pure computation over caller-supplied data (including every
timestamp, via an explicit `created_at`/`merged_at` parameter -- never
`datetime.now()`) with no randomness anywhere.
"""

import ast
import dataclasses
import pathlib
from datetime import UTC, datetime, timedelta

import pytest

import aurum_core.knowledge_graph_engine as kge
from aurum_core.knowledge_graph_engine import (
    Graph,
    build_edge,
    build_graph,
    build_knowledge_store,
    build_node,
    build_provenance,
    build_relationship,
)


def _root() -> pathlib.Path:
    assert kge.__file__ is not None
    return pathlib.Path(kge.__file__).parent


def _tree(path: pathlib.Path) -> ast.AST:
    return ast.parse(path.read_text(), filename=str(path))


def _called_names(tree: ast.AST) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                names.add(node.func.id)
            elif isinstance(node.func, ast.Attribute):
                names.add(node.func.attr)
    return names


def _imported_roots(tree: ast.AST) -> set[str]:
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    return roots


_FILES = sorted(_root().rglob("*.py"))
_IDS = [str(p.relative_to(_root())) for p in _FILES]

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _sample_graph() -> Graph:
    prov = build_provenance(origin="test", created_at=NOW, source_id="test")
    alice = build_node(id="alice", label="person", provenance=prov)
    bob = build_node(id="bob", label="person", provenance=prov)
    carol = build_node(id="carol", label="person", provenance=prov)
    knows = build_relationship("knows")
    edge1 = build_edge(
        id="e1", relationship=knows, source_id="alice", target_id="bob", provenance=prov
    )
    edge2 = build_edge(
        id="e2", relationship=knows, source_id="bob", target_id="carol", provenance=prov
    )
    return build_graph(nodes=[alice, bob, carol], edges=[edge1, edge2])


_GRAPH = _sample_graph()


# --- prohibited: randomness and UUID4 ----------------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_uses_no_bare_randomness(path: pathlib.Path) -> None:
    assert _imported_roots(_tree(path)).isdisjoint({"random", "secrets"}), path.name


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_uses_uuid(path: pathlib.Path) -> None:
    assert "uuid" not in _imported_roots(_tree(path)), path.name


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_mints_an_identifier(path: pathlib.Path) -> None:
    called = _called_names(_tree(path))
    assert "new_id" not in called, path.name
    assert "uuid4" not in called, path.name


# --- prohibited: clock reads ---------------------------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_reads_the_clock(path: pathlib.Path) -> None:
    called = _called_names(_tree(path))
    assert called.isdisjoint({"now", "utcnow", "today", "monotonic", "time"}), path.name


# --- prohibited: hidden mutable state ------------------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_declares_no_mutable_module_level_state(path: pathlib.Path) -> None:
    """This package has no process-wide singleton at all -- a
    `KnowledgeStore`/`TemporalGraph` is caller-owned, never global."""
    tree = _tree(path)
    for node in ast.iter_child_nodes(tree):
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        names = {t.id for t in targets if isinstance(t, ast.Name)}
        if names == {"__all__"}:
            continue
        if isinstance(node.value, (ast.List, ast.Set)):
            raise AssertionError(f"{path.name}: mutable module-level state")


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_uses_no_global_statement(path: pathlib.Path) -> None:
    assert not any(
        isinstance(node, (ast.Global, ast.Nonlocal)) for node in ast.walk(_tree(path))
    ), path.name


def test_every_public_dataclass_is_frozen() -> None:
    for name in kge.__all__:
        obj = getattr(kge, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.frozen, name  # type: ignore[attr-defined]


def test_every_public_dataclass_uses_slots() -> None:
    for name in kge.__all__:
        obj = getattr(kge, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.slots, name  # type: ignore[attr-defined]


def test_every_public_dataclass_is_keyword_only() -> None:
    for name in kge.__all__:
        obj = getattr(kge, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.kw_only, name  # type: ignore[attr-defined]


# --- prohibited: nondeterministic ordering -------------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_iterates_a_set_directly(path: pathlib.Path) -> None:
    for node in ast.walk(_tree(path)):
        if isinstance(node, ast.For) and isinstance(node.iter, (ast.Set, ast.SetComp)):
            raise AssertionError(f"{path.name}: iterating a set directly")


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_uses_float(path: pathlib.Path) -> None:
    """This package reasons over graph structure and open-string
    values, not numbers -- no `Decimal` either, since there is nothing
    quantitative here to compute."""
    assert "float" not in _called_names(_tree(path)), path.name


# --- prohibited: networking, filesystem, machine learning, graph databases -----------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_imports_forbidden_technologies(path: pathlib.Path) -> None:
    banned = {
        "requests",
        "httpx",
        "urllib",
        "socket",
        "aiohttp",
        "sklearn",
        "torch",
        "tensorflow",
        "scipy",
        "numpy",
        "pandas",
        "networkx",
        "neo4j",
        "py2neo",
        "rdflib",
        "openai",
        "anthropic",
    }
    assert _imported_roots(_tree(path)).isdisjoint(banned), path.name


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_opens_a_file(path: pathlib.Path) -> None:
    assert "open" not in _called_names(_tree(path)), path.name


# --- reproducibility, equality, ordering ---------------------------------------------


def test_graph_construction_is_reproducible() -> None:
    assert _sample_graph() == _sample_graph()


def test_graph_equality_is_structural_not_identity() -> None:
    first = _sample_graph()
    second = _sample_graph()
    assert first == second
    assert first is not second


@pytest.mark.parametrize("run", range(10))
def test_repeated_graph_construction_is_stable(run: int) -> None:
    assert _sample_graph() == _sample_graph()
    assert run >= 0


def test_graph_identity_is_independent_of_construction_order() -> None:
    """The same nodes/edges declared in a different order still
    produce the identical `Graph` -- `build_graph` canonically sorts."""
    prov = build_provenance(origin="test", created_at=NOW, source_id="test")
    alice = build_node(id="alice", label="person", provenance=prov)
    bob = build_node(id="bob", label="person", provenance=prov)
    forward = build_graph(nodes=[alice, bob])
    reversed_order = build_graph(nodes=[bob, alice])
    assert forward == reversed_order


def test_knowledge_store_commit_is_deterministic() -> None:
    store = build_knowledge_store()
    committed_a = store.commit(_GRAPH, version_id="v1", created_at=NOW, description="d")
    committed_b = store.commit(_GRAPH, version_id="v1", created_at=NOW, description="d")
    assert committed_a == committed_b


def test_different_timestamps_produce_different_provenance() -> None:
    prov_a = build_provenance(origin="test", created_at=NOW, source_id="test")
    prov_b = build_provenance(
        origin="test", created_at=NOW + timedelta(days=1), source_id="test"
    )
    assert prov_a != prov_b


# --- public interface ------------------------------------------------------------------


@pytest.mark.parametrize("name", sorted(kge.__all__))
def test_every_exported_name_resolves(name: str) -> None:
    assert getattr(kge, name) is not None


def test_all_has_no_duplicates() -> None:
    assert len(set(kge.__all__)) == len(kge.__all__)


def test_no_private_name_is_exported() -> None:
    assert all(not name.startswith("_") for name in kge.__all__)


@pytest.mark.parametrize(
    "name",
    [
        "Node",
        "Edge",
        "Relationship",
        "Property",
        "Attribute",
        "Evidence",
        "Provenance",
        "Citation",
        "Observation",
        "Graph",
        "Subgraph",
        "Snapshot",
        "Version",
        "GraphDiff",
        "Traversal",
        "GraphQuery",
        "GraphIndex",
        "TemporalGraph",
        "KnowledgeStore",
        "GraphStore",
        "bfs",
        "dfs",
        "topological_order",
        "find_cycle",
        "has_cycle",
        "strongly_connected_components",
        "shortest_path",
        "is_reachable",
        "ancestors",
        "descendants",
        "merge_graphs",
        "diff_graphs",
        "apply_diff",
        "extract_subgraph",
        "extract_neighborhood",
        "dependency_closure",
        "dependents_closure",
        "run_query",
        "run_indexed_query",
        "build_graph",
        "build_node",
        "build_edge",
        "build_knowledge_store",
    ],
)
def test_key_entry_point_is_exported(name: str) -> None:
    """One export per Milestone 61 core component the spec names by
    name, plus the operational entry points."""
    assert name in kge.__all__
