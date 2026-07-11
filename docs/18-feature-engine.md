# /docs/18-feature-engine.md

# Project Aurum — Feature Engine Specification

| Field | Value |
|---|---|
| Document ID | DOC-18 |
| Status | IMPLEMENTATION-READY STRUCTURE; all numeric parameters are unset research/config parameters — **no threshold, lookback default, or predictive claim exists in this document** |
| Version | 0.1.0 |
| Authority | The Feature Engine is the **only authoritative source of engineered market features**. No strategy, AI agent, learning module, backtest, or live component may calculate its own features. |
| Module home | `intelligence/features` (DOC-03 §3); producer of layer L3 (DOC-04 §1) |
| Numbering note | DOC-05 §8 previously reserved `docs/18` for validation-and-promotion gates; that document renumbers to `docs/27` (adopted via ADR-0001, 2026-07-10). All prior references to "DOC-18 (B-11)" resolve to docs/27. |

Conventions: P-xx (DOC-02), B-xx (DOC-01 §7), T-xx (DOC-02 §4), L0–L3 (DOC-04), MarketView (DOC-03 §6), regime engine + RP-xx (DOC-17), epistemic tiers [F]/[E]/[C]/[H] (DOC-16 §0).

---

# 1. Purpose

**Why feature engineering exists.** Strategies, the regime engine, and research do not reason over raw ticks; they reason over derived quantities — structure, slope, volatility state, efficiency. Those derivations involve dozens of small decisions (lookbacks, normalisations, tie-breaks, warm-up handling). Each decision changes the output. The Feature Engine exists to make every such decision **explicit, versioned, and computed exactly once**.

**Why every consumer must use the same features.** If the regime engine's ATR and a strategy's ATR differ (period, smoothing, data source), then "regime-conditional" validation conditions on a variable the strategy never saw — the conditioning is fiction. Shared features make cross-component statements ("strategy X in regime Y with volatility Z") refer to the same measured reality (single-source-of-truth, mirroring DOC-17 §1 for regimes).

**Why duplicated feature logic corrupts research.** A re-implemented feature is an unversioned shadow model: it drifts, it escapes golden-file pinning, it breaks replay (a decision's fingerprint would not capture the shadow's version), and it silently diverges between backtest and live — defeating P-03 at the data layer. Historical experiment comparability (DOC-15 §9.1) assumes one feature lineage; duplicates fork that lineage invisibly. Enforcement is structural, not aspirational: strategies can only reach features through MarketView's `feature(name, version)` accessor (DOC-03 §6), import rules deny them raw storage (DOC-03 §4), and review rejects any spec containing derivation logic (cf. DOC-17 §1 for regime logic).

# 2. Design Principles

| ID | Principle | Enforcement |
|---|---|---|
| FE-P1 | **Deterministic** — same inputs + same versions ⇒ identical outputs, bit-stable | Pure functions of closed L2 candles; no wall clock, no randomness, no network; single-threaded reduction order or order-invariant algorithms (§8.3 float policy); T-REPLAY |
| FE-P2 | **Reproducible** — any historical feature value recomputable forever | Lineage stamps (DOC-04 §7); immutable L3 rows; T-LINEAGE |
| FE-P3 | **Versioned** — definitions, engine, schema, vector, config all independently versioned | §10; registry immutability (P-06) |
| FE-P4 | **Configuration-driven** — every lookback, smoothing constant, normalisation window is config data, never a literal in code | FP-xx register (§5); registry rejects configs with unregistered parameters |
| FE-P5 | **Identical in live and backtest** — one code path, dual clocks | P-03; T-PARITY |
| FE-P6 | **Auditable** — every value traceable to source candles, definition version, config version | T-LINEAGE; append-only L3 |
| FE-P7 | **Explainable** — every feature has a plain-language definition precise enough for independent reimplementation; no black-box features in the live vector | Registry `description` requirement (§5); review gate |
| FE-P8 | **Extensible** — new features, markets, timeframes, vendors add entries and dimensions; they never mutate existing definitions | §14; additive-only schema evolution |
| FE-P9 | **No AI-generated features** — no LLM computes, modifies, imputes, or defines any feature value or definition in the live path | Import rules (DOC-03 §4: `ai_gateway` cannot reach `intelligence`); P-04; §13 |
| FE-P10 | **No look-ahead** — features are functions of data closed at or before evaluation time; warm-up is explicit, never padded | MarketView-style time bounding inside the engine; T-LOOKAHEAD |
| FE-P11 | **Descriptive by default** — no feature is assumed predictive; predictive claims exist only as DOC-15 validated verdicts | Registry `research_status` field; P-14 |
| FE-P12 | **No silent absence** — a feature value is always accompanied by an explicit status; missing data yields a status, never an invented value, an imputation, or a silent NaN | §7/§12; T-FAIL |

