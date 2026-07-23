# /docs/67-risk-capital-governance-engine.md

# Project Aurum — Risk & Capital Governance Engine (Milestone 49)

| Field | Value |
|---|---|
| Document ID | DOC-67 |
| Status | APPROVED-DRAFT (new, Milestone 49; ADR-0051) |
| Module home | `aurum_core.portfolio.risk_governance`; **extends** the existing `portfolio` schema/role (Milestone 24) — no new bounded context |
| Amends | `docs/03` §2/§3 (`portfolio` extension note); `docs/41` §11 (M49 marked built) |

---

## 1. Purpose and Honesty Statement

The Risk & Capital Governance Engine independently evaluates an `AllocationSet` against deterministic portfolio risk policies, protecting capital and enforcing governance before a recommendation could ever be acted on. It governs. It never performs research, analytics, allocation, or execution — it only reads already-governed facts and renders a deterministic, reasoned decision: approve, approve with warnings, or reject.

**Governance Philosophy (structurally enforced, not just documentation):** "Research proposes. Allocation recommends. Risk governs. Risk decisions are independent. No downstream component may bypass a rejected Risk Review. Capital preservation always overrides expected return." See ADR-0051 Context for how each sentence maps to a specific structural decision below.

**Not a duplicate of, or a replacement for, `aurum_core.risk` (Milestone 10).** That is an unrelated top-level bounded context for account state and margin/exposure bookkeeping. This module is named `risk_governance` specifically to avoid that collision — see ADR-0051 Context for the full disclosure.

**Not a second capping pass over `capital_allocation`.** `capital_allocation.constraints` genuinely *reshapes* weights (caps, excludes, scales down). `risk_governance.constraints` only *evaluates and reports* — it never writes to any `capital_allocation` table, and never calls a `capital_allocation` mutator. A `RiskReview` is a wholly independent, read-only second opinion.

## 2. Scope and Non-Goals

**In scope**: independently evaluating an already-registered `AllocationSet` against thirteen named, independently-configurable risk constraints; nine deterministic assessment dimensions plus one composite Overall Governance Score; a deterministic Governance Decision (`approved`/`approved_with_warnings`/`rejected`) with reasoning assembled from fixed templates; a genuinely branching six-state lifecycle; an immutable violation and per-allocation-set review-history log; comprehensive monitoring queries.

**Explicitly out of scope**: trade execution, broker integration, portfolio optimisation, machine learning, analytics, signal generation. This module never imports `aurum_core.analytics`, `aurum_core.pipeline`, `aurum_core.ai_gateway`, or `aurum_core.risk` (the unrelated top-level module), and never calls a mutator on `portfolio.capital_allocation`/`research.opportunity_ranking`/`research.explainability` — it only ever reads their already-persisted facts.

## 3. Vocabulary

### 3.1 Risk review status (closed — six states, the first genuinely branching lifecycle in this arc)

```python
RiskReviewStatus = Literal[
    "draft", "evaluated", "approved", "rejected", "superseded", "archived"
]
```

`archived` is the sole terminal status, reachable from every non-terminal status via `archive_risk_review()`. `evaluated` genuinely forks into two siblings (`approved`, `rejected`) rather than a single deeper status — resolved by a priority-ordered (most-terminal-first) event lookup, not the flat monotonic-depth walk every prior milestone's lifecycle used (ADR-0051 Context).

### 3.2 Event kinds (seven named directly by the instruction; two ADR-added lifecycle-completion events)

`RiskReviewCreated`, `RiskReviewCompleted`, `ConstraintEvaluated`, `RiskViolationRecorded`, `RiskApproved`, `RiskApprovedWithWarnings`, `RiskRejected` (all seven named directly by the instruction's own Events section); `RiskReviewSuperseded`, `RiskReviewArchived` (ADR-added, mirroring `AllocationSuperseded`/`AllocationArchived`'s own precedent).

### 3.3 Governance outcome (closed — three values)

```python
RiskGovernanceOutcome = Literal["approved", "approved_with_warnings", "rejected"]
```

Both `approved` and `approved_with_warnings` resolve to lifecycle status `"approved"` — the outcome is a finer-grained fact than the status, distinguishing a clean approval from one carrying recorded warnings.

### 3.4 Known assessment dimensions (documented, not validated against)

