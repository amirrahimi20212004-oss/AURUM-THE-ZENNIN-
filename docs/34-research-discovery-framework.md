# /docs/34-research-discovery-framework.md

# Project Aurum — Research Discovery Framework (Alpha Laboratory)

| Field | Value |
|---|---|
| Document ID | DOC-34 |
| Status | APPROVED-DRAFT (new) |
| Version | 0.1.0 |
| Written | Milestone 20, direct task instruction |
| Not a `docs/05` §8 checklist item | Like `docs/29`/`docs/30`/`docs/31`/`docs/32`/`docs/33` before it, no slot in `docs/05`'s Documentation Completion Checklist or its 21 mandated capability items names a "research discovery framework". This document exists because a genuinely new module and schema were introduced, not because a reserved document number was filled. |

Conventions: P-xx (docs/02), B-xx (docs/01 §7), NG-xx (docs/01 §5), `docs/15` (DOC-15, the research framework this module sits above without restating), `docs/27` (DOC-27, the numeric validation/promotion gate philosophy this module's own evidence-driven promotion mirrors), ADR-0021 (this module's own architecture decision).

---

## 1. Purpose and Honesty Statement

This document defines `aurum_core.discovery`: the laboratory where every new hypothesis, feature, or trading idea is scientifically evaluated before it can ever become part of a live strategy. **This is not a strategy module. This is not an optimisation engine.** It exists to measure whether an idea contains predictive information — never to assume it does.

**The philosophy is stated here exactly as the task that created this module stated it**: the framework must never assume any trading concept is true. Fibonacci, harmonic patterns, market profile, ordinal patterns, permutation entropy, volume spread analysis, Hawkes process, pattern clustering — every one of these is named only as an illustrative example of a hypothesis category or feature under test, never as something this module computes, endorses, or validates by default.

