# /docs/57-analytics-framework.md

# Project Aurum — Analytics Framework Foundation (Milestone 39)

| Field | Value |
|---|---|
| Document ID | DOC-57 |
| Status | APPROVED-DRAFT (new, Milestone 39; ADR-0041) |
| Module home | `aurum_core.analytics`; owns schema `analytics`, role `aurum_analytics` |
| Amends | `docs/03` §2/§3/§4 (`analytics` added, implemented); `docs/41` §11 (M39 marked built) |

---

## 1. Purpose and Honesty Statement

The Analytics Framework provides the deterministic infrastructure for quantitative analysis within Aurum: how analytical models are registered, versioned, executed, monitored, and referenced. It implements no statistical algorithm anywhere in its own code — every future statistical engine (Correlation, Cointegration, Lead/Lag, Regime Detection, Mutual Information, PCA, Clustering) computes its own numbers and hands them to this framework as an opaque reference. Its sole responsibility is the deterministic domain model, event sourcing, repositories, lifecycle, persistence, and monitoring for analysis definitions, their executions, and their results.

**Not a duplicate of `feature_mining`** (Milestone 21, thirty real computed quantitative features), **`execution_analysis`** (Milestone 19, a real six-step cost-attribution waterfall), or the several independently-reimplemented **`*.metrics`** modules (`research.metrics`/`edge.metrics`/`paper.metrics`/`discovery.metrics`) — every one of those computes real numbers today; this module computes nothing. Also distinct from `monte_carlo_scenario_engine`/`validation_evidence_engine`'s own named-method `Protocol` interfaces — `analysis_type` here is a fully open string, never a named method. See ADR-0041 Context for the full disclosure.

## 2. Scope and Non-Goals

**In scope**: an `Analysis` registry (name, type, version) with a five-state linear lifecycle; a separate `AnalysisExecution` entity tracking individual runs; a separate `AnalysisResult` entity recording what a finished run produced; append-only domain events; a persistent, queryable repository.

**Explicitly out of scope**: correlation, cointegration, lead/lag, PCA, mutual information, regime detection, clustering, machine learning, AI, trading logic, portfolio optimisation. This module never computes a correlation coefficient, a p-value, or a cluster assignment — every such value lives wherever `result_reference` opaquely points, never inside this module.

## 3. Vocabulary

### 3.1 Execution identifier, result type (open, no closed vocabulary)

`execution_identifier` (on `AnalysisExecution`) and `result_type` (on `AnalysisResult`) are both plain `str` fields — the instruction names no illustrative values for either.

### 3.2 Analysis type (open, documented illustrative set)

Seven known values are published for documentation only, never a validation gate, drawn directly from the instruction's own Objective section: `correlation`, `cointegration`, `lead_lag`, `regime_detection`, `mutual_information`, `pca`, `clustering`.

### 3.3 Reference modules (open, documented reference set)

Eight known values are published for documentation only, never a validation gate, matching the instruction's own References list exactly: `market_universe`, `research_registry`, `research_orchestrator`, `alpha_discovery`, `decision_engine`, `portfolio_intelligence`, `strategy_evolution`, `validation_evidence_engine`. `dataset_reference`/`result_reference` are the opaque pointers this vocabulary describes — stored, never dereferenced; neither field has a companion "kind" column to validate against.

### 3.4 Analysis statuses (closed)

`created`, `registered`, `active`, `deprecated`, `archived` — a strictly linear chain in the instruction's own diagram, with no `OR` branch anywhere in `Analysis`'s own progression (ADR-0041 Context).

### 3.5 Execution statuses (closed)

`created`, `running`, `completed`, `failed`, `archived`. `created` is documented for completeness but never actually produced through the public API — `start_execution` is the sole creation entry point and always fires `EXECUTION_STARTED` in the same call (ADR-0041 Context/Consequences item 2). `archived` is reached only via the parent `Analysis`'s own `AnalysisArchived` event, sweeping every execution regardless of prior status (ADR-0041 Context/Consequences item 3).

