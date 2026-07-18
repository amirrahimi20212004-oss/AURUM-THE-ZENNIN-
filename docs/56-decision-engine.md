# /docs/56-decision-engine.md

# Project Aurum — Decision Engine Foundation (Milestone 38)

| Field | Value |
|---|---|
| Document ID | DOC-56 |
| Status | APPROVED-DRAFT (new, Milestone 38; ADR-0040) |
| Module home | `aurum_core.decision_engine`; owns schema `decision_engine`, role `aurum_decision_engine` |
| Amends | `docs/03` §2/§3/§4 (`decision_engine` added, implemented); `docs/41` §11 (M38 marked built) |

---

## 1. Purpose and Honesty Statement

The Decision Engine transforms already-validated research into deterministic, explainable investment decisions — the final stage of Aurum's research pipeline before any future execution or order-management system. It is infrastructure, not an evaluator: it performs no trading execution, order routing, portfolio optimisation, statistical calculation, machine learning, or AI inference anywhere in its own code. Its sole responsibility is the deterministic domain model, event sourcing, repositories, lifecycle, persistence, and monitoring for decisions, the evidence attached to them, and the recommendations they produce.

**Not a duplicate of `pipeline`'s own `decisions` schema** (Milestone 1) — that schema holds per-candle, per-run bookkeeping produced synchronously by `UltronCoordinator`. **Not a duplicate of `research.promotion.recommend_promotion`** (Milestone 11) — a pure, unpersisted, four-outcome synthesis of one `ValidationReport`. **Not a duplicate of `challenger`'s binary promotion verdict** (Milestone 14) — which computes its own verdict via real backtest execution. **Not a duplicate of `portfolio_intelligence.PortfolioRecommendation`** (Milestone 37) — scoped to one portfolio's own lifecycle, not a cross-module evidence-evaluation entity. See ADR-0040 Context for the full disclosure against all four.

## 2. Scope and Non-Goals

**In scope**: a `Decision` registry (name, type, priority, caller-supplied confidence/evidence-grade) with a six-state lifecycle; a separate `DecisionEvidence` entity with a fixed, single-value event-sourced status; a separate `DecisionRecommendation` entity with event-derived status; append-only domain events; a persistent, queryable repository.

**Explicitly out of scope**: trading execution, order routing, portfolio optimisation, statistical calculations, machine learning, AI inference, market data access. This module never computes a confidence score, an evidence grade, or a suggested allocation — every such value is caller-supplied.

## 3. Vocabulary

### 3.1 Decision type, evidence type, recommendation (open, no closed vocabulary)

`decision_type` (on `Decision`), `evidence_type` (on `DecisionEvidence`), and `recommendation` (on `DecisionRecommendation`) are all plain `str` fields — the instruction names no illustrative values for any of the three.

### 3.2 Source module (open, documented reference set)

Eleven known values are published for documentation only, never a validation gate, exactly matching the instruction's own References list: `market_universe`, `relationship_discovery`, `hypothesis_engine`, `validation_evidence_engine`, `monte_carlo_scenario_engine`, `behavioural_finance`, `research_registry`, `strategy_evolution`, `alpha_discovery`, `research_orchestrator`, `portfolio_intelligence`. `source_reference` is the opaque pointer this vocabulary describes — stored, never dereferenced.

### 3.3 Decision statuses (closed)

`created`, `evaluating`, `recommended`, `approved`, `rejected`, `archived`. `recommended` is reached only as a side effect of the first `RecommendationGenerated` event while `evaluating`, never a directly-callable operation (ADR-0040 Context/Consequences item 1).

### 3.4 Evidence status (closed, single value, no lifecycle diagram of its own)

`attached` — the only reachable value, event-sourced from a single `EVIDENCE_ATTACHED` event, fixed for the entity's entire life.

### 3.5 Recommendation statuses (closed)

`generated`, `reviewed`, `accepted`, `declined`, `archived`. `archived` is reached only via the parent `Decision`'s own `DecisionArchived` event, sweeping every recommendation regardless of prior status (ADR-0040 Context/Consequences item 4).

### 3.6 Event kinds

Ten kinds, all named by the instruction itself, zero additive kinds needed (ADR-0040 Context/Consequences item 1): `CREATED`, `EVALUATION_STARTED`, `EVIDENCE_ATTACHED`, `GENERATED`, `REVIEWED`, `ACCEPTED`, `DECLINED`, `APPROVED`, `REJECTED`, `ARCHIVED`.

## 4. Data Model

### 4.1 `decisions` (insert-only)

