# /docs/55-portfolio-intelligence.md

# Project Aurum — Portfolio Intelligence Foundation (Milestone 37)

| Field | Value |
|---|---|
| Document ID | DOC-55 |
| Status | APPROVED-DRAFT (new, Milestone 37; ADR-0039) |
| Module home | `aurum_core.portfolio_intelligence`; owns schema `portfolio_intelligence`, role `aurum_portfolio_intelligence` |
| Amends | `docs/03` §2/§3/§4 (`portfolio_intelligence` added, implemented); `docs/41` §11 (M37 marked built) |

---

## 1. Purpose and Honesty Statement

Portfolio Intelligence is responsible for deterministic portfolio analysis and recommendation management: it owns portfolio structure, positions, and recommendation records. It is infrastructure, not an optimiser: it performs no optimisation, trading, execution, AI, or statistical calculations anywhere in its own code. Its sole responsibility is the deterministic domain model, event sourcing, repositories, lifecycle, persistence, and monitoring for portfolios and the recommendations made against them.

**Not a duplicate of `aurum_core.portfolio`** (Milestone 24) — that module owns one implicit, whole-of-platform research portfolio with real, computed analytics (correlation-aware allocation, budgeting, exposure, concentration, health, stress, performance). This module manages multiple, independently named `Portfolio` entities holding caller-supplied positions and a genuinely new concept: reviewable recommendation records. See ADR-0039 Context for the full disclosure.

## 2. Scope and Non-Goals

**In scope**: a `Portfolio` registry (name, base currency, notes) with a five-state lifecycle; a separate `PortfolioPosition` entity with event-derived two-state status; a separate `PortfolioRecommendation` entity with event-derived four/five-state status; append-only domain events; a persistent, queryable repository.

**Explicitly out of scope**: portfolio optimisation, mean-variance optimisation, Kelly Criterion, risk calculations, statistical analysis, AI, trading execution. This module never computes an allocation weight, a confidence score, or a priority ranking — every such value is caller-supplied.

## 3. Vocabulary

### 3.1 Asset symbol, recommendation type (open, no closed vocabulary)

`asset_symbol` (on `PortfolioPosition`) and `recommendation_type` (on `PortfolioRecommendation`) are both plain `str` fields — the instruction names no illustrative values for either.

### 3.2 Reference kind (open, documented reference set)

Seven known values are published for documentation only, never a validation gate: `alpha_discovery`, `strategy_evolution`, `research_registry`, `market_universe`, `behavioural_finance`, `validation_evidence_engine`, `monte_carlo_scenario_engine`. No generic reference-attachment mechanism exists this milestone — `alpha_candidate_id`/`strategy_id` on `PortfolioRecommendation` are the opaque references this vocabulary describes (ADR-0039 Context).

### 3.3 Position direction (closed)

`long`, `short`.

### 3.4 Portfolio statuses (closed)

`created`, `active`, `under_review`, `approved`, `archived`. `under_review`/`approved` are reached only as a side effect of recommendation-level events, never a directly-callable portfolio-level operation (ADR-0039 Context/Consequences item 2).

### 3.5 Position statuses (closed, no lifecycle diagram of its own)

`active`, `removed`. Derived from `PositionAdded`/`PositionRemoved` events on the parent portfolio's own event log.

### 3.6 Recommendation statuses (closed)

`generated`, `reviewed`, `accepted`, `rejected`, `archived`. `archived` is reached only via the parent portfolio's own archival, sweeping every recommendation regardless of prior status (ADR-0039 Context/Consequences item 3).

### 3.7 Event kinds

Nine kinds, all named by the instruction itself, zero additive kinds needed (ADR-0039 Context/Consequences item 1): `CREATED`, `ACTIVATED`, `POSITION_ADDED`, `POSITION_REMOVED`, `GENERATED`, `REVIEWED`, `ACCEPTED`, `REJECTED`, `ARCHIVED`.

## 4. Data Model

### 4.1 `portfolios` (insert-only)

`portfolio_id` (PK), `name`, `base_currency`, `notes` (nullable), `created_at`. Never updated. `status` is not a column — see §4.2.

