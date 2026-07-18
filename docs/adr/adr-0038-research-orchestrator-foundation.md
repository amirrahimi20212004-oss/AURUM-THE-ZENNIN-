# ADR-0038 — Research Orchestrator Foundation (Milestone 36)

| Field | Value |
|---|---|
| ADR ID | ADR-0038 |
| Status | **Approved** |
| Date | 2026-07-18 |
| Amends | `docs/03-system-architecture.md` §2/§3/§4 (`research_orchestrator` added, implemented); `docs/41-self-improving-research-operating-system.md` §11 (M36 marked built) |
| Creates | `docs/54-research-orchestrator.md`; `aurum_core.research_orchestrator` (new schema `research_orchestrator`, new role `aurum_research_orchestrator`) |
| Concerns | Milestone 36, exactly the scope the instruction approved — no background workers, no scheduling, no research execution, no AI, no statistical calculations, no trading logic |

## Context

**Why orchestration is a separate bounded context — and why this is not a duplicate of `research_scheduler`, whose own Milestone 26 title is literally "Research Scheduler & Orchestrator Foundation."** The two modules operate at genuinely different layers:
- `research_scheduler` (M26) answers "which single atomic `ResearchJob` should run next?" — a flat priority queue across five research domains, with a closed-form priority formula (manual weight + freshness + staleness + edge-decay/regime-change bonuses) and a six-status job lifecycle. It has no concept of a multi-step process, no step ordering, and no dependency between jobs.
- `research_orchestrator` (M36) answers "how does a multi-step research *workflow* progress?" — a `ResearchWorkflow` is a named, typed process composed of ordered `WorkflowStep`s (each naming a `source_module` — one of the nine research engines built in M27–M35), with explicit `WorkflowDependency` tracking between steps and its own seven-status lifecycle including a genuinely resumable `paused` state.

A single `ResearchWorkflow` could plausibly correspond to many `research_scheduler.ResearchJob` dispatches, one per step — but that wiring is explicitly not built here, mirroring the "zero changes to any existing module" precedent this entire arc has followed since Milestone 26. Neither module imports the other.

**Also distinct from `challenger.run_challenger_validation` (M14), the other "orchestration"-shaped precedent in this codebase.** That function orchestrates a *fixed*, hard-coded sequence of real calls (backtest → walk-forward → robustness → validation gates) for exactly one purpose — validating one challenger variant — as imperative Python, not a persisted entity. `ResearchWorkflow` is generic (any `workflow_type`), persisted, queryable, and pausable/resumable independent of any single call stack. `research_orchestrator` runs none of the real machinery `run_challenger_validation` calls into; it only records that steps happened and in what order.

**Why workflow state is event sourced.** `ResearchWorkflow`'s `status`, `current_stage`, `started_at`, and `completed_at` are all resolved fresh from `workflow_events` at read time — never mutable columns — the same append-only discipline every module since Milestone 26 has used (docs/02 P-06). This is what makes "current state must always be reconstructed from the event log" (the instruction's own words) literally true, not just documented.

**`WorkflowStep` also derives its status from the parent workflow's shared event log — a first for a *secondary* entity in this arc.** Every secondary entity since `research_registry.ExperimentResult` (M33) through `alpha_discovery.AlphaAssessment` (M35) was a single immutable insert, with no derived state. `WorkflowStep` genuinely needs point-in-time state (`pending` → `running` → `completed`) because steps are progressed independently over a workflow's lifetime, so this ADR extends the "assemble from events" pattern to it: `StepStarted`/`StepCompleted` events are recorded on the *workflow's* own event log (carrying the target `step_id` in their payload), and `assemble_step` filters that shared log by `step_id` to derive the step's own status/timestamps. No `StepFailed` event or step-level "failed" status exists — the instruction names none — so a step that never completes simply remains `pending`/`running` when its parent workflow transitions to `failed` as a whole.

