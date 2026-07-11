intelligence — versioned feature engine (DOC-18) and regime research infrastructure (DOC-17). Owns schema `intelligence`. docs/03 §3, docs/17, docs/18.

## Status (Milestone 3 — Deterministic Analytics, Feature Engine Foundation, and Market Regime Research Infrastructure)

### Feature engine — implemented and operational

- **Feature registry** (`feature_registry.py`): the authoritative `(feature_id, version)` catalogue (DOC-18 §5). Idempotent registration, mandatory-field validation (`research_status`, `epistemic_tier`, `status`, `output_type`), append-only — a semantic change is always a new version row.
- **Foundational features** (`features.py`): ten mechanical, descriptive-only features (DOC-18 §4, FE-P11 — no predictive claims, no trading thresholds): `candle_return`, `true_range`, `rolling_range`, `candle_body`, `candle_upper_wick`, `candle_lower_wick`, `distance_from_prev_high`, `distance_from_prev_low`, `session_id`, `rolling_data_availability`. Pure functions over `marketdata.ServedCandle` sequences; every continuous output is a `DecimalValue` (ADR-0010), never `float`; every value carries an explicit `OK`/`WARMUP` status (FE-P12 — no invented value on insufficient history).
- **FeatureEngine** (`engine.py`): orchestrates registration, candle retrieval (via `marketdata.MarketView` — the only read path into `marketdata`, look-ahead protection inherited from it, FE-P10), computation, and lineage-bearing persistence into the immutable, content-hashed `FeatureVector` (`aurum_contracts.FeatureVector`). `FEATURE_VECTOR_SCHEMA_VERSION` fixes the ten features' canonical order; the one rolling-window parameter (`FP-0001`, default 20 candles) is a real `registry.parameters` entry (ADR-0012), not a literal.
- **FeatureView** (`feature_view.py`): the read-only, time-bounded accessor over *already persisted* feature values/vectors — the feature-serving half of what a future composite market/feature view (`pipeline`, once strategies exist) would combine with `marketdata.MarketView`'s candle-serving half. Not a method on `MarketView` itself: docs/03 §4 forbids `marketdata` from importing `intelligence` (enforced by an import-linter contract in `apps/core/pyproject.toml`).

### Regime engine — infrastructure only, **not operational**

- **RegimeEngine** (`regime.py`): implements DOC-17 §6's exact interface — `classify(feature_vector, previous_regime_record) -> RegimeRecord` is a pure function of the documented three inputs (config version is a constant today). It **always returns `"uncertain"`**: `B-06` is open (every `RP-01`..`RP-21` threshold is unset, owned by a not-yet-written `docs/10`), so there is no condition set to evaluate. This is RE-P11's mandatory fallback, not a stub — there is no disabled/dormant branch anywhere in this file that would classify a Tier-A or Tier-B regime; reaching one requires writing condition-evaluation logic against a real threshold config, which does not exist and is out of this milestone's scope by direct instruction.
- **Tier B (`accumulation`, `distribution`) is structurally unreachable** in this engine version, not merely gated off — there is no code path that assigns `regime` to either value.
- `persist_regime_record` / `get_latest_regime_record`: append-only persistence and time-bounded read-back (RE-P8/RE-P9), giving `RegimeEngine` its own `previous_regime_record` input without any hidden in-memory state (DOC-17 §6: "the previous regime record is itself an auditable input").

### Dataset snapshots (`snapshots.py`)

`create_feature_regime_snapshot` builds an immutable, content-hashed dataset manifest (`registry.dataset_snapshot_manifests`, DOC-04 §6) directly from canonical `verified` candles via `marketdata.MarketView`. It lives here rather than in `research` because docs/03 §4's import matrix permits `intelligence` to reach `marketdata` but not `research` — `research.snapshots` re-exports this function and consumes the resulting manifest without ever touching a live table itself (docs/15 §2).

### Sessions/time (`sessions.py`)

Full mechanical implementation of `docs/07-sessions-and-time.md`: London/New York/Asian session windows, the London/NY overlap, weekend closure, the daily-candle-boundary convention (17:00 `America/New_York`, DST-aware, Aurum's own convention pending vendor reconciliation — docs/06 §8), week-open. Computed from IANA-timezone local civil time (`zoneinfo`) per calendar date, never a fixed-UTC-offset table — correct across DST transitions with no special-case code. Contains zero trading-edge claims (docs/07 §0): descriptive time classification only.

### Not implemented (out of Milestone 3 scope, by direct instruction)

No trading strategies, entry/exit rules, risk sizing, live signals, AI agents, broker execution, frontend, profitability scoring, automatic feature selection, ML classifiers, or any RP-xx/regime threshold value. `docs/14` remains unapproved (B-07); nothing here reads it.

### Local setup

Uses the same `make up` / `make check` entry points as the rest of the monorepo. Requires `AURUM_INTELLIGENCE_DATABASE_URL` (defaults to the `aurum_intelligence` role, seeded by its own migration) in addition to `AURUM_MARKETDATA_DATABASE_URL` and `AURUM_REGISTRY_DATABASE_URL` (this module reads both).
