# /docs/54-research-orchestrator.md

# Project Aurum — Research Orchestrator Foundation (Milestone 36)

| Field | Value |
|---|---|
| Document ID | DOC-54 |
| Status | APPROVED-DRAFT (new, Milestone 36; ADR-0038) |
| Module home | `aurum_core.research_orchestrator`; owns schema `research_orchestrator`, role `aurum_research_orchestrator` |
| Amends | `docs/03` §2/§3/§4 (`research_orchestrator` added, implemented); `docs/41` §11 (M36 marked built) |

---

## 1. Purpose and Honesty Statement

The Research Orchestrator is the deterministic coordinator of Aurum's research pipeline: it owns research workflows, stage progression, dependency tracking, and execution state. It is infrastructure, not an executor: it performs no research, calculates no statistics, generates no hypotheses, and makes no trading decisions. Its sole responsibility is to coordinate research across existing modules by tracking, not calling, them.

**Not a duplicate of `research_scheduler`** (Milestone 26, self-titled "Research Scheduler & Orchestrator Foundation") — that module answers "which single job runs next" via a flat priority queue; this module answers "how does a multi-step workflow progress," with step ordering and dependency tracking neither `research_scheduler` nor `challenger.run_challenger_validation` provide. See ADR-0038 Context for the full disclosure.

## 2. Scope and Non-Goals

**In scope**: a `ResearchWorkflow` registry (name, type, current stage, priority, notes) with a seven-state lifecycle including a genuinely resumable `paused` state; a separate `WorkflowStep` entity with its own event-derived three-state status; a separate, purely declarative `WorkflowDependency` entity; append-only domain events; a persistent, queryable repository.

**Explicitly out of scope**: background workers, scheduling, research execution, AI, statistical calculations, trading logic. This module never invokes another module, never computes a priority score, and never enforces a dependency automatically.

## 3. Vocabulary

### 3.1 Workflow type, current stage, step name (open, no closed vocabulary)

`workflow_type`, `current_stage`, `step_name` are all plain `str` fields — the instruction names no illustrative values for any of them.

### 3.2 Source module (open, documented reference set)

`source_module` (on `WorkflowStep`) is a plain `str`. Nine known values are published for documentation only, never a validation gate: `relationship_discovery`, `hypothesis_engine`, `validation_evidence_engine`, `monte_carlo_scenario_engine`, `behavioural_finance`, `market_universe`, `research_registry`, `strategy_evolution`, `alpha_discovery`.

### 3.3 Workflow statuses (closed)

`created`, `queued`, `running`, `paused`, `completed`, `failed`, `archived`.

### 3.4 Step statuses (closed, no lifecycle diagram of its own)

`pending`, `running`, `completed`. Derived from `STEP_STARTED`/`STEP_COMPLETED` events on the parent workflow's own event log (ADR-0038 Context/Consequences item 2).

### 3.5 Event kinds

Nine kinds, all named by the instruction itself, zero additive kinds needed (ADR-0038 Context/Consequences item 1): `CREATED`, `QUEUED`, `STARTED`, `STEP_STARTED`, `STEP_COMPLETED`, `PAUSED`, `COMPLETED`, `FAILED`, `ARCHIVED`. `STEP_STARTED`/`STEP_COMPLETED` never change the workflow's own status.

## 4. Data Model

### 4.1 `workflows` (insert-only)

`workflow_id` (PK), `name`, `workflow_type`, `priority` (immutable `int`), `notes` (nullable), `created_at`. Never updated. `status`/`current_stage`/`started_at`/`completed_at` are not columns — see §4.2.

### 4.2 `workflow_events` (append-only, `kind`-discriminated)

`id`, `workflow_id`, `kind`, `payload` (JSONB, carries `step_id` for step-scoped kinds), `recorded_at`. A workflow's `status`/`current_stage`/`started_at`/`completed_at` are always resolved fresh from this log (P-06).

### 4.3 The assembled `ResearchWorkflow` read model

The immutable `workflows` row plus `status`/`current_stage`/`started_at`/`completed_at`, resolved from `workflow_events` at read time. `current_stage` updates to the most recently started step's `step_name` (ADR-0038 Decision).

