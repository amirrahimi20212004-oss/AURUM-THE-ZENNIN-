# /docs/45-relationship-discovery-engine.md

# Project Aurum — Relationship Discovery Engine Foundation (Milestone 27)

| Field | Value |
|---|---|
| Document ID | DOC-45 |
| Status | APPROVED-DRAFT (new, Milestone 27; ADR-0029) |
| Module home | `aurum_core.relationship_discovery`; owns schema `relationship_discovery`, role `aurum_relationship_discovery` |
| Amends | `docs/03` §2/§3/§4 (`relationship_discovery` added, implemented); `docs/41` §11 (M27 marked built) |

---

## 1. Purpose and Honesty Statement

The Relationship Discovery Engine (RDE) discovers, validates, monitors, and scores statistically significant relationships between financial instruments. It is infrastructure, not a trading system: it generates no signal, executes no trade, and uses no AI or machine learning anywhere in its own code. Its sole responsibility is discovering and maintaining statistically valid market relationships for later systems (§7) to consume.

## 2. Scope and Non-Goals

**In scope**: a deterministic discovery→validation→scoring→registration pipeline; a six-state relationship lifecycle with monitoring-driven transitions; deterministic statistical primitives (Pearson, Spearman, rolling correlation, lagged correlation, z-score, spread statistics) plus two named interfaces (Cointegration, Half-life) with zero concrete implementations; a persistent, queryable repository; append-only domain events.

**Explicitly out of scope**: AI, ML, randomness, trading signals, execution logic, market-specific assumptions, an actual Engle-Granger/ADF cointegration test or AR(1) half-life regression (both are named interfaces only — §5.5), a continuous monitoring daemon (this milestone builds the callable monitoring operations, not a loop that calls them automatically).

## 3. Vocabulary (closed)

### 3.1 Relationship types

`correlation`, `rolling_correlation`, `cointegration`, `lead_lag`, `relative_strength`, `spread`, `distance`.

### 3.2 Asset identity (deliberately open, not a closed vocabulary)

`asset_a`/`asset_b` are opaque `str` identifiers. Equities, ETFs, Indices, FX, Commodities, Futures, and Bonds are all supported today for the same reason any future asset class will be supported tomorrow: nothing in this module branches on what kind of instrument an identifier names (ADR-0029 Context).

### 3.3 Relationship statuses

`candidate`, `validated`, `active`, `weakening`, `decayed`, `retired`.

### 3.4 Event kinds

Six named domain events (1:1 with the six statuses above): `DISCOVERED`, `VALIDATED`, `ACTIVATED`, `WEAKENED`, `DECAYED`, `RETIRED`. Two additive, bookkeeping-only kinds (disclosed extension, ADR-0029 Decision): `REVALIDATED`, `VALIDATION_FAILED` — neither changes status.

## 4. Data Model

### 4.1 `relationships` (insert-only)

`relationship_id` (PK), `asset_a`, `asset_b`, `relationship_type`, `discovered_at`, `notes` (nullable, immutable from discovery time). Never updated.

### 4.2 `relationship_events` (append-only, `kind`-discriminated)

`id`, `relationship_id`, `kind`, `payload` (JSONB), `recorded_at`. A relationship's `status`/`strength_score`/`stability_score`/`confidence_score`/`validation_count`/`failure_count`/`last_validation_at` are always resolved fresh from this log — never mutable columns (P-06).

### 4.3 The assembled `Relationship` read model

Mirrors `research_scheduler.ResearchJob`/`discovery.ResearchUnit`'s "row + derived fields" assembly exactly: the immutable `relationships` row plus whatever the event log resolves to.

## 5. Lifecycle, Pipeline, and Statistics

### 5.1 States and legal transitions

```
candidate -> {validated, retired}
validated -> {active, retired}
active    -> {weakening, retired}
weakening -> {decayed, retired}
decayed   -> {retired}
retired   -> {}                     # terminal
```

