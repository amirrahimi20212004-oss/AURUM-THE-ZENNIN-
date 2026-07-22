# /docs/66-capital-allocation-engine.md

# Project Aurum — Capital Allocation Engine (Milestone 48)

| Field | Value |
|---|---|
| Document ID | DOC-66 |
| Status | APPROVED-DRAFT (new, Milestone 48; ADR-0050) |
| Module home | `aurum_core.portfolio.capital_allocation`; **extends** the existing `portfolio` schema/role (Milestone 24) — no new bounded context |
| Amends | `docs/03` §2/§3 (`portfolio` extension note); `docs/41` §11 (M48 marked built) |

---

## 1. Purpose and Honesty Statement

The Capital Allocation Engine converts validated research opportunities into deterministic portfolio allocation recommendations: how much of the portfolio's own capital should be recommended for each currently-ranked opportunity, given research quality, opportunity strength, diversification, and portfolio constraints. It allocates capital. It never executes a trade, places an order, calls a broker API, or optimises via anything other than closed-form arithmetic — no machine learning, no genetic algorithms, no reinforcement learning, no nonlinear or stochastic optimisation.

**Not a duplicate of, or a replacement for, `portfolio.allocation` (Milestone 24).** That module computes inverse-volatility-weighted capital *budgets* across currently-registered, currently-championed **strategies** — live, schema-less, triggered only by `portfolio.triggers.fire_trigger`. This module produces immutable, persisted, versioned recommendations across ranked research **opportunities**, with its own five-state lifecycle. No import path either direction; see ADR-0050 Context for the full disclosure of this milestone's own most literal naming-proximity collision.

**Not a duplicate of `research.opportunity_ranking`.** That module ranks opportunities by research quality; this module converts an already-ranked opportunity into a recommended capital weight. Ranking answers "how good is this opportunity"; allocation answers "how much capital should it receive."

## 2. Scope and Non-Goals

**In scope**: generating deterministic, versioned allocation recommendations across currently-ranked opportunities; a five-state immutable lifecycle with global-singleton supersession; deterministic constraint evaluation and enforcement (max/min position size, exposure by asset/sector/strategy, cash reserve) plus deterministic, report-only concentration monitoring; an immutable per-opportunity allocation-history delta log; comprehensive monitoring queries.

**Explicitly out of scope**: trade execution, order routing, broker APIs, machine learning, portfolio optimisation algorithms, reinforcement learning, analytics, signal generation. This module never imports `aurum_core.analytics`, `aurum_core.pipeline`, or `aurum_core.ai_gateway`, and never calls a mutator on `research.opportunity_ranking`/`research.edge_lifecycle`/`research.explainability` — it only ever reads their already-persisted facts.

## 3. Vocabulary

### 3.1 Allocation status (closed — five states)

```python
AllocationStatus = Literal["draft", "calculated", "published", "superseded", "archived"]
```

`archived` is the sole terminal status, reachable from every non-terminal status via `archive_allocation_set()`.

### 3.2 Event kinds (five named directly by the instruction; one ADR-added audit event)

`AllocationSetRegistered` (ADR-added, `draft`), `AllocationCalculated`, `AllocationPublished`, `AllocationSuperseded`, `AllocationArchived`, `AllocationConstraintApplied`.

### 3.3 Known allocation inputs (open — documented, not validated against)

```python
KNOWN_ALLOCATION_INPUTS: frozenset[str] = frozenset({
    "opportunity_rank_score", "opportunity_confidence", "edge_health",
    "statistical_stability", "regime_compatibility", "diversification_score",
    "exposure_headroom_score",
})
```

Open by design — "must support future allocation factors without schema modification" (§5.4).

### 3.4 Known constraint types (open — documented, not validated against)

```python
KNOWN_ALLOCATION_CONSTRAINT_TYPES: frozenset[str] = frozenset({
    "max_allocation", "min_allocation", "max_exposure_by_asset",
    "max_exposure_by_sector", "max_exposure_by_strategy", "cash_reserve",
    "portfolio_concentration_limit",
})
```

## 4. Data Model

### 4.1 `allocation_sets` (insert-only)

`allocation_set_id` (PK), `version` (sequential, global — one portfolio), `parameters_version`, `cash_reserve_weight` (final, post-constraint), `total_opportunities_considered`, `total_opportunities_allocated`, `created_at`. `status` resolved from `allocation_events`.

### 4.2 `allocation_events` (append-only, `kind`-discriminated, its own dedicated log)

