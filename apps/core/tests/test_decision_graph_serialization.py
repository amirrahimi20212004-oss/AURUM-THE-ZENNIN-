"""Serialization (`docs/81` §10, "Export as JSON"; ADR-0065) -- every
public type in this package is a plain, frozen `dataclass` over already
-serializable fields (strings, tuples, nested dataclasses of the same),
so Python's own `pickle` protocol round-trips every one of them without
any custom `__reduce__`/`__getstate__`. This file proves that
end-to-end for every core type, including a real `ExecutionPlan`/
`ExecutionTrace` produced by an actual `run_graph` call -- the same
discipline `test_causal_reasoning_serialization.py` established for
this milestone arc.

Handlers registered on a `NodeRegistry` must be module-level functions,
never lambdas or closures -- `pickle` cannot serialize either.
"""

import pickle
from datetime import UTC, datetime

from aurum_core.decision_graph.context import ExecutionContext, build_execution_context
from aurum_core.decision_graph.dependency_graph import (
    DependencyEdge,
    DependencyGraph,
    build_dependency_graph,
)
from aurum_core.decision_graph.engine import run_graph
from aurum_core.decision_graph.explainability import (
    ExplanationEntry,
    GraphExplanation,
    explain_execution,
)
from aurum_core.decision_graph.observability import (
    GraphMetrics,
    NodeRuntimeStats,
    compute_metrics,
)
from aurum_core.decision_graph.outcomes import (
    StateOutcome,
    build_failure_outcome,
    build_success_outcome,
)
from aurum_core.decision_graph.plan import ExecutionPlan, build_execution_plan
from aurum_core.decision_graph.provenance import (
    DecisionProvenance,
    build_decision_provenance,
)
from aurum_core.decision_graph.recovery import (
    RecoveryPolicy,
    RecoveryStep,
    next_recovery_step,
)
from aurum_core.decision_graph.registry import NodeRegistry, build_node_registry
from aurum_core.decision_graph.replay import ReplayEvent, ReplayResult, replay_trace
from aurum_core.decision_graph.reports import (
    GraphExecutionReport,
    build_execution_report,
)
from aurum_core.decision_graph.state_machine import StateMachine, TransitionRecord
from aurum_core.decision_graph.states import (
    RetryPolicy,
    StateDefinition,
    Timeout,
    build_state_definition,
)
from aurum_core.decision_graph.trace import (
    DecisionTraceEntry,
    ExecutionError,
    ExecutionTrace,
    RecoveryAttempt,
    StateExecutionRecord,
    VerificationSnapshot,
)
from aurum_core.decision_graph.transitions import (
    TransitionRule,
    TransitionTable,
    build_transition_table,
)
from aurum_core.decision_graph.verification import (
    VerificationCheckResult,
    VerificationReport,
)

_NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _round_trip[T](value: T) -> T:
    result: T = pickle.loads(pickle.dumps(value))
    return result


def _state(name: str) -> StateDefinition:
    return build_state_definition(
        name=name,
        description="d",
        success_criteria="ok",
        failure_criteria="not ok",
        retry_policy=RetryPolicy(max_attempts=2),
        timeout=Timeout(seconds=5.0),
    )


def _handler_a(context: ExecutionContext) -> StateOutcome:
    return build_success_outcome(outputs={"a_ran": True})


def _handler_b(context: ExecutionContext) -> StateOutcome:
    return build_success_outcome(outputs={"b_ran": True})


def _sample_plan() -> ExecutionPlan:
    return build_execution_plan(
        plan_id="p", version="1", states=(_state("a"), _state("b"))
    )


def _sample_registry() -> NodeRegistry:
    return build_node_registry({"a": _handler_a, "b": _handler_b})


def _sample_table() -> TransitionTable:
    return build_transition_table(
        (
            TransitionRule(state="a", kind="success", next_state="b"),
            TransitionRule(state="b", kind="success", next_state="__complete__"),
        )
    )


def _sample_trace() -> ExecutionTrace:
    return run_graph(
        plan=_sample_plan(),
        registry=_sample_registry(),
        transitions=_sample_table(),
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r1",
        graph_version="v1",
        clock=lambda: _NOW,
    )


# --- states.py -------------------------------------------------------------------------