# 3. Data Pipeline

```mermaid
flowchart TD
    L0[Raw vendor data - L0\nimmutable, vendor-stamped] --> L1[Normalised data - L1\ncanonical schema, UTC, dedup]
    L1 --> L2[Derived market objects - L2\ncandles per timeframe +\nsession boundaries, calendar windows]
    L2 --> FX[Feature extraction\nregistered definitions x config version\nclosed data only - FE-P10]
    FX --> FVAL[Feature validation\ntype, range, dependency,\ntimestamp, lineage - section 7]
    FVAL --> FV[Feature vector assembly\ncanonical ordering, statuses - section 8]
    FV --> OUT[Versioned output - L3\nappend-only, lineage-stamped,\nregistry-referenced]
    OUT --> CONS[Consumers - section 9\nRegime Engine, MarketView/strategies,\nresearch, learning, UI, AI context]
```

Stage ownership: L0–L2 belong to `marketdata` (DOC-04); this engine owns feature extraction through versioned output. The engine consumes **only `verified` L2 objects** (P-11, DOC-04 §4); it never touches L0/L1 directly. Cadence: event-driven on `CandleClosed` per timeframe (DOC-03 §5.2) — each feature declares its triggering timeframe; higher-timeframe features update only at their own candle close (honest availability, FE-P10). Incremental computation is permitted as an optimisation **only** under the invariant that incremental result ≡ full batch recompute (T-PROP, §11).

# 4. Feature Categories

Categories partition the registry, assign ownership, and bound dependencies. Dependencies are acyclic and only point downward in this table's order (a Volatility feature may depend on Structure, never vice versa) — cycle-freedom is registry-validated.

| Category | Purpose | Owner (config) | Depends on | Future extensibility |
|---|---|---|---|---|
| **Data Quality** | Expose integrity/staleness/completeness state as consumable values (statuses, gap counts) | marketdata/integrity (definitions mirrored here read-only) | L2 + integrity states | Vendor-comparison features when multi-vendor (§14) |
| **Time** | Calendar/time primitives: time-of-day, day-of-week, market-open status, time-since-open, DST-safe | intelligence/features | Clock + session service | New venues' calendars |
| **Sessions** | Session identity, session open/high/low, prior-session references, session-anchored VWAP | intelligence/levels + sessions (DOC-07) | Time, L2 | Additional session schemes (B-08 outcome) |
| **Market Structure** | Confirmed swing points, swing sequences (HH/HL/LH/LL), leg geometry, structural levels | intelligence/structure | L2 | Multi-timeframe structure composites |
| **Trend** | Directional state descriptors: EMA levels/slopes (ATR-normalised), directional persistence, swing efficiency | intelligence/features | Structure, Volatility (for normalisation) | Alternative trend descriptors as new entries |
| **Momentum** | Rate-of-change family, closes-vs-reference measures | intelligence/features | L2, Volatility | Oscillator family additions |
| **Volatility** | ATR family, relative volatility (trailing percentile — era-safe per DOC-16 §6), range-envelope width, compression measures | intelligence/features | L2 | Realised-vol estimators; intraday vol curve |
| **Liquidity** | Spread statistics, spread percentile, quote-staleness measures (availability gated on B-03) | marketdata/spread (mirrored read-only) | L1 quotes | Depth features if vendor provides |
| **Market Regime** | The regime record as a consumable input (produced by DOC-17, *distributed* through the vector for lineage unity) | regime engine (DOC-17) | Most categories above | Taxonomy v2 |
| **Macro** | Calendar-event proximity, event-class flags, blackout-window state (B-10 semantics) | intelligence/calendar | News-calendar L-layers | Surprise-magnitude features (requires consensus-data vendor) |
| **Intermarket** | DXY / yield / COMEX-basis correlation and level features — **disabled until feeds confirmed (B-01)** | intelligence/correlation | External series L2 | Additional contextual instruments |
| **Historical Context** | Era-relative positioning: percentile-of-range over long windows, distance from long-horizon references | intelligence/features | L2, Volatility | Era-labelling features (DOC-16 §7) |
| **Risk Context** | Read-only exposures of risk-state facts useful to research (e.g., realised R distributions) — **never inputs to sizing** (that is Risk Engine internal, P-05) | risk (mirrored read-only) | decisions schema | Portfolio features (multi-instrument future) |
| **Execution Context** | Spread-at-decision, session-liquidity class, slippage statistics from fill model (B-09) | research/execution-model | Liquidity, Sessions | Live-vs-simulated execution comparison features |

