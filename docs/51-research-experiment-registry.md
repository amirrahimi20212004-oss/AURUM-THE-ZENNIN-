# /docs/51-research-experiment-registry.md

# Project Aurum — Research Experiment Registry Foundation (Milestone 33)

| Field | Value |
|---|---|
| Document ID | DOC-51 |
| Status | APPROVED-DRAFT (new, Milestone 33; ADR-0035) |
| Module home | `aurum_core.research_registry`; owns schema `research_registry`, role `aurum_research_registry` |
| Amends | `docs/03` §2/§3/§4 (`research_registry` added, implemented); `docs/41` §11 (M33 marked built) |

---

## 1. Purpose and Honesty Statement

The Research Experiment Registry is the permanent institutional memory of Aurum: every research experiment performed by any module is eventually recorded here, whether it succeeds or fails. It is infrastructure, not a research engine: it performs no experiment execution, no optimisation, no AI, and no statistical calculation anywhere in its own code. Its sole responsibility is deterministic storage, lifecycle, repositories, event sourcing, and monitoring for cross-module research provenance.

## 2. Scope and Non-Goals

**In scope**: a `ResearchExperiment` registry (name, type, source module, related hypothesis/relationship/strategy, dataset/parameter references, notes) with a seven-state lifecycle; a separate `ExperimentResult` entity (outcome, confidence, validation status, summary, evidence snapshot), one-to-many per experiment, with no lifecycle of its own; append-only domain events; a persistent, queryable repository.

**Explicitly out of scope**: experiment execution, optimisation algorithms, AI, strategy generation, research, statistical calculations. This module never computes a confidence score, a validation grade, or an outcome — every such value is caller-supplied.

## 3. Vocabulary

### 3.1 Experiment type, outcome, and validation status (all open, no closed vocabulary)

`experiment_type` (on `ResearchExperiment`), `outcome`, and `validation_status` (on `ExperimentResult`) are all plain `str` fields — the instruction names no illustrative values for any of the three, so no `KNOWN_*` documentation set is published for them either (ADR-0035 Context).

### 3.2 Source module (open, documented reference set)

`source_module` is a plain `str`. Six known values are published for documentation only, never a validation gate: `relationship_discovery`, `hypothesis_engine`, `validation_evidence_engine`, `monte_carlo_scenario_engine`, `behavioural_finance`, `market_universe`.

### 3.3 Experiment statuses (closed)

`created`, `running`, `completed`, `reviewed`, `approved`, `rejected`, `archived`.

### 3.4 Event kinds

Nine kinds, all named by the instruction itself, zero additive kinds needed (ADR-0035 Context/Consequences item 1): `CREATED`, `STARTED`, `COMPLETED`, `REVIEWED`, `APPROVED`, `REJECTED`, `ARCHIVED`, `RESULT_RECORDED`, `EVIDENCE_ATTACHED`. `RESULT_RECORDED`/`EVIDENCE_ATTACHED` never change status.

### 3.5 Evidence kinds (open, not a closed vocabulary)

`kind` is a plain `str`. The same six known source values (§3.2) are published for documentation only, never a gate — the instruction's own evidence-source list ends with "Future modules."

## 4. Data Model

### 4.1 `experiments` (insert-only)

`experiment_id` (PK), `experiment_name`, `experiment_type`, `source_module`, `related_hypothesis` (nullable), `related_relationship` (nullable), `related_strategy` (nullable), `dataset_reference` (nullable), `parameter_reference` (nullable), `notes` (nullable), `created_at` (ADR-added structural field, ADR-0035 Decision). Never updated. `status`/`started_at`/`completed_at`/`evidence_references` are not columns here — see §4.3.

### 4.2 `experiment_events` (append-only, `kind`-discriminated)

`id`, `experiment_id`, `kind`, `payload` (JSONB), `recorded_at`.

### 4.3 The assembled `ResearchExperiment` read model

The immutable `experiments` row plus `status`, `started_at`, `completed_at`, `evidence_references`, all resolved from `experiment_events` at read time (P-06).

### 4.4 `experiment_results` (insert-only, no companion event log — a first for this arc, ADR-0035 Context/Consequences item 2)

`result_id` (PK), `experiment_id`, `outcome`, `confidence`, `validation_status`, `summary`, `evidence_references` (JSONB, a fixed snapshot), `created_at`. Never updated. Multiple results per experiment are legal.

## 5. Lifecycle and Pipeline

### 5.1 States and legal transitions

```
created   -> {running, archived}
running   -> {completed, archived}
completed -> {reviewed, archived}
reviewed  -> {approved, rejected, archived}
approved  -> {archived}
rejected  -> {archived}
archived  -> {}                        # terminal
```

Enforced by an explicit transition table and `LifecycleError`. `archived` reachable from every non-terminal status via the same single `archive_experiment()` — read as the happy-path diagram, not an exhaustive enumeration (ADR-0035 Context/Consequences item 4).

### 5.2 Creation

```
create_experiment(experiment_name, experiment_type, source_module, ...)
    -> repository.insert_experiment + CREATED event      (status="created", always — no gate)
```

`related_hypothesis`/`related_relationship`/`related_strategy`/`dataset_reference`/`parameter_reference` are opaque, caller-supplied strings, never dereferenced (ADR-0035 Context).

### 5.3 Monitoring-driven progression

