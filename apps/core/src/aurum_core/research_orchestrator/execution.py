"""`run_workflow_via_graph` (Milestone 63A, ADR-0065) -- the one new,
optional entry point this module gains: actually drives a
`ResearchWorkflow`'s own steps through `aurum_core.decision_graph`'s
state machine, then replays the resulting `ExecutionTrace` into this
package's own already-existing bookkeeping calls (`monitoring.
start_step`/`complete_step`/`complete_workflow`/`fail_workflow`/
`archive_workflow`) -- so the workflow's own event log faithfully
records what the graph actually did.

**Purely additive.** Every pre-existing function in this package
(`workflows.create_workflow`, `steps.add_workflow_step`, every
`monitoring.*` operation, every `repository.*` read) remains fully
usable standalone, completely unchanged -- this module is a new
*consumer* of them, calling the identical public functions any other
caller already could, never a replacement or a modified code path. A
workflow tracked entirely by hand, the way every workflow has been
tracked since Milestone 36, still works exactly as it always has.

**`research_orchestrator` still never executes research itself.**
Every one of `decision_graph`'s own thirteen states is a real,
pluggable seam (`decision_graph.concrete_states`) -- the real
forecasting/risk/portfolio logic a caller injects there is what
actually runs; this module's own job is purely to keep this package's
existing bookkeeping in sync with what already happened.
"""

from collections.abc import Callable
from datetime import UTC, datetime

from aurum_core.common.identifiers import new_id
from aurum_core.decision_graph import (
    DecisionProvenance,
    ExecutionContext,
    ExecutionPlan,
    ExecutionTrace,
    GraphExecutionReport,
    GraphExplanation,
    NodeRegistry,
    RecoveryPolicy,
    ReplayResult,
    TransitionTable,
    build_decision_provenance,
    build_execution_report,
    explain_execution,
    replay_trace,
    run_graph,
)
from aurum_core.research_orchestrator import repository
from aurum_core.research_orchestrator.monitoring import (
    archive_workflow,
    complete_step,
    complete_workflow,
    fail_workflow,
    queue_workflow,
    start_step,
    start_workflow,
)
from aurum_core.research_orchestrator.repository import WorkflowStep


class PlanStepMismatchError(ValueError):
    """Raised when a workflow declares a step whose own `step_name`
    has no matching state anywhere in the supplied `ExecutionPlan` --
    caught here, with a clear message naming every offending step,
    rather than surfacing as a confusing failure deep inside
    `decision_graph.run_graph`."""


def _default_clock() -> datetime:
    return datetime.now(UTC)


def _validate_plan_matches_steps(
    *, plan: ExecutionPlan, steps: tuple[WorkflowStep, ...]
) -> None:
    """Every step this workflow itself declared must correspond to a
    real state in `plan` -- the reverse is not required (a plan may
    legitimately declare more states, e.g. `recover`/`escalate`/
    `abort`, than any one workflow explicitly listed as its own
    steps)."""
    plan_names = {state.name for state in plan.states}
    step_names = {step.step_name for step in steps}
    missing = sorted(step_names - plan_names)
    if missing:
        raise PlanStepMismatchError(
            f"workflow has step(s) with no matching state in the supplied "
            f"ExecutionPlan: {missing}"
        )


