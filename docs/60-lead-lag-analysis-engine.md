# /docs/60-lead-lag-analysis-engine.md

# Project Aurum — Lead/Lag Analysis Engine (Milestone 42)

| Field | Value |
|---|---|
| Document ID | DOC-60 |
| Status | APPROVED-DRAFT (new, Milestone 42; ADR-0044) |
| Module home | `aurum_core.analytics.lead_lag`; **extends** the existing `analytics` schema/role (Milestone 39/40/41) — no new bounded context |
| Amends | `docs/03` §2/§3 (`analytics` extension note); `docs/41` §11 (M42 marked built, extends M39/M40/M41); `docs/58`/`docs/59` (this document supersedes nothing there, purely additive) |

---

## 1. Purpose and Honesty Statement

The Lead/Lag Analysis Engine determines whether changes in one time series consistently precede changes in another — introducing temporal ordering into Aurum's research for the first time. It implements a real, deterministic Cross-Correlation Function, a directional Lag Sweep Analysis, and Maximum Correlation Lag Detection, with a permutation-test p-value and a bootstrap confidence interval computed on the specific lagged pairing found strongest. It computes no Granger causality, no transfer entropy, no dynamic time warping, no AI/ML output, no trading strategy, no portfolio optimisation, no signal generation, and no market prediction — `LeadLagResult` is statistical evidence about a fixed-lag linear relationship in the sample supplied, not a recommendation.

**Not three independent algorithms.** `cross_correlation`, `lag_sweep`, and `max_correlation_lag` all reduce to the same underlying primitive (Pearson correlation at a candidate lag, swept across a range). `lag_sweep` genuinely restricts the search to non-negative lags (a real algorithmic difference from the other two); `max_correlation_lag` is a disclosed alias of `cross_correlation`'s own bidirectional sweep, not a third distinct computation. See ADR-0044 Context for the full disclosure.

**Not a duplicate of `analytics.correlation` or `analytics.cointegration`** despite living in the same schema and following the same subpackage shape. Correlation measures contemporaneous co-movement; cointegration measures a shared long-run equilibrium; lead/lag measures which series moves first. `lead_lag/statistics.py` reimplements its own `mean` and Pearson correlation from scratch rather than importing either sibling subpackage's own statistics module — the platform's established "no shared statistics helper" convention, now confirmed to hold across three sibling subpackages of the same module.

## 2. Scope and Non-Goals

**In scope**: Cross-Correlation Function (bidirectional lag sweep); Lag Sweep Analysis (directional, non-negative-lag-only sweep); Maximum Correlation Lag Detection (the best lag found by the bidirectional sweep); a seeded permutation-test p-value and seeded bootstrap confidence interval for the correlation at the identified best lag; a `LeadLagAnalysis` registry with its own five-state lifecycle; a `LeadLagResult` per computation; a `LeadLagHistory` supersession-lineage record (denormalizing both the best lag and the correlation at that lag); monitoring queries.

