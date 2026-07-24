# /docs/68-decision-authorization-engine.md

# Project Aurum — Decision Engine (Milestone 50)

| Field | Value |
|---|---|
| Document ID | DOC-68 |
| Status | APPROVED-DRAFT (new, Milestone 50; ADR-0052) |
| Module home | `aurum_core.portfolio.decision_authorization`; **extends** the existing `portfolio` schema/role (Milestone 24) — no new bounded context |
| Amends | `docs/03` §2/§3 (`portfolio` extension note); `docs/41` §11 (M50 marked built) |

---

## 1. Purpose and Honesty Statement

The Decision Engine is the deterministic integration point between Research, Portfolio Construction (`capital_allocation`), and Risk Governance (`risk_governance`): it evaluates whether a portfolio recommendation (an `AllocationSet`) is eligible for adoption, given the already-governed outputs of all three. "Research proposes. Allocation recommends. Risk governs. Decision authorizes."

It never performs research, analytics, allocation, or risk evaluation — it only reads already-persisted facts and renders a deterministic, immutable `approved`/`approved_with_conditions`/`rejected` decision with deterministic reasoning.

**Not a duplicate of, or a replacement for, `aurum_core.decision_engine` (Milestone 38).** That is a wholly separate, `common`-only, top-level bounded context with its own unrelated `Decision`/`DecisionEvidence`/`DecisionRecommendation` entities and its own six-state lifecycle — no integration with `portfolio` at all. This subpackage is named `decision_authorization` specifically to avoid that collision — see ADR-0052 Context for the full disclosure.

**Not a second capping pass over `capital_allocation`/`risk_governance`.** Neither module is mutated by this one — a `Decision` is a wholly independent, read-only integration of both.

## 2. Scope and Non-Goals

**In scope**: evaluating an `AllocationSet` + its referenced `RiskReview` against nine deterministic assessment dimensions plus one composite Overall Decision Score; ten independently-recorded structured reasons; six named publish conditions; a deterministic Governance Decision (`approved`/`approved_with_conditions`/`rejected`) with reasoning assembled from fixed templates; a genuinely branching seven-state lifecycle including a distinct Publication step; an immutable per-allocation-set decision-history log; a per-decision provenance audit record; comprehensive monitoring queries.

**Explicitly out of scope**: trade execution, broker APIs, order routing, portfolio optimisation, machine learning, analytics, research generation, risk calculations. This module never imports `aurum_core.analytics`, `aurum_core.pipeline`, `aurum_core.ai_gateway`, or `aurum_core.decision_engine`/`aurum_core.risk` (the unrelated top-level modules), and never calls a mutator on `portfolio.capital_allocation`/`portfolio.risk_governance`/`research.opportunity_ranking` — it only ever reads their already-persisted facts.

## 3. Vocabulary

### 3.1 Decision status (closed — seven states, the second genuinely branching lifecycle in this arc)

```python
DecisionStatus = Literal[
    "draft", "evaluated", "approved", "published", "superseded", "rejected", "archived"
]
```

