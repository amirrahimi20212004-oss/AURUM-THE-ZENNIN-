# /docs/53-alpha-discovery-engine.md

# Project Aurum — Alpha Discovery Engine Foundation (Milestone 35)

| Field | Value |
|---|---|
| Document ID | DOC-53 |
| Status | APPROVED-DRAFT (new, Milestone 35; ADR-0037) |
| Module home | `aurum_core.alpha_discovery`; owns schema `alpha_discovery`, role `aurum_alpha_discovery` |
| Amends | `docs/03` §2/§3/§4 (`alpha_discovery` added, implemented); `docs/41` §11 (M35 marked built) |

---

## 1. Purpose and Honesty Statement

The Alpha Discovery Engine manages the lifecycle of candidate alpha signals discovered from research. It is infrastructure, not a discovery algorithm: it performs no statistical discovery, machine learning, optimisation, or trading anywhere in its own code. Its sole responsibility is the deterministic domain model, event sourcing, repositories, lifecycle, persistence, and monitoring required for a future autonomous research system.

**Fulfils a promise made by three prior ADRs** — `market_universe` (ADR-0034 §8), `research_registry` (ADR-0035 §8), and `strategy_evolution` (ADR-0036) each named "Alpha Discovery" as a future consumer. **Not a duplicate of `discovery`** (Milestone 20, self-titled "Research Discovery Framework / Alpha Laboratory"), which already runs real statistics over Feature Experiments — see ADR-0037 Context for the full disclosure.

## 2. Scope and Non-Goals

**In scope**: an `AlphaCandidate` registry (name, four opaque origin pointers, signal type, notes) with a seven-state lifecycle; a separate, first-class, lifecycle-less `AlphaEvidence` entity (one-to-many, its own `EvidenceRepository`); a separate, lifecycle-less `AlphaAssessment` entity (one-to-many); append-only domain events; a persistent, queryable repository.

**Explicitly out of scope**: alpha generation algorithms, statistical calculations, machine learning, AI, trading decisions, portfolio optimisation, backtesting. This module never computes a confidence score, a signal type, or an assessment result — every such value is caller-supplied.

## 3. Vocabulary

### 3.1 Signal type and assessment result (open, no closed vocabulary)

`signal_type` (on `AlphaCandidate`) and `assessment_result` (on `AlphaAssessment`) are both plain `str` fields — the instruction names no illustrative values for either, mirroring `strategy_evolution.result`'s identical resolution.

### 3.2 Alpha candidate statuses (closed)

`discovered`, `candidate`, `under_review`, `validated`, `approved`, `rejected`, `archived`.

### 3.3 Event kinds

Nine kinds, all named by the instruction itself, zero additive kinds needed (ADR-0037 Context/Consequences item 1): `DISCOVERED`, `REVIEWED`, `SUBMITTED`, `VALIDATED`, `APPROVED`, `REJECTED`, `ARCHIVED`, `ASSESSMENT_RECORDED`, `EVIDENCE_ATTACHED`. `ASSESSMENT_RECORDED`/`EVIDENCE_ATTACHED` never change status.

### 3.4 Evidence type (open, not a closed vocabulary)

`evidence_type` is a plain `str`. Eight known values are published for documentation only, never a gate: `market_universe`, `relationship_discovery`, `hypothesis_engine`, `validation_evidence_engine`, `monte_carlo_scenario_engine`, `behavioural_finance`, `research_registry`, `strategy_evolution` — the instruction's own evidence-source list ends with "Future modules."

## 4. Data Model

### 4.1 `alpha_candidates` (insert-only)

`alpha_candidate_id` (PK), `name`, `source_strategy` (nullable, opaque), `source_hypothesis` (nullable, opaque), `source_relationship` (nullable, opaque), `experiment_id` (nullable, opaque), `signal_type`, `notes` (nullable), `created_at`. Never updated. `status`/`confidence_score`/`validated_at` are not columns — see §4.2.

### 4.2 `alpha_candidate_events` (append-only, `kind`-discriminated)

`id`, `alpha_candidate_id`, `kind`, `payload` (JSONB), `recorded_at`. A candidate's `status`/`confidence_score`/`validated_at` are always resolved fresh from this log (P-06). `validated_at` is an ADR-added field (ADR-0037 Context).