```python
KNOWN_RISK_ASSESSMENT_DIMENSIONS: frozenset[str] = frozenset({
    "capital_preservation", "diversification", "liquidity", "exposure",
    "concentration", "leverage", "volatility", "constraint_compliance",
    "portfolio_stability",
})
```

Nine named dimensions, each independently weighted; `constraint_compliance` is computed only after constraint evaluation completes (it cannot be known before then).

### 3.5 Known constraint types (documented, not validated against)

```python
KNOWN_RISK_CONSTRAINT_TYPES: frozenset[str] = frozenset({
    "capital_preservation", "max_portfolio_drawdown", "max_position_size",
    "max_sector_exposure", "max_asset_exposure", "max_strategy_exposure",
    "max_correlated_exposure", "max_portfolio_volatility", "max_leverage",
    "cash_reserve_requirement", "liquidity_requirement", "risk_budget",
    "concentration_threshold",
})
```

The instruction's own thirteen named constraints, each independently configurable via `RiskGovernanceParameters`. Several deliberately share one underlying observed value (ADR-0051 Context, §6 below) — differentiated only by independently-configured thresholds.

## 4. Data Model

### 4.1 `risk_reviews` (insert-only)

`risk_review_id` (PK), `allocation_set_id`, `version` (sequential, per-allocation-set), `parameters_version`, `overall_governance_score`, `assessments` (JSONB `dict[str, str]`, Decimal-as-string, all nine dimensions), `created_at`. `status` resolved from `risk_review_events`.

### 4.2 `risk_review_events` (append-only, `kind`-discriminated, its own dedicated log)

`id`, `risk_review_id`, `kind`, `payload`, `recorded_at`.

### 4.3 `risk_constraints` (insert-only, immutable, one row per check performed)

`risk_constraint_id` (PK), `risk_review_id`, `constraint_type` (open string), `target_reference` (`"portfolio"`, or a bucket label for exposure checks), `limit_value`, `observed_value`, `breached`, `created_at`. Written for every check, breached or not — unlike `risk_violations`.

### 4.4 `risk_violations` (insert-only, immutable, one row per *breached* check only)

`risk_violation_id` (PK), `risk_review_id`, `constraint_type`, `observed_value`, `threshold`, `severity` (`low`/`medium`/`high`/`critical`), `recommendation` (fixed template), `created_at`.

### 4.5 `risk_decisions` (insert-only, immutable, exactly one per review)

`risk_decision_id` (PK), `risk_review_id` (unique), `outcome`, `reasoning`, `created_at`.

### 4.6 `risk_review_history` (insert-only, immutable, one per superseding registration)

`risk_review_history_id` (PK), `allocation_set_id`, `previous_risk_review_id`, `new_risk_review_id`, `previous_governance_score`, `new_governance_score`, `previous_outcome`, `new_outcome`, `new_version`, `recorded_at`. Written only when a supersedable (`draft`/`evaluated`/`approved` — never `rejected`) prior review exists for the same allocation set.

## 5. Lifecycle and Generation

### 5.1 States and legal transitions

```
draft      -> {evaluated, archived}
evaluated  -> {approved, rejected, superseded, archived}
approved   -> {superseded, archived}
rejected   -> {archived}
superseded -> {archived}
archived   -> {}
```

