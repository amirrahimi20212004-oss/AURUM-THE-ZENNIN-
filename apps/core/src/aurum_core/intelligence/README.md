intelligence — versioned feature engine (DOC-18) and regime research infrastructure (DOC-17). Owns schema `intelligence`. docs/03 §3, docs/17, docs/18.

## Status (Milestone 11 — one addition: `get_regime_record_by_ref`)

`intelligence.regime` gains one small read function, `get_regime_record_by_ref(classification_ref) -> RegimeRecord | None` — a point lookup by `classification_ref` (ADR-0011), alongside the existing `get_latest_regime_record` (instrument+time lookup). Added so `research`'s new regime-breakdown reporting (`research.metrics.compute_regime_breakdown`, Milestone 11) can resolve a `TradeResult.regime_record_ref` back to its regime label without `research` needing to reconstruct an instrument/time query. No other change to this module this milestone.

## Status (Milestone 3 — Deterministic Analytics, Feature Engine Foundation, and Market Regime Research Infrastructure)

### Feature engine — implemented and operational

- **Feature registry** (`feature_registry.py`): the authoritative `(feature_id, version)` catalogue (DOC-18 §5). Idempotent registration, mandatory-field validation (`research_status`, `epistemic_tier`, `status`, `output_type`), append-only — a semantic change is always a new version row.
- **Foundational features** (`features.py`): ten mechanical, descriptive-only features (DOC-18 §4, FE-P11 — no predictive claims, no trading thresholds): `candle_return`, `true_range`, `rolling_range`, `candle_body`, `candle_upper_wick`, `candle_lower_wick`, `distance_from_prev_high`, `distance_from_prev_low`, `session_id`, `rolling_data_availability`. Pure functions over `marketdata.ServedCandle` sequences; every continuous output is a `DecimalValue` (ADR-0010), never `float`; every value carries an explicit `OK`/`WARMUP` status (FE-P12 — no invented value on insufficient history).
- **FeatureEngine** (`engine.py`): orchestrates registration, candle retrieval (via `marketdata.MarketView` — the only read path into `marketdata`, look-ahead protection inherited from it, FE-P10), computation, and lineage-bearing persistence into the immutable, content-hashed `FeatureVector` (`aurum_contracts.FeatureVector`). `FEATURE_VECTOR_SCHEMA_VERSION` fixes the ten features' canonical order; the one rolling-window parameter (`FP-0001`, default 20 candles) is a real `registry.parameters` entry (ADR-0012), not a literal.
- **FeatureView** (`feature_view.py`): the read-only, time-bounded accessor over *already persisted* feature values/vectors — the feature-serving half of what a future composite market/feature view (`pipeline`, once strategies exist) would combine with `marketdata.MarketView`'s candle-serving half. Not a method on `MarketView` itself: docs/03 §4 forbids `marketdata` from importing `intelligence` (enforced by an import-linter contract in `apps/core/pyproject.toml`).

### Regime engine — infrastructure only, **not operational as of Milestone 3** (see Milestone 9 below for activation)

- **RegimeEngine** (`regime.py`): implements DOC-17 §6's exact interface — `classify(feature_vector, previous_regime_record) -> RegimeRecord` is a pure function of the documented three inputs (config version is a constant today). It **always returns `"uncertain"`**: `B-06` is open (every `RP-01`..`RP-21` threshold is unset, owned by a not-yet-written `docs/10`), so there is no condition set to evaluate. This is RE-P11's mandatory fallback, not a stub — there is no disabled/dormant branch anywhere in this file that would classify a Tier-A or Tier-B regime; reaching one requires writing condition-evaluation logic against a real threshold config, which does not exist and is out of this milestone's scope by direct instruction.
- **Tier B (`accumulation`, `distribution`) is structurally unreachable** in this engine version, not merely gated off — there is no code path that assigns `regime` to either value.
- `persist_regime_record` / `get_latest_regime_record`: append-only persistence and time-bounded read-back (RE-P8/RE-P9), giving `RegimeEngine` its own `previous_regime_record` input without any hidden in-memory state (DOC-17 §6: "the previous regime record is itself an auditable input").

### Dataset snapshots (`snapshots.py`)