### 3.6 Result status (closed, single value, no lifecycle diagram of its own)

`recorded` — the only reachable value, event-sourced from a single `RESULT_RECORDED` event, fixed for the entity's entire life.

### 3.7 Event kinds

Nine kinds, all named by the instruction itself, zero additive kinds needed (ADR-0041 Consequences item 1): `CREATED`, `REGISTERED`, `ACTIVATED`, `EXECUTION_STARTED`, `EXECUTION_COMPLETED`, `EXECUTION_FAILED`, `RESULT_RECORDED`, `DEPRECATED`, `ARCHIVED`.

## 4. Data Model

### 4.1 `analyses` (insert-only)

`analysis_id` (PK), `analysis_name`, `analysis_type`, `version` (`str`, caller-supplied, never auto-incremented), `notes` (nullable), `created_at`. Never updated. `status` is not a column — see §4.2.

### 4.2 `analysis_events` (append-only, `kind`-discriminated)

`id`, `analysis_id`, `kind`, `payload` (JSONB, carries `execution_id`/`result_id` for entity-scoped kinds), `recorded_at`. An analysis's `status` is always resolved fresh from this log (P-06).

### 4.3 `analysis_executions` (insert-only identity row)

`execution_id` (PK), `analysis_id` (validated to exist), `execution_identifier`, `dataset_reference`, `started_at`. Never updated. `status`/`completed_at` are not columns — resolved from `analysis_events`.

### 4.4 `analysis_results` (insert-only identity row)

`result_id` (PK), `execution_id` (validated to exist), `result_type`, `result_reference`, `created_at`. Never updated. `status` is not a column — resolved from `analysis_events`, fixed at `"recorded"`.

## 5. Lifecycle and Pipeline

### 5.1 States and legal transitions

```
# Analysis
created    -> {registered, archived}
registered -> {active, archived}
active     -> {deprecated, archived}
deprecated -> {archived}
archived   -> {}

# Execution
created    -> {running, archived}
running    -> {completed, failed, archived}
completed  -> {archived}
failed     -> {archived}
archived   -> {}
```

`archived` (Analysis) reachable from every non-terminal status via the same single `archive_analysis()`.

### 5.2 Creation, execution, results

```
create_analysis(analysis_name, analysis_type, version, ...)
    -> repository.insert_analysis + CREATED event         (status="created", always — no gate)

start_execution(analysis_id, execution_identifier, dataset_reference, started_at, ...)
    -> validates analysis_id exists; legal only when analysis status is "active"
    -> repository.insert_execution + EXECUTION_STARTED     (execution status="running";
                                                             both the creation and first
                                                             transition, in one call)

record_result(execution_id, result_type, result_reference, ...)
    -> validates execution_id exists
    -> legal only when execution status in {completed, failed}
    -> repository.insert_result + RESULT_RECORDED          (result status="recorded")
```

### 5.3 Monitoring-driven progression

| Operation | Legal from | Effect |
|---|---|---|
| `register_analysis` | `created` | →`registered` |
| `activate_analysis` | `registered` | →`active` |
| `deprecate_analysis` | `active` | →`deprecated` |
| `archive_analysis` | any non-terminal | →`archived`; sweeps every execution to `archived` |
| `complete_execution` | execution `running` | →`completed` |
| `fail_execution` | execution `running` | →`failed`; requires a `reason` |
| `summarize_monitoring` | (read-only) | current status, execution/result counts |

No operation in this milestone is identity-gated (ADR-0041 Context/Consequences item 6).

## 6. References (opaque, never dereferenced)

`dataset_reference` (on `AnalysisExecution`) and `result_reference` (on `AnalysisResult`) are the opaque references this milestone provides — never validated to exist, never dereferenced. §3.3's eight-value set is documentation only.

## 7. Repository Operations

**Analysis**: `create_analysis`, `get_analysis_row`, `assemble_analysis`, `list_analyses` (generic filter), `list_active_analyses`, `list_deprecated_analyses`, `list_archived_analyses`.

