analytics.lead_lag — the Lead/Lag Analysis Engine: a real, deterministic Cross-Correlation Function, directional Lag Sweep Analysis, and Maximum Correlation Lag Detection, extending the Analytics Framework (Milestone 42; ADR-0044; `docs/60`). **Extends** `aurum_core.analytics` (Milestone 39) a third time — no new bounded context: same schema `analytics`, same role `aurum_analytics`, same common-only import contract. **Not Granger causality, transfer entropy, dynamic time warping, AI/ML, trading strategies, portfolio optimisation, signal generation, or market prediction.**

## Status (Milestone 42 — Lead/Lag Analysis Engine)

`analytics.lead_lag` is new this milestone. `aurum_core.analytics`'s own Milestone 39 files, `analytics.correlation`'s own Milestone 40 files, and `analytics.cointegration`'s own Milestone 41 files are extended by addition only — none is modified.

- **Introduces temporal ordering into this arc for the first time**: unlike correlation (contemporaneous) or cointegration (long-run equilibrium), lead/lag asks which series moves first. A fixed, documented sign convention resolves direction: `lag ≥ 0` ⇒ series A leads series B; `lag < 0` ⇒ series B leads series A; ties broken deterministically (smallest `|lag|`, then lowest signed `lag`).
- **Not three independent algorithms** — `cross_correlation`, `lag_sweep`, and `max_correlation_lag` all reduce to the same Cross-Correlation Function primitive. `lag_sweep` genuinely restricts the search to non-negative lags (a real algorithmic difference); `max_correlation_lag` is disclosed as a named alias of `cross_correlation`'s own bidirectional sweep, not a third distinct computation. See ADR-0044 Context.
- **Three new entities**: `LeadLagAnalysis` (lifecycle-bearing, five states, strictly linear — same shape as `CorrelationAnalysis`/`CointegrationAnalysis`, needing the same monotonic-index status derivation) plus `LeadLagResult` and `LeadLagHistory` (neither with a lifecycle of its own). `LeadLagHistory` denormalizes both sides' own `best_lag` and `correlation_at_best_lag`, not just one numeric delta.
- **`run_lead_lag_analysis` is the sole write operation** — both the creation-and-first-run entry point and the re-run entry point. A second-or-later call against the same `lead_lag_analysis_id` advances `completed` → `superseded` (sticky, no edge back) and records a `LeadLagHistory` link.
- **No closed-form special function is used anywhere** — statistical significance is a seeded permutation-test p-value and the confidence interval is seeded bootstrap resampling, both computed on the paired subset at the identified best lag, extending `analytics.correlation`'s identical resolution a second time (independently reimplemented, no cross-import).
- **No full Cross-Correlation Function curve is persisted** — `compute_cross_correlation_function` is a pure, directly-callable primitive satisfying the "Correlation by lag" monitoring requirement without expanding the persisted schema beyond the instruction's own Outputs list.
- **Every mathematically invalid request is rejected via `ValueError` before any row is written** — missing values via listwise deletion (`clean_paired_series`); constant series (`is_constant_series`); mismatched lengths; invalid lag ranges (`max_lag` too large for the sample size) all raise immediately. No spurious `AnalysisExecution`/`AnalysisResult` is ever created for a rejected request.
- **`LeadLagAnalysis` owns a dedicated `lead_lag_events` log**, not a reuse of `analysis_events`/`correlation_events`/`cointegration_events`.
- **Five event kinds are ADR-invented** (`LEAD_LAG_ANALYSIS_CREATED`, `LEAD_LAG_RUN_STARTED`, `LEAD_LAG_RUN_COMPLETED`, `LEAD_LAG_SUPERSEDED`, `LEAD_LAG_ANALYSIS_ARCHIVED`) — mirrors `analytics.correlation`/`analytics.cointegration`'s identical gap.
- **`statistics.py`**: `pearson_correlation`, `shift_pair`, `compute_cross_correlation_function`, `find_best_lag`, `permutation_p_value`, `bootstrap_confidence_interval`, `clean_paired_series`, `is_constant_series`, `LeadLagParameters` (plain hardcoded defaults: max lag 10, 200 permutation trials, 200 bootstrap resamples, 95% confidence level, seed 1337).
- **`models.py`** reuses `analytics.models.Base` directly — `LeadLagAnalysisRow`/`LeadLagEventRow`/`LeadLagResultRow`/`LeadLagHistoryRow`, all insert-only.
- **`runner.py`**: `run_lead_lag_analysis`, integrating `analytics.executions.start_execution`/`analytics.monitoring.complete_execution`/`analytics.repository.insert_result` directly.
- **`monitoring.py`**: `archive_lead_lag_analysis` (ADR-added universal escape hatch), `compute_lead_lag_stability`, `compute_lag_evolution`.
- **`repository.py`**: query functions for latest/historical/strongest-leading/strongest-lagging lead/lag relationships, by method, by dataset, and the supersession-history chain.

See the Milestone 42 completion report (root `README.md`) for the full file-by-file summary.

### Local setup

No new environment variable — reuses `AURUM_ANALYTICS_DATABASE_URL` (Milestone 39) directly, since this is the same schema/role. `statistics.py` is pure, in-memory — no database connection needed to use it directly.
