# 81 — Decision Graph Engine

**Milestone 63A.** Decision record:
[ADR-0065](adr/adr-0065-decision-graph-engine.md).
Module: `aurum_core.decision_graph`. Integration:
`aurum_core.research_orchestrator.execution`.

## 1. Purpose

An explicit, rule-based graph execution engine replacing implicit
"whatever happens next" control flow: every state carries declared
metadata, every transition is resolved from a caller-supplied rule
table, every plan is frozen/hashed/versioned before execution begins,
recovery is a deterministic ladder with a configurable bound, and every
run produces one complete, JSON-exportable `ExecutionTrace`.

```
decision_graph (this package)
        |
        v
research_orchestrator (optional execution backend, Milestone 36/63A)
        |
        v
(future) UltronCoordinator / forecasting / Monte Carlo / portfolio
optimization / explainability / every future intelligence module
```

This milestone establishes the execution infrastructure only. It does
not integrate with `pipeline.UltronCoordinator`, and implements no
forecasting, Monte Carlo, portfolio, or risk computation of its own.

## 2. Architecture and boundaries

| May | May not |
| --- | --- |
| Declare states with full metadata (name, description, inputs, outputs, success/failure criteria, retry policy, timeout) | Let a state directly call another, or let anything but the graph decide the next state |
| Resolve transitions via an explicit, caller-supplied rule table | Use an LLM, a heuristic, or any inferred/guessed next-state logic |
| Run a deterministic recovery ladder with a configurable bound | Loop indefinitely — every ladder terminates at `escalate` |
| Report dependency layers for future parallel execution | Actually execute anything concurrently |
| Extend `research_orchestrator` additively via `execution.py` | Import `research_orchestrator` back, or import any other top-level `aurum_core.*` package beyond `common`/`edge_intelligence` |
| Integrate with `pipeline.UltronCoordinator` in a future milestone | Integrate with it in this one |

## 3. The sixteen states

`Planning → Data Collection → Data Validation → Feature Engineering →
Model Selection → Forecast Generation → Risk Analysis → Monte Carlo
Simulation → Portfolio Impact → Decision Scoring → Verification →
Final Recommendation → Complete`, plus three failure states: `Recover`,
`Escalate`, `Abort`. Every state exposes the full metadata contract
(`states.StateDefinition`) — `recover`/`escalate`/`abort` carry real
metadata too, but need no registered handler, since `engine.py` drives
their own behavior directly rather than letting a pluggable handler
override the recovery ladder.

## 4. ExecutionContext and StateOutcome

`context.py`'s `ExecutionContext`: the immutable, JSON-safe data store
threaded through one run — every input a state consumes and every
output it produces lives here, keyed by name. `JsonValue` is the closed
recursive type (`str | int | float | bool | None | Sequence[JsonValue]
| Mapping[str, JsonValue]`) every context/outcome/trace value belongs
to, so `ExecutionTrace.to_json()` can never fail on a value some state
happened to produce. `outcomes.py`'s `StateOutcome`: what a
`StateHandler` returns — `success`, `outputs`, `metrics`, and (on
failure) a non-empty `error`; validated so a caller can never construct
an ambiguous outcome (a successful outcome carrying an error, or a
failed one without one).

## 5. StateDefinition and the pluggable StateHandler

`states.py`'s `StateDefinition`: the full metadata contract every state
exposes — `name`, `description`, `success_criteria`, `failure_
criteria`, `retry_policy` (`RetryPolicy.max_attempts`, `>= 1`),
`timeout` (`Timeout.seconds`, `> 0`), `inputs`/`outputs` (field names
read/written on the shared context — a validation seam, never enforced
against a typed schema). **No `order=True`** — `retry_policy`/`timeout`
are nested dataclasses with no `<` of their own; use `state_definition_
sort_key` wherever a sequence needs sorting. `StateHandler` is a
`Protocol`: callable, receiving the current `ExecutionContext`,
returning a `StateOutcome` — never given a reference to another
handler, the registry, or the engine itself, so "no state may directly
call another" is true by construction.

## 6. ExecutionPlan — frozen, hashed, versioned, with no mutator at all

