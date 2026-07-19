# /docs/59-cointegration-analysis-engine.md

# Project Aurum — Cointegration Analysis Engine (Milestone 41)

| Field | Value |
|---|---|
| Document ID | DOC-59 |
| Status | APPROVED-DRAFT (new, Milestone 41; ADR-0043) |
| Module home | `aurum_core.analytics.cointegration`; **extends** the existing `analytics` schema/role (Milestone 39/40) — no new bounded context |
| Amends | `docs/03` §2/§3 (`analytics` extension note); `docs/41` §11 (M41 marked built, extends M39/M40); `docs/58` (this document supersedes nothing there, purely additive) |

---

## 1. Purpose and Honesty Statement

The Cointegration Analysis Engine is Aurum's second genuine quantitative analysis capability, and the first to test a *long-run equilibrium* relationship rather than a contemporaneous one. It implements a real, deterministic Engle–Granger two-step test and a real, deterministic standalone Residual Stationarity Assessment (both built on a shared Dickey–Fuller regression statistic), with critical values and p-values derived from seeded Monte Carlo simulation of each test's own null distribution rather than a hardcoded table. It computes no trading strategy, no mean-reversion trading signal, no signal generation, no portfolio optimisation, no AI/ML output, no order execution, and no market prediction — `CointegrationResult` is statistical evidence about the sample supplied, not a recommendation.

**Not a duplicate of `relationship_discovery`'s `CointegrationTest` Protocol** (Milestone 27, which named the Protocol with zero implementation and deliberately deferred the real algorithm). This module is that deferred algorithm, but implemented independently inside `analytics.cointegration` — no import path exists between the two modules, and `relationship_discovery.CointegrationTest` remains unfulfilled exactly as ADR-0029 left it.

**Not a duplicate of `analytics.correlation`** (Milestone 40) either, despite living in the same schema and following the same subpackage shape. Correlation measures contemporaneous co-movement; cointegration measures whether a linear combination of two non-stationary series is itself stationary (a shared long-run equilibrium). `cointegration/statistics.py` reimplements its own `mean`, paired-series cleaning, and OLS sums from scratch rather than importing `correlation/statistics.py` — the platform's established "no shared statistics helper" convention, extended here to hold between sibling subpackages of the same module. See ADR-0043 Context for the full disclosure.

## 2. Scope and Non-Goals

**In scope**: Engle–Granger two-step cointegration test (OLS regression + Dickey–Fuller statistic on the residuals); standalone Residual Stationarity Assessment (Dickey–Fuller statistic on a caller-supplied series directly); seeded Monte Carlo null-distribution simulation for critical values and p-values; a bootstrap confidence interval for the Engle–Granger cointegrating coefficient; a `CointegrationAnalysis` registry with its own five-state lifecycle; a `CointegrationResult` per computation; a `CointegrationHistory` supersession-lineage record (including whether the boolean verdict itself flipped); monitoring queries.

**Explicitly out of scope**: trading strategies, mean reversion trading, signal generation, portfolio optimisation, machine learning, AI, order execution, market prediction. This module never fetches or owns market data — every input series is caller-supplied, and `dataset_reference_a`/`dataset_reference_b` are opaque labels only, exactly as `analytics.correlation` established.

**Framework-ready, not implemented this milestone**: the Phillips–Ouliaris test. It is a named `Protocol` (`PhillipsOuliarisTest`) and a valid, closed `CointegrationMethod` value, but has zero concrete implementation — invoking it raises a clear, disclosed error.

## 3. Vocabulary

### 3.1 Cointegration method (closed — mirrors `CorrelationMethod`'s own precedent)

```python
CointegrationMethod = Literal["engle_granger", "residual_stationarity", "phillips_ouliaris"]
```

Closed because this field drives dispatch to real (or, for `phillips_ouliaris`, disclosed-absent) code. A future implementation of `phillips_ouliaris` is a strictly additive change (fill in the dispatch entry; the `Literal` member and `Protocol` already exist), satisfying "architecture must allow future cointegration methods" without weakening this milestone's own validation (ADR-0043 Context).

### 3.2 Cointegration Analysis statuses (closed)