**What this module reuses, not duplicates** (the same "reuse existing implementations, do not duplicate logic" discipline `challenger` established in Milestone 14): hypothesis identity and registration (`research.hypotheses.register_hypothesis`, unchanged since Milestone 3 — a research unit's `unit_id` **is** the underlying `hypothesis_id`, one identity, never two ids that could drift apart); walk-forward window generation (`research.walkforward`, unchanged); bootstrap confidence intervals and seeded-RNG conventions (`research.robustness`/`common.rng.SeededRng`, unchanged); evidence-status grading (`edge.evidence.evaluate_evidence_status`, the identical SUPPORTED/UNSUPPORTED/INSUFFICIENT_SAMPLE three-way rule `probability`/`execution_analysis` already reuse).

**What is genuinely new**: the `ResearchUnit` model and its fifteen named fields (§3); three closed-but-extensible vocabularies — hypothesis categories, instrument classes, promotion statuses (§4); a generic, caller-supplied Feature Experiments shape (§5); eight deterministic feature-importance statistics (§6); a nine-method Validation Framework, including permutation testing, which has no equivalent anywhere else in this platform (§7); a fifteen-field Evidence Report (§8); an eight-stage, human-gated Promotion Workflow (§9); and an explicit, closed Version-1 instrument scope (§10).

## 2. Scope and Non-Goals

In scope: the research-unit data model and registration; the ten-category hypothesis vocabulary; the three-class Version-1 instrument scope; feature experiments (single feature, feature pairs, feature interactions, feature transformations) over caller-supplied samples; feature-importance statistics; the nine-method validation framework; the fifteen-field evidence report; the eight-stage promotion lifecycle and its human-gated approval step.

Non-goals: this document names no new strategy, no new trading signal, no new numeric threshold beyond what is stated here as an explicitly disclosed research default, no ML/optimisation (NG-03 stands — every feature-importance and validation method here is a closed-form statistical reduction, never a fitted model), no automatic promotion (NG-06), and no live execution, shadow session, or paper session of any kind. This module has no import path to `shadow`, `paper`, `risk`, `challenger`, `probability`, or `execution_analysis` — an import-linter contract, not a convention (§12).

## 3. The Research Unit

A research unit represents one hypothesis under scientific evaluation (`aurum_core.discovery.research_unit.ResearchUnit`). Fifteen fields, exactly as the task brief names them:

| Field | Type | Meaning |
|---|---|---|
| Unique ID | `unit_id: str` | Caller-supplied natural key — also the underlying `research.hypotheses` `hypothesis_id` (§3.1). |
| Title | `title: str` | Becomes the reused hypothesis's `statement`. |
| Description | `description: str` | Becomes the reused hypothesis's `mechanism_reasoning` — DOC-15 §4.2's "a stated causal mechanism, not just an observed correlation" is therefore structurally required for every research unit this framework ever creates. |
| Creator | `creator: str` | Becomes the reused hypothesis's `registered_by`. |
| Creation date | `created_at: datetime` (UTC) | |
| Hypothesis type | `hypothesis_type: str` | One of ten closed categories (§4.1). |
| Expected behaviour | `expected_behaviour: str` | Free text — what the researcher expects to observe if the hypothesis holds. |
| Required features | `required_features: tuple[str, ...]` | Named, not computed (§5). |
| Target instrument class | `target_instrument_class: str` | One of three closed Version-1 classes (§4.2/§10). |
| Supported timeframes | `supported_timeframes: tuple[str, ...]` | Free-text labels (e.g. `"H1"`), not a closed vocabulary — no numeric-timeframe taxonomy is fixed elsewhere in this platform for this module to reuse. |
| Required market regime | `required_market_regime: str \| None` | Free-text label; `None` means "no regime restriction stated." No import path to `intelligence`'s own regime taxonomy exists (§12), so this is never validated against it — an honestly disclosed limitation, not an oversight. |
| Expected holding horizon | `expected_holding_horizon: str` | Free text (e.g. `"2-6 hours"`) — this module does not fix a numeric holding-period taxonomy. |
| Promotion status | `promotion_status: str` | One of eight closed stages (§9), always resolved fresh from `discovery_events`, never a mutable column. |
| Evidence grade | `evidence_grade: str \| None` | One of `edge.evidence.EvidenceStatus`'s three values, or `None` before any evidence report has ever been generated for this unit. |
| Reproducibility fingerprint | `reproducibility_fingerprint: str` | sha256 over the unit's defining scope fields (§3.2). |

### 3.1 Reuse, Don't Duplicate

`register_research_unit` calls `research.hypotheses.register_hypothesis(hypothesis_id=unit_id, family_id=family_id or unit_id, statement=title, mechanism_reasoning=description, source="discovery", registered_by=creator)` before writing its own `research_units` row. This is the same reuse boundary `challenger.challengers.create_challenger` already established in Milestone 14 ("nothing may exist without a hypothesis") — extended here so that a research unit's own identity and a hypothesis's identity can never be two separate rows that could disagree about who registered what, when, or why.

Registration is idempotent: registering the same `unit_id` twice is a no-op read, never a second row — the identical natural-key discipline `research.hypotheses.register_hypothesis` itself already uses (P-06).

### 3.2 Reproducibility Fingerprint

`compute_research_unit_fingerprint` hashes the sorted-JSON form of exactly six fields: hypothesis type, required features, target instrument class, supported timeframes, required market regime, expected holding horizon — mirrors `challenger.champions.compute_champion_fingerprint`'s own "sha256 over sorted JSON" pattern exactly. Two research units declaring an identical scope fingerprint identically, regardless of `unit_id`, title, or creator — this is the task brief's own core principle ("Versioned") made concrete and checkable.

## 4. Vocabularies (`discovery.vocabulary`)

### 4.1 Hypothesis Categories

Ten closed-but-extensible categories, exactly as named: Trend continuation, Mean reversion, Breakout, Failed breakout, Volatility, Liquidity, Structural, Execution, Feature interaction, Probability calibration. "The framework must be extensible" — extending this set is the only change a genuinely new category ever requires; no function in this package branches on which category a research unit declares.

### 4.2 Instrument Classes

See §10 — a deliberately closed, three-value Version-1 set.

### 4.3 Promotion Statuses

See §9 — the eight named lifecycle stages.

## 5. Feature Experiments (`discovery.feature_experiments`)

A `FeatureExperiment` tests one of four kinds: single feature, feature pair, feature interaction, feature transformation — exactly the task brief's own four categories, with a fixed arity (one feature id for single/transformation, two for pair/interaction; testing three or more features at once is out of this milestone's scope, not silently supported under a misleading name).