### 4.2 `portfolio_events` (append-only, `kind`-discriminated)

`id`, `portfolio_id`, `kind`, `payload` (JSONB, carries `position_id`/`recommendation_id` for entity-scoped kinds), `recorded_at`. A portfolio's `status` is always resolved fresh from this log, including the cross-entity derivations in §5.1 (P-06).

### 4.3 `portfolio_positions` (insert-only identity row)

`position_id` (PK), `portfolio_id` (validated to exist), `asset_symbol`, `position_direction`, `allocation_percentage`, `created_at`. Never updated. `status` is not a column — resolved from `portfolio_events`, filtered by `position_id`.

### 4.4 `portfolio_recommendations` (insert-only identity row)

`recommendation_id` (PK), `portfolio_id` (validated to exist), `alpha_candidate_id` (nullable, opaque), `strategy_id` (nullable, opaque), `confidence`, `recommendation_type`, `priority`, `notes` (nullable), `created_at`. Never updated. `status` is not a column — resolved from `portfolio_events`.

## 5. Lifecycle and Pipeline

### 5.1 States and legal transitions

```
# Portfolio
created       -> {active, archived}
active        -> {under_review, archived}
under_review  -> {approved, archived}
approved      -> {archived}
archived      -> {}

# Position
active  -> {removed}
removed -> {}

# Recommendation
generated -> {reviewed, archived}
reviewed  -> {accepted, rejected, archived}
accepted  -> {archived}
rejected  -> {archived}
archived  -> {}
```

`archived` (Portfolio) reachable from every non-terminal status via the same single `archive_portfolio()`.

### 5.2 Creation, positions, recommendations

```
create_portfolio(name, base_currency, ...)
    -> repository.insert_portfolio + CREATED event      (status="created", always — no gate)

add_position(portfolio_id, asset_symbol, position_direction, allocation_percentage, ...)
    -> validates portfolio_id exists; legal unless portfolio is "archived"
    -> repository.insert_position + POSITION_ADDED       (position status="active")

remove_position(position_id, ...)
    -> requires position status "active"
    -> POSITION_REMOVED                                   (position status="removed")

generate_recommendation(portfolio_id, alpha_candidate_id?, strategy_id?, confidence,
                          recommendation_type, priority, ...)
    -> requires at least one of alpha_candidate_id/strategy_id
    -> legal only when portfolio status in {active, under_review, approved}
    -> repository.insert_recommendation + GENERATED       (recommendation status="generated";
                                                            portfolio active -> under_review, if applicable)
```

### 5.3 Monitoring-driven progression

| Operation | Legal from | Effect |
|---|---|---|
| `activate_portfolio` | `created` | →`active` |
| `review_recommendation` | recommendation `generated` | →`reviewed` |
| `accept_recommendation` | recommendation `reviewed` | →`accepted`; requires a non-empty `accepted_by` identity; portfolio `under_review` -> `approved`, if applicable |
| `reject_recommendation` | recommendation `reviewed` | →`rejected`; requires a `reason` |
| `archive_portfolio` | any non-terminal | →`archived`; requires a `reason`; sweeps every recommendation to `archived` |
| `summarize_monitoring` | (read-only) | current status, position/recommendation counts |

## 6. References (opaque, never dereferenced)

`alpha_candidate_id`/`strategy_id` on `PortfolioRecommendation` are the opaque references this milestone provides — never validated to exist, never dereferenced. `KNOWN_REFERENCE_KINDS` (§3.2) is documentation only; no generic attachment mechanism exists (ADR-0039 Context).

## 7. Repository Operations

**Portfolio**: `create_portfolio`, `get_portfolio_row`, `assemble_portfolio`, `list_portfolios` (generic filter), `list_by_status`, `list_active_portfolios`, `list_archived_portfolios`.

**Position**: `add_position`, `get_position_row`, `assemble_position`, `list_positions_by_portfolio`.

**Recommendation**: `generate_recommendation`, `get_recommendation_row`, `assemble_recommendation`, `list_recommendations_by_portfolio`, `list_recommendations_by_status`, `list_recommendations_by_strategy`, `list_recommendations_by_alpha_candidate`, `list_outstanding_reviews`.

