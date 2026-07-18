# /docs/52-strategy-evolution-engine.md

# Project Aurum — Strategy Evolution Engine Foundation (Milestone 34)

| Field | Value |
|---|---|
| Document ID | DOC-52 |
| Status | APPROVED-DRAFT (new, Milestone 34; ADR-0036) |
| Module home | `aurum_core.strategy_evolution`; owns schema `strategy_evolution`, role `aurum_strategy_evolution` |
| Amends | `docs/03` §2/§3/§4 (`strategy_evolution` added, implemented); `docs/41` §11 (M34 marked built) |

---

## 1. Purpose and Honesty Statement

The Strategy Evolution Engine manages the complete deterministic lifecycle of candidate research strategies: creation, revision, evaluation, review, validation, promotion, rejection, and archival. It is infrastructure, not a research engine: it discovers no strategy, optimises no parameter, generates no alpha, runs no backtest, and uses no AI anywhere in its own code. Its sole responsibility is deterministic lifecycle management, version history, evaluation records, and promotion state for candidate strategies.

**Not a duplicate of four pre-existing systems** — see ADR-0036 Context for the full disclosure: `aurum_core.strategies` (real executable strategy code), `registry.strategies` (deployment version/activation-state catalogue for that real code), `challenger` (champion/challenger promotion via real backtest execution), and `discovery` (an eight-stage research-unit promotion lifecycle fused to a registered hypothesis). None is imported by this module.

## 2. Scope and Non-Goals

**In scope**: a `Strategy` registry (name, version, lineage, source hypothesis/relationship, experiment reference, notes) with a seven-state lifecycle; a separate, lifecycle-less `StrategyRevision` entity (one-to-many, module-computed revision numbers); a separate, lifecycle-less `StrategyEvaluation` entity (one-to-many); append-only domain events; a persistent, queryable repository.

**Explicitly out of scope**: trading algorithms, parameter optimisation, machine learning, AI, backtesting, alpha generation, statistical calculations. This module never computes a confidence score, a validation grade, or a result — every such value is caller-supplied.

## 3. Vocabulary

### 3.1 Result (open, no closed vocabulary)

`result` (on `StrategyEvaluation`) is a plain `str` field — the instruction names no illustrative values, mirroring `research_registry.outcome`'s identical resolution.

### 3.2 Strategy statuses (closed)

`candidate`, `draft`, `under_review`, `validated`, `promoted`, `rejected`, `archived`.

### 3.3 Event kinds

Nine kinds, all named by the instruction itself, zero additive kinds needed (ADR-0036 Context/Consequences item 1): `CREATED`, `REVISED`, `SUBMITTED`, `VALIDATED`, `PROMOTED`, `REJECTED`, `ARCHIVED`, `EVALUATION_RECORDED`, `EVIDENCE_ATTACHED`. `REVISED` carries a conditional dual role — see §5.1. `EVALUATION_RECORDED`/`EVIDENCE_ATTACHED` never change status.

### 3.4 Evidence kinds (open, not a closed vocabulary)

`kind` is a plain `str`. Seven known values are published for documentation only, never a gate: `relationship_discovery`, `hypothesis_engine`, `validation_evidence_engine`, `monte_carlo_scenario_engine`, `behavioural_finance`, `market_universe`, `research_registry` — the instruction's own evidence-source list ends with "Future modules."

## 4. Data Model

### 4.1 `strategies` (insert-only)

`strategy_id` (PK), `name`, `version`, `parent_strategy_id` (nullable, validated to exist in this same table), `source_hypothesis` (nullable, opaque), `source_relationship` (nullable, opaque), `experiment_id` (nullable, opaque), `notes` (nullable), `created_at`. Never updated. `status`/`evidence_references` are not columns — see §4.2.

### 4.2 `strategy_events` (append-only, `kind`-discriminated)

`id`, `strategy_id`, `kind`, `payload` (JSONB), `recorded_at`.

### 4.3 The assembled `Strategy` read model

The immutable `strategies` row plus `status`/`evidence_references`, resolved from `strategy_events` at read time (P-06).

### 4.4 `strategy_revisions` (insert-only, no companion event log)

`revision_id` (PK), `strategy_id`, `revision_number` (module-computed), `reason`, `parameter_reference` (opaque), `dataset_reference` (opaque), `created_at`. Never updated. Multiple revisions per strategy are expected.

