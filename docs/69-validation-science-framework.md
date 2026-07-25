# /docs/69-validation-science-framework.md

# Project Aurum — Validation Science Framework (Milestone 51)

| Field | Value |
|---|---|
| Document ID | DOC-69 |
| Status | APPROVED-DRAFT (new, Milestone 51; ADR-0053) |
| Module home | `aurum_core.research.validation_science`; **extends** the existing `research` schema/role (Milestone 3) — no new bounded context |
| Amends | `docs/03` §2/§3 (`research` extension note); `docs/41` §11 (M51 marked built) |

---

## 1. Purpose and Honesty Statement

The Validation Science Framework provides deterministic statistical validation for every research hypothesis, trading edge, and portfolio recommendation this platform produces — it determines whether an edge is scientifically credible before any downstream lifecycle management relies on it. "It validates evidence."

It never generates strategies, never performs allocation, never performs execution, and never performs risk calculations — it only reads a caller-supplied evidence summary and renders a deterministic, immutable `validated`/`conditionally_validated`/`rejected` verdict with deterministic reasoning.

**Not a duplicate of, or a replacement for, `research.validation` (Milestone 4/11).** That module is tightly coupled to the live research pipeline's own `experiments`/`gates`/`holdout_unlock` state machine over real `TradeResult`/`ExperimentRecord` objects. This subpackage validates a caller-supplied evidence *summary* for any of four heterogeneous target kinds, independent of the live pipeline's own object shapes.

**Not a duplicate of, or a replacement for, `aurum_core.validation_evidence_engine` (Milestone 29).** That is a wholly separate, top-level, `common`-only bounded context governing the *evidentiary process itself* (citations, corroboration, provenance) — not statistical validation. This subpackage is named `validation_science` specifically to avoid both collisions — see ADR-0053 Context for the full disclosure.

**Not a second scoring pass over `edge_lifecycle`/`opportunity_ranking`.** Neither module is mutated by this one — a `ValidationStudy` is a wholly independent, read-only integration of both (for governed target kinds), or a fully self-contained evaluation of caller-supplied evidence (for `hypothesis`/`portfolio_recommendation` targets).

## 2. Scope and Non-Goals

**In scope**: evaluating a caller-supplied `ValidationEvidenceInput` for one of four target kinds against nine deterministic assessment dimensions plus one composite Overall Validation Score; fourteen named deterministic metrics; nine named scientific tests; seven named bias detectors; five named overfitting metrics; seven named robustness dimensions plus Overall; a deterministic validation outcome (`validated`/`conditionally_validated`/`rejected`) with reasoning assembled from fixed templates; a genuinely three-way branching eight-state lifecycle including a distinct Expiry step; an immutable per-target validation-history log; a per-study consolidated report; comprehensive monitoring queries.

**Explicitly out of scope**: machine learning, strategy generation, trade execution, broker integration, portfolio allocation, risk calculations. This module never imports `aurum_core.api`, `aurum_core.ai_gateway`, `aurum_core.marketdata` (directly), `aurum_core.portfolio`, `aurum_core.risk`, or `aurum_core.validation_evidence_engine` (the unrelated top-level module), and never calls a mutator on `research.edge_lifecycle`/`research.opportunity_ranking` — it only ever reads their already-persisted facts.

## 3. Vocabulary

### 3.1 Validation status (closed — eight states, the first genuinely three-way branching lifecycle in this arc)

```python
ValidationStatus = Literal[
    "draft", "evaluated", "validated", "conditionally_validated", "rejected",
    "expired", "superseded", "archived",
]
```

`archived` is the sole terminal status, reachable from every non-terminal status via `archive_validation_study()`. `evaluated` genuinely forks *three* ways into `validated`/`conditionally_validated`/`rejected` — the first fork of this depth in the arc (`risk_governance`/`decision_authorization` each forked two ways).

### 3.2 Event kinds (six named directly by the instruction; two ADR-added lifecycle-completion events)

