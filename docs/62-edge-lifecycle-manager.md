# /docs/62-edge-lifecycle-manager.md

# Project Aurum — Edge Lifecycle Manager (Milestone 44)

| Field | Value |
|---|---|
| Document ID | DOC-62 |
| Status | APPROVED-DRAFT (new, Milestone 44; ADR-0046) |
| Module home | `aurum_core.research.edge_lifecycle`; **extends** the existing `research` schema/role (Milestone 3/15) — no new bounded context |
| Amends | `docs/03` §2/§3 (`research` extension note); `docs/41` §11 (M44 marked built) |

---

## 1. Purpose and Honesty Statement

The Edge Lifecycle Manager governs the complete lifecycle of research edges — recording, monitoring, evaluating, promoting, retiring, and preserving every statistical edge Aurum's analytical engines have discovered evidence for. It performs lifecycle management only: it does not discover new edges, does not execute trades, and does not perform portfolio optimisation. It implements no Machine Learning, no AI, no Hidden Markov Model, and no Bayesian updating — every health score and every lifecycle transition is a deterministic, closed-form computation over caller-supplied and self-owned inputs.

**Not a duplicate of `aurum_core.edge`** (Milestone 16/17, `docs/31`) — that module's `EdgeObservation` is one row per realized trade outcome (a raw observational fact table feeding probability calibration). This module's `Edge` is a lifecycle-managed research *claim* about a statistical relationship — structurally unrelated, with no import path either direction (importing `aurum_core.edge` here would create a genuine circular import, since that module already imports `research`). See ADR-0046 Context for the full disclosure.

**Not a duplicate of any single analysis engine** (Milestones 40-43). A `CorrelationResult`/`CointegrationResult`/`LeadLagResult`/`RegimeResult` is one immutable, point-in-time computation. An `Edge` is the accountable, standing claim that evidence from possibly many such analyses, of possibly several different types, is marshalled in support of — mirroring `decision_engine`'s own `Decision`/`DecisionEvidence` distinction (ADR-0040).

## 2. Scope and Non-Goals

**In scope**: registering edges; recording immutable evidence from completed analyses (correlation/cointegration/lead-lag/regime, and future types, all via an open, opaque reference); recording immutable health-evaluation snapshots via a deterministic, configurable-weight scoring formula; deterministic promotion/weakening/retirement rules; a fully immutable lifecycle-event history; monitoring queries over health, evidence, and lifetime.

**Explicitly out of scope**: discovering new edges, executing trades, portfolio optimisation, machine learning, AI, Hidden Markov Models, Bayesian updating, reinforcement learning, trading strategies, signal generation, order execution. This module never fetches or owns market data, and never dereferences the analyses its own evidence references point to — every `analysis_reference` is an opaque label only.

## 3. Vocabulary

### 3.1 Edge status (closed — seven states, strictly linear)

```python
EdgeStatus = Literal[
    "candidate", "validated", "active", "monitoring",
    "weakening", "under_review", "retired",
]
```

`retired` is the sole terminal status, reachable from every non-terminal status via `retire_edge()` — the instruction's own terminal state fills the role `archived` played in every Milestone 40-43 precedent; no separate `archived` status exists (ADR-0046 Context).

### 3.2 Analysis type (open — documented, not validated, closed vocabularies are structurally forbidden here)

```python
KNOWN_ANALYSIS_TYPES: frozenset[str] = frozenset(
    {"correlation", "cointegration", "lead_lag", "regime"}
)
```

Documentation only — `add_edge_evidence` never validates `analysis_type` against this set. A closed `Literal` would itself violate the instruction's own "must support future analysis types without modification" requirement (ADR-0046 Context).

### 3.3 Event kinds (all nine named directly by the instruction — no ADR invention needed)

`EdgeRegistered`, `EdgeValidated`, `EdgeActivated`, `EdgeMonitoringStarted`, `EdgeWeakeningDetected`, `EdgeReviewStarted`, `EdgeRetired`, `EdgeHealthUpdated`, `EdgeEvidenceAdded`.

### 3.4 Numerical parameters (plain hardcoded defaults, mirrors `RegimeParameters`)