Mirrored categories (Data Quality, Liquidity, Risk Context) have their *authoritative computation* in the owning module; the Feature Engine registers, versions, and distributes them so the vector remains the single consumption surface — it does not recompute them (no duplication even internally).

# 5. Feature Registry

The registry is the versioned catalogue of every feature that exists. It is data (registry schema), not documentation — CI generates human-readable docs from it, and MarketView resolves `feature(name, version)` against it.

**Mandatory fields per feature:**

| Field | Requirement |
|---|---|
| `feature_id` | Stable, e.g. `F-VOL-003`; never reused, even after deprecation |
| `name` | Unique human name |
| `purpose` | One sentence: why it exists |
| `description` | Precise definition prose sufficient for independent identical reimplementation (FE-P7), including tie-breaks, warm-up length formula, and edge behaviour |
| `inputs` | L2 objects and/or upstream feature IDs (acyclic, §4) |
| `output_type` | Scalar / vector / categorical / status-only, with concrete type |
| `units` | Era-safe units mandatory where applicable: ATR-multiples, percentiles, ratios, counts, seconds — raw USD only for level-type features that are themselves references (DOC-16 §6 rationale) |
| `parameters` | FP-xx references (see below) — never literals |
| `version` | Definition version (semver); any change to description/inputs/parameters semantics ⇒ new version |
| `config_owner` | Category owner (§4) |
| `research_status` | `descriptive` (default; FE-P11) / `candidate` (registered DOC-15 family exists) / `validated-for-<use>` (verdict recorded) |
| `epistemic_tier` | [F]/[E]/[C]/[H] per DOC-16, for the *phenomenon the feature measures* |
| `status` | `draft / active / deprecated / retired` (§6) |

**Parameter register (FP-xx):** every numeric parameter (lookbacks, smoothing constants, percentile windows, swing width k, envelope definitions…) is an FP entry: definition, unit, allowed range for robustness perturbation, owning feature(s), and value **unset until first config version** — this document invents none. FP entries referenced by DOC-14 (k, atr_period, ema_period…) and DOC-17 (RP-01…RP-21 map onto FP entries or engine-side config) must reconcile into one register at implementation time (open decision, §16).

# 6. Feature Lifecycle

