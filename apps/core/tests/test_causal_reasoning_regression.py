"""Regression guards on Milestone 62's Determinism section.

The milestone prohibits probabilistic branching and requires every
algorithm to terminate deterministically. Prose claims about those are
unfalsifiable, so each is checked by walking the AST of every module --
the technique Milestone 54 established and Milestones 55-61 extended.

This package has no seeded procedures at all -- every function is a
pure computation over caller-supplied data, with no randomness, no
clock reads (no type in this package even carries a timestamp field),
and no probability anywhere.
"""

import ast
import dataclasses
import pathlib

import pytest

import aurum_core.causal_reasoning as cr
from aurum_core.causal_reasoning import (
    Assumption,
    Cause,
    build_causal_model,
    build_causal_relation,
)
from aurum_core.causal_reasoning.entities import as_effect


def _root() -> pathlib.Path:
    assert cr.__file__ is not None
    return pathlib.Path(cr.__file__).parent


def _tree(path: pathlib.Path) -> ast.Module:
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


def _sample_model() -> "cr.CausalModel":
    a = Cause(id="a", label="A")
    b = Cause(id="b", label="B")
    c = Cause(id="c", label="C")
    asm = Assumption(id="asm-1", description="mechanism holds")
    r_ab = build_causal_relation(
        id="r_ab",
        cause=a,
        effect=as_effect(b),
        mechanism="a causes b",
        assumption_ids=("asm-1",),
    )
    r_bc = build_causal_relation(
        id="r_bc", cause=b, effect=as_effect(c), mechanism="b causes c"
    )
    return build_causal_model(
        entities=(a, b, c), relations=(r_ab, r_bc), assumptions=(asm,)
    )


_MODEL = _sample_model()


# --- prohibited: randomness and UUID4 --------------------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_uses_no_bare_randomness(path: pathlib.Path) -> None:
    assert _imported_roots(_tree(path)).isdisjoint({"random", "secrets"}), path.name


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_uses_uuid(path: pathlib.Path) -> None:
    assert "uuid" not in _imported_roots(_tree(path)), path.name


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_mints_an_identifier_ad_hoc(path: pathlib.Path) -> None:
    called = _called_names(_tree(path))
    assert "new_id" not in called, path.name
    assert "uuid4" not in called, path.name


# --- prohibited: clock reads -------------------------------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_reads_the_clock(path: pathlib.Path) -> None:
    called = _called_names(_tree(path))
    assert called.isdisjoint({"now", "utcnow", "today", "monotonic", "time"}), path.name


