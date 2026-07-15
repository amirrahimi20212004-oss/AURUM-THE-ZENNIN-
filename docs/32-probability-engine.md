# /docs/32-probability-engine.md

# Project Aurum — Probability Decision Engine

| Field | Value |
|---|---|
| Document ID | DOC-32 |
| Status | APPROVED-DRAFT |
| Version | 0.1.0 |
| Resolves | No blocker (mirrors `docs/29`/`docs/30`/`docs/31`'s own precedent: a genuinely new research capability the roadmap did not previously name — see §1) |
| Written | Milestone 18, per direct instruction: "This engine is NOT an AI. It is a deterministic statistical engine." |
| Scope discipline | This document owns `aurum_core.probability`'s Bayesian model, confidence-interval formula, conditioning dimensions, and report shapes. It does not own `edge`'s own observation schema, calibration formulas, or edge metrics (`docs/31`) — it consumes `edge`'s already-computed data and adds a Bayesian win-probability layer and a confidence-interval layer on top. |

Conventions: P-xx (DOC-02), B-xx (DOC-01 §7), T-xx (DOC-02 §4), ADR-0003/ADR-0010 (numeric determinism), `docs/31` (Edge Intelligence and Probability Calibration Engine — the module this document's own engine reads from).

---

## 1. Purpose and Honesty Statement

`aurum_core.probability` exists to answer one question scientifically, per conditional slice of history: **given everything observed so far, what is the probability that a setup like this one achieves its target before its stop, and how much should that estimate be trusted?** It is not a trade generator, not a prediction model, not an optimiser, and not a machine-learning model of any kind. Every number in this module is either exact, closed-form `Decimal` arithmetic (a Beta-Binomial Bayesian conjugate update; a normal-approximation confidence interval) or a direct, unmodified reuse of `aurum_core.edge`'s own already-computed statistics (`docs/31`) — no fitting, no simulation, no randomness, no AI.

`docs/05` §8's Documentation Completion Checklist names no "probability decision engine" deliverable, and AC-05-1's 21 mandated capability items have no such entry either — this is a genuinely new research capability this milestone introduces, exactly the same honest disclosure `docs/29`/`docs/30`/`docs/31` (Milestones 13/14/16) already made for their own new modules.

**One conditioning dimension the task brief names has no underlying data field.** "Risk Profile" is listed among the required CONDITIONAL PROBABILITIES dimensions, but `EdgeObservation` (`docs/31` §3) carries no `risk_profile`/`risk_profile_version` field — `risk.profile.RiskProfile` is a `risk`-module concept `edge` never recorded a reference to, and neither `edge` nor `probability` has an import path to `risk`. §6.7 below states this honestly and documents the caller-supplied-resolver fallback this module uses instead of fabricating a grouping.

## 2. Scope

**In scope**: the Beta-Binomial Bayesian model (§3); the confidence interval derived from it (§4); calibration, reused unchanged from `edge` (§5); eight conditioning dimensions and their reports (§6–§7); evidence rules (§8); ranking reports (§7.2).

**Explicitly out of scope** (task brief's own list, restated here for traceability): no AI, no LLM, no neural networks, no machine learning, no optimisation, no prediction models, no probabilistic randomness. This module does not modify `edge`'s own recorded observations, calibration formulas, or edge metrics in any way — every `edge`-sourced figure in a `ProbabilityEstimate` (§3.4) is `edge`'s own value, read through `edge`'s public interface, never recomputed a second, potentially-diverging way. This module does not modify `research`, `shadow`, `paper`, or `challenger` in any way, and has no import path to any of them.

## 3. The Bayesian Model (`aurum_core.probability.bayesian`)

### 3.1 Why Beta-Binomial

A trade's outcome, restricted to `"win"`/`"loss"` (`"breakeven"`/`"unresolved"` excluded — identical binary-target restriction to `edge.calibration`'s own convention, since a 0/1 Bernoulli target has no honest encoding for "exactly broke even" or "not yet resolved"), is modelled as one Bernoulli trial with unknown win probability `p`. The Beta distribution is the *conjugate prior* for a Bernoulli/Binomial likelihood — a fixed fact of exponential-family conjugacy, not a fitted or searched-for relationship:

```
Prior:      p ~ Beta(alpha_0, beta_0)
Likelihood: wins ~ Binomial(n, p),  n = wins + losses
Posterior:  p | data ~ Beta(alpha_0 + wins, beta_0 + losses)
```

### 3.2 Prior

`alpha_0 = beta_0 = 1` — the uniform distribution over `[0, 1]`, i.e. Laplace's rule of succession. **[RESEARCH DEFAULT — UNVALIDATED]**, a standard, maximally non-informative textbook default (Jeffreys' `Beta(0.5, 0.5)` is a common alternative), not fit to any observed trade data — the same disclosure discipline every other unvalidated constant in this platform already carries (e.g. `docs/27`'s VG-xx register).

### 3.3 Posterior mean and variance (closed form)

```
mean(p)     = alpha / (alpha + beta)
variance(p) = (alpha * beta) / ((alpha + beta)^2 * (alpha + beta + 1))
```

Both are the Beta distribution's own standard formulas — no numerical Beta-quantile inversion is required for either, which is why neither needs an iterative root-find (this platform's "no ML, no optimisation, no randomness" numeric discipline, ADR-0003/ADR-0010, admits only closed-form `Decimal` arithmetic).

### 3.4 Incremental updating ("historical observations update probability estimates; new evidence changes posterior probabilities")

Conjugate updating is associative: updating a prior with observations `{A, B}` in one call produces the identical posterior as updating with `A` first, then updating that result with `B` — `alpha`/`beta` are sums of independent win/loss counts either way. `update_posterior` exploits this directly (adds a new batch's wins/losses onto whatever posterior it is given, never restarting from the original prior); `test_probability_bayesian.py` proves batch-vs-sequential equivalence directly.

## 4. The Confidence Engine (`aurum_core.probability.confidence`)

### 4.1 Method: a normal approximation to the Beta posterior

```
half_width = z * sqrt(variance)
lower      = clamp(mean - half_width, 0, 1)
upper      = clamp(mean + half_width, 0, 1)
```

`z = 1.959963985` (the standard normal distribution's 97.5th percentile — the textbook constant for a two-sided ~95% interval; `docs/27` VG-07 uses the identical `0.95` confidence level for its own, differently-shaped bootstrap interval). This is a **disclosed approximation, not an exact Beta quantile** — the exact quantile requires numerically inverting the incomplete Beta function, an iterative root-find this platform's closed-form-only numeric discipline does not admit. The approximation is accurate once `alpha + beta` is not tiny, which is guaranteed here since `confidence_interval` is only ever populated once a group already clears `MIN_SAMPLE_SIZE_FOR_PROBABILITY` (§8.1).

### 4.2 Why it narrows with sample size

`variance`'s own formula (§3.3) divides by `(alpha + beta + 1)`, which grows with every resolved observation — "wide when sample size is low, narrow when evidence is strong" falls out of the formula itself; no separate heuristic was added.

### 4.3 Why it widens with poor calibration ("confidence must decrease when evidence quality decreases")

Before computing the half-width, `variance` is inflated: `variance * (1 + calibration_error)`, where `calibration_error` is `edge.calibration.compute_calibration_error`'s own already-computed figure (`docs/31` §5), never recomputed. This is this module's own definition (mirroring `edge.metrics`'s own disclosed "arbitrary but fixed, documented" composite-score convention, e.g. Consistency Score) — a poorly-calibrated history should not earn as narrow an interval as an equally-sized, well-calibrated one, and `1 + calibration_error` is the simplest monotonic, always-`>= 1` choice available without an unexplained scaling constant.

## 5. Calibration (`aurum_core.probability.calibration`)

This module computes nothing of its own for calibration — every function (reliability curves, Expected/Maximum Calibration Error, confidence/probability drift, Brier score, calibration reports) is `edge.calibration`'s own already-implemented formula (`docs/31` §5), imported and re-exported unchanged. Reimplementing any of these a second way would create exactly the two-parallel-computations risk `edge.calibration`'s own module docstring already warns against.

## 6. Conditional Probabilities (`aurum_core.probability.filters`)

Eight dimensions, exactly the task brief's own list. Six mirror `edge.reports`' own grouping keys (`docs/31` §7) exactly, so a `probability` conditional report and the equivalent `edge` dependency report always agree on how observations are grouped:

| # | Dimension | Grouping key | Fallback label |
|---|---|---|---|
| 1 | Strategy | `strategy_id` | — (always present) |
| 2 | Regime | `market_regime` | `"unknown"` |
| 3 | Session | `session` | — (always present) |
| 4 | Weekday | ISO weekday of `entry_time`, as a string | — (always present) |
| 5 | ORB Type | `orb_variant` | `"not_orb"` |
| 6 | Confidence Bucket | equal-width `expected_probability` bucket (`width = 1 / bucket_count`, default 10 buckets) | `"unknown"` |
| 7 | Risk Profile | **caller-supplied resolver** — see §6.7 | `"unknown"` (always, without a resolver) |
| 8 | Time Window | equal-width `time_of_day_seconds` bucket (`width = 86400 // window_count`, default 24 hourly buckets) | — (always present) |

### 6.7 Honesty note: Risk Profile

`EdgeObservation` carries no field identifying which `risk.profile.RiskProfile` was in effect for a trade — `edge` (Milestones 16/17) never recorded one, and neither `edge` nor `probability` has an import path to `risk`. `group_by_risk_profile`/`compute_risk_profile_probability_report` accept an optional `risk_profile_of: Callable[[EdgeObservation], str | None]` resolver; without one (the default), every observation groups under `"unknown"` — an honest statement that this dimension is currently unavailable from stored data, never a fabricated split. This mirrors the identical "explicit, caller-supplied, never autonomously fetched" precedent `edge.observations` already established for its own Smart-Money-Concept/ORB fields (`docs/31` §1/§3.2).

## 7. Reports (`aurum_core.probability.reports`)

### 7.1 Conditional-probability reports

One `compute_*_probability_report` function per §6 dimension — groups observations, calls `probability.engine.estimate_probability` once per group, returns `tuple[GroupedProbability, ...]` sorted by label.

### 7.2 Ranking reports

Every question the task brief names, answered by sorting already-computed estimates — never a second, independent computation of the same figure:

| Question | Function | Ranked by |
|---|---|---|
| Highest probability setups | `find_highest_probability_setups` | `win_probability`, descending |
| Lowest probability setups | `find_lowest_probability_setups` | `win_probability`, ascending |
| Strongest statistical edge | `find_strongest_edge` | `expected_r_multiple` (= `edge_metrics.expectancy`), descending |
| Weakest statistical edge | `find_weakest_edge` | `expected_r_multiple`, ascending |
| Largest calibration errors | `find_largest_calibration_errors` | `calibration_error`, descending |
| Largest confidence changes | `find_largest_confidence_changes` | `abs(edge.compute_confidence_drift(...).delta)` per strategy, descending |
| Most stable strategies | `find_most_stable_strategies` | `edge.compute_edge_stability_score(...)` per strategy, descending |
| Least stable strategies | `find_least_stable_strategies` | same, ascending |

"Setups" rankings (the first five rows) are computed over the Strategy dimension (§6, row 1) by this module's own disclosed convention — see `generate_probability_report`'s own docstring for the reasoning and for how a caller substitutes a `setup_type`-scoped ranking instead. `None` rank values (an ungraded or insufficient-sample estimate) are always excluded from a ranking, never sorted as if they were zero or negative infinity. `generate_probability_report` assembles every report above, plus the whole-population estimate, into one `ProbabilityReport`.

## 8. Evidence Rules

### 8.1 Never-fabricate rule

`MIN_SAMPLE_SIZE_FOR_PROBABILITY = 30` (`probability.validation`, matching `edge.metrics`/`edge.calibration`'s own identical convention). Below this many resolved (win/loss) observations, `probability.engine.estimate_probability` sets `win_probability`, `loss_probability`, and `confidence_interval` to `None` — not merely flagged, genuinely absent, satisfying the task brief's "Only combinations with statistically sufficient evidence may produce probabilities... Otherwise return: INSUFFICIENT_SAMPLE. Never fabricate values" literally. `edge_metrics`/`calibration` themselves keep `edge`'s own looser convention (computed-but-flagged below their own thresholds, `docs/31` §5/§6) since those are `edge`'s own objects, reused unchanged — the stricter, genuinely-absent rule applies only to this module's own novel outputs (win/loss probability, confidence interval).

### 8.2 Every output's mandatory fields

Every `ProbabilityEstimate` carries: **Evidence Grade** (`evidence_grade`, SUPPORTED/UNSUPPORTED/INSUFFICIENT_SAMPLE, `edge.evidence.evaluate_evidence_status` applied to `win_probability`), **Sample Size** (`sample_count`/`resolved_count`), **Calibration Status** (`calibration_status`, the identical three-way grade applied to `edge.calibration`'s own `calibration_error` against its own `MIN_SAMPLE_SIZE_FOR_CALIBRATION`), **Confidence Interval** (`confidence_interval`, §4), and **Data Freshness** (`data_freshness`: earliest/latest `recorded_at` and the span between them, derived from real data, never fabricated).

## 9. Schema-less Design

`aurum_core.probability` owns no Postgres schema, role, table, or migration. Every function is a pure reduction over an `EdgeObservation` list a caller already has — identical in shape to `edge.calibration`/`edge.metrics`/`edge.reports` themselves, none of which have their own table either (they read `edge.edge_observations` on demand, `docs/31` §3/§5–§7). See ADR-0019 §"Decision" for the full rationale, including why no migration `0023` was created.

## 10. Testing

`test_probability_bayesian.py` (posterior arithmetic, batch-vs-sequential-update equivalence, prior-only edge case), `test_probability_confidence.py` (interval narrows with sample size, widens with calibration error, clamped to `[0, 1]`), `test_probability_calibration.py` (delegation-only, proves no reimplementation drift), `test_probability_filters.py` (all eight dimensions, every fallback label, Risk Profile's resolver behaviour), `test_probability_validation.py`, `test_probability_engine.py` (assembly, never-fabricate rule at and below the threshold), `test_probability_reports.py` (every conditional and ranking report, `generate_probability_report`), `test_probability_import_boundary.py` (adversarial proof of the widened `edge` consumer contract). No test is skipped; no assertion is weakened to pass.

## 11. Non-Goals

No AI, no LLM, no neural networks, no machine learning, no optimisation, no prediction models, no probabilistic randomness. No new data collection — every input is an already-persisted `EdgeObservation` `edge` (or a future ingestion caller) already recorded. No change to `edge`'s own observations, calibration, or metrics computations. No Monte Carlo drawdown simulation (§ "Expected Drawdown" honesty note, `probability/README.md`). No Risk Profile conditioning without a caller-supplied resolver (§6.7).

## 12. Acceptance Criteria

- [x] AC-32-1: Every equation this module uses (posterior mean/variance, confidence interval, calibration-error inflation) is stated in full, once, in this document and in the implementing module's own docstring (§3, §4).
- [x] AC-32-2: Every conditioning dimension states its grouping key and fallback label, including the one with no real data source (§6, §6.7).
- [x] AC-32-3: No probability-shaped output is ever returned below the minimum sample threshold — proven by a dedicated test at exactly the boundary (§8.1).
- [x] AC-32-4: Every report is recommendation-free structured data (§7).
- [x] AC-32-5: `probability`'s import boundary (`common`/`edge` only, read-only, no module imports it back) is stated and adversarially tested (§9, ADR-0019).
- [x] AC-32-6: No AI/ML/randomness anywhere in this module (§1, §11).

---
*End of DOC-32.*
