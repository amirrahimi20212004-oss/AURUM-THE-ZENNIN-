research_orchestrator — the Research Orchestrator foundation: the deterministic coordinator of Aurum's research pipeline (Milestone 36; ADR-0038; `docs/54`). Owns schema `research_orchestrator`. **Not a background worker, not a scheduler, not research execution, not ML/AI, not statistical calculation, not trading logic.** It imports nothing beyond `common` — the same strictest-leaf import contract every module since `research_scheduler` already has.

## Status (Milestone 36 — Research Orchestrator foundation)

`research_orchestrator` is new this milestone.

- **Not a duplicate of `research_scheduler`** (Milestone 26, self-titled "Research Scheduler & Orchestrator Foundation") — that module is a flat, single-job priority queue with no step ordering or dependency concept; this module coordinates multi-step, dependency-aware workflows. **Also distinct from `challenger.run_challenger_validation`** — an imperative, non-persisted, fixed-sequence orchestration, not a generic, queryable, pausable workflow entity. See ADR-0038 Context for the full disclosure.
- **Three entities**: `ResearchWorkflow` (lifecycle-bearing, seven states) plus `WorkflowStep` and `WorkflowDependency`.
- **`WorkflowStep` derives genuine point-in-time status from the parent workflow's own shared event log** — a first for a secondary entity in this arc (every prior secondary entity since `research_registry.ExperimentResult` was a single immutable insert with no derived state). `STEP_STARTED`/`STEP_COMPLETED` events carry the target `step_id` in their payload; `assemble_step` filters the parent's log by that id.
- **`lifecycle.py`**: `WorkflowStatus` (7 values, closed `Literal`) with an explicit `_LEGAL_TRANSITIONS` table and `LifecycleError` (`created`→`queued`→`running`→`paused`→`completed`/`failed`→`archived`). `archived` reachable from every non-terminal status via the same single `archive_workflow()`.
- **`paused`→`running` is an ADR-added transition** — without it, `paused` would be a dead end. `start_workflow` reuses the identical `STARTED` event kind for both the initial start and a resume, with zero dual-role branching needed (unlike `strategy_evolution.REVISED`) — the sixth consecutive milestone needing zero additive event kinds, and the first needing no dual-role logic at all.
- **`WorkflowDependency` is purely declarative** — its own field model names no "blocked step," so this module tracks and surfaces outstanding dependencies (`list_outstanding_dependencies`, a deterministic ordinal comparison of step statuses) rather than automatically enforcing them as a gate on `start_step`.
- **No operation in this milestone is identity-gated** — a disclosed absence; none of the seven statuses represents a human-gated approval.
- **`models.py`, `db.py`**: `WorkflowRow` (insert-only) + `WorkflowEventRow` (append-only, `kind`-discriminated, shared by workflow- and step-level events) + `WorkflowStepRow`/`WorkflowDependencyRow` (insert-only identity rows) + engine/session.
- **`events.py`**: the low-level `record_event`/`list_events_for_workflow` primitives, plus the nine named domain-event dataclasses.
- **`repository.py`**: `ResearchWorkflow`/`WorkflowStep`/`WorkflowDependency` — the assembled read models. Query functions: `list_by_status`, `list_by_priority`, `list_running`, `list_failed`, `list_completed`, `list_long_running`, `list_steps_by_workflow`, `list_dependencies_by_workflow`, `list_outstanding_dependencies`.
- **`workflows.py`**: `create_workflow` (reaches only `created` — always registers, no gate).
- **`steps.py`**: `add_workflow_step` (validates `workflow_id` exists; `step_order` is caller-supplied, not module-computed).
- **`dependencies.py`**: `add_dependency` (validates `workflow_id` and `depends_on_step` both exist; `required_status` validated against this module's own closed vocabulary).
- **`monitoring.py`**: `queue_workflow`, `start_workflow` (start or resume), `pause_workflow`, `complete_workflow`, `fail_workflow`, `archive_workflow`, `start_step`, `complete_step`, `compute_workflow_progress`, `summarize_monitoring`.

**Future integration** (`docs/54` §8): `research_scheduler` (a possible future per-step job dispatch), the nine research engines built in M27–M35 (each a `source_module` value), `challenger.run_challenger_validation` (a possible model for what a workflow's steps could formalise), and a future Decision Engine are each named future consumers/integrations — none of this is wired up yet.

See the Milestone 36 completion report (root `README.md`) for the full file-by-file summary.

### Local setup

Requires `AURUM_RESEARCH_ORCHESTRATOR_DATABASE_URL` (defaults to the `aurum_research_orchestrator` role). `lifecycle.py`/`classification.py` are pure, in-memory — no database connection needed to use either directly.