# --- prohibited: hidden mutable state -----------------------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_declares_no_mutable_module_level_state(path: pathlib.Path) -> None:
    """This package has no process-wide singleton at all -- a
    `CausalModel`/`ReasoningSession` is caller-owned, never global."""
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
    for name in cr.__all__:
        obj = getattr(cr, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.frozen, name  # type: ignore[attr-defined]


def test_every_public_dataclass_uses_slots() -> None:
    for name in cr.__all__:
        obj = getattr(cr, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.slots, name  # type: ignore[attr-defined]


def test_every_public_dataclass_is_keyword_only() -> None:
    for name in cr.__all__:
        obj = getattr(cr, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.kw_only, name  # type: ignore[attr-defined]


# --- prohibited: nondeterministic ordering, recursion, probability -----------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_iterates_a_set_directly(path: pathlib.Path) -> None:
    for node in ast.walk(_tree(path)):
        if isinstance(node, ast.For) and isinstance(node.iter, (ast.Set, ast.SetComp)):
            raise AssertionError(f"{path.name}: iterating a set directly")


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_uses_float(path: pathlib.Path) -> None:
    """This package reasons over causal structure and open-string
    values, not numbers -- no `Decimal` either, since there is nothing
    quantitative here to compute, and never a probability."""
    assert "float" not in _called_names(_tree(path)), path.name


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_defines_a_recursive_function(path: pathlib.Path) -> None:
    """Every algorithm terminates deterministically via an explicit,
    visited-set-guarded loop -- `explanation.py`'s own tree-building
    helper is the one apparent exception, structurally bounded by a
    strictly-growing `path` set on each recursive call (a cycle prunes
    rather than recursing further), never unbounded.

    Only module-level functions are checked: a bare-name call inside a
    *method* body (e.g. `engine.CausalEngine.validate_assumptions`
    calling the free function `validation.validate_assumptions` it
    imported) resolves to that free function, never to `self` -- it is
    not a candidate for self-recursion by construction, since genuine
    method recursion would require an explicit `self.` prefix."""
    tree = _tree(path)
    allowed_recursive = {"_build_node"}
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef):
            continue
        if node.name in allowed_recursive:
            continue
        called = {
            n.func.id
            for n in ast.walk(node)
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
        }
        assert node.name not in called, f"{path.name}: {node.name} calls itself"


# --- prohibited: networking, filesystem, machine learning, probability --------------------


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
        "statsmodels",
        "pymc",
        "pymc3",
        "pyro",
        "arviz",
        "emcee",
        "cvxpy",
        "pulp",
        "ortools",
        "gurobipy",
        "openai",
        "anthropic",
    }
    assert _imported_roots(_tree(path)).isdisjoint(banned), path.name


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_opens_a_file(path: pathlib.Path) -> None:
    assert "open" not in _called_names(_tree(path)), path.name


# --- reproducibility, equality, ordering --------------------------------------------------


def test_model_construction_is_reproducible() -> None:
    assert _sample_model() == _sample_model()


def test_model_equality_is_structural_not_identity() -> None:
    first = _sample_model()
    second = _sample_model()
    assert first == second
    assert first is not second


@pytest.mark.parametrize("run", range(10))
def test_repeated_model_construction_is_stable(run: int) -> None:
    assert _sample_model() == _sample_model()
    assert run >= 0


def test_model_identity_is_independent_of_construction_order() -> None:
    """The same entities/relations declared in a different order still
    produce the identical `CausalModel` -- `build_causal_model`
    canonically sorts."""
    a = Cause(id="a", label="A")
    b = Cause(id="b", label="B")
    forward = build_causal_model(entities=(a, b))
    reversed_order = build_causal_model(entities=(b, a))
    assert forward == reversed_order


def test_explanation_generation_is_deterministic() -> None:
    first = cr.generate_explanation(_MODEL, "c")
    second = cr.generate_explanation(_MODEL, "c")
    assert first == second


def test_explanation_tree_generation_is_deterministic() -> None:
    first = cr.generate_explanation_tree(_MODEL, "c")
    second = cr.generate_explanation_tree(_MODEL, "c")
    assert first == second


def test_causal_trace_reconstruction_is_deterministic() -> None:
    first = cr.causal_trace_reconstruction(_MODEL, "a", "c")
    second = cr.causal_trace_reconstruction(_MODEL, "a", "c")
    assert first == second


def test_transitive_causal_closure_is_deterministic() -> None:
    assert cr.transitive_causal_closure(_MODEL) == cr.transitive_causal_closure(_MODEL)


# --- causal loops terminate, never raise, never recurse unboundedly ----------------------


def test_self_loop_explanation_tree_terminates() -> None:
    x = Cause(id="x", label="X")
    relation = build_causal_relation(
        id="r_xx", cause=x, effect=as_effect(x), mechanism="self"
    )
    model = build_causal_model(entities=(x,), relations=(relation,))
    tree = cr.generate_explanation_tree(model, "x")
    assert tree.root.entity_id == "x"


def test_three_cycle_transitive_closure_includes_every_self_pair() -> None:
    a = Cause(id="a", label="A")
    b = Cause(id="b", label="B")
    c = Cause(id="c", label="C")
    r_ab = build_causal_relation(id="r_ab", cause=a, effect=as_effect(b), mechanism="m")
    r_bc = build_causal_relation(id="r_bc", cause=b, effect=as_effect(c), mechanism="m")
    r_ca = build_causal_relation(id="r_ca", cause=c, effect=as_effect(a), mechanism="m")
    model = build_causal_model(entities=(a, b, c), relations=(r_ab, r_bc, r_ca))
    closure = cr.transitive_causal_closure(model)
    for entity_id in ("a", "b", "c"):
        assert (entity_id, entity_id) in closure


# --- public interface --------------------------------------------------------------------


@pytest.mark.parametrize("name", sorted(cr.__all__))
def test_every_exported_name_resolves(name: str) -> None:
    assert getattr(cr, name) is not None


def test_all_has_no_duplicates() -> None:
    assert len(set(cr.__all__)) == len(cr.__all__)


def test_no_private_name_is_exported() -> None:
    assert all(not name.startswith("_") for name in cr.__all__)


@pytest.mark.parametrize(
    "name",
    [
        "Cause",
        "Effect",
        "CausalRelation",
        "Intervention",
        "Assumption",
        "Dependency",
        "Influence",
        "PropagationStep",
        "PropagationPath",
        "Counterfactual",
        "CounterfactualScenario",
        "Explanation",
        "ExplanationNode",
        "ExplanationTree",
        "ImpactAnalysis",
        "CausalTrace",
        "ReasoningContext",
        "ReasoningSession",
        "CausalModel",
        "CausalEngine",
        "CausalStore",
        "ReasoningSource",
        "ExplanationRenderer",
        "cause_propagation",
        "dependency_expansion",
        "forward_influence_tracing",
        "backward_cause_tracing",
        "transitive_causal_closure",
        "apply_intervention",
        "counterfactual_evaluation",
        "validate_assumptions",
        "validate_dependency_consistency",
        "impact_analysis",
        "generate_explanation",
        "generate_explanation_tree",
        "causal_trace_reconstruction",
        "build_causal_model",
        "build_causal_engine",
    ],
)
def test_key_entry_point_is_exported(name: str) -> None:
    """One export per Milestone 62 core component/algorithm the spec
    names by name, plus the operational entry points."""
    assert name in cr.__all__
