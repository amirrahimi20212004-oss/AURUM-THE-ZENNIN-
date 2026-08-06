"""Mermaid diagram generation (Milestone 63, `docs/82` "Visualization").

"Mermaid validity" is checked structurally, not via a full grammar --
`_assert_valid_mermaid_flowchart` proves every diagram starts with
`flowchart TD`, every non-header line is a recognizable node or edge
declaration, and every node id referenced by an edge was actually
declared -- catching the real failure modes a hand-built renderer can
introduce (a stray unescaped character, a dangling edge to an
undeclared node) without needing a full Mermaid parser.
"""

import re
import time
from datetime import UTC, datetime

from aurum_core.decision_graph.context import build_execution_context
from aurum_core.decision_graph.engine import COMPLETE_SENTINEL, run_graph
from aurum_core.decision_graph.outcomes import (
    build_failure_outcome,
    build_success_outcome,
)
from aurum_core.decision_graph.plan import ExecutionPlan, build_execution_plan
from aurum_core.decision_graph.recovery import RecoveryPolicy
from aurum_core.decision_graph.registry import build_node_registry
from aurum_core.decision_graph.states import (
    RetryPolicy,
    StateDefinition,
    Timeout,
    build_state_definition,
)
from aurum_core.decision_graph.trace import ExecutionTrace
from aurum_core.decision_graph.transitions import (
    TransitionRule,
    TransitionTable,
    build_transition_table,
)
from aurum_core.decision_graph.visualization import (
    render_escalation_path,
    render_execution_path,
    render_recovery_path,
    render_static_graph,
)

_NOW = datetime(2026, 1, 1, tzinfo=UTC)

_NODE_DECL_RE = re.compile(r'^\s{4}(\w+)(\["[^"]*"\]|\(\["[^"]*"\]\))\s*$')
_EDGE_DECL_RE = re.compile(r'^\s{4}(\w+)\s(-->|-\.->)\|"[^"]*"\|\s(\w+)\s*$')


def _assert_valid_mermaid_flowchart(diagram: str) -> None:
    lines = diagram.splitlines()
    assert lines, "diagram must not be empty"
    assert (
        lines[0] == "flowchart TD"
    ), f"must start with 'flowchart TD', got {lines[0]!r}"

    declared_ids: set[str] = set()
    edges: list[tuple[str, str]] = []
    for line in lines[1:]:
        node_match = _NODE_DECL_RE.match(line)
        edge_match = _EDGE_DECL_RE.match(line)
        if node_match:
            declared_ids.add(node_match.group(1))
            continue
        if edge_match:
            edges.append((edge_match.group(1), edge_match.group(3)))
            continue
        raise AssertionError(
            f"line does not match a valid node or edge pattern: {line!r}"
        )

    for source, target in edges:
        assert source in declared_ids, f"edge references undeclared node {source!r}"
        assert target in declared_ids, f"edge references undeclared node {target!r}"


def _state(name: str, max_attempts: int = 1) -> StateDefinition:
    return build_state_definition(
        name=name,
        description="d",
        success_criteria="ok",
        failure_criteria="not ok",
        retry_policy=RetryPolicy(max_attempts=max_attempts),
        timeout=Timeout(seconds=5.0),
    )


def _simple_plan_and_transitions() -> tuple[ExecutionPlan, TransitionTable]:
    a, b = _state("a"), _state("b")
    plan = build_execution_plan(plan_id="p", version="1", states=(a, b))
    transitions = build_transition_table(
        (
            TransitionRule(state="a", kind="success", next_state="b"),
            TransitionRule(state="a", kind="failure", next_state="recover"),
            TransitionRule(state="b", kind="success", next_state=COMPLETE_SENTINEL),
        )
    )
    return plan, transitions


def _run_flaky_then_succeeds() -> ExecutionTrace:
    state = _state("flaky", max_attempts=2)
    plan = build_execution_plan(plan_id="p", version="1", states=(state,))
    calls = {"count": 0}

    def handler(context):  # type: ignore[no-untyped-def]
        calls["count"] += 1
        if calls["count"] == 1:
            return build_failure_outcome(error="transient")
        return build_success_outcome(outputs={"done": True})

    registry = build_node_registry({"flaky": handler})
    transitions = build_transition_table(
        (TransitionRule(state="flaky", kind="success", next_state=COMPLETE_SENTINEL),)
    )
    return run_graph(
        plan=plan,
        registry=registry,
        transitions=transitions,
        recovery_policy=RecoveryPolicy(max_attempts=3),
        initial_context=build_execution_context({}),
        run_id="r1",
        graph_version="v1",
        clock=lambda: _NOW,
    )


def _run_always_fails(max_attempts: int = 1) -> ExecutionTrace:
    always_fails = _state("always_fails")
    plan = build_execution_plan(plan_id="p", version="1", states=(always_fails,))
    registry = build_node_registry(
        {"always_fails": lambda ctx: build_failure_outcome(error="boom")}
    )
    transitions = build_transition_table(
        (
            TransitionRule(
                state="always_fails", kind="success", next_state=COMPLETE_SENTINEL
            ),
        )
    )
    return run_graph(
        plan=plan,
        registry=registry,
        transitions=transitions,
        recovery_policy=RecoveryPolicy(max_attempts=max_attempts),
        initial_context=build_execution_context({}),
        run_id="r2",
        graph_version="v2",
        clock=lambda: _NOW,
    )