`evaluated -> superseded` is a legal direct skip. `rejected` is reachable only from `evaluated`, and its only legal next state is `archived` — never `superseded` (matches the instruction's own two lifecycle diagrams exactly).

### 5.2 Registering and evaluating a risk review

```
register_risk_review(allocation_set_id, at, parameters=None, risk_review_id=None)
    -> RiskReviewResult
    -> raises LookupError if allocation_set_id does not exist
    -> gathers allocation-set facts (capital_allocation + research siblings)
    -> computes eight base assessment scores
    -> evaluates all thirteen named constraints
    -> computes the ninth (constraint_compliance) assessment score
    -> computes the Overall Governance Score (weighted composite, tenth score)
    -> builds one ViolationRecord per breached constraint
    -> determines the Governance Decision (critical-violation short-circuit,
       then score-floor checks, then warning-vs-clean approval)
    -> creates a new RiskReview (status "approved"/"rejected" by the time
       the call returns), fires RiskReviewCreated then RiskReviewCompleted
    -> writes one RiskConstraint row per check (ConstraintEvaluated per row),
       one RiskViolation row per breach (RiskViolationRecorded per row),
       exactly one RiskDecision (RiskApproved/RiskApprovedWithWarnings/
       RiskRejected)
    -> writes one RiskReviewHistory row and fires RiskReviewSuperseded on
       the prior review, if a supersedable prior exists for this
       allocation_set_id (per-allocation-set key, never a rejected prior)
```

The entire lifecycle — evaluation through final decision — completes within this one atomic call. There is no separate, later "publish" step (ADR-0051 Context: "no downstream component may bypass a rejected Risk Review").

### 5.3 Archiving

```
archive_risk_review(risk_review_id, at, reason) -> RiskReview
    -> legal from any non-terminal status
    -> fires RiskReviewArchived (-> archived), requires a non-blank reason
```

The only lifecycle operation beyond `register_risk_review` itself.

## 6. Constraints (`docs/67` §6, ADR-0051)

| Constraint | Direction | Observed value |
|---|---|---|
| `capital_preservation` | ceiling | largest single allocation's own `normalized_weight` |
| `max_portfolio_drawdown` | ceiling | largest single allocation's own `normalized_weight` |
| `max_position_size` | ceiling | largest single allocation's own `normalized_weight` |
| `max_sector_exposure` | ceiling | per-sector-bucket total weight (one check per non-empty bucket) |
| `max_asset_exposure` | ceiling | per-asset-bucket total weight (one check per non-empty bucket) |
| `max_strategy_exposure` | ceiling | per-strategy-bucket total weight (one check per non-empty bucket) |
| `max_correlated_exposure` | ceiling | per-regime-context-bucket total weight (opportunities sharing a `regime_context`) |
| `max_portfolio_volatility` | ceiling | weighted average of `1 - statistical_stability` across allocations |
| `max_leverage` | ceiling | total normalized allocated weight (structurally always `<= 1`) |
| `cash_reserve_requirement` | floor | the allocation set's own `cash_reserve_weight` |
| `liquidity_requirement` | floor | weighted average of `exposure_headroom_score` across allocations |
| `risk_budget` | ceiling | weighted sum of `normalized_weight * (1 - edge_health)` across allocations |
| `concentration_threshold` | ceiling | the allocation snapshot's own `concentration_index`, reused directly |

The first three and the middle three each share one underlying observed value, differentiated only by an independently-configured threshold (ADR-0051 Context) — a genuine, disclosed portfolio-governance practice, not duplication.

### 6.1 Severity grading (closed-form, breach-ratio based)

```
breach_ratio = (observed - limit) / limit          # ceiling constraints
breach_ratio = (limit - observed) / limit           # floor constraints
                                                      (0 if limit == 0)

severity = "critical"  if breach_ratio > 0.50
           "high"      if breach_ratio > 0.25
           "medium"    if breach_ratio > 0.10
           "low"       otherwise
```

Any `critical`-severity violation forces `rejected` unconditionally, regardless of `overall_governance_score` (§7).

## 7. Governance Decision (`docs/67` §5.4/§7, ADR-0051)

```
1. Any critical-severity violation           -> rejected (unconditional)
2. overall_governance_score < rejection_floor -> rejected
3. Any violation at all, or score < approval_floor -> approved_with_warnings
4. Otherwise                                  -> approved
```

`reasoning` is a fixed Python f-string template over already-computed facts (the score, the violation count, the specific critical constraint names) — never natural-language generation, never probabilistic.

## 8. Repository Operations

**RiskReview**: `register_risk_review` (Register Risk Review), `assemble_risk_review` (Retrieve Risk Review), `get_latest_risk_review` (Retrieve Latest Review, platform-wide), `list_risk_reviews_for_allocation_set` (Retrieve Reviews by Allocation Set), `list_approved_risk_reviews` (Retrieve Approved Reviews — both `approved` and `approved_with_warnings`), `list_rejected_risk_reviews` (Retrieve Rejected Reviews), `list_risk_reviews_by_constraint_type` (Retrieve Reviews by Constraint), `get_current_risk_review_for_allocation_set`, `get_risk_review_by_version`.

**RiskConstraint**: `list_constraints_for_review` (Retrieve Active Constraints).

**RiskViolation**: `list_violations_for_review` (Retrieve Violations).

**RiskDecision**: `get_decision_for_review`.

**RiskReviewHistory**: `list_risk_review_history_for_allocation_set` (Retrieve Review History).

## 9. Monitoring Queries

Approval Rate / Rejection Rate (`compute_approval_rate`/`compute_rejection_rate`, complementary — always sum to exactly `1` when either is defined), Most Violated Constraints (`list_most_violated_constraints`), Average Governance Score (`compute_average_governance_score`), Average Portfolio Volatility / Average Leverage (`compute_average_portfolio_volatility`/`compute_average_leverage`), Constraint Distribution (`compute_constraint_distribution`), Violation Distribution (`compute_violation_distribution`), Risk Trend (`compute_risk_trend`, chronological), Portfolio Health Trend (`compute_portfolio_health_trend` — a narrower composite of capital-preservation/diversification/liquidity/concentration only). Every aggregate is platform-wide (no per-allocation-set scoping, unlike `capital_allocation.monitoring`'s own per-set design) — `docs/67` §9 names these as platform-level governance metrics.

## 10. Scoring (`docs/67` §5.3/§9, ADR-0051)

### 10.1 The nine assessment dimensions

```
capital_preservation  = 1 - largest_allocation_weight
diversification        = weighted_avg(allocation.components["diversification_score"])
liquidity               = weighted_avg(allocation.components["exposure_headroom_score"])
exposure                = 1 - max(all snapshot exposure-bucket values)
concentration           = 1 - snapshot.concentration_index
leverage                = 1                                    # structurally trivial
volatility              = weighted_avg(allocation.components["statistical_stability"])
portfolio_stability     = weighted_avg(allocation.components["regime_compatibility"])
constraint_compliance   = (total_constraints - breached_constraints) / total_constraints
                          (= 1 if there are no constraints to evaluate at all)
```

Default weights: `0.15/0.10/0.10/0.10/0.10/0.05/0.10/0.20/0.10` respectively (sum `1.00`) — `constraint_compliance` weighted most heavily, `leverage` least (since it is structurally trivial).

### 10.2 Overall Governance Score

```
overall_governance_score = Σ weight_i * assessment_i, for each configured dimension
```

### 10.3 Input validation (reject, never silently substitute)

1. `RiskGovernanceParameters.assessment_weights` must be non-empty, non-negative, and sum to exactly `1`.
2. Every ceiling ∈ `(0, 1]`; every floor ∈ `[0, 1]`.
3. `rejection_score_floor` ∈ `[0, approval_score_floor]`; `approval_score_floor` ∈ `[rejection_score_floor, 1]`.
4. `register_risk_review` requires `allocation_set_id` to already exist (`LookupError` otherwise); `archive_risk_review` requires a non-blank `reason`.

Every failure raises `ValueError`/`RiskReviewLifecycleError`/`LookupError`/`DuplicateRiskReviewError` (and sibling duplicate errors) immediately; no row is ever written for a rejected request.

## 11. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller] -->|allocation_set_id, parameters| GEN[risk_governance/generation.py\nregister_risk_review]
    CALLER -->|risk_review_id, reason| ARCH[risk_governance/lifecycle_ops.py\narchive_risk_review]
    GEN -->|assemble_allocation_set, list_allocations_for_set, get_allocation_snapshot_for_set| CAP[portfolio.capital_allocation]
    GEN -->|assemble_opportunity, get_latest_ranking_for_opportunity| ORK[research.opportunity_ranking]
    GEN -->|assemble_explanation| EXP[research.explainability]
    GEN --> FACTS[risk_governance/facts.py]
    GEN --> SCORING[risk_governance/scoring.py]
    GEN --> CONSTRAINTS[risk_governance/constraints.py]
    GEN --> DECISION[risk_governance/decision.py]
    GEN --> REPO[risk_governance/repository.py]
    ARCH --> REPO
    REPO --> DB[(portfolio schema)]
    REPO --> EVENTS[risk_governance/events.py]
    EVENTS --> DB
```

## 12. Relationship to Allocation, Explainability, and a Future Decision Engine

**Relationship to Allocation (`portfolio.capital_allocation`, Milestone 48).** `risk_governance` reads `AllocationSet`/`Allocation`/`AllocationSnapshot` through their public interface only, never mutating any of them — the dependency is one-directional and proven so by a dedicated no-circular-import test. One pre-existing interface-completeness gap was fixed additively as part of this milestone: `capital_allocation.get_allocation_snapshot_for_set` existed in `repository.py` (and that module's own `__all__`) but was never re-exported from `capital_allocation/__init__.py`'s own public `__all__` list — a zero-behavior-change fix, needed because `risk_governance.facts` calls it through the public interface per this project's established convention.

**Relationship to Explainability (`research.explainability`, Milestone 47).** `risk_governance.facts.AllocationGovernanceContext` carries each allocation's own `supporting_explanation` (via `Allocation.supporting_explanation_id`, when present) alongside the allocation itself — read, never dereferenced beyond existence, and never required (an allocation with no attached explanation still governs normally).

**Relationship to a future Decision Engine.** `research.explainability.ExplanationTargetType` has no `"risk_review"` member and, per its own brief, no stated future-extensibility requirement. Extending it is out of this milestone's scope, mirroring ADR-0050's own identical disclosure about Allocation. A future Decision Engine could read this module's own already-persisted `RiskReview`/`RiskDecision`/`RiskViolation` facts directly (exactly as this module reads `capital_allocation`'s), gating any downstream action on `RiskDecision.outcome != "rejected"` — disclosed as a forward-looking relationship, not built now.

## 13. Statistical/Design Limitations (required disclosure)

Governance decisions are a deterministic assembly of already-governed Allocation/Opportunity/Explanation facts, closed-form scoring, and closed-form constraint evaluation — never a probability, a forecast, or the output of any search/optimisation/generative procedure. `leverage` is structurally always compliant because no margin/leverage capability exists anywhere on this platform — a genuine, disclosed structural fact, not a fabricated non-trivial finding. `max_correlated_exposure` groups opportunities by their already-governed `regime_context` field, not a genuine covariance/correlation matrix, since `aurum_core.analytics` is explicitly out of scope for this module. This module performs no independent verification of `capital_allocation`'s/`research.opportunity_ranking`'s/`research.explainability`'s own facts — a review is only as accurate as the governed data it reads, and re-evaluating the same underlying `AllocationSet` at a later time with the same `RiskGovernanceParameters` will always produce the same decision, since none of the rows it reads are ever mutated after insert.

## 14. Testing and Verification

Unit tests cover: every legal/illegal lifecycle transition (including the genuine `evaluated -> {approved, rejected}` fork, the `evaluated -> superseded` direct skip, the universal `archive_risk_review` escape hatch, and the priority-ordered status resolution's own precedence rules); the nine-dimension scoring worked examples and `RiskGovernanceParameters` validation; every one of the thirteen named constraints' evaluation formula in isolation (each test deliberately pins every constraint *not* under test to a lenient value); the four-branch governance-decision logic including the critical-violation unconditional short-circuit; end-to-end risk-review generation against real, allocated `AllocationSet`s (approval, warning, and rejection paths, version increments, supersession, history, the never-superseded-when-rejected rule); repository operations (duplicate protection, every named "Retrieve" query, proactively-bounded "get latest" queries, tolerance of out-of-band orphaned cross-references); monitoring queries (bounds-based and delta-based, since every aggregate is platform-wide against a shared, persistent test database); schema/role grants; migration idempotency; and a structural no-circular-import proof confirming no import path to `aurum_core.risk`/`aurum_core.analytics`/`aurum_core.pipeline`, genuine imports of `capital_allocation`/`research.opportunity_ranking`/`research.explainability`, and that every pre-existing sibling module remains untouched. 353 deterministic tests (target: ≥350).

## 15. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0051` (extends the `portfolio` schema) | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New `risk_governance` subpackage (this doc) | Legality unit tests, priority-resolution unit tests |
| §5.2/§10 Generation/Scoring | — | Fact-gathering/scoring worked-example unit tests |
| §6 Constraints | — | Per-constraint isolation unit tests |
| §7 Decision | — | Decision-boundary unit tests |
| §8 Repository | — | Query unit tests |
| §9 Monitoring | — | Bounds/delta aggregate-query unit tests |

---
*End of DOC-67.*