`id`, `allocation_set_id`, `kind`, `payload`, `recorded_at`.

### 4.3 `allocations` (insert-only, immutable, one per pooled opportunity per set)

`allocation_id` (PK), `allocation_set_id`, `opportunity_id`, `edge_id`, `rank`, `allocation_score`, `recommended_weight` (pre-constraint), `normalized_weight` (final — `0` if `min_allocation`-excluded), `components` (JSONB `dict[str, str]`, Decimal-as-string), `supporting_explanation_id` (nullable, opaque pointer into `research.explainability`), `created_at`.

### 4.4 `allocation_constraints` (insert-only, immutable, one per check performed)

`allocation_constraint_id` (PK), `allocation_set_id`, `constraint_type` (open string), `target_reference` (opportunity id, bucket label, or `"portfolio"`), `limit_value`, `observed_value`, `breached`, `action_taken` (`"none"`/`"capped"`/`"excluded"`/`"scaled_down"`/`"raised"`/`"reported_only"`), `created_at`.

### 4.5 `allocation_history` (insert-only, immutable, one per opportunity per repeat appearance)

`allocation_history_id` (PK), `opportunity_id`, `previous_allocation_id`, `new_allocation_id`, `previous_weight`, `new_weight`, `previous_rank`, `new_rank`, `new_allocation_set_version`, `recorded_at`. Mirrors `OpportunityRankingHistory`'s identical shape.

### 4.6 `allocation_snapshots` (insert-only, immutable, exactly one per set)

`allocation_snapshot_id` (PK), `allocation_set_id` (unique), `total_allocated_weight`, `cash_reserve_weight`, `concentration_index`, `exposure_by_asset`/`exposure_by_sector`/`exposure_by_strategy` (JSONB, Decimal-as-string), `opportunity_count`, `created_at`.

## 5. Lifecycle and Generation

### 5.1 States and legal transitions

```
draft      -> {calculated, archived}
calculated -> {published, superseded, archived}
published  -> {superseded, archived}
superseded -> {archived}
archived   -> {}
```

`calculated -> superseded` is legal and expected — a still-unpublished set is immediately superseded if a newer registration arrives first (ADR-0050 Context).

### 5.2 Registering and calculating an allocation set

```
register_allocation_set(at, classifications=None, existing_positions=(),
                         parameters=None, cash_reserve_weight=None,
                         allocation_set_id=None, opportunity_ids=None)
    -> AllocationCycleResult
    -> raises NoEligibleOpportunitiesError if the pool is empty
    -> gathers the allocation pool (scoped to opportunity_ids, or every
       currently-ranked opportunity platform-wide if omitted)
    -> computes diversification/exposure-headroom scores over the pool
    -> computes each opportunity's allocation_score (seven-component
       weighted composite)
    -> computes recommended_weight (proportional-to-score split of the
       investable pool, 1 - effective_cash_reserve_weight)
    -> applies constraints (§6), producing final normalized_weight per
       opportunity and the final cash_reserve_weight
    -> creates a new AllocationSet (status "calculated" by the time the
       call returns), fires AllocationSetRegistered then
       AllocationCalculated
    -> writes one Allocation row per pooled opportunity (including
       weight-0 excluded ones), one AllocationConstraint row per check,
       one AllocationHistory row per opportunity repeated from the
       immediately-prior set, and exactly one AllocationSnapshot
    -> supersedes whichever other AllocationSet is currently
       non-terminal, platform-wide (global singleton, ADR-0050 Context)
```

### 5.3 Publishing and archiving

```
publish_allocation_set(allocation_set_id, at) -> AllocationSet
    -> validates the set exists and is status "calculated"
    -> fires AllocationPublished (calculated -> published)

archive_allocation_set(allocation_set_id, at, reason) -> AllocationSet
    -> legal from any non-terminal status
    -> fires AllocationArchived (-> archived), requires a reason
```

## 6. Constraints (`docs/66` §6, ADR-0050)

| Constraint | Enforced? | Action on breach |
|---|---|---|
| `max_allocation` | Yes | `capped` to the ceiling |
| `min_allocation` | Yes | `excluded` (weight set to `0`) |
| `max_exposure_by_asset`/`sector`/`strategy` | Yes | bucket members `scaled_down` proportionally so the bucket total equals the ceiling exactly |
| `cash_reserve` | Yes | effective cash reserve `raised` to the configured minimum |
| `portfolio_concentration_limit` | **No — report only** | `reported_only`; reuses `portfolio.concentration.compute_concentration` directly |