| Stage | Rules |
|---|---|
| **Creation** | Registry entry drafted with all §5 fields; review checks: definition unambiguous (FE-P7), inputs acyclic, parameters registered, units era-safe, no strategy logic embedded (a feature describes; it never decides) |
| **Validation** | Pre-activation: golden fixtures computed and pinned; T-LOOKAHEAD/T-PROP/T-LINEAGE green; historical backfill computed over the research period as a new L3 stream |
| **Publication** | Version activated in a named engine-config version; becomes resolvable via MarketView; appears in vector schema version if vector-included |
| **Consumption** | Consumers bind to `(feature_id, version)` explicitly — never "latest" in anything that records decisions (P-06) |
| **Deprecation** | Marked `deprecated` with successor pointer and sunset rationale; still computed while any active consumer binds to it; new bindings rejected |
| **Replacement** | Successor is a **new feature version (or new ID if semantics changed)**; both run in parallel during migration; historical values of the old version are never rewritten (DOC-04 §8) |
| **Version migration** | Consumers migrate explicitly (strategy config version bump, regime config bump); the registry tracks binding counts; a feature with zero bindings and past sunset becomes `retired` (definition retained forever; computation stops) |

# 7. Feature Validation

Executed per evaluation instant, per feature, before vector assembly:

| Check | Content | On failure |
|---|---|---|
| Data validation | All declared L2 inputs present, `verified`, covering the declared warm-up window | Feature status `UNAVAILABLE` (insufficient data) or `WARMUP` (cold start) — value absent by design, never imputed (FE-P12) |
| Type validation | Output matches registered `output_type` | `CORRUPT`; engine-level alert (this is a code defect, not a data condition) |
| Range validation | Output within registered *structural* bounds (e.g., percentile ∈ [0,100], ratio ≥ 0 — structural sanity, **not** market thresholds) | `CORRUPT`; alert |
| Dependency validation | All upstream features this feature consumed have status `OK` | Status propagates: `DEGRADED(upstream_id)` |
| Timestamp validation | Every input's close_time ≤ evaluation_time; feature's own stamp = triggering candle close | Hard failure of the evaluation cycle — this is a look-ahead breach (P-02), Sev-1, halt |
| Lineage validation | Source candle IDs + versions recorded and resolvable | Evaluation cycle fails; L3 write refused |

**Failure behaviour summary:** data-driven absence degrades *that feature's status* and flows to consumers as explicit status (who must handle it — e.g., DOC-14 C-06 → `NoTrade(INSUFFICIENT_DATA)`; DOC-17 → `REGIME_UNAVAILABLE`); engine defects (`CORRUPT`, timestamp, lineage) fail the cycle and halt the pipeline (P-08). The engine **never** publishes a partially-validated vector as if complete.

# 8. Feature Vector

### 8.1 Definition

The canonical Feature Vector is the schema-versioned, ordered collection of all vector-included active features at one evaluation instant for one instrument: `(instrument, evaluation_time, vector_schema_version) → [(feature_id, definition_version, value, status), …]`.

### 8.2 Properties

- **Ordering:** canonical order defined by the vector schema version (registry-generated, stable); consumers never depend on positional access in code — access is by `feature_id` — but serialization order is fixed for hashing.
- **Versioning:** `vector_schema_version` changes when the included set changes; it references exact definition versions per feature.
- **Serialization:** deterministic canonical encoding (stable field order, explicit encoding of statuses and absent values); the serialized vector is content-hashed; the hash joins the reproducibility fingerprint chain (DOC-04 §9 via `source_candle_ids` + feature versions).
- **Storage:** L3 append-only (persisted values or deterministically reconstructable per stored versions — storage-vs-recompute split is an open decision, §16).
- **Replay:** replaying a decision resolves the exact vector by `(evaluation_time, schema_version)` and must reproduce the identical hash (T-REPLAY).
- **Immutability:** vectors are never edited; corrections follow DOC-04 §8 (new engine/config version ⇒ new stream).
- **Backtest/live parity:** one assembly code path; the backtester requests vectors through the same interface at simulated-clock instants (T-PARITY).

### 8.3 Numeric determinism policy

