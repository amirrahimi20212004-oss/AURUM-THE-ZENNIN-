# /docs/10-regime-definitions.md

# Project Aurum — Regime Definitions (Taxonomy Configuration)

| Field | Value |
|---|---|
| Document ID | DOC-10 |
| Status | APPROVED-DRAFT — **B-06 further resolved, not fully closed** (see §9: a real, deterministic v1 classifier is activated; every threshold below is an honest research default, not a validated one); **descriptive validation campaign run against real data, Milestone 68, see §12** — an honest "insufficient evidence" result (real data too shallow to exercise the thresholds at all), not a threshold-quality finding; no `RP-xx` value changed |
| Version | 0.2.0 |
| Resolves | B-06 (partially — see §9 for exactly what remains) |
| Written | Milestone 9, continuing `docs/17`'s own explicit hand-off ("`docs/10` owns: the approved regime taxonomy *configuration*... validated RP parameter values, regime reason codes, validation evidence references, and per-regime activation status") |
| Scope discipline | This document does **not** restate `docs/17`'s engine architecture (interfaces, hysteresis mechanism design, output schema, failure behaviour, testing requirements) — see `docs/17` for all of that. This document owns *values*: which RP-xx inputs are actually computable today, what threshold each uses, and which regimes are consequently reachable. |

Conventions: P-xx (DOC-02), B-xx (DOC-01 §7), RE-Pxx (DOC-17 §2), RP-xx (DOC-17 §4.3), GM-xx (DOC-16 §11), ADR-0002 (taxonomy), ADR-0003 (numeric determinism).

---

## 1. Purpose and Honesty Statement

`docs/17` §4.3 states plainly: *"No default values are stated in this document deliberately — defaults belong in the first config version, proposed at implementation time and validated before activation."* B-06 has stayed open since Milestone 3 for exactly this reason — nothing exists to propose those defaults against, and no real market data (B-01 open) has ever existed to validate them.

This document activates a **real, deterministic v1 classifier** using **only features already computable inside Project Aurum today** (no external API, no credential, `docs/17` RE-P1/RE-P7). It does not claim the resulting thresholds are validated — they are **research defaults**, chosen with a stated, checkable rationale (§4), not fabricated certainty. Every threshold is explicitly labelled `[RESEARCH DEFAULT — UNVALIDATED]` and traced to the RP-xx slot it fills. Every `docs/17` §4.1 input this milestone could **not** honestly compute (because the underlying feature does not exist and inventing it now would mean guessing market structure, not activating an engine) is explicitly marked **NOT IMPLEMENTED — deferred**, not silently dropped.

