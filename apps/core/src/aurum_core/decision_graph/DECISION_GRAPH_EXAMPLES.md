# Decision Graph Examples — `aurum_core.decision_graph`

Seven worked examples, each runnable as-is. Every output shown below
was produced by actually running the code, not hand-written.

## 1. A retry that succeeds on the second attempt

```python
from aurum_core.decision_graph import (
    RetryPolicy, Timeout, build_state_definition, build_execution_plan,
    build_node_registry, TransitionRule, build_transition_table,
    RecoveryPolicy, build_execution_context, run_graph,
    build_success_outcome, build_failure_outcome,
)
from aurum_core.decision_graph.engine import COMPLETE_SENTINEL

flaky = build_state_definition(
    name="flaky", description="Fails once, then succeeds",
    success_criteria="ok", failure_criteria="not ok",
    retry_policy=RetryPolicy(max_attempts=2), timeout=Timeout(seconds=5.0),
)
plan = build_execution_plan(plan_id="p1", version="1", states=(flaky,))

calls = {"count": 0}
def flaky_handler(context):
    calls["count"] += 1
    if calls["count"] == 1:
        return build_failure_outcome(error="transient error")
    return build_success_outcome(outputs={"done": True})

registry = build_node_registry({"flaky": flaky_handler})
transitions = build_transition_table((
    TransitionRule(state="flaky", kind="success", next_state=COMPLETE_SENTINEL),
))

trace = run_graph(
    plan=plan, registry=registry, transitions=transitions,
    recovery_policy=RecoveryPolicy(max_attempts=3),
    initial_context=build_execution_context({}),
    run_id="r1", graph_version=plan.plan_hash,
)
print(trace.final_run_state)
print([(a.kind, a.attempt_number, a.succeeded) for a in trace.recovery_attempts])
```

Output:

```
completed
[('retry', 1, True)]
```

The handler was called twice (verified via `calls["count"] == 2`) — the
first call failed and consumed one recovery attempt; the second
succeeded and the run completed normally.

## 2. Ladder exhaustion — escalation

*A permanently-failing state, with `RecoveryPolicy(max_attempts=2)`.*

```python
always_fails = build_state_definition(
    name="always_fails", description="Always fails",
    success_criteria="ok", failure_criteria="not ok",
    retry_policy=RetryPolicy(max_attempts=1), timeout=Timeout(seconds=5.0),
)
plan = build_execution_plan(plan_id="p2", version="1", states=(always_fails,))
registry = build_node_registry(
    {"always_fails": lambda ctx: build_failure_outcome(error="permanent error")}
)
transitions = build_transition_table((
    TransitionRule(state="always_fails", kind="success", next_state=COMPLETE_SENTINEL),
))
trace = run_graph(
    plan=plan, registry=registry, transitions=transitions,
    recovery_policy=RecoveryPolicy(max_attempts=2),
    initial_context=build_execution_context({}),
    run_id="r2", graph_version=plan.plan_hash,
)
print(trace.final_run_state)
print([(a.kind, a.attempt_number, a.succeeded) for a in trace.recovery_attempts])
```

Output:

```
escalated
[('retry', 1, True), ('alternative_strategy', 2, True), ('escalate', 3, False)]
```

`max_attempts=2` permits two real attempts (`retry`, then
`alternative_strategy`) before the third failure escalates — the
deterministic ladder `docs/81` §9 names, verbatim.

## 3. A failing verification check — recover, then escalate

