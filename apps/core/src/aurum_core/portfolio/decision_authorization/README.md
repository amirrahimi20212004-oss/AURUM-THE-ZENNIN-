# `portfolio.decision_authorization` -- Decision Engine (Milestone 50)

Status: APPROVED-DRAFT (new, Milestone 50; ADR-0052; `docs/68`).

Extends `aurum_core.portfolio` -- a third new subpackage alongside
`capital_allocation` (Milestone 48) and `risk_governance` (Milestone 49).
Same schema `portfolio`, same role `aurum_portfolio`, same import
contract. No new bounded context.

## What this is

The deterministic integration point between Research, Portfolio
Construction (`capital_allocation`), and Risk Governance
(`risk_governance`): evaluates whether a portfolio recommendation
(`AllocationSet`) is eligible for adoption, given the already-governed
outputs of all three. "Research proposes. Allocation recommends. Risk
governs. Decision authorizes."

It never performs research, analytics, allocation, or risk evaluation
-- it only reads already-persisted facts and renders a deterministic
`approved`/`approved_with_conditions`/`rejected` decision.

## Naming disambiguation

**`aurum_core.decision_engine` (Milestone 38)** is a wholly separate,
`common`-only, top-level bounded context with its own unrelated
`Decision`/`DecisionEvidence`/`DecisionRecommendation` entities, its own
six-state lifecycle, and its own schema/role -- no integration with
`portfolio` at all. This subpackage is named `decision_authorization`,
never the bare `decision`/`decision_engine`, specifically to avoid that
collision. See ADR-0052 Context for the full disclosure.

## Module split

- `lifecycle.py` -- `DecisionStatus` (seven states, the second genuinely
  branching lifecycle in this arc), `DecisionEventKind`,
  `DecisionOutcome`, priority-ordered status resolution.
- `models.py` -- SQLAlchemy models, reuses `portfolio.models.Base`.
- `events.py` -- append-only event log primitives + typed event shapes.
- `facts.py` -- reads `capital_allocation`/`risk_governance`/
  `research.opportunity_ranking` through their own public interfaces.
- `scoring.py` -- nine assessment dimensions + Overall Decision Score.
- `reasons.py` -- ten named, independently-recorded `DecisionReason`s.
- `conditions.py` -- six named publish conditions (evaluated, not
  persisted as their own table -- the instruction's own five-entity
  list names no sixth "DecisionCondition" entity).
- `decision.py` -- the four-branch deterministic outcome logic.
- `generation.py` -- `register_decision`, the sole creation entry point.
- `lifecycle_ops.py` -- `publish_decision`/`archive_decision`.
- `repository.py` -- assembled read models + CRUD/retrieval.
- `monitoring.py` -- platform-wide monitoring aggregates.