`decision_id` (PK), `decision_name`, `decision_type`, `priority`, `overall_confidence` (`Decimal`, caller-supplied), `evidence_grade` (`str`, caller-supplied), `notes` (nullable), `created_at`. Never updated. `status` is not a column — see §4.2. Neither `overall_confidence` nor `evidence_grade` is ever recomputed from attached evidence (ADR-0040 Context/Consequences item 5).

### 4.2 `decision_events` (append-only, `kind`-discriminated)

`id`, `decision_id`, `kind`, `payload` (JSONB, carries `evidence_id`/`recommendation_id` for entity-scoped kinds), `recorded_at`. A decision's `status` is always resolved fresh from this log, including the cross-entity derivation in §5.1 (P-06).

### 4.3 `decision_evidence` (insert-only identity row)

`evidence_id` (PK), `decision_id` (validated to exist), `source_module`, `source_reference`, `evidence_type`, `weight` (`Decimal`), `created_at`. Never updated. `status` is not a column — resolved from `decision_events`, fixed at `"attached"`.

### 4.4 `decision_recommendations` (insert-only identity row)

`recommendation_id` (PK), `decision_id` (validated to exist), `portfolio_id`/`alpha_candidate_id`/`strategy_id` (each nullable, opaque, at least one required), `recommendation`, `suggested_allocation` (`Decimal`), `notes` (nullable), `created_at`. Never updated. `status` is not a column — resolved from `decision_events`.

## 5. Lifecycle and Pipeline

### 5.1 States and legal transitions

```
# Decision
created     -> {evaluating, archived}
evaluating  -> {recommended, archived}
recommended -> {approved, rejected, archived}
approved    -> {archived}
rejected    -> {archived}
archived    -> {}

# Recommendation
generated -> {reviewed, archived}
reviewed  -> {accepted, declined, archived}
accepted  -> {archived}
declined  -> {archived}
archived  -> {}
```

`archived` (Decision) reachable from every non-terminal status via the same single `archive_decision()`.

### 5.2 Creation, evidence, recommendations

```
create_decision(decision_name, decision_type, priority, overall_confidence,
                 evidence_grade, ...)
    -> repository.insert_decision + CREATED event        (status="created", always — no gate)

begin_evaluation(decision_id, ...)
    -> requires status "created"
    -> EVALUATION_STARTED                                 (status="evaluating")

attach_evidence(decision_id, source_module, source_reference, evidence_type,
                 weight, ...)
    -> validates decision_id exists; legal for any status except
       "created"/"archived"
    -> repository.insert_evidence + EVIDENCE_ATTACHED      (evidence status="attached")

generate_recommendation(decision_id, portfolio_id?, alpha_candidate_id?,
                          strategy_id?, recommendation, suggested_allocation, ...)
    -> requires at least one of portfolio_id/alpha_candidate_id/strategy_id
    -> legal only when decision status in {evaluating, recommended, approved}
    -> repository.insert_recommendation + GENERATED        (recommendation status="generated";
                                                             decision evaluating -> recommended, if applicable)
```

### 5.3 Monitoring-driven progression

| Operation | Legal from | Effect |
|---|---|---|
| `begin_evaluation` | `created` | →`evaluating` |
| `approve_decision` | decision `recommended` | →`approved`; requires a non-empty `approved_by` identity |
| `reject_decision` | decision `recommended` | →`rejected`; requires a `reason` |
| `archive_decision` | any non-terminal | →`archived`; requires a `reason`; sweeps every recommendation to `archived` |
| `review_recommendation` | recommendation `generated` | →`reviewed` |
| `accept_recommendation` | recommendation `reviewed` | →`accepted`; requires a non-empty `accepted_by` identity |
| `decline_recommendation` | recommendation `reviewed` | →`declined`; requires a `reason` |
| `summarize_monitoring` | (read-only) | current status, evidence/recommendation counts |

Decision approval/rejection and recommendation acceptance/decline are deliberately independent axes (ADR-0040 Context) — `approve_decision`/`reject_decision` require only that the decision itself is `recommended`.

## 6. References (opaque, never dereferenced)

`source_reference` (on `DecisionEvidence`) and `portfolio_id`/`alpha_candidate_id`/`strategy_id` (on `DecisionRecommendation`) are the opaque references this milestone provides — never validated to exist, never dereferenced. §3.2's eleven-value set is documentation only.

## 7. Repository Operations

**Decision**: `create_decision`, `get_decision_row`, `assemble_decision`, `list_decisions` (generic filter), `list_active_decisions`, `list_decisions_by_priority`, `list_decisions_by_status`, `list_approved_decisions`, `list_rejected_decisions`, `list_archived_decisions`.