```python
@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeLifecycleParameters:
    min_evidence_count: int = 2
    activation_threshold: Decimal = Decimal("0.6")
    weakening_threshold: Decimal = Decimal("0.4")
    weakening_persistence: int = 3
    retirement_threshold: Decimal = Decimal("0.2")
    evidence_reference_count: int = 5
    persistence_reference_days: Decimal = Decimal("90")
    confidence_weight: Decimal = Decimal("0.3")
    stability_weight: Decimal = Decimal("0.25")
    regime_consistency_weight: Decimal = Decimal("0.2")
    durability_weight: Decimal = Decimal("0.25")
```

The four weights must sum to exactly `1` — enforced, not approximated.

## 4. Data Model

### 4.1 `edges` (insert-only)

`edge_id` (PK), `edge_type` (open string), `regime_context` (nullable open string — populated only for regime-specific edges), `created_at`. Never updated. `status` is not a column — resolved from `edge_events` via the same monotonic-status-index technique `CorrelationAnalysis`/`CointegrationAnalysis`/`LeadLagAnalysis`/`RegimeAnalysis` established.

### 4.2 `edge_events` (append-only, `kind`-discriminated, its own dedicated log)

`id`, `edge_id`, `kind`, `payload`, `recorded_at`. Exposed publicly as `EdgeLifecycleEvent` — this same table satisfies "Retrieve Edge History" directly, with no separate table needed.

### 4.3 `edge_evidence` (insert-only, immutable)

`edge_evidence_id` (PK), `edge_id` (validated to exist), `analysis_type` (open string), `analysis_reference` (opaque, never dereferenced), `recorded_at`. Never updated.

### 4.4 `edge_health` (insert-only, immutable, no lifecycle diagram of its own)

`edge_health_id` (PK), `edge_id` (validated to exist), `health_score`, `confidence`, `stability`, `durability`, `regime_consistency`, `supporting_evidence_count`, `last_validation`, `version` (sequential per edge, 1-indexed), `created_at`. Never updated.

## 5. Lifecycle and Pipeline

### 5.1 States and legal transitions

```
candidate    -> {validated, retired}
validated    -> {active, retired}
active       -> {monitoring, retired}
monitoring   -> {weakening, retired}
weakening    -> {under_review, retired}
under_review -> {retired}
retired      -> {}
```

`retired` reachable from every non-terminal status via the same single `retire_edge()`.

### 5.2 Registering an edge

```
register_edge(edge_type, regime_context=None, at, edge_id=None) -> Edge
    -> validates edge_type is a non-empty string
    -> creates a new Edge (status "candidate"), fires EdgeRegistered
```

### 5.3 Recording evidence

```
add_edge_evidence(edge_id, analysis_type, analysis_reference, at) -> EdgeEvidence
    -> validates edge exists and is not retired
    -> inserts EdgeEvidence, fires EdgeEvidenceAdded
    -> if status == "candidate" and the new evidence count >= params.min_evidence_count:
           fires EdgeValidated (candidate -> validated)
```

### 5.4 Recording a health evaluation

```
record_health_evaluation(edge_id, confidence, stability, regime_consistency, at,
                          params=EdgeLifecycleParameters()) -> EdgeHealth
    -> validates edge exists and is not retired
    -> validates confidence/stability/regime_consistency each in [0, 1]
    -> computes supporting_evidence_count from the edge's own recorded evidence
    -> computes validation_success, historical_persistence, durability, health_score
    -> inserts EdgeHealth (version = prior count + 1), fires EdgeHealthUpdated
    -> lifecycle progression (at most one, based on status *before* this call):
           validated    + health_score >= activation_threshold  -> EdgeActivated
           active                                               -> EdgeMonitoringStarted (unconditional, first evaluation only)
           monitoring   + health_score <  weakening_threshold   -> EdgeWeakeningDetected
           weakening    + N consecutive trailing evaluations
                          (including this one) below
                          weakening_threshold, N >= weakening_persistence
                                                                 -> EdgeReviewStarted
           under_review + health_score <  retirement_threshold  -> EdgeRetired (automatic)
```

### 5.5 Monitoring-driven progression

| Operation | Legal from | Effect |
|---|---|---|
| `retire_edge` | any non-terminal | →`retired`; requires a `reason` |

