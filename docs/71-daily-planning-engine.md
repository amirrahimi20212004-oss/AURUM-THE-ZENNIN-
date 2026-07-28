# /docs/71-daily-planning-engine.md

# Project Aurum — Daily Planning Engine (Milestone 53)

| Field | Value |
|---|---|
| Document ID | DOC-71 |
| Status | APPROVED-DRAFT (new, Milestone 53; ADR-0055) |
| Module home | `aurum_core.operator.daily_planning`; a new subpackage under the existing `aurum_core.operator` top-level package (ADR-0054) — schema `operator`, role `aurum_operator`, migration `0054` |
| Amends | `docs/03` §2/§3 (new `operator` schema/role row); `docs/41` §11 (M53 marked built) |

---

## 1. Purpose and Honesty Statement

The Daily Planning Engine produces the operator's daily trading plan from validated research, portfolio state, risk constraints, decision authorisation, and operator intelligence. It answers five questions: What should I focus on today? Which opportunities deserve attention? Which markets should be ignored? What events matter today? What could invalidate today's plan?

**It transforms validated evidence into a clear, operator-ready daily plan — it does not generate research, does not validate research, and does not activate trades.** Every fact it presents was already governed by an upstream layer before this module ever saw it.

**Not a new import boundary, but a genuine new persistence boundary.** `daily_planning` reuses `operator_intelligence`'s existing import-linter contract, but — unlike `operator_intelligence` itself — owns a real Postgres schema (`operator`) and role (`aurum_operator`), the first this top-level package has ever needed. See ADR-0055 Context for the full disclosure, including why this milestone's own domain (durable day-over-day comparison, real historical audit) requires persistence where Milestone 52's did not.

## 2. Scope and Non-Goals

**In scope**: an Executive Summary; a prioritised Watchlist (deterministic, rule-based priority, never weighted scoring); five fixed Scenario assessments (Base Case, Bullish Extension, Bearish Reversal, High Volatility, Low Liquidity); a Macro Agenda; a Risk Outlook and Portfolio Summary; an Operator Checklist; a six-question Explanation Layer; a Comparison Engine diffing consecutive real plans; complete Historical Audit Support.

**Explicitly out of scope**: research generation, research validation, trade activation, execution, broker connectivity, autonomous trading. This module reaches every Research/Validation/Risk/Portfolio/Decision fact **exclusively** through `operator_intelligence.OperatorSnapshot` — it never imports `aurum_core.research.*`/`aurum_core.portfolio.*` directly, and never calls a mutator on any upstream system.

## 3. Vocabulary

### 3.1 Daily plan status (closed — five values, linear chain)

```python
DailyPlanStatus = Literal["draft", "generated", "published", "superseded", "archived"]
```

`generated -> superseded` is a legal direct skip (a plan can be regenerated before ever being published); `archived` is reachable from every non-terminal status. Never a fork.

### 3.2 Priority level (closed — five values)

```python
PriorityLevel = Literal["critical", "high", "medium", "low", "watch"]
```

Derived from a fixed decision tree over three ordinal tiers (validation, risk, edge health) — never a weighted sum.

### 3.3 Scenario type / likelihood (closed vocabularies)

```python
ScenarioType = Literal["base_case", "bullish_extension", "bearish_reversal", "high_volatility", "low_liquidity"]
ScenarioLikelihood = Literal["primary", "plausible", "unlikely"]
```

All five scenario types are always produced, in this order — never discovered or selected. Likelihood is a fixed, rule-derived classification, never a computed probability.

### 3.4 Known macro event types / importance levels (documented, not validated against)

```python
KNOWN_MACRO_EVENT_TYPES = frozenset({
    "economic_release", "central_bank_event", "options_expiry",
    "major_earnings", "market_holiday", "volatility_window",
})
MACRO_EVENT_IMPORTANCE_LEVELS = frozenset({"high", "medium", "low"})
```

### 3.5 Known explanation target types

```python
KNOWN_DAILY_PLANNING_EXPLANATION_TARGET_TYPES = frozenset({"opportunity", "daily_plan"})
```

## 4. Entities

**Persisted (schema `operator`, four tables):**

`DailyPlanVersion` — one immutable row per plan generation, lifecycle-bearing, a global singleton (exactly one "current" plan exists platform-wide at a time).

`WatchlistEntry` — one immutable row per opportunity per plan version, the eleven fields `docs/71` §7 requires.

`DailyPlanningEvidence` — one immutable provenance row per claim a plan version makes.

`DailyPlanEvent` — the generic, `kind`-discriminated append-only audit log.

**Computed value objects (never a fifth table):**

