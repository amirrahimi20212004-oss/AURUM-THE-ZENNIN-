# /docs/70-operator-intelligence-framework.md

# Project Aurum — Operator Intelligence Framework (Milestone 52)

| Field | Value |
|---|---|
| Document ID | DOC-70 |
| Status | APPROVED-DRAFT (new, Milestone 52; ADR-0054) |
| Module home | `aurum_core.operator.operator_intelligence`; a **new top-level package**, schema-less — no Postgres schema, role, or migration |
| Amends | `docs/03` §2/§3 (new `operator` package row); `docs/41` §11 (M52 marked built) |

---

## 1. Purpose and Honesty Statement

The Operator Intelligence Framework transforms Aurum from a collection of research/governance subsystems into an operator-facing decision platform. It is the operator-facing aggregation layer that consumes already-approved outputs from Research, Portfolio, Validation, Risk, and Decision Authorization.

**Core Principle: Operator Intelligence never creates market opinions.** It only aggregates, explains, prioritises, and monitors opinions that have already passed the five governance layers above. It never generates a trade idea, never overrides a risk/validation/allocation/decision-authorization outcome — it may only consume published outputs and present them in operator-ready form.

**Not a new bounded context**, despite being a genuinely new top-level package. Every prior brand-new top-level module in this arc gained its own Postgres schema/role/migration; this one is deliberately schema-less, mirroring `probability`/`execution_analysis`/`feature_mining`'s own "analytical layer, no table of its own" precedent. See ADR-0054 Context for the full disclosure.

## 2. Scope and Non-Goals

**In scope**: a deterministic Operator Readiness Engine (`READY`/`READY_WITH_WARNINGS`/`LIMITED`/`NOT_READY`, derived from six named closed-form inputs); a deterministic Explanation Layer (Why?/Why not?/What changed?/What would invalidate this?); a Daily Operator Plan (published opportunities, priority ranking, readiness, known constraints, outstanding warnings); historical audit reconstruction for any date.

**Explicitly out of scope**: execution, broker connectivity, order placement, autonomous trading. This module never imports `aurum_core.marketdata` (Operator Intelligence never forms a market opinion), never imports `aurum_core.api`/`aurum_core.ai_gateway`, and never calls a mutator on `research.edge_lifecycle`/`research.opportunity_ranking`/`research.validation_science`/`portfolio.capital_allocation`/`portfolio.risk_governance`/`portfolio.decision_authorization` — it only ever reads their already-persisted facts.

## 3. Vocabulary

### 3.1 Operator readiness level (closed — four values)

```python
OperatorReadinessLevel = Literal["ready", "ready_with_warnings", "limited", "not_ready"]
```

A fixed severity ordering (`ready` < `ready_with_warnings` < `limited` < `not_ready`) — combining dimensions always takes the single worst one, never an average.

### 3.2 Operator alert severity (closed — three values)

```python
OperatorAlertSeverity = Literal["info", "warning", "critical"]
```

### 3.3 Known operator alert types (documented, not validated against)

```python
KNOWN_OPERATOR_ALERT_TYPES: frozenset[str] = frozenset({
    "no_allocation_set", "allocation_not_published", "no_risk_review",
    "risk_review_rejected", "risk_review_has_warnings", "critical_risk_violation",
    "no_decision", "decision_not_published", "decision_rejected",
    "validation_missing", "validation_rejected", "validation_conditionally_validated",
    "validation_coverage_critical", "market_context_stale", "research_activity_not_ready",
})
```

### 3.4 Known operator explanation target types (documented, not validated against)

```python
KNOWN_OPERATOR_EXPLANATION_TARGET_TYPES: frozenset[str] = frozenset({
    "opportunity", "allocation_set", "risk_review", "decision",
})
```

## 4. Entities (computed value objects — no table backs any of these)

`OperatorFacts` — the immutable bundle of already-governed facts (current allocation set/allocations/constraints, current risk review/violations/decision, current decision, per-allocated-opportunity edge/ranking/health/validation), gathered once per point in time.

`ResearchReadinessView` / `ValidationReadinessView` / `RiskReadinessView` / `PortfolioReadinessView` / `MarketReadinessView` — the five named readiness dimensions.

`OperatorReadinessAssessment` — the overall verdict, bundling all five views plus decision-publication status and deterministic reasoning.

