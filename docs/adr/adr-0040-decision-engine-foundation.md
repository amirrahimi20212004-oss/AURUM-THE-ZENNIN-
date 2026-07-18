# ADR-0040 — Decision Engine Foundation (Milestone 38)

| Field | Value |
|---|---|
| ADR ID | ADR-0040 |
| Status | **Approved** |
| Date | 2026-07-18 |
| Amends | `docs/03-system-architecture.md` §2/§3/§4 (`decision_engine` added, implemented); `docs/41-self-improving-research-operating-system.md` §11 (M38 marked built) |
| Creates | `docs/56-decision-engine.md`; `aurum_core.decision_engine` (new schema `decision_engine`, new role `aurum_decision_engine`) |
| Concerns | Milestone 38, exactly the scope the instruction approved — no trading execution, no order routing, no portfolio optimisation, no statistical calculations, no ML/AI, no market data access |

## Context

**Why decision-making is a separate bounded context from `pipeline`'s own `decisions` schema, despite the near-identical name.** `pipeline` (Milestone 1) owns a Postgres schema literally named `decisions` — but that schema holds per-candle, per-run bookkeeping (`SetupCandidateRow`, `EligibilityResultRow`, `RankingResultRow`, `ValidationResultRow`, `NoTradeRecordRow`, `RiskDecisionRefRow`, `FingerprintRow`) produced synchronously by `UltronCoordinator` as it evaluates one candle against one or more live/backtest strategies. It has no concept of an evidence-weighted, multi-module, human-reviewable decision spanning days or weeks of research. `decision_engine` (this milestone) is the opposite shape: a standalone, event-sourced ledger that aggregates already-persisted evidence from up to eleven other research modules into a `Decision` entity a human ultimately approves or rejects — it is never invoked per-candle, never touches `MarketView`, and shares no identity space with `pipeline.decisions`. Neither module imports the other.

**Also distinct from `research.promotion.recommend_promotion` (Milestone 11).** That function is a pure, unpersisted synthesis of one `ValidationReport` into one of four fixed outcomes (`continue_research | needs_more_evidence | candidate_for_validation | reject`) — it owns no table, no event log, no evidence-attachment concept, and explicitly documents "no path to a live-approval-equivalent state, ever" (NG-06). `decision_engine.Decision` is a genuinely persisted, event-sourced aggregate that can accumulate evidence from many modules over time and reach a real, identity-gated approval — the two operate at entirely different layers and neither imports the other.

**Also distinct from `challenger`'s binary `PROMOTION_RECOMMENDED`/`DO_NOT_PROMOTE` (Milestone 14).** `challenger.run_challenger_validation` computes that binary verdict itself, by directly invoking real backtest/walk-forward/robustness/gate machinery for exactly one champion/challenger pair. `decision_engine` computes nothing — every score (`overall_confidence`, `evidence_grade`, evidence `weight`) is an opaque, caller-supplied value; this module only sequences and persists the deterministic workflow around a decision that has already been evaluated elsewhere.

**Also distinct from `portfolio_intelligence.PortfolioRecommendation` (Milestone 37), despite both proposing action against a portfolio.** `PortfolioRecommendation` is scoped to, and swept by, exactly one `Portfolio`'s own lifecycle — it exists to track recommendations *within* a single portfolio's operational history. `decision_engine.DecisionRecommendation` is scoped to, and swept by, a `Decision` — a cross-module evidence-evaluation entity that may reference a `portfolio_id`, an `alpha_candidate_id`, and a `strategy_id` all at once, none of them validated to exist. The two entities are not interchangeable and share no identity space; `decision_engine` does not import `portfolio_intelligence`, and nothing changes in that module this milestone.

**Why evidence is immutable and carries no meaningful lifecycle of its own.** `DecisionEvidence` is inserted once via `attach_evidence` and never updated — its `status` field is event-sourced from a single `EVIDENCE_ATTACHED` event and is fixed at `"attached"` for the entity's entire life, since the instruction names no evidence-review or evidence-rejection operation anywhere in its Repositories list. This mirrors `market_universe.Market`'s own precedent (ADR-0034): a status field can be genuinely event-sourced (for forward-compatibility with a future module that might add a review step) while still being reachable through exactly one event this milestone. A weighted evidence score is never computed by aggregating `DecisionEvidence.weight` values into `Decision.overall_confidence` — both `overall_confidence` and `evidence_grade` are caller-supplied at creation time, because computing one from the other would itself be the kind of statistical calculation this milestone's own constraints forbid.

**Why recommendations are immutable historical records.** Once generated, a `DecisionRecommendation` is never edited — only its status advances through `reviewed`/`accepted`/`declined`, and its terminal `archived` status is reached solely as a side effect of its parent `Decision`'s own `DecisionArchived` event (there is no dedicated `RecommendationArchived` event in the instruction's own list). This preserves an honest, append-only record of exactly what was recommended and when, even after the decision that produced it is closed.