`DailyPlan` — the full aggregate: a `DailyPlanVersion` plus `Watchlist`, five `ScenarioAssessment`s, `MacroAgenda`, `RiskOutlook`, `PortfolioSummary`, `OperatorChecklist`, `ExecutiveSummary`.

`Watchlist` — the aggregate over real, persisted `WatchlistEntry` rows, plus priority-level counts.

`PriorityAssessment` — one opportunity's own computed tiers/rank/level, feeding `WatchlistEntry` before persistence.

`ScenarioAssessment`, `MacroAgenda`/`MacroEvent`, `RiskOutlook`, `PortfolioSummary`, `OperatorChecklist`, `ExecutiveSummary` — the read models `docs/71` §8-§13 define.

`DailyPlanningSession` — the top-level entry point: one `DailyPlan` plus a per-opportunity and a plan-level explanation.

`DailyPlanningExplanation` — six fixed questions, plus `evidence_ids`.

`DailyPlanComparison` — the diff between two real, consecutive `DailyPlanVersion`s.

`DailyPlanningTimeline` — every real event recorded for one plan version.

## 5. Fact Gathering (`facts.py`, ADR-0055)

```
gather_daily_planning_facts(as_of, plan_date, evidence=None) -> DailyPlanningFacts
    -> requires as_of to be timezone-aware UTC
    -> calls operator_intelligence.build_operator_snapshot(as_of, evidence) ONCE
    -> wraps it with the caller's own DailyPlanningEvidenceInput
```

`DailyPlanningEvidenceInput` bundles every fact genuinely unavailable to this module's own upstream source: `macro_events` (no economic-calendar integration exists anywhere on this platform), `opportunity_assets`/`opportunity_directions`/`trigger_zones` (no such fields exist on any `Opportunity`/`Edge`), and `market_data_freshness_minutes` (threaded through to `operator_intelligence` unchanged). Every unset entry defaults to `"unclassified"`/`None`, never guessed.

## 6. The Opportunity Prioritisation Engine (`priority.py`, ADR-0055)

Nine named inputs are collapsed to three genuinely opportunity-differentiating ordinal tiers (validation, risk, edge health) plus two secondary tiebreakers (macro relevance, time sensitivity) and a final alphabetical tiebreaker (`opportunity_id`) — "Portfolio constraints"/"Decision authorisation" are allocation-set-wide facts, identical for every opportunity in one plan, so they gate the plan's own readiness fields instead of differentiating priority.

| `priority_level` | Condition |
|---|---|
| `critical` | validation tier 0 (validated) **and** edge-health tier 0 (strong) |
| `high` | validation tier ≤ 1 **and** edge-health tier ≤ 1 |
| `medium` | validation tier ≤ 1, edge-health tier 2 (weak) |
| `watch` | validation tier 2 (missing) |
| `low` | risk tier > 0, **or** validation tier 3 (rejected) |

`PrioritySortKey` = `(validation_tier, risk_tier, edge_health_tier, ranking_position, macro_relevance_tier, time_sensitivity_tier, opportunity_id)` — a plain lexicographic tuple comparison, never a weighted sum. `priority_rank` is assigned 1-based from this fixed order after sorting.

## 7. Watchlist Generation (`watchlist.py`, ADR-0055)

Each `WatchlistEntry` carries: Opportunity ID, Asset, Direction, Priority (rank + level), Current readiness, Expected activation conditions, Expected trigger zone, Supporting evidence (via `evidence_ids`), Research confidence, Validation confidence, Risk status, Time sensitivity, Invalidation conditions — every field the instruction's own §7 requires. `readiness_level` reuses `operator_intelligence.readiness`'s own four-level vocabulary, computed per-opportunity rather than platform-wide.

## 8. Scenario Planning (`scenarios.py`, ADR-0055)

Five fixed scenarios, always produced in this order:

| Scenario | Likelihood driver |
|---|---|
| Base Case | always `primary` |
| Bullish Extension | `plausible` when the dominant regime context is trending |
| Bearish Reversal | `plausible` when the dominant regime context is reversal-consistent |
| High Volatility | `plausible` when a high-importance macro event falls within 24h |
| Low Liquidity | `plausible` when a market-holiday event is recorded |

Every likelihood is a fixed rule over already-governed facts or caller-supplied macro evidence — this platform performs no probabilistic forecasting anywhere.

## 9. Macro Agenda, Risk Outlook, Portfolio Summary (`read_models.py`, ADR-0055)

`MacroAgenda` bundles the caller-supplied `MacroEvent`s, sorted chronologically, with high-importance/volatility-window/market-holiday counts. `RiskOutlook`/`PortfolioSummary` are disclosed direct reuses of already-governed `risk_governance`/`capital_allocation` facts (via `OperatorFacts`) — no new risk or portfolio computation.

