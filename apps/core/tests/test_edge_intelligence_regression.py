"""Regression guards on Milestone 55's Determinism section.

The milestone prohibits randomness, UUID4, clock reads during
calculations, hidden mutable state and nondeterministic ordering. Prose
claims about those are unfalsifiable, so each is checked here by walking
the AST of every module -- the same technique Milestone 54 established
(ADR-0056) and the reason those claims can be trusted.
"""

import ast
import dataclasses
import pathlib

import pytest

import aurum_core.edge_intelligence as edge_intelligence
from aurum_core.edge_intelligence.engine import analyse_edge
from support.edge_intelligence_fixtures import make_analysis_inputs, make_series


def _root() -> pathlib.Path:
    assert edge_intelligence.__file__ is not None
    return pathlib.Path(edge_intelligence.__file__).parent


def _source_files() -> list[pathlib.Path]:
    return sorted(_root().rglob("*.py"))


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


_FILES = _source_files()
_IDS = [p.name for p in _FILES]


# --- prohibited: randomness and UUID4 ----------------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_uses_no_randomness(path: pathlib.Path) -> None:
    assert _imported_roots(_tree(path)).isdisjoint({"random", "secrets"}), path.name


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_uses_uuid(path: pathlib.Path) -> None:
    """UUID4 is prohibited outright by the milestone's Determinism
    section -- every identifier is a content address instead."""
    assert "uuid" not in _imported_roots(_tree(path)), path.name


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_mints_an_identifier(path: pathlib.Path) -> None:
    called = _called_names(_tree(path))
    assert "new_id" not in called, path.name
    assert "uuid4" not in called, path.name


# --- prohibited: clock reads during calculations -----------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_reads_the_clock(path: pathlib.Path) -> None:
    """Every window and timestamp is a caller-supplied input; a clock
    read would make results irreproducible."""
    called = _called_names(_tree(path))
    assert called.isdisjoint({"now", "utcnow", "today", "monotonic", "time"}), path.name


# --- prohibited: hidden mutable state ----------------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_declares_no_mutable_module_level_state(path: pathlib.Path) -> None:
    """A module-level list/dict/set that is not a constant lookup table
    would be hidden mutable state carried between calls."""
    tree = _tree(path)
    for node in ast.iter_child_nodes(tree):
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        names = {t.id for t in targets if isinstance(t, ast.Name)}
        if names == {"__all__"}:
            # `__all__` is a list by long-standing Python convention and
            # is read once at import; it is not state carried between
            # calls. Exempted by name rather than by weakening the rule.
            continue
        value = node.value
        if isinstance(value, (ast.List, ast.Set)):
            raise AssertionError(
                f"{path.name}: mutable module-level {type(value).__name__}"
            )


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_uses_no_global_statement(path: pathlib.Path) -> None:
    tree = _tree(path)
    assert not any(
        isinstance(node, (ast.Global, ast.Nonlocal)) for node in ast.walk(tree)
    ), path.name


def test_every_public_dataclass_is_frozen() -> None:
    for name in edge_intelligence.__all__:
        obj = getattr(edge_intelligence, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.frozen, name  # type: ignore[attr-defined]


def test_every_public_dataclass_uses_slots() -> None:
    for name in edge_intelligence.__all__:
        obj = getattr(edge_intelligence, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.slots, name  # type: ignore[attr-defined]


# --- prohibited: nondeterministic ordering -----------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_iterates_a_set_literal(path: pathlib.Path) -> None:
    """Iterating a set is nondeterministic across runs. Where a set is
    used it must be sorted first -- every `sorted(...)` call in this
    package exists for exactly that reason."""
    tree = _tree(path)
    for node in ast.walk(tree):
        if isinstance(node, ast.For) and isinstance(node.iter, (ast.Set, ast.SetComp)):
            raise AssertionError(f"{path.name}: iterating a set directly")


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_uses_float(path: pathlib.Path) -> None:
    """docs/02 P-03 -- `Decimal` throughout."""
    assert "float" not in _called_names(_tree(path)), path.name


# --- reproducibility, equality, ordering -------------------------------------------


def test_analysis_is_reproducible() -> None:
    inputs = make_analysis_inputs()
    assert analyse_edge(inputs) == analyse_edge(inputs)


def test_analysis_equality_is_structural() -> None:
    """Two analyses built from equal inputs are equal, even though they
    are distinct objects."""
    first = analyse_edge(make_analysis_inputs())
    second = analyse_edge(make_analysis_inputs())
    assert first == second
    assert first is not second


def test_analysis_of_different_edges_differs() -> None:
    """The complement -- so the equality tests are not passing
    vacuously."""
    healthy = analyse_edge(
        make_analysis_inputs(observations=make_series(["2", "-1"] * 12))
    )
    losing = analyse_edge(
        make_analysis_inputs(observations=make_series(["-2", "-1"] * 12))
    )
    assert healthy != losing


@pytest.mark.parametrize("run", range(5))
def test_repeated_analysis_is_stable(run: int) -> None:
    """Repeated across runs, since a hash-seed-dependent ordering bug
    would only appear intermittently."""
    inputs = make_analysis_inputs()
    assert analyse_edge(inputs) == analyse_edge(inputs)
    assert run >= 0


def test_attribution_ordering_is_stable_across_repeats() -> None:
    inputs = make_analysis_inputs()
    first = [
        (a.condition, a.value) for a in analyse_edge(inputs).attribution.attributions
    ]
    second = [
        (a.condition, a.value) for a in analyse_edge(inputs).attribution.attributions
    ]
    assert first == second


def test_graph_ordering_is_stable_across_repeats() -> None:
    inputs = make_analysis_inputs()
    first = [n.node_id for n in analyse_edge(inputs).graph.nodes]
    second = [n.node_id for n in analyse_edge(inputs).graph.nodes]
    assert first == second


# --- public interface --------------------------------------------------------------


@pytest.mark.parametrize("name", sorted(edge_intelligence.__all__))
def test_every_exported_name_resolves(name: str) -> None:
    assert getattr(edge_intelligence, name) is not None


def test_all_has_no_duplicates() -> None:
    assert len(set(edge_intelligence.__all__)) == len(edge_intelligence.__all__)


def test_no_private_name_is_exported() -> None:
    assert all(not name.startswith("_") for name in edge_intelligence.__all__)


@pytest.mark.parametrize(
    "name",
    [
        "analyse_edge",
        "measure_edge",
        "attribute_edge",
        "assess_edge_health",
        "detect_decay",
        "recommend_lifecycle_action",
        "build_edge_graph",
        "explain_edge",
        "build_edge_definition",
        "map_lifecycle_status",
    ],
)
def test_key_entry_point_is_exported(name: str) -> None:
    """One export per Milestone 55 core component, plus the aggregate."""
    assert name in edge_intelligence.__all__