Enforced by an explicit transition table and `LifecycleError`, mirroring `challenger.lifecycle`/`discovery.lifecycle`/`research_scheduler.vocabulary`. Deliberately one-directional — no `weakening`/`decayed` recovery path (ADR-0029 Decision/Consequences).

### 5.2 Discovery pipeline

```
caller-supplied series + relationship_type
    -> statistics.py (caller computes metric_value, e.g. pearson_correlation)
    -> discovery.discover_relationship(metric_value, sample_size, ...)
        -> validation.validate_relationship_candidate   [gate: RD-01, RD-02]
        -> scoring.compute_strength_score / stability / confidence
        -> repository.register (status="candidate")     [only if validation passed]
```

If validation fails, **nothing is persisted** — no junk rows for statistically insignificant pairs (ADR-0029 Decision).

### 5.3 Monitoring-driven progression

| Operation | Legal from | Effect |
|---|---|---|
| `revalidate_relationship` | any non-terminal, non-`decayed` | `candidate`→`validated` on first success; `REVALIDATED`/`VALIDATION_FAILED` bookkeeping thereafter |
| `activate_relationship` | `validated` | →`active`; requires a non-empty `activated_by` identity (mirrors `challenger.promote_challenger`/`discovery.approve_research_unit`) |
| `evaluate_stability` | `active`, `weakening` | threshold-crossing →`weakening`/→`decayed` |
| `retire_relationship` | any non-terminal | →`retired` |
| `summarize_monitoring` | (read-only) | stability, drift vs. first recorded metric, validation/failure counts, current scores |

### 5.4 Validation and scoring (relationship-type-agnostic)

| ID | Parameter | Default | Meaning |
|---|---|---|---|
| RD-01 | `min_sample_size` | 30 | Minimum observations backing `metric_value` |
| RD-02 | `min_strength_threshold` | 0.6 | Minimum `abs(metric_value)` to pass |