`ValidationCreated`, `ValidationCompleted`, `ValidationPassed`, `ValidationConditionallyPassed`, `ValidationRejected`, `ValidationExpired` (all six named directly by the instruction's own Events section); `ValidationSuperseded`/`ValidationArchived` (ADR-added, mirroring `DecisionSuperseded`'s own precedent).

### 3.3 Validation outcome (closed — three values; `expired` is deliberately not a fourth)

```python
ValidationOutcome = Literal["validated", "conditionally_validated", "rejected"]
```

Fixed permanently at creation time. `expired` is a *status* a study transitions into later, never rewriting `outcome` — see ADR-0053 Context.

### 3.4 Known target types (documented, not validated against beyond membership)

```python
KNOWN_VALIDATION_TARGET_TYPES: frozenset[str] = frozenset({
    "edge", "opportunity", "hypothesis", "portfolio_recommendation",
})
```

`edge`/`opportunity` are governed — dereferenced against `edge_lifecycle`/`opportunity_ranking`, raising `LookupError` if missing. `hypothesis`/`portfolio_recommendation` are opaque references, never dereferenced against a sibling module.

### 3.5 Known validation metric types (fourteen, documented, not validated against)

```python
KNOWN_VALIDATION_METRIC_TYPES: frozenset[str] = frozenset({
    "sharpe_ratio", "sortino_ratio", "calmar_ratio", "profit_factor", "expectancy",
    "maximum_drawdown", "recovery_factor", "win_rate", "average_r", "tail_risk",
    "exposure", "holding_time", "turnover", "capacity_estimate",
})
```

### 3.6 Known scientific test types (nine, documented, not validated against)

```python
KNOWN_SCIENTIFIC_TEST_TYPES: frozenset[str] = frozenset({
    "walk_forward_optimisation", "rolling_window_validation",
    "monte_carlo_equity_simulation", "bootstrap_resampling", "parameter_perturbation",
    "cross_validation", "regime_segmentation", "structural_break_detection",
    "edge_decay_estimation",
})
```

### 3.7 Known bias types (seven, documented, not validated against)

```python
KNOWN_BIAS_TYPES: frozenset[str] = frozenset({
    "look_ahead_bias", "survivorship_bias", "selection_bias", "data_leakage",
    "multiple_testing", "optimisation_bias", "publication_bias",
})
```

### 3.8 Known overfitting metric types (five, documented, not validated against)

```python
KNOWN_OVERFITTING_METRIC_TYPES: frozenset[str] = frozenset({
    "probability_of_backtest_overfitting", "deflated_sharpe_ratio",
    "whites_reality_check", "edge_stability_index", "parameter_stability_score",
})
```

### 3.9 Known robustness dimension types (seven plus Overall, documented, not validated against)

```python
KNOWN_ROBUSTNESS_DIMENSION_TYPES: frozenset[str] = frozenset({
    "market", "time", "instrument", "volatility", "liquidity", "regime",
    "execution", "overall",
})
```

### 3.10 Known validation assessment dimensions (nine, documented, not validated against)

```python
KNOWN_VALIDATION_ASSESSMENT_DIMENSIONS: frozenset[str] = frozenset({
    "historical_robustness", "out_of_sample_performance", "walk_forward_stability",
    "cross_regime_robustness", "parameter_stability", "statistical_significance",
    "edge_persistence", "overfitting_control", "bias_integrity",
})
```

## 4. Data Model

### 4.1 `validation_studies` (insert-only)

`validation_study_id` (PK), `target_type`, `target_id`, `version` (sequential, per `(target_type, target_id)`), `parameters_version`, `overall_validation_score`, `assessments` (JSONB, all nine dimensions), `outcome` (fixed at creation), `reasoning` (fixed at creation), `created_at`. `status` resolved from `validation_events`.

### 4.2 `validation_events` (append-only, `kind`-discriminated, its own dedicated log)

`id`, `validation_study_id`, `kind`, `payload`, `recorded_at`.