**Vocabulary, not detector** — the same discipline `edge.orb`'s SMC/ORB fields already established for this platform: entropy, market profile, Hawkes volatility, volume-range residual, swing geometry, regime features, and probability features are named in the task brief only as illustrative examples of what a feature experiment *might* test. This module computes none of them. A `FeatureExperiment` accepts caller-supplied `FeatureSample` records — each one already-realised feature value(s) (`feature_values: dict[str, Decimal]`) paired with the realised outcome (`outcome_r: Decimal`) that actually followed, plus optional grouping metadata (`regime`, `instrument_class`, `timeframe`). "The framework must NEVER assume these work. Its purpose is to determine whether they work" — by measuring, generically, over whatever sample pairs a caller who actually computed the feature supplies.

## 6. Feature Importance (`discovery.feature_importance`)

Eight deterministic, closed-form statistics — **explicitly not machine-learning feature importance** (no gradient-boosting splits, no permutation-importance-over-a-fitted-model, no SHAP):

| Method | Definition |
|---|---|
| Information Coefficient | Spearman rank correlation (computed as a Pearson correlation of average-tie ranks) between a feature's value and the realised outcome. |
| Mutual Information | Classical empirical mutual information (bits) between the feature's own fixed-width bucket and the outcome's own fixed-width bucket — `sum(p(x,y) * log2(p(x,y)/(p(x)*p(y))))`, computed via `Decimal.ln()` throughout (never `float`/`math.log`, ADR-0003/ADR-0010). |
| Conditional Expectancy | Mean realised outcome given the feature fell into each bucket. |
| Bin Analysis | A histogram of sample count / mean outcome / win rate per fixed-width feature bucket. |
| Feature Stability | This module's own disclosed definition: `max(0, 1 - abs(IC_first_half - IC_second_half)/2)`, splitting samples chronologically. |
| Regime Dependence | The Information Coefficient computed independently within each `regime` group (`"unknown"` for `None`, never dropped). |
| Time Stability | The Information Coefficient's range across `n` chronologically contiguous folds, converted to a `[0, 1]` score by the identical range-based convention as Feature Stability. |
| Cross-Instrument Stability | The Information Coefficient computed independently within each `instrument_class` group — constrained to Version 1's three-class scope (§10). |

Every statistic returns `None`, never a fabricated number, when it is undefined for the given sample (fewer than two observations, zero variance, fewer than two distinct buckets) — the same "never compute a metric from insufficient evidence" discipline (P-11/P-14) every other metrics module in this platform already follows.

## 7. The Validation Framework (`discovery.validation`)

Nine named methods, each returning a `ValidationMethodResult` with one of `research.validation`'s own four-value `Verdict` vocabulary (`proceed | revise | reject | insufficient_evidence`) — reused directly, never a parallel vocabulary invented here. **"If any validation method cannot be performed, the framework must explicitly report why"** — every method below reports `insufficient_evidence` with an explicit reason rather than being silently omitted.

