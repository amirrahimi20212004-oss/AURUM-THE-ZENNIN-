"""`build_decision_provenance` (Milestone 63, `docs/82` "Decision
Provenance")."""

from datetime import UTC, datetime

from aurum_core.decision_graph.context import build_execution_context
from aurum_core.decision_graph.engine import COMPLETE_SENTINEL, run_graph
from aurum_core.decision_graph.outcomes import (
    build_failure_outcome,
    build_success_outcome,
)
from aurum_core.decision_graph.plan import ExecutionPlan, build_execution_plan
from aurum_core.decision_graph.provenance import build_decision_provenance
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
from aurum_core.decision_graph.verification import VerificationCheckResult

_NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _state(name: str, **inputs_outputs: tuple[str, ...]) -> StateDefinition:
    return build_state_definition(
        name=name,
        description="d",
        success_criteria="ok",
        failure_criteria="not ok",
        retry_policy=RetryPolicy(max_attempts=2),
        timeout=Timeout(seconds=5.0),
        **inputs_outputs,
    )


def _plan_with_validation_and_final() -> tuple[ExecutionPlan, dict[str, object]]:
    planning = _state("planning", outputs=("objective_confirmed",))
    validation = _state("data_validation", inputs=("objective_confirmed",))
    final = _state("final_recommendation")
    plan = build_execution_plan(
        plan_id="p", version="7", states=(planning, validation, final)
    )
    registry = build_node_registry(
        {
            "planning": lambda ctx: build_success_outcome(
                outputs={"objective_confirmed": True}
            ),
            "data_validation": lambda ctx: build_success_outcome(
                outputs={"validated": True}
            ),
            "final_recommendation": lambda ctx: build_success_outcome(
                outputs={"recommendation": "hold", "final_confidence": 0.8}
            ),
        }
    )
    transitions = build_transition_table(
        (
            TransitionRule(
                state="planning", kind="success", next_state="data_validation"
            ),
            TransitionRule(
                state="data_validation",
                kind="success",
                next_state="final_recommendation",
            ),
            TransitionRule(
                state="final_recommendation",
                kind="success",
                next_state=COMPLETE_SENTINEL,
            ),
        )
    )
    return plan, {"registry": registry, "transitions": transitions}


def _run(
    plan: ExecutionPlan,
    wiring: dict[str, object],
    *,
    recovery_policy: RecoveryPolicy | None = None,
    **run_kwargs: object,
) -> ExecutionTrace:
    return run_graph(
        plan=plan,
        registry=wiring["registry"],  # type: ignore[arg-type]
        transitions=wiring["transitions"],  # type: ignore[arg-type]
        recovery_policy=recovery_policy or RecoveryPolicy(max_attempts=2),
        initial_context=build_execution_context({}),
        run_id="r1",
        graph_version=plan.plan_hash,
        clock=lambda: _NOW,
        **run_kwargs,  # type: ignore[arg-type]
    )


# --- plan/graph identity fields -----------------------------------------------------------


def test_provenance_carries_plan_and_graph_version() -> None:
    plan, wiring = _plan_with_validation_and_final()
    trace = _run(plan, wiring)
    provenance = build_decision_provenance(plan=plan, trace=trace)
    assert provenance.plan_id == "p"
    assert provenance.plan_version == "7"
    assert provenance.plan_hash == plan.plan_hash
    assert provenance.graph_version == trace.graph_version


def test_provenance_state_sequence_matches_actual_execution_order() -> None:
    plan, wiring = _plan_with_validation_and_final()
    trace = _run(plan, wiring)
    provenance = build_decision_provenance(plan=plan, trace=trace)
    assert provenance.state_sequence == (
        "planning",
        "data_validation",
        "final_recommendation",
    )


# --- inputs/outputs ------------------------------------------------------------------------


def test_provenance_execution_records_carry_real_inputs_and_outputs() -> None:
    plan, wiring = _plan_with_validation_and_final()
    trace = _run(plan, wiring)
    provenance = build_decision_provenance(plan=plan, trace=trace)
    validation_record = next(
        r for r in provenance.execution_records if r.state_name == "data_validation"
    )
    assert validation_record.inputs == {"objective_confirmed": True}
    assert validation_record.outputs == {"validated": True}
    assert validation_record.success is True


