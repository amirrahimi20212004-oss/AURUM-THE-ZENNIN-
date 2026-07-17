# /docs/46-hypothesis-engine.md

# Project Aurum — Hypothesis Engine Foundation (Milestone 28)

| Field | Value |
|---|---|
| Document ID | DOC-46 |
| Status | APPROVED-DRAFT (new, Milestone 28; ADR-0030) |
| Module home | `aurum_core.hypothesis_engine` (not the bare `hypotheses` — see ADR-0030 Context); owns schema `hypothesis_engine`, role `aurum_hypothesis_engine` |
| Amends | `docs/03` §2/§3/§4 (`hypothesis_engine` added, implemented); `docs/41` §11 (M28 marked built) |

---

## 1. Purpose and Honesty Statement

The Hypothesis Engine transforms validated observations into structured, testable research hypotheses. It is infrastructure, not a decision system: it generates no trading signal, executes no trade, and uses no AI, machine learning, or LLM anywhere in its own code. Its sole responsibility is creating, managing, and tracking deterministic research hypotheses.

## 2. Scope and Non-Goals

**In scope**: a deterministic hypothesis model with evidence references, a six-state lifecycle, a closed-form priority engine, and a persistent, queryable repository.

**Explicitly out of scope**: AI, ML, LLMs, randomness, optimisation, trading signals, execution logic, an actual statistical/Monte Carlo validation engine (a future, separate Validation Engine), a continuous worker. This module never dereferences or validates an evidence reference — it stores pointers only (§6).

## 3. Vocabulary

### 3.1 Research domains (open, not closed — ADR-0030 Context)

`research_domain: str`, unconstrained. Five domains are published as `KNOWN_RESEARCH_DOMAINS` for documentation only, never a validation gate: `intraday`, `systematic_macro`, `statistical_arbitrage`, `behavioural_finance`, `cross_asset_relationships`. Adding a new domain requires no code change.

### 3.2 Origins (closed)

`relationship_discovery`, `behavioural_observation`, `statistical_observation`, `manual_research`, `knowledge_graph`. No AI-generated origin exists.

### 3.3 Hypothesis statuses (closed)

`proposed`, `accepted`, `under_validation`, `confirmed`, `rejected`, `archived`.

### 3.4 Event kinds (closed)

Six named domain events (1:1 with the six statuses): `CREATED`, `ACCEPTED`, `VALIDATION_STARTED`, `CONFIRMED`, `REJECTED`, `ARCHIVED`. Four additive, disclosed bookkeeping-only kinds (ADR-0030 Decision): `REVALIDATED`, `REVALIDATION_FAILED`, `EVIDENCE_ASSOCIATED`, `PRIORITY_ASSIGNED`.

### 3.5 Evidence kinds (closed)

`relationship`, `statistical_metric`, `market_observation`, `research_note`, `knowledge_graph_entity`.

## 4. Data Model

### 4.1 `hypotheses` (insert-only)

`hypothesis_id` (PK), `title`, `description`, `research_domain`, `origin`, `related_assets` (JSONB array), `related_relationships` (JSONB array of `relationship_discovery.relationship_id` values — stored, never dereferenced), `created_at`, `notes`. Never updated.

### 4.2 `hypothesis_events` (append-only, `kind`-discriminated)

`id`, `hypothesis_id`, `kind`, `payload` (JSONB), `recorded_at`. A hypothesis's `status`/`evidence_references`/`confidence_score`/`priority_score`/`validation_count`/`failure_count`/`last_review_at` are always resolved fresh from this log — never mutable columns (P-06).

### 4.3 The assembled `Hypothesis` read model

Mirrors `relationship_discovery.Relationship`/`research_scheduler.ResearchJob`'s "row + derived fields" assembly exactly.

## 5. Lifecycle and Pipeline

### 5.1 States and legal transitions

```
proposed          -> {accepted, rejected, archived}
accepted          -> {under_validation, rejected, archived}
under_validation  -> {confirmed, rejected, archived}
confirmed         -> {archived}
rejected          -> {archived}
archived          -> {}                                  # terminal
```

