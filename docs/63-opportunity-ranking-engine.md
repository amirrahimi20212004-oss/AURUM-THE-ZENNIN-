# /docs/63-opportunity-ranking-engine.md

# Project Aurum — Opportunity Ranking Engine (Milestone 45)

| Field | Value |
|---|---|
| Document ID | DOC-63 |
| Status | APPROVED-DRAFT (new, Milestone 45; ADR-0047) |
| Module home | `aurum_core.research.opportunity_ranking`; **extends** the existing `research` schema/role (Milestone 3/44) — no new bounded context |
| Amends | `docs/03` §2/§3 (`research` extension note); `docs/41` §11 (M45 marked built) |

---

## 1. Purpose and Honesty Statement

The Opportunity Ranking Engine evaluates every active research edge (Milestone 44) and produces deterministic rankings based on research quality, statistical strength, health, and current market context. It prioritizes opportunities. It performs ranking only: it does not discover new edges, does not execute trades, does not allocate capital, and does not generate buy/sell signals. It implements no Machine Learning, no AI, no Bayesian ranking, no reinforcement learning, and no optimisation algorithms — every component score and every overall score is a deterministic, closed-form, explainable computation.

**Not a duplicate of `aurum_core.pipeline.ranking`** (Milestone 5), which is *also* self-titled "Opportunity Ranking Engine" — the most literal naming collision this arc has produced. That engine is a live, single-cycle, in-memory decision function comparing validation-accepted trade setups via a fixed lexicographic tie-break chain, explicitly forbidden from using invented weights, publishing at most one winner per coordinator cycle and persisting nothing. This module ranks persisted `Edge` entities (research claims, not trade setups) via an explicitly-required deterministic **weighted** composite score, persists every ranking as an immutable historical snapshot, and has no import path to or from `pipeline` at all. See ADR-0047 Context for the full disclosure.

**Not a duplicate of any single analysis engine or of `edge_lifecycle` itself.** An `Edge`/`EdgeHealth` (Milestone 44) tracks a standing claim's own health over its full lifetime, independent of any one moment's market context. An `Opportunity` (this milestone) is a single, immutable, point-in-time judgement of that edge's current worth, referencing exactly one edge — mirroring the `Analysis`/`Result` distinction Milestones 40-43 already established, one level further up the stack.

## 2. Scope and Non-Goals

**In scope**: registering opportunities against already-governed edges; evaluating an opportunity's deterministic, weighted component score by reading the edge's own latest health/evidence directly from `edge_lifecycle`; batch ranking every currently-evaluated opportunity into a fresh, immutable leaderboard snapshot; automatic supersession of an edge's prior opportunity by a newer one; a fully immutable ranking-history log denormalizing rank/score changes; monitoring queries over rank, score, confidence, regime, and stability.

**Explicitly out of scope**: discovering new edges, executing trades, allocating capital, generating buy/sell signals, machine learning, AI, Bayesian ranking, reinforcement learning, optimisation algorithms, portfolio optimisation, trading strategies, order execution, position sizing. This module never fetches or owns market data, never imports `aurum_core.analytics` or `aurum_core.pipeline`, and never dereferences anything beyond `edge_lifecycle`'s own already-computed, already-persisted facts.

## 3. Vocabulary

### 3.1 Opportunity status (closed — five states)

```python
OpportunityStatus = Literal[
    "pending", "evaluated", "ranked", "superseded", "archived",
]
```

`archived` is the sole terminal status, reachable from every non-terminal status via `archive_opportunity()` — the instruction's own terminal state, mirroring `retired`'s identical role in Milestone 44 (ADR-0047 Context).

### 3.2 Ranking inputs (open — documented, not validated; closed vocabularies are structurally forbidden here)

```python
KNOWN_RANKING_INPUTS: frozenset[str] = frozenset({
    "edge_health", "statistical_confidence", "relationship_stability",
    "regime_compatibility", "historical_persistence",
    "validation_frequency", "evidence_count",
})
```

Documentation only — `evaluate_opportunity` never validates `components`/`weights` keys against this set; it only validates that the two key sets match each other exactly. A closed set here would violate the instruction's own "must support future inputs without schema modification" requirement (ADR-0047 Context).