### 4.3 `validation_results` (insert-only, immutable, always exactly fourteen rows per study)

`validation_result_id` (PK), `validation_study_id`, `metric_type`, `value` (nullable — an undefined metric is honestly `NULL`), `narrative`, `created_at`.

### 4.4 `validation_scores` (insert-only, immutable, always exactly eight rows per study)

`validation_score_id` (PK), `validation_study_id`, `dimension_type`, `value` (non-null), `narrative`, `created_at`.

### 4.5 `validation_evidence` (insert-only, immutable, always exactly twenty-one rows per study)

`validation_evidence_id` (PK), `validation_study_id`, `category` (`bias`/`overfitting`/`scientific_test`), `evidence_type`, `value` (nullable), `detected` (nullable boolean), `narrative`, `created_at`. One flexible entity shared by three named lists — mirrors `DecisionReason`'s own "one flexible, independently-recorded finding entity" precedent.

### 4.6 `validation_snapshots` (insert-only, immutable, exactly one per study)

`validation_snapshot_id` (PK), `validation_study_id` (unique), `summary`, `statistical_findings`, `bias_findings`, `robustness_findings`, `failure_conditions`, `confidence_assessment`, `recommendation`, `created_at`.

### 4.7 `validation_history` (insert-only, immutable, one per superseding registration)

`validation_history_id` (PK), `target_type`, `target_id`, `previous_validation_study_id`, `new_validation_study_id`, `previous_score`, `new_score`, `previous_outcome`, `new_outcome`, `new_version`, `recorded_at`. Written only when a supersedable (`draft`/`evaluated`/`validated`/`conditionally_validated` — never `rejected`/`expired`) prior study exists for the same target.

### 4.8 `validation_reports` (insert-only, immutable, exactly one per study)

`validation_report_id` (PK), `validation_study_id` (unique), `report_text`, `metrics_summary` (JSONB), `scores_summary` (JSONB), `evidence_summary` (JSONB, numeric counts), `created_at`. The full bundled document — distinct from `validation_snapshots`' own short, fixed-section explanation.

## 5. Lifecycle and Generation

### 5.1 States and legal transitions

```
draft                    -> {evaluated, archived}
evaluated                -> {validated, conditionally_validated, rejected, superseded, archived}
validated                -> {expired, superseded, archived}
conditionally_validated  -> {expired, superseded, archived}
rejected                 -> {archived}
expired                  -> {archived}
superseded               -> {archived}
archived                 -> {}
```

Matches the instruction's own lifecycle intent exactly, extended one rung further than `decision_authorization`'s own two-way fork. `evaluated -> superseded`/`validated -> superseded`/`conditionally_validated -> superseded` are legal direct skips. `rejected` is reachable only from `evaluated`, and its only legal next state is `archived` — never `expired`, never `superseded`.

### 5.2 Registering and evaluating a validation study

```
register_validation_study(target_type, target_id, evidence, rng, at,
                           parameters=None, validation_study_id=None)
    -> ValidationStudyResult
    -> raises ValueError for an unrecognised target_type
    -> raises LookupError if a governed target (edge/opportunity) does not
       itself exist
    -> computes all fourteen named metrics
    -> computes all seven robustness dimensions plus Overall
    -> computes all five overfitting metrics (seeded)
    -> detects all seven named biases
    -> runs all nine named scientific tests (four seeded)
    -> computes all nine assessment dimensions
    -> computes the Overall Validation Score (weighted composite)
    -> determines the validation outcome (critical-bias short-circuit, then
       PBO-ceiling short-circuit, then score-floor checks, then
       non-critical-bias-vs-clean validation)
    -> creates a new ValidationStudy (status "validated"/"conditionally_validated"/
       "rejected" by the time the call returns), fires ValidationCreated then
       ValidationCompleted
    -> writes fourteen ValidationResult rows, eight ValidationScore rows,
       twenty-one ValidationEvidence rows, exactly one ValidationSnapshot,
       exactly one ValidationReport
    -> writes one ValidationHistory row and fires ValidationSuperseded on the
       prior study, if a supersedable prior exists for this
       (target_type, target_id)
```