def test_retry_policy_round_trips() -> None:
    policy = RetryPolicy(max_attempts=3)
    assert _round_trip(policy) == policy


def test_timeout_round_trips() -> None:
    timeout = Timeout(seconds=5.0)
    assert _round_trip(timeout) == timeout


def test_state_definition_round_trips() -> None:
    state = _state("a")
    restored = _round_trip(state)
    assert restored == state
    assert isinstance(restored, StateDefinition)


# --- context.py / outcomes.py -----------------------------------------------------------


def test_execution_context_round_trips() -> None:
    context = build_execution_context({"x": 1, "y": [1, 2, {"z": "w"}]})
    restored = _round_trip(context)
    assert restored == context
    assert restored.get("y") == [1, 2, {"z": "w"}]


def test_success_outcome_round_trips() -> None:
    outcome = build_success_outcome(outputs={"a": 1}, metrics={"m": 2.0})
    assert _round_trip(outcome) == outcome


def test_failure_outcome_round_trips() -> None:
    outcome = build_failure_outcome(error="boom")
    restored = _round_trip(outcome)
    assert restored == outcome
    assert restored.error == "boom"


# --- plan.py -----------------------------------------------------------------------------


def test_execution_plan_round_trips() -> None:
    plan = _sample_plan()
    restored = _round_trip(plan)
    assert restored == plan
    assert restored.plan_hash == plan.plan_hash
    assert isinstance(restored, ExecutionPlan)


# --- registry.py (handlers must be module-level, never lambdas) -------------------------


def test_node_registry_round_trips() -> None:
    registry = _sample_registry()
    restored = _round_trip(registry)
    assert restored.names() == registry.names()
    outcome = restored.get("a")(build_execution_context())
    assert outcome.outputs == {"a_ran": True}


# --- dependency_graph.py -------------------------------------------------------------------


def test_dependency_edge_round_trips() -> None:
    edge = DependencyEdge(state="b", depends_on="a")
    assert _round_trip(edge) == edge


def test_dependency_graph_round_trips() -> None:
    graph = build_dependency_graph(
        states=("a", "b"), edges=(DependencyEdge(state="b", depends_on="a"),)
    )
    restored = _round_trip(graph)
    assert restored == graph
    assert isinstance(restored, DependencyGraph)
    assert restored.parallelizable_layers() == graph.parallelizable_layers()


# --- transitions.py ------------------------------------------------------------------------


def test_transition_rule_round_trips() -> None:
    rule = TransitionRule(state="a", kind="success", next_state="b")
    assert _round_trip(rule) == rule


def test_transition_table_round_trips() -> None:
    table = _sample_table()
    restored = _round_trip(table)
    assert restored == table
    assert restored.next_state(state="a", kind="success") == "b"


# --- recovery.py ---------------------------------------------------------------------------


def test_recovery_policy_round_trips() -> None:
    policy = RecoveryPolicy(max_attempts=3)
    assert _round_trip(policy) == policy


def test_recovery_step_round_trips() -> None:
    step = next_recovery_step(attempts_so_far=0, policy=RecoveryPolicy(max_attempts=3))
    restored = _round_trip(step)
    assert restored == step
    assert isinstance(restored, RecoveryStep)


# --- state_machine.py ----------------------------------------------------------------------


def test_transition_record_round_trips() -> None:
    record = TransitionRecord(
        from_state="pending",
        to_state="running",
        state_name=None,
        at=_NOW,
        duration_seconds=None,
    )
    assert _round_trip(record) == record


def test_state_machine_round_trips() -> None:
    machine = StateMachine().transition(
        to="running", state_name=None, at=_NOW, duration_seconds=None
    )
    restored = _round_trip(machine)
    assert restored == machine
    assert restored.current == "running"
    assert isinstance(restored, StateMachine)


# --- verification.py -----------------------------------------------------------------------


def test_verification_check_result_round_trips() -> None:
    result = VerificationCheckResult(name="freshness", passed=True, detail="fresh")
    assert _round_trip(result) == result


def test_verification_report_round_trips() -> None:
    report = VerificationReport(
        results=(
            VerificationCheckResult(name="freshness", passed=True, detail="fresh"),
        )
    )
    restored = _round_trip(report)
    assert restored == report
    assert restored.passed == report.passed


# --- trace.py --------------------------------------------------------------------------------


