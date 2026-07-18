# ADR-0041 — Analytics Framework Foundation (Milestone 39)

| Field | Value |
|---|---|
| ADR ID | ADR-0041 |
| Status | **Approved** |
| Date | 2026-07-18 |
| Amends | `docs/03-system-architecture.md` §2/§3/§4 (`analytics` added, implemented); `docs/41-self-improving-research-operating-system.md` §11 (M39 marked built) |
| Creates | `docs/57-analytics-framework.md`; `aurum_core.analytics` (new schema `analytics`, new role `aurum_analytics`) |
| Concerns | Milestone 39, exactly the scope the instruction approved — no correlation, cointegration, lead/lag, PCA, mutual information, regime detection, clustering, ML, AI, trading logic, portfolio optimisation |

## Context

**Why algorithms are separated from their execution records.** The Analytics Framework owns the deterministic scaffolding around a quantitative analysis — its registration, versioning, lifecycle, execution tracking, and results — but implements no formula anywhere. Every future statistical engine named in the instruction's own Objective (Correlation, Cointegration, Lead/Lag, Regime Detection, Mutual Information, PCA, Clustering) will compute its own numbers and hand them to this framework as an opaque `AnalysisResult.result_reference` — this module never sees, validates, or interprets the number itself. This separation is deliberate: a formula changes independently of how it is registered, invoked, and audited, and coupling the two would force every future statistical engine to also own its own lifecycle/versioning/monitoring machinery, duplicating what this module already provides once, for all of them.

**Not a duplicate of `feature_mining` (Milestone 21), `execution_analysis` (Milestone 19), or the several independently-reimplemented `*.metrics` modules (`research.metrics`, `edge.metrics`, `paper.metrics`, `discovery.metrics`), despite the adjacent name.** Every one of those modules computes real, working numbers today — `feature_mining` produces thirty concrete quantitative features from a `MarketBar` series; `execution_analysis` computes a six-step cost-attribution waterfall that telescopes exactly to `net_r`; each `*.metrics` module independently reimplements expectancy/Sharpe/Sortino/drawdown. `analytics` (this milestone) computes nothing at all — it has no import path to any of them, and none of them import it back. It is also distinct from `monte_carlo_scenario_engine` (Milestone 30) and `validation_evidence_engine` (Milestone 29), whose own `Protocol` interfaces name specific simulation/validation *methods* with zero implementations; `analytics.Analysis` names no specific method at all — `analysis_type` is a fully open string, with a documented (never validated) set of seven illustrative future values drawn directly from the instruction's own Objective section (`correlation`, `cointegration`, `lead_lag`, `regime_detection`, `mutual_information`, `pca`, `clustering`).

**How this enables extensibility.** A future statistical engine needs to: register itself once (`create_analysis`/`register_analysis`/`activate_analysis`), record every run it performs (`start_execution`/`complete_execution`/`fail_execution`), and publish what it produced (`record_result`) — all through this module's already-built, already-tested repository and event log, without writing a single line of lifecycle or persistence code of its own. It supplies only `analysis_type` (an open label naming itself), `dataset_reference` (an opaque pointer to whatever it analysed), and `result_reference` (an opaque pointer to wherever its actual output lives) — three caller-supplied strings, never dereferenced by this module. This is the same "infrastructure now, computation later" shape `research_scheduler` (Milestone 26) established for job scheduling and `research_orchestrator` (Milestone 36) established for workflow coordination, applied here to analysis lifecycle specifically.

**Why `Analysis` needs no cross-entity dual-role event — the second milestone in this arc, after `research_orchestrator` (M36), with this property.** All nine of the instruction's own named events map cleanly onto a dedicated status transition — `AnalysisCreated`→`created`, `AnalysisRegistered`→`registered`, `AnalysisActivated`→`active`, `AnalysisDeprecated`→`deprecated`, `AnalysisArchived`→`archived` — with no missing intermediate event anywhere in `Analysis`'s own five-state chain, unlike `portfolio_intelligence` (M37) and `decision_engine` (M38), whose own middle statuses (`under_review`/`recommended`) had no dedicated event and were resolved via a cross-entity dual-role bump. `Analysis`'s progression is a single, linear, no-branching chain — the first in this arc without a single `OR` branch in its own diagram, since only the universal, ADR-added "archived reachable from every non-terminal status" addition introduces any divergence from the instruction's own literal drawing.

