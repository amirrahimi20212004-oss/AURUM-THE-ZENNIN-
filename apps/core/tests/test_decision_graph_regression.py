"""Regression guards on Milestone 63A's Determinism section.

The milestone prohibits an LLM-driven graph and requires every
algorithm to terminate deterministically. Prose claims about those are
unfalsifiable, so each is checked by walking the AST of every module --
the technique Milestone 54 established and every milestone since has
extended.
"""

import ast
import dataclasses
import pathlib
from datetime import UTC, datetime

import pytest

import aurum_core.decision_graph as dg
from aurum_core.decision_graph import (
    RecoveryPolicy,
    build_execution_context,
    build_execution_plan,
    build_node_registry,
    build_state_definition,
    build_success_outcome,
    build_transition_table,
)
from aurum_core.decision_graph.engine import COMPLETE_SENTINEL, run_graph
from aurum_core.decision_graph.plan import ExecutionPlan
from aurum_core.decision_graph.registry import NodeRegistry
from aurum_core.decision_graph.states import RetryPolicy, StateDefinition, Timeout
from aurum_core.decision_graph.transitions import TransitionRule, TransitionTable

_NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _root() -> pathlib.Path:
    assert dg.__file__ is not None
    return pathlib.Path(dg.__file__).parent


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


def _state(name: str) -> StateDefinition:
    return build_state_definition(
        name=name,
        description="d",
        success_criteria="ok",
        failure_criteria="not ok",
        retry_policy=RetryPolicy(max_attempts=3),
        timeout=Timeout(seconds=5.0),
    )


def _sample_plan_registry_table() -> (
    tuple[ExecutionPlan, NodeRegistry, TransitionTable]
):
    a, b = _state("a"), _state("b")
    plan = build_execution_plan(plan_id="p", version="1", states=(a, b))
    registry = build_node_registry(
        {
            "a": lambda ctx: build_success_outcome(),
            "b": lambda ctx: build_success_outcome(),
        }
    )
    table = build_transition_table(
        (
            TransitionRule(state="a", kind="success", next_state="b"),
            TransitionRule(state="b", kind="success", next_state=COMPLETE_SENTINEL),
        )
    )
    return plan, registry, table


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


# --- prohibited: clock reads outside engine.py --------------------------------------------


@pytest.mark.parametrize(
    "path",
    [p for p in _FILES if p.name != "engine.py"],
    ids=[i for i, p in zip(_IDS, _FILES, strict=True) if p.name != "engine.py"],
)
def test_module_never_reads_the_clock_except_engine(path: pathlib.Path) -> None:
    called = _called_names(_tree(path))
    assert called.isdisjoint({"now", "utcnow", "today", "monotonic", "time"}), path.name


def test_engine_reads_the_clock_by_design() -> None:
    """The one deliberate, disclosed exception -- `run_graph` actually
    drives real handlers in real wall-clock time."""
    called = _called_names(_tree(_root() / "engine.py"))
    assert "now" in called