Bit-stable reproducibility (FE-P1) requires an explicit floating-point policy: single implementation (no dual numeric backends), pinned dependency versions, order-invariant or fixed-order aggregation, no parallel non-deterministic reductions, and documented rounding at serialization boundaries. **Resolved for exact, vendor-sourced prices** (ADR-0003, approved): integer mantissa + explicit decimal scale, never a binary float (`aurum_contracts.price.Price`). **Resolved for derived/computed feature values** (moving averages, ATR, RSI, regime scores, etc.) by ADR-0010 (approved, Milestone 3): a sibling type, `aurum_contracts.decimal_value.DecimalValue` (same mantissa+scale shape, relaxed to allow zero/negative), computed via a pinned `decimal.Context`, never float or a bare stored `Decimal`.

# 9. Consumers

| Consumer | Access path | What it may do | What it may never do |
|---|---|---|---|
| **Regime Engine** (DOC-17) | Direct `intelligence` interface (same module family) | Consume classification features per its RP config | Recompute or re-normalise features |
| **Strategy Engine** (DOC-14 pattern) | MarketView `feature(name, version)` only | Consume features declared in its manifest | Any derivation beyond its spec'd rule arithmetic on served values; any storage access (DOC-03 §4) |
| **Pattern Discovery** (DOC-15 §4.1 opportunity mining) | Research interface over versioned L3 snapshots | Descriptive statistics over recorded vectors | Creating features ad hoc — candidate features enter via lifecycle §6 |
| **Research Framework** (DOC-15) | Snapshot manifests (DOC-04 §6) pinning vector schema + versions | Condition experiments on features/regimes | Mid-experiment version drift (manifest forbids) |
| **Risk Engine** | Named deterministic predicates + specific served features (e.g., spread state) | Consume as veto-rule inputs per risk profile | Depend on `candidate`-status features; consume anything not in its declared input list |
| **Signal Engine** | Via pipeline-passed decision context | Embed feature refs in signal records (audit) | Recompute anything |
| **Learning Division** | Read recorded vectors joined to outcomes | Attribute outcomes to recorded (not recomputed) feature states | Retroactive recomputation with current versions presented as what-was-known (temporal honesty) |
| **AI Agent Plane** | Rendered read-only context documents via `ai_gateway` (DOC-03 §7.2) | *Explain* feature values and condition traces in text | Everything else (§13) |

Uniform rule: **consumers bind, never build.** A consumer needing a nonexistent feature files a registry creation request (§6); it does not compute locally "temporarily" — temporary local computation is the exact failure mode §1 exists to prevent.

# 10. Versioning

Five independently versioned artifacts, all registry-recorded, all immutable once referenced (P-06):

| Artifact | Changes when |
|---|---|
| Feature definition version (per feature) | Semantics/inputs/parameter-set change |
| Feature engine version (code) | Any computation code change |
| Feature schema version (registry schema itself) | Registry field model evolves |
| Vector schema version | Included feature set or their bound definition versions change |
| Engine configuration version | Any FP-xx value change |

**Every recorded decision — and therefore every trade — records the full tuple** (mandated by the reproducibility fingerprint, DOC-04 §9: the five `feature_*_version` fields, expanded from the original single `feature_engine_version` field per ADR-0004, approved 2026-07-10). Version bumps trigger historical recomputation as *new streams* (DOC-17 §9 pattern); experiment comparability is scoped to one tuple (DOC-15 §9.1).

# 11. Testing