**A cross-entity dual-role event resolves the one genuine gap in the Decision lifecycle, without any additive event kind — the second consecutive milestone with this exact mechanism, forced by the identical structural signal.** The instruction's own event list names `DecisionCreated`, `DecisionEvaluationStarted`, `EvidenceAttached`, `RecommendationGenerated`, `RecommendationReviewed`, `RecommendationAccepted`, `RecommendationDeclined`, `DecisionApproved`, `DecisionRejected`, `DecisionArchived` — ten events, but no dedicated `DecisionRecommended` event for the `evaluating -> recommended` transition its own diagram draws. Exactly as `portfolio_intelligence.RecommendationGenerated` (ADR-0039) was read as conditionally advancing the parent `Portfolio` from `active` to `under_review` because no dedicated event existed for that gap, `decision_engine.RecommendationGenerated` is read identically here: on a decision's *first* recorded recommendation while `evaluating`, it advances the parent `Decision` to `recommended`. This is not a repeated shortcut — it is the same honest reading of the same missing-event signal, recurring because this milestone's brief is structurally analogous to M37's. All ten named events map cleanly onto event kinds with zero additive kinds needed — the **ninth consecutive milestone** with that property.

**Unlike `portfolio_intelligence` (M37), everything downstream of the one dual-role gap is a direct, explicit operation, not a further side effect.** M37's `Portfolio.approved` status had no dedicated event or direct operation at all — it was reached purely as a second dual-role side effect of `RecommendationAccepted`. Here, `DecisionApproved`/`DecisionRejected` are named, dedicated events with corresponding direct `approve_decision`/`reject_decision` operations, legal only once a `Decision` has reached `recommended` (i.e., only once at least one recommendation has been generated) — structurally, a `Decision` cannot be approved or rejected without at least one recommendation ever having been generated against it, mirroring `strategy_evolution`'s (M34) "a strategy cannot reach `under_review` without at least one recorded revision" precedent. `Decision` approval/rejection and `DecisionRecommendation` acceptance/decline are deliberately independent axes — `approve_decision` requires only that the `Decision` itself is `recommended`, not that any specific recommendation has itself been `accepted`, mirroring `validation_evidence_engine`'s (M29) disclosed "evidence grade and validation status are independent axes" precedent.

**`archived` is reachable from every non-terminal `Decision` status via one operation, and every non-terminal `DecisionRecommendation` is swept to `archived` on `DecisionArchived` — the ninth consecutive milestone reading its own brief's lifecycle diagram as the happy path, not an exhaustive enumeration**, and the second consecutive milestone with the identical archival-sweep asymmetry as M37: `DecisionEvidence` is never swept (a stable historical fact, exactly like `PortfolioPosition`), while `DecisionRecommendation` is (an actionable item that becomes moot once its `Decision` is closed, exactly like `PortfolioRecommendation`).

**Only `approve_decision` and `accept_recommendation` are identity-gated** (`approved_by`/`accepted_by`) — `reject_decision`/`decline_recommendation` each require a non-empty `reason` string instead, mirroring the unbroken "only the positive verdict is identity-gated" precedent every module since `relationship_discovery` has established, with the sole disclosed exception of `research_orchestrator` (M36).

**References are opaque, cross-module, never dereferenced — eleven documented source modules.** `DecisionEvidence.source_module` documents a set of eleven known values (`market_universe`, `relationship_discovery`, `hypothesis_engine`, `validation_evidence_engine`, `monte_carlo_scenario_engine`, `behavioural_finance`, `research_registry`, `strategy_evolution`, `alpha_discovery`, `research_orchestrator`, `portfolio_intelligence`) exactly matching the instruction's own References list — documentation only, never a validation gate, mirroring `research_orchestrator.KNOWN_SOURCE_MODULES`/`portfolio_intelligence.KNOWN_REFERENCE_KINDS`'s identical precedent. `DecisionRecommendation.portfolio_id`/`alpha_candidate_id`/`strategy_id` are each nullable and opaque; `generate_recommendation` requires at least one of the three (a recommendation must reference something actionable), mirroring `portfolio_intelligence.generate_recommendation`'s identical "at least one origin" gate. `Decision.decision_id` is validated to exist wherever it is a same-module foreign key (on `DecisionEvidence`/`DecisionRecommendation`) — the same intra-context/cross-module distinction every module in this arc has drawn since `market_universe`.

## Decision

### Module, schema, and import contract

Add `aurum_core.decision_engine` — new schema `decision_engine`, new least-privilege role `aurum_decision_engine` (`SELECT, INSERT` only). **Imports `common` only, directly** — the same strictest-leaf contract every module since `research_scheduler` already has.

### Data model (insert-only/append-only throughout, docs/02 P-06)