| Method | How it works | Reused from |
|---|---|---|
| Training | A chronological split of caller-supplied samples; `proceed` at or above a disclosed minimum sample count. | — |
| Validation | The held-out remainder of the same chronological split. | — |
| Walk-forward | `research.walkforward.generate_walk_forward_windows` — direct reuse, no reimplementation. | `research.walkforward` |
| Holdout | Requires an explicitly, separately supplied `holdout_samples` argument — never autonomously carved out of a caller's own sample set. | — |
| Permutation testing | Reshuffles the *outcome* labels (never the feature values) a caller-chosen number of times, recomputing the Information Coefficient each time to build a null distribution, then reports the fraction of shuffles at least as extreme as the observed value — a classical permutation-test p-value. Has no equivalent elsewhere in this platform (`research.robustness`'s own Monte Carlo tooling reshuffles trade *order* for a drawdown statistic, never sample *labels* for a significance test). | `common.rng.SeededRng` (seeded, never the bare `random` module) |
| Bootstrap analysis | `research.robustness.bootstrap_confidence_interval` — direct reuse. `proceed` when the confidence interval clears zero. | `research.robustness` |
| Cross-regime | The Information Coefficient's sign must agree across every `regime` group with a computable value. | `discovery.feature_importance.compute_regime_dependence` |
| Cross-instrument | The identical sign-consistency check, grouped by `instrument_class`. | `discovery.feature_importance.compute_cross_instrument_stability` |
| Cross-timeframe | The identical sign-consistency check, grouped by `timeframe`. | `discovery.feature_importance.group_samples_by` |

### 7.1 "Deterministic" Means Reproducible, Not Random-Free

This platform's own established meaning of "deterministic" (docs/02 P-01: "All randomness is seeded and the seed recorded") is reproducibility given a recorded seed, not the absence of randomness — the identical precedent `research.robustness`'s own Monte Carlo/bootstrap tooling already established for Milestone 11. Permutation testing and bootstrap analysis are both seeded via `SeededRng`; every result records its own seed, so any two callers supplying the same seed and the same samples get a bit-identical result.

## 8. The Evidence Report (`discovery.evidence`)

Fifteen fields, exactly as the task brief names them:

| Field | Source |
|---|---|
| Sample count | `discovery.metrics.compute_discovery_metrics` |
| Expectancy, Win rate, Profit factor, Sharpe ratio, Sortino ratio, Martin ratio, Maximum drawdown | `discovery.metrics` — **independently reimplemented**, not imported, mirroring `paper.metrics`/`shadow.metrics`/`edge.metrics`'s own precedent, over this module's own generic `outcome_r` sample shape. |
| Stability score | `discovery.metrics.compute_stability_score` — chronological-half expectancy comparison. |
| Confidence score | This module's own disclosed definition: `sample_adequacy * stability_score`, where `sample_adequacy = min(1, sample_count / min_sample_size)` — the identical composite-score convention `edge.metrics.compute_confidence_score` already uses. |
| Feature drift | This module's own disclosed definition: the absolute difference between the chronologically later and earlier half's expectancy. |
| Regime dependence | The spread (`max - min`) of per-regime expectancy — a large spread means the realised edge is regime-specific, not universal. |
| Parameter sensitivity | The sample standard deviation of expectancy across a caller-supplied set of parameter-perturbation re-runs (each produced externally, e.g. via `research.robustness.perturb_parameter` followed by a fresh backtest — this module never runs a backtest itself). |
| Out-of-sample degradation | `1 - (out_of_sample_expectancy / in_sample_expectancy)` — mirrors `research.validation`'s own VG-03 efficiency-ratio concept, restated as a degradation figure. |
| Promotion recommendation | `discovery.evidence.recommend_promotion` — a pure function of the already-computed report (§9.2). |

**Evidence grading reuses `edge.evidence.evaluate_evidence_status` directly** — every gradable scalar field is graded `SUPPORTED`/`UNSUPPORTED`/`INSUFFICIENT_SAMPLE` by the identical three-way rule `edge.evidence.grade_edge_metrics` already applies, never a second, parallel grading scheme invented here.

## 9. The Promotion Workflow (`discovery.lifecycle`)

Eight named stages: Draft, Backtested, Validated, Shadow, Candidate, Approved, Archived, Rejected.

```
draft -> backtested -> validated -> shadow -> candidate -> approved -> archived
  |           |            |          |           |
  +-----------+------------+----------+-----------+--> rejected -> archived
```

`rejected` is reachable as a terminal branch from any pre-`approved` stage; `archived` is reachable from either `approved` or `rejected` — the identical reading `challenger.lifecycle`'s own module docstring already established for its own, differently-named stage list, applied here. Enforced structurally via an explicit legal-transition table (`LifecycleError` on any skipped/illegal jump), never merely documented. Status is never a mutable column — always the latest `discovery_events` row of `kind="lifecycle_status_changed"`.

### 9.1 "Shadow" Is a Status Label, Never a Session

This package has no import path to `aurum_core.shadow` at all (§12). Reaching the `"shadow"` promotion status records only that a human or process has judged this research unit ready for shadow observation — it never starts a real shadow session, mirrors `challenger.eligibility`'s own "structural readiness check, never starts a session" precedent exactly.

### 9.2 Promotion Must Be Driven Entirely By Deterministic Evidence

`discovery.evidence.recommend_promotion` is a pure function of an already-computed `EvidenceReport` — never re-runs a metric, never consults anything the report does not already carry (the identical "generated from tracker records only" discipline `research.promotion.recommend_promotion` already follows). It returns one of `ADVANCE_RECOMMENDED` / `HOLD_RECOMMENDED` / `REJECT_RECOMMENDED`:

- `HOLD_RECOMMENDED` when the sample count is below the disclosed minimum, or expectancy is undefined.
- `REJECT_RECOMMENDED` when expectancy is not positive, or the in-sample effect did not survive out-of-sample (`out_of_sample_degradation >= 1`).
- `ADVANCE_RECOMMENDED` otherwise.

This recommendation is persisted (`discovery.lifecycle.record_promotion_recommendation`) and is the **one and only** input `approve_research_unit` (§9.3) will ever trust.

### 9.3 Reaching "Approved" Is Human-Gated, Never Autonomous

"Manual promotion shortcuts are not permitted", read together with NG-06 ("no autonomous promotion, ever"): `discovery.lifecycle.approve_research_unit` is the **only** function in this package that may record an `"approved"` transition. It structurally refuses without all three of:

1. the research unit's current status is `"candidate"`;
2. the latest recorded promotion recommendation is `"ADVANCE_RECOMMENDED"`;
3. a non-empty human `approved_by` identity and a non-empty `approval_note`.

Mirrors `challenger.promotion.promote_challenger`'s exact precedent from Milestone 14.

## 10. Instrument Scope (Version 1)

An explicit architectural constraint, not an oversight: Version 1 officially supports **only** Forex, Metals, Indices (`discovery.vocabulary.ALL_INSTRUMENT_CLASSES`). No logic specific to Stocks, Equities, ETFs, Options, or Crypto exists anywhere in this module. Every function that accepts an instrument class treats it as an opaque, validated label — none branches on which one it is — so adding a fourth asset class later is a new literal value and a new frozenset entry, never a refactor.

## 11. Research Philosophy

The framework must never assume any trading concept is true. Fibonacci, harmonic patterns, market profile, ordinal patterns, permutation entropy, volume spread analysis, Hawkes process, and pattern clustering are named in this document, in the task brief, and in `discovery.vocabulary`'s own docstrings **only** as illustrative examples of a hypothesis category or a feature under test — never as something this module computes, endorses, or treats as validated by default. The framework exists to measure evidence, not validate beliefs (§1).

## 12. Import Permissions and Schema

`discovery` owns schema `discovery` (migration `0023`; role `aurum_discovery`; append-only — `SELECT, INSERT` only, no `UPDATE`/`DELETE`). Two tables: `research_units` (structured, immutable) and `discovery_events` (generic, append-only, `kind`-discriminated) — mirrors `challenger.champions`/`challenger.challenger_events`' own two-tier persistence pattern exactly. `FeatureExperiment`/`EvidenceReport`/`DiscoveryValidationReport` are deliberately **not** their own persisted rows (mirrors `research.reports`' own "not persisted as its own row" precedent) — only a research unit's definition and its discrete lifecycle/evidence-grade/promotion-recommendation events are ever written.

