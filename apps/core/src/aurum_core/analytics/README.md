analytics — the Analytics Framework foundation: deterministic infrastructure for how analytical models are registered, versioned, executed, monitored, and referenced (Milestone 39; ADR-0041; `docs/57`). Owns schema `analytics`. **Implements no statistical algorithm — not correlation, not cointegration, not lead/lag, not PCA, not mutual information, not regime detection, not clustering, not machine learning, not AI, not trading logic, not portfolio optimisation.** It imports nothing beyond `common` — the same strictest-leaf import contract every module since `research_scheduler` already has.

## Status (Milestone 39 — Analytics Framework foundation)

`analytics` is new this milestone.

- **Not a duplicate of `feature_mining`** (Milestone 21, thirty real computed quantitative features), **`execution_analysis`** (Milestone 19, a real six-step cost-attribution waterfall), or any independently-reimplemented **`*.metrics`** module (`research`/`edge`/`paper`/`discovery`) — every one of those computes real numbers today; this module computes nothing. Every future statistical engine (Correlation, Cointegration, Lead/Lag, Regime Detection, Mutual Information, PCA, Clustering) will use this framework to register itself, track its runs, and publish its results. See ADR-0041 Context for the full disclosure.
- **Three entities**: `Analysis` (lifecycle-bearing, five states, strictly linear — the first lifecycle in this arc with no `OR` branch anywhere in its own diagram) plus `AnalysisExecution` and `AnalysisResult`.
- **`Analysis` needs no cross-entity dual-role event at all** — every one of its five statuses has its own dedicated named event, the second milestone in this arc (after `research_orchestrator`, M36) with that property, unlike `portfolio_intelligence`/`decision_engine`'s own middle-status gaps.
- **`AnalysisExecution` is the first secondary entity in this arc with no separate creation operation or `created_at` field of its own** — `start_execution` both inserts the row and fires `EXECUTION_STARTED` in the same call, `started_at` doubling as the row's own creation timestamp. Its own documented `created` status is consequently never actually produced through the public API.
- **`AnalysisArchived` sweeps every execution under that analysis to `archived`, regardless of prior status (including `running`), but never sweeps results** — the third consecutive milestone with this exact asymmetry (after `portfolio_intelligence`/M37 and `decision_engine`/M38), forced by the identical missing-dedicated-event signal each time.
- **`AnalysisResult.status` is fixed at `"recorded"`** — mirrors `decision_engine.DecisionEvidence`'s (M38) precedent exactly; no lifecycle diagram of its own.
- **`start_execution` requires the parent analysis to be `active`**; **`record_result` requires the parent execution to already be `completed` or `failed`** — both read literally from the instruction's own Repositories ordering.
- **`lifecycle.py`**: three closed vocabularies (`AnalysisStatus`, `ExecutionStatus`, `ResultStatus` — a single-value `Literal["recorded"]`) each with an explicit legal-transitions table and a shared `LifecycleError`. `archived` (Analysis) reachable from every non-terminal status via the same single `archive_analysis()`.
- **No operation in this milestone is identity-gated** — a disclosed absence, the second milestone in this arc (after M36) with this property.
- **`models.py`, `db.py`**: `AnalysisRow` (insert-only) + `AnalysisEventRow` (append-only, `kind`-discriminated, shared by analysis-, execution-, and result-level events) + `AnalysisExecutionRow`/`AnalysisResultRow` (insert-only identity rows) + engine/session.
- **`events.py`**: the low-level `record_event`/`list_events_for_analysis` primitives, plus the nine named domain-event dataclasses.
- **`repository.py`**: `Analysis`/`AnalysisExecution`/`AnalysisResult` — the assembled read models. Query functions: `list_active_analyses`, `list_deprecated_analyses`, `list_archived_analyses`, `list_executions_by_analysis`, `list_executions_by_status`, `list_failed_executions`, `list_latest_executions`, `list_results_by_analysis`, `list_results_by_execution`.
- **`analyses.py`**: `create_analysis` (reaches only `created` — always registers, no gate).
- **`executions.py`**: `start_execution` (validates `analysis_id` exists and is `active`; the sole creation-and-first-transition entry point).
- **`results.py`**: `record_result` (validates `execution_id` exists and has reached `completed`/`failed`).
- **`monitoring.py`**: `register_analysis`, `activate_analysis`, `deprecate_analysis`, `archive_analysis` (requires a `reason`), `complete_execution`, `fail_execution` (requires a `reason`), `summarize_monitoring`.

**Future integration** (`docs/57` §8): the seven `KNOWN_ANALYSIS_TYPES` (`correlation`/`cointegration`/`lead_lag`/`regime_detection`/`mutual_information`/`pca`/`clustering`) are each named future engines that will plug into this framework wholesale; the eight `KNOWN_REFERENCE_MODULES` document what `dataset_reference`/`result_reference` might point into — none of this is wired up yet.

See the Milestone 39 completion report (root `README.md`) for the full file-by-file summary.

### Local setup

Requires `AURUM_ANALYTICS_DATABASE_URL` (defaults to the `aurum_analytics` role). `lifecycle.py`/`classification.py` are pure, in-memory — no database connection needed to use either directly.
