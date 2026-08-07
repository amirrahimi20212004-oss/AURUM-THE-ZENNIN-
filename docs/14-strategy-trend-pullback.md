# /docs/14-strategy-trend-pullback.md

# Strategy Specification — Gold Trend Pullback (XAU/USD)

| Field | Value |
|---|---|
| Document ID | DOC-14 |
| Strategy ID | `trend_pullback` |
| Spec version | 0.1.0-PROPOSED |
| Status | **PROPOSED — UNAPPROVED. Every rule in this document is a candidate. B-07 remains OPEN until the approval checklist in §16 is fully signed. No *live* implementation may begin from this document (DOC-05 §8 gate).** |
| Milestone 5 note | Milestone 5's task explicitly directed a **research-only** implementation of this spec ahead of §16 sign-off, so the hypothesis can be run through the Milestone 4 validation pipeline. This is not an approval: §16 remains fully unsigned, B-07 remains open, spec version stays `0.1.0-PROPOSED`, and `registry.strategies` records `trend_pullback`'s `activation_state` as permanently non-live-eligible while B-06 (regime thresholds) and B-07 remain open. Every rule below was implemented exactly as written, including its still-open items (§15); nothing was tuned, resolved, or silently strengthened to make implementation easier. |
| Approval procedure | Owner signs each item in §16; spec version becomes 1.0.0; registry records it; only then may **live** implementation start |
| No-profit clause | This spec asserts a testable hypothesis only. Nothing here claims or implies profitability (P-14). "Insufficient evidence" is an acceptable validation outcome. |

Conventions: principles P-xx (DOC-02), blockers B-xx (DOC-01 §7), tests T-xx (DOC-02 §4), MarketView contract (DOC-03 §6). All conditions evaluate on **closed candles only** via MarketView; all rule IDs are stable for tests and audit reason codes.

---

## 1. Purpose and Hypothesis

Hypothesis (to be tested, not assumed): during established directional regimes in XAU/USD, price movements that retrace a bounded fraction of a qualified impulse leg and then resume in the regime direction offer entries whose risk can be structurally defined at the pullback extreme. This spec expresses that idea as deterministic rules so the hypothesis can be validated or rejected by the DOC-05 Phase 5 battery.

## 2. Dependencies and Interactions

| Dependency | Status | Effect on this spec |
|---|---|---|
| Regime definitions (`docs/10`, B-06) | Not written | §3 references regime *labels*; their thresholds are external. This spec must be re-reviewed when DOC-10 is approved. |
| Fill model (`docs/11`, B-09) | Not written | §9 defines entry *logic*; fill semantics (stop-order modelling, slippage) are external. |
| Bid/ask availability (B-03) | Unresolved | §11 spread-related parameter units depend on it. |
| Broker/account model (B-04/B-05) | Unresolved | Sizing is not this strategy's concern (§12); no dependency on rules here. |
| Sessions doc (`docs/07`) | Not written | This strategy proposes **no session filter** in v0.1 (§14); any later session filter is a new spec version. |
| Spec template (`docs/13`) | **Written (Milestone 71)** | DOC-13 was extracted from this document's structure, as this row anticipated — §§1–18 here are already conforming and keep their numbers. Retrofit to full conformance is Milestone 72: add §1.1 mechanism, §1.2 counterparty, §19 cost, §20 risk, §21 monitoring; extend §13 with multiplicity and regime coverage; renumber §19 Traceability → §22. This spec is **not yet conforming** until that is done. |

## 3. Compatible Regimes [PROPOSED]

| Regime (15m, per DOC-10) | Long setups | Short setups |
|---|---|---|
| Bullish trend | Permitted | Never |
| Bearish trend | Never | Permitted |
| Balanced range / Volatility expansion / Transition / Uncertain | Never | Never |

R-01: If the current regime record is not `bullish_trend` or `bearish_trend`, the strategy returns `NoTrade(reason=REGIME_INCOMPATIBLE)` without further evaluation. The pipeline additionally enforces this via the strategy manifest (defence in depth, DOC-03 §5.3).

## 4. Required Data and Features (strategy manifest)

MarketView must serve, all `verified`, all versioned:

