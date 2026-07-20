# /docs/64-autonomous-research-orchestrator.md

# Project Aurum — Autonomous Research Orchestrator (Milestone 46)

| Field | Value |
|---|---|
| Document ID | DOC-64 |
| Status | APPROVED-DRAFT (new, Milestone 46; ADR-0048) |
| Module home | `aurum_core.research.autonomous_orchestrator`; **extends** the existing `research` schema/role (Milestone 3/44/45) — no new bounded context |
| Amends | `docs/03` §2/§3 (`research` extension note); `docs/41` §11 (M46 marked built) |

---

## 1. Purpose and Honesty Statement

The Autonomous Research Orchestrator coordinates the complete research lifecycle: it determines what research should be executed next based on existing knowledge, opportunity rankings, edge health, and configurable research priorities. It orchestrates research. It performs no statistical analysis, executes no trades, allocates no capital, and generates no market signals. It implements no Machine Learning, no AI, no reinforcement learning, and no optimisation algorithm — every priority score is a deterministic, closed-form, explainable computation.

**Not a duplicate of `aurum_core.research_scheduler`** (Milestone 26) — that module decides *when and in what order* research runs across five broad research domains via a flat, single-job priority queue with an unbounded additive score, common-only, with no integration into edges or opportunities. This module's `ResearchTask` is edge/opportunity-centric, uses a bounded `[0, 1]`-normalized convex-combination priority score, and reads real `EdgeHealth`/`OpportunityRanking` facts directly.

**Not a duplicate of `aurum_core.research_orchestrator`** (Milestone 36) — that module is a generic, dependency-aware multi-step `ResearchWorkflow` coordinator with no scheduling policy of any kind and no integration with edges or opportunities. This module has no step/dependency concept at all; it is entirely about *which single task* deserves attention next, not about coordinating a workflow's own internal steps.

See ADR-0048 Context for the full three-way disambiguation.

## 2. Scope and Non-Goals

**In scope**: registering research tasks referencing an edge and/or an opportunity; deterministic, weighted priority scoring reading real `EdgeHealth`/`EdgeEvidence`/`OpportunityRanking` facts; batch queue computation producing an immutable, versioned leaderboard; per-task scheduling and archival; execution reporting (start/complete, success or failure); automatic per-key supersession; a fully immutable execution-history log; monitoring queries over backlog, throughput, and failure.

**Explicitly out of scope**: statistical analysis of any kind, trade execution, capital allocation, market signal generation, machine learning, AI, reinforcement learning, optimisation algorithms, portfolio optimisation, order execution. This module never imports `aurum_core.analytics` and never invokes any analysis runner — it only ever records that an external process began and finished one.

## 3. Vocabulary

### 3.1 Research task status (closed — six states)

```python
ResearchTaskStatus = Literal[
    "queued", "scheduled", "running", "completed", "superseded", "archived",
]
```

`archived` is the sole terminal status, reachable from every non-terminal status via `archive_task()`.

### 3.2 Task types (open — documented, not validated; closed vocabularies are structurally forbidden here)

```python
KNOWN_TASK_TYPES: frozenset[str] = frozenset({
    "validation", "revalidation", "edge_review",
    "opportunity_review", "analytics_refresh", "research_archive",
})
```

Documentation only — never validated against. A closed set would violate the instruction's own "must support additional task types without schema modification" requirement.

### 3.3 Event kinds (all six named directly by the instruction — no ADR invention needed)

`ResearchTaskCreated`, `ResearchTaskScheduled`, `ResearchTaskStarted`, `ResearchTaskCompleted`, `ResearchTaskSuperseded`, `ResearchTaskArchived`.

### 3.4 Execution outcome (closed — two values, orthogonal to task status)

```python
ExecutionOutcome = Literal["success", "failure"]
```

Resolves the instruction's own missing "Failed" lifecycle state — see ADR-0048 Context.

### 3.5 Numerical parameters (plain hardcoded defaults, mirrors `OpportunityRankingParameters`)

```python
@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchTaskPriorityParameters:
    weights: dict[str, Decimal] = field(default_factory=lambda: {
        "opportunity_rank": Decimal("0.25"),
        "edge_health": Decimal("0.20"),
        "validation_age": Decimal("0.20"),
        "evidence_freshness": Decimal("0.15"),
        "regime_change": Decimal("0.10"),
        "historical_failure_count": Decimal("0.10"),
    })
    validation_age_reference_days: Decimal = Decimal("90")
    evidence_freshness_reference_days: Decimal = Decimal("90")
    historical_failure_reference_count: int = 5
```

The weights must be non-negative and sum to exactly `1`.