### 4.4 `workflow_steps` (insert-only identity row)

`step_id` (PK), `workflow_id` (validated to exist), `step_name`, `step_order`, `source_module`, `created_at` (ADR-added structural field). Never updated. `status`/`started_at`/`completed_at` are not columns — resolved from the parent workflow's `workflow_events`, filtered by `step_id`.

### 4.5 `workflow_dependencies` (insert-only, no companion event log)

`dependency_id` (PK), `workflow_id` (validated to exist), `depends_on_step` (a `step_id`, validated to exist), `required_status`, `created_at`. Never updated. Purely declarative — queried, never automatically enforced (ADR-0038 Context/Consequences item 3).

## 5. Lifecycle and Pipeline

### 5.1 States and legal transitions

```
created   -> {queued, archived}
queued    -> {running, archived}
running   -> {paused, completed, failed, archived}
paused    -> {running, completed, failed, archived}
completed -> {archived}
failed    -> {archived}
archived  -> {}                          # terminal
```

`archived` reachable from every non-terminal status via the same single `archive_workflow()`. `paused -> running` is an ADR-added transition (ADR-0038 Context/Consequences item 4) — without it, `paused` would be a dead end.

### 5.2 Creation, steps, dependencies

```
create_workflow(name, workflow_type, priority, ...)
    -> repository.insert_workflow + CREATED event      (status="created", always — no gate)

add_workflow_step(workflow_id, step_name, step_order, source_module, ...)
    -> validates workflow_id exists
    -> repository.insert_step                           (no event; status="pending" by default)

add_dependency(workflow_id, depends_on_step, required_status, ...)
    -> validates workflow_id and depends_on_step both exist
    -> repository.insert_dependency                      (no event, no lifecycle)
```

### 5.3 Monitoring-driven progression

| Operation | Legal from | Effect |
|---|---|---|
| `queue_workflow` | `created` | →`queued` |
| `start_workflow` | `queued` or `paused` | →`running`; sets `started_at` on the initial start; also used to resume |
| `pause_workflow` | `running` | →`paused` |
| `complete_workflow` | `running` or `paused` | →`completed`; sets `completed_at` |
| `fail_workflow` | `running` or `paused` | →`failed`; sets `completed_at` |
| `archive_workflow` | any non-terminal | →`archived` |
| `start_step` | step status `pending` | step →`running`; updates the workflow's `current_stage` to this step's `step_name` |
| `complete_step` | step status `running` | step →`completed` |
| `compute_workflow_progress` | (read-only) | total/pending/running/completed step counts |
| `summarize_monitoring` | (read-only) | current status, current stage, step/dependency counts |

No operation in this milestone is identity-gated (ADR-0038 Context/Consequences item 6).

## 6. Dependency Tracking (declarative, queried, never enforced)

`add_dependency` records that a workflow's progression depends on some step reaching some status. `list_outstanding_dependencies`/`list_dependencies_by_workflow` compare each declared `required_status` against the referenced step's *current* status (via `assemble_step`) using a simple ordinal comparison (`pending` < `running` < `completed`) to determine satisfaction. Nothing in this module blocks `start_step`/`start_workflow` automatically on an unsatisfied dependency (ADR-0038 Context).

## 7. Repository Operations

**Workflow**: `create_workflow`, `get_workflow_row`, `assemble_workflow`, `list_workflows` (generic filter), `list_by_status`, `list_by_priority`, `list_running`, `list_failed`, `list_completed`, `list_long_running(before)`.

**Step**: `add_workflow_step`, `get_step_row`, `assemble_step`, `list_steps_by_workflow`.

**Dependency**: `add_dependency`, `get_dependency_row`, `assemble_dependency`, `list_dependencies_by_workflow`, `list_outstanding_dependencies`.

## 8. Future Integration (not implemented this milestone)