`plan.py`'s `ExecutionPlan`: `plan_id`, `version`, `states` (unique
names, non-empty), `plan_hash` (a content address over the states
alone, via `identifiers.derive_plan_hash` — `plan_id`/`version` never
affect it, so two plans built from identical states always hash
identically). **Deliberately exposes no mutator method at all** —
unlike every other value type in this package, there is no `with_*`
method to even attempt calling. This directly satisfies "no downstream
state may modify the plan... transition immediately to Escalate: never
silently rewrite execution" (§9 below) — by construction, not
convention. `identifiers.derive_plan_hash` reuses `edge_intelligence.
identifiers.derive_identifier` (Milestone 55), with explicit sentinel
separators between the variable-length `inputs`/`outputs` tuples to
prevent hash collisions.

## 7. NodeRegistry — plugin-ready dependency injection

`registry.py`'s `NodeRegistry`: an immutable `name -> StateHandler`
mapping, with no notion of sequence at all — ordering is entirely
`ExecutionPlan`'s own concern, kept deliberately separate so
registering a new handler never requires touching how any plan is
built. "Future nodes should register without modifying existing code"
is satisfied by `with_handler` returning a new registry rather than
mutating in place; `DuplicateHandlerError` prevents one plugin silently
replacing another's registration.

## 8. TransitionTable — rule-based, never LLM-driven

`transitions.py`'s `TransitionTable`/`TransitionRule`: a plain,
explicit, caller-supplied `(state, kind) -> next_state` map, where
`kind` is `"success"`/`"failure"`. `build_transition_table` rejects two
rules disagreeing on the same `(state, kind)`'s own target
(`AmbiguousTransitionError`). Nothing in this module infers, guesses,
or asks a model what happens next — every transition is a plain lookup
against a table the caller built.

## 9. RecoveryPolicy — the deterministic ladder