| Item | Timeframe | Used by |
|---|---|---|
| Candles | 5m (primary), 1h | leg/pullback/trigger logic; alignment filter |
| `ema(close, ema_period)` | 1h | C-02 alignment |
| `atr(atr_period)` | 5m | leg qualification, buffers, volatility floor |
| Swing points `swing(k)` (feature-engine primitive, §5.1) | 5m | leg identification |
| Current regime record | 15m | R-01 |

Lookback requirement: `max(leg_lookback, ema_period × 12, atr_period) + swing confirmation lag` closed 5m candles. If MarketView cannot serve the full lookback from `verified` data → `NoTrade(reason=INSUFFICIENT_DATA)` (P-08).

## 5. Deterministic Definitions

Mirroring convention: rules are written for LONG. SHORT is the exact mirror (swap high↔low, >↔<, +↔−). Both directions share one implementation and one parameter set [PROPOSED].

### 5.1 Swing points (with confirmation lag — look-ahead safe)

- Candle `i` is a **swing low** iff `low[i] < low[i−j]` and `low[i] < low[i+j]` for all `j ∈ 1..k` (strict inequalities; any tie disqualifies).
- A swing point is **confirmed** only at the close of candle `i+k`. Before confirmation it does not exist for this strategy (P-02).
- Swing highs mirrored.

### 5.2 Impulse leg (long)

At each 5m close, let `B` = most recent confirmed swing high within `leg_lookback` closed candles, and `A` = most recent confirmed swing low strictly preceding `B`. A qualified leg exists iff:

- L-01: both `A` and `B` exist within the lookback;
- L-02: `B.high − A.low ≥ leg_min_atr × atr(atr_period)` evaluated at the close that confirmed `B`;
- L-03: no confirmed swing low between `A` and `B` breaks below `A.low`.

Tie-breaking: if multiple candidate legs exist, the one with the most recent `B` is the leg. Exactly one leg (or none) exists at any evaluation time.

### 5.3 Pullback depth

`d = (B.high − L_pb) / (B.high − A.low)`, where `L_pb` = lowest low of closed 5m candles after `B` up to evaluation time. The **deepest pullback candle** is the candle attaining `L_pb` (if several, the most recent).

## 6. Setup State Machine [PROPOSED]

```mermaid
stateDiagram-v2
    [*] --> SCANNING
    SCANNING --> LEG_IDENTIFIED: L-01..L-03 true
    LEG_IDENTIFIED --> PULLBACK_ACTIVE: d >= r_min
    PULLBACK_ACTIVE --> TRIGGER_ARMED: C-04 trigger close
    PULLBACK_ACTIVE --> INVALIDATED: I-01..I-04 any true
    TRIGGER_ARMED --> CANDIDATE_EMITTED: C-01..C-08 all true
    TRIGGER_ARMED --> INVALIDATED: I-01..I-04 any true
    TRIGGER_ARMED --> EXPIRED: trigger_expiry candles elapse
    LEG_IDENTIFIED --> SCANNING: newer leg replaces (5.2 tie-break)
    INVALIDATED --> SCANNING
    EXPIRED --> SCANNING
    CANDIDATE_EMITTED --> [*]: handed to pipeline
```

State is recomputed from MarketView at every 5m close (stateless re-derivation — no hidden memory, P-01). All transitions are recorded with rule-ID reasons (P-13).

## 7. Entry Conditions (long) — all must hold at one 5m close [PROPOSED]

| ID | Condition |
|---|---|
| C-01 | Regime = `bullish_trend` (R-01) |
| C-02 | Last closed 1h candle: `close > ema(close, ema_period)` |
| C-03 | Qualified leg exists (L-01..L-03) and pullback depth satisfies `r_min ≤ d ≤ r_max` at, or at any closed candle since, the deepest pullback candle |
| C-04 | Trigger: current 5m close > high of the deepest pullback candle AND > previous 5m candle's high |
| C-05 | Volatility floor: `atr(atr_period) ≥ atr_floor` |
| C-06 | Data health: all manifest items `verified` (else `INSUFFICIENT_DATA`) |
| C-07 | Planned R:R ≥ `min_rr` computed per §9 (else `NoTrade(reason=RR_TOO_LOW)`) |
| C-08 | No candidate already emitted for this leg (one attempt per leg) |