## 8. Future Integration (not implemented this milestone)

| Future system | Integration |
|---|---|
| `aurum_core.portfolio` (M24) | The actual owner of optimisation and capital allocation — a future bridge could feed accepted recommendations into its real correlation-aware allocation/budgeting machinery; not implemented this milestone |
| Alpha Discovery, Strategy Evolution, Research Registry, Market Universe, Behavioural Finance, Validation & Evidence Engine, Monte Carlo & Scenario Engine | Each is a `KNOWN_REFERENCE_KINDS` value; `alpha_discovery`/`strategy_evolution` are the resolvers for `alpha_candidate_id`/`strategy_id` |
| Decision Engine (future) | A possible future consumer of accepted recommendations |

None of this is implemented; the table exists so a future milestone knows exactly which seam to build against, per the instruction's own request.

## 9. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller / future Decision Engine] -->|name, base_currency| PF[portfolios.py\ncreate_portfolio]
    PF --> REPO[repository.py]
    CALLER -->|asset_symbol, direction, allocation_pct| POS[positions.py\nadd_position / remove_position]
    POS -->|validates portfolio exists| REPO
    CALLER -->|alpha_candidate_id?, strategy_id?, confidence| REC[recommendations.py\ngenerate_recommendation]
    REC -->|validates portfolio exists + status| REPO
    MON[monitoring.py\nactivate / archive /\nreview / accept / reject] --> REPO
    REPO --> DB[(portfolio_intelligence schema)]
    REPO --> EVENTS[events.py]
    EVENTS --> DB
    LIFECYCLE[lifecycle.py\nlegal transitions] -.enforced by.-> MON
```

## 10. Sequence Diagram — portfolio creation, positions, recommendation review

```mermaid
sequenceDiagram
    participant C as Caller
    participant PF as portfolios.py
    participant POS as positions.py
    participant REC as recommendations.py
    participant M as monitoring.py
    participant R as repository.py

    C->>PF: create_portfolio(name, base_currency)
    PF->>R: insert_portfolio + CREATED
    R-->>C: Portfolio (status=created)

    C->>M: activate_portfolio(portfolio_id)
    M->>R: record ACTIVATED (-> active)

    C->>POS: add_position(portfolio_id, "XAUUSD", "long", 5.0)
    POS->>R: insert_position + POSITION_ADDED

    C->>REC: generate_recommendation(portfolio_id, alpha_candidate_id=..., confidence=0.8, ...)
    REC->>R: insert_recommendation + GENERATED
    Note over REC,R: portfolio active -> under_review (first recommendation)

    C->>M: review_recommendation(recommendation_id)
    M->>R: record REVIEWED (-> reviewed)
    C->>M: accept_recommendation(recommendation_id, accepted_by)
    M->>R: record ACCEPTED (-> accepted)
    Note over M,R: portfolio under_review -> approved (first acceptance)
```

## 11. Portfolio Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> created: CREATED
    created --> active: ACTIVATED
    active --> under_review: GENERATED (first)
    under_review --> approved: ACCEPTED (first)
    created --> archived: ARCHIVED
    active --> archived: ARCHIVED
    under_review --> archived: ARCHIVED
    approved --> archived: ARCHIVED
    archived --> [*]
```

## 12. Import Contract

`portfolio_intelligence` may import (direct): `common` only — the same strictest-leaf contract every module since `research_scheduler` already has. No module imports `portfolio_intelligence` back.

## 13. Testing and Verification

Unit tests cover: state-machine legality (every legal and illegal transition for all three entities, including the cross-entity derivations and the archival sweep), portfolio creation and duplicate protection, position addition/removal and status derivation from the shared event log, recommendation generation (including the "at least one reference" guard and the portfolio-status gate) and review/accept/reject/archive-sweep transitions, monitoring transitions, repository queries (by status, active, archived, by portfolio, by strategy, by alpha candidate, outstanding reviews), schema/role grants, migration idempotency, event emission, and a structural no-circular-import proof.

## 14. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0039` | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New portfolio_intelligence register (this doc) | Legality unit tests |
| §7 Repository | — | Query unit tests |

---
*End of DOC-55.*
