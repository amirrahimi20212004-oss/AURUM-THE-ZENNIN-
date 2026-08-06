# ADR-0066 — Decision Graph Integration & Explainability (Milestone 63)

| Field | Value |
|---|---|
| ADR ID | ADR-0066 |
| Status | **Approved** |
| Date | 2026-08-04 |
| Amends | `docs/03-system-architecture.md` §1 (top amendment paragraph); `docs/41-self-improving-research-operating-system.md` §11 (M63 marked built) |
| Creates | `docs/82-decision-graph-integration-and-explainability.md`; five new `aurum_core.decision_graph` modules (`replay`, `provenance`, `explainability`, `reports`, `visualization`); extends `trace.py`/`engine.py`/`observability.py`/`research_orchestrator.execution` additively. **No schema, no role, no migration.** |
| Concerns | Milestone 63 — full transparency, determinism, replayability, and explainability for every graph execution the Decision Graph Engine (Milestone 63A) already runs, with zero change to existing business logic or trading behaviour |

## Context

### Every new capability consumes an `ExecutionTrace`; none re-executes anything

The milestone's own repeated instruction ("Replay must never execute
business logic," "must never rerun business logic" for explainability)
is enforced structurally, not by convention: `replay_trace`,
`build_decision_provenance`, `explain_execution`, `build_execution_
report`, and every `render_*` visualization function each take only
already-produced values (`ExecutionTrace`, and for two of them the
already-frozen `ExecutionPlan`/`TransitionTable`) — none holds a
reference to a `NodeRegistry` or `StateHandler` at all, so there is
nothing to call even by accident. `test_decision_graph_replay.py`'s
`test_replay_trace_signature_takes_only_a_trace` and `test_decision_
graph_explainability.py`'s equivalent both prove this via `inspect.
signature`, not merely by reading the source.

### `ExecutionTrace` had to grow two genuinely new fields to make Decision Provenance honest

The milestone's own Decision Provenance section asks for "Inputs
received / Outputs produced" and "Verification results" per state.
Neither existed anywhere in the Milestone 63A `ExecutionTrace` —
`decision_trace` records only state names and outcome kinds, never the
real values a handler consumed or produced, and a *passing*
verification check was never recorded at all (only failures, folded
into `errors`). Fabricating these from other fields was not an option
consistent with this platform's "never fabricate" discipline, so
`trace.py` gains two new dataclasses — `StateExecutionRecord` (real
`inputs`/`outputs`/`metrics` snapshotted at the moment a handler
actually ran, or would have run) and `VerificationSnapshot` (every
`VerificationCheckResult` a verification pass produced, passing or
not) — and `engine.run_graph` now populates both. Both new
`ExecutionTrace` fields default to `()`, so every pre-Milestone-63
construction of `ExecutionTrace` still type-checks and behaves
identically; the one small externally-observable change is that
`run_graph` now calls `clock()` once on a passing verification check
where it previously called it zero times (see Consequences).

### "Validation results" and "Verification results" are two distinct, non-conflated facts

The milestone names both as separate provenance fields, but the engine
has only one dedicated verification gate. Rather than inventing a
second gate or conflating the two, `provenance.py` treats "validation
results" as the real, already-recorded outcome of whichever state is
literally named `"data_validation"` (one of the thirteen milestone-
required states, `docs/81` §3) — if a plan never includes that state,
`validation_results` is honestly empty, never fabricated. "Verification
results" is the dedicated gate's own `VerificationSnapshot` list,
unchanged.

### `render_static_graph` needed a real fix for a case the milestone's own worked example creates

Caught via `test_static_graph_is_valid_mermaid`, before considering the
work done: a `TransitionRule` may legally target `"recover"`/
`"escalate"`/`"abort"` without any of the three ever being declared as
a real state in the supplied `ExecutionPlan` at all — they are
engine-native (`docs/81` §3/§7) and need no `StateDefinition` to be
legal failure-rule targets. The milestone's own worked example
("Validation failed → Recover") is exactly this shape. The first draft
of `render_static_graph` assumed every `TransitionRule.next_state` was
either the `COMPLETE_SENTINEL` or a real `plan.states` member, producing
a dangling Mermaid edge reference the moment a minimal plan (not the
concrete_states default, which happens to include all three as real
states) used the milestone's own example directly. Fixed by declaring
a synthetic node for any referenced-but-undeclared target.

### `_format_items` — a real explainability gap caught via test-writing

The first draft of `explainability.py`'s `_state_execution_entries`/
`_final_recommendation_entry` rendered a state's own inputs/outputs via
`sorted(a_mapping)` — which returns only the *keys*, silently dropping
every value. A "why was this recommendation produced" explanation that
says "based on output(s) ['recommendation']" without ever naming the
actual recommendation is not a real explanation. Caught by
`test_explains_why_the_final_recommendation_was_produced` (asserting
the literal word `"hold"` appears, which failed against the key-only
rendering). Fixed via a small `_format_items` helper rendering real
`key=value` pairs, sorted by key for determinism.

### The observability extension follows the exact metric list, resolving one ambiguity honestly

"Retry frequency" (a subset of the ladder) and "Recovery frequency"
(the whole ladder, already existing since Milestone 63A) are
deliberately distinct metrics, not a rename: `retry_frequency` is the
fraction of runs with at least one `"retry"`-kind recovery attempt
specifically; `recovery_frequency` is the fraction with *any* recovery
attempt at all (retry, alternative strategy, fallback provider, or
escalate). "Average graph depth" is defined as the mean number of real
state invocations per run (`len(trace.execution_records)`, averaged) —
a retried state genuinely took an extra step in the real path, so it
is honestly counted, not deduplicated.

## Decision

Extend `aurum_core.decision_graph` additively: `trace.py` gains
`StateExecutionRecord`/`VerificationSnapshot`; `engine.py` populates
both without changing `run_graph`'s own signature; `observability.py`'s
`GraphMetrics` gains `transition_latency_average_seconds`/`retry_
frequency`/`escalation_frequency`/`failure_rate`/`average_graph_depth`;
five new modules — `replay.py` (`ReplayEvent`/`ReplayResult`/
`replay_trace`), `provenance.py` (`DecisionProvenance`/`build_decision_
provenance`), `explainability.py` (`ExplanationEntry`/`GraphExplanation`/
`explain_execution`), `reports.py` (`GraphExecutionReport`/`build_
execution_report`), `visualization.py` (`render_static_graph`/`render_
execution_path`/`render_recovery_path`/`render_escalation_path`).
`research_orchestrator.execution` gains four thin, additive wrapper
functions (`build_workflow_execution_report`, `build_workflow_decision_
provenance`, `explain_workflow_execution`, `replay_workflow_execution`)
over the already-existing `run_workflow_via_graph` entry point, whose
own signature and behaviour are entirely unchanged.

## Consequences

1. **`ExecutionTrace` gains two new fields, both additive.** Every
   pre-existing construction of `ExecutionTrace` (default `()`) and
   every pre-existing consumer of `to_json_dict()` continues to work
   unchanged; the JSON export gains two new keys, never removes or
   renames one.
2. **`run_graph` now reads the clock once on a passing verification
   check**, where it previously read it zero times for that branch —
   the one small, disclosed, non-breaking behavioural addition, needed
   specifically to timestamp the now-recorded `VerificationSnapshot`.
   No pre-existing field's value changes as a result.
3. **`trace.py` gains a new internal import, `verification`** — the
   first module in this package to import across what was previously
   two parallel leaf layers; documented in the layer table
   (`docs/81` §"Modular by layer" is unchanged, since it describes
   Milestone 63A's own state; the current full layer map is `docs/82`'s
   own).
4. **`render_static_graph` now declares a synthetic node for any
   referenced-but-undeclared `TransitionRule` target**, fixing a real
   dangling-edge gap the milestone's own worked example would have hit.
5. **`explainability.py`'s `_format_items` renders real values, not
   just key names** — a genuine fix, not a stylistic one, since the
   original rendering silently omitted the actual recommendation from
   its own "why" explanation.
6. **No new migration slot was consumed** — this milestone is
   schema-less throughout, both in `decision_graph` itself and in the
   additive `research_orchestrator.execution` wrappers.
7. **`pipeline.UltronCoordinator` remains untouched**, per the
   milestone's own explicit instruction, continuing Milestone 63A's own
   deferral.

## Verification

- Black, Ruff, MyPy `--strict` — clean across `aurum_core.decision_graph`
  (24 source files), `aurum_core.research_orchestrator` (including the
  extended `execution.py`), and all 26 test files (998 tests).
- `lint-imports` — **48 contracts kept, 0 broken** (no new contract
  needed — every new module lives inside the already-governed
  `decision_graph` package).
- Full `make check` — **16561 passed, 1 skipped, 0 failed**, 43169.07s
  (11h59m29s), exit 0. Every stage clean: Black/Ruff, MyPy `--strict`
  (1428 source files), `lint-imports` (48 contracts kept, 0 broken).
  The one skip is `test_marketdata_dataset_vendor_lse.py`'s own
  pre-existing, deliberate opt-in-only vendor smoke test, unrelated to
  this milestone. The second fully clean, all-green combined `make
  check` run in a row in this milestone arc — no pre-existing-failure
  caveat needed, continuing Milestone 63A's own precedent.
