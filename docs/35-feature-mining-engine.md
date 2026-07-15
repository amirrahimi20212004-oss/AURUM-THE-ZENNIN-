# /docs/35-feature-mining-engine.md

# Project Aurum — Deterministic Feature Mining Engine

| Field | Value |
|---|---|
| Document ID | DOC-35 |
| Status | APPROVED-DRAFT (new) |
| Version | 0.1.0 |
| Written | Milestone 21, direct task instruction |
| Not a `docs/05` §8 checklist item | Like `docs/29`–`docs/34` before it, no slot in `docs/05`'s Documentation Completion Checklist or its 21 mandated capability items names a "feature mining engine". This document exists because a genuinely new module was introduced, not because a reserved document number was filled. |

Conventions: P-xx (docs/02), B-xx (docs/01 §7), `docs/18` (DOC-18, the *live* Feature Engine this module is deliberately independent of, not a restatement of), `docs/34` (DOC-34, the Research Discovery Framework this module's output feeds, without either module importing the other), ADR-0022 (this module's own architecture decision).

---

## 1. Purpose and Honesty Statement

This document defines `aurum_core.feature_mining`: the deterministic engine that computes reproducible quantitative features from caller-supplied market bars for `aurum_core.discovery` (Milestone 20) to evaluate. **This is not a strategy engine.** It generates no trade signal, ranks no strategy, executes nothing, and optimises no parameter — its sole purpose is computing reproducible quantitative features that a research process may later decide, through `discovery`'s own evidence-graded pipeline, contain predictive information or not.

**Reconciling this module with `docs/18` §1's claim that the Feature Engine is "the only authoritative source of engineered market features".** That statement governs the live/strategy-facing surface — nothing reachable through `MarketView.feature(name, version)` may come from anywhere else. `docs/18` §14 itself names the exact extension this milestone builds: *"ML feature research | Quarantined `research`-namespace features: computed only over snapshot manifests, never resolvable by MarketView/live, promoted to live registry only via DOC-15 verdict + NG-03 ADR + full lifecycle §6."* `feature_mining` is that quarantine, made concrete: every feature it computes is independently defined, independently versioned, and structurally unreachable from `MarketView`, `pipeline`, or any strategy — no import path exists (§12). A feature proven valuable here could only ever reach the live registry by an entirely separate act of someone re-implementing it inside `intelligence.features` and taking it through `docs/18` §6's own creation lifecycle; nothing in this module writes to that registry, references it, or shortcuts that process.

**What this module reuses, not duplicates**: nothing beyond `aurum_core.common` (UTC timestamp validation, `require_utc`). Every feature formula is independently implemented here, even where a name overlaps with `intelligence.features`'s own catalogue (True Range, ATR) — the same "independently reimplemented, never imported" precedent `paper.metrics`/`shadow.metrics`/`edge.metrics`/`discovery.metrics` already established across this platform, extended here to the strictest possible degree: zero cross-module `aurum_core` imports at all.

## 2. Scope and Non-Goals

In scope: the `MarketBar` input shape; the feature registry and its version-pinning discipline; preflight validation; quality scoring; a deterministic in-memory cache; thirty registered v1 features across nine categories; the orchestration layer tying all of this together (`engine.py`).

Explicitly out of scope (task brief's own list): trading strategies, trade signals, alpha discovery, portfolio optimisation, reinforcement learning, neural networks, machine learning, broker integration, order execution, risk management. This module computes numbers; it never decides anything with them.

## 3. The `MarketBar` Input Model

One already-closed price bar (`feature_mining.feature.MarketBar`) — self-contained, no import from `marketdata`/`aurum_contracts`. Only `timestamp`, `open`, `high`, `low`, `close` are mandatory; `volume`/`spread` are optional.

**Why optional, and why self-contained.** `docs/03` §5.2's own `CandleClosed` event carries no `volume` field at all ("not documented anywhere in docs/03 §5.2's own payload for this event — adding one would be exactly the speculative field this project's conventions forbid"), and no confirmed bid/ask spread feed exists for this platform (the same gap `execution_analysis.models`'s own module docstring discloses for cost data). Every Volume/Liquidity feature below reports `UNAVAILABLE` honestly when these fields are absent, never a fabricated value (P-11).

## 4. Feature Categories

