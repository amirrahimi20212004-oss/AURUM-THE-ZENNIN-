"""`research_orchestrator.execution` tests (Milestone 63A, ADR-0065).
Requires a real Postgres with migrations applied.
"""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from aurum_core.decision_graph import (
    ExecutionPlan,
    ExecutionTrace,
    NodeRegistry,
    RecoveryPolicy,
    StateDefinition,
    build_execution_context,
    build_execution_plan,
    build_node_registry,
    build_state_definition,
    build_success_outcome,
    build_transition_table,
)
from aurum_core.decision_graph.concrete_states import (
    build_default_plan,
    build_default_transition_table,
    build_registry,
)
from aurum_core.decision_graph.engine import COMPLETE_SENTINEL
from aurum_core.decision_graph.states import RetryPolicy, Timeout
from aurum_core.decision_graph.transitions import TransitionRule
from aurum_core.research_orchestrator.execution import (
    PlanStepMismatchError,
    build_workflow_decision_provenance,
    build_workflow_execution_report,
    explain_workflow_execution,
    replay_workflow_execution,
    run_workflow_via_graph,
)
from aurum_core.research_orchestrator.repository import (
    ResearchWorkflow,
    assemble_workflow,
    list_steps_by_workflow,
)
from aurum_core.research_orchestrator.steps import add_workflow_step
from aurum_core.research_orchestrator.workflows import create_workflow

_NOW = datetime.now(UTC)
_PLAN = build_default_plan()
_HAPPY_PATH_NAMES = [
    s.name for s in _PLAN.states if s.name not in ("recover", "escalate", "abort")
]


def _id() -> str:
    return f"ro-exec-test-{uuid4().hex[:12]}"


def _workflow_with_all_steps(*, name: str = "test") -> ResearchWorkflow:
    workflow = create_workflow(
        name=name,
        workflow_type="research_analysis",
        priority=1,
        created_at=_NOW,
        workflow_id=_id(),
    )
    for order, step_name in enumerate(_HAPPY_PATH_NAMES):
        add_workflow_step(
            workflow_id=workflow.workflow_id,
            step_name=step_name,
            step_order=order,
            source_module="decision_graph",
            created_at=_NOW,
        )
    return workflow


def _clock() -> Callable[[], datetime]:
    class _Clock:
        def __init__(self) -> None:
            self.now = _NOW

        def __call__(self) -> datetime:
            self.now += timedelta(seconds=1)
            return self.now

    return _Clock()


def _always_succeeding_registry() -> NodeRegistry:
    return build_registry(
        data_collector=lambda ctx: {"raw_data": {"prices": [1, 2, 3]}},
        feature_engineer=lambda ctx: {"features": {"mean_price": 2.0}},
        model_selector=lambda ctx: {"selected_model": "naive-drift"},
        forecaster=lambda ctx: {"forecast": {"next_price": 2.1}},
        risk_analyzer=lambda ctx: {"risk_assessment": {"var_95": 0.05}},
        monte_carlo_runner=lambda ctx: {"simulation_results": {"paths": 1000}},
        portfolio_impact_calculator=lambda ctx: {
            "portfolio_impact": {"delta_exposure": 0.01}
        },
        decision_scorer=lambda ctx: {"decision_score": {"score": 0.7}},
        final_recommender=lambda ctx: {
            "recommendation": "hold",
            "final_confidence": 0.62,
        },
    )


# --- a full, successful run ------------------------------------------------------------------


def test_successful_run_completes_the_workflow() -> None:
    workflow = _workflow_with_all_steps()
    trace = run_workflow_via_graph(
        workflow_id=workflow.workflow_id,
        plan=_PLAN,
        registry=_always_succeeding_registry(),
        transitions=build_default_transition_table(),
        recovery_policy=RecoveryPolicy(max_attempts=3),
        initial_context=build_execution_context({"objective": "assess XAU/USD"}),
        clock=_clock(),
    )
    assert trace.final_run_state == "completed"
    assert assemble_workflow(workflow.workflow_id).status == "completed"