def run_workflow_via_graph(
    *,
    workflow_id: str,
    plan: ExecutionPlan,
    registry: NodeRegistry,
    transitions: TransitionTable,
    recovery_policy: RecoveryPolicy,
    initial_context: ExecutionContext,
    clock: Callable[[], datetime] = _default_clock,
) -> ExecutionTrace:
    """Milestone 63A. Drives `workflow_id`'s own already-registered
    steps (`steps.add_workflow_step`) through `plan` via `decision_
    graph.run_graph`, advancing the workflow's own status forward
    (`queued`/`running` as needed) first, then replaying every state
    the graph actually completed into `start_step`/`complete_step` (in
    the order the graph reached them, deduplicated so a retried state
    still only produces one `start_step`/`complete_step` pair -- this
    package's own `StepStatus` has no retry-aware state), and finally
    resolving the workflow itself to `completed`/`failed`/`archived`
    from the trace's own `final_run_state`. Returns the full
    `ExecutionTrace` unchanged, for the caller's own inspection
    (`docs/81` §10's own "Export as JSON" applies here too, via
    `trace.to_json()`)."""
    workflow = repository.assemble_workflow(workflow_id)
    steps = repository.list_steps_by_workflow(workflow_id)
    _validate_plan_matches_steps(plan=plan, steps=steps)

    if workflow.status == "created":
        queue_workflow(workflow_id=workflow_id, at=clock())
    if repository.assemble_workflow(workflow_id).status in ("queued", "paused"):
        start_workflow(workflow_id=workflow_id, at=clock())

    run_id = new_id()
    trace = run_graph(
        plan=plan,
        registry=registry,
        transitions=transitions,
        recovery_policy=recovery_policy,
        initial_context=initial_context,
        run_id=run_id,
        graph_version=plan.plan_hash,
        clock=clock,
    )

    steps_by_name = {step.step_name: step for step in steps}
    order: list[str] = []
    completed_at_by_step: dict[str, datetime] = {}
    for record in trace.state_history:
        # `to_state == "running"` alone is ambiguous: `_apply_recovery`'s own
        # "resuming after a retry was approved" transition also lands on
        # `"running"` with the identical `state_name`, but is not a genuine
        # completion. Only a real completion ever carries a real (non-`None`)
        # `duration_seconds` (`engine.py`'s own success branch measures actual
        # elapsed handler time; every recovery-driven transition passes
        # `duration_seconds=None` explicitly) -- that is the one reliable
        # discriminator between "this state just succeeded" and "we are about
        # to retry it."
        if (
            record.state_name is None
            or record.to_state != "running"
            or record.duration_seconds is None
        ):
            continue
        step = steps_by_name.get(record.state_name)
        if step is None:
            continue
        if step.step_id not in completed_at_by_step:
            order.append(step.step_id)
        completed_at_by_step[step.step_id] = record.at

    started_at = workflow.started_at or trace.started_at
    for step_id in order:
        start_step(step_id=step_id, at=started_at)
        completed_at = completed_at_by_step[step_id]
        complete_step(step_id=step_id, at=completed_at)
        started_at = completed_at

    resolved_at = trace.completed_at or clock()
    if trace.final_run_state == "completed":
        complete_workflow(workflow_id=workflow_id, at=resolved_at)
    elif trace.final_run_state in ("failed", "escalated"):
        reasons = "; ".join(error.message for error in trace.errors)
        fail_workflow(
            workflow_id=workflow_id,
            at=resolved_at,
            reason=reasons or "decision_graph execution failed",
        )
    elif trace.final_run_state == "cancelled":
        archive_workflow(
            workflow_id=workflow_id,
            at=resolved_at,
            reason="run cancelled via decision_graph",
        )

    return trace


def build_workflow_execution_report(
    trace: ExecutionTrace, *, workflow_id: str, plan: ExecutionPlan | None = None
) -> GraphExecutionReport:
    """Milestone 63. A thin, additive wrapper over `decision_graph.
    build_execution_report`, filling in `workflow_id` (this package's
    own primary key, which `decision_graph` itself has no notion of)
    and `plan_version` (from `plan`, if the caller has it in hand --
    `None` otherwise, never fabricated). Does not call `run_graph`
    itself; `trace` is whatever `run_workflow_via_graph` (or a caller's
    own direct `decision_graph.run_graph` call) already produced."""
    return build_execution_report(
        trace,
        workflow_id=workflow_id,
        plan_version=plan.version if plan is not None else None,
    )


def build_workflow_decision_provenance(
    *, plan: ExecutionPlan, trace: ExecutionTrace
) -> DecisionProvenance:
    """Milestone 63. A thin, additive re-export of `decision_graph.
    build_decision_provenance`, discoverable from this package's own
    module without a caller needing to import `decision_graph`
    directly."""
    return build_decision_provenance(plan=plan, trace=trace)


def explain_workflow_execution(trace: ExecutionTrace) -> GraphExplanation:
    """Milestone 63. A thin, additive re-export of `decision_graph.
    explain_execution`."""
    return explain_execution(trace)


def replay_workflow_execution(trace: ExecutionTrace) -> ReplayResult:
    """Milestone 63. A thin, additive re-export of `decision_graph.
    replay_trace` -- read-only, deterministic, never re-executes
    anything."""
    return replay_trace(trace)