| Future system | Integration |
|---|---|
| `research_scheduler` (M26) | A possible future integration where each `WorkflowStep` dispatches as a `ResearchJob` — not implemented this milestone |
| Relationship Discovery Engine, Hypothesis Engine, Validation & Evidence Engine, Monte Carlo & Scenario Engine, Behavioural Finance, Market Universe, Research Registry, Strategy Evolution, Alpha Discovery | Each is a `source_module` value a `WorkflowStep` may name; none is invoked |
| `challenger.run_challenger_validation` | A possible future model for what one workflow's steps could represent, formalised as persisted, queryable state |
| Decision Engine (future) | A possible future consumer of completed workflow outcomes |

None of this is implemented; the table exists so a future milestone knows exactly which seam to build against, per the instruction's own request.

## 9. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller / future scheduler daemon] -->|name, workflow_type, priority| WF[workflows.py\ncreate_workflow]
    WF --> REPO[repository.py]
    CALLER -->|step_name, step_order, source_module| STEP[steps.py\nadd_workflow_step]
    STEP -->|validates workflow exists| REPO
    CALLER -->|depends_on_step, required_status| DEP[dependencies.py\nadd_dependency]
    DEP -->|validates workflow + step exist| REPO
    MON[monitoring.py\nqueue / start / pause /\ncomplete / fail / archive /\nstart_step / complete_step] --> REPO
    REPO --> DB[(research_orchestrator schema)]
    REPO --> EVENTS[events.py]
    EVENTS --> DB
    LIFECYCLE[lifecycle.py\nlegal transitions] -.enforced by.-> MON
```

## 10. Sequence Diagram — workflow creation, stepping, pause/resume, completion

```mermaid
sequenceDiagram
    participant C as Caller
    participant W as workflows.py
    participant S as steps.py
    participant M as monitoring.py
    participant R as repository.py

    C->>W: create_workflow(name, workflow_type, priority)
    W->>R: insert_workflow + CREATED
    R-->>C: ResearchWorkflow (status=created)

    C->>S: add_workflow_step(workflow_id, "discover", 1, "relationship_discovery")
    S->>R: insert_step

    C->>M: queue_workflow(workflow_id)
    M->>R: record QUEUED (-> queued)
    C->>M: start_workflow(workflow_id)
    M->>R: record STARTED (-> running)

    C->>M: start_step(step_id)
    M->>R: record STEP_STARTED (step -> running, current_stage updated)
    C->>M: pause_workflow(workflow_id)
    M->>R: record PAUSED (-> paused)
    C->>M: start_workflow(workflow_id)
    M->>R: record STARTED (resume, -> running)

    C->>M: complete_step(step_id)
    M->>R: record STEP_COMPLETED (step -> completed)
    C->>M: complete_workflow(workflow_id)
    M->>R: record COMPLETED (-> completed)
```

## 11. Research Workflow Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> created: CREATED
    created --> queued: QUEUED
    queued --> running: STARTED
    running --> paused: PAUSED
    paused --> running: STARTED (resume)
    running --> completed: COMPLETED
    running --> failed: FAILED
    paused --> completed: COMPLETED
    paused --> failed: FAILED
    created --> archived: ARCHIVED
    queued --> archived: ARCHIVED
    running --> archived: ARCHIVED
    paused --> archived: ARCHIVED
    completed --> archived: ARCHIVED
    failed --> archived: ARCHIVED
    archived --> [*]
```

## 12. Import Contract

`research_orchestrator` may import (direct): `common` only — the same strictest-leaf contract every module since `research_scheduler` already has. No module imports `research_orchestrator` back.

## 13. Testing and Verification

Unit tests cover: state-machine legality (every legal and illegal transition, including pause/resume), workflow creation, step addition and status derivation from the shared event log, dependency declaration and satisfaction-checking, monitoring transitions (queue/start/pause/complete/fail/archive/start_step/complete_step, including every illegal-transition case), repository queries (by status, priority, running, failed, completed, long-running, outstanding dependencies), schema/role grants, migration idempotency, event emission, and a structural no-circular-import proof.

## 14. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0038` | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New research_orchestrator register (this doc) | Legality unit tests |
| §7 Repository | — | Query unit tests |

---
*End of DOC-54.*
