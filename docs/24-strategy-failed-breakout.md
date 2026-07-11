# /docs/24-strategy-failed-breakout.md

# Strategy Specification — Gold Failed Breakout (XAU/USD)

| Field | Value |
|---|---|
| Document ID | DOC-24 |
| Strategy ID | `failed_breakout` |
| Spec version | 0.1.0-PROPOSED |
| Status | **PROPOSED — UNAPPROVED. Every rule in this document is a candidate. B-07 remains OPEN until the approval checklist in §16 is fully signed. No *live* implementation may begin from this document (DOC-05 §8 gate).** |
| Milestone 6 note | Milestone 6's task explicitly directed a **research-only** implementation of this spec ahead of §16 sign-off, so the hypothesis can be run through the Milestone 4 validation pipeline alongside Trend Pullback (DOC-14) — the same posture Milestone 5 established for that strategy. This is not an approval: §16 remains fully unsigned, B-07 remains open, spec version stays `0.1.0-PROPOSED`, and `registry.strategies` records `failed_breakout`'s `activation_state` as permanently non-live-eligible while B-06 (regime thresholds) and B-07 remain open. Every rule below was implemented exactly as written, including its still-open items (§15); nothing was tuned, resolved, or silently strengthened to make implementation easier. |
| Approval procedure | Owner signs each item in §16; spec version becomes 1.0.0; registry records it; only then may **live** implementation start |
| No-profit clause | This spec asserts a testable hypothesis only. Nothing here claims or implies profitability (P-14). "Insufficient evidence" is an acceptable validation outcome. |

