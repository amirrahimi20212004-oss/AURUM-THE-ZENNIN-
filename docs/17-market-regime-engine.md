# /docs/17-market-regime-engine.md

# Project Aurum — Market Regime Engine Specification

| Field | Value |
|---|---|
| Document ID | DOC-17 |
| Status | IMPLEMENTATION-READY STRUCTURE; taxonomy adopted via ADR-0002 (2026-07-10); all RP-xx thresholds remain pending B-06 / `docs/10` — **no threshold in this document is decided** |
| Version | 0.1.0 |
| Authority | The Regime Engine is the **single source of truth for market state**. No strategy, agent, experiment, backtest, or signal may compute its own regime. |
| Numbering note | Implements the DOC-05 renumbering adopted via ADR-0001 (docs/15's strategy specs 15–17 → 24–26) |
| Scope split | This document owns engine architecture: interfaces, state machine, hysteresis mechanism, failure behaviour, testing requirements. `docs/10-regime-definitions.md` (not yet written) owns the approved taxonomy *configuration*: validated RP-xx values, regime reason codes, validation evidence references, and per-regime activation status. `docs/10` must not duplicate this document. |

Conventions: P-xx (DOC-02), B-xx (DOC-01 §7), T-xx (DOC-02 §4), data layers L0–L3 and lineage (DOC-04), epistemic tiers [F]/[E]/[C]/[H] and claims GM-xx (DOC-16).

---

## 1. Purpose

**Why regime classification exists.** Every planned strategy is conditional: its hypothesis (DOC-16 §8) is only claimed to hold in specific market states. Without an explicit, shared definition of "state," conditionality is unenforceable — strategies would trade everywhere and validation could not distinguish "edge failed" from "edge applied outside its habitat."

**Why strategies must consume, never compute.** If each strategy embedded its own trend/range judgment: (a) two strategies could hold contradictory market views simultaneously, making portfolio-level reasoning incoherent; (b) each embedded judgment would be a hidden, unversioned model escaping validation; (c) regime logic would be duplicated, drift apart, and silently diverge between backtest and live. Centralising it makes market state a versioned, audited, independently-testable artifact (P-06, P-13). Enforcement is structural: strategies receive the regime *record* as an input (DOC-14 §12 pattern); strategy specs containing regime-like gating logic fail review; the pipeline additionally enforces the strategy-manifest regime mask (DOC-03 §5.3 — defence in depth).

**Why inconsistent definitions corrupt research.** Regime-conditional statistics (DOC-15 §6) are only comparable if every experiment, past and future, uses the same regime stream for a given engine version. A drifting definition invalidates cross-experiment comparison, trial accounting, and champion/challenger evidence — the entire DOC-15 apparatus assumes exactly this engine as its conditioning variable.

## 2. Design Principles

| ID | Principle | Enforcement |
|---|---|---|
| RE-P1 | Deterministic — same features + same versions ⇒ same regime | Pure function of the feature vector; no randomness; T-REPLAY |
| RE-P2 | Reproducible — every historical classification recomputable | Fingerprint fields per DOC-04 §9; feature lineage §5 |
| RE-P3 | Explainable — every output carries machine-readable reason codes showing which conditions fired | Output schema §8; no black-box scoring in v1 |
| RE-P4 | Configuration-driven — all thresholds live in versioned config, never in code | RP register §4.3; registry versions (P-06) |
| RE-P5 | Versioned — taxonomy version and threshold-config version are separate, both immutable once referenced | §9 |
| RE-P6 | Identical in backtest and live | Same code path, dual clocks (P-03); T-PARITY |
| RE-P7 | No LLM participation — classification is closed to the AI plane | Import rules (DOC-03 §4): `ai_gateway` unreachable from `intelligence` (P-04) |
| RE-P8 | No future data — closed candles only, via time-bounded access | MarketView-equivalent bounding inside `intelligence`; T-LOOKAHEAD |
| RE-P9 | Auditable — every classification persisted with inputs, version, reasons | Append-only L3 records (P-13); T-LINEAGE |
| RE-P10 | Descriptive, not predictive — a regime states what the market *has been doing* up to evaluation time; it promises nothing about the future (P-14) | Language rule for all outputs, UI copy, and prompts |
| RE-P11 | Total and single-valued — exactly one regime per evaluation; `Uncertain` is the mandatory fallback, never an error | T-PROP invariant |
| RE-P12 | Market state ≠ tradeability — spread, blackout, and data health are pipeline gates, not regimes | §4.2 input roles |

## 3. Regime Taxonomy

### 3.1 Structure: two tiers

- **Tier A (v1 active)** — eight regimes, classifiable by deterministic rules with reasonable confidence.
- **Tier B (defined, disabled)** — two regimes whose deterministic detectability is unproven; they exist in the taxonomy (stable IDs, schema slots) but the v1 classifier never emits them. Enabling either requires a DOC-15 validation campaign and a new engine version.

**Adopted via ADR-0002 (2026-07-10).** This 10-regime taxonomy supersedes the six-regime sketch in `docs/00` §4 FR-INTEL-02 — a historical/companion document, not the living DOC-01 (DOC-01 itself contains no regime taxonomy section; the prior citation to "DOC-01 §Planned-regimes" was in error and is corrected here). DOC-01 §7 B-06 has been reworded accordingly. The mapping is backward-compatible: the old six are expressible as a projection of the new ten.

### 3.2 Regime definitions

Strategy compatibility below is **[PROPOSED]** and must agree bidirectionally with each strategy spec's declared-regime list (cross-check test, §11). Strategies: TP = Trend Pullback, FB = Failed Breakout, OD = Opening Drive, RR = Range Reversion.

| # | Regime | Purpose / what it asserts | Characteristics (qualitative; thresholds = RP-xx) | Compatible | Prohibited | Research confidence | Tier |
|---|---|---|---|---|---|---|---|
| 1 | **Bull Trend** | Sustained upward directional phase at decision-relevant timeframes | Higher swing highs/lows on 1h/4h; positive EMA slope; directional persistence high; volatility normal (not expansion) | TP-long; OD [PROPOSED] | RR | Trend phases well documented (GM-11 base, [E] at era scale) | A |
| 2 | **Bear Trend** | Sustained downward phase | Mirror of Bull Trend | TP-short; OD [PROPOSED] | RR | Mirror | A |
| 3 | **Bull Expansion** | Violent upward repricing; volatility abnormal | Vol well above baseline (RP); large directional candles; gaps/one-sided flow; pullbacks disorderly | none in v1 [PROPOSED — even TP: pullback geometry unreliable in expansion] | TP, RR, FB | Vol clustering [E] (GM-06); direction split is a design choice | A |
| 4 | **Bear Expansion** | Violent downward repricing | Mirror; includes flash-event signatures (GM-16) | none in v1 [PROPOSED] | all | Mirror | A |
| 5 | **Balanced Range** | Two-sided rotation between identifiable boundaries; no directional dominance | Low directional persistence; price oscillating within bounded envelope; range efficiency high | RR; FB | TP, OD [PROPOSED] | Ranges exist trivially; *tradeability* is the [H] (GM-14) — the regime label itself is descriptive | A |
| 6 | **Compression** | Contracting volatility/range; energy-coiling state preceding resolution | ATR and range width contracting across lookbacks; volume declining [RP]; overlaps of consecutive candles high | none (wait state) [PROPOSED — FB arms only *after* a breakout attempt, which by definition exits Compression] | all entries | Squeeze phenomenon documented descriptively [E]; resolution *direction* unpredictable [H] | A |
| 7 | **Transition** | The previous stable regime has broken down; no successor established | Recent regime exit conditions fired; conflicting timeframe signals; dwell too short to confirm successor | none (mandatory) | all | By-construction state (bookkeeping, not market claim) | A |
| 8 | **Uncertain** | Features are valid but no regime's conditions are satisfied | Mixed/contradictory features; fallback of RE-P11 | none (mandatory) | all | By-construction | A |
| 9 | **Accumulation** | Sideways absorption hypothesised to precede markup (Wyckoff-derived) | Range + declining volatility + volume signature [H]; requires volume data quality confirmation (B-01/B-03) | none | all | **Unproven deterministically; classic narrative-fitting risk** | B (disabled) |
| 10 | **Distribution** | Sideways supply hypothesised to precede markdown | Mirror of Accumulation | none | all | Same | B (disabled) |

Notes: (a) `Transition` vs `Uncertain`: Transition is *exit-driven* (a stable regime just ended), Uncertain is *entry-driven* (nothing qualifies) — the distinction matters for hysteresis (§7) and for research on regime-change behaviour. (b) `Uncertain` and `Transition` being no-trade states is **mandatory** (not proposed): they implement DOC-01 G-08 at the regime level. (c) Data failure is **not** a regime — see §10.

## 4. Inputs

### 4.1 Input catalogue

All inputs are versioned L3 features or deterministic context values, computed from closed candles only (RE-P8). "Role" separates *classification features* from *context/normalisation* and *validity gates* (RE-P12).

| Input | Source (module) | Timeframe(s) | Role | Threshold status |
|---|---|---|---|---|
| Daily structure (swing sequence direction) | intelligence/structure | D | Classification | RP-01 |
| 4H structure | intelligence/structure | 4h | Classification | RP-02 |
| 1H structure | intelligence/structure | 1h | Classification | RP-03 |
| 15M structure | intelligence/structure | 15m | Classification | RP-04 |
| Session-anchored VWAP distance | intelligence/features | 15m | Classification | RP-05 |
| ATR (absolute) | intelligence/features | 15m, 1h | Normalisation base | RP-06 (periods) |
| Relative volatility (ATR vs trailing distribution — percentile, era-safe per DOC-16 §6) | intelligence/features | 15m, 1h | Classification | RP-07 |
| EMA slope (normalised by ATR) | intelligence/features | 1h, 4h | Classification | RP-08 |
| Swing efficiency (net move ÷ path length between confirmed swings) | intelligence/features | 1h | Classification | RP-09 |
| Directional persistence (e.g., fraction of same-direction closes / signed-run statistics) | intelligence/features | 15m, 1h | Classification | RP-10 |
| Range efficiency (oscillation count within envelope ÷ time) | intelligence/features | 15m | Classification | RP-11 |
| Range envelope width vs ATR (compression detector) | intelligence/features | 15m, 1h | Classification | RP-12 |
| Relative volume (vs same-session-time baseline) | intelligence/features | 15m | Classification (Tier B prerequisite) | RP-13; gated on volume data quality (B-01) |
| Distance from key session levels (prior day H/L, session open) | intelligence/levels | session | Classification (minor) | RP-14 |
| Current session (Asia/London/NY per DOC-07) | marketdata/sessions | — | Context/normalisation only — sessions modulate baselines (e.g., RP-13), never define a regime | — |
| Current time (event context) | pipeline clock | — | Context only | — |
| Market open status (weekend/maintenance per GM-02) | marketdata/sessions | — | Validity gate | — |
| Macro event proximity (calendar) | intelligence/calendar | — | **Feature for Transition detection only [PROPOSED]** — never forces a regime; blackout remains a pipeline gate (RE-P12) | RP-15 |
| Current spread state | marketdata/spread | — | Validity gate only (never classification) | — |
| Data quality score / integrity state | marketdata/integrity | — | Validity gate: non-`verified` ⇒ engine does not classify (§10) | — |

### 4.2 Role rules (normative)

Validity gates decide *whether* the engine runs; context inputs normalise features; only classification features may appear in regime conditions. This keeps "market state" orthogonal to "system tradeability" — a market can be a clean Bull Trend while spread is untradeable; those are different facts recorded in different places.

### 4.3 Research parameter register (RP-xx)

Every RP above is: unset, owned by B-06, to be fixed by the DOC-10-successor threshold work (now folded into this document's config, §9), and validated per §12 before first use. **No default values are stated in this document deliberately** — defaults belong in the first config version, proposed at implementation time and validated before activation. Each RP carries: definition, unit (era-safe units required — percentiles/ATR-relative, never absolute USD, per DOC-16 §6), allowed range for robustness perturbation, and lineage to the features it parameterises.

## 5. Feature Engineering

Pipeline position: this engine is an `intelligence` consumer of L2 and producer of L3 (DOC-04 §1).

1. **Raw (L0/L1)** — vendor records; the engine never touches these.
2. **Candles (L2)** — `verified` closed candles per timeframe; the only market-data input.
3. **Derived features (L3)** — each input in §4.1 computed by the versioned feature engine; each feature row stamped with `feature_engine_version` + source candle IDs (lineage, DOC-04 §7).
4. **Normalisation** — era-safe scaling (ATR-relative, trailing percentiles with fixed lookbacks [RP], session-conditional baselines). Normalisation parameters are part of the feature definition, hence versioned.
5. **Feature vector** — the ordered, schema-versioned tuple of all classification features at one 15m evaluation instant. The vector is persisted (or deterministically reconstructable from persisted features) and referenced by every regime record — the vector *is* the classification's evidence.
6. **Versioning & lineage** — vector schema version changes when the input set changes; any feature recomputation creates new `feature_engine_version` rows, never overwrites (DOC-04 §8). A regime record therefore always points at exactly the vector it saw (T-LINEAGE).

## 6. Regime Decision Pipeline

```mermaid
flowchart TD
    MD[Market data: verified L2 candles,\nall required timeframes] --> VAL{Validation gate\nintegrity, warm-up,\nmarket open}
    VAL -->|fail| UNAV[REGIME_UNAVAILABLE status\nno classification emitted\npipeline halts per P-08]
    VAL -->|pass| FC[Feature calculation\nversioned L3 features]
    FC --> FV[Feature vector\nschema-versioned, persisted]
    FV --> RE[Rule evaluation\nper-regime condition sets\nfrom config version]
    RE --> PRI[Priority resolution\nif multiple regimes qualify:\nfixed precedence order - RP-16]
    PRI --> HYS[Hysteresis and dwell\nentry/exit thresholds,\nmin dwell, Transition logic]
    HYS --> REC[Regime record\nregime, scores, reasons,\nversions, vector ref]
    REC --> PUB[RegimeUpdated event\n+ append-only persistence]
    PUB --> AUD[Audit trail\ncorrelation ID]
```

Evaluation cadence: every closed 15m candle (primary clock, DOC-03 §5.2), consuming the latest closed HTF candles available at that instant (RE-P8 — a 4h candle updates only at its own close). The full flow is one pure function: `(feature_vector, previous_regime_state, config_version) → regime_record` — previous-state dependence is explicit and versioned (it is what hysteresis needs), not hidden memory: the previous regime record is itself an auditable input, so re-derivation from the start of any warm-up window is deterministic (T-REPLAY).

### 6.1 Classifier method (v1)

**Rule-based hierarchical evaluation [PROPOSED, consistent with NG-03 and the DOC-01-era recommendation]:** each Tier-A regime has a deterministic condition set over the feature vector; condition sets are config data (RE-P4), evaluated in a fixed precedence order (RP-16) with `Uncertain` as fallback. No ML in v1; a future ML classifier would be a new engine version entering through DOC-15 validation and an NG-03 ADR.

## 7. Stability: Hysteresis, Dwell, Transition

Regime flapping (oscillating labels) would whipsaw every downstream consumer. Anti-flapping machinery, all parameters RP-xx:

- **Asymmetric entry/exit**: entering a regime requires its entry conditions [RP-17]; leaving requires exit conditions [RP-18] — deliberately easier to stay than to enter.
- **Minimum dwell**: a newly-entered regime persists at least N evaluations [RP-19] unless a hard-exit condition fires (e.g., expansion signature — violent moves must not be masked by dwell).
- **Transition state**: when exit fires but no successor's entry conditions are met (or successor dwell not yet satisfied), the engine emits `Transition`, carrying `from_regime` in the record.
- **Flap-rate metric**: regime changes per day/week is a monitored health statistic with an alert threshold [RP-20]; it is also a §12 validation criterion.

```mermaid
stateDiagram-v2
    direction LR
    Stable: Any Tier-A regime\n(dwell satisfied)
    Stable --> Transition: exit conditions fire
    Transition --> Stable: successor entry conditions\n+ dwell confirmed
    Transition --> Uncertain: no successor qualifies\nwithin RP-21 evaluations
    Uncertain --> Stable: some regime's entry\nconditions + dwell met
```

## 8. Output: The Regime Record (schema, versioned in `packages/contracts`)

| Field | Content |
|---|---|
| `regime` | One of the ten taxonomy IDs (Tier B never emitted in v1) |
| `taxonomy_version`, `engine_version`, `config_version`, `feature_vector_schema_version` | Registry references (RE-P5) |
| `evaluation_time` | UTC close time of the triggering 15m candle |
| `feature_vector_ref` | Lineage pointer (§5.5) |
| `condition_trace` | Machine-readable reason codes: which conditions fired/failed per candidate regime (RE-P3) |
| `scores` | Per-regime rule-satisfaction summary (explainability aid; **not** a probability — RE-P10 language rule) |
| `previous_regime`, `dwell_count`, `from_regime` (if Transition) | Hysteresis state |
| `classification_ref` | Audit — this engine's own internal, deterministically-constructed identifier for this classification (not a pipeline correlation ID; the field was renamed from `correlation_id` — see ADR-0006's "Conflict discovered" note and ADR-0011, which resolves it) |

Consumers: pipeline (strategy gating), strategy inputs (read-only record), research (conditioning variable), UI regime panel, AI agents (read-only context — may *explain* the condition trace, never influence it, P-04).

## 9. Versioning and Change Control

- **Three independently versioned artifacts**: taxonomy (regime set + semantics), engine (code), config (condition sets + all RP values). Any recorded regime references all three (P-06 immutability).
- Threshold change ⇒ new config version. Feature-set change ⇒ new vector schema + engine version. Regime added/removed/redefined ⇒ new taxonomy version + ADR.
- **Historical streams**: a new version triggers recomputation of the full historical regime stream *as a new versioned stream*; old streams remain, still referenced by past experiments (DOC-04 §8). Research comparability rule: experiments are only comparable within one (taxonomy, engine, config) tuple — the tracker (DOC-15 §9.1) records it.
- The live pipeline pins one active tuple; activation is an audited operator action.

## 10. Failure Conditions

| Condition | Behaviour | Verified |
|---|---|---|
| Integrity not `verified` for any required timeframe/lookback | `REGIME_UNAVAILABLE` status (— **not** `Uncertain`: Uncertain is a market fact, Unavailable is a system fact); pipeline halts (P-08); strategies receive nothing | T-FAIL |
| Warm-up not satisfied (insufficient history for longest feature lookback) | `REGIME_UNAVAILABLE`; expected at cold start and after long halts | T-FAIL |
| Market closed (weekend/maintenance, GM-02) | Engine idle; last record stands, flagged stale-by-schedule | T-UNIT |
| Config fails constraint validation (e.g., overlapping condition sets violating RP-16 precedence completeness) | Config version rejected at registry load; engine keeps previous config | registry tests |
| Flap rate exceeds RP-20 | Alert; regime stream flagged for review; strategies keep functioning (flapping is a quality signal, not a halt) [PROPOSED] | T-INT |
| Replay mismatch on any historical classification | Sev-1 per P-01; live publication disabled (engine is upstream of everything) | T-REPLAY |

## 11. Testing Requirements

- **T-UNIT / golden files**: each Tier-A regime has curated fixture episodes (hand-labelled historical windows) that must classify correctly and stably; goldens pin condition traces, not just labels.
- **T-PROP invariants**: totality and single-valuedness (RE-P11); determinism; hysteresis monotonicity (no regime both entered and exited on one evaluation); Tier B never emitted; `Uncertain` reachable (fallback never dead code).
- **T-LOOKAHEAD**: classifications unchanged when all post-evaluation data is removed; HTF candle availability honestly modelled (a 4h feature may not update mid-4h-candle).
- **T-REPLAY / T-PARITY**: historical stream byte-identical across runs; live 15m classifications match replayed classifications over recorded windows.
- **T-LINEAGE**: regime record → feature vector → candles → L0 walk.
- **T-IMPORT / T-SCHEMA**: no strategy imports regime internals; `ai_gateway` cannot reach the engine; record schema in contracts.
- **Cross-check test**: strategy-manifest regime masks == §3.2 compatibility table (single source generated into both) — a mismatch fails CI.

## 12. Validation Requirements (the engine is itself a model — B-06 exit criteria)

Before the first config version activates, a DOC-15-governed validation campaign (the engine gets a hypothesis family like any model) must produce, over the full research period (B-02):

- **Distribution report**: time share per regime, per year and era (DOC-16 §7) — descriptive sanity (e.g., a taxonomy where Uncertain is 90% or 0% of time is malformed).
- **Stability report**: dwell distributions, flap rate, Transition frequency and duration.
- **Persistence check**: regime-tomorrow vs regime-today contingency vs chance [claim GM under DOC-16 §8; descriptive only, no tradeability claim — RE-P10].
- **Labelled-episode agreement**: agreement rate against an independently hand-labelled episode set (the set itself is a deliverable, created before thresholds are tuned — see §13).
- **Robustness**: classifications stable under RP perturbation within allowed ranges (plateau requirement, DOC-15 §5.3).
- Explicit verdict per DOC-15 §7, with `insufficient evidence`/`revise` as acceptable outcomes.

What validation must NOT claim: that any regime is profitable to trade — the engine is validated as a *descriptor*, strategy profitability is a separate question answered by strategy validation (P-14).

## 13. Unresolved Decisions

- All RP-01…RP-21 values and allowed ranges (B-06 core; owned by `docs/10`).
- ~~Taxonomy ADR: adopt 10-regime scheme~~ — resolved: ADR-0002 approved 2026-07-10 (§3.1).
- Precedence order (RP-16) design: strict priority list [PROPOSED] vs scoring-with-tie-breaks.
- Labelled-episode set: who labels, how many episodes, blind-labelling protocol (must precede threshold tuning to avoid circularity).
- Whether Opening Drive is compatible with Trend regimes, Expansion regimes, neither, or its own gate (interacts with B-08).
- Volume-dependent features (RP-13) pending vendor volume quality (B-01/B-03) — Tier B regimes blocked behind this.
- Macro-proximity as Transition feature (RP-15) — include in v1 or defer.
- Flap-alert semantics ([PROPOSED] non-halting) — confirm.

## 14. Explicit Non-Goals

No trading rules or strategy logic; no prediction claims (RE-P10); no ML in v1 (NG-03); no sub-15m regime cadence; no LLM involvement anywhere in classification (RE-P7); no tradeability judgments (RE-P12); no threshold values in this document (RE-P4 — they are config, arriving via §12 validation); Tier B regimes ship disabled and unproven.

## 15. Acceptance Criteria

- [ ] AC-17-1: Engine implemented as a pure function per §6 with previous-state as explicit input; T-REPLAY byte-identical over the research period.
- [ ] AC-17-2: All §11 test families green, including the manifest cross-check and golden episodes for all eight Tier-A regimes.
- [ ] AC-17-3: Every RP referenced in config carries definition, era-safe unit, and allowed range; registry rejects configs with missing/violating RPs.
- [ ] AC-17-4: §12 validation campaign completed with recorded verdict before live activation; distribution and stability reports published to the experiment tracker.
- [x] AC-17-5: Taxonomy ADR approved — ADR-0002 (2026-07-10) — before implementation starts.
- [ ] AC-17-6: `REGIME_UNAVAILABLE` vs `Uncertain` distinction implemented and exercised by T-FAIL.
- [ ] AC-17-7: No consumer anywhere computes an independent market-state judgment (review checklist item + T-IMPORT support).

## 16. Traceability

| Section | Tests | Principles / blockers / claims |
|---|---|---|
| §3 taxonomy | golden files, cross-check test | B-06, B-07 interlock, GM-06/11/14/16 |
| §4 inputs | T-LINEAGE, T-LOOKAHEAD | RE-P8, B-01/B-03 (volume) |
| §5 features | T-LINEAGE | DOC-04 §5–§7 |
| §6–§7 pipeline/hysteresis | T-UNIT, T-PROP, T-REPLAY | RE-P1, RE-P11 |
| §8 record | T-SCHEMA | P-13, P-04 |
| §9 versioning | registry tests | P-06 |
| §10 failures | T-FAIL | P-08 |
| §12 validation | DOC-15 §7 battery | B-06 exit, P-14 |

---
*End of DOC-17.*