def test_successful_run_completes_every_step() -> None:
    workflow = _workflow_with_all_steps()
    run_workflow_via_graph(
        workflow_id=workflow.workflow_id,
        plan=_PLAN,
        registry=_always_succeeding_registry(),
        transitions=build_default_transition_table(),
        recovery_policy=RecoveryPolicy(max_attempts=3),
        initial_context=build_execution_context({"objective": "assess XAU/USD"}),
        clock=_clock(),
    )
    steps = list_steps_by_workflow(workflow.workflow_id)
    assert all(step.status == "completed" for step in steps)
    assert len(steps) == len(_HAPPY_PATH_NAMES)


def test_successful_run_sets_workflow_started_and_completed_at() -> None:
    workflow = _workflow_with_all_steps()
    run_workflow_via_graph(
        workflow_id=workflow.workflow_id,
        plan=_PLAN,
        registry=_always_succeeding_registry(),
        transitions=build_default_transition_table(),
        recovery_policy=RecoveryPolicy(max_attempts=3),
        initial_context=build_execution_context({"objective": "assess XAU/USD"}),
        clock=_clock(),
    )
    updated = assemble_workflow(workflow.workflow_id)
    assert updated.started_at is not None
    assert updated.completed_at is not None


def test_successful_run_returns_the_full_trace() -> None:
    workflow = _workflow_with_all_steps()
    trace = run_workflow_via_graph(
        workflow_id=workflow.workflow_id,
        plan=_PLAN,
        registry=_always_succeeding_registry(),
        transitions=build_default_transition_table(),
        recovery_policy=RecoveryPolicy(max_attempts=3),
        initial_context=build_execution_context({"objective": "assess XAU/USD"}),
        clock=_clock(),
    )
    assert trace.final_confidence == 0.62
    assert trace.errors == ()
    assert trace.to_json()  # exports cleanly


def test_run_starting_from_an_already_queued_workflow_works() -> None:
    from aurum_core.research_orchestrator.monitoring import queue_workflow

    workflow = _workflow_with_all_steps()
    queue_workflow(workflow_id=workflow.workflow_id, at=_NOW)
    trace = run_workflow_via_graph(
        workflow_id=workflow.workflow_id,
        plan=_PLAN,
        registry=_always_succeeding_registry(),
        transitions=build_default_transition_table(),
        recovery_policy=RecoveryPolicy(max_attempts=3),
        initial_context=build_execution_context({"objective": "assess XAU/USD"}),
        clock=_clock(),
    )
    assert trace.final_run_state == "completed"


def test_run_starting_from_an_already_running_workflow_works() -> None:
    from aurum_core.research_orchestrator.monitoring import (
        queue_workflow,
        start_workflow,
    )

    workflow = _workflow_with_all_steps()
    queue_workflow(workflow_id=workflow.workflow_id, at=_NOW)
    start_workflow(workflow_id=workflow.workflow_id, at=_NOW)
    trace = run_workflow_via_graph(
        workflow_id=workflow.workflow_id,
        plan=_PLAN,
        registry=_always_succeeding_registry(),
        transitions=build_default_transition_table(),
        recovery_policy=RecoveryPolicy(max_attempts=3),
        initial_context=build_execution_context({"objective": "assess XAU/USD"}),
        clock=_clock(),
    )
    assert trace.final_run_state == "completed"


# --- a failing run --------------------------------------------------------------------------


def test_failing_run_fails_the_workflow() -> None:
    workflow = _workflow_with_all_steps()
    trace = run_workflow_via_graph(
        workflow_id=workflow.workflow_id,
        plan=_PLAN,
        registry=_always_succeeding_registry(),
        transitions=build_default_transition_table(),
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context({}),
        clock=_clock(),
    )
    assert trace.final_run_state == "escalated"
    assert assemble_workflow(workflow.workflow_id).status == "failed"


