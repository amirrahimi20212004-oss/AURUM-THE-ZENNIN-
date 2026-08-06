"""`build_execution_report` (Milestone 63, `docs/82` "Execution
Reports")."""

import json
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
from aurum_core.decision_graph.reports import build_execution_report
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


def _run_success_with_complete_and_confidence() -> ExecutionTrace:
    complete = _state("complete")
    plan = build_execution_plan(plan_id="p", version="1", states=(complete,))
    registry = build_node_registry(
        {
            "complete": lambda ctx: build_success_outcome(
                outputs={
                    "summary": {"recommendation": "hold"},
                    "final_confidence": 0.9,
                }
            )
        }
    )
    transitions = build_transition_table(
        (
            TransitionRule(
                state="complete", kind="success", next_state=COMPLETE_SENTINEL
            ),
        )
    )
    return run_graph(
        plan=plan,
        registry=registry,
        transitions=transitions,
        recovery_policy=RecoveryPolicy(max_attempts=1),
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


# --- every named field -------------------------------------------------------------------


def test_report_carries_run_id_and_graph_version() -> None:
    trace = _run_success_with_complete_and_confidence()
    report = build_execution_report(trace, workflow_id="wf-1", plan_version="3")
    assert report.run_id == trace.run_id
    assert report.graph_version == trace.graph_version
    assert report.workflow_id == "wf-1"
    assert report.plan_version == "3"


def test_report_defaults_workflow_and_plan_version_to_none() -> None:
    trace = _run_success_with_complete_and_confidence()
    report = build_execution_report(trace)
    assert report.workflow_id is None
    assert report.plan_version is None


def test_report_total_runtime_matches_trace() -> None:
    trace = _run_success_with_complete_and_confidence()
    report = build_execution_report(trace)
    assert report.total_runtime_seconds == trace.execution_time_seconds()


def test_report_per_state_runtime_covers_every_executed_state() -> None:
    trace = _run_success_with_complete_and_confidence()
    report = build_execution_report(trace)
    assert {s.state_name for s in report.per_state_runtime} == {"complete"}


def test_report_success_true_on_completion() -> None:
    trace = _run_success_with_complete_and_confidence()
    report = build_execution_report(trace)
    assert report.success is True


def test_report_success_false_on_escalation() -> None:
    trace = _run_always_fails(max_attempts=1)
    report = build_execution_report(trace)
    assert report.success is False


def test_report_final_confidence_surfaced() -> None:
    trace = _run_success_with_complete_and_confidence()
    report = build_execution_report(trace)
    assert report.final_confidence == 0.9


def test_report_recommendation_summary_from_complete_state() -> None:
    trace = _run_success_with_complete_and_confidence()
    report = build_execution_report(trace)
    assert report.recommendation_summary == "{'recommendation': 'hold'}"


def test_report_recommendation_summary_none_when_absent() -> None:
    trace = _run_always_fails(max_attempts=1)
    report = build_execution_report(trace)
    assert report.recommendation_summary is None


def test_report_counts_retry_recovery_escalation_transition() -> None:
    trace = _run_always_fails(max_attempts=1)
    report = build_execution_report(trace)
    # max_attempts=1: one retry permitted, then escalate on the next failure.
    assert report.retry_count == 1
    assert report.recovery_count == 2
    assert report.escalation_count == 1
    assert report.transition_count == len(trace.state_history)


# --- serialization -----------------------------------------------------------------------


def test_report_to_json_round_trips() -> None:
    trace = _run_success_with_complete_and_confidence()
    report = build_execution_report(trace, workflow_id="wf-1", plan_version="3")
    decoded = json.loads(report.to_json())
    assert decoded["run_id"] == trace.run_id
    assert decoded["workflow_id"] == "wf-1"
    assert decoded["success"] is True


def test_report_to_json_is_deterministic() -> None:
    trace = _run_success_with_complete_and_confidence()
    report = build_execution_report(trace)
    assert report.to_json() == report.to_json()


# --- reuses observability.compute_metrics, doesn't duplicate it -------------------------------


def test_report_per_state_runtime_matches_compute_metrics() -> None:
    from aurum_core.decision_graph.observability import compute_metrics

    trace = _run_success_with_complete_and_confidence()
    report = build_execution_report(trace)
    metrics = compute_metrics((trace,))
    assert report.per_state_runtime == metrics.node_runtime