def test_execution_error_round_trips() -> None:
    error = ExecutionError(state_name="a", message="boom", at=_NOW)
    assert _round_trip(error) == error


def test_recovery_attempt_round_trips() -> None:
    attempt = RecoveryAttempt(
        state_name="a", kind="retry", attempt_number=1, succeeded=True, at=_NOW
    )
    assert _round_trip(attempt) == attempt


def test_decision_trace_entry_round_trips() -> None:
    entry = DecisionTraceEntry(
        state_name="a", outcome_kind="success", next_state_name="b", at=_NOW
    )
    assert _round_trip(entry) == entry


def test_execution_trace_round_trips() -> None:
    trace = _sample_trace()
    restored = _round_trip(trace)
    assert restored == trace
    assert isinstance(restored, ExecutionTrace)
    assert restored.to_json() == trace.to_json()


# --- observability.py ----------------------------------------------------------------------


def test_node_runtime_stats_round_trips() -> None:
    stats = NodeRuntimeStats(state_name="a", average_seconds=1.5, run_count=3)
    assert _round_trip(stats) == stats


def test_graph_metrics_round_trips() -> None:
    metrics = compute_metrics((_sample_trace(),))
    restored = _round_trip(metrics)
    assert restored == metrics
    assert isinstance(restored, GraphMetrics)


# --- round-tripped values are usable, not just equal -----------------------------------------


def test_round_tripped_plan_is_still_usable_to_run_a_real_graph() -> None:
    plan = _round_trip(_sample_plan())
    registry = _round_trip(_sample_registry())
    table = _round_trip(_sample_table())
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        run_id="r2",
        graph_version="v2",
        clock=lambda: _NOW,
    )
    assert trace.final_run_state == "completed"


def test_round_tripped_trace_json_export_matches_the_original() -> None:
    trace = _sample_trace()
    restored = _round_trip(trace)
    assert restored.to_json_dict() == trace.to_json_dict()


def test_round_tripped_execution_context_is_usable_with_with_values() -> None:
    context = build_execution_context({"x": 1})
    restored = _round_trip(context)
    updated = restored.with_values({"y": 2})
    assert updated.get("x") == 1
    assert updated.get("y") == 2


# --- Milestone 63: replay, provenance, explainability, reports ------------------------------


def test_state_execution_record_round_trips() -> None:
    record = StateExecutionRecord(
        state_name="x",
        inputs={"a": 1},
        outputs={"b": 2},
        metrics={},
        success=True,
        at=_NOW,
    )
    assert _round_trip(record) == record


def test_verification_snapshot_round_trips() -> None:
    snapshot = VerificationSnapshot(
        state_name="x",
        results=(VerificationCheckResult(name="freshness", passed=True, detail="ok"),),
        at=_NOW,
    )
    assert _round_trip(snapshot) == snapshot


def test_replay_event_round_trips() -> None:
    event = ReplayEvent(kind="transition", state_name="x", detail="d", at=_NOW)
    assert _round_trip(event) == event


def test_replay_result_round_trips_from_a_real_trace() -> None:
    trace = _sample_trace()
    result = replay_trace(trace)
    restored = _round_trip(result)
    assert restored == result
    assert isinstance(restored, ReplayResult)


def test_decision_provenance_round_trips_from_a_real_trace() -> None:
    plan = _sample_plan()
    trace = _sample_trace()
    provenance = build_decision_provenance(plan=plan, trace=trace)
    restored = _round_trip(provenance)
    assert restored == provenance
    assert isinstance(restored, DecisionProvenance)


def test_explanation_entry_round_trips() -> None:
    entry = ExplanationEntry(
        category="state_execution", state_name="x", reason="r", at=_NOW
    )
    assert _round_trip(entry) == entry


def test_graph_explanation_round_trips_from_a_real_trace() -> None:
    trace = _sample_trace()
    explanation = explain_execution(trace)
    restored = _round_trip(explanation)
    assert restored == explanation
    assert isinstance(restored, GraphExplanation)


def test_graph_execution_report_round_trips_from_a_real_trace() -> None:
    trace = _sample_trace()
    report = build_execution_report(trace, workflow_id="wf-1", plan_version="1")
    restored = _round_trip(report)
    assert restored == report
    assert isinstance(restored, GraphExecutionReport)
    assert restored.to_json() == report.to_json()