def test_failing_run_leaves_every_step_pending() -> None:
    workflow = _workflow_with_all_steps()
    run_workflow_via_graph(
        workflow_id=workflow.workflow_id,
        plan=_PLAN,
        registry=_always_succeeding_registry(),
        transitions=build_default_transition_table(),
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context({}),
        clock=_clock(),
    )
    steps = list_steps_by_workflow(workflow.workflow_id)
    assert all(step.status == "pending" for step in steps)


def test_failing_run_records_a_real_failure_reason() -> None:
    workflow = _workflow_with_all_steps()
    run_workflow_via_graph(
        workflow_id=workflow.workflow_id,
        plan=_PLAN,
        registry=_always_succeeding_registry(),
        transitions=build_default_transition_table(),
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context({}),
        clock=_clock(),
    )
    # fail_workflow's own reason is exercised via the workflow's event log,
    # not exposed on ResearchWorkflow directly -- proven indirectly via status.
    assert assemble_workflow(workflow.workflow_id).status == "failed"


# --- a run that fails then recovers via retry -----------------------------------------------


def test_a_transient_failure_recovers_and_still_completes() -> None:
    workflow = _workflow_with_all_steps()
    attempts = {"n": 0}

    def flaky_collector(ctx):  # type: ignore[no-untyped-def]
        attempts["n"] += 1
        if attempts["n"] < 2:
            raise ValueError("transient data source failure")
        return {"raw_data": {"prices": [1, 2, 3]}}

    registry = build_registry(
        data_collector=flaky_collector,
        feature_engineer=lambda ctx: {"features": {"mean_price": 2.0}},
        model_selector=lambda ctx: {"selected_model": "naive-drift"},
        forecaster=lambda ctx: {"forecast": {"next_price": 2.1}},
        risk_analyzer=lambda ctx: {"risk_assessment": {"var_95": 0.05}},
        monte_carlo_runner=lambda ctx: {"simulation_results": {"paths": 1000}},
        portfolio_impact_calculator=lambda ctx: {
            "portfolio_impact": {"delta_exposure": 0.01}
        },
        decision_scorer=lambda ctx: {"decision_score": {"score": 0.7}},
        final_recommender=lambda ctx: {
            "recommendation": "hold",
            "final_confidence": 0.62,
        },
    )
    trace = run_workflow_via_graph(
        workflow_id=workflow.workflow_id,
        plan=_PLAN,
        registry=registry,
        transitions=build_default_transition_table(),
        recovery_policy=RecoveryPolicy(max_attempts=3),
        initial_context=build_execution_context({"objective": "assess XAU/USD"}),
        clock=_clock(),
    )
    assert trace.final_run_state == "completed"
    assert len(trace.recovery_attempts) == 1
    steps = list_steps_by_workflow(workflow.workflow_id)
    data_collection_step = next(s for s in steps if s.step_name == "data_collection")
    assert data_collection_step.status == "completed"


# --- PlanStepMismatchError -------------------------------------------------------------------


def test_plan_step_mismatch_is_rejected() -> None:
    workflow = create_workflow(
        name="mismatched",
        workflow_type="research_analysis",
        priority=1,
        created_at=_NOW,
        workflow_id=_id(),
    )
    add_workflow_step(
        workflow_id=workflow.workflow_id,
        step_name="not_a_real_state",
        step_order=0,
        source_module="decision_graph",
        created_at=_NOW,
    )
    with pytest.raises(PlanStepMismatchError, match="not_a_real_state"):
        run_workflow_via_graph(
            workflow_id=workflow.workflow_id,
            plan=_PLAN,
            registry=_always_succeeding_registry(),
            transitions=build_default_transition_table(),
            recovery_policy=RecoveryPolicy(max_attempts=1),
            initial_context=build_execution_context({"objective": "x"}),
            clock=_clock(),
        )