If all true → emit `SetupCandidate`; else `NoTrade` with the first failing rule ID as reason code. *No Trade is the expected majority outcome* (P-12). Blackout windows, spread, position limits, and account risk are **not** checked here — they belong to the pipeline gates and Risk Engine (§12).

## 8. Invalidation and Expiry [PROPOSED]

| ID | Condition | Result |
|---|---|---|
| I-01 | `d ≥ inval_ratio` at any 5m close (pullback too deep) | INVALIDATED |
| I-02 | 5m close < `A.low` | INVALIDATED |
| I-03 | Regime record changes away from `bullish_trend` | INVALIDATED |
| I-04 | A new qualified leg supersedes (5.2 tie-break) | back to SCANNING under new leg |
| I-05 | `trigger_expiry` closed 5m candles elapse after TRIGGER_ARMED without C-01..C-08 all true | EXPIRED |

## 9. Entry, Stop, Target [PROPOSED]

- E-01 Entry logic: **stop-entry order** at `trigger_close_high + entry_buffer_atr × atr(atr_period)` where `trigger_close_high` = high of the C-04 trigger candle. Order validity: `trigger_expiry` closed 5m candles. (Fill semantics per DOC-11/B-09. Alternative — market-on-next-open — listed in §15.)
- S-01 Initial stop: `L_pb − stop_buffer_atr × atr(atr_period)`, both evaluated at the trigger candle close. The strategy never proposes a wider stop later; stop modification other than tightening-by-rule is prohibited system-wide (PD-12, enforced by Risk Engine).
- T-01 Target: single target at `entry + target_r × (entry − stop)`.
- C-07 check: `target_r ≥ min_rr` must hold by construction; if `entry − stop ≤ 0` (degenerate) → `NoTrade(reason=DEGENERATE_GEOMETRY)`.
- M-01 In-trade management: none in v0.1 — no trailing, no partials, no break-even moves. Any management feature is a new spec version (P-06).

All arithmetic uses the deterministic feature values captured in the fingerprint's source candle IDs; the candidate payload (§10) carries the exact numbers so the Risk Engine and audit can recompute them (T-REPLAY).

## 10. SetupCandidate Payload

`strategy_id`, `spec_version`, `direction`, entry logic type + level, stop, target, computed planned R:R, leg refs (`A`, `B`, deepest-pullback candle IDs), trigger candle ID, all parameter values used, rule-ID trace (which conditions passed), regime record ref. No free text — rationale codes only; narrative belongs to the AI plane (P-04).

## 11. Parameters and Allowed Ranges [PROPOSED]

Defaults are starting points for validation, not tuned values. Robustness testing (DOC-05 P5) must perturb across the allowed range; performance cliffs at range edges are a validation red flag per `docs/27` (B-11; renumbered from displaced `docs/18` per ADR-0001).

| Parameter | Default | Allowed range | Unit / note |
|---|---|---|---|
| `k` (swing width) | 3 | 2–5 | candles |
| `leg_lookback` | 96 | 48–288 | 5m candles |
| `leg_min_atr` | 3.0 | 1.5–6.0 | × ATR |
| `atr_period` | 14 | 7–28 | 5m candles |
| `r_min` | 0.33 | 0.20–0.50 | leg fraction |
| `r_max` | 0.66 | 0.50–0.80 | leg fraction; must exceed `r_min` |
| `inval_ratio` | 0.85 | 0.75–1.00 | leg fraction; must exceed `r_max` |
| `ema_period` | 50 | 20–100 | 1h candles |
| `atr_floor` | open | open | unit unresolved: absolute USD vs trailing percentile — see §15 |
| `entry_buffer_atr` | 0.10 | 0.0–0.25 | × ATR |
| `stop_buffer_atr` | 0.25 | 0.10–0.50 | × ATR |
| `target_r` | 2.0 | 1.5–3.0 | R multiple; floor = `min_rr` |
| `min_rr` | 1.5 | fixed | PD-12 system floor — not tunable below |
| `trigger_expiry` | 6 | 3–12 | 5m candles |