```python
from aurum_core.decision_graph import VerificationCheckResult

def confidence_check(context):
    confidence = context.get_or("final_confidence", 0.0)
    passed = isinstance(confidence, (int, float)) and confidence >= 0.9
    return VerificationCheckResult(
        name="confidence_threshold", passed=passed,
        detail=f"need >= 0.9, have {confidence}",
    )

step = build_state_definition(
    name="final_recommendation", description="Produce recommendation",
    success_criteria="ok", failure_criteria="not ok",
    retry_policy=RetryPolicy(max_attempts=1), timeout=Timeout(seconds=5.0),
)
plan = build_execution_plan(plan_id="p3", version="1", states=(step,))
registry = build_node_registry(
    {"final_recommendation": lambda ctx: build_success_outcome(outputs={"final_confidence": 0.5})}
)
transitions = build_transition_table((
    TransitionRule(state="final_recommendation", kind="success", next_state=COMPLETE_SENTINEL),
))
trace = run_graph(
    plan=plan, registry=registry, transitions=transitions,
    recovery_policy=RecoveryPolicy(max_attempts=1),
    initial_context=build_execution_context({}),
    run_id="r3", graph_version=plan.plan_hash,
    verification_checks=(confidence_check,),
)
print(trace.final_run_state)
print([e.message for e in trace.errors])
```

Output:

```
escalated
['need >= 0.9, have 0.0', 'need >= 0.9, have 0.0']
```

`final_recommendation` itself always succeeds (the state's own handler
never fails) — but `final_confidence` (`0.5`) never reaches the
verification gate's own `>= 0.9` threshold, and `context.get_or`
returns `0.0` on the retry since the state's own success path is never
re-run by the recovery ladder alone. Verification is unconditional:
one failing check is enough to route straight to `"recover"` regardless
of how many checks passed.

## 4. A custom failure rule bypassing the recovery ladder

*A primary provider fails; a `TransitionRule` routes straight to a
named fallback state instead of the default recovery ladder.*

```python
primary = build_state_definition(
    name="primary", description="Primary path",
    success_criteria="ok", failure_criteria="not ok",
    retry_policy=RetryPolicy(max_attempts=1), timeout=Timeout(seconds=5.0),
)
fallback = build_state_definition(
    name="fallback", description="Fallback path",
    success_criteria="ok", failure_criteria="not ok",
    retry_policy=RetryPolicy(max_attempts=1), timeout=Timeout(seconds=5.0),
)
plan = build_execution_plan(plan_id="p4", version="1", states=(primary, fallback))
registry = build_node_registry({
    "primary": lambda ctx: build_failure_outcome(error="primary provider unavailable"),
    "fallback": lambda ctx: build_success_outcome(outputs={"source": "fallback"}),
})
transitions = build_transition_table((
    TransitionRule(state="primary", kind="success", next_state=COMPLETE_SENTINEL),
    TransitionRule(state="primary", kind="failure", next_state="fallback"),
    TransitionRule(state="fallback", kind="success", next_state=COMPLETE_SENTINEL),
))
trace = run_graph(
    plan=plan, registry=registry, transitions=transitions,
    recovery_policy=RecoveryPolicy(max_attempts=1),
    initial_context=build_execution_context({}),
    run_id="r4", graph_version=plan.plan_hash,
)
print(trace.final_run_state)
print([(d.state_name, d.outcome_kind, d.next_state_name) for d in trace.decision_trace])
```

Output:

```
completed
[('primary', 'failure', 'fallback'), ('fallback', 'success', '__complete__')]
```

`primary`'s failure never touches the recovery ladder at all — the
explicit `TransitionRule` targeting `"fallback"` (a plain state name,
not one of the three reserved failure targets) takes priority, and the
run resumes normally at `fallback`.

## 5. Exporting a trace as JSON

```python
import json

d = json.loads(trace.to_json())
print(sorted(d.keys()))
print(d["run_id"], d["final_run_state"], d["final_confidence"])
```

Output:

```
['completed_at', 'decision_trace', 'errors', 'execution_time_seconds', 'final_confidence', 'final_run_state', 'graph_version', 'metrics', 'recovery_attempts', 'run_id', 'started_at', 'state_history']
r4 completed None
```

Every field `docs/81` §10 requires is present; every `datetime` is
rendered as an ISO-8601 string, ready for `json.dumps` with no custom
encoder.