**What activation actually changes**: before this document, `intelligence.RegimeEngine.classify()` structurally could only ever emit `"uncertain"` (no condition set existed to evaluate). After this document, it evaluates a real, documented, priority-ordered condition set and can emit any Tier-A regime — but every strategy in this repository remains permanently off live trading regardless, via the independent `activation_state="research_only"` gate (`pipeline.strategy_bootstrap`, unchanged by this document). Activating classification unblocks **research validation** (Milestones 4/5/6/8's pipeline can now see non-trivial regime-conditional trade activity instead of zero trades by construction) — it does not and cannot unblock live trading; that remains gated on B-07 (§16 sign-offs) independently.

## 2. Scope: What This v1 Classifier Actually Uses

`docs/17` §4.1's full input catalogue (14 inputs spanning daily/4h/1h/15m structure, session-anchored VWAP, swing efficiency, directional persistence, range efficiency, relative volume, distance from key levels, macro-event proximity) describes the eventual, full-sophistication engine. Building all of it requires Feature Engine work far beyond "activate the regime engine" — new structural/swing-detection features across four timeframes, a volume pipeline (blocked on B-01/B-03 regardless), and a macro-calendar feature (blocked on B-10). Inventing threshold values for inputs that don't exist would be fabrication, not activation.

This document instead defines a **reduced, honest v1** that:

- Uses **five inputs already real and operating** in `intelligence.features`/`intelligence.engine`: `atr`, `true_range`, `rolling_range`, `rolling_data_availability`, `ema_close_1h`.
- Adds **exactly one new, trivial feature** — `close_price` (§3.1) — needed only because none of the existing features expose the current candle's own close price for cross-comparison against `ema_close_1h`. This is the smallest possible addition that makes a real trend signal computable; it follows the identical shape and warm-up convention every other single-candle feature in `intelligence.features` already uses.
- Classifies 6 of the 8 Tier-A regimes with genuine, independent rule conditions (`bull_trend`, `bear_trend`, `bull_expansion`, `bear_expansion`, `compression`, and a residual `balanced_range`), plus `transition` (a hysteresis state, never a feature condition) and `uncertain` (the mandatory RE-P11 fallback).
- Leaves Tier B (`accumulation`, `distribution`) exactly as unreachable as before — nothing below assigns `regime` to either.

## 3. Classification Inputs

### 3.1 New feature: `close_price`

| Field | Value |
|---|---|
| `feature_id` | `close_price` |
| `version` | `v1` |
| Timeframe | primary (whatever `FeatureEngine` was constructed with — `5m` in the live pipeline) |
| Computation | The current (most recent) candle's `close`, verbatim. No arithmetic, no warm-up (identical shape to `candle_return`/`candle_body`, which also need only the current candle). |
| Why needed | `ema_close_1h` (Milestone 5) is a smoothed *reference level*; nothing in the existing vector exposes the *actual current price* to compare it against. `distance_from_prev_high`/`distance_from_prev_low` compare close to the *previous candle's* high/low, not to a medium-term average. This is the minimal addition — one more single-candle passthrough, not a new computation concept. |
| Epistemic tier | F (mechanical) — a verbatim field readout, not a derived claim. |

Registered in `intelligence.engine._FEATURE_SPECS`; bumps `FEATURE_VECTOR_SCHEMA_VERSION` from `fv-v2` to `fv-v3` (the identical "new feature ⇒ new vector schema version" rule Milestone 5 already established for `fv-v1` → `fv-v2`).

### 3.2 Existing inputs reused (no changes)

| Feature | Source | Warm-up | Role here |
|---|---|---|---|
| `atr` (`FP-0002`, period 14, primary tf) | Milestone 5 | 15 primary candles | Volatility normaliser — every ratio below divides by this. |
| `true_range` | Milestone 3 | 2 primary candles | Numerator of the expansion detector. |
| `rolling_range` (`FP-0001`, lookback 20, primary tf) | Milestone 3 | 20 primary candles | Numerator of the compression detector. |
| `rolling_data_availability` (`FP-0001`, lookback 20) | Milestone 3 | none (always `OK`) | Data-sufficiency gate (§6). |
| `ema_close_1h` (`FP-0003`, period 50, 1h tf) | Milestone 5 | 600 1h candles (~25 days) | Medium-term trend reference for `close_price` to be compared against. |

### 3.3 Derived ratios (computed by `RegimeEngine.classify`, never stored as features)

| Ratio | Formula | Maps to `docs/17` RP-xx | Approximates |
|---|---|---|---|
| `expansion_ratio` | `true_range / atr` | RP-07 (relative volatility) | *Simplified*: RP-07's full design is "ATR vs trailing distribution percentile" (era-safe). This v1 uses a direct ratio to the same period's own ATR instead of a trailing percentile — computationally simpler, still deterministic and era-relative (it self-normalises to the instrument's own recent volatility, never a fixed dollar amount), but a disclosed reduction in sophistication. |
| `compression_ratio` | `rolling_range / atr` | RP-12 (range envelope width vs ATR) | Direct match — RP-12's own description is exactly this ratio. |
| `trend_strength` | `(close_price − ema_close_1h) / atr` | RP-08 (EMA slope normalised by ATR) | *Simplified*: RP-08 as specified is the EMA's own *slope* (rate of change over time); this v1 instead measures *distance* of current price from the EMA. Both are ATR-normalised directional-displacement measures serving the same classification purpose (detecting a market that has moved meaningfully away from its medium-term average) — distance was chosen over slope because it needs no second historical EMA evaluation (no additional warm-up cost beyond `ema_close_1h`'s own, already-substantial 600-candle requirement) and no new feature type. If a later milestone validates that true EMA slope classifies better, that is a new config/engine version, not a defect in this one. |

### 3.4 `docs/17` §4.1 inputs explicitly NOT implemented this milestone (honest absence, not fabrication)

| RP-xx | Input | Why deferred |
|---|---|---|
| RP-01–RP-05 | Daily/4h/1h/15m swing-sequence structure | No swing/structure feature exists outside strategy-local `rules.py` modules (Trend Pullback's/Failed Breakout's own swing-point detectors are strategy-private, docs/24 `rules.py`'s own docstring: "each strategy package is meant to be independent... importing across strategy packages would create a fragile dependency"). Promoting swing detection to a shared `intelligence` feature is real, non-trivial work out of this milestone's scope. |
| RP-09 | Swing efficiency (net move ÷ path length) | Depends on RP-01–05's swing structure. |
| RP-10 | Directional persistence (signed-run statistics) | Needs a rolling *series* of candle returns; the current `FeatureVector` carries only the latest point-in-time value per feature, not a historical series. Adding this is a real Feature Engine extension (a windowed-series feature type), deferred. |
| RP-11 | Range efficiency | Same dependency as RP-09/10. |
| RP-13 | Relative volume | Blocked on B-01/B-03 — no confirmed vendor supplies volume data Aurum trusts yet (`docs/28`). |
| RP-14 | Distance from key session levels | `intelligence/levels` (referenced by `docs/17` §4.1) does not exist as a module; Failed Breakout's own reference-level logic is strategy-private, same reasoning as RP-01–05. |
| RP-15 | Macro-event proximity | Blocked on B-10 (no calendar vendor confirmed; `intelligence.news` defaults to `EMPTY_CALENDAR`). |

Because RP-09–RP-11 (structure/persistence/efficiency) are unavailable, this document's `balanced_range` (§5) is necessarily a **residual** classification — "none of the other conditions fired" — rather than `docs/17`'s own more ambitious "low directional persistence, oscillating within bounded envelope, range efficiency high" positive definition. This is disclosed explicitly in §5, not silently narrowed.

## 4. Threshold Register (all `[RESEARCH DEFAULT — UNVALIDATED]`)

| RP-xx | Name | v1 Default | Rationale (a stated basis, not a validated conclusion) |
|---|---|---|---|
| RP-06 | ATR period (primary tf) | 14 (`FP-0002`, unchanged from Milestone 5) | Already registered; reused, not re-chosen. |
| RP-07 | `expansion_ratio` threshold | **2.0** | A candle whose true range is at least double its own trailing 14-candle average is, by construction, an outlier relative to its own recent behaviour — a self-relative (era-safe) trigger, not a fixed dollar amount (`docs/16` §6's normative requirement). |
| RP-08 | `trend_strength` threshold | **1.0** | Price at least one full ATR away from its own 1h medium-term average is a directional displacement larger than one "typical" candle's worth of noise — the same "distance measured in ATR units" convention every strategy spec in this repository already uses for its own stop/entry buffers (DOC-14/24/25 §9's `*_buffer_atr` parameters). |
| RP-12 | `compression_ratio` threshold | **3.0** | A 20-candle high-low range under 3× the single-candle ATR is *tighter* than a naive symmetric random walk's expected range over 20 steps (√20 ≈ 4.47× a single step's typical excursion) — below-random-walk wandering is a defensible, arithmetic (not arbitrary) definition of "coiled," while still being a v1 default subject to revision. |
| RP-16 | Precedence order (simultaneous matches) | `bull_expansion`/`bear_expansion` → `bull_trend`/`bear_trend` → `compression` → `balanced_range` → `uncertain` | Most-extreme-first: a violent, directional move should never be masked by a milder trend or compression reading that happens to also be technically true this same evaluation. |
| RP-17/RP-18 | Entry / exit conditions | **Identical (symmetric)** — v1 does not implement `docs/17`'s asymmetric "harder to enter than to leave" design | Disclosed simplification: an independently-tunable exit threshold per regime is real design work (12 more thresholds, six regime pairs) with no evidence yet to tune it against. Symmetric entry/exit is the conservative default (never claims more stability than actually measured) — revisit once §9's validation campaign has real dwell-time data to design asymmetry against. |
| RP-19 | Minimum dwell | **2 evaluations** | A newly-entered regime must be confirmed on the *next* evaluation before a non-hard-exit reclassification is honoured — the smallest dwell that distinguishes "stable" from "single-candle noise" without inventing a longer window with no basis. |
| RP-20 | Flap-rate alert threshold | **NOT IMPLEMENTED** | No monitoring/alerting infrastructure exists in this project yet (`docs/19`, observability, is unwritten) — there is nothing to wire an alert into. Honest absence. |
| RP-21 | Grace evaluations in `Transition` before falling to `Uncertain` | **1 evaluation** | v1 simplification: the very next evaluation after entering `Transition` either confirms a successor (§5) or falls back to `Uncertain`. A longer, configurable grace window is real design work deferred to the validation campaign (§9). |

`min_data_availability` (a threshold this document introduces for §6, not itself an existing `docs/17` RP slot — recorded here as **RP-22 `[RESEARCH DEFAULT — UNVALIDATED]`**): **0.9** — below 90% of the requested rolling lookback actually being present, `uncertain` is returned regardless of what the ratios say (a system-data-quality concern overriding a market-state judgement, the same priority `docs/17` §10 gives `REGIME_UNAVAILABLE` over `Uncertain` — see §6 for why this repository's `RegimeRecord` schema cannot represent that status separately).

## 5. Tier-A Regime Definitions

All conditions below are evaluated only when §6's data-sufficiency gate passes. `T` = `trend_strength`, `E` = `expansion_ratio`, `C` = `compression_ratio`.

| # | Regime | Condition (this v1's actual rule) | Direction |
|---|---|---|---|
| 1 | **Bull Trend** | `E < 2.0` AND `T ≥ 1.0` | — |
| 2 | **Bear Trend** | `E < 2.0` AND `T ≤ −1.0` | — |
| 3 | **Bull Expansion** | `E ≥ 2.0` AND `T ≥ 0` | Sign of `T` decides direction; an exact-zero `trend_strength` during an expansion candle is arbitrarily, but fixedly, assigned bullish (the same "arbitrary but fixed and documented" tie-break convention `docs/24` §5.2 OD-3 already establishes for its own level-kind priority). |
| 4 | **Bear Expansion** | `E ≥ 2.0` AND `T < 0` | |
| 5 | **Compression** | `E < 2.0` AND `−1.0 < T < 1.0` AND `C ≤ 3.0` | — |
| 6 | **Balanced Range** | `E < 2.0` AND `−1.0 < T < 1.0` AND `C > 3.0` (i.e., whatever remains once trend, expansion, and compression are all ruled out) | — residual, §3.4 |
| 7 | **Transition** | Never a feature condition — emitted only by the hysteresis state machine (§7) | — |
| 8 | **Uncertain** | Data insufficient (§6), or — structurally unreachable given #1–6 are exhaustive and mutually exclusive over sufficient data, kept only as RE-P11's mandatory safety net | — |

Precedence (RP-16, §4) is enforced by evaluation order matching the table above — `bull_expansion`/`bear_expansion` are checked before `bull_trend`/`bear_trend`, so a violent, directional candle is never reported as a milder trend.

## 6. Data Sufficiency and the `Uncertain` / `REGIME_UNAVAILABLE` Distinction

`docs/17` §10 specifies a separate `REGIME_UNAVAILABLE` **status**, distinct from the `Uncertain` **regime label** — "Uncertain is a market fact, Unavailable is a system fact." This repository's `RegimeRecord.regime` field (`aurum_contracts.regime.RegimeId`) is a closed ten-value enum with no eleventh `REGIME_UNAVAILABLE` value, and `pipeline.coordinator` calls `RegimeEngine.classify()` unconditionally (no separate availability gate upstream of it) — the schema and call site both predate this document and are out of its scope to change (a new status value is a contracts-package schema change requiring its own ADR, not a threshold-configuration decision). Given that constraint, this v1 classifier represents **both** conditions as `regime="uncertain"`, distinguished only by `condition_trace`:

- `"INSUFFICIENT_DATA:<feature_id>"` — a required feature's status was not `OK` (still `WARMUP`, e.g. not enough history yet), or `rolling_data_availability < 0.9` (RP-22).
- `"NO_CONDITION_MET"` — data was sufficient but, contrary to §5's design (conditions 1–6 are exhaustive), nothing matched; kept as a defensive, should-never-fire safety net (RE-P11), never silently treated as an error.

This is a disclosed, honest limitation of activating within the existing schema, not a decision to conflate the two concepts — a future `docs/03`-amending ADR could add a real `REGIME_UNAVAILABLE` status if this distinction proves operationally important once live monitoring exists.

## 7. Transition Rules (Hysteresis) — v1 Implementation of `docs/17` §7

`docs/17` §7's full design (asymmetric entry/exit, per-regime configurable minimum dwell, a flap-rate alert) is only partially implemented (§4: RP-17/18 symmetric, RP-20 absent). What **is** real:

1. **Data insufficiency always wins immediately.** If §6 fires, the result is `uncertain` this instant, dwell resets/continues exactly as `uncertain`'s own dwell always has (unchanged from the pre-activation stub — `dwell_count` increments only while consecutively `uncertain`), regardless of what regime was previously active. No transition dance for a system-data fact.
2. **Cold start** (`previous_regime_record is None`): the freshly-computed regime is entered directly, `dwell_count=1` (or `0` if `uncertain`) — there is no "previous stable state" to protect via dwell.
3. **Unchanged regime**: `dwell_count` increments, nothing else changes. This is the common case (RE-P1 stability).
4. **Changed regime, previous was `uncertain` or `transition`**: entered directly (`dwell_count=1`) — `docs/17` §7's own diagram shows `Uncertain --> Stable` as a direct edge (no `Transition` hop required to *leave* a non-stable state), and `transition`'s own resolution (below) is exactly this case.
5. **Changed regime, previous was a stable Tier-A regime, and the new raw regime is `bull_expansion`/`bear_expansion`** (a "hard exit," `docs/17` §7: *"violent moves must not be masked by dwell"*): dwell protection is bypassed — proceed straight to step 6.
6. **Changed regime, previous was a stable Tier-A regime, dwell not yet satisfied (`dwell_count < 2`, RP-19), and this is not a hard exit**: the change is **suppressed** — the previous regime is reported again, `dwell_count` continues incrementing. This is RP-19's actual protective effect.
7. **Changed regime, previous was a stable Tier-A regime, and (dwell satisfied OR hard exit)**: this evaluation emits **`transition`** (`from_regime=<previous>`, `dwell_count=0`) — never jumps straight to the new regime in the same evaluation (`docs/17` §7's `Stable --> Transition` edge, taken literally).
8. **Previous evaluation was `transition`**: this evaluation resolves it. If the freshly-computed raw regime is a real Tier-A regime, enter it directly (`dwell_count=1`, `from_regime=None` — transition resolved to a genuine successor). If the raw regime is `uncertain`, fall back to `uncertain` (RP-21's one-evaluation grace, §4) — `from_regime=None` (per the contract's own validation rule: `from_regime` is only meaningful when `regime == "transition"`).

## 8. Confidence Model

`RegimeRecord` has no dedicated confidence field (adding one is a schema change, out of this document's scope). Confidence is instead expressed, honestly, through two existing fields:

- **`scores`**: for every Tier-A regime this evaluation actually computed a ratio for, `scores` carries that ratio (clamped to ≥0) as a `DecimalValue` — e.g. `("bull_trend", trend_strength)` when positive, `("compression", compression_ratio)`, etc. A score far past its own threshold is a stronger reading than one that barely cleared it; per RE-P10, **this is never to be read as a probability**, only as the same rule-satisfaction margin `docs/17` §8 itself describes ("per-regime rule-satisfaction summary... not a probability").
- **`condition_trace`**: carries `"MARGINAL"` alongside the winning rule's own reason code when the decisive ratio cleared its threshold by less than 20% (e.g. `trend_strength = 1.05` against a 1.0 threshold) — a plain-text signal that this classification, while real, sits close to its own boundary, without inventing a numeric confidence score the underlying method cannot actually support.

## 9. B-06 Resolution Status

**Partially resolved — real activation, not full validation.**

- **RESOLVED**: `intelligence.RegimeEngine.classify()` is a real, deterministic, priority-ordered classifier (§5), no longer structurally confined to `"uncertain"`. Every threshold is traceable to a stated (if unvalidated) rationale (§4). Tier B remains structurally unreachable (unchanged). Hysteresis (§7) is real, not a placeholder.
- **NOT RESOLVED**: none of §4's thresholds have been validated against real market data — B-01 remains open, so no `verified` historical XAU/USD data exists to run `docs/17` §12's validation campaign (distribution report, stability report, persistence check, labelled-episode agreement, robustness-under-perturbation) against. §3.4's deferred RP-xx inputs (swing structure, persistence, efficiency, volume, macro proximity) remain genuinely absent, not approximated.

**Update — Milestone 68.** The premise above is now partially stale: B-01 resolved in Milestone 65 (a real LSE historical feed exists), and `verified` real data now exists for at least one instrument/timeframe (§12 below). Step 2 of the acceptance list has therefore been attempted for the first time, against real data, not a synthetic fixture. The result is still **NOT RESOLVED**, but for a more specific and more fundamental reason than "no real data exists": the real data's own *depth* (how far back real history goes) is currently too shallow to satisfy `ema_close_1h`'s own 600-candle warmup requirement (docs/14 §4), so every real classification attempted so far resolved to `uncertain` via data insufficiency — meaning **none of §4's thresholds (RP-06/07/08/12/16-22) were actually exercised against real market conditions even once**, not that they were exercised and found wanting. §12 gives the full evidence and explicitly does not treat this as grounds to touch any threshold value.

### Acceptance steps to fully resolve B-06 (explicit, actionable, none require guessing)

1. Resolve B-01 (a confirmed vendor with real historical XAU/USD data, `docs/28` §11's OANDA/Twelve Data recommendation).
2. Run the full `docs/17` §12 validation campaign against that real data using this document's §4 defaults as the starting config version.
3. Produce the distribution/stability/persistence/labelled-episode/robustness reports §12 requires; record an explicit DOC-15 verdict (`promote`, `revise`, or `insufficient evidence`) per RP threshold, not for the engine as a whole.
4. Where evidence supports it, tighten or replace a v1 default; where it does not, document the negative finding — an "insufficient evidence" outcome for a specific RP-xx is a valid, honest result (P-14), not a failure to fix.
5. Only then does a new, *validated* config version activate — this document's `v1` config remains a research config, never silently promoted to a live one by mere disuse of the word "research."
6. Separately (not blocked by the above): implement the §3.4-deferred structural/persistence/efficiency features if a future milestone's scope calls for the full `docs/17` §4.1 catalogue.

## 10. Consequences

- `intelligence.RegimeEngine` is real; `strategies.trend_pullback`, `strategies.failed_breakout`, `strategies.opening_drive` can now receive genuine, non-`"uncertain"` `RegimeRecord`s when their own `supported_regimes` happen to match a real classification — research/backtest runs can produce actual trade activity for the first time, unblocking Milestones 4/5/6/8's validation pipelines from their previous structural zero-trades outcome.
- `FEATURE_VECTOR_SCHEMA_VERSION` bumps `fv-v2` → `fv-v3` (one new feature, `close_price`).
- No strategy's `supported_regimes`/`prohibited_regimes` declaration changes — `docs/17` §3.2's compatibility table (Trend Pullback and Opening Drive: `bull_trend`/`bear_trend`; Failed Breakout: `balanced_range`/`compression`) is unchanged and is exactly what this document's regime set serves.
- `activation_state="research_only"` is unchanged for all three strategies — this document does not touch, and cannot resolve, B-07.
- `docs/17` §13's own "Whether Opening Drive is compatible with Trend regimes... (interacts with B-08)" remains an open research question — this document's activation makes it *testable* (Opening Drive can now actually receive `bull_trend`/`bear_trend` records), which is different from *resolved*.

## 11. Acceptance Criteria for This Document

- [x] AC-10-1: Every Tier-A regime has a stated, deterministic condition (§5); Tier-B remains explicitly, structurally unreachable.
- [x] AC-10-2: Every threshold is labelled `[RESEARCH DEFAULT — UNVALIDATED]` with a stated rationale (§4) — none presented as validated.
- [x] AC-10-3: Every `docs/17` §4.1 input this document does not implement is explicitly listed with a reason, not silently omitted (§3.4).
- [x] AC-10-4: Transition/hysteresis rules are concrete enough to implement and test (§7), with every simplification relative to `docs/17` §7 disclosed.
- [x] AC-10-5: The confidence model is stated without inventing a schema field or a fabricated probability (§8).
- [x] AC-10-6: B-06's resolution status is stated precisely — activated, not validated — with explicit, actionable next steps (§9) rather than a forced claim of full closure.

## 12. Milestone 68 — Regime Threshold Validation (Descriptive Campaign)

**This section is a validation report, not a threshold revision.** Every number below describes what the unmodified §4/§5/§7 classifier actually produced against real history. **None of it is evidence that any RP-xx threshold should change, and none was changed.** Reading a skewed distribution, a 100% `uncertain` fraction, or zero strategy activity as "the thresholds are wrong" would misuse this section — this milestone deliberately attempts only the "document the negative finding" half of §9 step 4, never the "tighten or replace a threshold" half.

### 12.1 What this milestone did

Per the acceptance-step-2 instruction in §9 ("run the full `docs/17` §12 validation campaign against real data using this document's §4 defaults"), this milestone ran the real, unmodified `intelligence.RegimeEngine` (via `pipeline.UltronCoordinator`/`research.backtest.run_backtest`, no parallel classification path) against the real historical XAU/USD, EUR/USD, and NAS100 candles Milestone 65 ingested, and built a new, reusable descriptive-statistics module (`research.regime_validation`, plus a CLI wrapper) covering: regime frequency distribution, average episode duration, transition matrix, time spent per regime, regime stability (flip rate), confidence/ambiguity (`MARGINAL` and `INSUFFICIENT_DATA` fractions), and descriptive strategy performance by regime (reusing `research.metrics.compute_regime_breakdown`, not a new statistics path).

### 12.2 A prerequisite fix: real data could not reach the live pipeline at all before this milestone

Before any classification could run, this milestone found that `marketdata.market_view.MarketView.candles()` — the function `pipeline`/`research.backtest` actually read candles through — only ever serves a candle region marked `DataQualityState.new_state == "verified"`. `marketdata.integrity.check_missing_intervals` computed "expected candle count" with no concept of market closures at all, so it marked *every* real multi-day window `bad` (normal weekend/session gaps counted as "missing"). This was not a Milestone 68-introduced defect: `docs/07` §12 (written at Milestone 8) had already defined the correct classification rule and explicitly flagged wiring it into `marketdata.integrity` as "a small, explicitly-noted follow-up... not executed silently" — that follow-up had simply never been done, so the real Milestone 65 data had never actually been reachable by the live/backtest pipeline until now.

Milestone 68 implemented exactly that pre-authorized, narrowly-scoped follow-up: `check_missing_intervals` now excludes the docs/07 §2/§3 weekly closure window (`[Friday 22:00 UTC, Sunday 22:00 UTC]`) from "expected," classifying a gap inside it as `EXPECTED_CLOSURE` rather than `MISSING_INTERVAL`/`UNEXPLAINED_GAP` — exactly docs/07 §12 category (1), nothing broader. Holiday closures (§12 category (2)) remain unimplemented and correctly fail-closed, per docs/07 §10's own explicit scope boundary. The exact before/after `check_missing_intervals` behaviour against the real Milestone 65 data is in this milestone's own completion report, not restated here.

**This fix does not fully unblock every real instrument.** XAU/USD and NAS100 (both CME-family instruments) still show a real, ~1-hour daily settlement gap (~21:00–22:00 UTC) that no confirmed calendar source in this codebase covers — correctly left as an unexplained, disclosed gap rather than papered over with an invented per-instrument closure rule (the same discipline `marketdata.instrument_templates`'s own `session_calendar_ref=None`/`weekend_rule=None` fields already apply). EUR/USD (interbank FX, confirmed empirically to trade continuously on weekdays in this dataset) is unaffected and reaches `verified` cleanly at the `1h` timeframe.

### 12.3 The actual run and its result

| Run | Instrument/timeframe | Integrity state | Evaluations | Regime frequency | Trades |
|---|---|---|---|---|---|
| Primary (PD-01's approved v1 instrument) | XAU/USD @ 5m | `bad` (daily CME-style gap, §12.2) | 0 (candle region never served) | — | 0 |
| Supplementary (demonstrates the §12.2 fix end-to-end) | EUR/USD @ 1h | `verified` | 243 | `uncertain`: 100% (243/243) | 0 |

The EUR/USD run's `condition_trace` shows the cause precisely: **every** evaluation carries `INSUFFICIENT_DATA:ema_close_1h:WARMUP`. `ema_close_1h` requires `ema_period(50) * burn_in_multiple(12) = 600` 1h candles of history (docs/14 §4, `FP-0003`); the real Milestone 65 ingestion window has only ~229–244 1h candles total, per instrument. Per §7 step 1 ("data insufficiency always wins immediately"), this means **the RP-06/07/08/12/16-22 conditions in §5 were never reached at all** on any of the 243 evaluations — not "reached and found to disagree with reality," but structurally never evaluated. `marginal_fraction = 0` and `flip_count = 0` are direct, uninteresting consequences of the same fact (nothing but `uncertain` was ever produced, so there is nothing to be marginal about and nothing to flip between). Trend Pullback (the strategy whose `supported_regimes` most directly names `bull_trend`/`bear_trend`) correctly produced zero `SetupCandidate`s the entire run, since `uncertain` is never in its `_REGIME_TO_DIRECTION` mapping — a structural, engine-wide consequence (every regime-gated strategy behaves identically here), not specific to Trend Pullback.

### 12.4 Interpretation — explicitly bounded

This is a genuine **"insufficient evidence"** outcome (§9 step 4's own pre-authorized category, "a valid, honest result, not a failure to fix") — but the specific thing there is insufficient evidence *about* is narrower than "whether the RP-xx thresholds are well-calibrated": it is "whether real market data can currently reach the point where those thresholds are even checked." It cannot yet, for any instrument, at the real data depth ingested so far. Concretely:

- **Not evidence the thresholds are wrong.** They were never exercised.
- **Not evidence the classifier is broken.** `uncertain` via `INSUFFICIENT_DATA` is its documented, correct behaviour (§6) when a required feature is genuinely still in `WARMUP` — exactly what should happen with 244 of 600 required candles.
- **A real, disclosed data-depth gap**, distinct from B-01 (real data source, resolved) and from §3.4's deferred-feature gap (unimplemented inputs): real 1h history simply does not yet span the ~25 days `ema_close_1h`'s own burn-in window needs, on top of an actual evaluation window.
- **Not attempted, disclosed rather than silently skipped**: `docs/17` §12's labelled-episode agreement (needs a separately-produced hand-labelled episode set this milestone was not asked to build) and robustness-under-RP-perturbation (would itself be an optimisation-flavoured analysis, explicitly out of scope for "a validation milestone, not an optimisation milestone") are both deferred, not silently dropped from the report.

#### 12.4.1 A second, independent reason this verdict holds — regime coverage

**This subsection exists to prevent a specific future misreading.** §12.5 identifies the warm-up shortfall as what blocks a diversity-bearing result, and it is correct that fixing it is necessary. It is **not sufficient**, and someone who backfills history, re-runs the campaign, and sees real regime labels appear could reasonably but wrongly conclude the campaign is now conclusive.

The real Milestone 65 window is **~14 days** (`2026-06-30` – `2026-07-15`). Fourteen days is, at best, a single market regime. A threshold set validated against it would be calibrated on one regime and would carry no evidence at all about its behaviour in the others — which is precisely the failure mode this document's own §5 taxonomy exists to distinguish between (`bull_trend`/`bear_trend`/`bull_expansion`/`bear_expansion`/`compression`/`balanced_range`). A campaign cannot validate a six-regime classifier against data that plausibly contains one.

This is a **distinct** limitation from the warm-up gap, and it **survives fixing it**: a backfill large enough to satisfy `ema_close_1h`'s 600-candle burn-in (~25 additional days) would still leave an evaluation window far too short to observe the full taxonomy. The two constraints compound rather than substitute.

The canonical illustration is Long-Term Capital Management, whose models were calibrated on a long stretch of calm data with no sovereign-default episode in it, and which sized positions as though the unobserved was near-impossible. The failure was not in the mathematics; it was in mistaking "not present in the calibration window" for "unlikely." Restated as this document's own rule: **absence of a regime from the evidence window is not evidence about that regime, and no RP-xx threshold may be promoted on evidence that never contained the conditions it governs.**

Accordingly, §12.5's data-depth requirement should be read as a *floor*, not a sufficient condition. A future campaign that clears the warm-up gate must additionally state, explicitly, which of §5's Tier-A regimes its evidence window actually contained, and must record "insufficient evidence" for every threshold governing a regime the window never produced.

### 12.5 What would actually let this campaign produce a diversity-bearing result

Not a code change: more real 1h history. `ema_close_1h`'s burn-in needs ~600 1h candles *before* the window being evaluated even starts producing usable classifications — i.e., roughly 25 additional days of real ingestion history beyond what Milestone 65 fetched, for whichever instrument/timeframe is evaluated. `research.regime_validation.build_regime_validation_report` and `scripts/regime_validation_report.py` are both already built to re-run this exact campaign, unmodified, once that history exists — this was designed as a durable, reusable deliverable (matching `marketdata.data_quality_report`'s own Milestone 65 precedent), not a one-off script.

**This is a floor, not a sufficient condition — see §12.4.1.** Clearing the warm-up gate makes classifications *possible*; it does not make the campaign *conclusive*. The evidence window must additionally contain the regimes whose thresholds are being validated, and a window sized only to clear the burn-in will not.

---
*End of DOC-10.*