| Test family | Content |
|---|---|
| Unit (T-UNIT) | Every feature: correctness on curated fixtures incl. edge cases (warm-up boundary, single-candle inputs, DST-window candles, gap-adjacent candles); golden files pin values + statuses per definition version — any diff requires a version bump |
| Property (T-PROP) | Invariants: incremental ≡ batch recompute; determinism (double evaluation identical); structural range bounds; status/value mutual exclusion (no value without `OK`-compatible status); warm-up length exactly as declared |
| Integration (T-INT) | Full L2→vector assembly on dockerized stack; partial-failure vectors carry correct statuses; consumer smoke (regime engine + skeleton strategy consume a fixture vector) |
| Historical replay | Full research period computed twice ⇒ byte-identical streams; spot-check lineage walks (T-LINEAGE) |
| Deterministic replay (T-REPLAY) | Vector hash reproduction for sampled historical instants, in CI and scheduled against live-recorded vectors |
| Look-ahead (T-LOOKAHEAD) | Sampled instants recomputed with all post-instant data physically removed ⇒ identical vectors; HTF availability honesty cases (4h feature mid-candle) |
| Performance | Full vector assembly within the pipeline latency budget (NFR-03 share allocated at implementation; budget split is an open item §16); backfill throughput target for full-period recompute (operational, not correctness) |
| Schema (T-SCHEMA) | Vector schema in `packages/contracts`; serialization round-trip; hash stability across platforms |
| Consumer compatibility | Contract tests: every manifest-declared `(feature_id, version)` binding across strategies/regime/risk resolves in the registry; CI fails on dangling or deprecated-new bindings (cross-check pattern of DOC-17 §11) |

# 12. Failure Modes

| Failure | Engine behaviour | Downstream effect |
|---|---|---|
| Missing data (gap, short history) | Affected features → `UNAVAILABLE`/`WARMUP`; vector publishes with statuses | Consumers' declared handling (NoTrade / REGIME_UNAVAILABLE / halt per their specs) |
| Invalid values (structural range breach) | `CORRUPT`; cycle fails; alert; halt (P-08) | No vector published |
| Dependency failure | `DEGRADED(upstream)` propagation; vector publishes | Consumers requiring that feature degrade per their rules |
| Timestamp mismatch (input newer than evaluation time) | Hard Sev-1 (look-ahead breach); halt; incident | None — nothing published |
| Feature corruption at rest (hash/lineage mismatch on read) | Read refused; region flagged; alert | Research runs abort (DOC-04 §11 snapshot rule); live halts if in required lookback |
| Schema mismatch (consumer requests unknown id/version) | Resolution error at bind time (startup/config load), never silent fallback to another version | Component fails to start — fail-closed at configuration time |
| Vendor inconsistency (revisions, cross-feed divergence) | Upstream integrity concern (DOC-04 §8/§11): new L-versions; features recompute as new streams | Old decisions keep pointing at what they saw |
| Unknown values (unmappable categorical, unexpected enum from upstream) | `CORRUPT` (defect class — the registry enumerates all valid values; "unknown" means the contract broke) | Cycle fails; alert |

The engine **fails safely by failing loudly and publishing nothing partial-as-complete**: every degradation is an explicit status; every defect halts; nothing is imputed (FE-P12).

# 13. AI Restrictions

LLMs may never: calculate any feature value; modify a feature value, definition, parameter, or status; rewrite, reorder, filter, or annotate-in-band a feature vector; invent, impute, or interpolate missing values; propose a feature *into the registry directly* (an AI-drafted feature idea is a DOC-15 hypothesis document that a human turns into a §6 creation request).

LLMs may only: explain recorded deterministic features and condition traces, in text, in the AI plane, from read-only rendered context (DOC-03 §7.2–7.3).

Enforcement is structural (P-04): no import path from `ai_gateway` into `intelligence` (T-IMPORT); no AI-writable schema contains feature fields (T-SCHEMA); the feature pipeline has no API accepting external values.

# 14. Future Extensions (deterministic interfaces frozen)

| Extension | Mechanism | Interface impact |
|---|---|---|
| Multi-market (COMEX GC, DXY, yields — B-01) | `instrument` is already a key dimension of vectors and features; new instruments = new registry rows + data feeds | None — accessors already instrument-scoped |
| Multi-timeframe growth (1m precision layer, NG-05 lift) | Timeframe is a declared feature property; new TFs = new feature versions/entries | None |
| Alternative vendors (PD-09) | Vendor swap happens at L0/L1; features consume L2 — a vendor change is a new dataset lineage, features recompute as new streams | None; cross-vendor comparison features addable (§4 Data Quality) |
| ML feature research | Quarantined `research`-namespace features: computed only over snapshot manifests, never resolvable by MarketView/live, promoted to live registry only via DOC-15 verdict + NG-03 ADR + full lifecycle §6 | None until promotion, which is an ordinary registry addition |
| Ensemble features (features of features) | Ordinary registry entries with feature-ID inputs (§4 acyclicity holds) | None |