## 6. References (opaque, never dereferenced)

`analysis_reference` (on `EdgeEvidence`) is the opaque reference this milestone provides — never validated to exist, never dereferenced, never used to fetch or recompute the underlying analysis. The caller supplies whichever `correlation_result_id`/`cointegration_result_id`/`lead_lag_result_id`/`regime_result_id` (or a future analysis type's own identifier) supports the edge.

## 7. Repository Operations

**Edge**: `register_edge`, `get_edge_row`, `assemble_edge`, `list_active_edges`, `list_candidate_edges`, `list_weakening_edges`, `list_retired_edges`, `list_edges_by_analysis_reference`, `list_edges_by_regime`, `list_edges_by_confidence`.

**EdgeLifecycleEvent**: `list_edge_lifecycle_events` (Retrieve Edge History).

**EdgeEvidence**: `add_edge_evidence`, `list_edge_evidence`.

**EdgeHealth**: `record_health_evaluation`, `list_edge_health_history`.

## 8. Monitoring Queries

Highest confidence edges (`list_highest_confidence_edges(limit)`, by latest `EdgeHealth.confidence`), weakest edges (`list_weakest_edges(limit)`, by latest `EdgeHealth.health_score` ascending), recently promoted edges (`list_recently_promoted_edges(limit)`, most recent forward-progressing lifecycle event per edge), recently retired edges (`list_recently_retired_edges(limit)`), longest surviving edges (`list_longest_surviving_edges(limit)`, by elapsed time since `created_at`), average edge lifetime (`compute_average_edge_lifetime()`, mean `retired_at - created_at` over retired edges only), health score distribution (`compute_health_score_distribution()`, min/max/mean/stdev of the latest health score across all edges with at least one evaluation), evidence counts (`compute_average_evidence_count()`, mean `supporting_evidence_count` across edges with at least one evidence entry), validation frequency (`compute_validation_frequency(edge_id)`, health evaluations per elapsed day since registration).

## 9. Health Scoring Algorithm

### 9.1 Caller-supplied inputs

`confidence`, `stability`, `regime_consistency` — each a `Decimal` in `[0, 1]`, supplied at evaluation time, never computed from evidence (mirrors `decision_engine.DecisionEvidence`'s identical, disclosed precedent — ADR-0046 Context).

### 9.2 Internally-derived inputs

```
validation_success     = min(1, supporting_evidence_count / evidence_reference_count)
historical_persistence = min(1, age_in_days / persistence_reference_days)
durability              = (validation_success + historical_persistence) / 2
```

`age_in_days` is computed exactly from `timedelta.days`/`.seconds`/`.microseconds` (all exact integers) — never via a float-producing `.total_seconds()` call.

### 9.3 Composite health score

```
health_score = confidence_weight * confidence
             + stability_weight * stability
             + regime_consistency_weight * regime_consistency
             + durability_weight * durability
```

Provably bounded in `[0, 1]`, since every summand is itself bounded in `[0, 1]` and the four weights are non-negative and sum to exactly `1`.

### 9.4 Input validation (reject, never silently substitute)

1. `confidence`/`stability`/`regime_consistency` each required in `[0, 1]`.
2. Edge must exist and must not already be `retired`.
3. `EdgeLifecycleParameters`'s own weights must sum to exactly `1`; every threshold/count must be positive.

Every failure raises `ValueError`/`EdgeLifecycleError` immediately; no `EdgeHealth`/`EdgeEvidence` row is ever written for a rejected request.

## 10. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller] -->|edge_type, regime_context| REG[edge_lifecycle/edges.py\nregister_edge]
    CALLER -->|analysis_type, analysis_reference| EVID[edge_lifecycle/evidence.py\nadd_edge_evidence]
    CALLER -->|confidence, stability, regime_consistency| HEALTH[edge_lifecycle/health.py\nrecord_health_evaluation]
    REG --> EREPO[edge_lifecycle/repository.py]
    EVID --> EREPO
    HEALTH --> EREPO
    EREPO --> DB[(research schema)]
    EREPO --> EEVENTS[edge_lifecycle/events.py]
    EEVENTS --> DB
    MON[edge_lifecycle/monitoring.py\nretire_edge] --> EREPO
```

## 11. Sequence Diagram — registration, evidence, health evaluation, promotion

```mermaid
sequenceDiagram
    participant C as Caller
    participant Reg as edges.py
    participant Ev as evidence.py
    participant H as health.py
    participant Repo as repository.py

    C->>Reg: register_edge("correlation", ...)
    Reg->>Repo: insert_edge (candidate) + EdgeRegistered
    Repo-->>C: Edge (candidate)

    C->>Ev: add_edge_evidence(edge_id, "correlation", result_id)
    Ev->>Repo: insert_edge_evidence + EdgeEvidenceAdded
    Note over Ev,Repo: evidence count reaches min_evidence_count -> EdgeValidated
    Repo-->>C: EdgeEvidence

    C->>H: record_health_evaluation(edge_id, confidence, stability, regime_consistency)
    H->>Repo: insert_edge_health (version 1) + EdgeHealthUpdated
    Note over H,Repo: health_score >= activation_threshold -> EdgeActivated
    Repo-->>C: EdgeHealth
```

## 12. Edge Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> candidate: EdgeRegistered
    candidate --> validated: EdgeValidated
    validated --> active: EdgeActivated
    active --> monitoring: EdgeMonitoringStarted
    monitoring --> weakening: EdgeWeakeningDetected
    weakening --> under_review: EdgeReviewStarted
    under_review --> retired: EdgeRetired
    candidate --> retired: EdgeRetired
    validated --> retired: EdgeRetired
    active --> retired: EdgeRetired
    monitoring --> retired: EdgeRetired
    weakening --> retired: EdgeRetired
    retired --> [*]
```

## 13. Import Contract

Unchanged: `research` (including this new `edge_lifecycle` subpackage) keeps its existing, already-broad import contract. No new import-linter contract is needed — the existing `research` contract already covers `aurum_core.research.edge_lifecycle`, and this module adds no new outbound import beyond what `research` itself already reuses (`research.db`, `research.models.Base`, `common`).

## 14. Statistical/Design Limitations (required disclosure)

Health scores are a deterministic function of caller-supplied inputs and self-owned state (evidence count, age) — they are not a probability, a p-value, or a Bayesian posterior, and no update rule here treats new evidence as revising a prior belief (no Bayesian updating, per the instruction's own explicit constraint). `Confidence`/`Stability`/`Regime Consistency` are only ever as reliable as the caller supplying them; this module performs no independent verification of those inputs against the analyses `EdgeEvidence` opaquely references. `Active → Monitoring`'s own trigger rule (ADR-0046 Context) is a disclosed, ADR-invented resolution of a gap in the instruction's own five stated Promotion Rules, not a rule the instruction stated directly.

## 15. Testing and Verification

Unit tests cover: every legal/illegal lifecycle transition (including the universal `retire_edge` escape hatch from every non-terminal status); the monotonic-status-index derivation under repeated events; health-score formula correctness against hand-computed worked examples (`validation_success`/`historical_persistence`/`durability`/`health_score`, including boundary/saturation cases); the automatic `Candidate → Validated` (evidence-count-gated), `Validated → Active` (health-gated), `Active → Monitoring` (unconditional first evaluation), `Monitoring → Weakening` (health-gated), `Weakening → Under Review` (persistence-count-gated), and `Under Review → Retired` (automatic, health-gated) promotion rules, each verified with both a triggering and a non-triggering case; rejection of invalid confidence/stability/regime_consistency inputs, non-positive parameters, and non-summing-to-one weights; repository operations (duplicate protection, validated foreign keys, every named "Retrieve" query); monitoring queries (highest-confidence/weakest/recently-promoted/recently-retired/longest-surviving edges, average lifetime, health-score distribution, average evidence count, validation frequency); schema/role grants; migration idempotency; and a structural no-circular-import proof against both `aurum_core.analytics` and `aurum_core.edge`. Target: ≥240 deterministic tests.

## 16. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0046` (extends the `research` schema) | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New `edges` register (this doc) | Legality unit tests |
| §9 Health scoring | — | Numerical correctness/accuracy unit tests, worked-example smoke tests |
| §7 Repository | — | Query unit tests |

---
*End of DOC-62.*