### 4.3 The assembled `AlphaCandidate` read model

The immutable `alpha_candidates` row plus `status`/`confidence_score`/`validated_at`, resolved from `alpha_candidate_events` at read time.

### 4.4 `alpha_evidence` (insert-only, no companion event log — a first-class entity, ADR-0037 Context/Consequences item 2)

`evidence_id` (PK), `alpha_candidate_id` (validated to exist), `evidence_type`, `reference` (opaque), `summary`, `created_at`. Never updated. Multiple evidence rows per candidate are expected.

### 4.5 `alpha_assessments` (insert-only, no companion event log)

`assessment_id` (PK), `alpha_candidate_id` (validated to exist), `validation_reference` (opaque), `monte_carlo_reference` (opaque), `behavioural_reference` (opaque), `assessment_result`, `confidence`, `summary`, `created_at`. Never updated. Multiple assessments per candidate are legal.

## 5. Lifecycle and Pipeline

### 5.1 States and legal transitions

```
discovered   -> {candidate, archived}
candidate    -> {under_review, archived}
under_review -> {validated, archived}
validated    -> {approved, rejected, archived}
approved     -> {archived}
rejected     -> {archived}
archived     -> {}                          # terminal
```

`archived` reachable from every non-terminal status via the same single `archive_alpha()` (ADR-0037 Context/Consequences item 5).

### 5.2 Registration, assessment, evidence

```
register_alpha_candidate(name, signal_type, ...)
    -> repository.insert_candidate + DISCOVERED event      (status="discovered", always — no gate)

record_assessment(alpha_candidate_id, assessment_result, confidence, summary, ...)
    -> legal any time before "archived" (no specific status gate, ADR-0037 Context)
    -> repository.insert_assessment + ASSESSMENT_RECORDED (bookkeeping)

attach_evidence(alpha_candidate_id, evidence_type, reference, summary, ...)
    -> legal any time before "archived"
    -> repository.insert_evidence + EVIDENCE_ATTACHED (bookkeeping)
```

`source_strategy`/`source_hypothesis`/`source_relationship`/`experiment_id`/every assessment/evidence reference are opaque, cross-module pointers, never dereferenced (ADR-0037 Context).

### 5.3 Monitoring-driven progression

| Operation | Legal from | Effect |
|---|---|---|
| `review_alpha` | `discovered` | →`candidate` |
| `submit_for_review` | `candidate` | →`under_review` |
| `validate_alpha` | `under_review` | →`validated`; sets `validated_at` |
| `approve_alpha` | `validated` | →`approved`; requires a non-empty `approved_by` identity |
| `reject_alpha` | `validated` | →`rejected`; requires a `reason` |
| `archive_alpha` | any non-terminal | →`archived`; requires a `reason` |
| `summarize_monitoring` | (read-only) | current status, evidence count, assessment count |

## 6. Evidence (a first-class entity, store references only, never evaluate)

`attach_evidence(alpha_candidate_id, evidence_type, reference, summary, at)` inserts a real `AlphaEvidence` row and additionally records a bookkeeping `EVIDENCE_ATTACHED` event on the candidate's own timeline. Legal any time before `archived`. Nothing in this module ever dereferences a `reference`.

## 7. Repository Operations

**Candidate**: `register_alpha_candidate`, `get_candidate_row`, `assemble_candidate`, `list_candidates` (generic filter), `list_by_status`, `list_by_strategy`, `list_by_hypothesis`, `list_by_relationship`, `list_recently_validated(since)`, `list_approved`, `list_rejected`, `list_archived`, `list_awaiting_review`.

**Evidence**: `attach_evidence`, `get_evidence_row`, `assemble_evidence`, `list_evidence_by_candidate`.

**Assessment**: `record_assessment`, `get_assessment_row`, `assemble_assessment`, `list_assessments_by_candidate`.

## 8. Future Integration (not implemented this milestone)