Twelve named categories (`feature_mining.categories`): Trend, Momentum, Volatility, Liquidity, Volume, Market Structure, Temporal, Information Theory, Entropy, Statistical, Cross Instrument, Regime Dependent. Only nine carry a v1 feature — **Trend, Cross Instrument, and Regime Dependent are registered, reserved, zero-feature categories**, mirroring `docs/18` §14's own "reserved, no v1 entries" precedent for its Intermarket/Risk Context/Execution Context categories exactly: a category existing in the vocabulary is not a promise every category ships a feature this milestone.

## 5. Feature Metadata

Every registered feature exposes (`feature_mining.metadata.FeatureMetadata`): `feature_id`, `version`, `category`, `description`, `deterministic` (always `True`), `warmup_length`, `required_inputs`, `supported_instruments`/`supported_timeframes` (default `("*",)` — this module registers no closed instrument/timeframe vocabulary of its own; that scope lives in `discovery.vocabulary`, which this module has no import path to), `reproducibility_fingerprint` (sha256 over the definition's own fields — mirrors `discovery.research_unit.compute_research_unit_fingerprint`'s exact pattern), `computational_complexity` (descriptive only), and `evidence_grade` (always `None` at registration — this module computes feature *values*, it never grades evidence; that is `discovery.evidence`'s job, one layer up, over samples a caller assembles from this module's own `FeatureResult`s).

## 6. Feature Registry

`feature_mining.registry.FeatureRegistry` — an in-memory catalogue, not a database table (this module owns no schema; every v1 feature self-registers at import time). Refuses to overwrite an already-registered `(feature_id, version)` pair (`DuplicateFeatureError`); validates a `vN` version format (`InvalidFeatureVersionError`); `get(feature_id, version)` requires an explicit version — there is no "get me the latest" path anywhere in this module's own computation flow, mirroring `docs/18` §6's own "consumers bind to `(feature_id, version)` explicitly — never 'latest' in anything that records a decision." `get_latest_version` exists only for discovery/browsing callers.

## 7. Feature Validation

`feature_mining.validation.run_preflight` runs, in order, before any feature's own `compute` executes:

1. **Look-ahead** — no bar may carry a timestamp after `evaluation_time` (P-02) → `LOOKAHEAD_VIOLATION`, checked first, never subordinate to a mere completeness concern.
2. **Timestamp alignment / finiteness** — bars must be strictly chronologically increasing; no `NaN`/`Infinity` may appear in any OHLCV field (`MarketBar.__post_init__` already refuses these at construction — this is deliberate defense-in-depth) → `CORRUPT`.
3. **Warmup** — `len(bars) < warmup_length` → `WARMUP`.
4. **Missing data** — a declared `required_inputs` entry absent from the context (`volume`/`spread` on any bar, or `session_open`/`session_close` on the context itself) → `UNAVAILABLE`.

**Never silently repair data** (task brief's own rule, echoing P-11/P-14): nothing here reorders, imputes, clamps, or drops a bar to make a computation succeed anyway. `validate_output_range` provides structural-sanity range checking (never a market-behaviour threshold, mirroring `docs/18` §7's own distinction); `verify_reproducibility` computes a feature twice over identical input and compares — the direct, executable proof behind the `deterministic` flag.

## 8. Feature Quality