`PublishedOpportunityView` — the "operator-ready form" the Core Principle names: one row per published `Allocation`, bundling its own edge/ranking/health/validation facts.

`OpportunityOverview` — totals, the published-opportunity list (priority-ranked), and averages.

`OperatorAlert` — one fixed-template finding (`alert_type`, `severity`, `message`, `reference_id`).

`OperatorExplanation` — `why`/`why_not`/`what_changed`/`what_would_invalidate`, plus `evidence_ids`.

`DailyOperatorPlan` — published opportunities, priority ranking, readiness, known constraints, outstanding warnings.

`OperatorSummary` — the condensed one-line headline.

`OperatorDigest` — the full periodic briefing: summary + plan + every alert.

`OperatorState` — the current operating posture: readiness level, decision-publication flag, active alert counts, current allocation set identity.

`OperatorSnapshot` — the full point-in-time frozen bundle every other entry point is built from.

`OperatorSession` — the top-level entry point: one snapshot plus a per-opportunity and per-decision explanation.

`OperatorTimeline` — a tuple of `OperatorSnapshot`s across a date range (capped at 400 snapshots per request).

## 5. Fact Gathering (`facts.py`, ADR-0054)

```
gather_operator_facts(as_of, evidence=None) -> OperatorFacts
    -> requires as_of to be timezone-aware UTC
    -> reads the current AllocationSet/RiskReview/RiskDecision/Decision
       (each filtered to created_at <= as_of)
    -> for each allocated opportunity: its own Edge/EdgeHealth/
       OpportunityRanking/ValidationStudy
    -> never raises for a target with no allocation set/risk review/
       decision yet -- every such field is simply None
```

`OperatorEvidenceInput.market_data_freshness_minutes` is the one genuinely-unavailable, caller-supplied fact — this module never imports `marketdata`.

**Bounded-cost discipline (ADR-0054 Context, extending the Milestone 47 lesson).** The live path (`as_of` at or after the current latest) uses each sibling's own O(1) `get_latest_*`/`get_current_*` query. A genuine historical query into `RiskReview`/`Decision` history falls back to a per-`allocation_set_id`-scoped list (small, bounded). `AllocationSet` itself — a global singleton with no per-target scoping key — never falls back to a full scan; a request for an `as_of` older than the current live `AllocationSet` honestly reports insufficient evidence (`None`) rather than paying an unbounded, platform-wide-history cost.

## 6. The Operator Readiness Engine (`readiness.py`, ADR-0054)

Six named inputs: Data freshness, Research availability, Validation status, Risk status, Allocation status, Decision publication status. No subjective scoring — every branch is a plain boolean/count comparison; the overall verdict is always the single worst dimension.

| Dimension | NOT_READY when | LIMITED when | READY_WITH_WARNINGS when | READY when |
|---|---|---|---|---|
| Research | no opportunities, or activity older than 30 days | fewer ranked than considered | — | fully ranked, fresh |
| Validation | no opportunities, or zero validation coverage | any rejected or missing | any conditionally validated only | fully validated |
| Risk | no review/decision | — | approved with warnings | approved cleanly |
| Risk (critical) | any critical violation, or rejected outcome | — | — | — |
| Portfolio | no allocation set | not published/superseded | — | published or superseded |
| Market | — | no regime context and no feed attestation | feed stale (> 60 min) | regime context present, feed fresh |
| Decision publication | — | not published | — | published |

## 7. Daily Plan Generation (`plan.py`, ADR-0054)

```
build_daily_operator_plan(facts) -> DailyOperatorPlan
    -> published opportunities, sorted by rank (opportunity priority ranking)
    -> readiness assessment (computed internally, canonical for facts.as_of)
    -> known constraints (facts.allocation_constraints)
    -> outstanding warnings (every warning/critical alert)
```

No market predictions anywhere — only already-approved outputs.

## 8. The Operator Explanation Layer (`explanation.py`, ADR-0054)

Every recommendation supports four fixed questions, each a deterministic Python f-string template, never a language model:

- **Why?** — the allocation rank/weight, the ranking's own score/confidence, the validation outcome/reasoning.
- **Why not?** — `None` when clean; otherwise the specific missing/failing evidence.
- **What changed?** — reuses `AllocationHistory`/`DecisionHistory` directly, never a bespoke diff.
- **What would invalidate this?** — a fixed template naming the specific conditions (validation superseded by rejection, a new critical risk violation, the allocation set superseded).

