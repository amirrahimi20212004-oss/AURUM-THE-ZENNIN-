# `aurum_core.decision_graph`

**Milestone 63A — Decision Graph Engine (Foundation).** Decision
record: `docs/adr/adr-0065-decision-graph-engine.md`. Module:
`aurum_core.decision_graph`.

**Milestone 63 — Decision Graph Integration & Explainability**
extends it: replay, decision provenance, an explainability layer,
execution reports, Mermaid visualization, and five new observability
metrics — full transparency and auditability for every run, without
changing any existing behavior. Decision record:
`docs/adr/adr-0066-decision-graph-integration-and-explainability.md`.
See `REPLAY_GUIDE.md`, `EXPLAINABILITY_GUIDE.md`,
`MERMAID_EXAMPLES.md`, and `DEBUGGING_GUIDE.md`.

## What this module is

A deterministic, domain-agnostic graph-based execution engine:
explicit states, rule-based transitions, an immutable/hashed/versioned
execution plan, deterministic recovery, and a fully reproducible,
JSON-exportable execution trace — replacing implicit "whatever happens
next" control flow with a graph every transition is controlled by.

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

This milestone establishes the execution infrastructure only — it does
not integrate with `pipeline.UltronCoordinator` yet, and does not
implement forecasting, Monte Carlo, portfolio optimization, or any
other real intelligence capability.

## What this module is not

It contains no forecasting, Monte Carlo, portfolio, or risk
*computation* of its own — every one of its thirteen named states
(`concrete_states/concrete.py`) is a real, pluggable seam a caller's
own domain logic plugs a `StateHandler` into, never a fabricated
result. Never LLM-driven: `TransitionTable` is a plain, explicit,
caller-supplied rule table; `RecoveryPolicy`'s own ladder is a pure
function of "how many attempts so far." No parallel execution —
`DependencyGraph.parallelizable_layers` only ever reports what *could*
run together, never actually runs anything concurrently.

## The sixteen states

`Planning → Data Collection → Data Validation → Feature Engineering →
Model Selection → Forecast Generation → Risk Analysis → Monte Carlo
Simulation → Portfolio Impact → Decision Scoring → Verification →
Final Recommendation → Complete`, plus three failure states: `Recover`,
`Escalate`, `Abort`. Every state exposes name, description, inputs,
outputs, success criteria, failure criteria, retry policy, and timeout
(`states.StateDefinition`). `recover`/`escalate`/`abort` carry real
metadata too, but need no registered handler — `engine.py` drives their
own behavior directly, since letting a pluggable handler override the
recovery ladder would undermine its own "no infinite loops" guarantee.

## Core components

| Component | File | Role |
| --- | --- | --- |
| `StateDefinition`, `RetryPolicy`, `Timeout`, `StateHandler` | `states.py` | The metadata contract every state exposes, and the pluggable interface real work plugs into |
| `ExecutionContext` | `context.py` | The immutable, JSON-safe data store threaded through one run |
| `StateOutcome` | `outcomes.py` | What a `StateHandler` returns: success/outputs/metrics/error |
| `ExecutionPlan` | `plan.py` | The frozen, content-hashed, versioned plan — no mutator exists at all |
| `NodeRegistry` | `registry.py` | The dependency-injection container every `StateHandler` registers into |
| `DependencyGraph` | `dependency_graph.py` | Models future-parallelizable state groups; never executes anything concurrently |
| `TransitionTable`, `TransitionRule` | `transitions.py` | The rule-based, deterministic next-state resolver |
| `RecoveryPolicy`, `next_recovery_step` | `recovery.py` | The deterministic recovery ladder: retry → alternative strategy → retry → fallback provider → escalate |
| `RunState`, `StateMachine` | `state_machine.py` | The seven required run statuses, and the append-only transition history |
| `VerificationCheck`, `run_verification` | `verification.py` | The pluggable pre-final-recommendation gate |
| `ExecutionTrace` | `trace.py` | The complete, JSON-exportable record of one run |
| `GraphMetrics`, `compute_metrics` | `observability.py` | Metrics computed purely from already-recorded traces |
| `run_graph` | `engine.py` | The top-level entry point tying everything together |
| `derive_plan_hash` | `identifiers.py` | The content-address fingerprint an `ExecutionPlan` is hashed with |
| `ReplayResult`, `replay_trace` | `replay.py` | Milestone 63: deterministic, read-only reconstruction of a full run from its `ExecutionTrace` alone |
| `DecisionProvenance`, `build_decision_provenance` | `provenance.py` | Milestone 63: the complete, auditable decision history for one run |
| `GraphExplanation`, `explain_execution` | `explainability.py` | Milestone 63: structured, human-readable "why" explanations |
| `GraphExecutionReport`, `build_execution_report` | `reports.py` | Milestone 63: a JSON-serializable execution report |
| `render_static_graph`, `render_execution_path`, `render_recovery_path`, `render_escalation_path` | `visualization.py` | Milestone 63: deterministic Mermaid diagram generation |