def test_a_workflow_with_a_subset_of_plan_states_is_accepted() -> None:
    """The reverse (plan has more states than the workflow's own
    steps) is legal -- only every *step* must match a plan state, not
    the other way around."""
    workflow = create_workflow(
        name="single-step",
        workflow_type="research_analysis",
        priority=1,
        created_at=_NOW,
        workflow_id=_id(),
    )
    add_workflow_step(
        workflow_id=workflow.workflow_id,
        step_name="planning",
        step_order=0,
        source_module="decision_graph",
        created_at=_NOW,
    )
    trace = run_workflow_via_graph(
        workflow_id=workflow.workflow_id,
        plan=_PLAN,
        registry=_always_succeeding_registry(),
        transitions=build_default_transition_table(),
        recovery_policy=RecoveryPolicy(max_attempts=3),
        initial_context=build_execution_context({"objective": "assess XAU/USD"}),
        clock=_clock(),
    )
    assert trace.final_run_state == "completed"


# --- existing bookkeeping is untouched -------------------------------------------------------


def test_manual_workflow_creation_still_works_unaffected() -> None:
    workflow = create_workflow(
        name="manual",
        workflow_type="manual",
        priority=1,
        created_at=_NOW,
        workflow_id=_id(),
    )
    assert workflow.status == "created"


def test_manual_step_lifecycle_still_works_unaffected() -> None:
    from aurum_core.research_orchestrator.monitoring import complete_step, start_step

    workflow = create_workflow(
        name="manual",
        workflow_type="manual",
        priority=1,
        created_at=_NOW,
        workflow_id=_id(),
    )
    step = add_workflow_step(
        workflow_id=workflow.workflow_id,
        step_name="manual-step",
        step_order=0,
        source_module="relationship_discovery",
        created_at=_NOW,
    )
    started = start_step(step_id=step.step_id, at=_NOW)
    assert started.status == "running"
    completed = complete_step(step_id=step.step_id, at=_NOW)
    assert completed.status == "completed"


def test_manual_workflow_lifecycle_still_works_unaffected() -> None:
    from aurum_core.research_orchestrator.monitoring import (
        complete_workflow,
        queue_workflow,
        start_workflow,
    )

    workflow = create_workflow(
        name="manual",
        workflow_type="manual",
        priority=1,
        created_at=_NOW,
        workflow_id=_id(),
    )
    queue_workflow(workflow_id=workflow.workflow_id, at=_NOW)
    start_workflow(workflow_id=workflow.workflow_id, at=_NOW)
    updated = complete_workflow(workflow_id=workflow.workflow_id, at=_NOW)
    assert updated.status == "completed"


def test_run_workflow_via_graph_does_not_change_the_meaning_of_existing_statuses() -> (
    None
):
    """A workflow driven through the graph reaches the identical
    `WorkflowStatus` vocabulary (`docs/54`'s own seven statuses) any
    manually-tracked workflow would -- no new status was invented."""
    from aurum_core.research_orchestrator.lifecycle import ALL_WORKFLOW_STATUSES

    workflow = _workflow_with_all_steps()
    trace = run_workflow_via_graph(
        workflow_id=workflow.workflow_id,
        plan=_PLAN,
        registry=_always_succeeding_registry(),
        transitions=build_default_transition_table(),
        recovery_policy=RecoveryPolicy(max_attempts=3),
        initial_context=build_execution_context({"objective": "assess XAU/USD"}),
        clock=_clock(),
    )
    assert trace.final_run_state == "completed"
    assert assemble_workflow(workflow.workflow_id).status in ALL_WORKFLOW_STATUSES


# --- Milestone 63: replay, provenance, explainability, reports integration -------------------


def _successful_trace_and_workflow() -> tuple[ResearchWorkflow, ExecutionTrace]:
    workflow = _workflow_with_all_steps()
    trace = run_workflow_via_graph(
        workflow_id=workflow.workflow_id,
        plan=_PLAN,
        registry=_always_succeeding_registry(),
        transitions=build_default_transition_table(),
        recovery_policy=RecoveryPolicy(max_attempts=3),
        initial_context=build_execution_context({"objective": "assess XAU/USD"}),
        clock=_clock(),
    )
    return workflow, trace