`recovery.py`'s `RecoveryPolicy`/`next_recovery_step`: a pure function
of "how many recovery attempts so far" — Attempt 1 (`retry`) →
Alternative strategy → Attempt 2 (`retry`) → Fallback provider →
Escalate, exactly the milestone's own named ladder.
`RecoveryPolicy.max_attempts` bounds the whole ladder (not just plain
retries); `max_attempts=N` means N real attempts are permitted before
the ladder escalates — `max_attempts=1` means "one attempt, then
escalate on the next failure," not "escalate immediately." No `while
True` anywhere — termination is structural, never merely observed.

## 10. StateMachine — the seven required run statuses

`state_machine.py`'s `RunState` (`pending`/`running`/`completed`/
`failed`/`recovered`/`escalated`/`cancelled`) and `StateMachine`: the
full, immutable, append-only transition history of one run —
`TransitionRecord` persists `from_state`/`to_state`/`state_name`/`at`/
`duration_seconds`/`retry_count`, the milestone's own required
"Persist" list, verbatim. `_LEGAL_TRANSITIONS["failed"]` permits both
`"recovered"` (the ladder resolved it, same state resumes) and
`"running"` directly (a custom failure rule routed to a *different*
regular state, bypassing the ladder entirely — the run resumes without
ever being "recovered" in the retry-the-same-state sense).

## 11. VerificationCheck and the verification gate

`verification.py`'s `VerificationCheck` (a `Protocol` — data
freshness, provider agreement, confidence threshold, missing data,
contradictions, risk limits, or any future check) and `run_
verification`: runs every check, in order, never short-circuiting on
the first failure, so a caller sees every real problem in one pass.
`VerificationReport.passed` is `True` only if every check passed. This
package ships no concrete check implementation — there is no real
market-data freshness rule, provider set, or risk limit to check yet;
real logic plugs in via dependency injection, the same "seam, not the
engine" pattern `domain_models.Equation`/`research_intelligence.
providers.ResearchProvider` established.

## 12. DependencyGraph — future parallel execution, not implemented

`dependency_graph.py`'s `DependencyGraph`/`DependencyEdge`: models
which named states depend on which others, so a future milestone can
safely parallelize independent branches (Market Data / News / Macro
Data / Options Data / Portfolio Data, the milestone's own named
example). `parallelizable_layers` (Kahn's-algorithm topological
layering) reports which states *could* run together — it never
actually runs anything concurrently. Raises `InvalidDependencyGraphError`
on an unresolvable cycle, including a self-loop.

## 13. ExecutionTrace and Export as JSON

`trace.py`'s `ExecutionTrace`: every field the milestone names,
verbatim — Run ID, Graph Version, State History, Execution Time,
Errors, Recovery Attempts, Metrics, Decision Trace, Final Confidence.
`to_json()` renders every `datetime` as an ISO-8601 string and every
nested record as a plain dict, with deterministic key ordering — the
identical trace always serializes to the identical string.

## 14. GraphMetrics — observability, purely computed

`observability.py`'s `GraphMetrics`/`compute_metrics`: every metric the
milestone names — average runtime, per-node runtime, retry count,
failure count, success rate, transition count, recovery frequency —
computed purely from already-recorded `ExecutionTrace`s. Never
measures anything itself, never reads the clock. `_total_retries_in_
trace` takes the *highest* recorded retry count per state (a running
cumulative value), never sums raw per-transition readings, which would
double-count.

## 15. run_graph — the top-level entry point

`engine.py`'s `run_graph`: given a plan, a registry, a transition
table, a recovery policy, and an initial context, drives one run end
to end. **Reads the real clock by design** (`clock`, injectable for
tests) — the one place in this package that legitimately does, since
it is what actually drives real handlers in real wall-clock time; every
other module takes timestamps as explicit arguments.

`COMPLETE_SENTINEL` (`"__complete__"`) is the reserved `next_state`
target a terminal state's own success rule points to.
`_RESERVED_FAILURE_TARGETS` (`"recover"`/`"escalate"`/`"abort"`) are
engine-native regardless of how a failure routes to one — both the
implicit default (no rule for a given failure) and an explicit
`TransitionRule` naming one of the three must mean the identical thing.
`_route_after_failure` is the single dispatch point enforcing that
consistency, used by both the ordinary state-failure branch and the
unconditional verification-failure branch (`docs/81` §11's own "if
verification fails: never continue" — never consults `transitions` the
way an ordinary failure does).

`max_transitions` (default `1000`) bounds the main loop —
`GraphExecutionError` if exceeded, meaning the supplied
`TransitionTable` has a real, unresolvable cycle the recovery ladder
alone cannot resolve.

## 16. concrete_states — the sixteen states as a real default configuration

`concrete_states/concrete.py` defines all sixteen `StateDefinition`s
via the generic engine's own public API — no hardcoded ordering, no
special-cased engine behavior for any one of them. `seams.py`'s
`StateProvider = Callable[[ExecutionContext], Mapping[str, JsonValue]]`
is the one shared seam type across all sixteen states (the
differentiation lives in each state's own declared metadata, not in
the callable shape — mirrors `domain_models.Equation`/`Constraint`'s
own precedent). `build_provider_backed_handler` wraps a `StateProvider`
into a `StateHandler`, catching any exception and converting it to a
`build_failure_outcome`.

Nine states require an injected provider with no default (`data_
collection`, `feature_engineering`, `model_selection`, `forecast_
generation`, `risk_analysis`, `monte_carlo_simulation`, `portfolio_
impact`, `decision_scoring`, `final_recommendation`) — genuinely
unsolved analytical questions this milestone does not answer. Four
states ship real, non-fabricated generic defaults, overridable via
`build_registry`'s own optional keyword arguments:

| State | Default behavior |
| --- | --- |
| `planning` | Passes through a required, non-blank `objective` string |
| `data_validation` | Rejects missing, empty-dict, or empty-list `raw_data` |
| `verification` | Runs zero or more injected `VerificationCheck`s; passes trivially with none configured |
| `complete` | Assembles a summary from the current context's own `recommendation` |

`default_plan.py`'s `build_default_plan`/`build_default_transition_
table`: the canonical, frozen configuration wiring all thirteen
happy-path states together in the milestone's own required order, with
every state's own failure routed to `"recover"` — the milestone's own
worked example, made explicit for every state rather than left to the
engine's implicit default.

## 17. Integration: research_orchestrator.execution

`research_orchestrator/execution.py`'s `run_workflow_via_graph` —
purely additive, per explicit user constraint. Validates that every
step a `ResearchWorkflow` already declared (`steps.add_workflow_step`)
corresponds to a real state in the supplied plan
(`PlanStepMismatchError` names every mismatch); advances the
workflow's own status forward (`queue_workflow`/`start_workflow` as
needed); calls `decision_graph.run_graph`; **replays** the resulting
trace into the module's own pre-existing `start_step`/`complete_step`
calls, deduplicated per step (only the last occurrence counts) and
distinguishing a genuine completion from a recovery-driven resume via
`duration_seconds is not None` (both produce a `to_state == "running"`
record with the identical `state_name`, but only a real completion
carries a measured duration); resolves the workflow's own final status
(`completed`/`failed`/`archived`) from `trace.final_run_state`.

Every pre-existing `research_orchestrator` function
(`workflows.create_workflow`, `steps.add_workflow_step`, every
`monitoring.*` operation, every `repository.*` read) remains fully
usable standalone, completely unchanged — this module is a new
*consumer* of them, never a replacement or a modified code path. A
workflow tracked entirely by hand, the way every workflow has been
tracked since Milestone 36, still works exactly as it always has.
`research_orchestrator` still never executes research itself — every
one of `decision_graph`'s own domain-specific states is a real,
pluggable seam; the real forecasting/risk/portfolio logic a caller
injects there is what actually runs.

## 18. Two real bugs found and fixed before verification

1. **Reserved-sentinel dispatch inconsistency.** An explicit
   `TransitionRule(..., next_state="recover")` was originally looked up
   as an ordinary registered handler (`UnknownHandlerError`, since
   nothing is ever registered under `"recover"`), while the implicit
   default (no rule at all) correctly drove the recovery ladder. Caught
   via `smoke_concrete_states.py`, before the corresponding pytest
   suite existed. Fixed by introducing `_route_after_failure`, the
   single dispatch point both branches now use consistently.
2. **A custom failure rule routing to a plain state left the run
   machine stuck in `"failed"`.** Caught via `test_a_failure_rule_can_
   route_to_a_different_regular_state`. The next state's own eventual
   success transition (`"failed" → "running"`) raised
   `IllegalRunTransitionError`, since that edge had never been declared
   legal. Fixed by having `_route_after_failure`'s final branch
   explicitly transition to `"running"` before returning, and adding
   `"running"` as a legal target from `"failed"` in `state_machine.py`.

See ADR-0065 Context for the full account, including a verification-
failure-transition-order bug caught the same way (via
`smoke_decision_graph.py`) before any pytest suite existed for it.

## 19. Reuse map

| This milestone's component | Source |
| --- | --- |
| `identifiers.derive_plan_hash` | `edge_intelligence.identifiers.derive_identifier` (Milestone 55) — genuinely structurally required, since a plan's own hash is its whole reason for existing |
| `research_orchestrator.execution` | `research_orchestrator.repository`/`monitoring`/`steps`/`workflows` (Milestone 36) — every call is to an already-existing public function, none modified |

`decision_graph`'s own core engine (states, plan, registry,
transitions, recovery, state machine, trace, observability) is new,
from-scratch infrastructure — there is no pre-existing generic
execution-graph substrate in this platform to reuse, the same "opposite
of reuse" shape Milestones 59/60 established. **Integration is
one-directional and inverted relative to every prior milestone in this
arc**: `research_orchestrator` (Milestone 36, existing) is the importer
of `decision_graph` (new) — every M55-M62 milestone had the new package
import upstream ones, never the reverse.

## 20. Determinism

No randomness, no UUID4, no hidden mutable state, no nondeterministic
ordering, no recursion (every algorithm is iterative, bounded by
`max_transitions`) — each enforced by AST-level regression tests.
Transitions are always rule-based (`TransitionTable`) or ladder-based
(`RecoveryPolicy`, a pure function of attempt count) — never inferred,
never guessed, never LLM-driven. `run_graph` reads the real clock by
design, injectable via `clock`; every other function takes timestamps
explicitly. Every run produces one `ExecutionTrace`, fully reproducible
given the identical plan, registry, transitions, recovery policy,
context, and clock.

## 21. Persistence

**None**, on either side of this milestone. `decision_graph` itself:
no schema, table, migration, or role — `StateMachine`/`ExecutionTrace`
are immutable, in-memory values. `research_orchestrator.execution`:
purely additive to the already-existing Milestone 36 schema — no new
table, no new migration, no new role; it persists only the *bookkeeping
consequences* of a run (via the pre-existing `WorkflowStep`/event-log
mechanism), never a raw `ExecutionTrace` row.

## 22. Verification

- Black, Ruff, MyPy `--strict` — clean across `aurum_core.decision_graph`
  (19 source files), `aurum_core.research_orchestrator` (including the
  new `execution.py`), and all 21 test files.
- `lint-imports` — **48 contracts kept, 0 broken** (one new contract
  for `decision_graph`; the existing `research_orchestrator` contract
  amended to permit `decision_graph`; no cycle).
- Full `make check` — **16382 passed, 1 skipped, 0 failed**, 11h43m19s,
  exit 0. Every stage clean: Black/Ruff (1418 files, both packages),
  MyPy `--strict` (1418 source files), `lint-imports` (48 contracts
  kept, 0 broken). The one skip is a pre-existing, deliberate
  opt-in-only vendor smoke test unrelated to this milestone. The first
  fully clean, all-green combined `make check` run in this milestone
  arc — no pre-existing-failure caveat needed.

## 23. Test suite

| File | Tests | Covers |
| --- | --- | --- |
| `test_decision_graph_regression.py` | 303 | AST determinism guards, reproducibility, dataclass shape, `__all__` completeness |
| `test_decision_graph_boundaries.py` | 102 | Internal layering, `concrete_states` layer block, reserved-name structural proofs, forbidden modules, reuse-without-cycle |
| `test_decision_graph_concrete_states.py` | 59 | All sixteen states' metadata, default providers, `build_registry`, default plan/transition table, end-to-end runs |
| `test_decision_graph_state_machine.py` | 43 | All seven statuses, legal/illegal transitions, the recovery loop, `retry_count_for` |
| `test_decision_graph_engine.py` | 33 | Pure success, retry-then-recover, ladder exhaustion, verification gating, cancellation, `max_transitions`, custom failure routing, determinism |
| `test_decision_graph_serialization.py` | 27 | Pickle round-trips, every public type, a real `ExecutionTrace`/`ExecutionPlan` from an actual run |
| `test_decision_graph_trace.py` | 25 | Every required field, `to_json`, execution-time computation |
| `test_decision_graph_states.py` | 23 | `StateDefinition`/`RetryPolicy`/`Timeout` validation, `StateHandler` conformance |
| `test_decision_graph_context.py` | 22 | `ExecutionContext` get/get_or/has/with_values, nested `JsonValue` |
| `test_decision_graph_plan.py` | 21 | Construction, uniqueness, content-only hashing, no-mutator proof |
| `test_decision_graph_dependency_graph.py` | 21 | Layering, cycle detection, dependents/dependencies queries |
| `test_decision_graph_observability.py` | 18 | Every required metric, empty-traces case, cumulative retry counting |
| `test_research_orchestrator_execution.py` | 17 | `run_workflow_via_graph`, plan/step validation, trace replay, workflow status resolution |
| `test_decision_graph_verification.py` | 16 | Check ordering, no short-circuiting, report structure |
| `test_decision_graph_transitions.py` | 16 | Rule lookup, ambiguity rejection |
| `test_decision_graph_registry.py` | 15 | Registration, duplicates, immutability |
| `test_decision_graph_recovery.py` | 15 | The full ladder, `max_attempts` semantics |
| `test_decision_graph_outcomes.py` | 14 | Success/failure construction, consistency validation |
| `test_decision_graph_protocol_conformance.py` | 13 | Independent `StateHandler`/`VerificationCheck` implementations |
| `test_decision_graph_identifiers.py` | 10 | `derive_plan_hash` determinism, collision resistance |
| `test_decision_graph_performance.py` | 6 | No pathological blowup at moderate scale — long chains, wide dependency graphs |
| **Total** | **819** | |

All pure — no database required, except `test_research_orchestrator_
execution.py` (DB-backed, since it exercises real workflow/step rows).
