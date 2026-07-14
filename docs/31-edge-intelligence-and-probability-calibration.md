# /docs/31-edge-intelligence-and-probability-calibration.md

# Project Aurum — Edge Intelligence and Probability Calibration Engine

| Field | Value |
|---|---|
| Document ID | DOC-31 |
| Status | APPROVED-DRAFT |
| Version | 0.1.0 |
| Resolves | No blocker (mirrors `docs/29`/`docs/30`'s own precedent: a genuinely new research capability the roadmap did not previously name — see §1) |
| Written | Milestone 16, per direct instruction: "This milestone is a research milestone only." |
| Scope discipline | This document owns `aurum_core.edge`'s data model, calibration/edge-metric formulas, report shapes, and their documented limitations/minimum-sample requirements. It does not own regime classification (`docs/17`), feature engineering (`docs/18`), or any strategy's own trading rules — it consumes whatever a caller already has and records/analyses it. |

Conventions: P-xx (DOC-02), B-xx (DOC-01 §7), T-xx (DOC-02 §4), ADR-0003/ADR-0010 (numeric determinism).

---

## 1. Purpose and Honesty Statement

`aurum_core.edge` exists to answer one question scientifically, per completed trade and in aggregate: **does this setup possess measurable statistical edge, and how well-calibrated is its own stated probability estimate against what actually happened?** It is not a trade generator, not an optimiser, not a promotion mechanism, and not a machine-learning model of any kind. Every calculation in this module is exact, closed-form `Decimal` arithmetic over already-recorded observations — no fitting, no simulation, no randomness, no AI.

`docs/05` §8's Documentation Completion Checklist names no "edge intelligence" or "probability calibration" deliverable, and AC-05-1's 21 mandated capability items have no such entry either — this is a genuinely new research capability this milestone introduces, exactly the same honest disclosure `docs/29`/`docs/30` (Milestones 13/14) already made for Paper Trading and the Champion-Challenger laboratory.

**A significant number of fields this module records have no computation anywhere in this codebase.** `docs/17` (regime engine) and `docs/18` (feature engine) — both read in full before this document was written — define a closed feature catalogue that does not include order blocks, fair value gaps, SMT divergence, liquidity sweeps, premium/discount zones, or equal highs/lows; `strategies.opening_drive` (`docs/25`) is a different, single-window drive/trigger detector, not a multi-timeframe classical Opening-Range-Breakout classifier. Every such field on `EdgeObservation` is therefore **explicitly caller-supplied and optional** — this module records what it is told, never what it infers (P-11). See `aurum_core.edge.observations`'s own module docstring for the complete list and rationale.

## 2. Scope

**In scope**: recording completed trades as immutable observations (§3); a closed ORB research vocabulary (§4); probability calibration statistics (§5); edge/robustness metrics (§6); structured, recommendation-free reports (§7).

**Explicitly out of scope** (task brief's own list, restated here for traceability): no AI, no LLM, no neural networks, no machine learning, no broker integration, no live execution, no strategy optimisation, no automatic parameter tuning, no automatic promotion, no hidden heuristics, no probabilistic randomness. Nothing in this module bypasses or reorders the existing research → validation → shadow → paper → challenger pipeline (`docs/15`, `docs/27`, `docs/29`, `docs/30`) — `edge` has no import path to any of those modules (ADR-0017) and none of them currently imports `edge` back; wiring automatic observation-recording into `research.execution`/`paper.broker`'s live trade-completion path is a deliberately deferred follow-up decision, not built this milestone.

## 3. Edge Observation

`aurum_core.edge.observations.EdgeObservation` — one immutable, append-only record per completed trade (`edge.models.EdgeObservationRow`, schema `edge`, role `aurum_edge`, SELECT/INSERT only).

### 3.1 Always-known fields (required)

| Field | Type | Meaning |
|---|---|---|
| `observation_id` | `str` | Opaque identifier, unique, never reused. |
| `source_reference` | `str` | Opaque, caller-supplied pointer back to whatever produced the underlying trade (a `research` experiment/trade id, a `paper` position id, or any other string) — never a cross-schema foreign key (no schema in this platform has one). |
| `recorded_at` | `datetime` (UTC) | When this row was actually inserted (system clock). |
| `strategy_id` | `str` | |
| `setup_type` | `str` | Free-form, including — but not limited to — the ORB vocabulary (§4). |
| `direction` | `"long"` \| `"short"` | |
| `session` | `str` | Caller-classified (e.g. via `intelligence.sessions.classify_session`, which `edge` does not import — the caller resolves it and supplies the label). |
| `entry_time` | `datetime` (UTC) | |
| `day_of_week` | `int` | **Derived, never caller-supplied**: ISO weekday of `entry_time`, UTC — 1=Monday … 7=Sunday. UTC, not session-local; a disclosed, fixed convention. |
| `time_of_day_seconds` | `int` | **Derived, never caller-supplied**: seconds since UTC midnight on `entry_time`'s own date (0–86399). |
| `outcome` | `"win"` \| `"loss"` \| `"breakeven"` \| `"unresolved"` | **Derived, never caller-supplied**: from `r_multiple`'s sign (`> 0` win, `< 0` loss, `== 0` breakeven, `None` unresolved) — a stored observation can never contradict its own R value. |

### 3.2 Structural/context fields (optional, caller-supplied)

`market_regime`, `volatility_regime`, `trend_state`, `market_structure_state`, `liquidity_sweep_status`, `orb_status`, `vwap_relationship`, `premium_discount`, `order_block_present`, `fvg_present`, `smt_present`, `equal_highs_lows_present` — every one of these has **no detector anywhere in this codebase** (§1). Free-form strings/booleans, `None` when not supplied.

### 3.3 Planned trade geometry / probability (optional, caller-supplied)

`planned_reward_risk_ratio`, `stop_distance`, `target_distance`, `atr`, `expected_probability` (∈ [0, 1]), `base_probability` (∈ [0, 1]).

### 3.4 Realised outcome facts (optional, caller-supplied)

`r_multiple`, `holding_time_seconds` (≥ 0), `mae`, `mfe`, `slippage`, `spread`, `drawdown_contribution`.

### 3.5 Numeric storage convention

Every `Decimal`-typed field is stored as a plain nullable `String` (exact decimal text, `str(value)`/`Decimal(value)` round-trip) — the same convention `research.models.TradeRow` already uses, not `risk_decisions`' mantissa+scale pair columns (reserved for `DecimalValue`-typed exact wire values; edge observations are descriptive research data, not wire-exact broker prices).

## 4. ORB Research Support

`aurum_core.edge.orb` registers Opening Range Breakout as a first-class, **named** research setup — a closed vocabulary, not an executable detector (§1).

| Constant | Values |
|---|---|
| `OrbVariant` | `"orb_5m"`, `"orb_15m"`, `"orb_30m"` |
| `OrbRejectionType` | `"wick_rejection"`, `"close_rejection"`, `"no_rejection"` |

Corresponding `EdgeObservation` fields (all optional): `orb_variant`, `orb_breakout_confirmed`, `orb_retest_occurred`, `orb_false_breakout`, `orb_confirmation_method` (free-form), `orb_retest_distance`, `orb_rejection_type`, `orb_time_after_open_seconds`.

## 5. Probability Calibration (`aurum_core.edge.calibration`)

All statistics operate over a group of `EdgeObservation`s the caller supplies (e.g. everything for one `setup_type`, or one `strategy_id`).

| Statistic | Formula | Limitations | Minimum sample |
|---|---|---|---|
| Observed Win Rate / Base Rate | `wins / (wins + losses)` | Breakeven and unresolved trades excluded from the denominator entirely (not counted as either) — a binary calibration target has no honest encoding for "exactly broke even". | None below which the result is fabricated — `None` with zero resolved (win/loss) trades. |
| Estimated Probability / Expected Win Rate | `mean(expected_probability)` over observations that stated one | Silently excludes any observation with no stated probability — not imputed. | `None` with no stated probabilities. |
| Calibration Ratio | `estimated_probability / observed_win_rate` | `None` if `observed_win_rate == 0` (nothing to divide by). | Same as its two inputs. |
| Calibration Error | `abs(estimated_probability - observed_win_rate)` | Whole-sample, unbucketed — a coarse aggregate figure only. | Same as its two inputs. |
| Brier Score | `(1/N) * sum((p_i - o_i)^2)`, `o_i ∈ {0, 1}` | Standard (Brier, 1950); breakeven/unresolved excluded (no honest 0/1 encoding). | **30** resolved-and-stated observations (`MIN_SAMPLE_SIZE_FOR_CALIBRATION`, `[RESEARCH DEFAULT — UNVALIDATED]`, a conventional statistical rule-of-thumb, not derived from this platform's own trade data). |
| Reliability Diagram / Calibration Curve / Probability Buckets / Bucket Sample Counts | 10 equal-width buckets over `[0, 1]`; per bucket: sample count, mean predicted probability, observed win rate | `p = 1.0` falls in the last bucket, not a new one; empty buckets report `None`, never a fabricated midpoint. | Per-bucket; a bucket's own two statistics are `None` if it is empty. |
| Expected Calibration Error (ECE) | Sample-count-weighted mean, across non-empty buckets, of `abs(mean_predicted - observed_rate)` | Standard (Naeini et al. 2015; Guo et al. 2017). | `None` if every bucket is empty. |
| Maximum Calibration Error (MCE) | `max` over non-empty buckets of `abs(mean_predicted - observed_rate)` | Surfaces the single worst bucket — an average (ECE) can mask it. | Same as ECE. |
| Confidence Distribution | Histogram of stated `expected_probability` values alone, independent of outcome | Describes stated confidence, not its accuracy (that is the reliability diagram's job). | None — always computable, possibly empty. |
| Probability Drift | Two-period (`earlier`/`later`, caller-supplied split) delta in Estimated Probability and Observed Win Rate | **No trend line is fitted** — a fitted trend would be a predictive model, prohibited by "No probabilistic randomness... No machine learning". The caller chooses the split; this module does not. | Same as Estimated Probability/Observed Win Rate per period. |
| Confidence Drift | Two-period delta in the **population standard deviation** (`ddof=0`, pure `Decimal`, never `statistics.pstdev`'s `float` path) of stated probability | Measures dispersion, not level (that is Probability Drift's job). | **2** stated probabilities per period (standard deviation undefined below two points). |

`generate_calibration_report` assembles every statistic above into one `CalibrationReport`, plus `meets_minimum_sample: bool` (resolved count ≥ 30) — every numeric field is still computed below that threshold (partial evidence is shown), but the report flags honestly that it should not yet be trusted.

## 6. Edge Metrics (`aurum_core.edge.metrics`)

Independently reimplemented from `research.metrics`'s own formulas (not imported — `edge` has no import path to `research`), the identical "different data shape, independent but parallel implementation, formula conventions mirror exactly" choice `paper.metrics`/`shadow.metrics` already made in Milestones 12/13.

| Metric | Formula | Limitations | Minimum sample |
|---|---|---|---|
| Expected Value / Expected R / Expectancy | `mean(r_multiple)` over resolved trades — **one quantity, three names**, computed once | Includes breakeven (r=0) trades. | `None` with zero resolved trades. |
| Win Rate / Loss Rate | `wins / resolved`, `losses / resolved`; **includes breakeven in the denominator** (unlike calibration's win-rate, which excludes it — a plain ratio has no need for a binary target). | See denominator note. | `None` with zero resolved trades. |
| Profit Factor | `gross_profit / abs(gross_loss)` | `None` with no losses (never reported as infinite). | Same. |
| Payoff Ratio | `average_win / abs(average_loss)` | Compares *typical size*, not sums (distinct from Profit Factor). | `None` without at least one win and one loss. |
| Kelly Fraction | `f* = win_rate - loss_rate / payoff_ratio` | **RESEARCH ONLY — never wired into `risk.sizing`.** Assumes stationary, true `p`/`b`; full Kelly is aggressive (no fractional damping applied); assumes independent trials. Negative results reported honestly, never clamped. | `None` without both inputs, or `payoff_ratio == 0`. |
| Sharpe Ratio | `mean(R) / sample_stdev(R)` (ddof=1) | Per-trade dispersion only — no trade-frequency annualisation. | **2** resolved observations; `None` at zero variance. |
| Sortino Ratio | `mean(R) / downside_stdev(R)` | Downside-only denominator (population, not sample). | **2** below-target (R<0) observations. |
| Ulcer Index | `sqrt(mean(drawdown_pct^2))` over the cumulative R curve | Computed over cumulative **R**, not currency equity (`paper.metrics` owns currency drawdown). | `None` if the running peak is never above zero. |
| Max Drawdown | Peak-to-trough drop in cumulative R, in recorded order | Same formula as `research.metrics.max_drawdown`. | `None` with zero resolved trades. |
| Recovery Factor | `sum(R) / max_drawdown(R)` | `None` if max drawdown is `None` or zero. | Same as Max Drawdown. |
| Risk of Ruin | `((1 - edge) / (1 + edge)) ** risk_units`, `edge = win_rate - loss_rate` | **Approximation only** — assumes symmetric win/loss size (a real strategy's payoff ratio is rarely exactly 1:1); no simulation-based generalisation is computed (that would require random trial generation, prohibited by "No probabilistic randomness"). Assumes independent, identically-distributed trials. `None` if `risk_units <= 0` or `edge >= 1`. | Caller supplies `risk_units` explicitly (this module has no bankroll/risk-fraction concept). |
| Sample Adequacy Score | `min(1, resolved_count / 30)` | This module's own definition — a linear ramp, not a statistical test. `[RESEARCH DEFAULT — UNVALIDATED]` denominator (`MIN_SAMPLE_SIZE_FOR_EDGE_METRICS`). | Always computable (never `None`). |
| Consistency Score | `clamp(abs(sharpe_ratio) / 3, 0, 1)` | This module's own definition — arbitrary but fixed, documented scaling constant. | Same as Sharpe Ratio. |
| Edge Score | `clamp((expectancy + 1) / 2, 0, 1)` | This module's own definition — arbitrary but fixed linear mapping. | Same as Expectancy. |
| Confidence Score | `sample_adequacy_score * (1 - calibration_error)` | This module's own definition — multiplicative, so either a small sample or poor calibration pulls the whole score down. | `None` without a computable calibration error. |

## 7. Edge Reports (`aurum_core.edge.reports`)

Every function answers exactly one question with **structured data only — no verdict, no recommendation** (task brief: "No recommendations. Only observations.").

| Question | Function | Notes |
|---|---|---|
| How strong is the edge? | `edge.metrics.generate_edge_metrics` | §6. |
| How large is the sample? | `EdgeMetrics.sample_adequacy_score`/`resolved_count` | §6. |
| Is calibration improving? | `generate_calibration_trend_report` | Chronological half-split; no trend line fitted. |
| Is confidence justified? | `EdgeMetrics.confidence_score` | §6. |
| Is the edge regime dependent? | `compute_regime_dependency_report` | Groups by `market_regime` (`"unknown"` if absent — never dropped). |
| Is the edge session dependent? | `compute_session_dependency_report` | Groups by `session`. |
| Is the edge weekday dependent? | `compute_weekday_dependency_report` | Groups by ISO weekday (UTC), as a string label. |
| Does edge decay over time? | `compute_edge_decay_report` | Splits into `fold_count` (default 4) equal chronological folds; **no trend line fitted**. |

**Robustness Score** and **Edge Stability Score** live in `reports.py`, not `metrics.py`, because both need more than a flat observation list: Robustness Score is the fraction of *qualifying* (≥ 5 resolved trades, `MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY`, `[RESEARCH DEFAULT — UNVALIDATED]`) regime/session/weekday groups with positive expectancy, averaged across dimensions with at least one qualifying group; Edge Stability Score is the fraction of qualifying chronological folds whose expectancy sign matches the whole-sample sign. Both are this module's own definitions, `None` without any qualifying group/fold.

`generate_edge_report` assembles every report above into one `EdgeReport`.

## 8. Testing

`test_edge_observations.py` (recording, validation, derivation determinism, listing), `test_edge_schema_grants.py`/`test_edge_migration.py` (T-SCHEMA, append-only enforcement, PK/unique constraints, both directions of schema isolation), `test_edge_import_boundary.py` (adversarial proof of the `edge is common-only` contract, mirroring Milestone 15 Part B's approach), `test_edge_calibration.py`/`test_edge_metrics.py`/`test_edge_reports.py` (pure, no database — every formula, every documented limitation, every minimum-sample gate). No test is skipped; no assertion is weakened to pass.

## 9. Non-Goals

No AI, no LLM, no neural networks, no machine learning, no broker integration, no live execution, no strategy optimisation, no automatic parameter tuning, no automatic promotion, no hidden heuristics, no probabilistic randomness. No new SMC/ORB detection algorithm. No automatic wiring into `research.execution`/`paper.broker`'s trade-completion path (deferred, disclosed).

## 10. Acceptance Criteria

- [x] AC-31-1: Every field on `EdgeObservation` is documented, including which are derived vs. caller-supplied, and why (§3).
- [x] AC-31-2: Every calibration statistic states its formula, limitations, and minimum sample requirement (§5).
- [x] AC-31-3: Every edge metric states its formula, limitations, and minimum sample requirement (§6).
- [x] AC-31-4: Every report is recommendation-free structured data (§7).
- [x] AC-31-5: `edge`'s import boundary (common-only, no module imports it back) is stated and adversarially tested (§8, ADR-0017).
- [x] AC-31-6: No AI/ML/randomness anywhere in this module (§1, §9).

---
*End of DOC-31.*