`create_feature_regime_snapshot` builds an immutable, content-hashed dataset manifest (`registry.dataset_snapshot_manifests`, DOC-04 §6) directly from canonical `verified` candles via `marketdata.MarketView`. It lives here rather than in `research` because docs/03 §4's import matrix permits `intelligence` to reach `marketdata` but not `research` — `research.snapshots` re-exports this function and consumes the resulting manifest without ever touching a live table itself (docs/15 §2).

### Sessions/time (`sessions.py`)

Full mechanical implementation of `docs/07-sessions-and-time.md`: London/New York/Asian session windows, the London/NY overlap, weekend closure, the daily-candle-boundary convention (17:00 `America/New_York`, DST-aware, Aurum's own convention pending vendor reconciliation — docs/06 §8), week-open. Computed from IANA-timezone local civil time (`zoneinfo`) per calendar date, never a fixed-UTC-offset table — correct across DST transitions with no special-case code. Contains zero trading-edge claims (docs/07 §0): descriptive time classification only.

### Not implemented (out of Milestone 3 scope, by direct instruction)

No trading strategies, entry/exit rules, risk sizing, live signals, AI agents, broker execution, frontend, profitability scoring, automatic feature selection, ML classifiers, or any RP-xx/regime threshold value. `docs/14` remains unapproved (B-07); nothing here reads it.

## Status (Milestone 5 — Multi-Strategy Opportunity Engine and First Strategy Candidate)

### Two new real-time Feature Engine features, for DOC-14 (Trend Pullback)

- **`atr`** (`v1`): simple moving average of true range over the trailing `atr_period` (`FP-0002`, default 14) candles on the engine's primary timeframe. Deliberately a bounded SMA rather than Wilder's unbounded exponential smoothing — see `average_true_range`'s docstring for why (P-01: stateless recomputation from `MarketView` at every evaluation).
- **`ema_close_1h`** (`v1`): EMA of `close` on the **1h** timeframe, seeded by an SMA over a bounded `ema_period x 12`-candle burn-in window (`FP-0003`, default 50; the "x12" is DOC-14 §4's own stated lookback multiple, not invented here). The first Feature Engine feature computed from a *different* timeframe than the engine's own primary one — `FeatureEngine.evaluate()` now fetches a second, `"1h"`-timeframe candle window whenever any registered feature declares `timeframe="1h"`.
- `FEATURE_VECTOR_SCHEMA_VERSION` bumped `fv-v1` -> `fv-v2` (a new feature was added to the canonical set — this module's own documented convention for what constitutes a new vector schema version).

### News Context (`news.py`)

Deterministic interfaces for blackout windows, event severity, and minutes-until/since-event (docs/03 §3: intelligence owns "economic-calendar ingest, blackout predicate"). `evaluate_news_context` is a pure function of `(evaluation_time, calendar)`. **Milestone 69 (`docs/12` §7)**: the production default is now `calendar=None` → `calendar_status="unavailable"` — an explicit admission that no calendar was consulted, distinct from `EMPTY_CALENDAR` → `"available"`, which means a calendar genuinely was consulted and held no events in range. Both previously collapsed to `in_blackout=False`, so a system with no vendor was indistinguishable from a verified-clear one. `NewsContext.blocks_news_dependent_strategy` is the fail-closed predicate consumers gate on (blackout **or** unavailable), surfaced as the distinct reason codes `NEWS_BLACKOUT_ACTIVE` / `NEWS_CALENDAR_UNAVAILABLE`. Event taxonomy, severity tiers and blackout windows (NB-01…06, research defaults) are decided in `docs/12`; B-10 is partially resolved — no calendar vendor is credentialed yet (Phase 2). Consumed by `pipeline.eligibility`/`.validation` — never by a strategy directly, and never by an LLM to determine eligibility (task's explicit constraint).

DOC-14's own swing-point/impulse-leg/pullback-depth logic (§5) deliberately does **not** live here — see `strategies.trend_pullback.rules`'s module docstring for why (a bounded historical scan this module's single-current-value `FeatureView` interface can't serve, and a strategy-specific rule, not a shared cross-strategy descriptor).

### Local setup

Uses the same `make up` / `make check` entry points as the rest of the monorepo. Requires `AURUM_INTELLIGENCE_DATABASE_URL` (defaults to the `aurum_intelligence` role, seeded by its own migration) in addition to `AURUM_MARKETDATA_DATABASE_URL` and `AURUM_REGISTRY_DATABASE_URL` (this module reads both).

## Status (Milestone 9 — Regime Engine Activation)

### Regime engine — real and operational, thresholds are research defaults

`RegimeEngine.classify` is no longer structurally confined to `"uncertain"` — `docs/10-regime-definitions.md` (new this milestone) supplies a real, documented, priority-ordered condition set, and `regime.py` implements it exactly as written, including a full DOC-17 §7 hysteresis state machine (dwell suppression, hard-exit bypass for `bull_expansion`/`bear_expansion`, `transition` emission/resolution). `CURRENT_REGIME_ENGINE_VERSION` bumps `v1` -> `v2`; `CURRENT_REGIME_CONFIG_VERSION` replaces the old `UNCONFIGURED_REGIME_CONFIG_VERSION` placeholder with `"v1-research-defaults"` — a real config, honestly named as unvalidated (B-06 further resolved, not closed; see `docs/10` §9 for exactly what remains).

- **One new feature**: `close_price` (`v1`, primary tf, no warm-up) — `intelligence.features`' smallest possible addition (a verbatim current-close readout) needed to compare price against the existing `ema_close_1h`. `FEATURE_VECTOR_SCHEMA_VERSION` bumps `fv-v2` -> `fv-v3` accordingly.
- **Classification inputs, all already-existing**: `atr`, `true_range`, `rolling_range`, `rolling_data_availability`, `ema_close_1h`, plus the new `close_price` — no external API, no credential, nothing invented (`docs/10` §2-§3).
- **Six Tier-A regimes get a real condition**: `bull_trend`/`bear_trend`/`bull_expansion`/`bear_expansion`/`compression` each a genuine rule; `balanced_range` a disclosed residual (the structure/persistence/efficiency inputs a positive definition would need don't exist yet — `docs/10` §3.4). `transition` is hysteresis-only; `uncertain` is the RE-P11 fallback (now meaning *either* "no condition met" *or* "data insufficient," distinguished only by `condition_trace` — `docs/10` §6 explains why this repository's schema can't separate them as `docs/17` §10 envisions). **Tier B remains structurally unreachable** — proven not just by inspection but by a dedicated T-PROP test sweeping every previous-regime value (including, defensively, an impossible Tier-B "previous" record) across many feature-value combinations.
- **A genuine bug found and fixed by that same test**: the hysteresis suppression branch originally carried forward whatever value sat in `previous_regime_record.regime` verbatim when dwell wasn't yet satisfied — if that value were ever a structurally-impossible Tier B regime (never producible by this engine itself, but not something the suppression branch defensively checked for), it would have been echoed back as the *current* classification. Fixed by routing any previous regime outside the six legitimate Tier-A values through the same "nothing stable to protect" path `uncertain`/`transition` already used.
- **Strategy compatibility, proven against the real engine**: `tests/test_intelligence_regime_strategy_integration.py` feeds `RegimeEngine.classify()`'s own real output (not a hand-labelled fake, unlike every strategy test file's own `_regime_record()` helper) into `TrendPullbackStrategy`, `FailedBreakoutStrategy`, and `OpeningDriveStrategy`, confirming each proceeds past R-01 exactly when it should and rejects exactly when it shouldn't — including that Trend Pullback and Opening Drive, sharing `bull_trend`/`bear_trend` by design (`docs/25` §3), both genuinely accept the identical real record.

### What activation does not change

Every threshold is `[RESEARCH DEFAULT — UNVALIDATED]` (`docs/10` §4) — B-06 is further resolved, not closed. `activation_state="research_only"` is unchanged for all three strategies (`pipeline.strategy_bootstrap`); nothing here is live-eligible. `docs/17` §4.1's full multi-timeframe structure/persistence/efficiency/volume/macro-proximity input catalogue remains genuinely unimplemented, explicitly listed as deferred rather than approximated (`docs/10` §3.4).