# --- static workflow graph -----------------------------------------------------------------


def test_static_graph_is_valid_mermaid() -> None:
    plan, transitions = _simple_plan_and_transitions()
    diagram = render_static_graph(plan, transitions)
    _assert_valid_mermaid_flowchart(diagram)


def test_static_graph_declares_every_plan_state() -> None:
    plan, transitions = _simple_plan_and_transitions()
    diagram = render_static_graph(plan, transitions)
    assert 'a["a"]' in diagram
    assert 'b["b"]' in diagram


def test_static_graph_renders_success_and_failure_edges_differently() -> None:
    plan, transitions = _simple_plan_and_transitions()
    diagram = render_static_graph(plan, transitions)
    assert "-->" in diagram
    assert "-.->" in diagram


def test_static_graph_reaches_a_terminal_complete_node() -> None:
    plan, transitions = _simple_plan_and_transitions()
    diagram = render_static_graph(plan, transitions)
    assert "graph_complete" in diagram


def test_static_graph_is_deterministic() -> None:
    plan, transitions = _simple_plan_and_transitions()
    assert render_static_graph(plan, transitions) == render_static_graph(
        plan, transitions
    )


# --- actual execution path -----------------------------------------------------------------


def test_execution_path_is_valid_mermaid() -> None:
    trace = _run_flaky_then_succeeds()
    diagram = render_execution_path(trace)
    _assert_valid_mermaid_flowchart(diagram)


def test_execution_path_reflects_a_retry_as_a_self_loop_via_recover() -> None:
    trace = _run_flaky_then_succeeds()
    diagram = render_execution_path(trace)
    assert "recover" in diagram


def test_execution_path_on_empty_workflow_is_valid_and_minimal() -> None:
    empty_trace = ExecutionTrace(
        run_id="empty",
        graph_version="v",
        final_run_state="cancelled",
        state_history=(),
        started_at=_NOW,
        completed_at=_NOW,
        metrics={},
    )
    diagram = render_execution_path(empty_trace)
    _assert_valid_mermaid_flowchart(diagram)
    assert "no states executed" in diagram


# --- recovery path -----------------------------------------------------------------------


def test_recovery_path_is_valid_mermaid() -> None:
    trace = _run_flaky_then_succeeds()
    diagram = render_recovery_path(trace)
    _assert_valid_mermaid_flowchart(diagram)


def test_recovery_path_shows_a_self_loop_for_a_retry() -> None:
    trace = _run_flaky_then_succeeds()
    diagram = render_recovery_path(trace)
    assert "flaky -->" in diagram


def test_recovery_path_on_a_run_with_no_recovery_is_valid_and_minimal() -> None:
    a = _state("a")
    plan = build_execution_plan(plan_id="p", version="1", states=(a,))
    registry = build_node_registry({"a": lambda ctx: build_success_outcome()})
    transitions = build_transition_table(
        (TransitionRule(state="a", kind="success", next_state=COMPLETE_SENTINEL),)
    )
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=transitions,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context({}),
        run_id="r",
        graph_version="v",
        clock=lambda: _NOW,
    )
    diagram = render_recovery_path(trace)
    _assert_valid_mermaid_flowchart(diagram)
    assert "no recovery attempts" in diagram


# --- escalation path -----------------------------------------------------------------------


def test_escalation_path_is_valid_mermaid() -> None:
    trace = _run_always_fails(max_attempts=1)
    diagram = render_escalation_path(trace)
    _assert_valid_mermaid_flowchart(diagram)


def test_escalation_path_reaches_the_escalated_terminal_node() -> None:
    trace = _run_always_fails(max_attempts=1)
    diagram = render_escalation_path(trace)
    assert "graph_escalated" in diagram


def test_escalation_path_on_a_run_that_never_escalated_is_valid_and_minimal() -> None:
    trace = _run_flaky_then_succeeds()
    diagram = render_escalation_path(trace)
    _assert_valid_mermaid_flowchart(diagram)
    assert "no escalation occurred" in diagram


# --- large workflows ------------------------------------------------------------------------


def test_static_graph_on_a_large_plan_completes_quickly() -> None:
    names = [f"s{i}" for i in range(300)]
    states = tuple(_state(name) for name in names)
    plan = build_execution_plan(plan_id="p", version="1", states=states)
    rules = [
        TransitionRule(state=names[i], kind="success", next_state=names[i + 1])
        for i in range(len(names) - 1)
    ]
    rules.append(
        TransitionRule(state=names[-1], kind="success", next_state=COMPLETE_SENTINEL)
    )
    transitions = build_transition_table(tuple(rules))

    started = time.monotonic()
    diagram = render_static_graph(plan, transitions)
    elapsed = time.monotonic() - started
    assert elapsed < 5.0, f"render_static_graph took {elapsed:.2f}s"
    _assert_valid_mermaid_flowchart(diagram)
    assert diagram.count('["s') == 300