`evidence_ids` always names the concrete rows an explanation is built from — every claim traces back to a real, reproducible provenance record.

## 9. Alerts (`alerts.py`, ADR-0054)

`detect_operator_alerts(facts, readiness)` always runs every named check, regardless of outcome — the absence of an alert type is itself informative. Severity is `critical` for anything that would itself drive readiness to `not_ready` (no allocation set, no risk review, rejected risk/validation/decision, a critical violation, zero validation coverage, no research activity) and `warning` for softer findings (not yet published, conditionally validated, stale market context).

## 10. Session, Snapshot, State, Summary, Digest (`session.py`/`snapshot.py`/`state.py`/`summary.py`, ADR-0054)

```
open_operator_session(at, operator_id=None, evidence=None, session_id=None)
    -> OperatorSession
    -> builds one OperatorSnapshot at `at`
    -> builds one OperatorExplanation per allocated opportunity
    -> builds one OperatorExplanation for the current Decision
    -> never persists anything -- operator_intelligence owns no schema
```

`build_operator_snapshot(as_of, evidence=None)` is the single function every other top-level entry point is built from — calling it twice with the identical `as_of` and identical underlying (immutable) governed data always produces an identical snapshot, satisfying full reproducibility by construction.

## 11. Historical Audit Support (`timeline.py`, ADR-0054)

```
reconstruct_operator_snapshot_for_date(as_of, evidence=None) -> OperatorSnapshot
reconstruct_operator_timeline(start, end, step, evidence=None) -> OperatorTimeline
    -> raises ValueError for a naive datetime, end < start, a non-positive
       step, or a request exceeding 400 snapshots
```

**Disclosed simplification (ADR-0054 Context).** Every immutable, fixed-at-creation fact (`outcome`, `reasoning`, `overall_*_score`, `created_at`) on a reconstructed snapshot is genuinely historically exact. `status` fields that can change after creation (supersession, publication, archival, expiry) reflect each entity's own *current* lifecycle position, not a full historical event-log replay bounded to `as_of` — `operator_intelligence` owns no persistence of its own and reads only through each sibling's already-public interface, which exposes no "resolve status as of a past timestamp" primitive.

## 12. Trust Requirements — How Each Is Structurally Satisfied

- **Evidence before explanation**: every `OperatorExplanation.evidence_ids` names concrete, already-persisted rows.
- **Confidence must be calibrated**: readiness/alerts are closed-form classifications over real counts and outcomes, never a fabricated probability.
- **Facts separated from interpretations**: `OperatorFacts` (raw, verbatim) is a distinct type from `OperatorReadinessAssessment`/`OperatorAlert`/`OperatorExplanation` (interpretation), never conflated in one object.
- **Explicit insufficient-evidence states**: every optional field is `None` when genuinely absent (no allocation set, no validation study, no market feed attestation) — never a fabricated default.
- **Recommendation falsifiability**: every explanation names "what would invalidate this" in concrete, checkable terms.
- **Full reproducibility**: `build_operator_snapshot(as_of=X)` is a pure function of `X` and the (immutable) governed data existing at that instant.
- **Complete auditability**: `OperatorTimeline` reconstructs any historical date from the same single fact-gathering entry point a live session uses.

## 13. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller] -->|at, operator_id, evidence| SESSION[operator_intelligence/session.py\nopen_operator_session]
    CALLER -->|start, end, step, evidence| TIMELINE[operator_intelligence/timeline.py\nreconstruct_operator_timeline]
    SESSION --> SNAPSHOT[operator_intelligence/snapshot.py]
    TIMELINE --> SNAPSHOT
    SNAPSHOT --> FACTS[operator_intelligence/facts.py]
    SNAPSHOT --> PLAN[operator_intelligence/plan.py]
    SNAPSHOT --> STATE[operator_intelligence/state.py]
    PLAN --> READINESS[operator_intelligence/readiness.py]
    PLAN --> OPPORTUNITIES[operator_intelligence/opportunities.py]
    PLAN --> ALERTS[operator_intelligence/alerts.py]
    SNAPSHOT --> DIGEST[operator_intelligence/summary.py]
    SESSION --> EXPLANATION[operator_intelligence/explanation.py]
    FACTS -->|assemble_edge, get_latest_edge_health| EDG[research.edge_lifecycle]
    FACTS -->|assemble_opportunity, get_latest_ranking_for_opportunity| ORK[research.opportunity_ranking]
    FACTS -->|get_latest_validation_study_for_target| VAL[research.validation_science]
    FACTS -->|get_current_allocation_set, list_allocations_for_set| CAP[portfolio.capital_allocation]
    FACTS -->|get_current_risk_review_for_allocation_set, get_decision_for_review| RSK[portfolio.risk_governance]
    FACTS -->|get_current_decision_for_allocation_set| DEC[portfolio.decision_authorization]
    EXPLANATION -->|list_allocation_history_for_opportunity| CAP
    EXPLANATION -->|list_decision_history_for_allocation_set| DEC