A single caller-supplied `SeededRng` is threaded through every seeded computation in one fixed call order — reproducibility for a given seed depends on this call order never changing.

### 5.3 Expiring and archiving

```
expire_validation_study(validation_study_id, at, reason) -> ValidationStudy
    -> requires the study to exist and be in status "validated" or
       "conditionally_validated"
    -> fires ValidationExpired (-> expired), requires a non-blank reason
    -> never rewrites outcome -- the study remains, historically,
       validated/conditionally_validated

archive_validation_study(validation_study_id, at, reason) -> ValidationStudy
    -> legal from any non-terminal status
    -> fires ValidationArchived (-> archived), requires a non-blank reason
```

## 6. Scientific Tests (`docs/69` §6, ADR-0053)

| Test | Computation |
|---|---|
| Walk-forward optimisation | `research.walkforward.generate_walk_forward_windows` (reused) — structural train/test separation |
| Rolling window validation | Sliding-window mean stability over `in_sample_returns` (coefficient-of-variation-based) |
| Monte Carlo equity simulation | `research.robustness.monte_carlo_trade_order_drawdown` (reused, seeded) |
| Bootstrap resampling | `research.robustness.bootstrap_confidence_interval` (reused, seeded) |
| Parameter perturbation | `research.robustness.perturb_parameter` (reused, seeded), once per supplied parameter value |
| Cross-validation | Deterministic K-fold contiguous split, fold-mean consistency |
| Regime segmentation | Groups `in_sample_returns` by `regime_labels`, fraction of regimes with positive mean |
| Structural break detection | Split-mean-shift test, normalized by pooled sample standard deviation |
| Edge decay estimation | `(baseline_health_score - current_health_score) / edge_age_days` |

## 7. Bias Detection (`docs/69` §8, ADR-0053)

Five of seven are direct readings of the caller's own attestation flags (`look_ahead_bias`, `survivorship_bias`, `selection_bias`, `optimisation_bias`, `publication_bias`) — this module has no way to independently observe such facts, so fabricating a check would be dishonest. Two are structurally/statistically derivable: `data_leakage` (walk-forward window structure plus the `look_ahead_safe` attestation), `multiple_testing` (`research.validation.bonferroni_adjusted_confidence_level`, reused, flagged above a trial-count threshold).

## 8. Overfitting Analysis (`docs/69` §10, ADR-0053)

| Metric | Computation |
|---|---|
| Probability of Backtest Overfitting | Disclosed degradation-based proxy: fraction of in-sample Sharpe lost out-of-sample, clamped `[0, 1]` — not the literal CSCV procedure |
| Deflated Sharpe Ratio | Disclosed variance-inflation-only simplification: in-sample Sharpe divided by `sqrt(trial_count)` — not the literal normal-quantile formula |
| White's Reality Check | Real seeded bootstrap: fraction of demeaned-and-resampled null-world means that reach or exceed the actual observed mean |
| Edge Stability Index | Reuses the rolling-window stability construction (§6), applied to `in_sample_returns` |
| Parameter Stability Score | `1 - coefficient of variation` of the caller's own near-optimal `parameter_values` — "plateaus, not peaks" |

## 9. Robustness Assessment (`docs/69` §9, ADR-0053)

| Dimension | Computation |
|---|---|
| Market | Out-of-sample Sharpe as a fraction of in-sample Sharpe, clamped `[0, 1]` |
| Time | Rolling-window stability over `in_sample_returns` |
| Instrument | `regime_segmentation`-style grouping (reused), keyed on `instrument_labels` |
| Volatility | Volatile-half vs. calm-half mean-return ratio, split by realised deviation |
| Liquidity | Direct caller-attestation pass-through — genuinely unavailable at this abstraction level |
| Regime | `regime_segmentation`-style grouping, keyed on `regime_labels` |
| Execution | Direct caller-attestation pass-through — genuinely unavailable at this abstraction level |
| Overall | Unweighted mean of the seven dimensions that are not `None` |