`feature_mining.quality.compute_feature_quality` scores every `FeatureResult` identically: availability (fraction of bars carrying every declared optional input), stability and drift (chronological-halves comparison, mirroring `discovery.metrics`/`discovery.feature_importance`'s own independently-reimplemented convention), coverage and warmup percentage (both capped at full), variance, a `reproducibility` flag, and a `quality_state` (`GOOD`/`DEGRADED`/`POOR`/`UNAVAILABLE`) derived from status, availability, and warmup together.

## 9. Feature Cache

`feature_mining.cache.FeatureCache` — in-memory, keyed on `(feature_id, version, instrument, timeframe, window, dataset_fingerprint)`. **"Never allow stale cache usage"** (task brief) is structural: `dataset_fingerprint` is a mandatory, non-empty key component, so any change to the underlying data is a different fingerprint and therefore a cache **miss**, never a stale hit — there is no TTL or invalidation callback to get wrong.

## 10. Statistics Utilities

`feature_mining.statistics` provides rolling mean/median/variance (sample, ddof=1, mirroring `research.metrics`/`edge.metrics`'s own convention)/standard deviation/MAD/percentile (linear interpolation)/quantile/percentile-rank/rank-transform (average-tie ranks)/z-score/normalise (min-max), plus population moment skewness/kurtosis — every rolling-window feature elsewhere in this module is built from these, never a second parallel implementation.

## 11. The Initial Feature Library (Thirty v1 Features)

| Category | Features | Count |
|---|---|---|
| Volatility | True Range, ATR, Rolling Volatility, Historical Volatility, Realized Volatility, Parkinson Volatility | 6 |
| Momentum | Rate of Change, Log Returns, Momentum | 3 |
| Statistical | Rolling Mean/Median/Variance/Stdev/Skew/Kurtosis, Z-Score | 7 |
| Volume | Relative Volume, Volume Ratio, Volume Percentile | 3 |
| Liquidity | Spread (pass-through), VWAP Distance | 2 |
| Market Structure | Range Percentile | 1 |
| Temporal | Session Position, Time Since Session Open, Time Until Session Close, Daily/Weekly/Monthly Position | 6 |
| Entropy | Return Distribution Entropy | 1 |
| Information Theory | Return Autocorrelation | 1 |

**Three genuinely distinct volatility estimators, never conflated**: Rolling Volatility is the sample standard deviation of simple returns; Historical Volatility is the sample standard deviation of log returns, annualised by a disclosed fixed factor; Realized Volatility is the root-mean-square of log returns (assumes zero mean, unannualised) — a different formula shape entirely.

**Session boundaries are explicitly caller-supplied, never derived** (P-11, applied to calendar facts): this module has no import path to `intelligence.sessions`/`docs/07`'s own session-definition logic — the three Session-scoped Temporal features report `UNAVAILABLE` honestly when `session_open`/`session_close` are absent from the context, never guessing a boundary this module was never told. Daily/Weekly/Monthly Position, by contrast, are always computable from `evaluation_time` alone (plain UTC calendar arithmetic).

**Entropy and Information Theory go beyond the task brief's literal "Initial Feature Library" enumeration** (which lists only Volatility/Momentum/Statistics/Volume/Liquidity/Market Structure/Temporal): the "Feature Categories" section separately requires this module to support all twelve named categories, and leaving two of them an empty, untestable shell would not fulfil that. Return Distribution Entropy (Shannon entropy in bits, bucketed, computed via `Decimal.ln()` — never `float`/`math.log`, mirroring `discovery.feature_importance.compute_mutual_information_bits`'s own pattern, independently reimplemented) and Return Autocorrelation (lag-1, a classical closed-form serial-dependency statistic) are both purely descriptive, non-predictive, non-machine-learning measurements.

## 12. Import Boundary

`feature_mining` imports only `aurum_core.common` — the strictest leaf contract in the platform. Unlike every other analytical module (`edge`/`probability`/`execution_analysis`/`discovery`), it needs **no** `allow_indirect_imports` exception at all, because `common` itself is stdlib-only and therefore reaches nothing transitively.

| Module | May import | Explicitly forbidden |
|---|---|---|
| `feature_mining` | `common` | everything else, directly — `api`, `marketdata`, `intelligence`, `strategies`, `risk`, `pipeline`, `signals`, `learning`, `research`, `registry`, `audit`, `ai_gateway`, `shadow`, `paper`, `challenger`, `probability`, `execution_analysis`, `discovery`, `edge` |

No module imports `feature_mining` back. A caller connecting this module's `FeatureResult`s to `discovery.feature_experiments.FeatureSample` does so externally — neither module imports the other.

## 13. Determinism Guarantees

- **Given identical input data, output is always identical** (task brief's own core requirement): every computation is a pure function of its `FeatureComputationContext`; no wall clock, no network, no random source is read inside any feature's own `compute` callable. `computed_at` (a bookkeeping timestamp, not a market fact) is the one field that legitimately varies between calls — `reproducibility_fingerprint` and `value` never do, proven directly by `verify_reproducibility` and by `test_compute_feature_is_reproducible`.
- **Reproducibility fingerprint** incorporates the exact bars supplied (`engine.compute_feature_result_fingerprint`), distinct from the definition-level fingerprint on `FeatureMetadata` (which never varies with data) — two calls with identical `feature_id`/`version`/`context` always fingerprint identically; a single differing bar changes it.
- **No look-ahead**: `run_preflight`'s first check is always the look-ahead check, ahead of every other concern.
- **Version pinning is structural** (§6): nothing in this module's own computation path resolves "latest."

## 14. Verification

Formatting (black), linting (ruff), `mypy --strict`, `import-lint`, and the complete test suite (145 new tests across fifteen test files, one per source file plus the import-boundary adversarial proof) all pass — see the Milestone 21 completion report (root `README.md`) for the full verification log.