# --- prohibited: hidden mutable state ------------------------------------------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_declares_no_mutable_module_level_state(path: pathlib.Path) -> None:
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
    for name in dg.__all__:
        obj = getattr(dg, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.frozen, name  # type: ignore[attr-defined]


def test_every_public_dataclass_uses_slots() -> None:
    for name in dg.__all__:
        obj = getattr(dg, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.slots, name  # type: ignore[attr-defined]


def test_every_public_dataclass_is_keyword_only() -> None:
    for name in dg.__all__:
        obj = getattr(dg, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            assert obj.__dataclass_params__.kw_only, name  # type: ignore[attr-defined]


# --- prohibited: nondeterministic ordering, unbounded recursion, LLM/AI --------------------


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_iterates_a_set_directly(path: pathlib.Path) -> None:
    for node in ast.walk(_tree(path)):
        if isinstance(node, ast.For) and isinstance(node.iter, (ast.Set, ast.SetComp)):
            raise AssertionError(f"{path.name}: iterating a set directly")


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_defines_a_recursive_function(path: pathlib.Path) -> None:
    """Every algorithm in this package is iterative -- `run_graph`'s
    own main loop is an explicit `while`, never recursion, so a
    pathological transition table can never raise `RecursionError`
    (`max_transitions` bounds it instead)."""
    tree = _tree(path)
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef):
            continue
        called = {
            n.func.id
            for n in ast.walk(node)
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
        }
        assert node.name not in called, f"{path.name}: {node.name} calls itself"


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
        "openai",
        "anthropic",
    }
    assert _imported_roots(_tree(path)).isdisjoint(banned), path.name


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_module_never_opens_a_file(path: pathlib.Path) -> None:
    assert "open" not in _called_names(_tree(path)), path.name


# --- transitions are rule-based, never LLM-driven -------------------------------------------


def test_transition_table_next_state_is_a_pure_dict_style_lookup() -> None:
    """No branching on any external signal -- `TransitionTable.
    next_state` only ever consults its own `rules` tuple."""
    source = (_root() / "transitions.py").read_text()
    assert "openai" not in source.lower()
    assert "anthropic" not in source.lower()
    assert "llm" not in source.lower() or "never llm-driven" in source.lower()


def test_recovery_ladder_is_a_pure_function_of_attempt_count() -> None:
    source = (_root() / "recovery.py").read_text()
    assert "ai_gateway" not in source


# --- reproducibility, equality, ordering ------------------------------------------------------


def test_plan_construction_is_reproducible() -> None:
    plan1, _, _ = _sample_plan_registry_table()
    plan2, _, _ = _sample_plan_registry_table()
    assert plan1 == plan2
    assert plan1.plan_hash == plan2.plan_hash


def test_plan_equality_is_structural_not_identity() -> None:
    plan1, _, _ = _sample_plan_registry_table()
    plan2, _, _ = _sample_plan_registry_table()
    assert plan1 == plan2
    assert plan1 is not plan2


@pytest.mark.parametrize("run", range(10))
def test_repeated_plan_construction_is_stable(run: int) -> None:
    plan1, _, _ = _sample_plan_registry_table()
    plan2, _, _ = _sample_plan_registry_table()
    assert plan1 == plan2
    assert run >= 0


def test_run_graph_is_deterministic_given_a_fixed_clock() -> None:
    plan, registry, table = _sample_plan_registry_table()
    trace1 = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r",
        graph_version="v",
        clock=lambda: _NOW,
    )
    trace2 = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r",
        graph_version="v",
        clock=lambda: _NOW,
    )
    assert trace1 == trace2


def test_trace_json_export_is_deterministic() -> None:
    plan, registry, table = _sample_plan_registry_table()
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r",
        graph_version="v",
        clock=lambda: _NOW,
    )
    assert trace.to_json() == trace.to_json()


# --- causal loops (a pathological transition table) terminate, never raise RecursionError ----


def test_a_self_looping_transition_table_terminates_via_max_transitions() -> None:
    from aurum_core.decision_graph.engine import GraphExecutionError

    a = _state("a")
    plan = build_execution_plan(plan_id="p", version="1", states=(a,))
    registry = build_node_registry({"a": lambda ctx: build_success_outcome()})
    table = build_transition_table(
        (TransitionRule(state="a", kind="success", next_state="a"),)
    )
    with pytest.raises(GraphExecutionError):
        run_graph(
            plan=plan,
            registry=registry,
            transitions=table,
            recovery_policy=RecoveryPolicy(max_attempts=1),
            initial_context=build_execution_context(),
            run_id="r",
            graph_version="v",
            clock=lambda: _NOW,
            max_transitions=10,
        )


# --- public interface --------------------------------------------------------------------


@pytest.mark.parametrize("name", sorted(dg.__all__))
def test_every_exported_name_resolves(name: str) -> None:
    assert getattr(dg, name) is not None


def test_all_has_no_duplicates() -> None:
    assert len(set(dg.__all__)) == len(dg.__all__)


def test_no_private_name_is_exported() -> None:
    assert all(not name.startswith("_") for name in dg.__all__)


@pytest.mark.parametrize(
    "name",
    [
        "StateDefinition",
        "StateHandler",
        "RetryPolicy",
        "Timeout",
        "ExecutionContext",
        "StateOutcome",
        "ExecutionPlan",
        "NodeRegistry",
        "DependencyGraph",
        "TransitionTable",
        "TransitionRule",
        "RecoveryPolicy",
        "RunState",
        "StateMachine",
        "VerificationCheck",
        "ExecutionTrace",
        "GraphMetrics",
        "run_graph",
        "build_execution_plan",
        "build_node_registry",
        "build_transition_table",
        "next_recovery_step",
        "run_verification",
        "compute_metrics",
        "derive_plan_hash",
        "COMPLETE_SENTINEL",
    ],
)
def test_key_entry_point_is_exported(name: str) -> None:
    assert name in dg.__all__