| Module | May import | Explicitly forbidden |
|---|---|---|
| `discovery` | `common`, `research` (direct — hypothesis registration, walk-forward, robustness/`SeededRng` reuse), `edge` (direct — evidence-grading reuse only; `allow_indirect_imports = "True"`, since both `research` and `edge` themselves legitimately reach much of the rest of the platform transitively) | everything else, directly — `api`, `marketdata`, `intelligence`, `strategies`, `risk`, `pipeline`, `signals`, `learning`, `registry`, `audit`, `ai_gateway`, `shadow`, `paper`, `challenger`, `probability`, `execution_analysis` |

## 13. How New Experiments Are Added

1. Register a `ResearchUnit` (`register_research_unit`) — one hypothesis, one causal mechanism, one instrument scope.
2. Assemble a `FeatureExperiment` (`create_feature_experiment`) over already-computed `FeatureSample` pairs — this module never computes the feature itself.
3. Run whichever `discovery.feature_importance` statistics are relevant, and whichever `discovery.validation` methods the available data supports — every method that cannot be run reports why, honestly, rather than being silently skipped.
4. Generate an `EvidenceReport` (`generate_and_record_evidence_report`) — this persists the overall evidence grade and the promotion recommendation the lifecycle will later require.
5. Advance the research unit's lifecycle status (`record_status_change`) as evidence accumulates through Backtested → Validated → Shadow → Candidate.
6. A human reviews the accumulated evidence and, only if `ADVANCE_RECOMMENDED` is on record, calls `approve_research_unit`.

