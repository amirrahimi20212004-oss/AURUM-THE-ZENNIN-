# ADR-0044 — Lead/Lag Analysis Engine (Milestone 42)

| Field | Value |
|---|---|
| ADR ID | ADR-0044 |
| Status | **Approved** |
| Date | 2026-07-19 |
| Amends | `docs/03-system-architecture.md` §2/§3 (`analytics` extension, no new module row); `docs/41-self-improving-research-operating-system.md` §11 (M42 marked built, extends M39/M40/M41) |
| Creates | `docs/60-lead-lag-analysis-engine.md`; `aurum_core.analytics.lead_lag` (new subpackage, same schema `analytics`, same role `aurum_analytics` — **no new bounded context**) |
| Concerns | Milestone 42, exactly the scope the instruction approved — no Granger causality, no ML/AI, no trading strategies, no portfolio optimisation, no signal generation, no market prediction |

## Context

**Why lead/lag differs from correlation and cointegration, and why temporal ordering is the one genuinely new ingredient.** Correlation (Milestone 40) measures contemporaneous co-movement; cointegration (Milestone 41) measures a shared long-run equilibrium. Neither says anything about *which series moves first*. Lead/lag analysis introduces a third, orthogonal question: does a change in series A at time `t` help explain a change in series B at time `t+k` for some non-zero `k`? This is the first milestone in the `analytics` arc where the direction of time itself is a first-class output (`lead_asset`/`lag_asset`/`best_lag`), not merely an ordering convention over already-computed numbers. Two series can be strongly correlated with no lead/lag structure at all (`best_lag = 0`), or weakly correlated contemporaneously while showing strong lagged co-movement — the two questions are genuinely different and this module answers the second one only.

**Extends `aurum_core.analytics` a third time — still no new bounded context.** Mirrors `analytics.correlation`'s (M40) and `analytics.cointegration`'s (M41) own precedent exactly: same schema `analytics`, same role `aurum_analytics`, same common-only import contract (no new import-linter contract). `lead_lag_analyses`/`lead_lag_events`/`lead_lag_results`/`lead_lag_history` are new tables in the same schema. M39's, M40's, and M41's own files are extended by addition only, never modified.

**Independently reimplemented, not imported, from either sibling subpackage.** `lead_lag/statistics.py` does not import `correlation/statistics.py` or `cointegration/statistics.py` — it reimplements its own `mean` and its own Pearson correlation from scratch. This continues the platform-wide "no shared statistics helper, every module reimplements locally" convention M41's own ADR confirmed holds even between sibling subpackages of the same module.

**Why Cross-Correlation Function, Lag Sweep Analysis, and Maximum Correlation Lag Detection are not three numerically distinct algorithms, and why that is disclosed rather than papered over.** All three named methods reduce to the same underlying primitive: compute the Pearson correlation between series A and series B shifted by `k` steps, for a range of candidate lags `k`, then identify the lag with the strongest correlation. The three methods differ only in **which lags are searched** and **what is reported**, not in the correlation formula itself:

- `cross_correlation` searches the full bidirectional window `k ∈ [-max_lag, +max_lag]` and reports the single strongest lag found anywhere in that window — the caller has no prior hypothesis about which series leads.
- `lag_sweep` searches only the directional window `k ∈ [0, +max_lag]` — the caller already hypothesizes series A leads (or is indifferent to the reverse direction) and wants a narrower, one-sided search.
- `max_correlation_lag` runs the identical bidirectional sweep `cross_correlation` runs and reports the same result — it exists as a separately named, closed-vocabulary value because the instruction's own Supported Methods list names it separately, but it performs no numerically distinct computation. This is disclosed here explicitly, in the same spirit as Milestone 39's disclosure that `analytics` itself "implements no statistical algorithm" and Milestone 41's disclosure that the basic (non-augmented) Dickey–Fuller regression is a scope simplification — naming a method separately in an instruction does not obligate inventing separate math for it when none exists or is asked for.

This is a real, load-bearing distinction between `cross_correlation`/`max_correlation_lag` (bidirectional, direction-agnostic) and `lag_sweep` (directional, direction-assumed) — not a cosmetic three-way alias — while being honest that the third named value adds no third algorithm.