`archived` is reachable from every non-terminal status via one operation, `archive_hypothesis()` — mirrors `research_scheduler.cancel()`/`relationship_discovery.retire_relationship()`.

### 5.2 Pipeline

```
Observation (caller-supplied)
    -> hypotheses.create_hypothesis          [-> proposed; always registers, no gate]
    -> evidence.associate_evidence           [EVIDENCE_ASSOCIATED, repeatable, any non-archived status]
    -> hypotheses.assign_priority            [PRIORITY_ASSIGNED, repeatable, any non-archived status]
    -> (Validation Queue Registration: satisfied structurally -- see §5.4)
    -> monitoring.{accept,start_validation,confirm,reject,archive,revalidate}_hypothesis
```

### 5.3 Module split (mirrors `relationship_discovery`)

`hypotheses.py` reaches only `proposed` (`create_hypothesis`) plus `assign_priority`. `evidence.py` owns `associate_evidence`. `monitoring.py` owns every transition from `accepted` onward, plus `revalidate_hypothesis`/`summarize_monitoring`.

### 5.4 "Validation Queue Registration"

No `queue.py` exists this milestone (unlike `research_scheduler`). A future Research Scheduler/Validation Engine discovers ready work via `repository.list_by_status("accepted")` — the queryable `status` field itself is the queue (ADR-0030 Decision).

## 6. Evidence Association (store references only, never validate)

`EvidenceReference(kind, reference_id, description)` — a plain, opaque pointer. `associate_evidence` only appends to the event log; no `reference_id` is ever dereferenced against `relationship_discovery`/`knowledge_graph`/anywhere else.

## 7. Priority Engine (HP register — new parameters, disclosed research defaults)

| ID | Weight | Default | Meaning |
|---|---|---|---|
| HP-01 | `manual_weight` | 1 | Multiplier on caller-supplied `manual_priority` |
| HP-02 | `evidence_strength_weight` | 10 | Multiplier on optional, caller-supplied `evidence_strength` (0 if not supplied) |
| HP-03 | `relationship_confidence_weight` | 10 | Multiplier on optional, caller-supplied `relationship_confidence` (0 if not supplied) |
| HP-04 | `freshness_weight` | 0.1 / day | Multiplier on days since `created_at` |
| HP-05 | `observation_count_weight` | 2 | Multiplier on `len(evidence_references)` |

```
priority_score = manual_weight * manual_priority
               + evidence_strength_weight * evidence_strength        (0 if not supplied)
               + relationship_confidence_weight * relationship_confidence  (0 if not supplied)
               + freshness_weight * research_freshness_days
               + observation_count_weight * supporting_observation_count
```

`research_freshness_days`/`supporting_observation_count` are derived internally from the hypothesis's own persisted state; `evidence_strength`/`relationship_confidence` are optional, caller-supplied `Decimal`s, never fetched from `relationship_discovery`/`knowledge_graph` (this module has no import path to either). Unlike `research_scheduler.priorities`, `priority_score` **is** a stored, event-sourced field (`PRIORITY_ASSIGNED`), not always-recomputed-fresh — the instruction's own explicit field requirement and separate pipeline stage (ADR-0030 Decision).

## 8. Repository Operations

`create` (insert + `CREATED`), `list_by_domain`, `list_by_status`, `list_by_related_asset`, `list_by_relationship`, `list_by_priority` (ordered by `priority_score` descending), and a generic `list_hypotheses(research_domain=, status=, asset=, relationship_id=)` the five named queries are built from. "Update"/"Archive," per the instruction's own repository responsibilities, are interpreted as the lifecycle-state-changing operations in `monitoring.py` plus `evidence.associate_evidence`/`hypotheses.assign_priority`, not a raw field-level edit (same interpretation ADR-0029 already gave for `relationship_discovery`).

## 9. Future Integration (not implemented this milestone)