- `decisions` — one immutable row per decision: `decision_id`, `decision_name`, `decision_type`, `priority` (`int`), `overall_confidence` (`Decimal`, caller-supplied), `evidence_grade` (`str`, caller-supplied, open), `notes` (nullable), `created_at`. Never updated. `status` is not a column — resolved from `decision_events`.
- `decision_events` — a generic, append-only, `kind`-discriminated log, shared by decision-, evidence-, and recommendation-level events.
- `decision_evidence` — one immutable row per evidence item: `evidence_id`, `decision_id` (validated to exist), `source_module` (open, documented set), `source_reference` (opaque, never dereferenced), `evidence_type` (open), `weight` (`Decimal`, caller-supplied), `created_at`. Never updated. `status` is event-sourced from a single `EVIDENCE_ATTACHED` event, fixed at `"attached"` (no lifecycle diagram of its own — mirrors `market_universe.Market`'s precedent).
- `decision_recommendations` — one immutable row per recommendation: `recommendation_id`, `decision_id` (validated to exist), `portfolio_id`/`alpha_candidate_id`/`strategy_id` (each nullable, opaque, at least one required), `recommendation` (open `str`), `suggested_allocation` (`Decimal`), `notes` (nullable), `created_at`. Never updated. `status` is not a column — resolved from `decision_events`, filtered by `recommendation_id`, plus the parent's own `ARCHIVED` sweep.

### Lifecycle

```
# Decision
created     -> {evaluating, archived}
evaluating  -> {recommended, archived}   # recommended reached only via the first RecommendationGenerated while evaluating
recommended -> {approved, rejected, archived}
approved    -> {archived}
rejected    -> {archived}
archived    -> {}                        # terminal

# Recommendation
generated -> {reviewed, archived}        # archived reachable only via the parent Decision's own ARCHIVED event
reviewed  -> {accepted, declined, archived}
accepted  -> {archived}
declined  -> {archived}
archived  -> {}                          # terminal
```

`archived` (Decision) reachable from every non-terminal status via the same single `archive_decision()`. Ten event kinds, all named by the instruction itself, zero additive kinds needed — the ninth consecutive milestone with this property.

### Evidence status (closed, single-value, no lifecycle diagram of its own)

```python
EvidenceStatus = Literal["attached"]
```

Fixed for the entity's entire life, event-sourced from a single `EVIDENCE_ATTACHED` event (forward-compatible with a future review step, not needed this milestone).

### Module split (mirrors every prior module in this arc)

`decisions.py` reaches only the first status (`create_decision` → `created`, always registers, no gate). `evidence.py` owns `attach_evidence` (validates `decision_id` exists; legal for any status except `created`/`archived` — the instruction's own Repositories ordering places "Begin evaluation" before "Attach evidence"). `recommendations.py` owns `generate_recommendation` (validates `decision_id` exists; requires at least one of `portfolio_id`/`alpha_candidate_id`/`strategy_id`; legal for `evaluating`/`recommended`/`approved`). `monitoring.py` owns every Decision-level transition after creation (`begin_evaluation`, `approve_decision`, `reject_decision`, `archive_decision`) plus Recommendation progression (`review_recommendation`, `accept_recommendation`, `decline_recommendation`) and read-only summaries (`summarize_monitoring`).

### Explicitly out of scope (restated from the instruction, binding)

Trading execution, order routing, portfolio optimisation, statistical calculations, machine learning, AI inference, market data access.

## Consequences

1. **No additive event kind was needed — the ninth consecutive milestone with zero additive kinds**, resolved via one cross-entity dual-role event (`RecommendationGenerated` advancing the parent `Decision`), the second consecutive milestone using this exact mechanism.
2. **`Decision` approval/rejection are direct, dedicated operations, unlike `Portfolio`'s (M37) purely side-effect-derived `approved` status** — a genuine architectural difference disclosed above, not a repeat of M37's shape.
3. **`DecisionEvidence` carries a fixed, single-value `status`, event-sourced but never transitioning** — mirrors `market_universe.Market`'s precedent of an event-sourced status field with no lifecycle diagram this milestone.
4. **`DecisionRecommendation` is swept to `archived` by the parent's own `ARCHIVED` event; `DecisionEvidence` is never swept** — the same disclosed asymmetry as `portfolio_intelligence` (M37): recommendations are actionable items that become moot on archival, evidence is a stable historical fact.
5. **`overall_confidence`/`evidence_grade` are caller-supplied, never computed from `DecisionEvidence.weight`** — aggregating evidence into a derived score would itself be a statistical calculation this milestone's own constraints forbid.
6. **Only `approve_decision`/`accept_recommendation` are identity-gated** (`approved_by`/`accepted_by`); `reject_decision`/`decline_recommendation` each require a `reason` instead.
7. **`decision_id` is validated to exist on both `DecisionEvidence` and `DecisionRecommendation` (intra-context); `portfolio_id`/`alpha_candidate_id`/`strategy_id`/`source_reference` all remain opaque, never dereferenced (cross-module).**
8. **Zero changes to any existing module.** `decision_engine` imports only `common`; no existing module imports it back — including `pipeline` (whose own, unrelated `decisions` schema this milestone's name deliberately echoes) and `portfolio_intelligence`, despite the conceptual proximity disclosed above.

## Verification

Full suite (black, ruff, mypy strict, import-linter, tests) is run and reported in the Milestone 38 completion report. No commit is made until the user requests one.
