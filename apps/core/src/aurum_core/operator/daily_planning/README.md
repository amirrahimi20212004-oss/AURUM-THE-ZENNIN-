# `operator.daily_planning` -- Daily Planning Engine (Milestone 53)

Status: APPROVED-DRAFT (new, Milestone 53; ADR-0055; `docs/71`).

A new, genuinely **persisted** subpackage under `aurum_core.operator`
-- schema `operator`, role `aurum_operator`, migration `0054` (the
first migration this top-level package has ever needed;
`operator_intelligence`, Milestone 52, remains schema-less).

## What this is

Transforms validated research, portfolio state, risk constraints,
decision authorisation, and operator intelligence into a clear,
operator-ready daily plan: an Executive Summary, a prioritised
Watchlist, five fixed Scenario assessments, a Macro Agenda, a Risk
Outlook, a Portfolio Summary, and an Operator Checklist. It does not
generate research, does not validate research, and does not activate
trades.

## Naming / architecture disambiguation

`daily_planning` nests under the same `aurum_core.operator` top-level
package `operator_intelligence` (Milestone 52) already established --
no new import-linter contract was needed, since that contract's own
`source_modules = ["aurum_core.operator"]` already covers this
subpackage, and its own forbidden list already excludes exactly what
`daily_planning` needs to stay clear of. Migration numbered `0054`, not
the instruction's own `0055` -- Milestone 51 (`0053`) is the actual
most recent migration; Milestone 52 was deliberately schema-less and
consumed no migration slot. See ADR-0055 Context for the full
disclosure.

## Module split

- `facts.py` -- `DailyPlanningEvidenceInput` (caller-supplied gaps: no
  economic-calendar integration exists anywhere on this platform),
  `MacroEvent`, `gather_daily_planning_facts` -- reuses one
  `operator_intelligence.OperatorSnapshot` wholesale rather than
  re-deriving Research/Validation/Risk/Portfolio/Decision facts.
- `priority.py` -- the Opportunity Prioritisation Engine. Rule-based,
  reproducible, never weighted scoring -- every input is mapped to a
  fixed ordinal tier, the final order is a plain lexicographic tuple
  comparison.
- `watchlist.py` -- `WatchlistEntryDraft` (pre-persistence), `Watchlist`
  (the aggregate over real, persisted `WatchlistEntry` rows).
- `scenarios.py` -- five fixed `ScenarioAssessment`s (Base Case,
  Bullish Extension, Bearish Reversal, High Volatility, Low Liquidity).
- `read_models.py` -- `MacroAgenda`, `RiskOutlook`, `PortfolioSummary`,
  `OperatorChecklist`.
- `summary.py` -- `ExecutiveSummary`, `DailyPlanningSummary`.
- `lifecycle.py` -- `DailyPlanStatus` (`draft`/`generated`/`published`/
  `superseded`/`archived`, a linear chain with forward skips, never a
  fork).
- `models.py`/`repository.py`/`events.py` -- the four persisted tables
  (`DailyPlanVersion`, `WatchlistEntry`, `DailyPlanningEvidence`,
  `DailyPlanEvent`) and every insert/get/list primitive.
- `generation.py` -- `generate_daily_plan`, the sole creation entry
  point.
- `lifecycle_ops.py` -- `publish_daily_plan`/`supersede_daily_plan`/
  `archive_daily_plan`/`acknowledge_daily_plan`.
- `comparison.py` -- `compare_daily_plans`, diffs two real, persisted
  consecutive plan versions.
- `explanation.py` -- `DailyPlanningExplanation` (Why?/Why not?/Why is
  today's plan different from yesterday?/What evidence changed?/What
  should I monitor first?/What would invalidate today's plan?).
- `snapshot.py` -- `DailyPlan`, the full aggregate bundle every other
  entry point is built from.
- `session.py` -- `DailyPlanningSession`, `open_daily_planning_session`.
- `timeline.py` -- `DailyPlanningTimeline`, a genuinely complete
  (never a disclosed simplification) audit reconstruction from real
  persisted events.
- `monitoring.py` -- platform-wide aggregate statistics.