**Why execution is outside the scope of this module.** Every field on every entity here is either a caller-supplied label (`workflow_type`, `current_stage`, `step_name`, `source_module`) or a deterministic derived count/status — nothing computes a statistic, generates a hypothesis, or makes a trading decision. `source_module` is a plain, open `str` naming which of the nine existing research engines (`relationship_discovery` through `alpha_discovery`) a step notionally belongs to, never dereferenced or invoked — this module records that coordination happened, it does not perform it.

**How this module coordinates existing research engines — by tracking, not calling.** `WorkflowStep.source_module` is a documented, open reference to one of the modules built in Milestones 27–35 (`KNOWN_SOURCE_MODULES`, extending `research_registry`/`alpha_discovery`'s own running set with `alpha_discovery` itself, now nine values). No import path to any of them exists; a future caller is expected to read a workflow's steps, invoke the real module named by each step's `source_module` itself, and report back via `start_step`/`complete_step`.

**`WorkflowDependency`'s five fields support querying, not automatic enforcement.** The instruction's own field list (`UUID`, `Workflow ID`, `Depends On Step`, `Required Status`, `Created At`) names no "blocked step" or "blocking step" field — only a workflow-scoped declaration that some step must reach some status. Because there is no field identifying *which* step or transition a given dependency gates, this module tracks and surfaces outstanding dependencies as a read-only query (`list_outstanding_dependencies`) rather than inventing an automatic blocking gate on `start_step` the instruction's own field model does not support. This is consistent with "it does NOT execute research" and provides "deterministic workflow orchestration and persistence" — tracking, not enforcement.

**`start_workflow` is legal from both `queued` and `paused` — resume reuses the same `STARTED` event kind, needing no dual-role logic.** Unlike `strategy_evolution.REVISED` (ADR-0036), which had to branch its *effect* conditionally because the same event targeted different statuses depending on when it fired, `STARTED` here always means the same thing — "now running" — regardless of whether the prior status was `queued` (the initial start) or `paused` (a resume). The existing legal-transition table already permits both predecessors, so one function and one event kind cover both cases with zero special-casing — simpler than the M34 precedent, not an extension of it.

**`paused` → `running` is an ADR-added transition, not literally drawn.** The instruction's own diagram shows a strictly linear chain (`created → queued → running → paused → completed/failed → archived`) with no arrow back from `paused` to `running`. Reading the diagram as a literal, exhaustive graph would make `paused` a dead end — a workflow that pauses could never resume, only ever terminate. This ADR reads the diagram as the happy path (the same discipline `behavioural_finance` through `alpha_discovery` have each applied to their own terminal-status diagrams) and adds the resume edge as the one addition necessary for `paused` to be a meaningful, non-terminal state; `running`/`paused` may also each proceed directly to `completed`/`failed` exactly as drawn.

**`archived` is reachable from every non-terminal status, not only from `completed`/`failed` as literally drawn** — the sixth consecutive milestone reading its own brief's lifecycle diagram as the happy path, not an exhaustive enumeration.

**No operation in this milestone is identity-gated.** Unlike every module from `relationship_discovery` (M27) through `alpha_discovery` (M35), none of this milestone's seven statuses represents a human-gated positive verdict (an "approval"/"promotion") — `completed`/`failed` are objective, deterministic workflow outcomes recorded by whatever process is driving the workflow, not a business decision requiring a named approver. This is a disclosed absence, not an oversight.

## Decision

### Module, schema, and import contract

Add `aurum_core.research_orchestrator` — new schema `research_orchestrator`, new least-privilege role `aurum_research_orchestrator` (`SELECT, INSERT` only). **Imports `common` only, directly** — the same strictest-leaf contract every module since `research_scheduler` already has.

### Data model (insert-only/append-only throughout, docs/02 P-06)

- `workflows` — one immutable row per workflow: `workflow_id`, `name`, `workflow_type`, `priority` (a plain `int`, immutable from creation — no reprioritization event exists this milestone), `notes` (nullable), `created_at`. Never updated. `status`/`current_stage`/`started_at`/`completed_at` are not columns — resolved from `workflow_events`.
- `workflow_events` — a generic, append-only, `kind`-discriminated log, shared by both workflow-level and step-level events.
- `workflow_steps` — one immutable identity row per step: `step_id`, `workflow_id` (validated to exist), `step_name`, `step_order`, `source_module`, `created_at` (an ADR-added structural field, not in the instruction's literal field list — every insert-only row in this arc needs one). `status`/`started_at`/`completed_at` are not columns — resolved from `workflow_events`, filtered by `step_id` (see Context).
- `workflow_dependencies` — one immutable row per declared dependency: `dependency_id`, `workflow_id` (validated to exist), `depends_on_step` (a `step_id`, validated to exist), `required_status`, `created_at`. Never updated, no companion event log — pure declarative fact, queried, never automatically enforced (see Context).

### Lifecycle

```
created   -> {queued, archived}
queued    -> {running, archived}
running   -> {paused, completed, failed, archived}
paused    -> {running, completed, failed, archived}
completed -> {archived}
failed    -> {archived}
archived  -> {}                          # terminal
```

`archived` reachable from every non-terminal status via the same single `archive_workflow()`. Nine event kinds, all named by the instruction itself, zero additive kinds needed — the sixth consecutive milestone with this property, and the first with no dual-role event logic required at all.

### Step status (closed, no lifecycle diagram of its own)

```python
StepStatus = Literal["pending", "running", "completed"]
```

Derived from `STEP_STARTED`/`STEP_COMPLETED` events on the parent workflow's own log, filtered by `step_id`.

### Module split (mirrors every prior module in this arc)

`workflows.py` reaches only the first status (`create_workflow` → `created`, always registers, no gate). `steps.py` owns `add_workflow_step` (one-shot insert, no event; status derivation begins once `start_step` first fires). `dependencies.py` owns `add_dependency` (one-shot insert, validates both `workflow_id` and `depends_on_step` exist). `monitoring.py` owns every workflow-level transition (`queue_workflow`, `start_workflow`, `pause_workflow`, `complete_workflow`, `fail_workflow`, `archive_workflow`) plus step progression (`start_step`, `complete_step`) and read-only summaries (`compute_workflow_progress`, `summarize_monitoring`).

### Explicitly out of scope (restated from the instruction, binding)

Background workers, scheduling, research execution, AI, statistical calculations, trading logic.

## Consequences

1. **No additive event kind was needed, and — a first — no dual-role event logic was needed either** — the sixth consecutive milestone with zero additive kinds, and the simplest event-to-status mapping yet in this arc.
2. **`WorkflowStep` is the first secondary entity in this arc to derive genuine point-in-time state from the primary aggregate's shared event log** rather than being a single immutable insert — a necessary extension of the "assemble from events" pattern, not a new one.
3. **`WorkflowDependency` is tracked and queried, never automatically enforced** — the instruction's own field model names no "blocked step," so `start_step` performs no dependency check.
4. **`paused` → `running` is an ADR-added transition**, necessary for `paused` to be a meaningful, resumable state rather than a dead end.
5. **`archived` is reachable from every non-terminal status, not only from `completed`/`failed` as literally drawn.**
6. **No operation in this milestone is identity-gated** — a disclosed absence, since none of the seven statuses represents a human-gated approval.
7. **Zero changes to any existing module.** `research_orchestrator` imports only `common`; no existing module imports it back — including `research_scheduler` and `challenger`, despite the "orchestrator" naming proximity disclosed above.
8. **`list_outstanding_dependencies` degrades gracefully on a dependency whose `depends_on_step` does not resolve, rather than raising** — found during test-suite verification: the shared, persistent test Postgres database already carries dependency rows inserted directly by raw-SQL schema-grant/migration test fixtures (`depends_on_step='step-1'`, no corresponding `WorkflowStep` row), which the public API (`dependencies.add_dependency`) can never itself produce, since it always validates the step exists first. The query now skips a dependency whose step cannot be resolved instead of letting one out-of-band row fail the entire result, mirroring `market_universe.list_relationships_by_asset_class`'s identical precedent (ADR-0034 Consequences item 7).

## Verification

Full suite (black, ruff, mypy strict, import-linter, tests) is run and reported in the Milestone 36 completion report. No commit is made until the user requests one.