### 4.5 `strategy_evaluations` (insert-only, no companion event log)

`evaluation_id` (PK), `strategy_id`, `validation_reference` (opaque), `monte_carlo_reference` (opaque), `behavioural_reference` (opaque), `result`, `confidence`, `summary`, `created_at`. Never updated. Multiple evaluations per strategy are legal.

## 5. Lifecycle and Pipeline

### 5.1 States and legal transitions

```
candidate    -> {draft, archived}
draft        -> {under_review, archived}
under_review -> {validated, archived}
validated    -> {promoted, rejected, archived}
promoted     -> {archived}
rejected     -> {archived}
archived     -> {}                          # terminal
```

`archived` reachable from every non-terminal status via the same single `archive_strategy()` (ADR-0036 Context/Consequences item 4). **`REVISED` is dual-role**: on a strategy's first recorded revision (status still `candidate`), the event advances status to `draft`; on every subsequent revision, the identical event kind is bookkeeping-only (ADR-0036 Context) — this is why `submit_for_review` (which requires `draft`) structurally cannot be called before at least one revision exists.

### 5.2 Creation, revision, evaluation

```
create_strategy(name, version, ...)
    -> validates parent_strategy_id exists, if supplied
    -> repository.insert_strategy + CREATED event      (status="candidate", always — no gate)

create_revision(strategy_id, reason, parameter_reference, dataset_reference, ...)
    -> revision_number computed as count(existing revisions) + 1 -- never caller-supplied
    -> repository.insert_revision + REVISED event
       (advances candidate -> draft on the first call only; bookkeeping thereafter)

record_evaluation(strategy_id, validation_reference, monte_carlo_reference,
                   behavioural_reference, result, confidence, summary, ...)
    -> requires status == "under_review"
    -> repository.insert_evaluation + EVALUATION_RECORDED (bookkeeping)
```

`parent_strategy_id` is the one same-module reference validated to exist; `source_hypothesis`/`source_relationship`/`experiment_id`/`parameter_reference`/`dataset_reference`/`validation_reference`/`monte_carlo_reference`/`behavioural_reference` are all opaque, cross-module pointers, never dereferenced (ADR-0036 Context).

### 5.3 Monitoring-driven progression

| Operation | Legal from | Effect |
|---|---|---|
| `submit_for_review` | `draft` | →`under_review` |
| `validate_strategy` | `under_review` | →`validated` |
| `promote_strategy` | `validated` | →`promoted`; requires a non-empty `promoted_by` identity |
| `reject_strategy` | `validated` | →`rejected`; requires a `reason` |
| `archive_strategy` | any non-terminal | →`archived`; requires a `reason` |
| `summarize_monitoring` | (read-only) | current status, revision count, evaluation count, evidence count |

## 6. Evidence (store references only, never evaluate)

`attach_evidence(strategy_id, references, at)` appends `EvidenceReference(kind, reference_id, description)` pointers to the strategy's event log. Legal any time before `archived`. Scoped to `Strategy` only — neither `StrategyRevision` nor `StrategyEvaluation` carries an evidence field (ADR-0036 Context). Nothing in this module ever dereferences a `reference_id`.

## 7. Repository Operations

**Strategy**: `create_strategy`, `get_strategy_row`, `assemble_strategy`, `list_strategies` (generic filter), `list_by_status`, `list_by_hypothesis`, `list_by_relationship`, `list_by_experiment`, `list_promoted`, `list_rejected`, `list_archived`, `list_awaiting_review`.

**Revision**: `create_revision`, `get_revision_row`, `assemble_revision`, `list_revisions_by_strategy`, `list_latest_revisions` (the most recent revision for every strategy that has one).

**Evaluation**: `record_evaluation`, `get_evaluation_row`, `assemble_evaluation`, `list_evaluations_by_strategy`.

## 8. Future Integration (not implemented this milestone)