**Evidence**: `attach_evidence`, `get_evidence_row`, `assemble_evidence`, `list_evidence_by_decision`, `list_evidence_by_source_module`.

**Recommendation**: `generate_recommendation`, `get_recommendation_row`, `assemble_recommendation`, `list_recommendations_by_decision`, `list_recommendations_awaiting_review`.

## 8. Future Integration (not implemented this milestone)

| Future system | Integration |
|---|---|
| Market Universe, Relationship Discovery, Hypothesis Engine, Validation Engine, Monte Carlo, Behavioural Finance, Research Registry, Strategy Evolution, Alpha Discovery, Research Orchestrator, Portfolio Intelligence | Each is a `source_module` documented value; a future caller assembles `DecisionEvidence` from each module's own already-public read functions |
| Future execution / order-management system | The eventual consumer of an `approved` `Decision`'s accepted recommendations — not implemented this milestone |

None of this is implemented; the table exists so a future milestone knows exactly which seam to build against, per the instruction's own request.

## 9. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller / future research aggregator] -->|decision_name, decision_type, priority| DEC[decisions.py\ncreate_decision]
    DEC --> REPO[repository.py]
    CALLER -->|source_module, source_reference, weight| EVI[evidence.py\nattach_evidence]
    EVI -->|validates decision exists| REPO
    CALLER -->|portfolio_id?, alpha_candidate_id?, strategy_id?| REC[recommendations.py\ngenerate_recommendation]
    REC -->|validates decision exists + status| REPO
    MON[monitoring.py\nbegin_evaluation / approve /\nreject / archive / review / accept / decline] --> REPO
    REPO --> DB[(decision_engine schema)]
    REPO --> EVENTS[events.py]
    EVENTS --> DB
    LIFECYCLE[lifecycle.py\nlegal transitions] -.enforced by.-> MON
```

## 10. Sequence Diagram — decision creation, evidence, recommendation approval

```mermaid
sequenceDiagram
    participant C as Caller
    participant D as decisions.py
    participant E as evidence.py
    participant R as recommendations.py
    participant M as monitoring.py
    participant Repo as repository.py

    C->>D: create_decision(name, type, priority, confidence, grade)
    D->>Repo: insert_decision + CREATED
    Repo-->>C: Decision (status=created)

    C->>M: begin_evaluation(decision_id)
    M->>Repo: record EVALUATION_STARTED (-> evaluating)

    C->>E: attach_evidence(decision_id, "alpha_discovery", ref, "signal_strength", 0.8)
    E->>Repo: insert_evidence + EVIDENCE_ATTACHED

    C->>R: generate_recommendation(decision_id, alpha_candidate_id=..., recommendation="increase", ...)
    R->>Repo: insert_recommendation + GENERATED
    Note over R,Repo: decision evaluating -> recommended (first recommendation)

    C->>M: review_recommendation(recommendation_id)
    M->>Repo: record REVIEWED (-> reviewed)
    C->>M: accept_recommendation(recommendation_id, accepted_by)
    M->>Repo: record ACCEPTED (-> accepted)

    C->>M: approve_decision(decision_id, approved_by)
    M->>Repo: record APPROVED (-> approved)
```

## 11. Decision Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> created: CREATED
    created --> evaluating: EVALUATION_STARTED
    evaluating --> recommended: GENERATED (first)
    recommended --> approved: APPROVED
    recommended --> rejected: REJECTED
    created --> archived: ARCHIVED
    evaluating --> archived: ARCHIVED
    recommended --> archived: ARCHIVED
    approved --> archived: ARCHIVED
    rejected --> archived: ARCHIVED
    archived --> [*]
```

## 12. Import Contract

`decision_engine` may import (direct): `common` only — the same strictest-leaf contract every module since `research_scheduler` already has. No module imports `decision_engine` back.

## 13. Testing and Verification

Unit tests cover: state-machine legality (every legal and illegal transition for Decision and Recommendation, including the cross-entity derivation and the archival sweep), decision creation and duplicate protection, evidence attachment (status gate, "at least one status" isn't applicable but decision-status gate is) and its fixed single-value status, recommendation generation (including the "at least one reference" guard and the decision-status gate) and review/accept/decline/archive-sweep transitions, monitoring transitions, repository queries (active, by priority, by status, approved, rejected, archived, by decision, by source module, awaiting review), schema/role grants, migration idempotency, event emission, and a structural no-circular-import proof.

## 14. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0040` | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New decision_engine register (this doc) | Legality unit tests |
| §7 Repository | — | Query unit tests |

---
*End of DOC-56.*