# 15. Acceptance Criteria

- [ ] AC-18-1: Registry implemented as data; CI generates feature documentation from it; every §5 field mandatory-enforced; acyclicity validated.
- [ ] AC-18-2: Zero numeric literals in feature computation code — every parameter resolves to an FP-xx config entry (lint rule + review).
- [ ] AC-18-3: Vector assembly publishes statuses per FE-P12; a fixture with induced gaps produces `UNAVAILABLE`/`WARMUP`/`DEGRADED` exactly as specified (T-FAIL/T-INT).
- [ ] AC-18-4: Byte-identical double-computation of the full research period (historical replay) and hash-stable T-REPLAY samples in CI.
- [ ] AC-18-5: T-LOOKAHEAD sampling green, including HTF mid-candle honesty cases.
- [ ] AC-18-6: Consumer-compatibility contract tests wired for regime engine + first strategy manifests; dangling bindings fail CI.
- [x] AC-18-7: Numeric determinism policy (§8.3) decided by ADR for both exact prices (ADR-0003) and computed feature values (ADR-0010, Milestone 3), each verified by hash-stability tests (`packages/contracts/tests/test_price.py`, `test_decimal_value.py`; `apps/core/tests/test_marketdata_replay.py`-style replay hash tests extended to feature vectors, see the Milestone 3 completion report). "Cross-platform" here means "reproducible across separate Python processes on this platform," which is what CI actually exercises — no multi-OS/multi-architecture CI runner exists yet to test true cross-platform bit-equality; that remains a real, narrower gap worth flagging honestly rather than claiming more than was verified.
- [x] AC-18-8: DOC-04 §9 fingerprint field list amended to the five-version tuple (§10) — ADR-0004 (2026-07-10).
- [ ] AC-18-9: No AI path exists into the engine (T-IMPORT + T-SCHEMA assertions specific to `intelligence`).

# 16. Open Research Questions

Unresolved; deliberately unanswered here:

