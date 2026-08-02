"""Regression guards on Milestone 60's Determinism section.

The milestone prohibits randomness, UUID4, clock reads, hidden mutable
state, and nondeterministic ordering. Prose claims about those are
unfalsifiable, so each is checked by walking the AST of every module --
the technique Milestone 54 established and Milestones 55-59 extended.

This package has no seeded procedures at all -- every function is a
pure computation over caller-supplied data with no randomness anywhere,
so the "no bare `random`" check below is not a carve-out, it is the
whole story.
"""

import ast
import dataclasses
import pathlib

import pytest

import aurum_core.symbolic_reasoning as symbolic_reasoning
from aurum_core.symbolic_reasoning import (
    Entity,
    InferenceEngine,
    KnowledgeBase,
    Predicate,
    Query,
    Variable,
    build_fact,
    build_knowledge_base,
    build_relation,
    build_rule,
)


def _root() -> pathlib.Path:
    assert symbolic_reasoning.__file__ is not None
    return pathlib.Path(symbolic_reasoning.__file__).parent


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


def _ancestor_fixture() -> tuple[KnowledgeBase, Predicate]:
    parent = Predicate(name="parent", arity=2)
    ancestor = Predicate(name="ancestor", arity=2)
    alice, bob, carol = (Entity(name=n) for n in ("alice", "bob", "carol"))
    x, y, z = Variable(name="?X"), Variable(name="?Y"), Variable(name="?Z")
    facts = [
        build_fact(build_relation(parent, alice, bob)),
        build_fact(build_relation(parent, bob, carol)),
    ]
    base_rule = build_rule(
        "ancestor_base", build_relation(ancestor, x, y), build_relation(parent, x, y)
    )
    step_rule = build_rule(
        "ancestor_step",
        build_relation(ancestor, x, z),
        build_relation(parent, x, y),
        build_relation(ancestor, y, z),
    )
    kb = build_knowledge_base(facts=facts, rules=[base_rule, step_rule])
    return kb, ancestor


_KB, _ANCESTOR = _ancestor_fixture()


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
    """This package has no process-wide singleton at all -- unlike
    `domain_models.registry`'s disclosed `_REGISTRY` exception, nothing
    here needs one (a `KnowledgeBase` is caller-owned, never global)."""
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
    for name in symbolic_reasoning.__all__:
        obj = getattr(symbolic_reasoning, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.frozen, name  # type: ignore[attr-defined]


def test_every_public_dataclass_uses_slots() -> None:
    for name in symbolic_reasoning.__all__:
        obj = getattr(symbolic_reasoning, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.slots, name  # type: ignore[attr-defined]


def test_every_public_dataclass_is_keyword_only() -> None:
    for name in symbolic_reasoning.__all__:
        obj = getattr(symbolic_reasoning, name)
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
    """This package reasons over names, not numbers -- no `Decimal`
    either, since there is nothing quantitative here to compute."""
    assert "float" not in _called_names(_tree(path)), path.name


# --- prohibited: networking, filesystem, machine learning ----------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_imports_networking_or_ml_libraries(path: pathlib.Path) -> None:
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
        "z3",
        "pysat",
        "sympy",
        "openai",
        "anthropic",
    }
    assert _imported_roots(_tree(path)).isdisjoint(banned), path.name


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_opens_a_file(path: pathlib.Path) -> None:
    assert "open" not in _called_names(_tree(path)), path.name


# --- reproducibility, equality, ordering ---------------------------------------------


def test_forward_chaining_is_reproducible() -> None:
    first = InferenceEngine().infer(_KB)
    second = InferenceEngine().infer(_KB)
    assert first == second


def test_backward_chaining_is_reproducible() -> None:
    goal = build_relation(_ANCESTOR, Variable(name="?A"), Variable(name="?B"))
    first = InferenceEngine().query(_KB, Query(goal=goal))
    second = InferenceEngine().query(_KB, Query(goal=goal))
    assert first == second


def test_equality_is_structural_not_identity() -> None:
    first = InferenceEngine().infer(_KB)
    second = InferenceEngine().infer(_KB)
    assert first == second
    assert first is not second


@pytest.mark.parametrize("run", range(10))
def test_repeated_forward_chaining_runs_are_stable(run: int) -> None:
    assert InferenceEngine().infer(_KB) == InferenceEngine().infer(_KB)
    assert run >= 0


def test_fact_ordering_is_stable_across_repeats() -> None:
    first = list(InferenceEngine().infer(_KB).sorted_facts())
    second = list(InferenceEngine().infer(_KB).sorted_facts())
    assert first == second


def test_knowledge_base_built_from_reordered_rules_is_deterministic() -> None:
    """The same rule set, declared in a different order, still infers
    the identical fact set and identical explanations -- rule order in
    a `KnowledgeBase` is canonicalised (`rule_sort_key`), not
    insertion-order-dependent."""
    kb_forward, _ = _ancestor_fixture()
    parent = Predicate(name="parent", arity=2)
    ancestor = Predicate(name="ancestor", arity=2)
    x, y, z = Variable(name="?X"), Variable(name="?Y"), Variable(name="?Z")
    base_rule = build_rule(
        "ancestor_base", build_relation(ancestor, x, y), build_relation(parent, x, y)
    )
    step_rule = build_rule(
        "ancestor_step",
        build_relation(ancestor, x, z),
        build_relation(parent, x, y),
        build_relation(ancestor, y, z),
    )
    kb_reversed = build_knowledge_base(
        facts=kb_forward.facts(), rules=[step_rule, base_rule]
    )
    assert kb_forward.rules() == kb_reversed.rules()
    result_forward = InferenceEngine().infer(kb_forward)
    result_reversed = InferenceEngine().infer(kb_reversed)
    assert result_forward == result_reversed


# --- public interface ------------------------------------------------------------------


@pytest.mark.parametrize("name", sorted(symbolic_reasoning.__all__))
def test_every_exported_name_resolves(name: str) -> None:
    assert getattr(symbolic_reasoning, name) is not None


def test_all_has_no_duplicates() -> None:
    assert len(set(symbolic_reasoning.__all__)) == len(symbolic_reasoning.__all__)


def test_no_private_name_is_exported() -> None:
    assert all(not name.startswith("_") for name in symbolic_reasoning.__all__)


@pytest.mark.parametrize(
    "name",
    [
        "Entity",
        "Variable",
        "Predicate",
        "Term",
        "Relation",
        "Fact",
        "Rule",
        "Binding",
        "Query",
        "Match",
        "InferenceResult",
        "Explanation",
        "KnowledgeBase",
        "KnowledgeSource",
        "RuleEngine",
        "InferenceEngine",
        "unify",
        "resolve",
        "substitute",
        "ground_entity",
        "build_relation",
        "build_fact",
        "build_rule",
        "build_query",
        "build_knowledge_base",
        "run_forward_chaining",
        "run_backward_chaining",
        "match_all",
        "match_body",
        "match_relation",
        "match_fact",
        "derive_fact_id",
        "derive_rule_id",
    ],
)
def test_key_entry_point_is_exported(name: str) -> None:
    """One export per Milestone 60 core component the spec names by
    name (Entity, Predicate, Relation, Fact, Rule, Variable, Binding,
    Query, Match, InferenceResult, Explanation, KnowledgeBase,
    RuleEngine, InferenceEngine) plus the operational entry points."""
    assert name in symbolic_reasoning.__all__