| Future system | Integration |
|---|---|
| Alpha Discovery (future) | The actual decision-maker: creates candidate strategies, requests revisions, records evaluations, drives the lifecycle by wiring in real backtest/optimisation machinery this module excludes |
| Relationship Discovery Engine, Hypothesis Engine, Validation & Evidence Engine, Monte Carlo & Scenario Engine, Behavioural Finance, Market Universe, Research Registry | Each is a future evidence-`kind` value; `hypothesis_engine`/`relationship_discovery`/`market_universe` are also the natural resolvers for `source_hypothesis`/`source_relationship`; `research_registry` for `experiment_id` |
| `registry.strategies` | A possible future reconciliation once a `Strategy` here is actually implemented as real code — not implemented this milestone (ADR-0036 Context) |
| `challenger` | A possible future consumer of `promoted` strategies as challenger candidates — not implemented this milestone |

None of this is implemented; the table exists so a future milestone knows exactly which seam to build against, per the instruction's own request.

## 9. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller / future Alpha Discovery] -->|name, version, parent_strategy_id?| STRAT[strategies.py\ncreate_strategy]
    STRAT --> REPO[repository.py]
    CALLER -->|reason, parameter_ref, dataset_ref| REV[revisions.py\ncreate_revision]
    REV -->|revision_number computed| REPO
    CALLER -->|validation/mc/behavioural refs, result, confidence| EVAL[evaluations.py\nrecord_evaluation]
    EVAL -->|requires status=under_review| REPO
    MON[monitoring.py\nsubmit / validate /\npromote / reject / archive] --> REPO
    EVID[evidence.py\nattach_evidence] --> REPO
    REPO --> DB[(strategy_evolution schema)]
    REPO --> EVENTS[events.py]
    EVENTS --> DB
    LIFECYCLE[lifecycle.py\nlegal transitions] -.enforced by.-> MON
    LIFECYCLE -.enforced by.-> REV
```

## 10. Sequence Diagram — creation, revision, review, evaluation, validation, promotion

```mermaid
sequenceDiagram
    participant C as Caller
    participant S as strategies.py
    participant RV as revisions.py
    participant M as monitoring.py
    participant EV as evaluations.py
    participant R as repository.py

    C->>S: create_strategy(name, version, ...)
    S->>R: insert_strategy + CREATED
    R-->>C: Strategy (status=candidate)

    C->>RV: create_revision(strategy_id, reason, ...)
    RV->>R: insert_revision (revision_number=1) + REVISED
    Note over RV,R: first revision -> status becomes "draft"

    C->>M: submit_for_review(strategy_id)
    M->>R: record SUBMITTED (-> under_review)

    C->>EV: record_evaluation(strategy_id, ...)
    EV->>R: get_strategy (must be "under_review")
    EV->>R: insert_evaluation + EVALUATION_RECORDED

    C->>M: validate_strategy(strategy_id)
    M->>R: record VALIDATED (-> validated)
    C->>M: promote_strategy(strategy_id, promoted_by)
    M->>R: record PROMOTED (-> promoted)
```

## 11. Strategy Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> candidate: CREATED
    candidate --> draft: REVISED (first)
    draft --> under_review: SUBMITTED
    under_review --> validated: VALIDATED
    validated --> promoted: PROMOTED
    validated --> rejected: REJECTED
    candidate --> archived: ARCHIVED
    draft --> archived: ARCHIVED
    under_review --> archived: ARCHIVED
    validated --> archived: ARCHIVED
    promoted --> archived: ARCHIVED
    rejected --> archived: ARCHIVED
    archived --> [*]
```

## 12. Import Contract

`strategy_evolution` may import (direct): `common` only — the same strictest-leaf contract every module since `research_scheduler` already has. No module imports `strategy_evolution` back.

## 13. Testing and Verification

Unit tests cover: state-machine legality (every legal and illegal transition, including the `REVISED` dual-role behaviour), strategy creation and duplicate/parent-existence protection, revision creation (module-computed `revision_number`, first-revision status advance, bookkeeping on repeats), evaluation recording (including the `under_review`-only gate and duplicate protection), evidence attachment (including rejection once archived), monitoring transitions (submit/validate/promote/reject/archive, including every illegal-transition case), repository queries (by status, hypothesis, relationship, experiment, latest revisions, promoted, rejected, archived, awaiting review), schema/role grants, migration idempotency, event emission, and a structural no-circular-import proof.

## 14. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0036` | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New strategy_evolution register (this doc) | Legality unit tests |
| §7 Repository | — | Query unit tests |

---
*End of DOC-52.*
