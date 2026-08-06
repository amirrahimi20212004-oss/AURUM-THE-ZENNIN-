# Developer Guide — `aurum_core.decision_graph`

A task-oriented companion to `README.md` and `docs/81`. `README.md`
explains what the package *is*; this explains how to actually build
something with it.

## 1. The vocabulary, in one paragraph

A `StateDefinition` names one state in the graph — its metadata, never
its behavior. A `StateHandler` is the pluggable callable that actually
does that state's real work, registered into a `NodeRegistry` under
the state's own name. An `ExecutionPlan` is the frozen, content-hashed,
versioned sequence of states one run executes. A `TransitionTable` is
the explicit, rule-based map from "this state finished with this
outcome" to "run this state next." `run_graph` ties all of it together
— given a plan, a registry, a transition table, a `RecoveryPolicy`, and
an initial `ExecutionContext`, it drives one run end to end and returns
a complete `ExecutionTrace`.

## 2. Defining states and building a plan

```python
from aurum_core.decision_graph import (
    RetryPolicy, Timeout, build_state_definition, build_execution_plan,
)

fetch = build_state_definition(
    name="fetch", description="Fetch raw input data",
    success_criteria="raw_data is non-empty", failure_criteria="raw_data missing or empty",
    retry_policy=RetryPolicy(max_attempts=2), timeout=Timeout(seconds=30.0),
)
summarize = build_state_definition(
    name="summarize", description="Summarize the fetched data",
    success_criteria="summary produced", failure_criteria="summarizer raised",
    retry_policy=RetryPolicy(max_attempts=1), timeout=Timeout(seconds=10.0),
)

plan = build_execution_plan(plan_id="my-plan", version="1", states=(fetch, summarize))
```

`build_execution_plan` validates non-empty ids/versions, non-empty
states, and unique state names, then computes `plan.plan_hash` from
the states' own content alone (`plan_id`/`version` never affect the
hash — two plans built from identical states always hash identically).
**`ExecutionPlan` has no mutator at all** — there is no `with_state`
method to accidentally call. Once built, a plan cannot be changed; per
`docs/81` §6, a caller who needs a different plan builds a new one.

## 3. Registering handlers

A `StateHandler` is any callable matching `(context: ExecutionContext)
-> StateOutcome` — a plain function, a lambda, or a class with
`__call__`. It is never given a reference to another handler, the
registry, or the engine itself: "no state may directly call another"
is true by construction.

```python
from aurum_core.decision_graph import (
    ExecutionContext, StateOutcome, build_success_outcome, build_failure_outcome,
    build_node_registry,
)

def fetch_handler(context: ExecutionContext) -> StateOutcome:
    return build_success_outcome(outputs={"raw_data": {"prices": [1, 2, 3]}})

def summarize_handler(context: ExecutionContext) -> StateOutcome:
    raw = context.get("raw_data")
    if not raw:
        return build_failure_outcome(error="raw_data is empty")
    return build_success_outcome(outputs={"summary": f"{len(raw['prices'])} prices"})

registry = build_node_registry({"fetch": fetch_handler, "summarize": summarize_handler})
```

## 4. Wiring transitions

```python
from aurum_core.decision_graph import TransitionRule, build_transition_table
from aurum_core.decision_graph.engine import COMPLETE_SENTINEL

transitions = build_transition_table((
    TransitionRule(state="fetch", kind="success", next_state="summarize"),
    TransitionRule(state="summarize", kind="success", next_state=COMPLETE_SENTINEL),
))
```

Every state needs a `kind="success"` rule (except one reaching
`COMPLETE_SENTINEL`, the engine-native "this run is done" target). A
`kind="failure"` rule is optional — if omitted, a failure defaults to
`"recover"` (§6 below). `"recover"`/`"escalate"`/`"abort"` are reserved
names the engine recognizes directly; they are never looked up as
ordinary registered handlers.

## 5. Running the graph

```python
from aurum_core.decision_graph import RecoveryPolicy, build_execution_context

trace = run_graph(
    plan=plan, registry=registry, transitions=transitions,
    recovery_policy=RecoveryPolicy(max_attempts=3),
    initial_context=build_execution_context({}),
    run_id="run-1", graph_version=plan.plan_hash,
)

trace.final_run_state   # "completed" | "failed" | "escalated" | "cancelled"
trace.state_history     # every TransitionRecord, in order
trace.to_json()         # the full trace, deterministically serialized
```

`run_graph` reads the real clock by design (`clock`, injectable — pass
a fixed function in a test). Every other function in this package
takes timestamps as explicit arguments instead.

## 6. The recovery ladder

A state failure never raises past `run_graph` — it always routes
through the graph itself. The default target is `"recover"`, which
drives a deterministic ladder (`RecoveryPolicy.max_attempts` real
attempts: retry → alternative strategy → retry → fallback provider →
escalate). `max_attempts=N` means N real attempts are permitted before
the ladder escalates — `max_attempts=1` means "one attempt, then
escalate on the next failure," not "escalate immediately."

A custom failure rule can route to `"escalate"`/`"abort"` directly
(bypassing the ladder for a caller-declared non-recoverable failure),
or to any other regular state name — the run resumes there normally.

## 7. The verification gate

```python
from aurum_core.decision_graph import VerificationCheckResult

def confidence_check(context: ExecutionContext) -> VerificationCheckResult:
    confidence = context.get_or("final_confidence", 0.0)
    passed = isinstance(confidence, (int, float)) and confidence >= 0.6
    return VerificationCheckResult(name="confidence_threshold", passed=passed, detail="...")

trace = run_graph(
    plan=plan, registry=registry, transitions=transitions,
    recovery_policy=RecoveryPolicy(max_attempts=1),
    initial_context=build_execution_context({}),
    run_id="run-2", graph_version=plan.plan_hash,
    verification_checks=(confidence_check,),
    verify_before_state="summarize",  # runs right before this state
)
```