`pending`, `running`, `completed`, `superseded`, `archived` — a strictly linear chain, structurally identical to `CorrelationAnalysis`'s own Milestone 40 lifecycle. `superseded` is sticky and is reached only as a side effect of a *second-or-later* `run_cointegration_analysis` call against the same `cointegration_analysis_id`.

### 3.3 Event kinds (ADR-invented — no Events section given this milestone)

`COINTEGRATION_ANALYSIS_CREATED`, `COINTEGRATION_RUN_STARTED`, `COINTEGRATION_RUN_COMPLETED`, `COINTEGRATION_SUPERSEDED`, `COINTEGRATION_ANALYSIS_ARCHIVED` (ADR-0043 Context/Decision).

### 3.4 Numerical parameters (plain hardcoded defaults, mirrors `CorrelationParameters`)

```python
@dataclass(frozen=True, slots=True, kw_only=True)
class CointegrationParameters:
    null_simulations: int = 200
    bootstrap_resamples: int = 200
    confidence_level: Decimal = Decimal("0.95")
    significance_level: Decimal = Decimal("0.05")
    seed: int = 1337
```

## 4. Data Model

### 4.1 `cointegration_analyses` (insert-only)

`cointegration_analysis_id` (PK), `analysis_id` (validated to exist against `analytics.analyses`; not unique), `cointegration_method`, `dataset_reference_a`, `dataset_reference_b` (nullable — absent for `residual_stationarity`, which takes one series), `created_at`. Never updated. `status` is not a column — resolved from `cointegration_events` via the same monotonic-status-index technique `CorrelationAnalysis` established.

### 4.2 `cointegration_events` (append-only, `kind`-discriminated, its own dedicated log)

`id`, `cointegration_analysis_id`, `kind`, `payload`, `recorded_at`. Deliberately separate from `analysis_events` and `correlation_events`.

### 4.3 `cointegration_results` (insert-only identity row, no lifecycle diagram of its own)

`cointegration_result_id` (PK), `cointegration_analysis_id` (validated to exist), `test_method`, `test_statistic`, `p_value`, `critical_value_1pct`, `critical_value_5pct`, `critical_value_10pct`, `cointegration_detected` (bool), `confidence_interval_lower`, `confidence_interval_upper`, `confidence_level` (all three nullable — populated only for `engle_granger`), `sample_size`, `analysis_version` (denormalized snapshot), `execution_reference` (validated to exist against `analytics.analysis_executions`), `created_at`. Never updated.

### 4.4 `cointegration_history` (insert-only identity row, no lifecycle diagram of its own)