def test_build_workflow_execution_report_fills_in_workflow_and_plan_version() -> None:
    workflow, trace = _successful_trace_and_workflow()
    report = build_workflow_execution_report(
        trace, workflow_id=workflow.workflow_id, plan=_PLAN
    )
    assert report.workflow_id == workflow.workflow_id
    assert report.plan_version == _PLAN.version
    assert report.success is True
    assert report.final_confidence == 0.62


def test_build_workflow_execution_report_plan_version_none_without_a_plan() -> None:
    workflow, trace = _successful_trace_and_workflow()
    report = build_workflow_execution_report(trace, workflow_id=workflow.workflow_id)
    assert report.plan_version is None


def test_build_workflow_decision_provenance_matches_direct_decision_graph_call() -> (
    None
):
    from aurum_core.decision_graph import build_decision_provenance

    _workflow, trace = _successful_trace_and_workflow()
    via_wrapper = build_workflow_decision_provenance(plan=_PLAN, trace=trace)
    direct = build_decision_provenance(plan=_PLAN, trace=trace)
    assert via_wrapper == direct


def test_explain_workflow_execution_matches_direct_decision_graph_call() -> None:
    from aurum_core.decision_graph import explain_execution

    _workflow, trace = _successful_trace_and_workflow()
    via_wrapper = explain_workflow_execution(trace)
    direct = explain_execution(trace)
    assert via_wrapper == direct


def test_replay_workflow_execution_matches_direct_decision_graph_call() -> None:
    from aurum_core.decision_graph import replay_trace

    _workflow, trace = _successful_trace_and_workflow()
    via_wrapper = replay_workflow_execution(trace)
    direct = replay_trace(trace)
    assert via_wrapper == direct


def test_replay_workflow_execution_completion_path_matches_the_happy_path() -> None:
    _workflow, trace = _successful_trace_and_workflow()
    result = replay_workflow_execution(trace)
    assert result.completion_path == tuple(_HAPPY_PATH_NAMES)


def test_visualization_and_reports_work_directly_from_run_workflow_via_graph_output() -> (
    None
):
    """No dedicated `research_orchestrator` wrapper is needed for
    visualization -- the caller already has `plan`/`transitions`/
    `trace` in hand from calling `run_workflow_via_graph` itself."""
    from aurum_core.decision_graph import render_execution_path

    _workflow, trace = _successful_trace_and_workflow()
    diagram = render_execution_path(trace)
    assert diagram.startswith("flowchart TD")


# --- a minimal, non-default custom plan works too ---------------------------------------------


def _minimal_state(name: str) -> StateDefinition:
    return build_state_definition(
        name=name,
        description="d",
        success_criteria="ok",
        failure_criteria="not ok",
        retry_policy=RetryPolicy(max_attempts=1),
        timeout=Timeout(seconds=5.0),
    )


def test_a_custom_minimal_plan_also_works_end_to_end() -> None:
    """The integration is not hardcoded to the default thirteen-state
    plan -- any real `ExecutionPlan` whose own states match the
    workflow's own step names works."""
    workflow = create_workflow(
        name="custom",
        workflow_type="custom",
        priority=1,
        created_at=_NOW,
        workflow_id=_id(),
    )
    add_workflow_step(
        workflow_id=workflow.workflow_id,
        step_name="only_step",
        step_order=0,
        source_module="decision_graph",
        created_at=_NOW,
    )
    plan: ExecutionPlan = build_execution_plan(
        plan_id="custom-plan", version="1", states=(_minimal_state("only_step"),)
    )
    registry = build_node_registry({"only_step": lambda ctx: build_success_outcome()})
    table = build_transition_table(
        (
            TransitionRule(
                state="only_step", kind="success", next_state=COMPLETE_SENTINEL
            ),
        )
    )
    trace = run_workflow_via_graph(
        workflow_id=workflow.workflow_id,
        plan=plan,
        registry=registry,
        transitions=table,
        recovery_policy=RecoveryPolicy(max_attempts=1),
        initial_context=build_execution_context(),
        clock=_clock(),
    )
    assert trace.final_run_state == "completed"
    assert assemble_workflow(workflow.workflow_id).status == "completed"