Freed capital from capping/exclusion/scaling is swept into the cash reserve, never redistributed among remaining opportunities (ADR-0050 Context) — this is what guarantees weights normalize to exactly `100%`: `final_cash_reserve_weight = 1 - Σ(final opportunity weights)`.

## 7. Repository Operations

**AllocationSet**: `register_allocation_set` (Register Allocation Set), `assemble_allocation_set` (Retrieve Allocation Set), `get_latest_allocation_set` (Retrieve Latest Allocation), `list_all_allocation_sets`, `list_allocation_sets_by_status` incl. `list_published_allocation_sets`/`list_archived_allocation_sets` (Retrieve Published/Archived Allocations), `get_allocation_set_by_version`, `get_current_allocation_set`.

**Allocation**: `list_allocations_for_set`, `list_allocations_by_opportunity` (Retrieve Allocations by Opportunity), `list_allocations_by_edge` (Retrieve Allocations by Edge), `get_latest_allocation_for_opportunity`.

**AllocationConstraint**: `list_constraints_for_allocation_set`, `list_breached_constraints_for_allocation_set`.

**AllocationHistory**: `list_allocation_history_for_opportunity` (Retrieve Allocation History).

**AllocationSnapshot**: `list_allocation_snapshots` (Retrieve Allocation Snapshots), `get_allocation_snapshot_for_set`.

## 8. Monitoring Queries

Allocation count (`compute_allocation_count()`), average allocation (`compute_average_allocation_weight`), largest/smallest allocation (`get_largest_allocation`/`get_smallest_allocation`), allocation concentration (`get_allocation_concentration`), cash allocation (`get_cash_allocation`), exposure distribution (`get_exposure_distribution`), constraint violations (`list_constraint_violations`), allocation history (`compute_allocation_history_depth`, `list_most_reallocated_opportunities`). Every per-set query accepts an optional `allocation_set_id`, defaulting to the latest set when omitted.

## 9. Scoring (`docs/66` §5.2/§9, ADR-0050)

### 9.1 The seven-component weighted composite

```
allocation_score = Σ weight_i * component_i, for each configured component

opportunity_rank_score      = 1 / OpportunityRanking.rank
opportunity_confidence      = OpportunityRanking.confidence
edge_health                 = EdgeHealth.health_score
statistical_stability       = EdgeHealth.stability
regime_compatibility        = OpportunityScore.components["regime_compatibility"]
diversification_score       = 1 / count(pool opportunities sharing this edge_type)
exposure_headroom_score     = 1 / (1 + count(existing open positions for this
                                              opportunity's own classified instrument))
```

Default weights: `0.20/0.20/0.15/0.15/0.10/0.10/0.10` respectively (sum `1.00`).

### 9.2 Weight normalization

```
investable_weight = 1 - effective_cash_reserve_weight
recommended_weight_i = (allocation_score_i / Σ allocation_score) * investable_weight
```

Falls back to an equal split when every score is exactly `0` (avoids division by zero without fabricating a ranking).

### 9.3 Input validation (reject, never silently substitute)

1. The allocation pool must be non-empty (`NoEligibleOpportunitiesError` otherwise).
2. `AllocationParameters.weights` must be non-empty, non-negative, and sum to exactly `1`.
3. `min_cash_reserve_weight` ∈ `[0, 1]`; `max_allocation_weight` ∈ `(0, 1]`; `min_allocation_weight` ∈ `[0, max_allocation_weight)`; every exposure/concentration ceiling ∈ `(0, 1]`.
4. `publish_allocation_set` requires status `"calculated"`; `archive_allocation_set` requires a non-blank `reason`.

Every failure raises `ValueError`/`AllocationLifecycleError`/`LookupError`/`NoEligibleOpportunitiesError`/`DuplicateAllocationSetError` immediately; no row is ever written for a rejected request.