Every check runs, never short-circuiting on the first failure, so a
caller sees every real problem in one pass. If any check fails, the
run transitions straight to `"recover"` — unconditional, per
`docs/81` §13's own "if verification fails: never continue."

## 8. Trace and observability

```python
from aurum_core.decision_graph import compute_metrics

metrics = compute_metrics((trace,))
metrics.success_rate            # 1.0 if every supplied trace completed
metrics.average_runtime_seconds
metrics.node_runtime             # per-state NodeRuntimeStats
metrics.total_retry_count
metrics.recovery_frequency
metrics.transition_latency_average_seconds  # Milestone 63
metrics.retry_frequency                     # Milestone 63 -- retry-kind attempts only
metrics.escalation_frequency                # Milestone 63
metrics.failure_rate                        # Milestone 63
metrics.average_graph_depth                 # Milestone 63 -- mean state invocations per run
```

`compute_metrics` is a pure reporting layer over already-recorded
traces — it never re-runs anything and never reads the clock.

## 8a. Replay, provenance, explainability, and reports (Milestone 63)

Every one of these consumes only an already-produced `ExecutionTrace`
(and, for two of them, the `ExecutionPlan`/`TransitionTable`) — none
holds a reference to a `NodeRegistry`, so none can ever invoke a
`StateHandler`:

```python
from aurum_core.decision_graph import (
    replay_trace, build_decision_provenance, explain_execution,
    build_execution_report, render_execution_path,
)

replay = replay_trace(trace)                              # the full timeline, deterministic
provenance = build_decision_provenance(plan=plan, trace=trace)  # the auditable decision history
explanation = explain_execution(trace)                     # human-readable "why"
report = build_execution_report(trace, workflow_id="wf-1")  # the numbers, JSON-exportable
diagram = render_execution_path(trace)                     # a Mermaid flowchart of what happened
```

See `REPLAY_GUIDE.md`, `EXPLAINABILITY_GUIDE.md`, and
`MERMAID_EXAMPLES.md` for the full reference on each, and
`DEBUGGING_GUIDE.md` for a worked walkthrough combining all of them to
diagnose a real escalated run.

## 9. Using the concrete sixteen-state default configuration

`concrete_states` ships the milestone's own thirteen required states
plus the three failure states as a real, working default plan:

```python
from aurum_core.decision_graph.concrete_states import (
    build_default_plan, build_default_transition_table, build_registry,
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
plan = build_default_plan()
transitions = build_default_transition_table()
```

The nine `*_collector`/`*_analyzer`/`*_scorer`/`*_recommender` keyword
arguments are **required** — they are the real domain seams this
package deliberately ships no default for. `planning`/`data_validation`/
`verification`/`complete` get real, working generic defaults
(overridable via `planner=`/`data_validator=`/`verifier=`/`completer=`)
since their behavior is genuinely domain-agnostic.

## 10. Integrating with `research_orchestrator`

```python
from aurum_core.research_orchestrator.execution import run_workflow_via_graph

trace = run_workflow_via_graph(
    workflow_id=workflow.workflow_id,
    plan=build_default_plan(),
    registry=registry,
    transitions=build_default_transition_table(),
    recovery_policy=RecoveryPolicy(max_attempts=3),
    initial_context=build_execution_context({"objective": "assess XAU/USD"}),
)
```

This is purely additive to `research_orchestrator` — every workflow
step named in `plan` must already exist (`steps.add_workflow_step`)
before calling this, or `PlanStepMismatchError` is raised naming every
missing step. Every pre-existing `research_orchestrator` function keeps
working unchanged; this is a new *consumer* of them, not a replacement.

## 11. Common pitfalls

**`max_attempts=1` does not mean "escalate on the first failure."** It
means one real attempt is permitted before the *next* failure
escalates. Test both the first call (not yet escalated) and the second
(escalated) if you need to prove ladder-exhaustion behavior.

**`ExecutionPlan` has no mutator.** There is no `with_state`/`with_
states` method — building a different plan means calling
`build_execution_plan` again with a different `states` tuple. This is
deliberate: "no downstream state may modify the plan... transition
immediately to Escalate" (`docs/81` §6) is satisfied by there being no
modification method to call in the first place.

**A `StateDefinition`'s declared `inputs` are checked before the
handler runs, not by the handler itself.** If a state declares
`inputs=("raw_data",)` and the current `ExecutionContext` does not
have that key, `run_graph` fails the state itself (missing required
input) — the handler is never even invoked.

**`"recover"`/`"escalate"`/`"abort"` never need a registered handler.**
`NodeRegistry.get` is never called for them — the engine drives their
behavior directly. Registering a handler under one of these three
names is not incorrect, but it is also never consulted.

**A `StateOutcome` cannot mix `success=True` with a non-`None`
`error`, nor `success=False` with a blank one.** Use
`build_success_outcome`/`build_failure_outcome` rather than
constructing `StateOutcome` directly, to avoid `InvalidStateOutcomeError`.

See `DECISION_GRAPH_EXAMPLES.md` for full worked examples, including a
failing verification check, a retry-then-recover sequence, and ladder
exhaustion. See `REPLAY_GUIDE.md`, `EXPLAINABILITY_GUIDE.md`,
`MERMAID_EXAMPLES.md`, and `DEBUGGING_GUIDE.md` (Milestone 63) for
replay, explainability, visualization, and end-to-end debugging.