## 10. Operator Checklist (`read_models.py`, ADR-0055)

A pure recombination of the watchlist drafts and the other read models — no new fact gathering: Markets to monitor, Key price levels, Expected trigger zones, Upcoming macro events, Portfolio constraints, Risk reminders, Evidence requiring confirmation.

## 11. Executive Summary and Daily Plan (`summary.py`/`snapshot.py`, ADR-0055)

`ExecutiveSummary` bundles the instruction's own nine named fields (Market outlook, Overall readiness, Highest-priority opportunities, Primary risks, Today's focus, Expected volatility, Portfolio readiness, Research confidence, Validation confidence) — seven of the nine are exactly what `generation.py` persists onto `DailyPlanVersion`, the single source of truth both the row and the summary are built from. `DailyPlan` (`snapshot.py`) is the full aggregate every other entry point reads.

## 12. The Operator Explanation Layer (`explanation.py`, ADR-0055)

Six fixed questions, each a deterministic Python f-string template, never a language model:

- **Why is this opportunity prioritised?** — the priority level, rank, and activation conditions.
- **Why not?** — populated whenever priority is `low`/`watch`.
- **Why is today's plan different from yesterday?** — reuses `comparison.compare_daily_plans` directly, never a bespoke diff.
- **What evidence changed?** — the count of `DailyPlanningEvidence` rows recorded for this entry/plan.
- **What should I monitor first?** — the top-ranked watchlist entry (plan-level explanations only).
- **What would invalidate today's plan?** — a fixed template naming the specific conditions.

## 13. Daily Plan Comparison (`comparison.py`, ADR-0055)

```
compare_daily_plans(new_daily_plan_version_id) -> DailyPlanComparison
    -> diffs against the plan version immediately preceding it by `version`
    -> detects: added/removed opportunities, priority changes, research/
       validation confidence changes, readiness changes, macro outlook changes
    -> if no prior plan exists: every current opportunity is reported added
```

Unlike `operator_intelligence.OperatorTimeline`'s own disclosed limitation, this comparison diffs two **real, already-persisted** snapshots — every difference reported is genuinely exact, never a live recomputation that could have drifted.

## 14. Session, Snapshot, Historical Audit Support (`session.py`/`snapshot.py`/`timeline.py`, ADR-0055)

```
open_daily_planning_session(daily_plan_version_id, at, operator_id=None, evidence=None, session_id=None)
    -> DailyPlanningSession
    -> one DailyPlan, one explanation per watchlist entry, one plan-level explanation
```

```
reconstruct_daily_planning_timeline(daily_plan_version_id) -> DailyPlanningTimeline
list_daily_plan_history_for_date_range(start_date, end_date) -> tuple[DailyPlanVersion, ...]
    -> capped at 400 days, raises ValueError for an inverted or oversized range
```

**Genuinely complete, not a disclosed simplification.** Every event this subpackage ever recorded (`DailyPlanCreated`/`Generated`/`Published`/`Superseded`/`Archived`/`Acknowledged`, plus two informational kinds) is read back verbatim from the real, immutable `DailyPlanEvent` log — unlike `OperatorTimeline`'s own "status is not a full replay" caveat, since `daily_planning` owns its own event-sourced history.

## 15. Trust Requirements — How Each Is Structurally Satisfied

- **Evidence before explanation**: every `DailyPlanningExplanation.evidence_ids` names concrete, already-persisted rows.
- **Confidence must be calibrated**: priority/readiness/scenario likelihood are closed-form classifications over real tiers, never a fabricated probability.
- **Facts separated from interpretations**: `DailyPlanningFacts` (raw) is distinct from `PriorityAssessment`/`ScenarioAssessment`/`DailyPlanningExplanation` (interpretation).
- **Explicit insufficient-evidence states**: every optional field is `None`/`"unclassified"` when genuinely absent — never guessed.
- **Recommendation falsifiability**: every watchlist entry and every plan names concrete invalidation conditions.
- **Full reproducibility**: `generate_daily_plan(plan_date, at, evidence)` is a pure function of its own inputs and the (immutable) governed data existing at that instant.
- **Complete auditability**: `DailyPlanningTimeline` reconstructs the real, complete event history for any plan version; `compare_daily_plans` diffs real, persisted consecutive snapshots.

