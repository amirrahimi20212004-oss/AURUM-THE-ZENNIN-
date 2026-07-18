# /docs/49-behavioural-finance-engine.md

# Project Aurum — Behavioural Finance Engine Foundation (Milestone 31)

| Field | Value |
|---|---|
| Document ID | DOC-49 |
| Status | APPROVED-DRAFT (new, Milestone 31; ADR-0033) |
| Module home | `aurum_core.behavioural_finance`; owns schema `behavioural_finance`, role `aurum_behavioural_finance` |
| Amends | `docs/03` §2/§3/§4 (`behavioural_finance` added, implemented); `docs/41` §11 (M31 marked built) |

---

## 1. Purpose and Honesty Statement

The Behavioural Finance Engine (BFE) identifies, records, and manages evidence of behavioural market phenomena that may represent persistent market inefficiencies — its purpose is to transform behavioural observations into structured research inputs for the Hypothesis Engine. It is infrastructure, not a decision system: it generates no trading signal, executes no trade, and uses no AI, machine learning, or LLM anywhere in its own code. It performs deterministic behavioural classification only — a human or a future rules-based process assigns the category and confidence; this module never infers either itself.

## 2. Scope and Non-Goals

**In scope**: a deterministic behavioural observation model, a five-state lifecycle with a mandatory review step, evidence-reference storage, and a persistent, queryable repository.

**Explicitly out of scope**: AI, ML, LLMs, randomness, trading signals, execution logic, a continuous worker. This module never evaluates or dereferences an evidence reference — it stores pointers only (§6).

## 3. Vocabulary

### 3.1 Research domains (not a stored field)

No domain field exists in this module — the same resolution `docs/46`/`docs/47`/`docs/48` already gave for their own domain requirements.

### 3.2 Behavioural categories (open, not closed — ADR-0033 Context)

`observation_type: str`, unconstrained. Twelve categories are published as `KNOWN_BEHAVIOURAL_CATEGORIES` for documentation only, never a validation gate: `herd_behaviour`, `panic_selling`, `panic_buying`, `momentum_chasing`, `mean_reversion_behaviour`, `disposition_effect`, `anchoring`, `overreaction`, `underreaction`, `loss_aversion`, `fear`, `greed`. Adding a new category requires no code change.

### 3.3 Market regime (open, not closed — ADR-0033 Context)

`market_regime: str | None`, unconstrained. `intelligence.RegimeEngine` already owns a real, closed regime vocabulary; this common-only module has no import path to it and does not hardcode a second, independently-drifting copy.

### 3.4 Observation statuses (closed)

`observed`, `reviewed`, `accepted`, `rejected`, `archived`.

### 3.5 Event kinds (closed)

Five named domain events, all of the instruction's own naming, with **no additive creation event needed** — a first in this arc (ADR-0033 Consequences item 1): `OBSERVED`, `REVIEWED`, `ACCEPTED`, `REJECTED`, `ARCHIVED`. One additive, disclosed kind: `EVIDENCE_ASSOCIATED`.

### 3.6 Evidence kinds (closed)

`statistical_observation`, `market_observation`, `relationship`, `knowledge_graph_entity`, `validation_record`, `research_note`.

## 4. Data Model

### 4.1 `observations` (insert-only)

`observation_id` (PK), `observation_type`, `description`, `related_assets` (JSONB array), `market_regime` (nullable), `related_relationships` (JSONB array, opaque), `related_hypotheses` (JSONB array, opaque), `observed_at`, `notes`. Never updated.

### 4.2 `observation_events` (append-only, `kind`-discriminated)

`id`, `observation_id`, `kind`, `payload` (JSONB), `recorded_at`. An observation's `status`/`confidence_score`/`evidence_references`/`last_review_at` are always resolved fresh from this log — never mutable columns (P-06).

### 4.3 The assembled `Observation` read model

Mirrors every other module's "row + derived fields" assembly exactly. `last_review_at` updates on every event including the first `OBSERVED` — always present after creation.

## 5. Lifecycle and Pipeline

### 5.1 States and legal transitions

```
observed -> {reviewed, archived}
reviewed -> {accepted, rejected, archived}
accepted -> {archived}
rejected -> {archived}
archived -> {}                        # terminal
```

Review is required before a verdict — `observed` cannot reach `accepted`/`rejected` directly, mirroring `validation_evidence_engine`'s own `pending`→`running`→{`passed`,`failed`} shape.

### 5.2 Pipeline

```
caller observes a behavioural phenomenon
    -> observations.register_observation      [-> observed; always registers, no gate]
    -> evidence.associate_evidence             [EVIDENCE_ASSOCIATED, repeatable, any non-archived status]
    -> monitoring.review_observation           [-> reviewed; may update confidence_score]
    -> monitoring.accept_observation / reject_observation   [-> accepted (identity-gated) / rejected]
    -> monitoring.archive_observation
```

### 5.3 Module split (mirrors every prior module)