| Operation | Legal from | Effect |
|---|---|---|
| `start_experiment` | `created` | →`running`; sets `started_at` |
| `complete_experiment` | `running` | →`completed`; sets `completed_at` |
| `record_result` (`results.py`) | `completed` only | records an `ExperimentResult` row + bookkeeping `RESULT_RECORDED` event; status unchanged |
| `attach_evidence` (`evidence.py`) | any status before `archived` | bookkeeping `EVIDENCE_ATTACHED` event; status unchanged |
| `review_experiment` | `completed` | →`reviewed` |
| `approve_experiment` | `reviewed` | →`approved`; requires a non-empty `approved_by` identity |
| `reject_experiment` | `reviewed` | →`rejected`; requires a `reason` |
| `archive_experiment` | any non-terminal | →`archived`; requires a `reason` |
| `summarize_monitoring` | (read-only) | current status, timestamps, evidence count |

## 6. Evidence (store references only, never evaluate)

`attach_evidence(experiment_id, references, at)` appends `EvidenceReference(kind, reference_id, description)` pointers to the experiment's event log. Legal any time before `archived`. `record_result` separately captures an immutable evidence-reference snapshot directly on the `ExperimentResult` row. Nothing in this module ever dereferences a `reference_id`.

## 7. Repository Operations

**Experiment**: `create_experiment`, `get_experiment_row`, `assemble_experiment`, `list_experiments` (generic filter), `list_by_status`, `list_by_module`, `list_by_hypothesis`, `list_by_relationship`, `list_recently_completed(since)`, `list_approved`, `list_rejected`, `list_archived`.

**Result**: `record_result`, `get_result_row`, `assemble_result`, `list_results_by_experiment`.

## 8. Future Integration (not implemented this milestone)

| Future system | Integration |
|---|---|
| Relationship Discovery Engine, Hypothesis Engine, Validation & Evidence Engine, Monte Carlo & Scenario Engine, Behavioural Finance, Market Universe | Each is a future `source_module`/evidence-`kind` value; each could eventually call `create_experiment`/`record_result` to log its own research runs here |
| Alpha Discovery (future) | A natural future consumer of `list_rejected`/`list_archived` to avoid re-running previously-failed research |
| `research.experiments` (M4) | Remains the system of record for the strategy-backtest pipeline specifically; a possible future migration path is not implemented this milestone |

None of this is implemented; the table exists so a future milestone knows exactly which seam to build against, per the instruction's own request.

## 9. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller / any research module] -->|name, type, source_module, ...| EXP[experiments.py\ncreate_experiment]
    EXP --> REPO[repository.py]
    MON[monitoring.py\nstart / complete / review /\napprove / reject / archive] --> REPO
    RES[results.py\nrecord_result] -->|requires status=completed| REPO
    EVID[evidence.py\nattach_evidence] --> REPO
    REPO --> DB[(research_registry schema)]
    REPO --> EVENTS[events.py]
    EVENTS --> DB
    LIFECYCLE[lifecycle.py\nlegal transitions] -.enforced by.-> MON
```

## 10. Sequence Diagram — experiment creation, completion, result, review, approval

```mermaid
sequenceDiagram
    participant C as Caller
    participant E as experiments.py
    participant M as monitoring.py
    participant RS as results.py
    participant EV as evidence.py
    participant R as repository.py

    C->>E: create_experiment(name, type, source_module, ...)
    E->>R: insert_experiment + CREATED
    R-->>C: ResearchExperiment (status=created)

    C->>M: start_experiment(experiment_id)
    M->>R: record STARTED (-> running)
    C->>M: complete_experiment(experiment_id)
    M->>R: record COMPLETED (-> completed)

    C->>RS: record_result(experiment_id, outcome, confidence, ...)
    RS->>R: get_experiment_row (must be "completed")
    RS->>R: insert_result + RESULT_RECORDED (bookkeeping)

    C->>EV: attach_evidence(experiment_id, references)
    EV->>R: record EVIDENCE_ATTACHED (bookkeeping)

    C->>M: review_experiment(experiment_id)
    M->>R: record REVIEWED (-> reviewed)
    C->>M: approve_experiment(experiment_id, approved_by)
    M->>R: record APPROVED (-> approved)
```

## 11. Experiment Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> created: CREATED
    created --> running: STARTED
    running --> completed: COMPLETED
    completed --> reviewed: REVIEWED
    reviewed --> approved: APPROVED
    reviewed --> rejected: REJECTED
    created --> archived: ARCHIVED
    running --> archived: ARCHIVED
    completed --> archived: ARCHIVED
    reviewed --> archived: ARCHIVED
    approved --> archived: ARCHIVED
    rejected --> archived: ARCHIVED
    archived --> [*]
```

## 12. Import Contract

`research_registry` may import (direct): `common` only — the same strictest-leaf contract every module since `research_scheduler` already has. No module imports `research_registry` back.

## 13. Testing and Verification

Unit tests cover: state-machine legality (every legal and illegal transition), experiment creation and duplicate protection, result recording (including the `completed`-only gate and duplicate protection), evidence attachment (including rejection once archived), monitoring transitions (start/complete/review/approve/reject/archive, including every illegal-transition case), repository queries (by status, module, hypothesis, relationship, recently-completed, approved, rejected, archived), schema/role grants, migration idempotency, event emission, and a structural no-circular-import proof.

## 14. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0035` | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New research_registry register (this doc) | Legality unit tests |
| §7 Repository | — | Query unit tests |

---
*End of DOC-51.*
