# `operator.operator_intelligence` -- Operator Intelligence Framework (Milestone 52)

Status: APPROVED-DRAFT (new, Milestone 52; ADR-0054; `docs/70`).

A **new top-level package**, `aurum_core.operator` -- but deliberately
**not** a new bounded context: no Postgres schema, no role, no
migration. Mirrors `probability`/`execution_analysis`/`feature_mining`'s
own schema-less analytical-layer precedent, applied here across five
consumed sources at once (the closest structural analogue is
`knowledge_graph`'s own multi-source read-only sync, minus its own
persisted graph tables).

## What this is

The operator-facing aggregation layer that consumes already-approved
outputs from Research (`edge_lifecycle`, `opportunity_ranking`),
Validation (`validation_science`), Portfolio (`capital_allocation`),
Risk (`risk_governance`), and Decision Authorization
(`decision_authorization`). It never generates a trade idea, never
overrides any of those five layers' own verdicts -- it only aggregates,
explains, prioritises, and monitors what they have already decided.

## Naming / architecture disambiguation

`aurum_core.operator` is genuinely new (no prior module of this name
existed). Every prior brand-new top-level module in this arc
(`research_scheduler`/`hypothesis_engine`/`validation_evidence_engine`/
.../`decision_engine`) gained its own dedicated Postgres schema/role/
migration. This milestone's own instruction explicitly forbids that --
"must NOT introduce ... a new bounded context" -- so `operator_intelligence`
is schema-less by design: every "entity" the instruction names
(`OperatorSession`, `OperatorSnapshot`, etc.) is a computed, frozen
dataclass, never a table row. See ADR-0054 Context for the full
disclosure, including how historical reconstruction
(`OperatorTimeline`) is honestly achieved without any persistence of
its own.

## Module split

- `facts.py` -- `OperatorEvidenceInput` (caller-supplied gaps, e.g.
  market-data feed freshness -- this module never imports `marketdata`),
  `gather_operator_facts`, the single fact-gathering entry point for
  both a live session and historical reconstruction.
- `readiness.py` -- five named readiness views (`ResearchReadinessView`,
  `ValidationReadinessView`, `RiskReadinessView`, `PortfolioReadinessView`,
  `MarketReadinessView`) plus `OperatorReadinessAssessment`, the
  deterministic `READY`/`READY_WITH_WARNINGS`/`LIMITED`/`NOT_READY`
  engine.
- `opportunities.py` -- `PublishedOpportunityView`, `OpportunityOverview`.
- `alerts.py` -- `OperatorAlert`, `detect_operator_alerts`.
- `explanation.py` -- `OperatorExplanation` (Why?/Why not?/What
  changed?/What would invalidate this?), for opportunities and
  decisions.
- `plan.py` -- `DailyOperatorPlan`, `build_daily_operator_plan`.
- `summary.py` -- `OperatorSummary`, `OperatorDigest`.
- `state.py` -- `OperatorState`, the current operating posture.
- `snapshot.py` -- `OperatorSnapshot`, the full point-in-time frozen
  bundle every other top-level entry point is built from.
- `session.py` -- `OperatorSession`, `open_operator_session`, the
  top-level orchestration entry point.
- `timeline.py` -- `OperatorTimeline`, historical audit reconstruction.