**Explicitly out of scope**: Granger causality, transfer entropy, dynamic time warping (all three named only as future extension seams — the closed `LeadLagMethod` vocabulary can grow additively without changing this milestone's own call sites), machine learning, AI, trading strategies, portfolio optimisation, signal generation, market prediction. This module never fetches or owns market data — every input series is caller-supplied, and `dataset_reference_a`/`dataset_reference_b` are opaque labels only, exactly as `analytics.correlation`/`analytics.cointegration` established.

## 3. Vocabulary

### 3.1 Lead/lag method (closed — mirrors `CorrelationMethod`'s/`CointegrationMethod`'s own precedent)

```python
LeadLagMethod = Literal["cross_correlation", "lag_sweep", "max_correlation_lag"]
```

Closed because this field drives dispatch to real code. A future `granger_causality`/`transfer_entropy`/`dynamic_time_warping` value is a strictly additive change (new `Literal` member + new dispatch entry), satisfying "architecture must allow future additions" without weakening this milestone's own validation (ADR-0044 Context).

### 3.2 Lead/Lag Analysis statuses (closed)

`pending`, `running`, `completed`, `superseded`, `archived` — a strictly linear chain, structurally identical to `CorrelationAnalysis`'s/`CointegrationAnalysis`'s own lifecycle. `superseded` is sticky and is reached only as a side effect of a *second-or-later* `run_lead_lag_analysis` call against the same `lead_lag_analysis_id`.

### 3.3 Event kinds (ADR-invented — no Events section given this milestone)

`LEAD_LAG_ANALYSIS_CREATED`, `LEAD_LAG_RUN_STARTED`, `LEAD_LAG_RUN_COMPLETED`, `LEAD_LAG_SUPERSEDED`, `LEAD_LAG_ANALYSIS_ARCHIVED` (ADR-0044 Context/Decision).

### 3.4 Numerical parameters (plain hardcoded defaults, mirrors `CorrelationParameters`/`CointegrationParameters`)

```python
@dataclass(frozen=True, slots=True, kw_only=True)
class LeadLagParameters:
    max_lag: int = 10
    permutation_trials: int = 200
    bootstrap_resamples: int = 200
    confidence_level: Decimal = Decimal("0.95")
    seed: int = 1337
```

## 4. Data Model

### 4.1 `lead_lag_analyses` (insert-only)

`lead_lag_analysis_id` (PK), `analysis_id` (validated to exist against `analytics.analyses`; not unique), `lead_lag_method`, `dataset_reference_a`, `dataset_reference_b` (both required — lead/lag always needs two series), `created_at`. Never updated. `status` is not a column — resolved from `lead_lag_events` via the same monotonic-status-index technique `CorrelationAnalysis`/`CointegrationAnalysis` established.

### 4.2 `lead_lag_events` (append-only, `kind`-discriminated, its own dedicated log)

`id`, `lead_lag_analysis_id`, `kind`, `payload`, `recorded_at`. Deliberately separate from `analysis_events`/`correlation_events`/`cointegration_events`.

### 4.3 `lead_lag_results` (insert-only identity row, no lifecycle diagram of its own)

`lead_lag_result_id` (PK), `lead_lag_analysis_id` (validated to exist), `analysis_method`, `lead_asset`, `lag_asset`, `best_lag` (integer — may be negative, zero, or positive), `correlation_at_best_lag`, `p_value` (the "Statistical Significance" output), `sample_size`, `confidence_interval_lower`, `confidence_interval_upper`, `confidence_level` (all three always populated — every method produces a well-defined correlation-at-best-lag with a CI), `analysis_version` (denormalized snapshot), `execution_reference` (validated to exist against `analytics.analysis_executions`), `created_at`. Never updated.

### 4.4 `lead_lag_history` (insert-only identity row, no lifecycle diagram of its own)

`history_id` (PK), `lead_lag_analysis_id` (validated to exist), `previous_result_id`, `new_result_id` (both validated to exist), `previous_best_lag`, `new_best_lag`, `previous_correlation_at_best_lag`, `new_correlation_at_best_lag` (all four denormalized — lets "did the detected lead/lag relationship itself change" be answered without recomputing anything, extending `CointegrationHistory`'s own precedent), `superseded_at`. Never updated.

## 5. Lifecycle and Pipeline

### 5.1 States and legal transitions

```
pending    -> {running, archived}
running    -> {completed, archived}
completed  -> {superseded, archived}
superseded -> {archived}
archived   -> {}
```

`archived` reachable from every non-terminal status via the same single `archive_lead_lag_analysis()`.

### 5.2 Running a lead/lag analysis — creation, re-run, supersession

```
run_lead_lag_analysis(analysis_id, lead_lag_method, series_a, series_b,
                       dataset_reference_a, dataset_reference_b,
                       params=LeadLagParameters(), ...)
    -> validates analysis_id exists
    -> validates inputs (listwise deletion of paired None values,
       equal length, non-constant series, minimum observation count
       derived from max_lag) -- raises ValueError before any row is
       written on any failure
    -> computes the Cross-Correlation Function over the method's own
       lag window (bidirectional for cross_correlation/
       max_correlation_lag; non-negative-only for lag_sweep)
    -> selects the best lag (deterministic tie-break: smallest |lag|,
       then lowest signed lag)
    -> computes a seeded permutation-test p-value and a seeded
       bootstrap confidence interval on the paired subset at the best
       lag
    -> if lead_lag_analysis_id not supplied: creates a new
       LeadLagAnalysis (status "pending" -> "running" -> "completed"
       within this one call, mirroring run_correlation's/
       run_cointegration_analysis's own "no separate create step"
       precedent)
    -> if lead_lag_analysis_id supplied and already exists: this is a
       re-run -- computes a fresh LeadLagResult, links the previous
       result via a new LeadLagHistory row (denormalizing both sides'
       own best_lag and correlation_at_best_lag), and -- only on the
       FIRST such re-run -- advances completed -> superseded
    -> internally: analytics.executions.start_execution(...) ->
       compute CCF/best lag/p-value/CI -> analytics.monitoring
       .complete_execution(...) -> analytics.repository.insert_result(...)
       (generic AnalysisResult, result_type="lead_lag") ->
       repository.insert_lead_lag_result(...) (specific)
```

### 5.3 Monitoring-driven progression

| Operation | Legal from | Effect |
|---|---|---|
| `archive_lead_lag_analysis` | any non-terminal | →`archived`; requires a `reason` |

No other direct monitoring-driven transition exists this milestone — every other status change is reached only through `run_lead_lag_analysis` itself (§5.2).

## 6. References (opaque, never dereferenced)

`dataset_reference_a`/`dataset_reference_b` (on `LeadLagAnalysis`) are the opaque references this milestone provides — never validated to exist, never dereferenced, never used to fetch data. The caller always supplies the actual numeric series directly. `lead_asset`/`lag_asset` (on `LeadLagResult`) are copies of whichever of the two references was identified as leading/lagging — also opaque, never dereferenced.

## 7. Repository Operations

**LeadLagAnalysis**: `run_lead_lag_analysis` (creation and re-run), `get_lead_lag_analysis_row`, `assemble_lead_lag_analysis`, `list_lead_lag_analyses_by_method`, `list_lead_lag_analyses_by_dataset`.

**LeadLagResult**: `get_lead_lag_result_row`, `assemble_lead_lag_result`, `get_latest_lead_lag_result`, `list_historical_lead_lag_results`, `list_strongest_leading_relationships` (orders by `|correlation_at_best_lag|` among results with `best_lag > 0`), `list_strongest_lagging_relationships` (orders by `|correlation_at_best_lag|` among results with `best_lag < 0`).

**LeadLagHistory**: `list_lead_lag_history`, `compute_lead_lag_stability` (stdev of a `LeadLagAnalysis`'s own `correlation_at_best_lag` history, mirrors `compute_correlation_stability`), `compute_lag_evolution` (ordered `(best_lag, created_at)` pairs, mirrors `compute_coefficient_evolution` applied to the lag itself rather than a coefficient).

## 8. Monitoring Queries

Strongest leading assets (`list_strongest_leading_relationships(limit)`, `best_lag > 0`), strongest lagging assets (`list_strongest_lagging_relationships(limit)`, `best_lag < 0`), stable lead/lag relationships (`compute_lead_lag_stability`), historical lag evolution (`compute_lag_evolution`), correlation by lag (`lead_lag.statistics.compute_cross_correlation_function`, a pure directly-callable primitive over the original series — not a persisted query, since the instruction's own Outputs list names no persisted lag-by-lag array; ADR-0044 Context), analysis history (`list_historical_lead_lag_results`), superseded/archived analyses (generic `.status` filters on `list_lead_lag_analyses_by_method`/`list_lead_lag_analyses_by_dataset`'s own assembled results, mirrors `analytics.cointegration`'s identical resolution).

## 9. Numerical Algorithms

### 9.1 Cross-Correlation Function

For integer lag `k`:

```
k >= 0:  CCF(k) = pearson_correlation(series_a[0 : n-k], series_b[k : n])
k <  0:  CCF(k) = pearson_correlation(series_a[-k : n], series_b[0 : n+k])
```

`k ≥ 0` correlates `series_a`'s current value against `series_b`'s value `k` steps in the future — a strong correlation means **series A leads series B**. `k < 0` inverts the roles — a strong correlation means **series B leads series A**.

### 9.2 Lag window per method

```
cross_correlation, max_correlation_lag:  k in [-max_lag, +max_lag]   (bidirectional)
lag_sweep:                                k in [0, +max_lag]          (directional only)
```

### 9.3 Best-lag selection (deterministic tie-break)

```
best_lag = argmax over tested k of |CCF(k)|
           ties broken by: smallest |k| first, then lowest signed k
```

`best_lag = 0` (or a tie at magnitude zero) is treated as no detected lead/lag; `lead_asset`/`lag_asset` default to `dataset_reference_a`/`dataset_reference_b` respectively in that case (an arbitrary, disclosed, deterministic default).

### 9.4 P-value (seeded permutation test, on the paired subset at the best lag)

Shuffle the lagged `series_b` slice against the lagged `series_a` slice (`common.rng.SeededRng`, `params.seed`) `params.permutation_trials` times, recompute Pearson correlation on each shuffle, `p_value = (count of |shuffled correlation| >= |correlation_at_best_lag|) / trials`.

### 9.5 Confidence interval (seeded bootstrap resampling, on the same paired subset)

Resample the paired `(x_i, y_i)` observations at the best lag with replacement (`SeededRng`) `params.bootstrap_resamples` times, recompute the correlation on each resample, sort, and read the `α/2`/`1-α/2` percentile-indexed bounds where `α = 1 - params.confidence_level`.

### 9.6 Input validation (reject, never silently substitute)

1. Listwise deletion: drop any index where either raw series is `None` (applied before lagging).
2. Equal length required before deletion.
3. Non-zero variance required in both cleaned series (checked once upfront).
4. `len(cleaned) >= params.max_lag + 2` required — an "invalid lag range" rejection whenever the requested `max_lag` would leave fewer than two paired points even at the most extreme lag.

Every failure raises `ValueError` immediately; no `Analysis`/`Execution`/`Result` row is ever written for a rejected request.

## 10. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller] -->|analysis_id, method, series_a, series_b, refs| RUN[lead_lag/runner.py\nrun_lead_lag_analysis]
    RUN -->|validates + reuses| MEXE[analytics.executions.start_execution]
    RUN -->|validates + reuses| MMON[analytics.monitoring.complete_execution]
    RUN -->|reuses| MRES[analytics.repository.insert_result]
    RUN --> STATS[lead_lag/statistics.py\nCCF / best-lag selection\npermutation p-value / bootstrap CI]
    RUN --> LREPO[lead_lag/repository.py]
    LREPO --> DB[(analytics schema)]
    LREPO --> LEVENTS[lead_lag/events.py]
    LEVENTS --> DB
    MON[lead_lag/monitoring.py\narchive_lead_lag_analysis] --> LREPO
```

## 11. Sequence Diagram — first run then re-run (supersession)

```mermaid
sequenceDiagram
    participant C as Caller
    participant R as runner.py
    participant M39 as analytics (M39)
    participant Repo as lead_lag/repository.py

    C->>R: run_lead_lag_analysis(analysis_id, "cross_correlation", series_a, series_b)
    R->>R: validate inputs (reject if invalid)
    R->>M39: start_execution(...)
    R->>R: compute CCF -> best lag -> permutation p-value -> bootstrap CI
    R->>M39: complete_execution(...)
    R->>M39: insert_result(result_type="lead_lag")
    R->>Repo: insert_lead_lag_analysis (pending->running->completed) + insert_lead_lag_result
    Repo-->>C: LeadLagResult (first run)

    C->>R: run_lead_lag_analysis(analysis_id, "cross_correlation", newer_series_a, newer_series_b, lead_lag_analysis_id=...)
    R->>M39: start_execution / complete_execution / insert_result (new execution)
    R->>Repo: insert_lead_lag_result (new) + insert_lead_lag_history (links previous -> new, denormalizes both lags/coefficients)
    Note over R,Repo: completed -> superseded (first re-run only)
    Repo-->>C: LeadLagResult (second run)
```

## 12. Lead/Lag Analysis Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> pending: LEAD_LAG_ANALYSIS_CREATED
    pending --> running: LEAD_LAG_RUN_STARTED
    running --> completed: LEAD_LAG_RUN_COMPLETED
    completed --> superseded: LEAD_LAG_SUPERSEDED (first re-run)
    pending --> archived: LEAD_LAG_ANALYSIS_ARCHIVED
    running --> archived: LEAD_LAG_ANALYSIS_ARCHIVED
    completed --> archived: LEAD_LAG_ANALYSIS_ARCHIVED
    superseded --> archived: LEAD_LAG_ANALYSIS_ARCHIVED
    archived --> [*]
```

## 13. Import Contract

Unchanged from Milestone 39/40/41: `analytics` (including this new `lead_lag` subpackage) may import `common` only. No new import-linter contract is needed — the existing `analytics` contract already covers `aurum_core.analytics.lead_lag`.

## 14. Statistical Limitations (required disclosure)

A detected lead/lag relationship is a statement about linear, fixed-lag co-movement in the sample supplied — it is not evidence of causation. A lagged correlation is a *weaker*, not stronger, causal claim than a contemporaneous one: two series can share a common third driver with different transmission delays and show a spurious lead/lag pattern with no direct causal link at all. This module computes no Granger-causality test (a materially stricter question: does A's own past improve prediction of B *beyond* B's own past) — Granger causality, transfer entropy, and dynamic time warping are named future extensions, not attempted here. The permutation test and bootstrap resampling assume the lagged pairing is exchangeable/stationary enough for resampling to be meaningful; a strongly trending or regime-switching pair may produce a misleadingly narrow confidence interval or an over-confident p-value, the same disclosed caveat every seeded-resampling routine in this platform already carries.

## 15. Testing and Verification

Unit tests cover: Pearson correlation correctness (independently reimplemented); Cross-Correlation Function correctness against known worked examples (a series and its own known-shifted copy correctly identifies the shift as the best lag); Lag Sweep Analysis correctly restricting to non-negative lags; Maximum Correlation Lag Detection agreeing with `cross_correlation`'s own result; the deterministic tie-break rule; the lead/lag sign convention (a leading series correctly reported as `lead_asset`); zero-lag (contemporaneous) relationships; missing-value/listwise-deletion handling; constant-series rejection; mismatched-length rejection; invalid-lag-range rejection (`max_lag` too large for the sample size); permutation p-value and bootstrap CI determinism (same seed → same result); state-machine legality (every legal/illegal transition, the sticky-superseded behaviour, archival); repository operations (duplicate protection, validated foreign keys, strongest-leading/lagging ordering); `LeadLagHistory`'s denormalized-lag-and-coefficient tracking; monitoring queries including `compute_lead_lag_stability`/`compute_lag_evolution`; schema/role grants; migration idempotency; and a structural no-circular-import proof (unchanged from Milestone 39/40/41, since no new import contract exists). Target: ≥200 deterministic tests.

## 16. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0044` (extends the `analytics` schema) | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New `lead_lag_analyses` register (this doc) | Legality unit tests |
| §9 Algorithms | — | Numerical correctness/accuracy unit tests, worked-example smoke tests |
| §7 Repository | — | Query unit tests |

---
*End of DOC-60.*