Constraint rules (validated at config load): `r_min < r_max < inval_ratio ≤ 1.0`; `target_r ≥ min_rr`. Any parameter change = new configuration version (P-06).

## 12. What This Strategy Does NOT Do (boundary restatement)

No position sizing, no exposure checks, no daily/weekly loss awareness, no blackout awareness, no spread checks, no publication — all pipeline/Risk Engine authority (P-05). No AI input of any kind reaches these rules (P-04). The strategy is a pure function: `(MarketView, regime, config) → SetupCandidate | NoTrade`.

## 13. Validation Requirements (pre-promotion)

Per DOC-05 Phase 5 and `docs/27` (B-11, thresholds pending; renumbered from displaced `docs/18` per ADR-0001): in-sample/OOS split, walk-forward, parameter perturbation across §11 ranges, seeded Monte Carlo on trade sequence, stress scenarios (data-gap injections, spread shocks per fill model), regime-conditional breakdown. Report must state trade counts per regime and per year; verdicts: `promote-to-shadow`, `revise`, or `insufficient evidence`. This spec makes no performance prediction.

## 14. Non-Goals (this spec, v0.1)

No session filter (any London/NY-open bias — including the provisional "London Strategic Edge", PD-08 — must arrive as evidence through validation, not assumption); no multi-target ladders; no trailing logic; no volume/DXY/yield confluence (features not yet confirmed, B-01); no short-only or long-only asymmetric parameters; no 1m refinement (NG-05).

## 15. Open Decisions Within This Spec

| # | Question | Options |
|---|---|---|
| OD-1 | Entry mechanism (E-01) | stop-entry at buffer (proposed) vs market-on-next-open vs limit at retest |
| OD-2 | Trigger definition (C-04) | structural close-above (proposed) vs EMA-reclaim vs momentum threshold |
| OD-3 | `atr_floor` unit | absolute USD vs trailing-window percentile (deterministic) vs drop C-05 entirely |
| OD-4 | Target style (T-01) | fixed R (proposed) vs structural (leg extension) vs min(structural, fixed) |
| OD-5 | Shared vs per-direction parameters | shared (proposed) vs separate long/short configs |
| OD-6 | One-attempt-per-leg (C-08) | keep (proposed) vs allow N re-arms |

## 16. Approval Checklist (B-07 remains open until all signed)

- [ ] §3 regime compatibility (R-01)
- [ ] §5 definitions (swing/leg/depth incl. tie-breaks and confirmation lag)
- [ ] §7 entry conditions C-01…C-08
- [ ] §8 invalidation I-01…I-05
- [ ] §9 entry/stop/target E-01, S-01, T-01, M-01
- [ ] §11 parameter defaults and ranges
- [ ] §15 open decisions OD-1…OD-6 resolved
- [ ] Reviewer attests: two independent implementers reading §5–§9 would produce identical logic (DOC-05 P5 exit criterion)

## 17. Acceptance Criteria (implementation, once approved)

- [ ] AC-14-1: Implementation consumes only the §4 manifest via MarketView (T-IMPORT, T-LOOKAHEAD).
- [ ] AC-14-2: Every rule ID (R/L/C/I/E/S/T/M) has at least one T-UNIT case, including boundary cases: `d = r_min`, `d = r_max`, `d = inval_ratio`, tie-disqualification in swings, `close_time = evaluation_time`.
- [ ] AC-14-3: T-PROP invariants: never emits with planned R:R < `min_rr`; never emits outside permitted regimes; stateless re-derivation — evaluating any historical instant twice yields identical state (P-01).
- [ ] AC-14-4: Golden-file fixture set covering each state-machine path (§6), including EXPIRED and all INVALIDATED causes.
- [ ] AC-14-5: NoTrade reason codes exactly match first-failing-rule semantics (§7) on fixtures (T-INT).
- [ ] AC-14-6: Backtest determinism on a snapshot manifest — two runs byte-identical (T-REPLAY).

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
*End of DOC-14. Status remains PROPOSED until §16 is complete.*