1. All FP-xx *values* and allowed ranges for DOC-14/17-specific thresholds (subsumes DOC-14 §11 defaults reconciliation and DOC-17 RP-01…21 mapping) — owned by B-06/B-07 threshold work and docs/27 gates; still unset. The unification *mechanism* itself is resolved: ADR-0012 (approved, Milestone 3, supersedes ADR-0005) — FP-xx absorbs, implemented as `registry.parameters`/`parameter_versions` with DOC-14/17's identifiers carried as display aliases.
2. Which features are vector-included vs on-demand-only (vector bloat vs completeness trade-off).
3. Store-vs-recompute split for L3 (§8.2 storage) — cost/latency/reproducibility trade study needed.
4. ~~Numeric representation: IEEE-754 bit-equality vs fixed-precision decimal (§8.3)~~ — resolved, ADR-0010 (`DecimalValue`).
5. Volume feature viability and quality gating (B-01/B-03) — blocks Liquidity/volume entries and DOC-17 Tier-B regimes.
6. Intermarket feature set scope in v1 (B-01) — enabled, stubbed, or absent.
7. Session-anchored VWAP definition details (anchor rules across the maintenance pause, GM-02) — interacts with DOC-07 and the daily-boundary decision (DOC-04 §5 note).
8. Warm-up policy after live halts: recompute from history (preferred, deterministic) vs waiting out warm-up in real time — operational ADR.
9. Latency budget allocation of NFR-03 across feature assembly vs strategy evaluation vs risk check.
10. Whether Risk Context / Execution Context categories ship in v1 or Phase 6+ (they depend on decisions/fill-model data that doesn't exist until later phases).

---

# End-Matter

## 1. Feature Registry Summary (initial catalogue — entries to be created via §6 lifecycle; all `descriptive`, all parameters FP-unset)

| Feature ID | Name | Category | Tier | First consumer |
|---|---|---|---|---|
| F-DQ-001 | Integrity status by TF | Data Quality | [F] | pipeline gates |
| F-TIME-001 | Market-open status | Time | [F] | engine gating (GM-02) |
| F-SES-001..004 | Session ID; session open/high/low; prior-day H/L; session-anchored VWAP | Sessions | [F]/[E] | DOC-17 RP-05/RP-14; future OD/FB specs |
| F-STR-001..003 | Confirmed swing points (k); swing sequence state per TF; leg geometry (A/B refs) | Market Structure | [F] mechanics | DOC-14 §5; DOC-17 RP-01..04 |
| F-TRD-001..003 | EMA level; ATR-normalised EMA slope; directional persistence | Trend | [E] phenomenon | DOC-14 C-02; DOC-17 RP-08/RP-10 |
| F-MOM-001 | N-candle rate of change (ATR-normalised) | Momentum | [E] | research |
| F-VOL-001..004 | ATR; relative volatility percentile; range-envelope width vs ATR; compression measure | Volatility | [E] (GM-06) | DOC-14 §9; DOC-17 RP-06/07/12 |
| F-LIQ-001..002 | Spread state; spread percentile by session-time | Liquidity | [E] (GM-04) | risk predicates; blackout research |
| F-REG-001 | Regime record ref | Market Regime | per DOC-17 | strategies, research |
| F-MAC-001..002 | Event proximity; blackout-window state | Macro | [F] timing (GM-05) | pipeline gates; DOC-17 RP-15 |
| F-HIST-001 | Long-window price percentile | Historical Context | [C] era context | research, era labelling |
| F-EFF-001..002 | Swing efficiency; range efficiency | Trend/Structure | [E]/[H] | DOC-17 RP-09/RP-11 |

(Intermarket, Risk Context, Execution Context: reserved, no v1 entries — §16 items 6 and 10.)

## 2. Required Future Feature Families

Intermarket (DXY, 2y/10y, GC basis, SGE premium — B-01); volume/depth (B-03); execution realism (fill-model outputs, B-09); consensus-vs-actual macro surprise; cross-vendor divergence; ML-researched candidates (quarantined path, §14); portfolio/risk aggregates (multi-instrument era).

## 3. Outstanding Architectural Decisions

L3 store-vs-recompute (§16.3); vector inclusion policy (§16.2); all FP-xx/RP-xx *threshold values* (owned by B-06/B-07/docs/27, §16.1); warm-up-after-halt policy (§16.8).

Resolved: fingerprint field amendment — ADR-0004, approved (AC-18-8). DOC-05 renumbering amendment covering docs/15–18 → gates doc at docs/27 — ADR-0001, approved. Numeric determinism for computed feature values — ADR-0010, approved (Milestone 3). FP/RP register unification mechanism across DOC-14/17/18 — ADR-0012, approved (Milestone 3, supersedes ADR-0005).

## 4. Implementation Readiness Checklist

- [x] DOC-05 renumbering ADR approved — ADR-0001 (2026-07-10) — 15–18 assignments + docs/27.
- [x] Numeric determinism ADR approved for exact prices (ADR-0003, 2026-07-10) — mantissa+scale, never float. Still open for computed feature values (moving averages, ATR, etc.); revisit before Phase 3 exit.
- [ ] FP register schema defined; DOC-14/DOC-17 parameters reconciled into it.
- [ ] Registry schema in `packages/contracts`; lifecycle states implemented in `registry` module.
- [ ] Golden fixture datasets curated (incl. DST windows, gaps, flash-event episode GM-16).
- [ ] MarketView `feature(name, version)` resolution path agreed with DOC-03 §6 owners.
- [ ] Phase 3 (DOC-05) entry conditions met: L2 verified data available (Phase 2 exit).
- [ ] All §15 acceptance criteria mapped to CI jobs before first feature activates.

---
*End of DOC-18. Stopping here — no further documents, no implementation.*
