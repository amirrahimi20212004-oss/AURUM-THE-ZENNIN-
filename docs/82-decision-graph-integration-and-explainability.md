# 82 — Decision Graph Integration & Explainability

**Milestone 63.** Decision record:
[ADR-0066](adr/adr-0066-decision-graph-integration-and-explainability.md).
Extends: `aurum_core.decision_graph` (`docs/81`, ADR-0065),
`aurum_core.research_orchestrator.execution`.

## 1. Purpose

Full transparency, determinism, replayability, and explainability for
every graph execution the Decision Graph Engine already runs — replay,
execution-timeline reconstruction, Mermaid graph generation, execution
reports, an explainability layer, decision provenance, extended graph
metrics, and execution auditing — **without changing any existing
business logic or trading behaviour**. Every capability this milestone
adds consumes an already-produced `ExecutionTrace` (and, for two of
them, an already-frozen `ExecutionPlan`/`TransitionTable`) — none holds
a reference to a `NodeRegistry` or `StateHandler`, so none can execute
anything even by accident.

## 2. Architecture and boundaries

| May | May not |
| --- | --- |
| Reconstruct a run's own history purely from an `ExecutionTrace` | Invoke a `StateHandler`, read the clock, or otherwise re-execute anything |
| Render Mermaid diagrams from an `ExecutionPlan`/`TransitionTable`/`ExecutionTrace` | Require an active graph run to have just happened |
| Extend `ExecutionTrace`/`GraphMetrics` additively | Remove, rename, or change the meaning of any pre-existing field |
| Extend `research_orchestrator.execution` with new wrapper functions | Change `run_workflow_via_graph`'s own signature or behaviour |
| Live inside the already-governed `decision_graph` package | Need a new import-linter contract, schema, role, or migration |

## 3. ExecutionTrace grows two new fields

`trace.py`'s `StateExecutionRecord` (real `inputs`/`outputs`/`metrics`,
snapshotted the moment a handler actually ran — or, for a missing-
inputs synthetic failure, whatever partial inputs *were* actually
present) and `VerificationSnapshot` (every `VerificationCheckResult` a
verification pass produced, not merely the failures `errors` already
folds in). Both fields default to `()`; both are populated by
`engine.run_graph` without any change to its own signature.
`VerificationSnapshot.passed` is `True` only if every one of its own
`results` passed. `trace.py` gains one new internal import,
`verification` — the first module in this package to cross what were
previously two parallel leaf layers (`docs/81`'s own layer table is
unchanged, describing Milestone 63A; §12 below is the current, full
map).

## 4. Replay Engine

`replay.py`'s `replay_trace(trace: ExecutionTrace) -> ReplayResult` —
`inspect.signature(replay_trace)` has exactly one parameter, of type
`ExecutionTrace`; there is no `NodeRegistry` parameter to even
accidentally invoke a handler through. Reconstructs:

- **State transitions** — one `ReplayEvent(kind="transition", ...)` per
  `TransitionRecord` in `trace.state_history`.
- **Transition reasons** — one `ReplayEvent(kind="transition_reason",
  ...)` per `DecisionTraceEntry` in `trace.decision_trace`.
- **Retry attempts** — `RecoveryAttempt`s of `kind == "retry"`.
- **Recovery attempts** — the ladder's other non-retry, non-escalate
  steps (`alternative_strategy`/`fallback_provider`).