`observations.py` reaches only `observed`. `evidence.py` owns `associate_evidence`. `monitoring.py` owns every transition from `reviewed` onward, plus `summarize_monitoring`.

## 6. Behavioural Evidence (store references only, never evaluate)

`EvidenceReference(kind, reference_id, description)` — a plain, opaque pointer, extends `hypothesis_engine.EvidenceReference`'s five kinds with a sixth, `validation_record` (pointing at `validation_evidence_engine.Validation` records). `associate_evidence` only appends to the event log; no `reference_id` is ever dereferenced.

## 7. Classification Engine

`register_observation` performs "Observation registration" and "Category assignment" as one act — `observation_type` is set once at registration, mirroring every prior module's own primary "type" field (`relationship_type`, `simulation_type`, `validation_type`). "Confidence assignment" happens at registration (optional) and may be revised at `review_observation`/`accept_observation` time (latest wins, mirrors `hypothesis_engine`'s own `confidence_score` handling). "Review workflow" is `monitoring.review_observation`/`accept_observation`/`reject_observation`. No AI, no machine learning anywhere in this module.

## 8. Repository Operations

`create` (insert + `OBSERVED`), `list_by_category`, `list_by_asset`, `list_by_status`, `list_by_market_regime`, `list_by_hypothesis`, and a generic `list_observations(...)` the five named queries are built from. "Update"/"Archive," per the instruction's own repository responsibilities, are interpreted as the lifecycle-state-changing operations in `monitoring.py` plus `evidence.associate_evidence`, not a raw field-level edit (same interpretation every prior ADR in this arc already gave).

## 9. Future Integration (not implemented this milestone)

| Future system | Integration |
|---|---|
| Relationship Discovery Engine (M27) | Supplies `related_relationships`/`relationship` evidence as plain caller-supplied values — never imported |
| Hypothesis Engine (M28) | The primary consumer: `accepted` observations become structured input to a future hypothesis-creation step; `related_hypotheses` is a plain caller-supplied value |
| Validation & Evidence Engine (M29) | Supplies `validation_record` evidence references |
| Knowledge Graph (M25) | A future sync target for observation nodes and edges |
| Research Scheduler (M26) | A future `ResearchJobExecutor` implementation for a behavioural-finance research domain would call into this module's public interface |
| Decision Engine | A future, much later consumer of accepted observations |

None of this is implemented; the table exists so a future milestone knows exactly which seam to build against, per the instruction's own request.

## 10. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller / future\nbehavioural detectors] -->|observation_type, description,\nrelated_assets, market_regime| OBS[observations.py\nregister_observation]
    OBS --> REPO[repository.py]
    REPO --> DB[(behavioural_finance schema)]
    CALLER -->|evidence references| EVID[evidence.py\nassociate_evidence]
    EVID --> REPO
    MON[monitoring.py\nreview / accept /\nreject / archive] --> REPO
    REPO --> EVENTS[events.py]
    EVENTS --> DB
    CLASS[classification.py\nKNOWN_BEHAVIOURAL_CATEGORIES,\nconfidence bounds] -.referenced by.-> OBS
    LIFECYCLE[lifecycle.py\nlegal transitions] -.enforced by.-> MON
```

## 11. Sequence Diagram — observation through acceptance

```mermaid
sequenceDiagram
    participant C as Caller
    participant O as observations.py
    participant E as evidence.py
    participant M as monitoring.py
    participant R as repository.py

    C->>O: register_observation(observation_type, description, related_assets, market_regime)
    O->>R: insert + OBSERVED (-> observed)
    R-->>C: Observation

    C->>E: associate_evidence(observation_id, references)
    E->>R: EVIDENCE_ASSOCIATED

    C->>M: review_observation(observation_id, confidence_score)
    M->>R: REVIEWED (-> reviewed)

    C->>M: accept_observation(observation_id, accepted_by)
    M->>R: ACCEPTED (-> accepted)
```

## 12. Observation Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> observed: OBSERVED
    observed --> reviewed: REVIEWED
    reviewed --> accepted: ACCEPTED
    reviewed --> rejected: REJECTED
    observed --> archived: ARCHIVED
    reviewed --> archived: ARCHIVED
    accepted --> archived: ARCHIVED
    rejected --> archived: ARCHIVED
    archived --> [*]
```

## 13. Import Contract

`behavioural_finance` may import (direct): `common` only — the same strictest-leaf contract `research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine` already have. No module imports `behavioural_finance` back.

## 14. Testing and Verification

Unit tests cover: state-machine legality (every legal and illegal transition, including the mandatory review step), evidence association (append-only accumulation, illegal-when-archived), repository queries (by category, by asset, by status, by market regime, by hypothesis), observation registration always-registers behaviour, monitoring transitions (review/accept/reject/archive, including every illegal-transition case and the identity-gate on acceptance), schema/role grants, migration idempotency, event emission, and a structural no-circular-import proof.

## 15. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0033` | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New event-kind register (this doc) | Legality unit tests |

---
*End of DOC-49.*