**`AnalysisExecution` is the first secondary entity in this arc with no separate creation operation or `created_at` field at all.** The instruction's own field list gives `AnalysisExecution` a `Started At`/`Completed At` pair, not a `Created At`, and its own Repositories list names `Start execution` — never a separate `Create execution` — as the sole entry point. `start_execution` therefore both inserts the execution's identity row and fires `EXECUTION_STARTED` in the same call, with `started_at` doubling as the row's own creation timestamp; the execution's `created` status (drawn in the instruction's own diagram, and kept in `ExecutionStatus` for documentation completeness) is consequently never actually observable through the public API — every execution that exists has already fired `EXECUTION_STARTED` by construction. This is a genuinely new pattern, not a repeat of `research_orchestrator.WorkflowStep`'s (M36) "insert with no event, `pending` by default" shape — there, the row could exist and sit unstarted; here, it cannot.

**A third consecutive milestone needing the identical archival-sweep mechanism for a secondary entity, forced by the identical missing-event signal.** The instruction's own event list contains no dedicated `ExecutionArchived` event, exactly as `portfolio_intelligence` (M37, no `RecommendationArchived`) and `decision_engine` (M38, no `RecommendationArchived`) had none for their own actionable secondary entity. `AnalysisArchived` is read identically here: it sweeps every execution under that analysis to `archived`, regardless of prior status (including one still `running`), while `AnalysisResult` — which the instruction draws with no lifecycle diagram of its own at all, exactly like `market_universe.Market` (M32) and `decision_engine.DecisionEvidence` (M38) — is never swept, remaining a stable historical fact of what a completed or failed execution actually produced.

**`AnalysisResult.status` is a fixed, single value, exactly mirroring `DecisionEvidence`'s (M38) precedent.** `RESULT_RECORDED` is the only named event touching `AnalysisResult`; no review/rejection operation exists for it in the instruction's own Repositories list, so its status is event-sourced from that one event and fixed at `"recorded"` for the entity's entire life.

**`start_execution` requires its parent analysis to already be `active`.** The instruction's own Repositories list places `Start execution` directly between `Activate analysis` and `Deprecate analysis` — read literally, an analysis not yet vetted (`created`/`registered`) or already retired (`deprecated`/`archived`) should not gain new executions.

**`record_result` requires its parent execution to have already reached a terminal run-state (`completed` or `failed`).** The instruction's own Repositories list places `Record result` after `Complete execution`/`Fail execution` — read literally, the same discipline `alpha_discovery` (M35) and `decision_engine` (M38) each applied to their own ops-list ordering — since a result is what a finished execution produced, not something attachable mid-run.

**No operation in this milestone is identity-gated — a disclosed absence, the second milestone in this arc with this property, after `research_orchestrator` (M36).** None of `Analysis`'s five statuses or `AnalysisExecution`'s four represents a human-gated business verdict (an "approval"/"acceptance"); every transition here records a technical lifecycle state or run outcome, not a decision requiring a named approver.

**References are opaque, cross-module, never dereferenced — eight documented modules, with no companion "kind" field to validate against.** `KNOWN_REFERENCE_MODULES` documents the instruction's own References list (`market_universe`, `research_registry`, `research_orchestrator`, `alpha_discovery`, `decision_engine`, `portfolio_intelligence`, `strategy_evolution`, `validation_evidence_engine`) purely as documentation of what `dataset_reference`/`result_reference` might point into — mirroring `portfolio_intelligence.KNOWN_REFERENCE_KINDS`'s (M37) identical "no field exists to validate this against" precedent, since neither `AnalysisExecution` nor `AnalysisResult` carries a dedicated "source module" field the way `decision_engine.DecisionEvidence.source_module` did.

## Decision

### Module, schema, and import contract

Add `aurum_core.analytics` — new schema `analytics`, new least-privilege role `aurum_analytics` (`SELECT, INSERT` only). **Imports `common` only, directly** — the same strictest-leaf contract every module since `research_scheduler` already has.

### Data model (insert-only/append-only throughout, docs/02 P-06)

- `analyses` — one immutable row per analysis: `analysis_id`, `analysis_name`, `analysis_type`, `version` (`str`, caller-supplied, never auto-incremented — no version-bump operation exists this milestone), `notes` (nullable), `created_at`. Never updated. `status` is not a column — resolved from `analysis_events`.
- `analysis_events` — a generic, append-only, `kind`-discriminated log, shared by analysis-, execution-, and result-level events.
- `analysis_executions` — one immutable row per execution: `execution_id`, `analysis_id` (validated to exist), `execution_identifier` (open, non-unique label), `dataset_reference` (opaque, never dereferenced), `started_at`. Never updated. `status`/`completed_at` are not columns — resolved from `analysis_events`, filtered by `execution_id`, plus the parent's own `ARCHIVED` sweep.
- `analysis_results` — one immutable row per result: `result_id`, `execution_id` (validated to exist), `result_type`, `result_reference` (opaque, never dereferenced), `created_at`. Never updated. `status` is event-sourced from a single `RESULT_RECORDED` event, fixed at `"recorded"`.

### Lifecycle

```
# Analysis
created    -> {registered, archived}
registered -> {active, archived}
active     -> {deprecated, archived}
deprecated -> {archived}
archived   -> {}                          # terminal

# Execution
created    -> {running, archived}         # documented only -- never actually produced (see Context)
running    -> {completed, failed, archived}
completed  -> {archived}
failed     -> {archived}
archived   -> {}                          # terminal
```

`archived` (Analysis) reachable from every non-terminal status via the same single `archive_analysis()`. Nine event kinds, all named by the instruction itself, zero additive kinds needed — the tenth consecutive milestone with this property.

### Result status (closed, single-value, no lifecycle diagram of its own)

```python
ResultStatus = Literal["recorded"]
```

Fixed for the entity's entire life, event-sourced from a single `RESULT_RECORDED` event.

### Module split (mirrors every prior module in this arc)

`analyses.py` reaches only the first status (`create_analysis` → `created`, always registers, no gate). `executions.py` owns `start_execution` (validates `analysis_id` exists and is `active`; the sole creation-and-first-transition entry point — see Context). `results.py` owns `record_result` (validates `execution_id` exists; legal only when the execution has reached `completed` or `failed`). `monitoring.py` owns every Analysis-level transition after creation (`register_analysis`, `activate_analysis`, `deprecate_analysis`, `archive_analysis`) plus Execution progression (`complete_execution`, `fail_execution`) and read-only summaries (`summarize_monitoring`).

### Explicitly out of scope (restated from the instruction, binding)

Correlation, cointegration, lead/lag, PCA, mutual information, regime detection, clustering, machine learning, AI, trading logic, portfolio optimisation.

## Consequences

1. **No additive event kind was needed — the tenth consecutive milestone with zero additive kinds**, and the second milestone in this arc (after `research_orchestrator`, M36) needing no cross-entity dual-role logic at all for its primary entity's own progression.
2. **`AnalysisExecution` is the first secondary entity in this arc with no separate creation operation or `created_at` field** — `start_execution` both creates the row and fires the first event in one call, so `Execution`'s own documented `created` status is never actually produced through the public API.
3. **`AnalysisExecution` is swept to `archived` by the parent's own `ARCHIVED` event, regardless of prior status (including `running`); `AnalysisResult` is never swept** — the third consecutive milestone with this exact asymmetry (after `portfolio_intelligence`/M37 and `decision_engine`/M38), forced by the identical missing-dedicated-event signal each time.
4. **`AnalysisResult.status` is fixed at `"recorded"`** — mirrors `decision_engine.DecisionEvidence`'s (M38) precedent exactly.
5. **`start_execution` requires the parent analysis to already be `active`; `record_result` requires the parent execution to already be `completed` or `failed`** — both read literally from the instruction's own Repositories ordering.
6. **No operation in this milestone is identity-gated** — a disclosed absence, the second milestone in this arc (after M36) with this property.
7. **`analysis_id`/`execution_id` are validated to exist on their respective child entities (intra-context); `dataset_reference`/`result_reference` remain opaque, never dereferenced.** `KNOWN_REFERENCE_MODULES` (eight values, matching the instruction's own References list) and `KNOWN_ANALYSIS_TYPES` (seven values, matching the instruction's own Objective-section examples) are both documentation only, never validation gates.
8. **Zero changes to any existing module.** `analytics` imports only `common`; no existing module imports it back — including `feature_mining`, `execution_analysis`, and every `*.metrics` module, despite the conceptual proximity disclosed above.

## Verification

Full suite (black, ruff, mypy strict, import-linter, tests) is run and reported in the Milestone 39 completion report. No commit is made until the user requests one.
