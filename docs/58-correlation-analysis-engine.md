# /docs/58-correlation-analysis-engine.md

# Project Aurum — Correlation Analysis Engine (Milestone 40)

| Field | Value |
|---|---|
| Document ID | DOC-58 |
| Status | APPROVED-DRAFT (new, Milestone 40; ADR-0042) |
| Module home | `aurum_core.analytics.correlation`; **extends** the existing `analytics` schema/role (Milestone 39) — no new bounded context |
| Amends | `docs/03` §2/§3 (`analytics` extension note); `docs/41` §11 (M40 marked built, extends M39); `docs/57` (this document supersedes nothing there, purely additive) |

---

## 1. Purpose and Honesty Statement

The Correlation Analysis Engine is Aurum's first genuine quantitative analysis capability: deterministic Pearson, Spearman rank, and Kendall tau-b correlation, with a permutation-test p-value and a bootstrap confidence interval, plugged into the Analytics Framework (Milestone 39). Unlike Milestone 39 itself, this milestone performs real mathematical computation — but nothing beyond correlation. It computes no cointegration, lead/lag, regression, PCA, mutual information, machine learning, trading, or portfolio-optimisation output.

**Not a duplicate of `relationship_discovery`** (Milestone 27, which already implements real Pearson/Spearman formulas as part of a six-state relationship-lifecycle research object with a deliberately unscored significance test). This module independently reimplements the same coefficient formulas — no import exists between the two modules — but produces a single, versioned, auditable `CorrelationResult` with a real p-value and confidence interval, owned by the generic Analysis/Execution/Result framework rather than a bespoke relationship lifecycle. See ADR-0042 Context for the full disclosure.

## 2. Scope and Non-Goals

**In scope**: Pearson, Spearman rank, and Kendall tau-b correlation coefficients; a permutation-test p-value; a bootstrap confidence interval; a `CorrelationAnalysis` registry with its own five-state lifecycle; a `CorrelationResult` per computation; a `CorrelationHistory` supersession-lineage record; monitoring queries.

**Explicitly out of scope**: cointegration, lead/lag, regression, PCA, mutual information, machine learning, trading logic, portfolio optimisation. This module never fetches or owns market data — every input series is caller-supplied, and `dataset_reference_a`/`dataset_reference_b` are opaque labels only.

## 3. Vocabulary

### 3.1 Correlation method (closed — the one closed-vocabulary field in this arc's usual "open type" convention)

```python
CorrelationMethod = Literal["pearson", "spearman", "kendall_tau"]
```

Closed because this field drives dispatch to real, implemented code — accepting an arbitrary open string would silently no-op on an unimplemented method rather than reject it. A future fourth method is a strictly additive change (new `Literal` member + new dispatch entry), satisfying "architecture must allow future correlation methods" without weakening this milestone's own validation (ADR-0042 Context).

### 3.2 Correlation Analysis statuses (closed)

`pending`, `running`, `completed`, `superseded`, `archived` — a strictly linear chain (no `OR` branch), mirroring `analytics.Analysis`'s own Milestone 39 precedent. `superseded` is sticky (no edge back to `completed`) and is reached only as a side effect of a *second-or-later* `run_correlation` call against the same `correlation_analysis_id` (ADR-0042 Context/Consequences item 6).

### 3.3 Event kinds (ADR-invented — no Events section given this milestone)

`CORRELATION_ANALYSIS_CREATED`, `CORRELATION_RUN_STARTED`, `CORRELATION_RUN_COMPLETED`, `CORRELATION_SUPERSEDED`, `CORRELATION_ANALYSIS_ARCHIVED` (ADR-0042 Context/Consequences item 5).

### 3.4 Numerical parameters (plain hardcoded defaults, not routed through `registry.parameters` — mirrors `relationship_discovery.ValidationParameters`)

```python
@dataclass(frozen=True, slots=True, kw_only=True)
class CorrelationParameters:
    permutation_trials: int = 200
    bootstrap_resamples: int = 200
    confidence_level: Decimal = Decimal("0.95")
    seed: int = 1337
```

## 4. Data Model

### 4.1 `correlation_analyses` (insert-only)

`correlation_analysis_id` (PK), `analysis_id` (validated to exist against `analytics.analyses`; not unique), `correlation_method`, `dataset_reference_a`, `dataset_reference_b` (both opaque), `created_at`. Never updated. `status` is not a column — resolved from `correlation_events`.

### 4.2 `correlation_events` (append-only, `kind`-discriminated, its own dedicated log)

`id`, `correlation_analysis_id`, `kind`, `payload`, `recorded_at`. Deliberately separate from `analytics.analysis_events` (ADR-0042 Context/Consequences item 4).

### 4.3 `correlation_results` (insert-only identity row, no lifecycle diagram of its own)