| Future system | Integration |
|---|---|
| Decision Engine (future, first named in `behavioural_finance` ADR-0033/`docs/49` §9) | The actual downstream consumer: reads `approved` alpha candidates and decides what, if anything, to act on |
| Market Universe, Relationship Discovery Engine, Hypothesis Engine, Validation & Evidence Engine, Monte Carlo & Scenario Engine, Behavioural Finance, Research Registry, Strategy Evolution | Each is a future evidence-`evidence_type` value and/or resolver for `source_strategy`/`source_hypothesis`/`source_relationship`/`experiment_id` |
| `discovery` (M20) | A possible future reconciliation between "Alpha Laboratory" feature validation and candidate signal tracking — not implemented this milestone (ADR-0037 Context) |

None of this is implemented; the table exists so a future milestone knows exactly which seam to build against, per the instruction's own request.

## 9. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller / future Decision Engine] -->|name, signal_type, ...| CAND[candidates.py\nregister_alpha_candidate]
    CAND --> REPO[repository.py]
    CALLER -->|assessment_result, confidence, summary| ASSESS[assessments.py\nrecord_assessment]
    ASSESS -->|legal any time before archived| REPO
    CALLER -->|evidence_type, reference, summary| EVID[evidence.py\nattach_evidence]
    EVID -->|inserts real AlphaEvidence row| REPO
    MON[monitoring.py\nreview / submit / validate /\napprove / reject / archive] --> REPO
    REPO --> DB[(alpha_discovery schema)]
    REPO --> EVENTS[events.py]
    EVENTS --> DB
    LIFECYCLE[lifecycle.py\nlegal transitions] -.enforced by.-> MON
```

## 10. Sequence Diagram — discovery, review, evidence, assessment, validation, approval

```mermaid
sequenceDiagram
    participant C as Caller
    participant CA as candidates.py
    participant M as monitoring.py
    participant EV as evidence.py
    participant AS as assessments.py
    participant R as repository.py

    C->>CA: register_alpha_candidate(name, signal_type, ...)
    CA->>R: insert_candidate + DISCOVERED
    R-->>C: AlphaCandidate (status=discovered)

    C->>M: review_alpha(alpha_candidate_id)
    M->>R: record REVIEWED (-> candidate)

    C->>EV: attach_evidence(alpha_candidate_id, evidence_type, reference, summary)
    EV->>R: insert_evidence + EVIDENCE_ATTACHED (bookkeeping)

    C->>AS: record_assessment(alpha_candidate_id, ...)
    AS->>R: insert_assessment + ASSESSMENT_RECORDED (bookkeeping)

    C->>M: submit_for_review(alpha_candidate_id)
    M->>R: record SUBMITTED (-> under_review)
    C->>M: validate_alpha(alpha_candidate_id)
    M->>R: record VALIDATED (-> validated)
    C->>M: approve_alpha(alpha_candidate_id, approved_by)
    M->>R: record APPROVED (-> approved)
```

## 11. Alpha Candidate Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> discovered: DISCOVERED
    discovered --> candidate: REVIEWED
    candidate --> under_review: SUBMITTED
    under_review --> validated: VALIDATED
    validated --> approved: APPROVED
    validated --> rejected: REJECTED
    discovered --> archived: ARCHIVED
    candidate --> archived: ARCHIVED
    under_review --> archived: ARCHIVED
    validated --> archived: ARCHIVED
    approved --> archived: ARCHIVED
    rejected --> archived: ARCHIVED
    archived --> [*]
```

## 12. Import Contract

`alpha_discovery` may import (direct): `common` only — the same strictest-leaf contract every module since `research_scheduler` already has. No module imports `alpha_discovery` back.

## 13. Testing and Verification

Unit tests cover: state-machine legality (every legal and illegal transition), candidate registration and duplicate protection, assessment recording (including duplicate protection and the archived-rejection guard), evidence attachment (as a real persisted entity, including rejection once archived), monitoring transitions (review/submit/validate/approve/reject/archive, including every illegal-transition case), repository queries (by status, strategy, hypothesis, relationship, recently-validated, approved, rejected, archived, awaiting review), schema/role grants, migration idempotency, event emission, and a structural no-circular-import proof.

## 14. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0037` | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New alpha_discovery register (this doc) | Legality unit tests |
| §7 Repository | — | Query unit tests |

---
*End of DOC-53.*