Both are disclosed, reasoned, unvalidated research defaults (ADR-0029 Decision) — plain dataclass fields, not routed through `aurum_core.registry` (same precedent as `research_scheduler`'s PS-xx).

```
strength_score   = min(abs(metric_value), 1)
stability_score  = 1 / (1 + stdev(metric_history))         # None if fewer than 2 points
confidence_score = sample_size / (sample_size + target_sample_size)   # default target 100
```

Callers are responsible for supplying `metric_value` already on a comparable, bounded scale (ADR-0029 Decision) — this module does not itself decide which raw statistic "is" the metric for a given relationship type.

### 5.5 Statistical primitives (`statistics.py`)

Real, `Decimal`-only implementations: `pearson_correlation`, `spearman_correlation`, `rolling_correlation`, `lagged_correlation` (supports Lead/Lag discovery), `zscore`/`zscore_series`, `spread_statistics`. **Interfaces only, zero concrete implementations**: `CointegrationTest` and `HalfLifeEstimator` `Protocol`s (ADR-0029 Context/Consequences) — a future Statistical Arbitrage Lab milestone supplies a real implementation without changing any call site.

## 6. Repository Operations

`register` (insert + `DISCOVERED`), `list_by_asset`, `list_by_relationship_type`, `list_active_relationships`, `list_weakening_relationships`, and a generic `list_relationships(asset=, relationship_type=, status=)` the four named queries are built from. "Update," per the instruction's own repository responsibilities, is interpreted as the lifecycle-state-changing operations in §5.3, not a raw field-level edit (ADR-0029 Consequences).

## 7. Future Integration (not implemented this milestone)

| Future system | Integration |
|---|---|
| Statistical Arbitrage Lab | Supplies real `CointegrationTest`/`HalfLifeEstimator` implementations; consumes `active` cointegration/spread relationships as pairs-trading candidates |
| Behavioural Finance Engine | Consumes `relative_strength`/`correlation` relationships as inputs to behavioural hypotheses |
| Hypothesis Engine | Reads `list_active_relationships()`/`summarize_monitoring()` to seed relationship-driven hypotheses in `research`/`discovery` |
| Portfolio Intelligence (M24) | A natural future consumer of `active` correlation relationships for `portfolio.correlation`'s own cross-strategy correlation view — not wired this milestone; `portfolio` does not import `relationship_discovery` and vice versa |
| Research Scheduler (M26) | Already has a `relationship_discovery` *research-domain label* (ADR-0028) — unrelated vocabulary, not a dependency on this module. A future `ResearchJobExecutor` implementation for that domain would call into this module's public interface to run a discovery/monitoring cycle as one scheduled job |

None of this is implemented; the table exists so a future milestone knows exactly which seam to build against, per the instruction's own request.

## 8. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller / future\nStatistical Arbitrage Lab] -->|series, relationship_type| STATS[statistics.py]
    STATS -->|metric_value, sample_size| DISC[discovery.py\ndiscover_relationship]
    DISC --> VALID[validation.py]
    DISC --> SCORE[scoring.py]
    DISC -->|only if validation passed| REPO[repository.py]
    REPO --> DB[(relationship_discovery schema)]
    MON[monitoring.py\nrevalidate / activate /\nevaluate_stability / retire] --> REPO
    MON --> VALID
    MON --> SCORE
    REPO --> EVENTS[events.py]
    EVENTS --> DB
    LIFECYCLE[lifecycle.py\nlegal transitions] -.enforced by.-> MON
```

## 9. Sequence Diagram — discovery + one monitoring cycle

```mermaid
sequenceDiagram
    participant C as Caller
    participant D as discovery.py
    participant V as validation.py
    participant S as scoring.py
    participant R as repository.py
    participant M as monitoring.py

    C->>D: discover_relationship(asset_a, asset_b, type, metric_value, sample_size)
    D->>V: validate_relationship_candidate(metric_value, sample_size)
    alt passes
        V-->>D: ValidationResult(passed=True)
        D->>S: compute_strength_score / compute_confidence_score
        D->>R: register (status="candidate")
        R-->>C: Relationship
    else fails
        V-->>D: ValidationResult(passed=False, reasons)
        D-->>C: DiscoveryOutcome(registered=False)
    end

    Note over C,M: later, on fresh data
    C->>M: revalidate_relationship(relationship_id, metric_value, sample_size)
    M->>V: validate_relationship_candidate(...)
    alt passes and status == "candidate"
        M->>R: record VALIDATED (-> validated)
    else passes, already validated/active/weakening
        M->>R: record REVALIDATED (bookkeeping)
    else fails
        M->>R: record VALIDATION_FAILED (bookkeeping)
    end
```

## 10. Relationship Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> candidate: DISCOVERED
    candidate --> validated: VALIDATED
    validated --> active: ACTIVATED
    active --> weakening: WEAKENED
    weakening --> decayed: DECAYED
    candidate --> retired: RETIRED
    validated --> retired: RETIRED
    active --> retired: RETIRED
    weakening --> retired: RETIRED
    decayed --> retired: RETIRED
    retired --> [*]
```

## 11. Import Contract

`relationship_discovery` may import (direct): `common` only — the same strictest-leaf contract `research_scheduler`/`feature_mining` already have. No module imports `relationship_discovery` back.

## 12. Testing and Verification

Unit tests cover: state-machine legality (every legal and illegal transition), statistical primitives (Pearson/Spearman/rolling/lagged correlation, z-score, spread statistics — including known-value fixtures and degenerate-input rejection), scoring formulas, the validation gate (sample-size and strength-threshold boundaries), discovery registration vs. structural refusal, monitoring transitions (revalidate/activate/evaluate_stability/retire, including every illegal-transition case), repository queries (by asset, by type, active, weakening), schema/role grants, migration idempotency, event emission, and a structural no-circular-import proof.

## 13. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0029` | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New RD-xx register (this doc) | Legality unit tests |
| §5.5 Statistics | — | Known-value + degenerate-input unit tests |

---
*End of DOC-45.*