## 4. Data Model

### 4.1 `research_tasks` (insert-only)

`research_task_id` (PK), `task_type` (open string), `edge_id` (nullable, validated against `edge_lifecycle` when supplied), `opportunity_id` (nullable, validated against `opportunity_ranking` when supplied), `created_at`. `status` resolved from `research_task_events`.

### 4.2 `research_task_events` (append-only, `kind`-discriminated, its own dedicated log)

`id`, `research_task_id`, `kind`, `payload`, `recorded_at`. Exposed publicly as `ResearchExecutionHistory` — satisfies "Retrieve Task History" directly, no separate table (mirrors `EdgeLifecycleEvent`'s precedent).

### 4.3 `research_queue_entries` (insert-only, immutable, one row per task per queue-computation pass)

`research_queue_id` (PK), `research_task_id` (validated), `task_type` (denormalized), `priority_score`, `queue_position`, `queue_version`, `computed_at`, `created_at`.

### 4.4 `research_schedules` (insert-only, immutable, exactly one per task)

`research_schedule_id` (PK), `research_task_id` (validated), `priority_score` (recomputed fresh at scheduling time), `queue_position` (nullable, informational), `scheduled_at`, `created_at`.

### 4.5 `research_executions` (insert-only, immutable, exactly one per task, written atomically at completion)

`research_execution_id` (PK), `research_task_id` (validated), `started_at` (looked up from the task's own `ResearchTaskStarted` event), `completed_at`, `duration_seconds` (exact `Decimal`), `outcome` (`"success"`/`"failure"`), `failure_reason` (nullable, required when `outcome == "failure"`), `created_at`.

## 5. Lifecycle and Pipeline

### 5.1 States and legal transitions

```
queued     -> {scheduled, archived}
scheduled  -> {running, superseded, archived}
running    -> {completed, archived}
completed  -> {superseded, archived}
superseded -> {archived}
archived   -> {}
```

`archived` reachable from every non-terminal status via the same single `archive_task()`. `scheduled -> superseded` (skipping `running`/`completed`) is legal and expected, mirroring `opportunity_ranking`'s identical `evaluated -> superseded` precedent (ADR-0048 Context).

### 5.2 Registering a task

```
register_task(task_type, at, edge_id=None, opportunity_id=None, research_task_id=None) -> ResearchTask
    -> validates edge_id exists and is not retired, if supplied
    -> validates opportunity_id exists, if supplied
    -> creates a new ResearchTask (status "queued"), fires ResearchTaskCreated
    -> if another task shares the same (task_type, edge_id, opportunity_id) key
       and is not "running"/"superseded"/"archived": that task transitions to
       "superseded", fires ResearchTaskSuperseded
```

### 5.3 Computing the queue

```
compute_queue(at, regime_changed=False, params=ResearchTaskPriorityParameters()) -> tuple[ResearchQueue, ...]
    -> gathers every task in status "queued"
    -> computes each one's priority_score via compute_priority_score
    -> sorts by (priority_score descending, research_task_id ascending)
    -> assigns queue_position = 1, 2, 3, ...
    -> writes one fresh ResearchQueue row per task for this pass
    -> returns () if nothing is queued (no queue_version consumed)
```

### 5.4 Scheduling a task

```
schedule_task(research_task_id, at, regime_changed=False, params=...) -> ResearchSchedule
    -> validates task exists and is status "queued"
    -> recomputes priority_score fresh (never trusts a stale queue snapshot)
    -> looks up queue_position from the latest ResearchQueue row for this task, if any
    -> inserts ResearchSchedule, fires ResearchTaskScheduled (queued -> scheduled)
    -> supersession check as in §5.2, scoped to the same key
```

### 5.5 Reporting execution

```
start_task_execution(research_task_id, at) -> ResearchTask
    -> validates task exists and is status "scheduled"
    -> fires ResearchTaskStarted (scheduled -> running)

complete_task_execution(research_task_id, at, outcome, failure_reason=None) -> ResearchExecution
    -> validates task exists and is status "running"
    -> validates failure_reason is supplied iff outcome == "failure"
    -> looks up started_at from the task's own ResearchTaskStarted event
    -> computes duration_seconds exactly (Decimal, never float)
    -> inserts ResearchExecution, fires ResearchTaskCompleted (running -> completed)
    -> supersession check as in §5.2, scoped to the same key
```

### 5.6 Monitoring-driven progression

| Operation | Legal from | Effect |
|---|---|---|
| `archive_task` | any non-terminal | →`archived`; requires a `reason` |

## 6. References (validated intra-context, never dereferenced beyond `edge_lifecycle`/`opportunity_ranking`)

`ResearchTask.edge_id`/`.opportunity_id` are validated to exist against `edge_lifecycle`/`opportunity_ranking` directly — both are sibling subpackages under `research`, so these are ordinary intra-package references, not opaque cross-module pointers. No reference in this module reaches outside `research` itself.

## 7. Repository Operations

**ResearchTask**: `register_task`, `get_research_task_row`, `assemble_research_task`, `list_tasks_by_status` (Retrieve Queue/Scheduled/Running/Completed/Archived Tasks), `list_tasks_by_edge` (Retrieve Tasks by Edge), `list_tasks_by_opportunity` (Retrieve Tasks by Opportunity), `list_tasks_by_priority` (Retrieve Tasks by Priority, from the latest queue pass).

**ResearchExecutionHistory**: `list_research_task_history` (Retrieve Task History).

**ResearchQueue**: `list_current_queue` (Retrieve Queue).

**ResearchSchedule**: `assemble_research_schedule`.

**ResearchExecution**: `assemble_research_execution`, `list_executions_by_edge`.

## 8. Monitoring Queries

Queue depth (`compute_queue_depth()`, count of status="queued" tasks), oldest queued task (`get_oldest_queued_task()`), highest priority task (`get_highest_priority_task()`, top of the latest queue pass), completed task count (`compute_completed_task_count()`, tasks whose status index reached at least `completed`), failed task count (`compute_failed_task_count()`, count of `ResearchExecution` rows with `outcome == "failure"`), average execution duration (`compute_average_execution_duration()`), validation backlog (`compute_validation_backlog()`, queued/scheduled tasks with `task_type` in `{"validation", "revalidation"}`), opportunity backlog (`compute_opportunity_backlog()`, queued/scheduled tasks with `task_type == "opportunity_review"`), edge review backlog (`compute_edge_review_backlog()`, queued/scheduled tasks with `task_type == "edge_review"`), research throughput (`compute_research_throughput()`, executions per elapsed day, measured against the latest execution's own timestamp — never wall-clock `now()`).

## 9. Prioritisation Algorithm

### 9.1 Six independently-owned urgency formulas, all `[0, 1]`, absent input → `0`

```
opportunity_rank_urgency      = 1 / rank                         (0 if not currently ranked)
edge_health_urgency           = 1 - health_score                 (0 if no health recorded)
validation_age_urgency        = min(1, age_days / ref_days)      (0 if never validated)
evidence_freshness_urgency    = min(1, staleness_days / ref_days) (0 if no evidence)
regime_change_urgency         = 1 if regime_changed else 0        (caller-supplied)
historical_failure_urgency    = min(1, failure_count / ref_count)
```

Every component is its own **urgency** score — higher always means "more deserving of attention now," a deliberate inversion of `opportunity_ranking`'s own "higher = better" convention for the same underlying facts (edge health, evidence age) — disclosed once here rather than per component (ADR-0048 Context).

### 9.2 Composite priority score

```
priority_score = sum(weight[k] * urgency[k] for k in urgency)
```

Provably bounded in `[0, 1]`, since every urgency is itself bounded in `[0, 1]` and the weights are non-negative and sum to exactly `1`.

### 9.3 Input validation (reject, never silently substitute)

1. The task must exist and be in the required status for the operation (`queued` for `schedule_task`, `scheduled` for `start_task_execution`, `running` for `complete_task_execution`).
2. `failure_reason` is required if and only if `outcome == "failure"`.
3. `ResearchTaskPriorityParameters`'s own weights must be non-negative and sum to exactly `1`; every reference constant must be positive.

Every failure raises `ValueError`/`ResearchTaskLifecycleError` immediately; no row is ever written for a rejected request.

## 10. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller] -->|task_type, edge_id, opportunity_id| REG[autonomous_orchestrator/tasks.py\nregister_task]
    CALLER -->|at| CQ[autonomous_orchestrator/queue_management.py\ncompute_queue]
    CALLER -->|research_task_id| SCH[autonomous_orchestrator/queue_management.py\nschedule_task]
    CALLER -->|at| EXEC[autonomous_orchestrator/execution.py\nstart/complete_task_execution]
    REG -->|assemble_edge, assemble_opportunity| ELC[research.edge_lifecycle]
    SCH -->|get_latest_edge_health, list_edge_evidence| ELC
    SCH -->|list_current_rankings| ORK[research.opportunity_ranking]
    REG --> REPO[autonomous_orchestrator/repository.py]
    CQ --> REPO
    SCH --> REPO
    EXEC --> REPO
    REPO --> DB[(research schema)]
    REPO --> EVENTS[autonomous_orchestrator/events.py]
    EVENTS --> DB
    MON[autonomous_orchestrator/queue_management.py\narchive_task] --> REPO
```

## 11. Sequence Diagram — registration, queue computation, scheduling, execution

```mermaid
sequenceDiagram
    participant C as Caller
    participant Reg as tasks.py
    participant QM as queue_management.py
    participant Ex as execution.py
    participant ELC as edge_lifecycle
    participant ORK as opportunity_ranking
    participant Repo as repository.py

    C->>Reg: register_task(task_type, edge_id, opportunity_id)
    Reg->>Repo: insert_research_task (queued) + ResearchTaskCreated
    Repo-->>C: ResearchTask (queued)

    C->>QM: compute_queue(at)
    QM->>ELC: get_latest_edge_health, list_edge_evidence (per task)
    QM->>ORK: list_current_rankings (per task)
    QM->>Repo: insert_research_queue_entry x N
    Repo-->>C: tuple[ResearchQueue, ...]

    C->>QM: schedule_task(research_task_id)
    QM->>Repo: insert_research_schedule + ResearchTaskScheduled
    Repo-->>C: ResearchSchedule

    C->>Ex: start_task_execution(research_task_id)
    Ex->>Repo: ResearchTaskStarted (running)
    C->>Ex: complete_task_execution(research_task_id, outcome)
    Ex->>Repo: insert_research_execution + ResearchTaskCompleted
    Repo-->>C: ResearchExecution
```

## 12. Research Task Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> queued: ResearchTaskCreated
    queued --> scheduled: ResearchTaskScheduled
    scheduled --> running: ResearchTaskStarted
    running --> completed: ResearchTaskCompleted
    completed --> superseded: ResearchTaskSuperseded
    scheduled --> superseded: ResearchTaskSuperseded
    queued --> archived: ResearchTaskArchived
    scheduled --> archived: ResearchTaskArchived
    running --> archived: ResearchTaskArchived
    completed --> archived: ResearchTaskArchived
    superseded --> archived: ResearchTaskArchived
    archived --> [*]
```

## 13. Import Contract

Unchanged: `research` (including this new `autonomous_orchestrator` subpackage) keeps its existing, already-broad import contract. No new import-linter contract is needed — `autonomous_orchestrator` imports only its own siblings `edge_lifecycle`/`opportunity_ranking` (ordinary intra-`research` imports) plus `research.db`/`research.models.Base`/`common`. It never imports `aurum_core.analytics`, `aurum_core.research_scheduler`, or `aurum_core.research_orchestrator`.

## 14. Statistical/Design Limitations (required disclosure)

Priority scores are a deterministic function of already-governed `edge_lifecycle`/`opportunity_ranking` facts, a handful of independently-owned saturating/reciprocal formulas, and one caller-supplied boolean (`regime_changed`) — they are not a probability, a forecast, or the output of any search/optimisation procedure. `regime_changed`'s own caller-supplied nature is a disclosed, deliberate reuse of `research_scheduler`'s own identical precedent, not a new design. This module performs no independent verification of `edge_lifecycle`/`opportunity_ranking`'s own facts, and never invokes any analysis runner itself — a `ResearchTask`'s own "how" is entirely the responsibility of whichever external process reports `start_task_execution`/`complete_task_execution`.

## 15. Testing and Verification

Unit tests cover: every legal/illegal lifecycle transition (including the direct `scheduled -> superseded` skip and the universal `archive_task` escape hatch); the monotonic-status-index derivation under repeated events; every urgency formula against hand-computed worked examples (reciprocal rank, saturating age/staleness, boundary/saturation cases); the composite priority score; per-key supersession (including the `running`-exclusion asymmetry); queue computation (sort order, tie-break, position assignment, repeatable passes); scheduling (fresh recomputation, queue-position lookup); execution reporting (started_at lookup from the event log, duration computation, outcome/failure_reason validation); repository operations (duplicate protection, validated foreign keys, every named "Retrieve" query); monitoring queries (queue depth, oldest/highest-priority task, completed/failed counts, average duration, the three named backlogs, throughput); schema/role grants; migration idempotency; and a structural no-circular-import proof confirming no import path to `aurum_core.analytics`/`aurum_core.research_scheduler`/`aurum_core.research_orchestrator`. Target: ≥280 deterministic tests.

## 16. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0048` (extends the `research` schema) | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New `autonomous_orchestrator` subpackage (this doc) | Legality unit tests |
| §9 Prioritisation | — | Numerical correctness/accuracy unit tests, worked-example smoke tests |
| §7 Repository | — | Query unit tests |

---
*End of DOC-64.*