`correlation_result_id` (PK), `correlation_analysis_id` (validated to exist), `correlation_method`, `correlation_coefficient`, `p_value`, `sample_size`, `confidence_interval_lower`, `confidence_interval_upper`, `confidence_level`, `analysis_version` (denormalized snapshot), `execution_reference` (validated to exist against `analytics.analysis_executions`), `created_at`. Never updated.

### 4.4 `correlation_history` (insert-only identity row, no lifecycle diagram of its own)

`history_id` (PK), `correlation_analysis_id` (validated to exist), `previous_result_id`, `new_result_id` (both validated to exist), `previous_coefficient`, `new_coefficient` (denormalized), `superseded_at`. Never updated.

## 5. Lifecycle and Pipeline

### 5.1 States and legal transitions

```
pending    -> {running, archived}
running    -> {completed, archived}
completed  -> {superseded, archived}
superseded -> {archived}
archived   -> {}
```

`archived` reachable from every non-terminal status via the same single `archive_correlation_analysis()`.

### 5.2 Running a correlation — creation, re-run, supersession

```
run_correlation(analysis_id, correlation_method, series_a, series_b,
                 dataset_reference_a, dataset_reference_b, params=CorrelationParameters(), ...)
    -> validates analysis_id exists
    -> validates inputs (listwise deletion of paired None values, equal
       length, >=2 remaining points, non-zero variance) -- raises
       ValueError before any row is written on any failure
    -> if correlation_analysis_id not supplied: creates a new
       CorrelationAnalysis (status "pending" -> "running" -> "completed"
       within this one call, mirroring analytics.executions
       .start_execution's own "no separate create step" precedent)
    -> if correlation_analysis_id supplied and already exists: this is a
       re-run -- computes a fresh CorrelationResult, links the previous
       result via a new CorrelationHistory row, and -- only on the
       FIRST such re-run -- advances completed -> superseded
    -> internally: analytics.executions.start_execution(...) ->
       compute coefficients/p-value/CI -> analytics.monitoring
       .complete_execution(...) -> analytics.repository.insert_result(...)
       (generic AnalysisResult, result_type="correlation") ->
       repository.insert_correlation_result(...) (specific)
```

### 5.3 Monitoring-driven progression

| Operation | Legal from | Effect |
|---|---|---|
| `archive_correlation_analysis` | any non-terminal | →`archived`; requires a `reason` |

No other direct monitoring-driven transition exists this milestone — every other status change is reached only through `run_correlation` itself (§5.2).

## 6. References (opaque, never dereferenced)

`dataset_reference_a`/`dataset_reference_b` (on `CorrelationAnalysis`) are the opaque references this milestone provides — never validated to exist, never dereferenced, never used to fetch data. The caller always supplies the actual numeric series directly.

## 7. Repository Operations

**CorrelationAnalysis**: `run_correlation` (creation and re-run), `get_correlation_analysis_row`, `assemble_correlation_analysis`, `list_correlation_analyses_by_method`, `list_correlation_analyses_by_dataset`.

**CorrelationResult**: `get_correlation_result_row`, `assemble_correlation_result`, `list_latest_correlation_result`, `list_historical_correlation_results`, `list_strongest_correlations`, `list_weakest_correlations`.

**CorrelationHistory**: `list_correlation_history`, `compute_correlation_stability`, `compute_coefficient_evolution`.

## 8. Monitoring Queries