### 3.3 Event kinds (all five named directly by the instruction — no ADR invention needed)

`OpportunityCreated`, `OpportunityEvaluated`, `OpportunityRanked`, `OpportunitySuperseded`, `OpportunityArchived`.

### 3.4 Numerical parameters (plain hardcoded defaults, mirrors `EdgeLifecycleParameters`)

```python
@dataclass(frozen=True, slots=True, kw_only=True)
class OpportunityRankingParameters:
    weights: dict[str, Decimal] = field(default_factory=lambda: {
        "edge_health": Decimal("0.20"),
        "statistical_confidence": Decimal("0.20"),
        "relationship_stability": Decimal("0.15"),
        "regime_compatibility": Decimal("0.15"),
        "historical_persistence": Decimal("0.10"),
        "validation_frequency": Decimal("0.10"),
        "evidence_count": Decimal("0.10"),
    })
    evidence_count_reference: int = 5
    validation_frequency_reference: Decimal = Decimal("0.1")
    persistence_reference_days: Decimal = Decimal("90")
```

The weights must be non-negative and sum to exactly `1` — enforced, not approximated. The weight dict's own key set is never validated against `KNOWN_RANKING_INPUTS`; a caller may add or remove keys freely, provided `evaluate_opportunity`'s own `components` (default seven plus any `additional_components`) match that same key set exactly.

## 4. Data Model

### 4.1 `opportunities` (insert-only)

`opportunity_id` (PK), `edge_id` (validated to exist against `edge_lifecycle`), `regime_context` (nullable open string, denormalized from the edge at registration time), `created_at`. Never updated. `status` is not a column — resolved from `opportunity_events` via the same monotonic-status-index technique every prior milestone in this arc established.

### 4.2 `opportunity_events` (append-only, `kind`-discriminated, its own dedicated log)

`id`, `opportunity_id`, `kind`, `payload`, `recorded_at`. Exposed publicly as `OpportunityLifecycleEvent`.

### 4.3 `opportunity_scores` (insert-only, immutable, exactly one per opportunity)

`opportunity_score_id` (PK), `opportunity_id` (validated), `components` (JSONB `dict[str, Decimal]`, Decimal-as-string on the wire, converted back to `Decimal` at assembly), `weights` (JSONB, copied from the parameters actually used), `overall_score`, `created_at`. Never updated.

### 4.4 `opportunity_rankings` (insert-only, immutable, one row per opportunity per ranking pass it was included in)