def test_provenance_captures_partial_inputs_on_a_missing_input_failure() -> None:
    needs_missing = _state("needs_missing", inputs=("never_produced",))
    plan = build_execution_plan(plan_id="p", version="1", states=(needs_missing,))
    registry = build_node_registry(
        {"needs_missing": lambda ctx: build_success_outcome()}
    )
    transitions = build_transition_table(
        (
            TransitionRule(
                state="needs_missing", kind="success", next_state=COMPLETE_SENTINEL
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
    provenance = build_decision_provenance(plan=plan, trace=trace)
    record = provenance.execution_records[0]
    assert record.inputs == {}
    assert record.success is False


# --- validation vs verification, kept distinct ---------------------------------------------


def test_provenance_validation_results_only_covers_the_data_validation_state() -> None:
    plan, wiring = _plan_with_validation_and_final()
    trace = _run(plan, wiring)
    provenance = build_decision_provenance(plan=plan, trace=trace)
    assert len(provenance.validation_results) == 1
    assert provenance.validation_results[0].state_name == "data_validation"


def test_provenance_validation_results_empty_when_no_data_validation_state_exists() -> (
    None
):
    only = _state("only")
    plan = build_execution_plan(plan_id="p", version="1", states=(only,))
    registry = build_node_registry({"only": lambda ctx: build_success_outcome()})
    transitions = build_transition_table(
        (TransitionRule(state="only", kind="success", next_state=COMPLETE_SENTINEL),)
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
    provenance = build_decision_provenance(plan=plan, trace=trace)
    assert provenance.validation_results == ()


def test_provenance_verification_results_capture_a_passing_check() -> None:
    plan, wiring = _plan_with_validation_and_final()
    passing_check = lambda ctx: VerificationCheckResult(  # noqa: E731
        name="freshness", passed=True, detail="ok"
    )
    trace = _run(
        plan,
        wiring,
        verification_checks=(passing_check,),
        verify_before_state="final_recommendation",
    )
    provenance = build_decision_provenance(plan=plan, trace=trace)
    assert len(provenance.verification_results) == 1
    assert provenance.verification_results[0].passed is True
    assert provenance.verification_results[0].results[0].name == "freshness"


def test_provenance_verification_results_capture_a_failing_check() -> None:
    plan, wiring = _plan_with_validation_and_final()
    failing_check = lambda ctx: VerificationCheckResult(  # noqa: E731
        name="freshness", passed=False, detail="stale"
    )
    trace = _run(
        plan,
        wiring,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        verification_checks=(failing_check,),
        verify_before_state="final_recommendation",
    )
    provenance = build_decision_provenance(plan=plan, trace=trace)
    assert len(provenance.verification_results) >= 1
    assert all(not v.passed for v in provenance.verification_results)


# --- confidence, recovery, escalation, final outcome ----------------------------------------


def test_provenance_final_confidence_is_surfaced_unchanged() -> None:
    plan, wiring = _plan_with_validation_and_final()
    trace = _run(plan, wiring)
    provenance = build_decision_provenance(plan=plan, trace=trace)
    assert provenance.final_confidence == 0.8


def test_provenance_final_confidence_none_when_never_reported() -> None:
    only = _state("only")
    plan = build_execution_plan(plan_id="p", version="1", states=(only,))
    registry = build_node_registry({"only": lambda ctx: build_success_outcome()})
    transitions = build_transition_table(
        (TransitionRule(state="only", kind="success", next_state=COMPLETE_SENTINEL),)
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
    provenance = build_decision_provenance(plan=plan, trace=trace)
    assert provenance.final_confidence is None


def test_provenance_recovery_events_and_escalations_are_distinguished() -> None:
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
    provenance = build_decision_provenance(plan=plan, trace=trace)
    # max_attempts=1 permits one real attempt (a "retry") before the
    # *next* failure escalates -- two recovery_events total, not one.
    assert len(provenance.recovery_events) == 2
    assert [e.kind for e in provenance.recovery_events] == ["retry", "escalate"]
    assert len(provenance.escalations) == 1
    assert provenance.escalations[0].kind == "escalate"
    assert provenance.final_outcome == "escalated"


def test_provenance_final_outcome_matches_trace() -> None:
    plan, wiring = _plan_with_validation_and_final()
    trace = _run(plan, wiring)
    provenance = build_decision_provenance(plan=plan, trace=trace)
    assert provenance.final_outcome == trace.final_run_state == "completed"


# --- serialization ---------------------------------------------------------------------------


def test_provenance_to_json_dict_is_json_safe() -> None:
    import json

    plan, wiring = _plan_with_validation_and_final()
    trace = _run(plan, wiring)
    provenance = build_decision_provenance(plan=plan, trace=trace)
    encoded = json.dumps(provenance.to_json_dict())
    decoded = json.loads(encoded)
    assert decoded["plan_id"] == "p"
    assert decoded["final_outcome"] == "completed"