- **Escalations** — `RecoveryAttempt`s of `kind == "escalate"`.
- **Cancellation** — `DecisionTraceEntry`s of `outcome_kind == "abort"`.
- **Completion path** — `ReplayResult.completion_path`, the real
  sequence of state names actually invoked (from `trace.
  execution_records`, in order, including every retried repeat — this
  is the *actual* path taken, not the plan's declared shape).
- **Execution timing** — every `ReplayEvent.duration_seconds` where
  recorded, plus `ReplayResult.total_duration_seconds`.

`replay_event_sort_key` orders by `(at, fixed kind priority, state_
name)` — a disclosed convention, not a claim of microsecond-precise
causal ordering: many tests (and some real runs) share an identical
timestamp, so a fixed tie-break is what makes replay genuinely
deterministic rather than merely usually-stable.

## 5. Decision Provenance

`provenance.py`'s `build_decision_provenance(*, plan: ExecutionPlan,
trace: ExecutionTrace) -> DecisionProvenance` — every field the
milestone names, verbatim: execution plan version (`plan.version`),
graph version (`trace.graph_version`), state sequence (from `trace.
execution_records`), inputs received / outputs produced (`trace.
execution_records` directly), validation results (the real, already-
recorded outcome of a state literally named `"data_validation"`, empty
if no such state ran — never fabricated), verification results
(`trace.verification_reports`), confidence calculations (`trace.
final_confidence`, surfaced unchanged — this package computes no
confidence of its own), recovery events (`trace.recovery_attempts`),
escalations (the `"escalate"`-kind subset), and final outcome (`trace.
final_run_state`). `to_json_dict()` mirrors `ExecutionTrace`'s own
flattening discipline.

## 6. Explainability Engine

`explainability.py`'s `explain_execution(trace: ExecutionTrace) ->
GraphExplanation` — structured, human-readable `ExplanationEntry`
records, one category per milestone-named question:

| Category | Answers |
| --- | --- |
| `state_execution` | Why each state executed — outcome, real inputs/outputs |
| `transition` | Why transitions occurred — outcome kind → next state |
| `retry` | Why retries happened |
| `recovery` | Why recovery (beyond plain retry) was triggered |
| `escalation` | Why escalation occurred |
| `final_recommendation` | Why the final recommendation was produced — real outputs, real confidence |

Every `reason` string is assembled from real, already-recorded fields
via `_format_items` (real `key=value` pairs, sorted by key — **not**
`sorted(a_mapping)` alone, which returns only key names and silently
drops every value; a real bug caught via test-writing, see ADR-0066
Context). `GraphExplanation.summary` is one human-readable paragraph
(final state, state-invocation count, recovery/retry/escalation
counts, final confidence if present). Like `replay_trace`,
`explain_execution` takes exactly one `ExecutionTrace` parameter,
proven via `inspect.signature`.

## 7. Execution Reports

`reports.py`'s `build_execution_report(trace: ExecutionTrace, *,
workflow_id: str | None = None, plan_version: str | None = None) ->
GraphExecutionReport` — every field the milestone names, verbatim: Run
ID, Workflow (caller-supplied, since `decision_graph` itself knows
nothing of `research_orchestrator`'s own workflows), Graph Version,
Execution Plan Version (caller-supplied, for the same reason), Total
Runtime, Per-State Runtime (reused directly from `observability.
compute_metrics((trace,)).node_runtime` — never duplicated), Retry
Count, Recovery Count, Escalation Count, Transition Count, Success/
Failure (`trace.final_run_state == "completed"`), Final Confidence,
Recommendation Summary (real — reads a `complete`/`final_
recommendation` state's own successful `"summary"`/`"recommendation"`
output, `None` when neither exists, never guessed). `to_json()`/
`to_json_dict()` satisfy "Reports must be serializable... Support JSON
export."

## 8. Visualization

`visualization.py` — four deterministic Mermaid `flowchart TD`
renderers:

- `render_static_graph(plan, transitions)` — the declared graph shape
  alone, no execution needed. Declares a synthetic node for any
  `TransitionRule` target not already a real `plan.states` member
  (`"recover"`/`"escalate"`/`"abort"` are legal targets without ever
  being declared states — a real gap found and fixed via test-writing,
  see ADR-0066 Context).
- `render_execution_path(trace)` — the actual sequence of transitions
  one run took, from `trace.decision_trace`.
- `render_recovery_path(trace)` — only the recovery-ladder steps that
  fired; a minimal, valid diagram (`"(no recovery attempts occurred)"`)
  when none did.
- `render_escalation_path(trace)` — the path up to and including an
  escalation; a minimal, valid diagram when the run never escalated.

Every diagram is built via explicit chronological/declaration-order
appends, never a bare `for x in some_dict` — the same determinism
discipline this package has followed since Milestone 63A. See
`MERMAID_EXAMPLES.md` for real rendered output.

## 9. Observability — five new metrics

`observability.py`'s `GraphMetrics` gains, alongside every Milestone
63A field unchanged:

| Metric | Definition |
| --- | --- |
| `transition_latency_average_seconds` | Mean gap between each consecutive pair of `TransitionRecord`s, across every trace |
| `retry_frequency` | Fraction of traces with at least one `"retry"`-kind recovery attempt — a real subset of `recovery_frequency`, not a rename |
| `escalation_frequency` | Fraction of traces whose `final_run_state == "escalated"` |
| `failure_rate` | `failure_count / run_count` |
| `average_graph_depth` | Mean number of real state invocations per trace (`len(trace.execution_records)`, averaged) — a retried state genuinely took an extra step, so it is honestly counted |

`compute_metrics` remains a pure reporting layer — nothing here
measures anything itself or reads the clock.

## 10. Integration: research_orchestrator.execution

Four new, additive, thin wrapper functions over the already-existing
`run_workflow_via_graph` entry point — **its own signature and
behaviour are completely unchanged**:

- `build_workflow_execution_report(trace, *, workflow_id, plan=None)`
  — fills in `workflow_id`/`plan_version` (context `decision_graph`
  itself has no notion of), otherwise a thin call to `decision_graph.
  build_execution_report`.
- `build_workflow_decision_provenance(*, plan, trace)`,
  `explain_workflow_execution(trace)`,
  `replay_workflow_execution(trace)` — thin re-exports, discoverable
  from `research_orchestrator` without a caller needing to import
  `decision_graph` directly.

Visualization needs no dedicated wrapper — a caller already has
`plan`/`transitions`/`trace` in hand from calling `run_workflow_via_
graph` itself, so `decision_graph.render_execution_path(trace)` (etc.)
works directly, proven by `test_visualization_and_reports_work_
directly_from_run_workflow_via_graph_output`.

## 11. Real bugs found and fixed before verification

1. **`explainability.py`'s `_format_items` originally rendered
   `sorted(a_mapping)`**, which returns only the dict's own key names
   — a "why was this recommendation produced" explanation that never
   names the actual recommendation. Caught by `test_explains_why_the_
   final_recommendation_was_produced` asserting the literal word
   `"hold"` appears. Fixed via a small helper rendering real
   `key=value` pairs, sorted by key.
2. **`render_static_graph` assumed every `TransitionRule.next_state`
   was either `COMPLETE_SENTINEL` or a declared `plan.states` member.**
   `"recover"`/`"escalate"`/`"abort"` are legal targets without ever
   being declared states — the milestone's own worked example
   ("Validation failed → Recover") is exactly this shape, and a
   minimal (non-`concrete_states`-default) plan hits it directly.
   Caught by `test_static_graph_is_valid_mermaid`. Fixed by declaring
   a synthetic node for any referenced-but-undeclared target.

See ADR-0066 Context for the full account, including why `run_graph`
now reads the clock once (not zero times) on a passing verification
check — a small, disclosed, non-breaking addition needed to timestamp
the now-recorded `VerificationSnapshot`.

## 12. Modular by layer (current, full map)

Extends `docs/81`'s own table with this milestone's additions:

| Layer | May import from this package |
| --- | --- |
| `trace` | `context`, `state_machine`, `verification` (new edge this milestone) |
| `replay` | `trace`, `state_machine` |
| `provenance` | `context`, `plan`, `trace`, `state_machine` |
| `explainability` | `context`, `trace` |
| `reports` | `context`, `trace`, `observability` |
| `visualization` | `plan`, `transitions`, `trace` |

Every other row in `docs/81`'s own table is unchanged.

## 13. Determinism

No randomness, no UUID4, no hidden mutable state, no nondeterministic
ordering — every one of the five new modules is proven by the same
AST-based regression tests every module in this package has always
been subject to (`test_decision_graph_regression.py`'s own
`_FILES = sorted(_root().rglob("*.py"))` picks up every new file
automatically). `replay_trace`/`explain_execution` are proven
deterministic directly (`test_replay_is_deterministic`, `test_
explanation_is_deterministic`, repeated-call stability tests).
Mermaid rendering is proven deterministic via exact string-equality
across repeated calls with the identical input.

## 14. Persistence

**None**, on either side of this milestone — every new type
(`StateExecutionRecord`, `VerificationSnapshot`, `ReplayResult`,
`DecisionProvenance`, `GraphExplanation`, `GraphExecutionReport`) is an
immutable, in-memory value. No new schema, table, migration, or role
anywhere; `research_orchestrator.execution`'s four new wrapper
functions read an already-produced `ExecutionTrace`, never writing
anything new to the already-existing Milestone 36 schema.

## 15. Verification

- Black, Ruff, MyPy `--strict` — clean across `aurum_core.decision_graph`
  (24 source files), `aurum_core.research_orchestrator` (including the
  extended `execution.py`), and all 26 test files.
- `lint-imports` — **48 contracts kept, 0 broken** (no new contract
  needed).
- Full `make check` — **16561 passed, 1 skipped, 0 failed**, 11h59m29s,
  exit 0. Every stage clean: Black/Ruff, MyPy `--strict` (1428 source
  files), `lint-imports` (48 contracts kept, 0 broken). The one skip is
  a pre-existing, deliberate opt-in-only vendor smoke test unrelated to
  this milestone. The second fully clean, all-green combined `make
  check` run in a row in this milestone arc.

## 16. Test suite (Milestone 63 additions and extensions)

| File | Tests | Covers |
| --- | --- | --- |
| `test_decision_graph_replay.py` | 18 | Replay correctness (every event category), determinism, empty/minimal/large workflows, never-executes proof |
| `test_decision_graph_visualization.py` | 15 | All four renderers, structural Mermaid validity, recovery/escalation paths, large plans |
| `test_decision_graph_provenance.py` | 13 | Every named provenance field, validation-vs-verification distinction, real inputs/outputs |
| `test_decision_graph_explainability.py` | 13 | All six explanation categories, summary, determinism, never-executes proof |
| `test_decision_graph_reports.py` | 13 | Every named report field, `compute_metrics` reuse, JSON export |
| `test_decision_graph_observability.py` (+7) | 25 | The five new metrics |
| `test_decision_graph_trace.py` (+10) | 35 | `StateExecutionRecord`/`VerificationSnapshot` construction, JSON export, immutability |
| `test_decision_graph_serialization.py` (+8) | 35 | Pickle round-trips for every new type |
| `test_research_orchestrator_execution.py` (+7) | 24 | The four new wrapper functions, direct-call equivalence |
| `test_decision_graph_boundaries.py` (+5) | 107 | The five new modules' own layer rows |
| `test_decision_graph_regression.py` (+70) | 373 | AST determinism guards, now covering five more source files |
| **New/added this milestone** | **179** | |
| **Full decision_graph + research_orchestrator suite total** | **998** | |

All pure — no database required, except `test_research_orchestrator_
execution.py` (DB-backed, since it exercises real workflow/step rows).