`opportunity_ranking_id` (PK), `opportunity_id` (validated), `edge_id` (denormalized — "Supporting Edge"), `rank`, `overall_score` (copied from the `OpportunityScore`), `confidence` (copied from `components["statistical_confidence"]`), `ranking_version`, `evaluation_timestamp` (copied from the `OpportunityScore`'s own `created_at`), `created_at`. Never updated.

### 4.5 `opportunity_ranking_history` (insert-only, immutable, written from an opportunity's second ranking pass onward)

`opportunity_ranking_history_id` (PK), `opportunity_id`, `previous_opportunity_ranking_id`, `new_opportunity_ranking_id`, `previous_rank`, `new_rank`, `previous_overall_score`, `new_overall_score`, `new_ranking_version` (denormalized — lets "the latest pass's own history rows" be queried directly), `recorded_at`. Never updated.

## 5. Lifecycle and Pipeline

### 5.1 States and legal transitions

```
pending     -> {evaluated, archived}
evaluated   -> {ranked, superseded, archived}
ranked      -> {superseded, archived}
superseded  -> {archived}
archived    -> {}
```

`archived` reachable from every non-terminal status via the same single `archive_opportunity()`. `evaluated -> superseded` (skipping `ranked`) is legal and expected: a still-unranked opportunity is immediately superseded if a newer opportunity for the same edge is evaluated first (ADR-0047 Context).

### 5.2 Registering an opportunity

```
register_opportunity(edge_id, at, regime_context=None, opportunity_id=None) -> Opportunity
    -> validates edge exists and is not retired
    -> creates a new Opportunity (status "pending"), fires OpportunityCreated
```

### 5.3 Evaluating an opportunity

```
evaluate_opportunity(opportunity_id, at, current_regime_classification=None,
                      additional_components=None, params=OpportunityRankingParameters()) -> OpportunityScore
    -> validates opportunity exists and is status "pending"
    -> validates the referenced edge exists and is not retired
    -> requires the edge to have at least one recorded EdgeHealth (else ValueError)
    -> reads the edge's own latest EdgeHealth (health_score, confidence, stability)
    -> reads the edge's own current EdgeEvidence count and validation frequency
    -> computes: edge_health, statistical_confidence, relationship_stability
                 (all three copied directly from the latest EdgeHealth row)
                 evidence_count, validation_frequency, historical_persistence
                 (three saturating closed-form scores, this module's own formulas)
                 regime_compatibility
                 (edge_context match/mismatch/neutral against current_regime_classification)
    -> merges any additional_components (must not collide with the above six + regime_compatibility)
    -> validates the merged component key set == params.weights key set exactly
    -> computes overall_score = sum(weight[k] * component[k] for k in components)
    -> inserts OpportunityScore, fires OpportunityEvaluated (pending -> evaluated)
    -> if another opportunity for the same edge_id is currently "evaluated" or "ranked":
           that opportunity transitions to "superseded", fires OpportunitySuperseded
```

### 5.4 Ranking a batch of opportunities

```
rank_opportunities(at, ranking_version=None) -> tuple[OpportunityRanking, ...]
    -> gathers every opportunity in status "evaluated" or "ranked"
    -> sorts by (overall_score descending, opportunity_id ascending)
    -> assigns rank = 1, 2, 3, ... over the sorted set
    -> for each: inserts a fresh OpportunityRanking row for this pass,
                 fires OpportunityRanked (evaluated -> ranked, or repeatable if already ranked)
    -> for each opportunity that had at least one prior OpportunityRanking row:
           inserts an OpportunityRankingHistory row denormalizing the change
           since its own immediately-prior ranking pass
    -> returns () if there was nothing eligible to rank (no ranking_version consumed)
    -> an "evaluated"/"ranked" opportunity with no OpportunityScore row
       (reachable only via a raw event-log write, never via
       evaluate_opportunity's own path) is skipped, not a crash --
       mirrors market_universe/research_orchestrator's own
       "tolerate pre-existing out-of-band data" precedent
```

### 5.5 Monitoring-driven progression

| Operation | Legal from | Effect |
|---|---|---|
| `archive_opportunity` | any non-terminal | →`archived`; requires a `reason` |

## 6. References (validated intra-context, never dereferenced cross-module beyond `edge_lifecycle`)

`Opportunity.edge_id` is validated to exist (and to not already be `retired`) against `edge_lifecycle.repository`/`edge_lifecycle.assemble_edge` directly — both subpackages live inside the same `research` top-level module, so this is an ordinary intra-package reference, not an opaque cross-module pointer. No reference in this module reaches outside `research` itself; `current_regime_classification` is a plain caller-supplied string, never a dereferenced `analytics.regime` identifier.

## 7. Repository Operations

**Opportunity**: `register_opportunity`, `get_opportunity_row`, `assemble_opportunity`, `list_opportunities_by_status`, `list_opportunities_by_edge` (Retrieve Opportunities by Edge), `list_opportunities_by_regime` (Retrieve Opportunities by Regime), `list_opportunities_by_confidence` (Retrieve Opportunities by Confidence).

**OpportunityLifecycleEvent**: `list_opportunity_lifecycle_events`.

**OpportunityScore**: `assemble_opportunity_score`.

**OpportunityRanking**: `list_current_rankings` (Retrieve Ranked Opportunities), `list_highest_ranked_opportunities`/`list_lowest_ranked_opportunities` (Retrieve Highest/Lowest Ranked), `list_ranking_snapshots` (Retrieve Historical Rankings — every ranking-pass row for one opportunity).

**OpportunityRankingHistory**: `list_opportunity_ranking_history` (Retrieve Ranking History — the denormalized rank/score delta log for one opportunity; distinct from "Retrieve Historical Rankings" above, ADR-0047 Context).

## 8. Monitoring Queries

Highest ranked opportunities (`list_highest_ranked_opportunities(limit)`, from the latest ranking pass), lowest ranked opportunities (`list_lowest_ranked_opportunities(limit)`), largest score changes (`list_largest_score_changes(limit)`, from `OpportunityRankingHistory`, ordered by `|new_overall_score - previous_overall_score|` descending), ranking history (`list_opportunity_ranking_history(opportunity_id)`), average score (`compute_average_score()`, mean `overall_score` across the latest ranking pass), opportunity distribution (`compute_opportunity_status_distribution()`, count of opportunities per status, across all opportunities regardless of ranking pass), confidence distribution (`compute_confidence_distribution()`, min/max/mean/stdev of `confidence` across the latest ranking pass), regime distribution (`compute_regime_distribution()`, count per `regime_context` across the latest ranking pass), ranking stability (`compute_ranking_stability()`, mean absolute rank delta across the `OpportunityRankingHistory` rows produced by the single most recent ranking pass, `None` when fewer than two passes have ever run).

## 9. Scoring Algorithm

### 9.1 Directly-copied inputs (already computed and persisted by `edge_lifecycle`)

```
edge_health             = latest EdgeHealth.health_score
statistical_confidence  = latest EdgeHealth.confidence
relationship_stability  = latest EdgeHealth.stability
```

Never recomputed here — reading, not deriving, `edge_lifecycle`'s own already-governed facts (ADR-0047 Context).

### 9.2 Independently-owned saturating/compatibility formulas

```
evidence_count_score       = min(1, supporting_evidence_count / evidence_count_reference)
validation_frequency_score = min(1, validation_frequency / validation_frequency_reference)
                              (0 when validation_frequency is None)
historical_persistence     = min(1, age_in_days / persistence_reference_days)
                              (0 when age_in_days <= 0)
regime_compatibility       = 1     if edge.regime_context is None
                                      or edge.regime_context == current_regime_classification
                            = 0.5  if current_regime_classification is None (unknown, neutral)
                            = 0    otherwise (an outright mismatch)
```

`age_in_days` is computed exactly from `timedelta.days`/`.seconds`/`.microseconds` (all exact integers) — never via a float-producing `.total_seconds()` call, mirroring `edge_lifecycle.health.compute_age_in_days`'s own independently-owned formula.

### 9.3 Composite overall score

```
overall_score = sum(weight[k] * component[k] for k in components)
```

Provably bounded in `[0, 1]`, since every component is itself bounded in `[0, 1]` and the weights are non-negative and sum to exactly `1`. Every component and its own weight are persisted verbatim on `OpportunityScore`, so `overall_score` is fully reconstructable and explainable from the row alone — no hidden state.

### 9.4 Input validation (reject, never silently substitute)

1. The opportunity must exist, must be status `pending`, and its edge must exist and must not be `retired`.
2. The edge must have at least one recorded `EdgeHealth` — there is nothing to score otherwise.
3. The final `components` key set must equal `params.weights` key set exactly — no missing input, no untracked extra input.
4. `OpportunityRankingParameters`'s own weights must be non-negative and sum to exactly `1`; every reference constant must be positive.

Every failure raises `ValueError`/`OpportunityRankingError` immediately; no `OpportunityScore`/`OpportunityRanking` row is ever written for a rejected request.

## 10. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller] -->|edge_id, regime_context| REG[opportunity_ranking/opportunities.py\nregister_opportunity]
    CALLER -->|current_regime_classification| EVAL[opportunity_ranking/evaluation.py\nevaluate_opportunity]
    CALLER -->|at| RANK[opportunity_ranking/ranking_pass.py\nrank_opportunities]
    EVAL -->|get_latest_edge_health, list_edge_evidence,\ncompute_validation_frequency| ELC[research.edge_lifecycle]
    REG -->|assemble_edge| ELC
    REG --> OREPO[opportunity_ranking/repository.py]
    EVAL --> OREPO
    RANK --> OREPO
    OREPO --> DB[(research schema)]
    OREPO --> OEVENTS[opportunity_ranking/events.py]
    OEVENTS --> DB
    MON[opportunity_ranking/ranking_pass.py\narchive_opportunity] --> OREPO
```

## 11. Sequence Diagram — registration, evaluation, supersession, ranking pass

```mermaid
sequenceDiagram
    participant C as Caller
    participant Reg as opportunities.py
    participant Ev as evaluation.py
    participant ELC as edge_lifecycle
    participant Rp as ranking_pass.py
    participant Repo as repository.py

    C->>Reg: register_opportunity(edge_id)
    Reg->>ELC: assemble_edge(edge_id)
    Reg->>Repo: insert_opportunity (pending) + OpportunityCreated
    Repo-->>C: Opportunity (pending)

    C->>Ev: evaluate_opportunity(opportunity_id, current_regime_classification)
    Ev->>ELC: get_latest_edge_health, list_edge_evidence, compute_validation_frequency
    Ev->>Repo: insert_opportunity_score + OpportunityEvaluated
    Note over Ev,Repo: a prior current opportunity for the same edge -> OpportunitySuperseded
    Repo-->>C: OpportunityScore

    C->>Rp: rank_opportunities(at)
    Rp->>Repo: gather evaluated/ranked opportunities, sort, assign rank
    Rp->>Repo: insert_opportunity_ranking (+ OpportunityRankingHistory if re-ranked) + OpportunityRanked
    Repo-->>C: tuple[OpportunityRanking, ...]
```

## 12. Opportunity Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> pending: OpportunityCreated
    pending --> evaluated: OpportunityEvaluated
    evaluated --> ranked: OpportunityRanked
    ranked --> superseded: OpportunitySuperseded
    evaluated --> superseded: OpportunitySuperseded
    pending --> archived: OpportunityArchived
    evaluated --> archived: OpportunityArchived
    ranked --> archived: OpportunityArchived
    superseded --> archived: OpportunityArchived
    archived --> [*]
```

## 13. Import Contract

Unchanged: `research` (including this new `opportunity_ranking` subpackage) keeps its existing, already-broad import contract. No new import-linter contract is needed — `opportunity_ranking` imports only its own sibling `edge_lifecycle` (an ordinary intra-`research` import, outside the scope of any cross-module contract) plus `research.db`/`research.models.Base`/`common`, exactly as `edge_lifecycle` itself does.

## 14. Statistical/Design Limitations (required disclosure)

Overall scores are a deterministic function of already-governed `edge_lifecycle` facts, a handful of independently-owned saturating formulas, and one caller-supplied string (`current_regime_classification`) — they are not a probability, a p-value, a Bayesian posterior, or the output of any search/optimisation procedure. `Regime Compatibility`'s own `0.5` "unknown" case is a disclosed neutral default, not a claim that an unknown regime is genuinely half-compatible. This module performs no independent verification of `edge_lifecycle`'s own health/evidence facts, and no verification that a caller-supplied `current_regime_classification` genuinely reflects the present market. `evaluated -> superseded`'s own direct-skip transition (ADR-0047 Context) is a disclosed, deliberate divergence from a strictly linear chain.

## 15. Testing and Verification

Unit tests cover: every legal/illegal lifecycle transition (including the direct `evaluated -> superseded` skip and the universal `archive_opportunity` escape hatch); the monotonic-status-index derivation under repeated events; every scoring formula against hand-computed worked examples (saturating evidence/validation-frequency/historical-persistence scores, all three regime-compatibility branches, the weighted composite, boundary/saturation cases); component/weight key-set mismatch rejection; automatic per-edge supersession on re-evaluation; the batch ranking pass (sort order, tie-break, rank assignment, repeatable `OpportunityRanked` firing, `OpportunityRankingHistory` denormalization from the second pass onward, empty-input no-op); repository operations (duplicate protection, validated foreign keys, every named "Retrieve" query, the disclosed "Historical Rankings" vs. "Ranking History" distinction); monitoring queries (highest/lowest ranked, largest score changes, average score, opportunity/confidence/regime distributions, ranking stability); schema/role grants; migration idempotency; and a structural no-circular-import proof confirming no import path to `aurum_core.pipeline`/`aurum_core.analytics`/`aurum_core.edge`. Target: ≥260 deterministic tests.

## 16. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0047` (extends the `research` schema) | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New `opportunity_ranking` subpackage (this doc) | Legality unit tests |
| §9 Scoring | — | Numerical correctness/accuracy unit tests, worked-example smoke tests |
| §7 Repository | — | Query unit tests |

---
*End of DOC-63.*