| Future system | Integration |
|---|---|
| Relationship Discovery Engine (M27) | Supplies `related_relationships`/evidence references and `relationship_confidence` priority input as plain caller-supplied values — never imported |
| Behavioural Finance Engine | A future `origin="behavioural_observation"` producer |
| Validation Engine | Reads `list_by_status("accepted")`, drives `monitoring.start_validation`/`confirm_hypothesis`/`reject_hypothesis` |
| Monte Carlo Engine | A future evidence producer feeding `evidence.associate_evidence` with `statistical_metric` references |
| Research Scheduler (M26) | A future `ResearchJobExecutor` implementation for a hypothesis-generation research domain would call into this module's public interface |
| Decision Engine | A future, much later consumer of `confirmed` hypotheses — not named further here |

None of this is implemented; the table exists so a future milestone knows exactly which seam to build against, per the instruction's own request.

## 10. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller / future\nRelationship Discovery,\nBehavioural Finance Engine] -->|title, description,\norigin, related_*| HYP[hypotheses.py\ncreate_hypothesis]
    HYP --> REPO[repository.py]
    REPO --> DB[(hypothesis_engine schema)]
    CALLER -->|evidence references| EVID[evidence.py\nassociate_evidence]
    EVID --> REPO
    HYP -->|assign_priority| PRIO[priorities.py]
    PRIO --> REPO
    MON[monitoring.py\naccept / start_validation /\nconfirm / reject / archive /\nrevalidate] --> REPO
    REPO --> EVENTS[events.py]
    EVENTS --> DB
    LIFECYCLE[lifecycle.py\nlegal transitions] -.enforced by.-> MON
```

## 11. Sequence Diagram — creation through confirmation

```mermaid
sequenceDiagram
    participant C as Caller
    participant H as hypotheses.py
    participant E as evidence.py
    participant P as priorities.py
    participant R as repository.py
    participant M as monitoring.py

    C->>H: create_hypothesis(title, description, domain, origin, related_assets, related_relationships)
    H->>R: insert + CREATED (-> proposed)
    R-->>C: Hypothesis

    C->>E: associate_evidence(hypothesis_id, references)
    E->>R: EVIDENCE_ASSOCIATED

    C->>H: assign_priority(hypothesis_id, manual_priority, evidence_strength, relationship_confidence)
    H->>P: compute_effective_priority(factors)
    H->>R: PRIORITY_ASSIGNED

    C->>M: accept_hypothesis(hypothesis_id, accepted_by)
    M->>R: ACCEPTED (-> accepted)

    C->>M: start_validation(hypothesis_id)
    M->>R: VALIDATION_STARTED (-> under_validation)

    C->>M: confirm_hypothesis(hypothesis_id)
    M->>R: CONFIRMED (-> confirmed)
```

## 12. Hypothesis Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> proposed: CREATED
    proposed --> accepted: ACCEPTED
    accepted --> under_validation: VALIDATION_STARTED
    under_validation --> confirmed: CONFIRMED
    proposed --> rejected: REJECTED
    accepted --> rejected: REJECTED
    under_validation --> rejected: REJECTED
    proposed --> archived: ARCHIVED
    accepted --> archived: ARCHIVED
    under_validation --> archived: ARCHIVED
    confirmed --> archived: ARCHIVED
    rejected --> archived: ARCHIVED
    archived --> [*]
```

## 13. Import Contract

`hypothesis_engine` may import (direct): `common` only — the same strictest-leaf contract `research_scheduler`/`relationship_discovery` already have. No module imports `hypothesis_engine` back.

## 14. Testing and Verification

Unit tests cover: state-machine legality (every legal and illegal transition), priority-formula arithmetic (each weight independently), evidence association (append-only accumulation, illegal-when-archived), repository queries (by domain, by status, by related asset, by relationship, by priority), discovery/creation always-registers behaviour, monitoring transitions (accept/start_validation/confirm/reject/archive/revalidate, including every illegal-transition case), schema/role grants, migration idempotency, event emission, and a structural no-circular-import proof.

## 15. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0030` | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New event-kind register (this doc) | Legality unit tests |
| §7 Priority | New HP-xx register (this doc) | Arithmetic unit tests |

---
*End of DOC-46.*