## 14. How Evidence Accumulates

Every `discovery_events` row is append-only and timestamped — `list_status_history` and `get_latest_promotion_recommendation` always read the full, ordered history, never a single mutable snapshot. Nothing is ever overwritten or deleted (the `aurum_discovery` role has no `UPDATE`/`DELETE` grant, a DB-enforced fact). A research unit's evidence grade and promotion recommendation always reflect the *most recently generated* `EvidenceReport` — re-running the analysis with more data and calling `generate_and_record_evidence_report` again is the only way evidence "accumulates"; there is no in-place update of a prior report.

## 15. How Reproducibility Is Guaranteed

- **Reproducibility fingerprint** (§3.2): identical research-unit scope always hashes identically.
- **Seeded randomness** (§7.1): every permutation test and bootstrap analysis records the integer seed used; the same seed and the same samples always reproduce the same result, proven directly by test (`test_permutation_test_is_reproducible_given_the_same_seed`, `test_bootstrap_analysis_is_reproducible_given_the_same_seed`).
- **No look-ahead**: every chronological split (Training/Validation, Feature Stability, Time Stability) sorts by `observed_at` and never reads a sample from beyond the boundary it is evaluating.
- **Walk-forward compatible**: `research.walkforward`'s own `train_end == test_start` structural separation is reused directly, not reimplemented with a different (and possibly leaky) boundary rule.
- **Audit friendly**: every lifecycle transition, promotion recommendation, and evidence grade is a permanent, ordered, `kind`-discriminated event row — nothing this module ever decided is silently reversible.

## 16. Verification

Formatting (black), linting (ruff), `mypy --strict`, `import-lint`, and the complete test suite (150 new tests: `test_discovery_vocabulary.py`, `test_discovery_feature_experiments.py`, `test_discovery_feature_importance.py`, `test_discovery_validation.py`, `test_discovery_metrics.py`, `test_discovery_evidence.py`, `test_discovery_research_unit.py`, `test_discovery_lifecycle.py`, `test_discovery_reports.py`, `test_discovery_schema_grants.py`, `test_discovery_migration.py`, `test_discovery_import_boundary.py`) all pass — see the Milestone 20 completion report (root `README.md`) for the full verification log.