## 16. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller] -->|plan_date, at, evidence| GEN[daily_planning/generation.py\ngenerate_daily_plan]
    CALLER -->|daily_plan_version_id, at| SESSION[daily_planning/session.py\nopen_daily_planning_session]
    SESSION --> SNAPSHOT[daily_planning/snapshot.py]
    GEN --> FACTS[daily_planning/facts.py]
    SNAPSHOT --> FACTS
    FACTS -->|build_operator_snapshot| OI[operator.operator_intelligence]
    GEN --> PRIORITY[daily_planning/priority.py]
    GEN --> WATCHLIST[daily_planning/watchlist.py]
    SNAPSHOT --> SCENARIOS[daily_planning/scenarios.py]
    SNAPSHOT --> READMODELS[daily_planning/read_models.py]
    SNAPSHOT --> SUMMARY[daily_planning/summary.py]
    GEN --> REPO[daily_planning/repository.py]
    REPO -->|operator schema| DB[(Postgres: operator)]
    SESSION --> EXPLANATION[daily_planning/explanation.py]
    EXPLANATION --> COMPARISON[daily_planning/comparison.py]
    COMPARISON --> REPO
    TIMELINE[daily_planning/timeline.py] --> REPO
```

## 17. Relationship to `operator_intelligence` and the Layers Beneath It

**Read-only, one-directional, single-hop.** `daily_planning` reads exclusively through `operator_intelligence.OperatorSnapshot` — never `research.*`/`portfolio.*` directly. A dedicated no-circular-import test proves both this and that `operator_intelligence` remains untouched by this milestone.

**No re-derivation.** Every readiness level, allocation fact, risk outcome, and validation outcome this module presents is read verbatim from `OperatorSnapshot` — it never recomputes any of them.

**The operator's own daily entry point.** Where `operator_intelligence` is the deterministic lens a human operator reads through at any moment, `daily_planning` is the once-a-day, durable, comparable artifact built from that same lens.

## 18. Statistical/Design Limitations (required disclosure)

Priority, readiness, and scenario likelihood are closed-form classifications over already-governed tiers and counts — never a probability, a forecast, or the output of any search/optimisation/generative procedure. `MacroEvent`/asset/direction/trigger-zone facts are caller-supplied attestations — this platform has no economic-calendar or news-feed integration anywhere, and no directional field on any `Opportunity`/`Edge`. A real, pre-existing, intermittent flake in `capital_allocation.register_allocation_set` (Milestone 45/48 code, unrelated to this milestone) was observed twice during verification and disclosed in ADR-0055 Context, not fixed. This module performs no independent verification of any consumed fact — Daily Planning is only as accurate as `operator_intelligence` and the five governance layers beneath it.

## 19. Testing and Verification

Unit tests cover: the five-state, non-forking lifecycle's every legal/illegal transition including self-transitions; the Opportunity Prioritisation Engine's own closed-form tier computation and decision tree, verified both pointwise and via full cross-products that independently re-derive the expected `priority_level`/`readiness_level`/`sort_key` from each dimension's own known mapping, including a regression proof that `priority_level` never depends on macro relevance; watchlist draft/aggregate construction; all five scenario types' likelihood rules across every known regime/macro/holiday combination; macro agenda/risk outlook/portfolio summary/checklist construction, including a full cross-product proving the checklist's five categories never leak into one another; executive summary computation cross-checked against the underlying `OperatorSnapshot`'s own readiness verdict across a 36-point cross-product; end-to-end generation/lifecycle-ops/comparison/explanation/snapshot/session/timeline/monitoring tests against a real, published governance chain, every chain built fresh and inline per test function (never a module-level fixture) since `DailyPlanVersion` is itself a global singleton; a structural no-circular-import proof exhaustive against every entry in the real import-linter contract's own forbidden-modules list, confirming no import path to any of them and that this module never imports `research.*`/`portfolio.*` directly at all. 507 deterministic tests (455 pure + 52 DB-dependent; target: ≥500), three consecutive clean runs confirmed for the pure subset; the full combined suite (all pure and DB-dependent files together) additionally confirmed passing in combination.

## 20. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §5 Fact gathering | New `operator.daily_planning` package (this doc) | Pure + DB-dependent unit tests |
| §6 Prioritisation Engine | — | Cross-product unit tests |
| §7 Watchlist | — | Draft/aggregate unit tests |
| §8 Scenario Planning | — | Per-scenario likelihood unit tests |
| §9-§10 Macro/Risk/Portfolio/Checklist | — | Read-model unit tests |
| §11 Executive Summary/Daily Plan | — | Cross-product + DB-dependent unit tests |
| §12 Explanation Layer | — | DB-dependent unit tests |
| §13 Comparison Engine | — | DB-dependent unit tests |
| §14 Session/Timeline | — | DB-dependent unit tests |

---
*End of DOC-71.*