**Why the lag/lead sign convention is fixed and documented, not left implicit.** For lag `k ≥ 0`, `CCF(k)` correlates `series_a[t]` with `series_b[t+k]` — a strong correlation here means series A's current value predicts series B's value `k` steps in the future, i.e. **series A leads series B**. For `k < 0`, the roles invert: `series_b[t]` is compared against `series_a[t-k]`, so a strong correlation means **series B leads series A**. `best_lag = 0` (or a tie at magnitude zero) is treated as no detected lead/lag — `lead_asset`/`lag_asset` default to `dataset_reference_a`/`dataset_reference_b` respectively in that case, an arbitrary but deterministic and disclosed tie convention (mirrors the platform's general discipline of deterministic tie-breaking, e.g. `analytics.cointegration`'s own empirical-percentile indexing). Ties in `|correlation|` across candidate lags are broken by preferring the smallest `|k|`, then the lower signed `k` — a total, deterministic order, never an unspecified "first found."

**Why statistical significance is a seeded permutation-test p-value and the confidence interval is seeded bootstrap resampling — both computed on the specific paired subset used at the best lag, not the full, un-lagged series.** This directly extends `analytics.correlation`'s own resolution (itself extending `discovery.validation.run_permutation_test`/`research.robustness.bootstrap_confidence_interval`) of the platform's now three-times-confirmed finding: no `erf`, inverse-normal-CDF, Student's-t, or hyperbolic-trig implementation exists anywhere in this codebase, so no p-value or confidence interval may be computed via a closed-form formula. Both routines are independently reimplemented here (not imported from `analytics.correlation`) and are seeded via `common.rng.SeededRng`, the platform's only sanctioned randomness source — exactly reproducible given the same seed and trial count. The permutation test shuffles the lagged pairing itself (not the original, un-shifted series), since the null hypothesis under test is specifically "no association at this lag," not "no association at any lag."

**Why a full Cross-Correlation Function curve is not a persisted field on `LeadLagResult`.** The instruction's own Outputs list is a closed, specific set (Analysis Method, Lead Asset, Lag Asset, Best Lag, Correlation at Best Lag, Statistical Significance, Sample Size, Confidence Interval, Analysis Version, Execution Reference) — it does not name a persisted lag-by-lag correlation array. Persisting one would be scope creep beyond the instruction's own Outputs contract. Instead, `lead_lag.statistics.compute_cross_correlation_function` is a pure, directly-callable function (no database access) that any caller holding the original series can invoke again to inspect the full curve — mirroring `analytics.correlation`'s own precedent, where Pearson/Spearman/Kendall's formulas are directly callable primitives, not persisted per-call artifacts. The "Correlation by lag" monitoring query named in the instruction's own Monitoring section is satisfied by this callable, not by a database query — a disclosed, deliberate design choice, not an oversight.