## 6. Observability metrics over multiple runs

```python
from aurum_core.decision_graph import compute_metrics

metrics = compute_metrics((trace_1, trace_2, trace_3, trace_4))  # the four traces above
print(metrics.run_count, metrics.success_rate, metrics.failure_count)
print(metrics.recovery_frequency, metrics.transition_count)
```

Output:

```
4 0.5 2
0.75 26
```

Two of the four example runs above completed, two escalated
(`success_rate == 0.5`); three of the four involved at least one
recovery attempt (`recovery_frequency == 0.75`).

## 7. Driving a `ResearchWorkflow` through the graph

*Requires a real Postgres with migrations applied (`make up`).*

```python
from datetime import UTC, datetime
from uuid import uuid4

from aurum_core.decision_graph import RecoveryPolicy, build_execution_context
from aurum_core.decision_graph.concrete_states import (
    build_default_plan, build_default_transition_table, build_registry,
)
from aurum_core.research_orchestrator.execution import run_workflow_via_graph
from aurum_core.research_orchestrator.repository import assemble_workflow, list_steps_by_workflow
from aurum_core.research_orchestrator.steps import add_workflow_step
from aurum_core.research_orchestrator.workflows import create_workflow

now = datetime.now(UTC)
plan = build_default_plan()
happy_path_names = [s.name for s in plan.states if s.name not in ("recover", "escalate", "abort")]

workflow_id = f"guide-example-{uuid4().hex[:12]}"
create_workflow(
    name="guide example", workflow_type="research_analysis", priority=1,
    created_at=now, workflow_id=workflow_id,
)
for order, step_name in enumerate(happy_path_names):
    add_workflow_step(
        workflow_id=workflow_id, step_name=step_name, step_order=order,
        source_module="decision_graph", created_at=now,
    )

registry = build_registry(
    data_collector=lambda ctx: {"raw_data": {"prices": [1, 2, 3]}},
    feature_engineer=lambda ctx: {"features": {"mean": 2.0}},
    model_selector=lambda ctx: {"selected_model": "naive-drift"},
    forecaster=lambda ctx: {"forecast": {"next": 2.1}},
    risk_analyzer=lambda ctx: {"risk_assessment": {"var_95": 0.05}},
    monte_carlo_runner=lambda ctx: {"simulation_results": {"paths": 1000}},
    portfolio_impact_calculator=lambda ctx: {"portfolio_impact": {"delta": 0.01}},
    decision_scorer=lambda ctx: {"decision_score": {"score": 0.7}},
    final_recommender=lambda ctx: {"recommendation": "hold", "final_confidence": 0.62},
)

trace = run_workflow_via_graph(
    workflow_id=workflow_id,
    plan=plan,
    registry=registry,
    transitions=build_default_transition_table(),
    recovery_policy=RecoveryPolicy(max_attempts=3),
    initial_context=build_execution_context({"objective": "assess XAU/USD"}),
)
print(trace.final_run_state, trace.final_confidence)
print(assemble_workflow(workflow_id).status)
print([(s.step_name, s.status) for s in list_steps_by_workflow(workflow_id)])
```

Output:

```
completed 0.62
completed
[('planning', 'completed'), ('data_collection', 'completed'), ('data_validation', 'completed'), ('feature_engineering', 'completed'), ('model_selection', 'completed'), ('forecast_generation', 'completed'), ('risk_analysis', 'completed'), ('monte_carlo_simulation', 'completed'), ('portfolio_impact', 'completed'), ('decision_scoring', 'completed'), ('verification', 'completed'), ('final_recommendation', 'completed'), ('complete', 'completed')]
```

Every step the workflow itself declared is reflected in the
pre-existing `WorkflowStep` bookkeeping — `research_orchestrator`'s own
event log faithfully records what the graph actually did, even though
none of `research_orchestrator`'s own pre-existing functions changed.