## Architecture rules

Pure Python, immutable dataclasses, strict typing, Protocol-first
interfaces, no circular imports, no database, no networking, no
filesystem access, no hidden global state, side-effect-free reasoning
— with one deliberate exception: `engine.run_graph` reads the real
clock by design (injectable via `clock` for tests), since it is the
one place actually driving real handlers in real wall-clock time.

## Modular by layer

Each capability is a self-contained module; the dependency order is
strictly one-directional. A structural test
(`test_decision_graph_boundaries.py`) enforces it.

| Layer | May import from this package |
| --- | --- |
| `context`, `dependency_graph`, `transitions`, `recovery`, `state_machine` | *nothing* |
| `outcomes` | `context` |
| `states` | `context`, `outcomes` |
| `identifiers` | `states` |
| `plan` | `identifiers`, `states` |
| `registry` | `states` |
| `verification` | `context` |
| `trace` | `context`, `state_machine`, `verification` (Milestone 63) |
| `observability` | `trace` |
| `engine` | `context`, `outcomes`, `plan`, `recovery`, `registry`, `state_machine`, `trace`, `transitions`, `verification` |
| `replay` (Milestone 63) | `trace`, `state_machine` |
| `provenance` (Milestone 63) | `context`, `plan`, `trace`, `state_machine` |
| `explainability` (Milestone 63) | `context`, `trace` |
| `reports` (Milestone 63) | `context`, `trace`, `observability` |
| `visualization` (Milestone 63) | `plan`, `transitions`, `trace` |

`concrete_states/` sits on top of the core engine, never the reverse:
`seams` → `concrete` → `default_plan`.

## Reuse map

| This milestone's component | Source |
| --- | --- |
| `identifiers.derive_plan_hash` | `edge_intelligence.identifiers.derive_identifier` (Milestone 55) — genuinely structurally required, since a plan's own hash is its whole reason for existing |

This package's own core engine is new, from-scratch infrastructure —
there is no pre-existing generic execution-graph substrate in this
platform to reuse. **Integration is one-directional**:
`research_orchestrator` (Milestone 36) gains an optional, additive
execution backend (`research_orchestrator/execution.py`) that drives a
`ResearchWorkflow`'s own steps through this package's state machine —
this package never imports `research_orchestrator` back, and every
pre-existing `research_orchestrator` function remains fully usable
standalone, completely unchanged.

## Determinism

No randomness, no UUID4, no hidden mutable state, no nondeterministic
ordering — each enforced by AST-level regression tests. Transitions
are always rule-based (`TransitionTable`, a plain caller-supplied
table) or ladder-based (`RecoveryPolicy`, a pure function of attempt
count) — never inferred, never guessed, never LLM-driven. Every run
produces one `ExecutionTrace`, fully reproducible given the identical
plan, registry, transitions, recovery policy, context, and clock.

## Persistence

**None.** No schema, table, migration, or role — `StateMachine`/
`ExecutionTrace` are immutable, in-memory values; persisting a run is
a caller's own concern (`research_orchestrator`'s own integration
persists the *bookkeeping consequences* of a run, via its own
pre-existing schema, never a raw `ExecutionTrace` row). Every test is
pure.