**Why missing values, constant series, mismatched lengths, insufficient observations, and invalid lag ranges are all rejected via `ValueError` before any row is written.** Mirrors `analytics.correlation`/`analytics.cointegration`'s identical, already-proven discipline: listwise deletion for missing values (applied to the two raw, un-shifted series — a disclosed simplification that mildly compresses the time axis across any deleted gap, the same caveat `analytics.correlation`'s own listwise deletion already carries, now made relevant to a temporally-ordered computation for the first time), equal-length validation before deletion, a minimum-observations floor derived directly from `max_lag` (`len(cleaned) ≥ max_lag + 2`, so even the most extreme requested lag still leaves at least two paired points — the concrete rule an "invalid lag range" rejection follows from), and a zero-variance rejection for either full cleaned series (mirrors Pearson's own convention, checked once upfront rather than separately at every candidate lag). No `AnalysisExecution`/`AnalysisResult` is ever created for a request that fails these checks.

**Why `LeadLagAnalysis`'s lifecycle, event kinds, and dual-role supersession mechanism are identical in shape to `CorrelationAnalysis`'s and `CointegrationAnalysis`'s.** The instruction's own Lifecycle section draws the identical five-state, strictly linear chain (`Pending→Running→Completed→Superseded→Archived`) Milestones 40 and 41 used, and again provides no Events section of its own. Five event kinds are ADR-invented (`LEAD_LAG_ANALYSIS_CREATED`, `LEAD_LAG_RUN_STARTED`, `LEAD_LAG_RUN_COMPLETED`, `LEAD_LAG_SUPERSEDED`, `LEAD_LAG_ANALYSIS_ARCHIVED`), status is derived via the same monotonic-status-index reduction Milestone 40 introduced (this lifecycle has the same zero-branch shape that technique requires), and `run_lead_lag_analysis` is, like `run_correlation`/`run_cointegration_analysis`, both the creation-and-first-run entry point and the re-run/supersession entry point — a second-or-later call against the same `lead_lag_analysis_id` advances `completed→superseded` (sticky) and records a `LeadLagHistory` link, denormalizing both sides' own `best_lag` and `correlation_at_best_lag` (letting "did the detected lead/lag relationship itself change between runs" be answered without recomputing anything, the same motivation that drove `CointegrationHistory`'s own extension beyond `CorrelationHistory`'s shape).

**Statistical limitations, disclosed per the instruction's own Documentation requirement.** A detected lead/lag relationship is a statement about linear, fixed-lag co-movement in the sample supplied — it is not evidence of causation (the classic "correlation is not causation" caveat, sharpened here: a *lagged* correlation is still not causation, since two series can share a common third driver with different transmission delays and show a spurious lead/lag pattern with no direct causal link at all). This module computes no Granger-causality test (which would test whether A's own past values improve prediction of B *beyond* B's own past, a materially different and stricter question) — Granger causality is named as an explicit future extension, not attempted here. The permutation test and bootstrap resampling assume the underlying lagged pairing is exchangeable/stationary enough for resampling to be meaningful; a strongly trending or regime-switching pair may produce a misleadingly narrow confidence interval or an over-confident p-value, the same disclosed caveat every seeded-resampling routine in this platform already carries.

## Decision

### Module, schema, and import contract (unchanged from Milestone 39/40/41)

Extend `aurum_core.analytics` with a new subpackage `aurum_core.analytics.lead_lag` — **same schema `analytics`, same role `aurum_analytics`, same common-only import contract.** No new migration role, no new import-linter contract.

### Data model (insert-only/append-only throughout, docs/02 P-06)

- `lead_lag_analyses` — `lead_lag_analysis_id`, `analysis_id` (validated against `analytics.analyses`), `lead_lag_method` (closed: `cross_correlation`/`lag_sweep`/`max_correlation_lag`), `dataset_reference_a`, `dataset_reference_b` (both required — unlike `analytics.cointegration`'s optional second reference, lead/lag always needs two series), `created_at`. `status` resolved from `lead_lag_events`.
- `lead_lag_events` — dedicated, append-only, `kind`-discriminated log scoped to `lead_lag_analysis_id` (deliberately separate from `analysis_events`/`correlation_events`/`cointegration_events`).
- `lead_lag_results` — `lead_lag_result_id`, `lead_lag_analysis_id` (validated), `analysis_method`, `lead_asset`, `lag_asset`, `best_lag` (integer, may be negative/zero/positive), `correlation_at_best_lag`, `p_value` (the "Statistical Significance" output), `sample_size`, `confidence_interval_lower`/`upper`/`level` (always populated — every method produces a correlation-at-best-lag value with a well-defined CI, unlike `analytics.cointegration`'s method-dependent nullability), `analysis_version` (denormalized), `execution_reference` (validated against `analytics.analysis_executions`), `created_at`. No status column, no lifecycle diagram of its own.
- `lead_lag_history` — `history_id`, `lead_lag_analysis_id` (validated), `previous_result_id`/`new_result_id` (validated), `previous_best_lag`/`new_best_lag`, `previous_correlation_at_best_lag`/`new_correlation_at_best_lag` (all four denormalized), `superseded_at`. No lifecycle diagram of its own.

### Lifecycle

```
pending    -> {running, archived}
running    -> {completed, archived}
completed  -> {superseded, archived}
superseded -> {archived}
archived   -> {}                          # terminal
```

`archived` reachable from every non-terminal status via a single, ADR-added `archive_lead_lag_analysis()`. Five ADR-invented event kinds. Status derivation is monotonic-index-based (`assemble_lead_lag_analysis`), mirroring Milestone 40/41's identical technique.

### Numerical algorithms (`lead_lag/statistics.py`, pure `Decimal`, no database, no floats)

- `pearson_correlation` (independently reimplemented, mirrors `analytics.correlation.pearson_correlation`).
- `compute_cross_correlation_function` (the CCF primitive: correlation at every lag in a caller-specified range).
- `find_best_lag` (deterministic argmax with the documented tie-break: smallest `|k|`, then lowest signed `k`).
- `permutation_p_value` (seeded permutation test on the paired subset at the best lag).
- `bootstrap_confidence_interval` (seeded bootstrap resampling of the same paired subset).
- `LeadLagParameters` (plain hardcoded dataclass, mirrors `CorrelationParameters`/`CointegrationParameters`): `max_lag: int = 10`, `permutation_trials: int = 200`, `bootstrap_resamples: int = 200`, `confidence_level: Decimal = Decimal("0.95")`, `seed: int = 1337`.
- Missing-value/constant-series/mismatched-length/invalid-lag-range handling as disclosed above.

### Module split

`lead_lag/lifecycle.py`, `lead_lag/statistics.py`, `lead_lag/models.py` (reuses `analytics.models.Base`), `lead_lag/events.py` (reuses `analytics.db.session_scope`), `lead_lag/repository.py`, `lead_lag/runner.py` (`run_lead_lag_analysis`, integrating `analytics.executions.start_execution`/`analytics.monitoring.complete_execution`/`analytics.repository.insert_result`), `lead_lag/monitoring.py` (`archive_lead_lag_analysis` + monitoring queries).

### Explicitly out of scope (restated from the instruction, binding)

Granger causality, transfer entropy, dynamic time warping (all three named only as future extension seams via the closed-but-extensible `LeadLagMethod` vocabulary), machine learning, AI, trading strategies, portfolio optimisation, signal generation, market prediction.

## Consequences

1. **No new bounded context, no new schema, no new role, no new import-linter contract** — purely additive within the existing `analytics` schema/role/contract, the third consecutive milestone with this property.
2. **`cross_correlation`, `lag_sweep`, and `max_correlation_lag` share one underlying CCF computation** — `lag_sweep` genuinely restricts the search to non-negative lags (a real, disclosed algorithmic difference), while `max_correlation_lag` is disclosed as a named alias of `cross_correlation`'s own bidirectional sweep, not a third distinct algorithm.
3. **Statistical significance and confidence interval are computed via seeded permutation testing and bootstrap resampling on the lagged pairing itself** — extends `analytics.correlation`'s identical precedent a second time, independently reimplemented rather than imported.
4. **The lead/lag sign convention (`k ≥ 0` ⇒ series A leads; `k < 0` ⇒ series B leads; tie at magnitude zero ⇒ arbitrary, disclosed default) is fixed and documented** — never left to an unspecified convention.
5. **No full Cross-Correlation Function curve is persisted** — `compute_cross_correlation_function` is a pure, directly-callable primitive satisfying the "Correlation by lag" monitoring requirement without expanding the persisted schema beyond the instruction's own Outputs list.
6. **`LeadLagHistory` denormalizes both sides' own `best_lag` and `correlation_at_best_lag`**, not just one numeric delta — extends `CointegrationHistory`'s own precedent of denormalizing enough state to answer "did the finding itself change" without recomputation.
7. **All mathematically invalid requests are rejected via `ValueError` before any row is written** — no spurious `AnalysisExecution`/`AnalysisResult` from a rejected request.
8. **Zero changes to any existing module**, including `analytics`, `analytics.correlation`, and `analytics.cointegration` themselves (extended by addition, never modified).

## Verification

Full suite (black, ruff, mypy strict, import-linter, tests) is run and reported in the Milestone 42 completion report. No commit is made until the user requests one.