## 10. Scoring (`docs/69` §4/§13, ADR-0053)

### 10.1 The nine assessment dimensions

```
historical_robustness       = clamp(in_sample_sharpe / target_sharpe_ratio, 0, 1)
out_of_sample_performance   = clamp(oos_sharpe / target_sharpe_ratio, 0, 1)
walk_forward_stability      = walk-forward consistency score (or 0)
cross_regime_robustness     = robustness.regime                              # reused
parameter_stability          = overfitting.parameter_stability_score          # reused
statistical_significance     = bias.multiple_testing adjusted confidence level # reused
edge_persistence              = clamp(1 - edge_decay_rate_per_day, 0, 1)
overfitting_control            = clamp(1 - probability_of_backtest_overfitting, 0, 1)
bias_integrity                  = fraction of the seven bias findings not detected
```

Default weights: `0.10/0.15/0.10/0.10/0.10/0.15/0.10/0.10/0.10` respectively (sum `1.00`). Every dimension defaults to `0` (never a fabricated neutral midpoint) when its own underlying evidence is unavailable.

### 10.2 Overall Validation Score

```
overall_validation_score = Σ weight_i * dimension_i, for each configured dimension
```

### 10.3 Input validation (reject, never silently substitute)

1. `ValidationParameters.assessment_weights` must be non-empty, non-negative, and sum to exactly `1`.
2. `target_sharpe_ratio` must be positive.
3. `rejection_score_floor` ∈ `[0, validated_score_floor]`; `validated_score_floor` ∈ `[rejection_score_floor, 1]`.
4. `overfitting_pbo_ceiling` ∈ `[0, 1]`.
5. `register_validation_study` requires a recognised `target_type` and, for governed targets, that the target itself exists (`ValueError`/`LookupError` otherwise); `expire_validation_study` requires status `validated`/`conditionally_validated`; `archive_validation_study` requires a non-blank `reason`.

Every failure raises `ValueError`/`ValidationLifecycleError`/`LookupError`/`DuplicateValidationStudyError` (and sibling duplicate errors) immediately; no row is ever written for a rejected request.

## 11. Validation Decision (`docs/69` §4.9/§13, ADR-0053)

```
1. any detected bias in critical_bias_types              -> rejected (unconditional)
2. probability_of_backtest_overfitting > pbo_ceiling      -> rejected (unconditional)
3. overall_validation_score < rejection_score_floor       -> rejected
4. any non-critical bias detected, or score < validated_floor -> conditionally_validated
5. otherwise                                              -> validated
```

`reasoning` is a fixed Python f-string template over already-computed facts — never natural-language generation.

## 12. Repository Operations

**ValidationStudy**: `register_validation_study` (Register Validation Study), `assemble_validation_study` (Retrieve Validation), `get_latest_validation_study` (Retrieve Latest Validation, platform-wide), `get_latest_validation_study_for_target`, `list_validation_studies_for_target`, `get_current_validation_study_for_target`, `get_validation_study_by_version`, `list_validation_studies_by_outcome`, `list_validated_studies`, `list_rejected_studies`, `list_expired_studies`.

**ValidationResult**: `list_results_for_study` (Retrieve Validation Metrics), `get_result_by_metric_type`.

**ValidationScore**: `list_scores_for_study`, `get_score_by_dimension_type`.

**ValidationEvidence**: `list_evidence_for_study`, `list_evidence_by_category`.

**ValidationSnapshot**: `get_snapshot_for_study`.

**ValidationHistory**: `list_history_for_target` (Retrieve Validation History).

**ValidationReport**: `get_report_for_study` (Retrieve Validation Reports).

## 13. Monitoring Queries