Highest absolute correlations (`list_strongest_correlations(limit)`), correlations by asset (`list_correlation_analyses_by_dataset`), correlations by analysis (`list_historical_correlation_results`), correlation stability (`compute_correlation_stability`, stdev of a `CorrelationAnalysis`'s own result history), historical coefficient evolution (`compute_coefficient_evolution`, ordered `(coefficient, created_at)` pairs), correlation changes over time (`list_correlation_history`, walks the supersession chain, reporting each delta).

## 9. Numerical Algorithms

### 9.1 Pearson correlation

```
r = Σ(x_i - x̄)(y_i - ȳ) / sqrt(Σ(x_i - x̄)² · Σ(y_i - ȳ)²)
```

Raises `ValueError` if either series has zero variance (mirrors `relationship_discovery.pearson_correlation`).

### 9.2 Spearman rank correlation

Pearson-of-ranks: average-rank tie handling (1-indexed), then Pearson on the two rank sequences.

### 9.3 Kendall's tau-b

Exhaustive `O(n²)` pairwise concordant/discordant/tied counting:

```
tau_b = (concordant - discordant) / sqrt((n0 - n1) · (n0 - n2))
```

where `n0 = n(n-1)/2`, `n1`/`n2` are the tie corrections for series A/B respectively.

### 9.4 P-value (seeded permutation test)

Shuffle series B against series A (`common.rng.SeededRng`, `params.seed`) `params.permutation_trials` times, recompute the same coefficient on each shuffle, `p_value = (count of |shuffled coefficient| >= |observed coefficient|) / trials`.

### 9.5 Confidence interval (seeded bootstrap resampling)

Resample paired `(x_i, y_i)` observations with replacement (`SeededRng`) `params.bootstrap_resamples` times, recompute the coefficient on each resample, sort, and read the `α/2`/`1-α/2` percentile-indexed bounds where `α = 1 - params.confidence_level`.

### 9.6 Input validation (reject, never silently substitute)

1. Listwise deletion: drop any index where either series is `None`.
2. Equal length required before deletion.
3. `>= 2` remaining paired points required after deletion.
4. Non-zero variance required in both series.
5. Kendall's tau-b additionally requires `n0 > n1` and `n0 > n2` (not every value tied).

Every failure raises `ValueError` immediately; no `Analysis`/`Execution`/`Result` row is ever written for a rejected request.

## 10. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller] -->|analysis_id, method, series_a, series_b, refs| RUN[correlation/runner.py\nrun_correlation]
    RUN -->|validates + reuses| MEXE[analytics.executions.start_execution]
    RUN -->|validates + reuses| MMON[analytics.monitoring.complete_execution]
    RUN -->|reuses| MRES[analytics.repository.insert_result]
    RUN --> STATS[correlation/statistics.py\npearson / spearman / kendall_tau\npermutation p-value / bootstrap CI]
    RUN --> CREPO[correlation/repository.py]
    CREPO --> DB[(analytics schema)]
    CREPO --> CEVENTS[correlation/events.py]
    CEVENTS --> DB
    MON[correlation/monitoring.py\narchive_correlation_analysis] --> CREPO
```

## 11. Sequence Diagram — first run then re-run (supersession)

```mermaid
sequenceDiagram
    participant C as Caller
    participant R as runner.py
    participant M39 as analytics (M39)
    participant Repo as correlation/repository.py

    C->>R: run_correlation(analysis_id, "pearson", series_a, series_b)
    R->>R: validate inputs (reject if invalid)
    R->>M39: start_execution(...)
    R->>R: compute coefficient, p-value, CI
    R->>M39: complete_execution(...)
    R->>M39: insert_result(result_type="correlation")
    R->>Repo: insert_correlation_analysis (pending->running->completed) + insert_correlation_result
    Repo-->>C: CorrelationResult (first run)

    C->>R: run_correlation(analysis_id, "pearson", newer_series_a, newer_series_b, correlation_analysis_id=...)
    R->>M39: start_execution / complete_execution / insert_result (new execution)
    R->>Repo: insert_correlation_result (new) + insert_correlation_history (links previous -> new)
    Note over R,Repo: completed -> superseded (first re-run only)
    Repo-->>C: CorrelationResult (second run)
```

## 12. Correlation Analysis Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> pending: CORRELATION_ANALYSIS_CREATED
    pending --> running: CORRELATION_RUN_STARTED
    running --> completed: CORRELATION_RUN_COMPLETED
    completed --> superseded: CORRELATION_SUPERSEDED (first re-run)
    pending --> archived: CORRELATION_ANALYSIS_ARCHIVED
    running --> archived: CORRELATION_ANALYSIS_ARCHIVED
    completed --> archived: CORRELATION_ANALYSIS_ARCHIVED
    superseded --> archived: CORRELATION_ANALYSIS_ARCHIVED
    archived --> [*]
```

## 13. Import Contract

Unchanged from Milestone 39: `analytics` (including this new `correlation` subpackage) may import `common` only. No new import-linter contract is needed — the existing `analytics` contract already covers `aurum_core.analytics.correlation`.

## 14. Testing and Verification

Unit tests cover: Pearson/Spearman/Kendall correctness against known worked examples, missing-value handling (listwise deletion), constant-series rejection, degenerate-input rejection (empty, single-point, unequal-length), different-sample-size rejection, invalid-method rejection, permutation p-value determinism (same seed → same result), bootstrap CI determinism and bounds sanity (`lower <= coefficient <= upper` is *not* guaranteed and not asserted — a bootstrap CI is a distribution over resampled coefficients, not a claim about the point estimate's own location within it), state-machine legality (every legal/illegal transition, the sticky-superseded behaviour, archival), repository operations (duplicate protection, validated foreign keys), monitoring queries, schema/role grants, migration idempotency, and a structural no-circular-import proof (unchanged from Milestone 39, since no new import contract exists).

## 15. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0042` (extends the `analytics` schema) | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New `correlation_analyses` register (this doc) | Legality unit tests |
| §9 Algorithms | — | Numerical correctness/accuracy unit tests |
| §7 Repository | — | Query unit tests |

---
*End of DOC-58.*
