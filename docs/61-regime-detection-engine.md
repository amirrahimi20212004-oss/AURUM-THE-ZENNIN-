# /docs/61-regime-detection-engine.md

# Project Aurum — Regime Detection Engine (Milestone 43)

| Field | Value |
|---|---|
| Document ID | DOC-61 |
| Status | APPROVED-DRAFT (new, Milestone 43; ADR-0045) |
| Module home | `aurum_core.analytics.regime`; **extends** the existing `analytics` schema/role (Milestone 39/40/41/42) — no new bounded context |
| Amends | `docs/03` §2/§3 (`analytics` extension note); `docs/41` §11 (M43 marked built, extends M39/M40/M41/M42); `docs/58`-`docs/60` (this document supersedes nothing there, purely additive) |

---

## 1. Purpose and Honesty Statement

The Regime Detection Engine classifies market environments using deterministic statistical methods, identifying persistent market states and detecting transitions between them. It implements real, deterministic Volatility/Trend/Momentum Regime Detection, a composite Market State Classification, and Regime Transition Detection. It computes no Hidden Markov Model, no Bayesian switching model, no neural network, no ML/AI output, no trading strategy, no portfolio optimisation, and no order execution — `RegimeResult` is a deterministic classification of the sample supplied, not a recommendation.

**Not a duplicate of `intelligence.RegimeEngine`** (Milestone 3/9, the real live/backtest classifier feeding `pipeline`/`strategies` via `aurum_contracts.RegimeRecord` and ADR-0002's own ten-regime, two-tier taxonomy). This module is a completely independent, common-only capability with its own six-value classification vocabulary, never imported by nor importing `intelligence`, never feeding the live pipeline. See ADR-0045 Context for the full disclosure.

**Not three-plus-two independent algorithms.** `volatility_regime_detection`/`trend_regime_detection`/`momentum_regime_detection` are genuinely distinct, single-dimension procedures. `market_state_classification` runs all three underlying statistics through one composite decision tree; `regime_transition_detection` is disclosed as a named alias of that same composite tree, not a sixth invented algorithm. See ADR-0045 Context.

## 2. Scope and Non-Goals

**In scope**: Volatility Regime Detection, Trend Regime Detection, Momentum Regime Detection, Market State Classification, Regime Transition Detection; a `RegimeAnalysis` registry with its own five-state lifecycle; a `RegimeResult` per computation; a `RegimeHistory` supersession-lineage record (denormalizing both the classification and confidence); monitoring queries including regime duration and transition frequency.

**Explicitly out of scope**: Hidden Markov Models, Bayesian switching models, deep learning classifiers (all three named only as future extension seams via the closed-but-additive `RegimeMethod` vocabulary), machine learning, AI, neural networks, trading strategies, portfolio optimisation, order execution. This module never fetches or owns market data — every input series is caller-supplied, and `dataset_reference` is an opaque label only, exactly as `analytics.correlation`/`.cointegration`/`.lead_lag` established.

## 3. Vocabulary

### 3.1 Regime method (closed — mirrors `LeadLagMethod`'s own precedent)

```python
RegimeMethod = Literal[
    "volatility_regime_detection",
    "trend_regime_detection",
    "momentum_regime_detection",
    "market_state_classification",
    "regime_transition_detection",
]
```

Closed because this field drives dispatch to real code. A future `hidden_markov_model`/`bayesian_switching_model`/`deep_learning_classifier` value is a strictly additive change (new `Literal` member + new dispatch entry), satisfying "architecture must allow future additions" without weakening this milestone's own validation (ADR-0045 Context).

### 3.2 Regime classification (closed — the six supported regimes)

```python
RegimeClassification = Literal[
    "trending",
    "range_bound",
    "high_volatility",
    "low_volatility",
    "momentum_expansion",
    "momentum_contraction",
]
```

Closed for the identical reason `RegimeMethod` is: a caller-facing classification vocabulary a future method must extend additively, never silently reinterpret.

### 3.3 Regime Analysis statuses (closed)

`pending`, `running`, `completed`, `superseded`, `archived` — a strictly linear chain, structurally identical to `CorrelationAnalysis`'s/`CointegrationAnalysis`'s/`LeadLagAnalysis`'s own lifecycle. `superseded` is sticky and is reached only as a side effect of a *second-or-later* `run_regime_analysis` call against the same `regime_analysis_id`.

### 3.4 Event kinds (ADR-invented — no Events section given this milestone)

`REGIME_ANALYSIS_CREATED`, `REGIME_RUN_STARTED`, `REGIME_RUN_COMPLETED`, `REGIME_SUPERSEDED`, `REGIME_ANALYSIS_ARCHIVED` (ADR-0045 Context/Decision).

### 3.5 Numerical parameters (plain hardcoded defaults, mirrors `LeadLagParameters`)

```python
@dataclass(frozen=True, slots=True, kw_only=True)
class RegimeParameters:
    volatility_threshold: Decimal = Decimal("0.02")
    trend_threshold: Decimal = Decimal("0.1")
    min_observations: int = 10
```

## 4. Data Model

### 4.1 `regime_analyses` (insert-only)

`regime_analysis_id` (PK), `analysis_id` (validated to exist against `analytics.analyses`; not unique), `regime_method`, `dataset_reference` (single — regime detection classifies one series' own state, not a pairwise relationship), `created_at`. Never updated. `status` is not a column — resolved from `regime_events` via the same monotonic-status-index technique `CorrelationAnalysis`/`CointegrationAnalysis`/`LeadLagAnalysis` established.

### 4.2 `regime_events` (append-only, `kind`-discriminated, its own dedicated log)

`id`, `regime_analysis_id`, `kind`, `payload`, `recorded_at`. Deliberately separate from `analysis_events`/`correlation_events`/`cointegration_events`/`lead_lag_events`.

### 4.3 `regime_results` (insert-only identity row, no lifecycle diagram of its own)

`regime_result_id` (PK), `regime_analysis_id` (validated to exist), `analysis_method`, `regime_classification`, `confidence`, `transition_detected` (bool), `transition_strength`, `sample_size`, `analysis_version` (denormalized snapshot), `execution_reference` (validated to exist against `analytics.analysis_executions`), `created_at`. Never updated.

### 4.4 `regime_history` (insert-only identity row, no lifecycle diagram of its own)

`history_id` (PK), `regime_analysis_id` (validated to exist), `previous_result_id`, `new_result_id` (both validated to exist), `previous_regime_classification`, `new_regime_classification`, `previous_confidence`, `new_confidence` (all four denormalized — lets "did the regime itself change, and by how much" be answered without recomputing anything, extending `CointegrationHistory`/`LeadLagHistory`'s own precedent), `superseded_at`. Never updated.

## 5. Lifecycle and Pipeline

### 5.1 States and legal transitions

```
pending    -> {running, archived}
running    -> {completed, archived}
completed  -> {superseded, archived}
superseded -> {archived}
archived   -> {}
```

`archived` reachable from every non-terminal status via the same single `archive_regime_analysis()`.

### 5.2 Running a regime analysis — creation, re-run, supersession

```
run_regime_analysis(analysis_id, regime_method, series, dataset_reference,
                     params=RegimeParameters(), ...)
    -> validates analysis_id exists
    -> validates inputs (listwise deletion of None values, minimum
       observation count, non-constant series) -- raises ValueError
       before any row is written on any failure
    -> classifies the cleaned series via the requested method's own
       decision procedure, producing (regime_classification, confidence)
    -> if regime_analysis_id not supplied: creates a new RegimeAnalysis
       (status "pending" -> "running" -> "completed" within this one
       call, mirroring run_correlation's/run_cointegration_analysis's/
       run_lead_lag_analysis's own "no separate create step" precedent)
    -> if regime_analysis_id supplied and already exists: this is a
       re-run -- transition_detected/transition_strength are computed
       by comparing this run's (classification, confidence) against the
       PREVIOUS run's own -- a fresh RegimeResult is linked to the
       previous one via a new RegimeHistory row (denormalizing both
       sides' own classification and confidence), and -- only on the
       FIRST such re-run -- advances completed -> superseded
    -> internally: analytics.executions.start_execution(...) ->
       classify -> analytics.monitoring.complete_execution(...) ->
       analytics.repository.insert_result(...) (generic AnalysisResult,
       result_type="regime") -> repository.insert_regime_result(...)
       (specific)
```

### 5.3 Monitoring-driven progression

| Operation | Legal from | Effect |
|---|---|---|
| `archive_regime_analysis` | any non-terminal | →`archived`; requires a `reason` |

No other direct monitoring-driven transition exists this milestone — every other status change is reached only through `run_regime_analysis` itself (§5.2).

## 6. References (opaque, never dereferenced)

`dataset_reference` (on `RegimeAnalysis`) is the opaque reference this milestone provides — never validated to exist, never dereferenced, never used to fetch data. The caller always supplies the actual numeric series directly.

## 7. Repository Operations

**RegimeAnalysis**: `run_regime_analysis` (creation and re-run), `get_regime_analysis_row`, `assemble_regime_analysis`, `list_regime_analyses_by_method`, `list_regime_analyses_by_dataset`.

**RegimeResult**: `get_regime_result_row`, `assemble_regime_result`, `get_latest_regime_result`, `list_historical_regime_results`, `compute_regime_duration` (the current, most recent regime's own run-count and start timestamp).

**RegimeHistory**: `list_regime_history`.

## 8. Monitoring Queries

Current regime (`get_latest_regime_result`), historical regimes (`list_historical_regime_results`), regime transitions (`list_regime_history`), longest regime duration (`compute_longest_regime_duration`, the longest consecutive same-classification streak across a `RegimeAnalysis`'s own full history), most frequent regime (`compute_most_frequent_regime`, the mode of all historical classifications, ties broken by lowest classification label alphabetically), transition frequency (`compute_transition_frequency`, the fraction of `RegimeHistory` rows where the classification actually changed), analysis history (`list_historical_regime_results`), archived analyses (generic `.status` filter on `list_regime_analyses_by_method`/`list_regime_analyses_by_dataset`'s own assembled results, mirrors `analytics.cointegration`/`.lead_lag`'s identical resolution).

## 9. Numerical Algorithms

### 9.1 Shared building blocks

```
mean(series), stdev(series)          # sample stdev, ddof=1
compute_returns(series)              # simple returns: (p_t - p_{t-1}) / p_{t-1}
is_constant_series(series)
clean_series(series)                 # listwise deletion of None
```

Independently reimplemented — no cross-import from `analytics.correlation`/`.cointegration`/`.lead_lag`'s own statistics modules, continuing the platform's "no shared statistics helper" convention across a fourth sibling subpackage.

### 9.2 Volatility Regime Detection

```
volatility = stdev(compute_returns(series))
classification = "high_volatility" if volatility > volatility_threshold else "low_volatility"
confidence = min(1, |volatility - volatility_threshold| / volatility_threshold)
```

### 9.3 Trend Regime Detection

```
slope = OLS slope of series against its own time index [0, 1, ..., n-1]
normalized_slope = slope * n / mean(series)     # scale-free, "total % move" measure
classification = "trending" if |normalized_slope| > trend_threshold else "range_bound"
confidence = min(1, ||normalized_slope| - trend_threshold| / trend_threshold)
```

Raises `ValueError` if `mean(series) == 0` (a degenerate price series).

### 9.4 Momentum Regime Detection

```
returns = compute_returns(series)
first_half, second_half = returns split at floor(len(returns)/2)
ratio = mean(|second_half|) / mean(|first_half|)
classification = "momentum_expansion" if ratio > 1 else "momentum_contraction"
confidence = min(1, |ratio - 1|)
```

A tie at `ratio == 1` resolves to `momentum_contraction` — a deterministic, disclosed convention (mirrors `analytics.lead_lag`'s own zero-lag tie-break disclosure). Raises `ValueError` if the first half's mean absolute return is zero.

### 9.5 Market State Classification (composite, all six labels reachable)

Computes all three statistics above, then applies one priority-ordered decision tree:

```
1. |normalized_slope| > trend_threshold          -> "trending"
2. volatility > volatility_threshold              -> "high_volatility"
3. volatility < volatility_threshold / 2           -> "low_volatility"
4. momentum ratio > 1.1                            -> "momentum_expansion"
5. momentum ratio < 0.9                            -> "momentum_contraction"
6. otherwise                                       -> "range_bound"
```

`confidence` is the confidence formula of whichever branch fired; for the `range_bound` residual default, `confidence = 1 - max(three normalized distances)`, clamped to `[0, 1]`.

### 9.6 Regime Transition Detection

A disclosed alias of §9.5's own composite decision tree (ADR-0045 Context) — chosen because assessing whether a transition occurred is most meaningful against the broadest, six-label classifier.

### 9.7 Transition detection (applies uniformly to every method, on re-run only)

```
transition_detected  = (this_run.regime_classification != previous_run.regime_classification)
transition_strength  = |this_run.confidence - previous_run.confidence|
```

`False`/`0` on a first run (nothing to transition from).

### 9.8 Input validation (reject, never silently substitute)

1. Listwise deletion: drop any index where the series is `None`.
2. `len(cleaned) >= params.min_observations` required (an "insufficient observations" rejection).
3. Non-zero variance required in the cleaned series (a "constant series" rejection, since a constant series is degenerate for every method: zero volatility, zero slope, undefined momentum ratio).

Every failure raises `ValueError` immediately; no `Analysis`/`Execution`/`Result` row is ever written for a rejected request.

## 10. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller] -->|analysis_id, method, series, ref| RUN[regime/runner.py\nrun_regime_analysis]
    RUN -->|validates + reuses| MEXE[analytics.executions.start_execution]
    RUN -->|validates + reuses| MMON[analytics.monitoring.complete_execution]
    RUN -->|reuses| MRES[analytics.repository.insert_result]
    RUN --> STATS[regime/statistics.py\nvolatility / trend / momentum\nmarket state composite]
    RUN --> RREPO[regime/repository.py]
    RREPO --> DB[(analytics schema)]
    RREPO --> REVENTS[regime/events.py]
    REVENTS --> DB
    MON[regime/monitoring.py\narchive_regime_analysis] --> RREPO
```

## 11. Sequence Diagram — first run then re-run (supersession)

```mermaid
sequenceDiagram
    participant C as Caller
    participant R as runner.py
    participant M39 as analytics (M39)
    participant Repo as regime/repository.py

    C->>R: run_regime_analysis(analysis_id, "market_state_classification", series)
    R->>R: validate inputs (reject if invalid)
    R->>M39: start_execution(...)
    R->>R: classify series -> (classification, confidence)
    R->>M39: complete_execution(...)
    R->>M39: insert_result(result_type="regime")
    R->>Repo: insert_regime_analysis (pending->running->completed) + insert_regime_result
    Repo-->>C: RegimeResult (first run, transition_detected=False)

    C->>R: run_regime_analysis(analysis_id, "market_state_classification", newer_series, regime_analysis_id=...)
    R->>M39: start_execution / complete_execution / insert_result (new execution)
    R->>R: classify -> compare against previous (classification, confidence)
    R->>Repo: insert_regime_result (new) + insert_regime_history (links previous -> new, denormalizes both classifications/confidences)
    Note over R,Repo: completed -> superseded (first re-run only)
    Repo-->>C: RegimeResult (second run)
```

## 12. Regime Analysis Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> pending: REGIME_ANALYSIS_CREATED
    pending --> running: REGIME_RUN_STARTED
    running --> completed: REGIME_RUN_COMPLETED
    completed --> superseded: REGIME_SUPERSEDED (first re-run)
    pending --> archived: REGIME_ANALYSIS_ARCHIVED
    running --> archived: REGIME_ANALYSIS_ARCHIVED
    completed --> archived: REGIME_ANALYSIS_ARCHIVED
    superseded --> archived: REGIME_ANALYSIS_ARCHIVED
    archived --> [*]
```

## 13. Import Contract

Unchanged from Milestone 39/40/41/42: `analytics` (including this new `regime` subpackage) may import `common` only. No new import-linter contract is needed — the existing `analytics` contract already covers `aurum_core.analytics.regime`.

## 14. Statistical Limitations (required disclosure)

This module makes no stationarity claim about the supplied series, no regime-persistence probability estimate, and no Markov transition-probability model — it compares two point classifications across re-runs, it does not estimate the probability of remaining in or leaving a state (the capability a Hidden Markov Model or Bayesian switching model would add — explicitly out of scope, named only as a future extension). Simple (not logarithmic) returns are used throughout, a disclosed simplification. Classification thresholds (`volatility_threshold`, `trend_threshold`, and the composite's own derived momentum/low-volatility bands) are fixed, caller-configurable constants, not estimated from any reference distribution — a regime label is only ever meaningful relative to the thresholds supplied, not an absolute, universally-calibrated judgment.

## 15. Testing and Verification

Unit tests cover: each method's classification correctness against known worked examples (a strongly trending series correctly classified `trending`, a flat/oscillating series correctly classified `range_bound`, a high-variance series correctly classified `high_volatility`, a low-variance series correctly classified `low_volatility`, an accelerating series correctly classified `momentum_expansion`, a decelerating series correctly classified `momentum_contraction`); the composite `market_state_classification` decision tree's own priority ordering; `regime_transition_detection`'s agreement with `market_state_classification`; missing-value/listwise-deletion handling; constant-series rejection; insufficient-observations rejection; degenerate-input rejection (zero mean price, zero first-half momentum); transition detection across re-runs (both a changed and an unchanged classification); state-machine legality (every legal/illegal transition, the sticky-superseded behaviour, archival); repository operations (duplicate protection, validated foreign keys); `RegimeHistory`'s denormalized classification/confidence tracking; monitoring queries including `compute_longest_regime_duration`/`compute_most_frequent_regime`/`compute_transition_frequency`; schema/role grants; migration idempotency; and a structural no-circular-import proof (unchanged from Milestone 39/40/41/42, since no new import contract exists). Target: ≥220 deterministic tests.

## 16. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0045` (extends the `analytics` schema) | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New `regime_analyses` register (this doc) | Legality unit tests |
| §9 Algorithms | — | Numerical correctness/accuracy unit tests, worked-example smoke tests |
| §7 Repository | — | Query unit tests |

---
*End of DOC-61.*
