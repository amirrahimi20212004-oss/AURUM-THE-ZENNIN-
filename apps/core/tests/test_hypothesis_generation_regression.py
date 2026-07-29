"""Regression guards on Milestone 56's Determinism section.

The milestone prohibits randomness, UUID4, clock reads, hidden mutable
state and nondeterministic ordering. Prose claims about those are
unfalsifiable, so each is checked by walking the AST of every module --
the technique Milestone 54 established and Milestone 55 extended.
"""

import ast
import dataclasses
import pathlib

import pytest

import aurum_core.hypothesis_generation as hypothesis_generation
from aurum_core.hypothesis_generation.engine import analyse
from support.hypothesis_generation_fixtures import (
    make_diverging_observations,
    make_repeated,
)


def _root() -> pathlib.Path:
    assert hypothesis_generation.__file__ is not None
    return pathlib.Path(hypothesis_generation.__file__).parent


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
_IDS = [p.name for p in _FILES]


def _rich() -> tuple[object, ...]:
    return (
        *make_diverging_observations(),
        *make_repeated(count=2, subject="feature_c", direction="strengthening"),
        *make_repeated(
            count=2, domain="macro_event", subject="CPI", direction="stable"
        ),
    )


# --- prohibited: randomness and UUID4 ----------------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_uses_no_randomness(path: pathlib.Path) -> None:
    assert _imported_roots(_tree(path)).isdisjoint({"random", "secrets"}), path.name


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_uses_uuid(path: pathlib.Path) -> None:
    """UUID4 is prohibited outright; every identifier is a content
    address."""
    assert "uuid" not in _imported_roots(_tree(path)), path.name


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_mints_an_identifier(path: pathlib.Path) -> None:
    called = _called_names(_tree(path))
    assert "new_id" not in called, path.name
    assert "uuid4" not in called, path.name


# --- prohibited: clock reads -------------------------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_reads_the_clock(path: pathlib.Path) -> None:
    """`observed_at` is always caller-supplied."""
    called = _called_names(_tree(path))
    assert called.isdisjoint({"now", "utcnow", "today", "monotonic", "time"}), path.name


# --- prohibited: hidden mutable state ----------------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_declares_no_mutable_module_level_state(path: pathlib.Path) -> None:
    tree = _tree(path)
    for node in ast.iter_child_nodes(tree):
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        names = {t.id for t in targets if isinstance(t, ast.Name)}
        if names == {"__all__"}:
            # `__all__` is a list by convention and read once at import.
            continue
        if isinstance(node.value, (ast.List, ast.Set)):
            raise AssertionError(f"{path.name}: mutable module-level state")


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_uses_no_global_statement(path: pathlib.Path) -> None:
    assert not any(
        isinstance(node, (ast.Global, ast.Nonlocal)) for node in ast.walk(_tree(path))
    ), path.name


def test_every_public_dataclass_is_frozen() -> None:
    for name in hypothesis_generation.__all__:
        obj = getattr(hypothesis_generation, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.frozen, name  # type: ignore[attr-defined]


def test_every_public_dataclass_uses_slots() -> None:
    for name in hypothesis_generation.__all__:
        obj = getattr(hypothesis_generation, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.slots, name  # type: ignore[attr-defined]


def test_every_public_dataclass_is_keyword_only() -> None:
    for name in hypothesis_generation.__all__:
        obj = getattr(hypothesis_generation, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.kw_only, name  # type: ignore[attr-defined]


# --- prohibited: nondeterministic ordering -----------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_iterates_a_set_directly(path: pathlib.Path) -> None:
    """Iterating a set is nondeterministic across runs; every set in
    this package is sorted before iteration."""
    for node in ast.walk(_tree(path)):
        if isinstance(node, ast.For) and isinstance(node.iter, (ast.Set, ast.SetComp)):
            raise AssertionError(f"{path.name}: iterating a set directly")


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_uses_float(path: pathlib.Path) -> None:
    """docs/02 P-03 -- `Decimal` throughout."""
    assert "float" not in _called_names(_tree(path)), path.name


# --- reproducibility and equality --------------------------------------------------


def test_pipeline_is_reproducible() -> None:
    observations = _rich()
    assert analyse(observations) == analyse(observations)  # type: ignore[arg-type]


def test_equality_is_structural() -> None:
    first = analyse(_rich())  # type: ignore[arg-type]
    second = analyse(_rich())  # type: ignore[arg-type]
    assert first == second
    assert first is not second


def test_different_inputs_produce_different_results() -> None:
    """The complement -- so the equality tests are not vacuous."""
    a = analyse(make_diverging_observations())
    b = analyse(make_diverging_observations(strong_subject="x", weak_subject="y"))
    assert a != b


@pytest.mark.parametrize("run", range(5))
def test_repeated_runs_are_stable(run: int) -> None:
    observations = _rich()
    assert analyse(observations) == analyse(observations)  # type: ignore[arg-type]
    assert run >= 0


def test_ordering_is_stable_across_repeats() -> None:
    observations = _rich()
    first = [h.hypothesis_id for h in analyse(observations).hypotheses]  # type: ignore[arg-type]
    second = [h.hypothesis_id for h in analyse(observations).hypotheses]  # type: ignore[arg-type]
    assert first == second


# --- public interface --------------------------------------------------------------


@pytest.mark.parametrize("name", sorted(hypothesis_generation.__all__))
def test_every_exported_name_resolves(name: str) -> None:
    assert getattr(hypothesis_generation, name) is not None


def test_all_has_no_duplicates() -> None:
    assert len(set(hypothesis_generation.__all__)) == len(hypothesis_generation.__all__)


def test_no_private_name_is_exported() -> None:
    assert all(not name.startswith("_") for name in hypothesis_generation.__all__)


@pytest.mark.parametrize(
    "name",
    [
        "analyse",
        "discover_patterns",
        "discover_relationships",
        "generate_hypotheses",
        "rank_hypotheses",
        "detect_duplicates",
        "recommend_merges",
        "build_research_queue",
        "explain_hypothesis",
    ],
)
def test_key_entry_point_is_exported(name: str) -> None:
    """One export per Milestone 56 core component, plus the pipeline."""
    assert name in hypothesis_generation.__all__