Validation Pass Rate / Failure Rate (`compute_validation_pass_rate`/`compute_failure_rate`, plus a natural `compute_conditional_validation_rate` complement), Robustness Distribution (`compute_robustness_distribution`, bucketed low/medium/high on the Overall `ValidationScore`), Edge Decay Trend (`compute_edge_decay_trend`, chronological), Validation Age (`compute_average_validation_age` — mean age in whole days of currently-relied-upon studies), Confidence Distribution (`compute_confidence_distribution`, bucketed on `overall_validation_score`), Bias Detection Frequency (`compute_bias_detection_frequency`, per named bias type). Every aggregate is platform-wide, mirroring `decision_authorization.monitoring`'s own identical design; the three named rates are never asserted to sum to exactly `1` (`[[aurum-test-isolation-pattern]]` Milestone 50 addendum, extended here).

## 14. Explainability (seven named sections, `ValidationSnapshot`)

Summary, Statistical Findings, Bias Findings, Robustness Findings, Failure Conditions, Confidence Assessment, Recommendation — each a fixed Python f-string template over already-computed facts, frozen at study-creation time, never regenerated later.

## 15. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller] -->|target_type, target_id, evidence, rng, parameters| GEN[validation_science/generation.py\nregister_validation_study]
    CALLER -->|validation_study_id, reason| EXP[validation_science/lifecycle_ops.py\nexpire_validation_study]
    CALLER -->|validation_study_id, reason| ARCH[validation_science/lifecycle_ops.py\narchive_validation_study]
    GEN -->|assemble_edge, get_latest_edge_health| EDG[research.edge_lifecycle]
    GEN -->|assemble_opportunity, get_latest_ranking_for_opportunity| ORK[research.opportunity_ranking]
    GEN -->|compute_sharpe_ratio, max_drawdown| MET[research.metrics]
    GEN -->|generate_walk_forward_windows| WFW[research.walkforward]
    GEN -->|bootstrap_confidence_interval, monte_carlo_trade_order_drawdown, perturb_parameter| ROB[research.robustness]
    GEN -->|bonferroni_adjusted_confidence_level| VAL[research.validation]
    GEN --> FACTS[validation_science/facts.py]
    GEN --> METRICS[validation_science/metrics.py]
    GEN --> SCITESTS[validation_science/scientific_tests.py]
    GEN --> BIAS[validation_science/bias.py]
    GEN --> OVERFIT[validation_science/overfitting.py]
    GEN --> ROBUST[validation_science/robustness.py]
    GEN --> SCORING[validation_science/scoring.py]
    GEN --> DECISION[validation_science/decision.py]
    GEN --> REPO[validation_science/repository.py]
    EXP --> REPO
    ARCH --> REPO
    REPO --> DB[(research schema)]
    REPO --> EVENTS[validation_science/events.py]
    EVENTS --> DB
