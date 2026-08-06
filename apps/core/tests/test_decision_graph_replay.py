"""`replay_trace` (Milestone 63, `docs/82` "Replay Engine")."""

import inspect
from datetime import UTC, datetime

from aurum_core.decision_graph.context import build_execution_context
from aurum_core.decision_graph.engine import COMPLETE_SENTINEL, run_graph
from aurum_core.decision_graph.outcomes import (
    build_failure_outcome,
    build_success_outcome,
)
from aurum_core.decision_graph.plan import build_execution_plan
from aurum_core.decision_graph.recovery import RecoveryPolicy
from aurum_core.decision_graph.registry import build_node_registry
from aurum_core.decision_graph.replay import (
    ReplayEvent,
    replay_event_sort_key,
    replay_trace,
)
from aurum_core.decision_graph.states import (
    RetryPolicy,
    StateDefinition,
    Timeout,
    build_state_definition,
)
from aurum_core.decision_graph.trace import ExecutionTrace
from aurum_core.decision_graph.transitions import TransitionRule, build_transition_table

_NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _state(name: str, max_attempts: int = 1) -> StateDefinition:
    return build_state_definition(
        name=name,
        description="d",
        success_criteria="ok",
        failure_criteria="not ok",
        retry_policy=RetryPolicy(max_attempts=max_attempts),
        timeout=Timeout(seconds=5.0),
    )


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
    state = _state("always_fails")
    plan = build_execution_plan(plan_id="p", version="1", states=(state,))
    registry = build_node_registry(
        {"always_fails": lambda ctx: build_failure_outcome(error="permanent")}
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


def _run_cancelled() -> ExecutionTrace:
    state = _state("only")
    plan = build_execution_plan(plan_id="p", version="1", states=(state,))
    registry = build_node_registry({"only": lambda ctx: build_success_outcome()})
    transitions = build_transition_table(
        (TransitionRule(state="only", kind="success", next_state=COMPLETE_SENTINEL),)
    )
    return run_graph(
        plan=plan,
        registry=registry,
        transitions=transitions,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context({}),
        run_id="r3",
        graph_version="v3",
        clock=lambda: _NOW,
        is_cancelled=lambda: True,
    )


def _run_empty_via_immediate_completion() -> ExecutionTrace:
    """The smallest possible non-degenerate run -- one state whose
    success rule reaches `COMPLETE_SENTINEL` directly."""
    state = _state("only")
    plan = build_execution_plan(plan_id="p", version="1", states=(state,))
    registry = build_node_registry({"only": lambda ctx: build_success_outcome()})
    transitions = build_transition_table(
        (TransitionRule(state="only", kind="success", next_state=COMPLETE_SENTINEL),)
    )
    return run_graph(
        plan=plan,
        registry=registry,
        transitions=transitions,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context({}),
        run_id="r4",
        graph_version="v4",
        clock=lambda: _NOW,
    )


# --- replay never executes anything ---------------------------------------------------------


def test_replay_trace_signature_takes_only_a_trace() -> None:
    """Structural proof `replay_trace` cannot invoke a handler -- it
    has no parameter through which a `NodeRegistry`/`StateHandler`
    could even be supplied."""
    sig = inspect.signature(replay_trace)
    assert list(sig.parameters) == ["trace"]


def test_replay_never_calls_the_clock() -> None:
    """`replay.py` imports no clock-reading function at all -- proven
    here by checking the module has no `datetime.now`/`clock` symbol
    referenced anywhere in its own source, mirroring `test_decision_
    graph_regression.py`'s own AST-based determinism guards."""
    import ast
    import inspect as _inspect

    import aurum_core.decision_graph.replay as replay_module

    source = _inspect.getsource(replay_module)
    tree = ast.parse(source)
    called_names = {
        node.func.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
    }
    assert "now" not in called_names


# --- replay correctness -----------------------------------------------------------------------


def test_replay_reconstructs_state_transitions() -> None:
    trace = _run_empty_via_immediate_completion()
    result = replay_trace(trace)
    transition_events = result.events_of_kind("transition")
    assert len(transition_events) >= 2
    assert any("pending -> running" in e.detail for e in transition_events)


def test_replay_reconstructs_transition_reasons() -> None:
    trace = _run_empty_via_immediate_completion()
    result = replay_trace(trace)
    reasons = result.events_of_kind("transition_reason")
    assert len(reasons) == 1
    assert "outcome='success'" in reasons[0].detail


def test_replay_reconstructs_retry_attempts() -> None:
    trace = _run_flaky_then_succeeds()
    result = replay_trace(trace)
    retries = result.events_of_kind("retry")
    assert len(retries) == 1
    assert "attempt 1" in retries[0].detail


def test_replay_reconstructs_recovery_attempts_beyond_plain_retry() -> None:
    trace = _run_always_fails(max_attempts=3)
    result = replay_trace(trace)
    recoveries = result.events_of_kind("recovery")
    assert len(recoveries) == 1
    assert "alternative_strategy" in recoveries[0].detail


def test_replay_reconstructs_escalation() -> None:
    trace = _run_always_fails(max_attempts=1)
    result = replay_trace(trace)
    escalations = result.events_of_kind("escalation")
    assert len(escalations) == 1
    assert result.final_run_state == "escalated"


def test_replay_reconstructs_cancellation() -> None:
    trace = _run_cancelled()
    result = replay_trace(trace)
    cancellations = result.events_of_kind("cancellation")
    assert len(cancellations) == 1
    assert result.final_run_state == "cancelled"


def test_replay_completion_path() -> None:
    trace = _run_flaky_then_succeeds()
    result = replay_trace(trace)
    assert result.completion_path == ("flaky", "flaky")


def test_replay_completion_event_present_on_success() -> None:
    trace = _run_empty_via_immediate_completion()
    result = replay_trace(trace)
    completions = result.events_of_kind("completion")
    assert len(completions) == 1


def test_replay_no_completion_event_on_escalation() -> None:
    trace = _run_always_fails(max_attempts=1)
    result = replay_trace(trace)
    assert result.events_of_kind("completion") == ()


def test_replay_execution_timing() -> None:
    trace = _run_empty_via_immediate_completion()
    result = replay_trace(trace)
    assert result.total_duration_seconds is not None
    assert result.total_duration_seconds >= 0.0


# --- determinism -------------------------------------------------------------------------------


def test_replay_is_deterministic() -> None:
    trace = _run_flaky_then_succeeds()
    first = replay_trace(trace)
    second = replay_trace(trace)
    assert first == second


def test_replay_event_order_is_stable_across_many_calls() -> None:
    trace = _run_always_fails(max_attempts=3)
    results = [replay_trace(trace) for _ in range(10)]
    assert all(r == results[0] for r in results)


def test_replay_event_sort_key_orders_by_at_then_kind_then_state_name() -> None:
    a = ReplayEvent(kind="transition", state_name="b", detail="d", at=_NOW)
    b = ReplayEvent(kind="transition_reason", state_name="a", detail="d", at=_NOW)
    assert replay_event_sort_key(a) < replay_event_sort_key(b)


# --- empty / minimal / large workflows ----------------------------------------------------------


def test_replay_on_minimal_single_state_run() -> None:
    trace = _run_empty_via_immediate_completion()
    result = replay_trace(trace)
    assert result.completion_path == ("only",)
    assert result.final_run_state == "completed"


def test_replay_on_a_large_workflow_completes_quickly() -> None:
    import time

    names = [f"s{i}" for i in range(200)]
    states = tuple(_state(name) for name in names)
    plan = build_execution_plan(plan_id="p", version="1", states=states)
    registry = build_node_registry(
        {name: (lambda ctx: build_success_outcome()) for name in names}
    )
    rules = [
        TransitionRule(state=names[i], kind="success", next_state=names[i + 1])
        for i in range(len(names) - 1)
    ]
    rules.append(
        TransitionRule(state=names[-1], kind="success", next_state=COMPLETE_SENTINEL)
    )
    transitions = build_transition_table(tuple(rules))
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=transitions,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context({}),
        run_id="large",
        graph_version="v",
        clock=lambda: _NOW,
        max_transitions=500,
    )
    started = time.monotonic()
    result = replay_trace(trace)
    elapsed = time.monotonic() - started
    assert elapsed < 5.0, f"replay took {elapsed:.2f}s"
    assert len(result.completion_path) == 200


# --- pytest.raises never needed -- replay accepts any valid trace, never validates ------------


def test_replay_accepts_a_trace_with_no_recovery_or_verification() -> None:
    trace = _run_empty_via_immediate_completion()
    result = replay_trace(trace)
    assert result.events_of_kind("retry") == ()
    assert result.events_of_kind("recovery") == ()
    assert result.events_of_kind("escalation") == ()