**Execution**: `start_execution`, `get_execution_row`, `assemble_execution`, `list_executions_by_analysis`, `list_executions_by_status`, `list_failed_executions`, `list_latest_executions`.

**Result**: `record_result`, `get_result_row`, `assemble_result`, `list_results_by_execution`, `list_results_by_analysis`.

## 8. Future Integration (not implemented this milestone)

| Future system | Integration |
|---|---|
| Correlation, Cointegration, Lead/Lag, Regime Detection, Mutual Information, PCA, Clustering engines | Each is a documented `analysis_type` illustrative value; a future engine registers itself once, records every run, and publishes results entirely through this module's own public interface |
| Market Universe, Research Registry, Research Orchestrator, Alpha Discovery, Decision Engine, Portfolio Intelligence, Strategy Evolution, Validation Engine | Each is a documented `KNOWN_REFERENCE_MODULES` value describing what `dataset_reference`/`result_reference` might point into |

None of this is implemented; the table exists so a future milestone knows exactly which seam to build against, per the instruction's own request.

## 9. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller / future statistical engine] -->|analysis_name, analysis_type, version| ANA[analyses.py\ncreate_analysis]
    ANA --> REPO[repository.py]
    CALLER -->|execution_identifier, dataset_reference| EXE[executions.py\nstart_execution]
    EXE -->|validates analysis exists| REPO
    CALLER -->|result_type, result_reference| RES[results.py\nrecord_result]
    RES -->|validates execution exists + status| REPO
    MON[monitoring.py\nregister / activate / deprecate /\narchive / complete / fail] --> REPO
    REPO --> DB[(analytics schema)]
    REPO --> EVENTS[events.py]
    EVENTS --> DB
    LIFECYCLE[lifecycle.py\nlegal transitions] -.enforced by.-> MON
```

## 10. Sequence Diagram — analysis registration, execution, result

```mermaid
sequenceDiagram
    participant C as Caller
    participant A as analyses.py
    participant E as executions.py
    participant R as results.py
    participant M as monitoring.py
    participant Repo as repository.py

    C->>A: create_analysis(name, type, version)
    A->>Repo: insert_analysis + CREATED
    Repo-->>C: Analysis (status=created)

    C->>M: register_analysis(analysis_id)
    M->>Repo: record REGISTERED (-> registered)
    C->>M: activate_analysis(analysis_id)
    M->>Repo: record ACTIVATED (-> active)

    C->>E: start_execution(analysis_id, "run-1", "dataset-ref-1")
    E->>Repo: insert_execution + EXECUTION_STARTED
    Note over E,Repo: execution created and started in one call

    C->>M: complete_execution(execution_id)
    M->>Repo: record EXECUTION_COMPLETED (-> completed)

    C->>R: record_result(execution_id, "correlation_matrix", "result-ref-1")
    R->>Repo: insert_result + RESULT_RECORDED
```

## 11. Analysis Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> created: CREATED
    created --> registered: REGISTERED
    registered --> active: ACTIVATED
    active --> deprecated: DEPRECATED
    created --> archived: ARCHIVED
    registered --> archived: ARCHIVED
    active --> archived: ARCHIVED
    deprecated --> archived: ARCHIVED
    archived --> [*]
```

## 12. Import Contract

`analytics` may import (direct): `common` only — the same strictest-leaf contract every module since `research_scheduler` already has. No module imports `analytics` back.

## 13. Testing and Verification

Unit tests cover: state-machine legality (every legal and illegal transition for Analysis and Execution, including the archival sweep), analysis creation and duplicate protection, execution start (validates analysis exists; the single creation-and-first-transition call) and completion/failure transitions, result recording (validates execution exists and has reached a terminal run-state) and its fixed single-value status, monitoring transitions, repository queries (active, deprecated, archived, by status, failed, latest, by analysis, by execution), schema/role grants, migration idempotency, event emission, and a structural no-circular-import proof.

## 14. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0041` | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New analytics register (this doc) | Legality unit tests |
| §7 Repository | — | Query unit tests |

---
*End of DOC-57.*