```

## 16. Relationship to Edge Lifecycle, Opportunity Ranking, and Future Lifecycle Integration

**Relationship to Edge Lifecycle (`research.edge_lifecycle`, Milestone 44) and Opportunity Ranking (`research.opportunity_ranking`, Milestone 45).** `validation_science` reads both subpackages' facts through their own public interfaces only, never mutating either — the dependency is one-directional and proven so by a dedicated no-circular-import test. For governed target kinds, `gather_validation_target_context` raises `LookupError` if the target itself does not exist, but the *statistical* evidence a study is scored against is always caller-supplied, never fetched.

**Separation from research.** Research generates hypotheses and edges; validation science judges whether the evidence behind them is scientifically credible — it never generates a hypothesis, never allocates capital, never routes an order.

**Statistical robustness.** Nine assessment dimensions, fourteen metrics, nine scientific tests, seven bias detectors, five overfitting metrics, and eight robustness scores all feed into one composite Overall Validation Score, never a single number standing in for the whole picture.

**Overfitting prevention.** Two of five overfitting metrics are disclosed, closed-form simplifications of their literature namesakes (§8) — this platform's `Decimal`-only, float-free arithmetic has no normal quantile function, and this module receives one trial's own evidence, not the many independently-generated trial paths a full CSCV procedure requires.

**Validation lifecycle.** Every study is permanent once written; a new registration for the same target never overwrites the prior one — it supersedes it (event-sourced status transition) and records the delta in `validation_history`. Expiry is a distinct, later, separately-invoked act that never rewrites the original scientific verdict.

**Future lifecycle integration.** A future consumer (e.g. `edge_lifecycle`'s own health scoring, or a future Execution component) could read this module's own already-persisted `ValidationStudy`/`ValidationSnapshot`/`ValidationReport` facts directly, gating any downstream reliance on `ValidationStudy.outcome == "validated"` — disclosed as a forward-looking relationship, not built now, mirroring ADR-0051's/ADR-0052's own identical disclosure pattern about each other.

## 17. Statistical/Design Limitations (required disclosure)

Validation studies are a deterministic assembly of caller-supplied evidence, closed-form metrics/tests, and closed-form outcome evaluation — never a probability of truth, a forecast, or the output of any search/optimisation/generative procedure. Two of five overfitting metrics and two of eight robustness dimensions are disclosed simplifications or caller-attestation pass-throughs, never fabricated formulas standing in for data this module was never given. Five of seven bias detectors rely entirely on the caller's own honest attestation — this module cannot independently verify survivorship, selection, optimisation, or publication bias from a bare return sequence. This module performs no independent verification of `edge_lifecycle`'s/`opportunity_ranking`'s own facts, nor of the caller's own supplied evidence — a validation study is only as accurate as the evidence it is given, and re-evaluating the same evidence with the same `ValidationParameters` and the same RNG seed will always produce the same study, since none of the rows it reads are ever mutated after insert.

## 18. Testing and Verification

Unit tests cover: every legal/illegal lifecycle transition (including the genuine three-way `evaluated -> {validated, conditionally_validated, rejected}` fork, the distinct `-> expired` step from either terminal-adjacent outcome status, the universal `archive_validation_study` escape hatch, and the priority-ordered status resolution's own precedence rules); all fourteen metrics' worked examples including reused-function delegation; all nine scientific tests including seeded-determinism proofs; all seven bias detectors including the structural `data_leakage` check; all five overfitting metrics including the disclosed simplifications' own boundary behaviour; all seven robustness dimensions plus Overall; the nine-dimension scoring worked examples and `ValidationParameters` validation; the four-branch validation-decision logic including the critical-bias and PBO-ceiling unconditional short-circuits; end-to-end study generation across all four target kinds (validated, conditionally-validated, and rejected paths, version increments, supersession, history, the never-superseded-when-rejected rule); repository operations; lifecycle operations (expire/archive, including the outcome-never-rewritten proof); monitoring queries (bounds-based and delta-based, since every aggregate is platform-wide against a shared, persistent test database); schema/role grants; migration idempotency; and a structural no-circular-import proof confirming no import path to `aurum_core.validation_evidence_engine`/`aurum_core.api`/`aurum_core.ai_gateway`/`aurum_core.marketdata`/`aurum_core.portfolio`/`aurum_core.risk`, genuine imports of `edge_lifecycle`/`opportunity_ranking`/`research.metrics`/`research.walkforward`/`research.robustness`/`research.validation`, and that every pre-existing sibling module remains untouched. 480 deterministic tests (target: ≥420).

## 19. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0053` (extends the `research` schema) | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New `validation_science` subpackage (this doc) | Legality unit tests, priority-resolution unit tests |
| §6–9 Scientific tests/Bias/Overfitting/Robustness | — | Per-function unit tests |
| §5.2/§10 Generation/Scoring | — | Fact-gathering/scoring worked-example unit tests |
| §11 Decision | — | Decision-boundary unit tests |
| §12 Repository | — | Query unit tests |
| §13 Monitoring | — | Bounds/delta aggregate-query unit tests |

---
*End of DOC-69.*