Conventions: principles P-xx (DOC-02), blockers B-xx (DOC-01 §7), tests T-xx (DOC-02 §4), MarketView contract (DOC-03 §6). All conditions evaluate on **closed candles only** via MarketView; all rule IDs are stable for tests and audit reason codes. This document deliberately avoids undefined terms — "liquidity grab," "strong rejection," "clean sweep," "meaningful level," and "good retest" appear nowhere below without an attached exact, numeric or structural definition (this milestone's explicit instruction).

---

## 1. Purpose and Hypothesis

Hypothesis (to be tested, not assumed): when XAU/USD price trades beyond a well-defined reference level by a bounded amount and then closes back inside it, the excursion was more likely to have exhausted short-term participation on the breakout side than to represent genuine acceptance of the new range — and a confirmed retest of that level followed by renewed rejection offers an entry whose risk can be structurally defined at the excursion's extreme. This spec expresses that idea as deterministic rules so the hypothesis can be validated or rejected by the DOC-05 Phase 5 battery, exactly as DOC-14 did for Trend Pullback.

## 2. Dependencies and Interactions

| Dependency | Status | Effect on this spec |
|---|---|---|
| Regime definitions (`docs/10`, B-06) | Not written | §3 references regime *labels*; their thresholds are external. This spec must be re-reviewed when DOC-10 is approved. |
| Fill model (`docs/11`, B-09) | Partially resolved | §9 defines entry *logic*; fill semantics (stop-order modelling, slippage) are external. |
| Bid/ask availability (B-03) | Unresolved | §11 spread-related parameter units depend on it. |
| Broker/account model (B-04/B-05) | Unresolved | Sizing is not this strategy's concern (§12); no dependency on rules here. |
| Sessions doc (`docs/07`) | Approved (Milestone 3) | §5.1's session-level definition uses `intelligence.sessions`'s existing London/New York window computation directly — no new session logic is introduced here. |
| News blackout rules (`docs/12`, B-10) | Not written | This strategy registers no `required_news_context` (§4) — identical posture to DOC-14; a future news-aware version is a new spec version. |
| Spec template (`docs/13`) | Not written | This document follows DOC-14's own structure, the established de facto template. |

## 3. Compatible Regimes [PROPOSED]

| Regime (15m, per DOC-10) | Long setups | Short setups |
|---|---|---|
| Balanced range | Permitted | Permitted |
| Compression | Permitted | Permitted |
| Bullish trend / Bearish trend / Volatility expansion / Transition / Uncertain | Never | Never |

R-01: If the current regime record is not `balanced_range` or `compression`, the strategy returns `NoTrade(reason=REGIME_INCOMPATIBLE)` without further evaluation. This is deliberately the **opposite** regime family from Trend Pullback's (DOC-14 §3: `bullish_trend`/`bearish_trend` only) — a sweep-and-reject-back-inside-the-range pattern is a range-boundary/reversion concept, not a trend-continuation one; the two strategies are designed to be regime-disjoint by construction, not merely by coincidence. The pipeline additionally enforces this via the strategy manifest (defence in depth, DOC-03 §5.3). Because B-06 is unresolved, `RegimeEngine.classify()` always returns `"uncertain"` — outside both strategies' `supported_regimes` — so R-01 alone already keeps this strategy off any real coordinator run; see §7's C-01 restatement and the Strategy Registry's independent `activation_state` gate (§16 note) for the second, structural mechanism.

## 4. Required Data and Features (strategy manifest)

MarketView must serve, all `verified`, all versioned:

| Item | Timeframe | Used by |
|---|---|---|
| Candles | 5m (primary) | sweep/rejection/retest/trigger logic, previous-day and session level aggregation |
| `atr(atr_period)` | 5m | sweep distance bounds, retest proximity, buffers |
| Swing points `swing(k)` (DOC-14 §5.1's exact definition, reused) | 5m | prior-swing reference level (§5.1 D-03) |
| Current regime record | 15m | R-01 |

No feature outside the existing Feature Engine set (`atr`, DOC-14/Milestone 5) is required — this strategy introduces no new registered feature. Session-window boundaries (§5.1 D-02) are computed directly from `evaluation_time` via `intelligence.sessions`'s existing, approved (Milestone 3) pure functions, not through a new Feature Engine feature or a new `StrategyContext` field — the same "compute deterministically from an already-approved primitive rather than force it through a single-current-value interface" pattern DOC-14's `rules.py` established for its own historical ATR helper (see `strategies.failed_breakout.rules`'s module docstring).

Lookback requirement: `max(level_lookback, atr_period) + swing confirmation lag k + 1 full prior UTC day` closed 5m candles. If MarketView cannot serve the full lookback from `verified` data → `NoTrade(reason=INSUFFICIENT_DATA)` (P-08).

## 5. Deterministic Definitions

Mirroring convention: rules are written for **SHORT** (sweep above a resistance-side level, reject back down). LONG is the exact mirror (swap high↔low, >↔<, above↔below, resistance↔support). Both directions share one implementation and one parameter set [PROPOSED].

### 5.1 Reference levels (three eligible kinds)

- **D-01 Previous-day level**: `PD.high` = the maximum `high` over all primary-timeframe candles whose `open_time` falls within the UTC calendar day `[floor_to_utc_day(evaluation_time) − 1 day, floor_to_utc_day(evaluation_time))` — the UTC calendar day immediately preceding the current one. This is a deliberate simplification pending the vendor daily-boundary convention (docs/06 §5.8, still open): a fixed UTC-midnight boundary, not the NY-17:00 convention `docs/07` §9 otherwise uses for daily *candles*. Flagged here exactly as such, not silently assumed. Ineligible (not computed) until at least one full prior UTC day of closed candles exists in MarketView.
- **D-02 Session level**: `SESS.high` = the maximum `high` over all primary-timeframe candles within the most recently completed London or New York session window (`intelligence.sessions.london_session_window_utc`/`new_york_session_window_utc`, docs/07 §4–§5, whichever session most recently closed relative to `evaluation_time`). Ineligible until at least one full session has completed.
- **D-03 Prior swing level**: the most recent confirmed swing high (DOC-14 §5.1's exact definition — confirmation lag `k`, strict inequality both sides) on the primary timeframe, strictly preceding the current evaluation candle. Ineligible if no swing high has yet confirmed within `level_lookback` candles.

`PD.low`/`SESS.low`/prior confirmed swing **low** mirror D-01–D-03 for long setups.

### 5.2 Active level selection (tie-break — mirrors DOC-14 §5.2's leg tie-break)

At most one reference level is "active" per direction at any evaluation time. If more than one kind (D-01–D-03) is currently eligible and not already mid-cycle (§5.6 DUP-01), the active level is whichever kind's value was **most recently established**: the session level resets at each session boundary, the previous-day level resets at each UTC day boundary, the prior-swing level resets each time a new swing point confirms. Ties (simultaneous establishment) are broken by fixed priority: previous-day > session > prior-swing. Exactly one active level (or none) exists per direction at any evaluation time.

### 5.3 Sweep

SW-01 A **sweep** of the active level `R` (high, short direction) begins at the first closed primary-timeframe candle whose `high > R`. The **sweep extreme** `X` = the highest `high` reached across all consecutive closed candles from the sweep's first candle up to and including the candle that satisfies §5.4's rejection condition (measured over the sweep's own duration, not a fixed window).

SW-02 **Minimum sweep distance**: `X − R ≥ min_sweep_atr × atr(atr_period)` (else `NoTrade`/cycle-abandon reason `SWEEP_TOO_SHALLOW` — the excursion is too small to be distinguishable from ordinary noise around the level).

SW-03 **Maximum sweep distance**: `X − R ≤ max_sweep_atr × atr(atr_period)` (else reason `SWEEP_TOO_DEEP` — this is a genuine breakout continuation, not a failed one, under this spec's own numeric boundary).

SW-04 **Sweep timeout**: if no candle within `sweep_timeout` closed candles of the sweep's first candle satisfies §5.4's rejection condition, the sweep is **accepted** rather than failed (reason `SWEEP_ACCEPTED_NO_REJECTION`) and the level returns to eligible for a fresh sweep.

### 5.4 Rejection (close-back-inside requirement)

RJ-01 The **rejection candle** is the first closed candle, at or after SW-02/SW-03 are satisfied, whose `close ≤ R`. Its existence within `sweep_timeout` candles of the sweep's first candle is required by SW-04.

### 5.5 Retest and confirmation trigger

RT-01 **Retest window**: within `retest_window` closed candles after the rejection candle, price must trade back to within `retest_proximity_atr × atr(atr_period)` of `R` from below (i.e., some candle's `low ≤ R + retest_proximity_atr × atr(atr_period)`, while that candle's `high` has not exceeded `X` — see I-01). The first candle satisfying this is the **retest candle**. If no candle within `retest_window` satisfies it, the cycle expires (reason `RETEST_NOT_REACHED`).

TR-01 **Confirmation trigger**: the first closed candle after the retest candle whose `close < retest_candle.low AND close < R` (the same "structural close beyond a specific reference candle's extreme" pattern DOC-14 §7 C-04 uses for its own trigger, reused deliberately rather than inventing a new momentum concept).

### 5.6 Duplicate prevention and attempt limits

DUP-01 One candidate emission per completed `(kind, level_value, direction)` cycle (mirrors DOC-14 C-08/OD-6) — once a cycle reaches TR-01, `SWEEP_ACCEPTED_NO_REJECTION`, `RETEST_NOT_REACHED`, or an I-01 invalidation, that exact tuple may not requalify until the underlying level value is superseded (§5.2). The pipeline's existing duplicate/leg-suppression mechanism (Milestone 5, `pipeline.validation`) enforces this via a `sweep_key`, structurally analogous to Trend Pullback's `leg_key`.

ATT-01 **Maximum attempts per level**: no more than `max_attempts_per_level` distinct sweep cycles (each reaching at least SW-01) may be attempted against the same underlying `(kind, level_value, direction)` before it is superseded; beyond that, `NoTrade(reason=MAX_ATTEMPTS_REACHED)`.

## 6. Setup State Machine [PROPOSED]

```mermaid
stateDiagram-v2
    [*] --> SCANNING
    SCANNING --> SWEEPING: SW-01 sweep begins
    SWEEPING --> REJECTED: RJ-01 close back inside (SW-02/SW-03 hold)
    SWEEPING --> SCANNING: SW-04 timeout, no rejection (SWEEP_ACCEPTED_NO_REJECTION)
    SWEEPING --> SCANNING: SW-02/SW-03 fail (too shallow/too deep)
    REJECTED --> RETEST_ARMED: within retest_window
    RETEST_ARMED --> TRIGGER_ARMED: RT-01 retest candle found
    RETEST_ARMED --> SCANNING: retest_window elapses (RETEST_NOT_REACHED)
    TRIGGER_ARMED --> CANDIDATE_EMITTED: TR-01 trigger, C-01..C-08 all true
    TRIGGER_ARMED --> INVALIDATED: I-01 re-break of X at any point
    TRIGGER_ARMED --> SCANNING: trigger_expiry candles elapse (TRIGGER_EXPIRED)
    INVALIDATED --> SCANNING
    CANDIDATE_EMITTED --> [*]: handed to pipeline
```

State is recomputed from MarketView at every 5m close (stateless re-derivation — no hidden memory, P-01). All transitions are recorded with rule-ID reasons (P-13).

## 7. Entry Conditions (short) — all must hold at one 5m close [PROPOSED]

| ID | Condition |
|---|---|
| C-01 | Regime = `balanced_range` or `compression` (R-01) |
| C-02 | A qualified sweep-reject-retest cycle exists (SW-01..SW-04, RJ-01, RT-01) |
| C-03 | Retest candle has not re-broken beyond `X` since the rejection candle (I-01 has not fired) |
| C-04 | Trigger: current 5m close satisfies TR-01 |
| C-05 | Volatility floor: `atr(atr_period) ≥ atr_floor` |
| C-06 | Data health: all manifest items `verified` (else `INSUFFICIENT_DATA`) |
| C-07 | Planned R:R ≥ `min_rr` computed per §9 (else `NoTrade(reason=RR_TOO_LOW)`) |
| C-08 | No candidate already emitted for this `(kind, level_value, direction)` cycle (DUP-01), and `max_attempts_per_level` not exceeded (ATT-01) |

If all true → emit `SetupCandidate`; else `NoTrade` with the first failing rule ID as reason code. *No Trade is the expected majority outcome* (P-12). Blackout windows, spread, position limits, and account risk are **not** checked here — they belong to the pipeline gates and Risk Engine (§12).

## 8. Invalidation and Expiry [PROPOSED]

| ID | Condition | Result |
|---|---|---|
| I-01 | Any closed candle between the rejection candle and the trigger closes `> X` (short) — the sweep's own extreme is re-broken | INVALIDATED (reason `INVALIDATED_REBREAK`) |
| I-02 | Regime record changes away from `balanced_range`/`compression` | INVALIDATED (reason `INVALIDATED_REGIME_CHANGED`) |
| I-03 | A higher-priority or more-recently-established level (§5.2 tie-break) supersedes the active one | back to SCANNING under the new level |
| I-04 | `retest_window` closed candles elapse after the rejection candle without a qualifying retest | SCANNING (reason `RETEST_NOT_REACHED`) |
| I-05 | `trigger_expiry` closed candles elapse after the retest candle without C-01..C-08 all true | EXPIRED (reason `TRIGGER_EXPIRED`) |

## 9. Entry, Stop, Target [PROPOSED]

- E-01 Entry logic: **market entry** at the close of the TR-01 trigger candle, plus `entry_buffer_atr × atr(atr_period)` in the trade direction (away from the level) — DOC-14's stop-entry-with-buffer pattern would require a forward-looking pending order above/below a not-yet-formed candle, which is unnecessary here since TR-01 is already a confirmed close-based signal; entry is the confirmed close itself, buffered. Fill semantics per DOC-11/B-09. Listed as an open decision (§15 OD-1) since an alternative (limit order at a subsequent retest of the trigger candle's own extreme) remains undecided.
- S-01 Initial stop: `X + stop_buffer_atr × atr(atr_period)` (short) — beyond the sweep's own extreme, the level at which the failed-breakout thesis itself is falsified. The strategy never proposes a wider stop later; stop modification other than tightening-by-rule is prohibited system-wide (PD-12, enforced by Risk Engine).
- T-01 Target: single target at `entry − target_r × (stop − entry)` (short; mirrored `+` for long).
- C-07 check: `target_r ≥ min_rr` must hold by construction; if `stop − entry ≤ 0` (degenerate) → `NoTrade(reason=DEGENERATE_GEOMETRY)`.
- M-01 In-trade management: none in v0.1 — no trailing, no partials, no break-even moves. Any management feature is a new spec version (P-06).

All arithmetic uses the deterministic feature values captured in the fingerprint's source candle IDs; the candidate payload (§10) carries the exact numbers so the Risk Engine and audit can recompute them (T-REPLAY).

## 10. SetupCandidate Payload

`strategy_id`, `spec_version`, `direction`, entry logic type + level, stop, target, computed planned R:R, level reference (`kind`, `level_value`, establishing candle ID), sweep extreme `X`'s candle ID, rejection candle ID, retest candle ID, trigger candle ID, all parameter values used, rule-ID trace (which conditions passed), regime record ref. No free text — rationale codes only; narrative belongs to the AI plane (P-04).

## 11. Parameters and Allowed Ranges [PROPOSED]

Defaults are starting points for validation, not tuned values. Robustness testing (DOC-05 P5) must perturb across the allowed range; performance cliffs at range edges are a validation red flag per `docs/27` (B-11).

| Parameter | Default | Allowed range | Unit / note |
|---|---|---|---|
| `k` (swing width, D-03) | 3 | 2–5 | candles |
| `level_lookback` | 96 | 48–288 | 5m candles |
| `min_sweep_atr` | 0.15 | 0.05–0.40 | × ATR |
| `max_sweep_atr` | 1.5 | 0.8–3.0 | × ATR; must exceed `min_sweep_atr` |
| `sweep_timeout` | 6 | 3–12 | 5m candles |
| `retest_window` | 12 | 6–24 | 5m candles |
| `retest_proximity_atr` | 0.20 | 0.05–0.50 | × ATR |
| `atr_period` | 14 | 7–28 | 5m candles |
| `atr_floor` | open | open | unit unresolved: absolute USD vs trailing percentile — see §15 OD-3, identical open item to DOC-14 |
| `entry_buffer_atr` | 0.10 | 0.0–0.25 | × ATR |
| `stop_buffer_atr` | 0.15 | 0.05–0.40 | × ATR |
| `target_r` | 1.5 | 1.0–2.5 | R multiple; floor = `min_rr` |
| `min_rr` | 1.5 | fixed | PD-12 system floor — not tunable below |
| `trigger_expiry` | 6 | 3–12 | 5m candles |
| `max_attempts_per_level` | 2 | 1–3 | count |

Constraint rules (validated at config load): `min_sweep_atr < max_sweep_atr`; `target_r ≥ min_rr`. Any parameter change = new configuration version (P-06).

## 12. What This Strategy Does NOT Do (boundary restatement)

No position sizing, no exposure checks, no daily/weekly loss awareness, no blackout awareness, no spread checks, no publication — all pipeline/Risk Engine authority (P-05). No AI input of any kind reaches these rules (P-04). The strategy is a pure function: `(MarketView, regime, config) → SetupCandidate | NoTrade`.

## 13. Validation Requirements (pre-promotion)

Per DOC-05 Phase 5 and `docs/27` (B-11, thresholds pending): in-sample/OOS split, walk-forward, parameter perturbation across §11 ranges, seeded Monte Carlo on trade sequence, stress scenarios (data-gap injections, spread shocks per fill model, delayed-entry, missed-trade), regime-conditional breakdown. Report must state trade counts per regime, per session, and per level-kind (D-01/D-02/D-03); verdicts: `promote-to-shadow`, `revise`, or `insufficient evidence`. This spec makes no performance prediction.

## 14. Non-Goals (this spec, v0.1)

No multi-target ladders; no trailing logic; no volume/order-flow confluence (features not yet confirmed, B-01); no long-only or short-only asymmetric parameters; no 1m refinement; no news-blackout awareness (identical posture to DOC-14 — a future news-aware version is a new spec version, B-10 also still open).

## 15. Open Decisions Within This Spec

| # | Question | Options |
|---|---|---|
| OD-1 | Entry mechanism (E-01) | market-at-trigger-close-plus-buffer (proposed) vs limit at a subsequent retest of the trigger candle's own extreme |
| OD-2 | `atr_floor` unit | absolute USD vs trailing-window percentile (deterministic) vs drop C-05 entirely — identical open item to DOC-14 OD-3 |
| OD-3 | Level-kind priority (§5.2 tie-break) | previous-day > session > prior-swing (proposed) vs prior-swing > session > previous-day vs widest-level-wins |
| OD-4 | Target style (T-01) | fixed R (proposed) vs structural (opposite side of the range) vs min(structural, fixed) |
| OD-5 | Shared vs per-direction parameters | shared (proposed) vs separate short/long configs |
| OD-6 | Maximum attempts scope (ATT-01) | per exact level value (proposed) vs per underlying kind regardless of value change |

## 16. Approval Checklist (B-07 remains open until all signed)

- [ ] §3 regime compatibility (R-01)
- [ ] §5 definitions (reference levels, sweep, rejection, retest, trigger incl. tie-breaks)
- [ ] §7 entry conditions C-01…C-08
- [ ] §8 invalidation I-01…I-05
- [ ] §9 entry/stop/target E-01, S-01, T-01, M-01
- [ ] §11 parameter defaults and ranges
- [ ] §15 open decisions OD-1…OD-6 resolved
- [ ] Reviewer attests: two independent implementers reading §5–§9 would produce identical logic (DOC-05 P5 exit criterion)

## 17. Acceptance Criteria (implementation, once approved)

- [ ] AC-24-1: Implementation consumes only the §4 manifest via MarketView (T-IMPORT, T-LOOKAHEAD).
- [ ] AC-24-2: Every rule ID (R/D/SW/RJ/RT/TR/C/I/E/S/T/M/DUP/ATT) has at least one T-UNIT case, including boundary cases: `X − R = min_sweep_atr × atr`, `X − R = max_sweep_atr × atr`, retest at exactly `retest_proximity_atr × atr`, tie-disqualification in swings.
- [ ] AC-24-3: T-PROP invariants: never emits with planned R:R < `min_rr`; never emits outside permitted regimes; stateless re-derivation — evaluating any historical instant twice yields identical state (P-01).
- [ ] AC-24-4: Golden-file fixture set covering each state-machine path (§6), including EXPIRED and all INVALIDATED causes.
- [ ] AC-24-5: NoTrade reason codes exactly match first-failing-rule semantics (§7) on fixtures (T-INT).
- [ ] AC-24-6: Backtest determinism on a snapshot manifest — two runs byte-identical (T-REPLAY).

## 18. Failure Conditions

Missing/non-`verified` manifest data → `NoTrade(INSUFFICIENT_DATA)`, never a guess (P-08, P-11). Regime record absent or stale → `NoTrade(REGIME_UNAVAILABLE)`. Config failing §11 constraint rules → strategy refuses to load (registry rejects the config version). Live replay mismatch involving this strategy → auto-disable per P-01.

## 19. Traceability

| Section | Tests | Principles / blockers |
|---|---|---|
| §5–§8 rules | T-UNIT, T-PROP, golden files | P-01, P-02 |
| §9 geometry | T-UNIT, T-VETO (risk recompute) | P-05, PD-12 |
| §11 config | registry validation tests | P-06 |
| §13 validation | T-REPLAY, experiment records | B-11, P-14 |
| Whole spec | T-PARITY (shadow window) | P-03 |

---
*End of DOC-24. Status remains PROPOSED until §16 is complete.*