```

## 14. Relationship to Research, Portfolio, Validation, Risk, and Decision Authorization

**Read-only, one-directional.** `operator_intelligence` reads all five layers through their own public interfaces only; none is modified to call into it. A dedicated no-circular-import test proves this in both directions.

**No re-derivation.** Every score, outcome, and status Operator Intelligence surfaces is read verbatim from an already-governed row — it never recomputes a validation score, a risk decision, or an allocation weight.

**The final consumer-facing layer.** Where `decision_authorization` is the deterministic gate a future Execution component would read, `operator_intelligence` is the deterministic lens a human operator reads through today.

## 15. Statistical/Design Limitations (required disclosure)

Readiness and alerts are closed-form classifications over already-governed counts and outcomes — never a probability, a forecast, or the output of any search/optimisation/generative procedure. `MarketReadinessView` cannot observe real market-data-feed staleness (no `marketdata` import); the one real signal is the platform's own last-recorded regime context, and feed freshness is a disclosed caller attestation. `OperatorTimeline`'s own historical reconstruction is honest about a genuine limitation: status fields reflect each entity's current lifecycle position, not a full historical replay, since no consumed module exposes a point-in-time status query. This module performs no independent verification of any consumed module's own facts — Operator Intelligence is only as accurate as the governance layers beneath it, and re-running the same `as_of` against the same (immutable) underlying data always produces the identical snapshot.

## 16. Testing and Verification

Unit tests cover: every readiness dimension's own closed-form branches (pure, hand-built `OperatorFacts`, no database), including exact stale-activity and market-freshness boundary values; the overall readiness engine's worst-dimension combination, verified both pointwise and via full 36-point (risk x validation x portfolio x decision-publication) cross-products that independently re-derive the expected level/alert-type-set from each dimension's own known mapping rather than re-deriving it from the engine under test; every named alert type's trigger and non-trigger conditions, including combinatorial coverage of independence between the allocation-set/risk-review/decision existence checks; opportunity/overview view construction, including true (non-insertion-order) rank sorting and averaging that never treats a missing value as zero; explanation generation for both governed and opaque targets, including the insufficient-evidence templates; plan/summary/digest/state composition, each cross-checked against a direct `compute_operator_readiness` call across the same 36-point space to guard against silent divergence; end-to-end session/snapshot/timeline construction against a real, published governance chain (allocation set, risk review, decision, validation study), with every chain built fresh and inline per test function (never a module-level fixture) per the `AllocationSet` global-singleton cross-file isolation gotcha this milestone discovered; the discovered `AllocationSet` global-singleton historical-scan performance gotcha and its fix; and a structural no-circular-import proof confirming no import path to `aurum_core.marketdata`/`aurum_core.api`/`aurum_core.ai_gateway`, genuine imports of all six consumed submodules, and that every consumed sibling module remains untouched. 507 deterministic tests (478 pure + 29 DB-dependent; target: ≥450), three consecutive clean runs confirmed for both the pure subset and the full suite.

## 17. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §5 Fact gathering | New `operator.operator_intelligence` package (this doc) | Pure + DB-dependent unit tests |
| §6 Readiness Engine | — | Per-dimension and overall-engine unit tests |
| §7 Daily Plan | — | Composition unit tests |
| §8 Explanation Layer | — | Explanation-generation unit tests |
| §9 Alerts | — | Per-alert-type unit tests |
| §10 Session/Snapshot/State/Digest | — | End-to-end DB-dependent unit tests |
| §11 Historical Audit | — | Timeline reconstruction unit tests |

---
*End of DOC-70.*
