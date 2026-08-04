# ADR-0065 — Decision Graph Engine (Milestone 63A)

| Field | Value |
|---|---|
| ADR ID | ADR-0065 |
| Status | **Approved** |
| Date | 2026-08-03 |
| Amends | `docs/03-system-architecture.md` §1 (top amendment paragraph); `docs/41-self-improving-research-operating-system.md` §11 (M63A marked built) |
| Creates | `docs/81-decision-graph-engine.md`; `aurum_core.decision_graph` and its import-linter contract; `aurum_core.research_orchestrator.execution` (additive). **No schema, no role, no migration.** |
| Concerns | Milestone 63A — an explicit, rule-based graph execution engine (states, transitions, an immutable/hashed/versioned plan, deterministic recovery, a JSON-exportable trace) that becomes the execution backend for `research_orchestrator.ResearchWorkflow`, replacing implicit "whatever happens next" control flow with a graph every transition is controlled by |

## Context

### There is no hidden agent loop anywhere in this codebase to replace

The instruction's own framing — "replace hidden agent loops with an
explicit execution graph" — presumes one exists. A direct read of the
three candidate locations found none: `ai_gateway`'s own module
docstring states it is not implemented until Phase 7; `pipeline.
UltronCoordinator` has been a deterministic state machine, not an LLM,
since Milestone 1 (`docs/00-architecture-foundation.md`'s own words);
`research_orchestrator` (Milestone 36) is a passive bookkeeping
registry — `start_step`/`complete_step` are called by an external
caller reporting what already happened, never by the module deciding
what happens next. This milestone therefore cannot be "replace X with
Y" for any existing `X` — it establishes new execution infrastructure
and picks one real, additive integration target.

### A genuine architectural fork, escalated rather than guessed

Unlike every prior milestone's naming-collision escalations
(`aurum_core.edge` at M55, `knowledge_graph`/`knowledge_graph_engine`
at M61), this is the first escalation in this arc over a scope/
integration-target decision, not a name collision. Three real options
existed: (1) build the graph engine standalone with zero integration,
matching M55-M62's pure-infrastructure pattern but ignoring the
instruction's own explicit "integration into the existing orchestration
layer" requirement; (2) integrate into `pipeline.UltronCoordinator`
directly, the platform's actual live trading orchestrator; (3) extend
`research_orchestrator` with a new, optional, additive execution
capability powered by the graph engine. Presented via `AskUserQuestion`
with option (3) recommended (lowest blast radius, an existing module
already shaped like a workflow coordinator, explicitly research-only —
never touches live trading). **The user chose (3)**, with an explicit
constraint list: additive and non-breaking, existing workflows keep
working unchanged, `research_orchestrator` gains an *optional*
execution entry point, existing bookkeeping APIs remain intact, **do
not integrate into `pipeline.UltronCoordinator` yet**, and design the
graph engine so `UltronCoordinator`/forecasting/Monte Carlo/portfolio
optimization/explainability/every future intelligence module can
migrate onto it in a later milestone without redesign.

### The import-linter contract direction is inverted relative to every prior milestone

Every M55-M62 contract reads "new package X may not import anything
beyond common/`<upstream>`" — the new package is always the importer.
Here, `research_orchestrator` (existing, Milestone 36) is granted
permission to import `decision_graph` (new); `decision_graph` itself
gains a contract forbidding it from importing `research_orchestrator`
back, alongside every other top-level package. This is the first
"existing package may import new package, never the reverse" contract
this arc has needed — a direct consequence of extending an existing
consumer rather than shipping standalone infrastructure.

### `ExecutionPlan` has no mutator at all — not merely an unusual one

Every other value type in this package (and in every M55-M62 package)
exposes at least one `with_*` copy-on-write method. `ExecutionPlan`
deliberately exposes none — there is no method to call that would even
attempt to modify a frozen plan. This directly satisfies "no downstream
state may modify the plan... if modification becomes necessary,
transition immediately to Escalate: never silently rewrite execution"
— by construction, not by convention.

### Reserved sentinel dispatch: `"recover"`/`"escalate"`/`"abort"` must mean the same thing regardless of how they are reached

A real bug, caught via `smoke_concrete_states.py` before the
corresponding pytest suite existed: the engine originally treated an
*explicit* `TransitionRule(..., next_state="recover")` as an ordinary
state name to look up in the `NodeRegistry` (raising
`UnknownHandlerError`, since nothing is ever registered under
`"recover"`), while the *implicit* default (no rule at all for a given
failure) correctly drove the deterministic recovery ladder. Both paths
must mean the identical thing — `docs/81` §7's own worked example
("Validation failed → Recover") is exactly the explicit-rule case.
Fixed by introducing `_route_after_failure`, the single dispatch point
both the verification-failure branch and the ordinary state-failure
branch now go through, recognizing all three reserved names
consistently regardless of how they were reached.

### A second real bug: a custom failure rule routing to a plain state left the run machine stuck in `"failed"`

Caught via `test_a_failure_rule_can_route_to_a_different_regular_state`
in `test_decision_graph_engine.py`. When a caller-declared
`TransitionRule` routes a state's failure to a different *regular*
state (bypassing the recovery ladder entirely — a legitimate "try a
fallback provider" pattern), `_route_after_failure`'s fallback branch
returned the resolved next-state name but left the run-level
`StateMachine` unchanged at `"failed"`. The next state's own eventual
success transition (`"failed" → "running"`) then raised
`IllegalRunTransitionError`, since `state_machine.py`'s own legal-
transition table had never granted that edge. Fixed in two places:
`_route_after_failure`'s final branch now explicitly transitions the
machine to `"running"` before returning; `state_machine.py`'s
`_LEGAL_TRANSITIONS["failed"]` now includes `"running"` as a directly
legal target, documented as covering exactly this case (a failure
routed straight to a different state, never passing through
`"recovered"`).

### Trace-replay, not live callbacks, keeps `research_orchestrator`'s own bookkeeping in sync

Rather than adding callback hooks into `engine.run_graph`'s own core
loop (which would have expanded the tested surface of a package this
milestone otherwise keeps domain-agnostic and framework-only),
`research_orchestrator.execution.run_workflow_via_graph` runs the graph
to completion in one synchronous call, then replays the resulting
`ExecutionTrace.state_history` into the pre-existing `start_step`/
`complete_step` calls afterward — deduplicated per step (only the last
occurrence counts, since a retried state should produce exactly one
`start_step`/`complete_step` pair, not one per attempt), and
distinguishing "this state just genuinely completed" from "this is a
recovery-driven resume" via `duration_seconds is not None`: both
produce a `to_state == "running"` record with the identical
`state_name`, but only a genuine completion carries a real measured
duration (`_apply_recovery` always passes `duration_seconds=None`).

## Decision

Create `aurum_core.decision_graph` — 19 source files (15 core modules
plus a `concrete_states/` subpackage of 4) implementing every
milestone-required component: `StateDefinition`/`RetryPolicy`/`Timeout`/
`StateHandler` (§5), `ExecutionContext`/`StateOutcome` (§4),
`ExecutionPlan` (§6, no mutator), `NodeRegistry` (§11, plugin-ready
dependency injection), `DependencyGraph` (§12, parallelizable-layers
reporting only, never executing anything concurrently),
`TransitionTable`/`TransitionRule` (§7, rule-based, never LLM-driven),
`RecoveryPolicy`/`next_recovery_step` (§9, the deterministic ladder:
retry → alternative strategy → retry → fallback provider → escalate),
`RunState`/`StateMachine` (§8, the seven required statuses, append-only
transition history), `VerificationCheck`/`VerificationReport` (§13),
`ExecutionTrace` (§10, JSON-exportable), `GraphMetrics` (§14), and
`run_graph` (§15, the top-level entry point) — plus `concrete_states`,
providing the milestone's own thirteen required states and three
failure states as a real, working default configuration, with nine
domain-specific states requiring an injected `StateProvider` (no
default — genuinely unsolved analytical questions) and four
genuinely-generic states (planning passthrough, data existence/non-
emptiness validation, trivially-passing zero-check verification,
completion summary assembly) shipping real, non-fabricated defaults.

Extend `research_orchestrator` (Milestone 36) additively: a new module,
`execution.py`, adding `run_workflow_via_graph` — an optional entry
point driving a `ResearchWorkflow`'s own already-registered steps
through `decision_graph.run_graph`, then replaying the resulting trace
into the module's own pre-existing bookkeeping calls. Every
pre-existing `research_orchestrator` function remains fully usable,
completely unchanged.

## Consequences

1. **`pipeline.UltronCoordinator` is deliberately untouched this
   milestone**, per explicit user instruction — the graph engine is
   designed so it (and forecasting, Monte Carlo, portfolio
   optimization, explainability, and every future intelligence module)
   can migrate onto it in a later milestone without redesign, but no
   such migration happens here.
2. **The import-linter contract direction is inverted relative to
   every prior milestone in this arc**: `research_orchestrator` may
   import `decision_graph`; `decision_graph` may never import
   `research_orchestrator` back. `decision_graph` itself is forbidden
   from importing any other top-level `aurum_core.*` package beyond
   `common`/`edge_intelligence` (the latter solely for
   `identifiers.derive_identifier`, reused for `derive_plan_hash`).
3. **`_route_after_failure` is the single dispatch point for
   `"recover"`/`"escalate"`/`"abort"`**, fixing the inconsistency
   between an explicit `TransitionRule` naming one of the three and the
   implicit default reaching the identical target.
4. **`state_machine.py` gains `"failed" → "running"` as a directly
   legal transition**, alongside the pre-existing `"failed" →
   "recovered"` — the run resuming at a different state via a custom
   failure rule, without ever passing through `"recovered"`.
5. **`research_orchestrator.execution.run_workflow_via_graph` uses
   post-hoc trace replay, never live callbacks into `engine.run_graph`**
   — keeping `decision_graph` itself entirely domain-agnostic and free
   of any `research_orchestrator`-specific hook.
6. **No new migration slot was consumed** — this milestone is
   schema-less on both sides (a brand-new package plus an additive
   module on an already-existing, already-persisted one).

## Verification

- Black, Ruff, MyPy `--strict` — clean across `aurum_core.decision_graph`
  (19 source files), `aurum_core.research_orchestrator` (including the
  new `execution.py`), and all 21 test files (819 tests).
- `lint-imports` — **48 contracts kept, 0 broken** (one new contract
  for `decision_graph`; the existing `research_orchestrator` contract
  amended to permit `decision_graph`; no cycle).
- Full `make check` — **16382 passed, 1 skipped, 0 failed**, 42199.32s
  (11h43m19s), exit 0. Every stage clean: Black/Ruff (1418 files, both
  packages), MyPy `--strict` (1418 source files), `lint-imports` (48
  contracts kept, 0 broken). The one skip is
  `test_marketdata_dataset_vendor_lse.py`'s own pre-existing, deliberate
  opt-in-only vendor smoke test, unrelated to this milestone. **The
  first fully clean, all-green combined `make check` run in this
  milestone arc** — no pre-existing-failure caveat needed, unlike
  M62/M53's own runs.