`archived` is the sole terminal status, reachable from every non-terminal status via `archive_decision()`. `evaluated` genuinely forks into `approved`/`rejected` (mirroring `risk_governance`'s own first-branching precedent); `approved` has a genuine successor, `published`, that `RiskReview` never needed.

### 3.2 Event kinds (seven named directly by the instruction; one ADR-added lifecycle-completion event)

`DecisionCreated`, `DecisionEvaluated`, `DecisionApproved`, `DecisionApprovedWithConditions`, `DecisionRejected`, `DecisionPublished` (all six named directly by the instruction's own Events section, plus `DecisionArchived`, the seventh); `DecisionSuperseded` (ADR-added, mirroring `RiskReviewSuperseded`'s own precedent).

### 3.3 Decision outcome (closed — three values)

```python
DecisionOutcome = Literal["approved", "approved_with_conditions", "rejected"]
```

Both `approved` and `approved_with_conditions` resolve to lifecycle status `"approved"` — the outcome is a finer-grained fact than the status.

### 3.4 Known assessment dimensions (documented, not validated against)

```python
KNOWN_DECISION_ASSESSMENT_DIMENSIONS: frozenset[str] = frozenset({
    "research_completeness", "allocation_completeness", "risk_approval",
    "portfolio_stability", "portfolio_diversification", "capital_preservation",
    "constraint_compliance", "governance_readiness", "decision_confidence",
})
```

### 3.5 Known reason types (documented, not validated against)

```python
KNOWN_DECISION_REASON_TYPES: frozenset[str] = frozenset({
    "research_evidence", "opportunity_ranking", "edge_health", "allocation_quality",
    "risk_governance", "constraint_compliance", "portfolio_health", "diversification",
    "liquidity", "capital_preservation",
})
```

### 3.6 Known condition types (documented, evaluated but never persisted as their own table)

```python
KNOWN_DECISION_CONDITION_TYPES: frozenset[str] = frozenset({
    "risk_review_approved", "no_critical_violations", "allocation_published",
    "research_complete", "required_evidence_present", "governance_complete",
})
```

## 4. Data Model

### 4.1 `decisions` (insert-only)

`decision_id` (PK), `allocation_set_id`, `risk_review_id`, `version` (sequential, per-allocation-set), `parameters_version`, `overall_decision_score`, `assessments` (JSONB, all nine dimensions), `outcome` (fixed at creation), `reasoning` (fixed at creation), `created_at`. `status` resolved from `decision_events`.

### 4.2 `decision_events` (append-only, `kind`-discriminated, its own dedicated log)

`id`, `decision_id`, `kind`, `payload`, `recorded_at`.

### 4.3 `decision_reasons` (insert-only, immutable, always exactly ten rows per decision)

`decision_reason_id` (PK), `decision_id`, `reason_type` (open string), `value`, `narrative` (fixed template), `created_at`.

### 4.4 `decision_snapshots` (insert-only, immutable, exactly one per decision)

`decision_snapshot_id` (PK), `decision_id` (unique), `summary`, `supporting_evidence` (JSONB — the ten reason values), `allocation_summary`, `risk_summary`, `decision_reasoning`, `publication_status` (frozen at snapshot-creation time), `created_at`.

### 4.5 `decision_history` (insert-only, immutable, one per superseding registration)

`decision_history_id` (PK), `allocation_set_id`, `previous_decision_id`, `new_decision_id`, `previous_score`, `new_score`, `previous_outcome`, `new_outcome`, `new_version`, `recorded_at`. Written only when a supersedable (`draft`/`evaluated`/`approved`/`published` — never `rejected`) prior decision exists for the same allocation set.

### 4.6 `decision_audits` (insert-only, immutable, exactly one per decision)

`decision_audit_id` (PK), `decision_id` (unique), `allocation_set_id`, `allocation_set_version`, `risk_review_id`, `risk_review_version`, `opportunity_ranking_count`, `recorded_at`. The precise provenance record: which upstream governed facts this decision was based on — distinct from both the narrative `decision_snapshots` row and the raw `decision_events` log.

## 5. Lifecycle and Generation

### 5.1 States and legal transitions

```
draft      -> {evaluated, archived}
evaluated  -> {approved, rejected, superseded, archived}
approved   -> {published, superseded, archived}
published  -> {superseded, archived}
superseded -> {archived}
rejected   -> {archived}
archived   -> {}
```

Matches the instruction's own two lifecycle diagrams exactly. `evaluated -> superseded`/`approved -> superseded` are legal direct skips. `rejected` is reachable only from `evaluated`, and its only legal next state is `archived` — never `superseded`.

### 5.2 Registering and evaluating a decision

```
register_decision(allocation_set_id, risk_review_id, at, parameters=None, decision_id=None)
    -> DecisionResult
    -> raises LookupError if allocation_set_id/risk_review_id does not exist
    -> raises ValueError if the referenced RiskReview does not itself target
       allocation_set_id
    -> gathers Decision facts (capital_allocation + risk_governance +
       research.opportunity_ranking)
    -> computes all nine assessment dimensions
    -> computes the Overall Decision Score (weighted composite)
    -> evaluates all six named publish conditions
    -> determines the Governance Decision (risk-review-approved short-circuit,
       then critical-violation short-circuit, then score-floor checks, then
       condition-vs-clean approval)
    -> builds all ten named DecisionReasons
    -> creates a new Decision (status "approved"/"rejected" by the time the
       call returns), fires DecisionCreated then DecisionEvaluated
    -> writes ten DecisionReason rows, exactly one DecisionSnapshot, exactly
       one DecisionAudit
    -> writes one DecisionHistory row and fires DecisionSuperseded on the
       prior decision, if a supersedable prior exists for this
       allocation_set_id
```

`register_decision` deliberately stops at `approved`/`rejected` — it never auto-publishes (ADR-0052 Context: "Execution may consume only Published Decisions" requires publication to be a distinct, later, separately-invoked act).

### 5.3 Publishing and archiving

```
publish_decision(decision_id, at) -> Decision
    -> requires the decision to exist and be in status "approved"
    -> fires DecisionPublished (approved -> published)

archive_decision(decision_id, at, reason) -> Decision
    -> legal from any non-terminal status
    -> fires DecisionArchived (-> archived), requires a non-blank reason
```

## 6. Publish Conditions (`docs/68` §6, ADR-0052)

| Condition | Satisfied when |
|---|---|
| `risk_review_approved` | the referenced Risk Review's own decision outcome is not `"rejected"` |
| `no_critical_violations` | no `critical`-severity `RiskViolation` exists on the referenced Risk Review |
| `allocation_published` | the referenced `AllocationSet.status == "published"` |
| `research_complete` | `research_completeness >= research_completeness_floor` |
| `required_evidence_present` | the fraction of allocations carrying a non-null `supporting_explanation_id` is `>= evidence_presence_floor` |
| `governance_complete` | the Risk Review's own decision has been rendered *and* the allocation set has a snapshot |

Conditions are evaluated fresh on every `register_decision` call but never persisted as their own table — the instruction's own five-entity list names no sixth "DecisionCondition" entity; their effect is folded into `reasoning` and `DecisionSnapshot.supporting_evidence`.

## 7. Governance Decision (`docs/68` §5.4/§7, ADR-0052)

```
1. risk_review_approved unsatisfied           -> rejected (unconditional)
2. no_critical_violations unsatisfied         -> rejected (unconditional)
3. overall_decision_score < rejection_floor   -> rejected
4. any condition unmet, or score < approval_floor -> approved_with_conditions
5. otherwise                                  -> approved
```

`reasoning` is a fixed Python f-string template over already-computed facts — never natural-language generation.

### 7.1 The ten named DecisionReasons

| Reason | Value |
|---|---|
| `research_evidence` | `research_completeness` (reused) |
| `opportunity_ranking` | `decision_confidence` (reused) |
| `edge_health` | weighted average of `Allocation.components["edge_health"]` |
| `allocation_quality` | weighted average of `Allocation.allocation_score` |
| `risk_governance` | `risk_approval` (reused) |
| `constraint_compliance` | `constraint_compliance` (reused) |
| `portfolio_health` | average of capital_preservation/diversification/portfolio_stability |
| `diversification` | `portfolio_diversification` (reused) |
| `liquidity` | `RiskReview.assessments["liquidity"]` (reused) |
| `capital_preservation` | `capital_preservation` (reused) |

## 8. Repository Operations

**Decision**: `register_decision` (Register Decision), `assemble_decision` (Retrieve Decision), `get_latest_decision` (Retrieve Latest Decision, platform-wide), `list_decisions_for_allocation_set` (Retrieve Decisions by Allocation Set), `list_decisions_by_outcome` (Retrieve Decisions by Outcome), `list_published_decisions` (Retrieve Published Decisions), `list_rejected_decisions` (Retrieve Rejected Decisions), `get_current_decision_for_allocation_set`, `get_decision_by_version`.

**DecisionReason**: `list_reasons_for_decision`.

**DecisionSnapshot**: `get_snapshot_for_decision`.

**DecisionHistory**: `list_decision_history_for_allocation_set` (Retrieve Decision History).

**DecisionAudit**: `get_audit_for_decision` (Retrieve Decision Audit).

## 9. Monitoring Queries

Approval Rate / Conditional Approval Rate / Rejection Rate (`compute_approval_rate`/`compute_conditional_approval_rate`/`compute_rejection_rate`), Average Decision Score (`compute_average_decision_score`), Decision Confidence Distribution (`compute_decision_confidence_distribution`, bucketed low/medium/high), Decision Trend (`compute_decision_trend`, chronological), Portfolio Readiness (`compute_portfolio_readiness` — fraction of allocation sets whose current decision is not rejected), Governance Completion (`compute_governance_completion` — mean `governance_readiness` dimension), Publication History (`compute_publication_history`, chronological `DecisionPublished` events). Every aggregate is platform-wide, mirroring `risk_governance.monitoring`'s own identical design.

## 10. Scoring (`docs/68` §5.3, ADR-0052)

### 10.1 The nine assessment dimensions

```
research_completeness   = count(allocations with a ranking) / count(allocations)
allocation_completeness = AllocationSet.total_opportunities_allocated /
                           AllocationSet.total_opportunities_considered
risk_approval            = RiskReview.overall_governance_score            # reused
portfolio_stability       = RiskReview.assessments["portfolio_stability"]  # reused
portfolio_diversification = RiskReview.assessments["diversification"]      # reused
capital_preservation      = RiskReview.assessments["capital_preservation"] # reused
constraint_compliance     = RiskReview.assessments["constraint_compliance"]# reused
governance_readiness     = (research_completeness + allocation_completeness +
                             (1 if risk_decision_rendered else 0)) / 3
decision_confidence       = weighted_avg(OpportunityRanking.confidence)
```

Default weights: `0.10/0.10/0.20/0.10/0.10/0.15/0.10/0.10/0.05` respectively (sum `1.00`).

### 10.2 Overall Decision Score

```
overall_decision_score = Σ weight_i * dimension_i, for each configured dimension
```

### 10.3 Input validation (reject, never silently substitute)

1. `DecisionParameters.assessment_weights` must be non-empty, non-negative, and sum to exactly `1`.
2. `research_completeness_floor`/`evidence_presence_floor` ∈ `[0, 1]`.
3. `rejection_score_floor` ∈ `[0, approval_score_floor]`; `approval_score_floor` ∈ `[rejection_score_floor, 1]`.
4. `register_decision` requires both `allocation_set_id` and `risk_review_id` to exist and the review to target the set (`LookupError`/`ValueError` otherwise); `publish_decision` requires status `"approved"`; `archive_decision` requires a non-blank `reason`.

Every failure raises `ValueError`/`DecisionLifecycleError`/`LookupError`/`DuplicateDecisionError` (and sibling duplicate errors) immediately; no row is ever written for a rejected request.

## 11. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller] -->|allocation_set_id, risk_review_id, parameters| GEN[decision_authorization/generation.py\nregister_decision]
    CALLER -->|decision_id| PUB[decision_authorization/lifecycle_ops.py\npublish_decision]
    CALLER -->|decision_id, reason| ARCH[decision_authorization/lifecycle_ops.py\narchive_decision]
    GEN -->|assemble_allocation_set, list_allocations_for_set, get_allocation_snapshot_for_set| CAP[portfolio.capital_allocation]
    GEN -->|assemble_risk_review, get_decision_for_review, list_violations_for_review| RSK[portfolio.risk_governance]
    GEN -->|assemble_opportunity, get_latest_ranking_for_opportunity| ORK[research.opportunity_ranking]
    GEN --> FACTS[decision_authorization/facts.py]
    GEN --> SCORING[decision_authorization/scoring.py]
    GEN --> REASONS[decision_authorization/reasons.py]
    GEN --> CONDITIONS[decision_authorization/conditions.py]
    GEN --> DECISION[decision_authorization/decision.py]
    GEN --> REPO[decision_authorization/repository.py]
    PUB --> REPO
    ARCH --> REPO
    REPO --> DB[(portfolio schema)]
    REPO --> EVENTS[decision_authorization/events.py]
    EVENTS --> DB
```

## 12. Relationship to Allocation, Risk Governance, and Future Execution Integration

**Relationship to Allocation (`portfolio.capital_allocation`, Milestone 48) and Risk Governance (`portfolio.risk_governance`, Milestone 49).** `decision_authorization` reads both subpackages' facts through their own public interfaces only, never mutating either — the dependency is one-directional and proven so by a dedicated no-circular-import test. Decision does not re-derive risk facts: five of nine assessment dimensions are disclosed direct reuses of `RiskReview`'s own already-computed values.

**Separation of Decision from Allocation.** Allocation recommends a capital weight; Decision authorizes (or does not) the *adoption* of that recommendation, only after Risk has independently governed it. Neither Allocation nor Risk is aware Decision exists.

**Immutable Decision History.** Every decision is permanent once written; a new registration for the same allocation set never overwrites the prior one — it supersedes it (event-sourced status transition) and records the delta in `decision_history`.

**Publication Process.** `approved` alone does not make a decision actionable; `publish_decision` is a distinct, deliberate act (mirroring `capital_allocation.publish_allocation_set`'s identical precedent), and only `published` decisions are the ones a future Execution component may consume.

**Decision Explainability.** Every Decision produces a deterministic explanation (`DecisionSnapshot`) referencing upstream evidence (the ten `DecisionReason` values) rather than duplicating it — Summary, Supporting Evidence, Allocation Summary, Risk Summary, Decision Reasoning, and Publication Status, exactly as the instruction specifies.

**Future Execution Integration.** A future Execution component could read this module's own already-persisted `Decision`/`DecisionSnapshot`/`DecisionAudit` facts directly, gating any downstream order-placement action on `Decision.status == "published"` — disclosed as a forward-looking relationship, not built now, mirroring ADR-0050's/ADR-0051's own identical disclosure pattern about each other.

## 13. Statistical/Design Limitations (required disclosure)

Decisions are a deterministic assembly of already-governed Allocation/Risk/Research facts, closed-form scoring, and closed-form condition evaluation — never a probability, a forecast, or the output of any search/optimisation/generative procedure. Five of nine assessment dimensions are disclosed direct reuses of `RiskReview.assessments`, never recomputed. Six named publish conditions are evaluated but never persisted as their own table, since the instruction's own entity list names none for them. This module performs no independent verification of `capital_allocation`'s/`risk_governance`'s/`research.opportunity_ranking`'s own facts — a decision is only as accurate as the governed data it reads, and re-evaluating the same underlying `AllocationSet`/`RiskReview` pair at a later time with the same `DecisionParameters` will always produce the same decision, since none of the rows it reads are ever mutated after insert.

## 14. Testing and Verification

Unit tests cover: every legal/illegal lifecycle transition (including the genuine `evaluated -> {approved, rejected}` fork, the distinct `approved -> published` step, the universal `archive_decision` escape hatch, and the priority-ordered status resolution's own precedence rules); the nine-dimension scoring worked examples and `DecisionParameters` validation; the ten named reasons' own formulas and disclosed reuses; the six named conditions' own evaluation logic; the four-branch governance-decision logic including the risk-review-approved and critical-violation unconditional short-circuits; end-to-end decision generation against real, allocated `AllocationSet`s and evaluated `RiskReview`s (approval, conditional-approval, and rejection paths, version increments, supersession, history, the never-superseded-when-rejected rule); the discovered `AllocationSet` global-singleton cross-file fixture gotcha and its fix (fresh per-test scenario construction rather than a module-level "published" fixture); repository operations; monitoring queries (bounds-based and delta-based, since every aggregate is platform-wide against a shared, persistent test database); schema/role grants; migration idempotency; and a structural no-circular-import proof confirming no import path to `aurum_core.decision_engine`/`aurum_core.risk`/`aurum_core.analytics`/`aurum_core.pipeline`, genuine imports of `capital_allocation`/`risk_governance`/`research.opportunity_ranking`, and that every pre-existing sibling module remains untouched. 368 deterministic tests (target: ≥360).

## 15. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0052` (extends the `portfolio` schema) | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New `decision_authorization` subpackage (this doc) | Legality unit tests, priority-resolution unit tests |
| §5.2/§10 Generation/Scoring | — | Fact-gathering/scoring worked-example unit tests |
| §6 Conditions | — | Per-condition unit tests |
| §7 Decision/Reasons | — | Decision-boundary/reason unit tests |
| §8 Repository | — | Query unit tests |
| §9 Monitoring | — | Bounds/delta aggregate-query unit tests |

---
*End of DOC-68.*