## 10. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller] -->|opportunity_ids, classifications, existing_positions| GEN[capital_allocation/generation.py\nregister_allocation_set]
    CALLER -->|allocation_set_id| PUB[capital_allocation/lifecycle_ops.py\npublish_allocation_set]
    CALLER -->|allocation_set_id, reason| ARCH[capital_allocation/lifecycle_ops.py\narchive_allocation_set]
    GEN -->|list_current_rankings, assemble_opportunity, get_opportunity_score_for_opportunity| ORK[research.opportunity_ranking]
    GEN -->|assemble_edge, get_latest_edge_health| ELC[research.edge_lifecycle]
    GEN -->|get_latest_explanation_for_target| EXP[research.explainability]
    GEN --> FACTS[capital_allocation/facts.py]
    GEN --> SCORING[capital_allocation/scoring.py]
    GEN --> CONSTRAINTS[capital_allocation/constraints.py]
    CONSTRAINTS -->|compute_concentration| CONC[portfolio.concentration]
    GEN --> REPO[capital_allocation/repository.py]
    PUB --> REPO
    ARCH --> REPO
    REPO --> DB[(portfolio schema)]
    REPO --> EVENTS[capital_allocation/events.py]
    EVENTS --> DB
```

## 11. Allocation Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> draft: AllocationSetRegistered
    draft --> calculated: AllocationCalculated
    calculated --> published: AllocationPublished
    calculated --> superseded: AllocationSuperseded
    published --> superseded: AllocationSuperseded
    draft --> archived: AllocationArchived
    calculated --> archived: AllocationArchived
    published --> archived: AllocationArchived
    superseded --> archived: AllocationArchived
    archived --> [*]
```

## 12. Import Contract

Unchanged: `portfolio` (including this new `capital_allocation` subpackage) keeps its existing, already-broad import contract (`common/registry/risk/edge/challenger/discovery/execution_analysis/research`). No new import-linter contract is needed — `capital_allocation` imports `research.opportunity_ranking`/`research.edge_lifecycle`/`research.explainability` (already covered by the existing `research` allowance) and `risk.OpenExposure` (already covered by the existing `risk` allowance). It never imports `aurum_core.analytics`.

## 13. Statistical/Design Limitations (required disclosure)

Allocation recommendations are a deterministic assembly of already-governed research facts, closed-form scoring, and closed-form constraint enforcement — never a probability, a forecast, or the output of any search/optimisation/generative procedure. `normalized_weight` is a dimensionless portfolio fraction, never a position size, an order, or a cash amount — converting a weight into an actual tradeable quantity against a real account balance is an explicitly out-of-scope downstream concern. `OpportunityClassification` (asset class/sector/instrument/strategy) is caller-supplied because no `Edge`/`Opportunity` anywhere in the platform carries such a field — a genuine, disclosed data-model gap, not a fabricated fact. `portfolio_concentration_limit` is reported, never enforced, for the closed-form mathematical reason disclosed in ADR-0050 Context (a Herfindahl index is scale-invariant under uniform rescaling, so genuinely reducing concentration would require an iterative redistribution this module's own "no nonlinear or stochastic optimisation" constraint forbids). This module performs no independent verification of `research.opportunity_ranking`/`research.edge_lifecycle`/`research.explainability`'s own facts — a recommendation is only as accurate as the governed data it reads, and reproducing it against the same underlying rows at a later time will always produce the same content, since none of those rows are ever mutated after insert.

## 14. Testing and Verification

Unit tests cover: every legal/illegal lifecycle transition (including the direct `calculated -> superseded` skip, the universal `archive_allocation_set` escape hatch, and the isolated-`draft` state reachable only via the low-level repository primitive); fact-gathering and pool-scoping for every eligibility/ineligibility combination; the seven-component weighted-composite score against hand-computed worked examples; weight-normalization proportional splits and the equal-split zero-score fallback; every constraint's enforcement/reporting behavior in isolation (each test deliberately sets every constraint *not* under test to a lenient value); end-to-end allocation-cycle generation against real, ranked opportunities (supersession, history, snapshots, reproducibility); repository operations (duplicate protection, validated foreign keys, every named "Retrieve" query, proactively-bounded "get latest" queries); monitoring queries; schema/role grants; migration idempotency; and a structural no-circular-import proof confirming no import path to `aurum_core.analytics`/`aurum_core.pipeline`, genuine imports of all three `research` siblings, genuine reuse of `portfolio.concentration`, and that the pre-existing `portfolio.allocation` module remains untouched. Target: ≥330 deterministic tests.

## 15. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0050` (extends the `portfolio` schema) | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New `capital_allocation` subpackage (this doc) | Legality unit tests |
| §5.2/§9 Generation/Scoring | — | Fact-gathering/scoring worked-example unit tests |
| §6 Constraints | — | Per-constraint isolation unit tests |
| §7 Repository | — | Query unit tests |
| §8 Monitoring | — | Aggregate-query unit tests |

---
*End of DOC-66.*
