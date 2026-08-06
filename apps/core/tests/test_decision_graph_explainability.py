"""`explain_execution` (Milestone 63, `docs/82` "Explainability
Engine")."""

from datetime import UTC, datetime

from aurum_core.decision_graph.context import build_execution_context
from aurum_core.decision_graph.engine import COMPLETE_SENTINEL, run_graph
from aurum_core.decision_graph.explainability import explain_execution
from aurum_core.decision_graph.outcomes import (
    build_failure_outcome,
    build_success_outcome,
)
from aurum_core.decision_graph.plan import build_execution_plan
from aurum_core.decision_graph.recovery import RecoveryPolicy
from aurum_core.decision_graph.registry import build_node_registry
from aurum_core.decision_graph.states import (
    RetryPolicy,
    StateDefinition,
    Timeout,
    build_state_definition,
)
from aurum_core.decision_graph.trace import ExecutionTrace
from aurum_core.decision_graph.transitions import TransitionRule, build_transition_table

_NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _state(name: str, max_attempts: int = 2) -> StateDefinition:
    return build_state_definition(
        name=name,
        description="d",
        success_criteria="ok",
        failure_criteria="not ok",
        retry_policy=RetryPolicy(max_attempts=max_attempts),
        timeout=Timeout(seconds=5.0),
    )


def _run_flaky_then_succeeds() -> ExecutionTrace:
    state = _state("flaky")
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
    state = _state("always_fails", max_attempts=1)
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


def _run_with_final_recommendation() -> ExecutionTrace:
    final = _state("final_recommendation")
    plan = build_execution_plan(plan_id="p", version="1", states=(final,))
    registry = build_node_registry(
        {
            "final_recommendation": lambda ctx: build_success_outcome(
                outputs={"recommendation": "hold", "final_confidence": 0.75}
            )
        }
    )
    transitions = build_transition_table(
        (
            TransitionRule(
                state="final_recommendation",
                kind="success",
                next_state=COMPLETE_SENTINEL,
            ),
        )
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
    )


# --- why each state executed --------------------------------------------------------------


def test_explains_why_each_state_executed() -> None:
    trace = _run_flaky_then_succeeds()
    explanation = explain_execution(trace)
    state_entries = explanation.entries_of("state_execution")
    assert len(state_entries) == 2
    assert "failed" in state_entries[0].reason
    assert "succeeded" in state_entries[1].reason


def test_state_execution_reason_mentions_real_outputs() -> None:
    trace = _run_flaky_then_succeeds()
    explanation = explain_execution(trace)
    succeeded = next(
        e for e in explanation.entries_of("state_execution") if "succeeded" in e.reason
    )
    assert "done" in succeeded.reason


# --- why transitions occurred ---------------------------------------------------------------


def test_explains_why_transitions_occurred() -> None:
    trace = _run_flaky_then_succeeds()
    explanation = explain_execution(trace)
    transitions = explanation.entries_of("transition")
    assert len(transitions) == 2
    assert "transitioned to 'recover'" in transitions[0].reason
    assert "outcome was 'failure'" in transitions[0].reason


# --- why retries/recovery/escalation happened ------------------------------------------------


def test_explains_why_retries_happened() -> None:
    trace = _run_flaky_then_succeeds()
    explanation = explain_execution(trace)
    retries = explanation.entries_of("retry")
    assert len(retries) == 1
    assert "recovery ladder" in retries[0].reason


def test_explains_why_recovery_was_triggered() -> None:
    trace = _run_always_fails(max_attempts=3)
    explanation = explain_execution(trace)
    recoveries = explanation.entries_of("recovery")
    assert len(recoveries) == 1
    assert "alternative_strategy" in recoveries[0].reason


def test_explains_why_escalation_occurred() -> None:
    trace = _run_always_fails(max_attempts=1)
    explanation = explain_execution(trace)
    escalations = explanation.entries_of("escalation")
    assert len(escalations) == 1
    assert "exhausted" in escalations[0].reason


# --- why the final recommendation was produced -----------------------------------------------


def test_explains_why_the_final_recommendation_was_produced() -> None:
    trace = _run_with_final_recommendation()
    explanation = explain_execution(trace)
    finals = explanation.entries_of("final_recommendation")
    assert len(finals) == 1
    assert "0.75" in finals[0].reason
    assert "hold" in finals[0].reason


def test_no_final_recommendation_entry_when_no_such_state_ran() -> None:
    state = _state("unrelated")
    plan = build_execution_plan(plan_id="p", version="1", states=(state,))
    registry = build_node_registry({"unrelated": lambda ctx: build_success_outcome()})
    transitions = build_transition_table(
        (
            TransitionRule(
                state="unrelated", kind="success", next_state=COMPLETE_SENTINEL
            ),
        )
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
    explanation = explain_execution(trace)
    assert explanation.entries_of("final_recommendation") == ()


# --- summary -------------------------------------------------------------------------------


def test_summary_mentions_final_state_and_state_count() -> None:
    trace = _run_flaky_then_succeeds()
    explanation = explain_execution(trace)
    assert "completed" in explanation.summary
    assert "2 state invocation" in explanation.summary


def test_summary_mentions_confidence_when_present() -> None:
    trace = _run_with_final_recommendation()
    explanation = explain_execution(trace)
    assert "0.75" in explanation.summary


def test_summary_omits_confidence_when_absent() -> None:
    trace = _run_flaky_then_succeeds()
    explanation = explain_execution(trace)
    assert "confidence" not in explanation.summary.lower()


# --- never re-runs business logic -----------------------------------------------------------


def test_explain_execution_signature_takes_only_a_trace() -> None:
    import inspect

    sig = inspect.signature(explain_execution)
    assert list(sig.parameters) == ["trace"]


# --- determinism -----------------------------------------------------------------------------


def test_explanation_is_deterministic() -> None:
    trace = _run_flaky_then_succeeds()
    first = explain_execution(trace)
    second = explain_execution(trace)
    assert first == second