`history_id` (PK), `cointegration_analysis_id` (validated to exist), `previous_result_id`, `new_result_id` (both validated to exist), `previous_test_statistic`, `new_test_statistic` (denormalized), `previous_cointegration_detected`, `new_cointegration_detected` (denormalized booleans — lets "did the verdict flip" be answered without recomputing anything, a genuine extension beyond `CorrelationHistory`'s own shape), `superseded_at`. Never updated.

## 5. Lifecycle and Pipeline

### 5.1 States and legal transitions

```
pending    -> {running, archived}
running    -> {completed, archived}
completed  -> {superseded, archived}
superseded -> {archived}
archived   -> {}
```

`archived` reachable from every non-terminal status via the same single `archive_cointegration_analysis()`.

### 5.2 Running a cointegration analysis — creation, re-run, supersession

```
run_cointegration_analysis(analysis_id, cointegration_method, series_a,
                            series_b, dataset_reference_a,
                            dataset_reference_b, params=CointegrationParameters(), ...)
    -> validates analysis_id exists
    -> validates cointegration_method != "phillips_ouliaris" (disclosed
       NotImplementedError -- Protocol exists, no dispatch entry)
    -> validates series_b/dataset_reference_b supplied iff
       cointegration_method == "engle_granger"; both must be None for
       "residual_stationarity"
    -> validates inputs (listwise deletion of paired None values where
       applicable, minimum observation count, non-constant series,
       non-degenerate regression) -- raises ValueError before any row
       is written on any failure
    -> if cointegration_analysis_id not supplied: creates a new
       CointegrationAnalysis (status "pending" -> "running" ->
       "completed" within this one call, mirroring run_correlation's
       own "no separate create step" precedent)
    -> if cointegration_analysis_id supplied and already exists: this
       is a re-run -- computes a fresh CointegrationResult, links the
       previous result via a new CointegrationHistory row (denormalizing
       both sides' own cointegration_detected boolean), and -- only on
       the FIRST such re-run -- advances completed -> superseded
    -> internally: analytics.executions.start_execution(...) ->
       compute test statistic (OLS + Dickey-Fuller, engle_granger only
       has the OLS step) -> simulate null distribution (Monte Carlo,
       seeded) -> derive critical values/p-value/cointegration_detected
       -> (engle_granger only) bootstrap CI for beta ->
       analytics.monitoring.complete_execution(...) ->
       analytics.repository.insert_result(...) (generic AnalysisResult,
       result_type="cointegration") -> repository
       .insert_cointegration_result(...) (specific)
```

### 5.3 Monitoring-driven progression

| Operation | Legal from | Effect |
|---|---|---|
| `archive_cointegration_analysis` | any non-terminal | →`archived`; requires a `reason` |

No other direct monitoring-driven transition exists this milestone — every other status change is reached only through `run_cointegration_analysis` itself (§5.2).

## 6. References (opaque, never dereferenced)

`dataset_reference_a`/`dataset_reference_b` (on `CointegrationAnalysis`) are the opaque references this milestone provides — never validated to exist, never dereferenced, never used to fetch data. The caller always supplies the actual numeric series directly.

## 7. Repository Operations

**CointegrationAnalysis**: `run_cointegration_analysis` (creation and re-run), `get_cointegration_analysis_row`, `assemble_cointegration_analysis`, `list_cointegration_analyses_by_method`, `list_cointegration_analyses_by_dataset`.

**CointegrationResult**: `get_cointegration_result_row`, `assemble_cointegration_result`, `list_latest_cointegration_result`, `list_historical_cointegration_results`, `list_strongest_cointegration_relationships` (orders by `|test_statistic|`, mirrors `list_strongest_correlations`).

**CointegrationHistory**: `list_cointegration_history`, `compute_cointegration_stability` (stdev of a `CointegrationAnalysis`'s own `test_statistic` history, mirrors `compute_correlation_stability`), `compute_result_evolution` (ordered `(test_statistic, created_at)` pairs, mirrors `compute_coefficient_evolution`), `compute_cointegration_persistence` (fraction/count of a `CointegrationAnalysis`'s own historical results with `cointegration_detected=True` — a genuinely new metric this milestone, no Milestone 40 equivalent).

## 8. Monitoring Queries

Strongest equilibrium relationships (`list_strongest_cointegration_relationships(limit)`, ordered by `|test_statistic|`), cointegration by asset pair (`list_cointegration_analyses_by_dataset`), cointegration by analysis (`list_historical_cointegration_results`), historical stability (`compute_cointegration_stability`), cointegration persistence (`compute_cointegration_persistence`), result evolution over time (`compute_result_evolution`), analysis history (`list_historical_cointegration_results`), superseded/archived analyses (status filters on `list_cointegration_analyses_by_method`/`list_cointegration_analyses_by_dataset`).

## 9. Numerical Algorithms

### 9.1 OLS regression (Engle–Granger step one)

```
beta  = Σ(x_i - x̄)(y_i - ȳ) / Σ(x_i - x̄)²
alpha = ȳ - beta · x̄
u_t   = y_t - alpha - beta · x_t          # residual series
```

Raises `ValueError` if the regressor series has zero variance.

### 9.2 Dickey–Fuller statistic (shared by Engle–Granger step two and standalone Residual Stationarity Assessment)

```
Δu_t   = rho · u_{t-1} + eps_t             # regression through the origin, no lag terms
rho_hat = Σ(u_{t-1} · Δu_t) / Σ(u_{t-1}²)
s²      = Σ(eps_hat²) / (T - 2)
SE(rho_hat) = sqrt(s² / Σ(u_{t-1}²))
tau     = rho_hat / SE(rho_hat)
```

Non-augmented (no lagged-difference terms, no automatic lag-order selection) — a disclosed scope simplification (ADR-0043 Context). Raises `ValueError` if `Σ(u_{t-1}²)` is zero (a degenerate, non-varying residual series).

### 9.3 Null-distribution simulation (seeded Monte Carlo — critical values and p-value)

For `engle_granger`: simulate two *independent* Rademacher (±1) random walks of the observed sample's own length (`common.rng.SeededRng`, `params.seed`), run §9.1 + §9.2 on the simulated pair (the spurious-regression null), and record the resulting `tau_sim`. Repeat `params.null_simulations` times.

For `residual_stationarity`: simulate a single Rademacher (±1) random walk of the observed sample's own length, run §9.2 directly on it (the plain unit-root null, no regression step). Repeat `params.null_simulations` times.

```
critical_value_1pct/5pct/10pct = empirical 1%/5%/10% percentiles of the simulated tau_sim distribution
p_value = (count of simulated tau_sim <= observed tau) / null_simulations
cointegration_detected = p_value < params.significance_level
```

Rademacher innovations (not Gaussian) keep every simulated value Decimal-only — no float-to-Decimal Gaussian sampling primitive exists in `common.rng.SeededRng`, and Dickey–Fuller-type statistics are asymptotically invariant to the exact innovation distribution's shape given finite variance (functional CLT), so this substitution is numerically sound, not a shortcut (ADR-0043 Context).

### 9.4 Confidence interval (seeded bootstrap resampling — Engle–Granger only)

Resample paired `(x_i, y_i)` observations with replacement (`SeededRng`) `params.bootstrap_resamples` times, recompute `beta` (§9.1) on each resample, sort, and read the `α/2`/`1-α/2` percentile-indexed bounds where `α = 1 - params.confidence_level`. `None` for `residual_stationarity` (no regression step) and `phillips_ouliaris` (never invoked).

### 9.5 Input validation (reject, never silently substitute)

1. `cointegration_method == "phillips_ouliaris"` is rejected immediately (disclosed, zero implementation).
2. `series_b`/`dataset_reference_b` required iff `cointegration_method == "engle_granger"`; both must be `None` for `residual_stationarity`.
3. Listwise deletion (where two series are involved): drop any index where either series is `None`; equal length required before deletion.
4. Minimum observation count: at least 4 raw points (enough for a first-stage OLS plus at least 2 residual differences).
5. Non-zero variance required in the regressor series (`engle_granger`) and in the tested series/residuals (`residual_stationarity`, and the OLS residuals for `engle_granger`).

Every failure raises `ValueError` (or, for `phillips_ouliaris`, `NotImplementedError`) immediately; no `Analysis`/`Execution`/`Result` row is ever written for a rejected request.

## 10. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller] -->|analysis_id, method, series_a, series_b, refs| RUN[cointegration/runner.py\nrun_cointegration_analysis]
    RUN -->|validates + reuses| MEXE[analytics.executions.start_execution]
    RUN -->|validates + reuses| MMON[analytics.monitoring.complete_execution]
    RUN -->|reuses| MRES[analytics.repository.insert_result]
    RUN --> STATS[cointegration/statistics.py\nOLS / Dickey-Fuller\nMonte Carlo null simulation / bootstrap CI]
    RUN --> CREPO[cointegration/repository.py]
    CREPO --> DB[(analytics schema)]
    CREPO --> CEVENTS[cointegration/events.py]
    CEVENTS --> DB
    MON[cointegration/monitoring.py\narchive_cointegration_analysis] --> CREPO
```

## 11. Sequence Diagram — first run then re-run (supersession)

```mermaid
sequenceDiagram
    participant C as Caller
    participant R as runner.py
    participant M39 as analytics (M39)
    participant Repo as cointegration/repository.py

    C->>R: run_cointegration_analysis(analysis_id, "engle_granger", series_a, series_b)
    R->>R: validate inputs (reject if invalid)
    R->>M39: start_execution(...)
    R->>R: OLS regression -> Dickey-Fuller statistic -> Monte Carlo null simulation -> bootstrap CI
    R->>M39: complete_execution(...)
    R->>M39: insert_result(result_type="cointegration")
    R->>Repo: insert_cointegration_analysis (pending->running->completed) + insert_cointegration_result
    Repo-->>C: CointegrationResult (first run)

    C->>R: run_cointegration_analysis(analysis_id, "engle_granger", newer_series_a, newer_series_b, cointegration_analysis_id=...)
    R->>M39: start_execution / complete_execution / insert_result (new execution)
    R->>Repo: insert_cointegration_result (new) + insert_cointegration_history (links previous -> new, denormalizes both verdicts)
    Note over R,Repo: completed -> superseded (first re-run only)
    Repo-->>C: CointegrationResult (second run)
```

## 12. Cointegration Analysis Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> pending: COINTEGRATION_ANALYSIS_CREATED
    pending --> running: COINTEGRATION_RUN_STARTED
    running --> completed: COINTEGRATION_RUN_COMPLETED
    completed --> superseded: COINTEGRATION_SUPERSEDED (first re-run)
    pending --> archived: COINTEGRATION_ANALYSIS_ARCHIVED
    running --> archived: COINTEGRATION_ANALYSIS_ARCHIVED
    completed --> archived: COINTEGRATION_ANALYSIS_ARCHIVED
    superseded --> archived: COINTEGRATION_ANALYSIS_ARCHIVED
    archived --> [*]
```

## 13. Import Contract

Unchanged from Milestone 39/40: `analytics` (including this new `cointegration` subpackage) may import `common` only. No new import-linter contract is needed — the existing `analytics` contract already covers `aurum_core.analytics.cointegration`.

## 14. Statistical Limitations (required disclosure)

Cointegration evidence is a statement about the *sample supplied*, not a guarantee of future equilibrium persistence — mirrors `analytics.correlation`'s own "correlation never implies causation" disclosure, adapted here to a stronger and more commonly misunderstood claim: a statistically detected cointegrating relationship can still break down out-of-sample (regime change, structural break), and this module makes no claim, forecast, or recommendation about whether it will. The Dickey–Fuller regression implemented is the non-augmented form (§9.2) — a small-sample or highly autocorrelated series may warrant a lagged/augmented variant this milestone does not provide (ADR-0043 Context, disclosed scope boundary). Critical values and p-values are simulated fresh per request at the sample's own size (§9.3) rather than read from a fixed table — deterministic and reproducible under a fixed seed, but not identical to any published MacKinnon table value.

## 15. Testing and Verification

Unit tests cover: OLS regression correctness against known worked examples; Dickey–Fuller statistic correctness; Engle–Granger end-to-end against at least one known-cointegrated and one known-non-cointegrated synthetic pair; standalone Residual Stationarity Assessment against a known-stationary and a known-non-stationary series; `phillips_ouliaris` rejection (disclosed `NotImplementedError`); missing-value/listwise-deletion handling; constant-series and degenerate-regression rejection; minimum-observation-count rejection; `series_b` presence/absence validation per method; Monte Carlo null-simulation determinism (same seed → same critical values/p-value); the two-walk-vs-single-walk null distinction (`engle_granger`'s simulated critical values are more negative/stricter than `residual_stationarity`'s, for matched sample sizes — a genuine econometric property, asserted directly); bootstrap CI determinism and `None`-for-non-`engle_granger` behaviour; state-machine legality (every legal/illegal transition, the sticky-superseded behaviour, archival); repository operations (duplicate protection, validated foreign keys); `CointegrationHistory`'s verdict-flip denormalization; monitoring queries including `compute_cointegration_persistence`; schema/role grants; migration idempotency; and a structural no-circular-import proof (unchanged from Milestone 39/40, since no new import contract exists). Target: ≥190 deterministic tests.

## 16. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0043` (extends the `analytics` schema) | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New `cointegration_analyses` register (this doc) | Legality unit tests |
| §9 Algorithms | — | Numerical correctness/accuracy unit tests, worked-example smoke tests |
| §7 Repository | — | Query unit tests |

---
*End of DOC-59.*
