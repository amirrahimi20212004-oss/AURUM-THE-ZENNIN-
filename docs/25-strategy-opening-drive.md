# /docs/25-strategy-opening-drive.md

# Strategy Specification — Gold Opening Drive (XAU/USD)

| Field | Value |
|---|---|
| Document ID | DOC-25 |
| Strategy ID | `opening_drive` |
| Spec version | 0.1.0-PROPOSED |
| Status | **PROPOSED — UNAPPROVED. Every rule in this document is a candidate. B-07 remains OPEN until the approval checklist in §16 is fully signed. No *live* implementation may begin from this document (DOC-05 §8 gate).** |
| Milestone 8 note | Milestone 8's task explicitly directed a **research-only** implementation of this spec ahead of §16 sign-off, so the hypothesis can be run through the Milestone 4 validation pipeline alongside Trend Pullback (DOC-14) and Failed Breakout (DOC-24) — the same posture Milestones 5 and 6 established for those strategies. This is not an approval: §16 remains fully unsigned, B-07 remains open, spec version stays `0.1.0-PROPOSED`, and `registry.strategies` records `opening_drive`'s `activation_state` as permanently non-live-eligible while B-06 (regime thresholds) and B-07 remain open. Every rule below was implemented exactly as written, including its still-open items (§15); nothing was tuned, resolved, or silently strengthened to make implementation easier. |
| B-08 note | This document supplies the **research half** `docs/07` §11 explicitly left open ("does not decide which one (or both) defines the strategy's Opening Drive window... requires the DOC-15 registration and validation process"). §5.1 below is that proposal — a testable candidate, not a claim already validated against real data (none exists yet, B-01 open). B-08 is therefore **further informed by this document, not resolved by it**: full resolution still requires the DOC-15 validation campaign §13 describes, against real `verified` data this project does not yet have. **Milestone 66 update**: §5.1 OW-01's selection rule (mechanical only, no empirical claim) has been formalized into `docs/07` §16 and its implementation promoted to `intelligence.sessions.opening_drive_active_session_utc`; `select_active_session` below now delegates to it. This document's own §15 OD-3, §16 approval checklist, and every other open item are unchanged and unaffected — only the mechanical selection rule was elevated, not validated or approved. |
| Approval procedure | Owner signs each item in §16; spec version becomes 1.0.0; registry records it; only then may **live** implementation start |
| No-profit clause | This spec asserts a testable hypothesis only. Nothing here claims or implies profitability (P-14). "Insufficient evidence" is an acceptable validation outcome. |

Conventions: principles P-xx (DOC-02), blockers B-xx (DOC-01 §7), tests T-xx (DOC-02 §4), MarketView contract (DOC-03 §6). All conditions evaluate on **closed candles only** via MarketView; all rule IDs are stable for tests and audit reason codes. This document deliberately avoids undefined terms — "drift," "momentum," "liquidity step-change," and "confirmed continuation" appear nowhere below without an attached exact, numeric or structural definition (the same discipline `docs/24` established).

---

## 1. Purpose and Hypothesis

Hypothesis (to be tested, not assumed — DOC-16 GM-13, tier **[H]**): *"the London/New York liquidity step-change [DOC-16 §4, tier [E] for the step-change's existence] may impart short-horizon directional drift"* — i.e., the initial directional push immediately after a major session opens is more likely to continue than reverse over the next several 5-minute candles, offering a momentum-continuation entry once that push breaks beyond its own opening range. This spec expresses that idea as deterministic rules so the hypothesis can be validated or rejected by the DOC-05 Phase 5 battery, exactly as DOC-14 and DOC-24 did for their own hypotheses. Unlike Failed Breakout (a reversal-at-a-level concept) and unlike Trend Pullback's EMA-based continuation entry, Opening Drive is a **session-open breakout-continuation** concept — a third, structurally distinct mechanism for engaging the same class of regime (§3).

## 2. Dependencies and Interactions

| Dependency | Status | Effect on this spec |
|---|---|---|
| Regime definitions (`docs/10`, B-06) | Not written | §3 references regime *labels*; their thresholds are external. This spec must be re-reviewed when DOC-10 is approved. |
| Regime engine (`docs/17`) | IMPLEMENTATION-READY STRUCTURE | §17 §3.2's own compatibility table already proposes `opening_drive` (OD) for Bull Trend / Bear Trend, prohibited in Balanced Range — §3 below adopts that proposal directly rather than inventing an independent pairing; docs/17 §13 records this as one of its own still-open decisions, so this spec's adoption is a proposal on both sides, not a settled cross-document fact. |
| Fill model (`docs/11`, B-09) | Partially resolved | §9 defines entry *logic*; fill semantics (stop-order modelling, slippage) are external. |
| Bid/ask availability (B-03) | Unresolved | No spread-dependent rule appears in this spec (identical posture to DOC-14/DOC-24). |
| Broker/account model (B-04/B-05) | Unresolved | Sizing is not this strategy's concern (§12); no dependency on rules here. |
| Sessions doc (`docs/07`) | Approved (Milestone 3); Opening Drive's own research half explicitly deferred to this document (§11) | §5.1 uses `intelligence.sessions`'s existing, approved London/New York session-open computation directly — no new session-time logic is introduced here; only which candles after that open count as the "opening window" is new, and that is a strategy-design choice, not a time-mechanics one. |
| News blackout rules (`docs/12`, B-10) | Not written | This strategy registers no `required_news_context` (§4) — identical posture to DOC-14/DOC-24; a future news-aware version is a new spec version. |
| Spec template (`docs/13`) | Not written | This document follows DOC-14/DOC-24's own structure, the established de facto template. |

## 3. Compatible Regimes [PROPOSED]

| Regime (15m, per DOC-10) | Long setups | Short setups |
|---|---|---|
| Bull trend | Permitted | Never |
| Bear trend | Never | Permitted |
| Balanced range / Compression / Volatility expansion / Transition / Uncertain | Never | Never |

R-01: If the current regime record is not `bull_trend` (for long) or `bear_trend` (for short), the strategy returns `NoTrade(reason=REGIME_INCOMPATIBLE)` without further evaluation. This adopts `docs/17` §3.2's own [PROPOSED] compatibility table entry for `opening_drive` directly: compatible with Bull Trend / Bear Trend (alongside Trend Pullback), prohibited in Balanced Range (alongside Trend Pullback, for the identical reason — a directional-continuation concept has no defined "direction" to continue in a two-sided range). This is **not** the same regime-slice-sharing arrangement Failed Breakout uses: Opening Drive occupies the *same* regime slice as Trend Pullback, deliberately, because both are trend-continuation hypotheses tested via structurally different trigger mechanisms (session-open breakout here, vs. EMA-pullback there) rather than different market conditions — `pipeline.ranking`'s existing tie-break chain (unchanged, Milestone 5) is exactly the mechanism that resolves the case where both fire for the same instrument/direction/cycle. Because B-06 is unresolved, `RegimeEngine.classify()` always returns `"uncertain"` — outside `supported_regimes` — so R-01 alone already keeps this strategy off any real coordinator run; see §7's C-01 restatement and the Strategy Registry's independent `activation_state` gate (§16 note) for the second, structural mechanism.

## 4. Required Data and Features (strategy manifest)

MarketView must serve, all `verified`, all versioned:

| Item | Timeframe | Used by |
|---|---|---|
| Candles | 5m (primary) | opening-window/opening-range/trigger logic |
| `atr(atr_period)` | 5m | drive-size threshold, buffers |
| Current regime record | 15m | R-01 |

No feature outside the existing Feature Engine set (`atr`, DOC-14/Milestone 5) is required — this strategy introduces no new registered feature and, unlike Trend Pullback/Failed Breakout, needs no swing-point primitive at all: an opening window is defined purely by session-open time (already an approved, mechanical `intelligence.sessions` computation), not by price structure. Session-open instants (§5.1) are computed directly from `evaluation_time` via `intelligence.sessions`'s existing, approved (Milestone 3) pure functions — the identical "compute deterministically from an already-approved primitive" pattern DOC-24's `rules.py` established for its own session-level reference (D-02).

Lookback requirement: `max(opening_window_candles, atr_period) + trigger_window + 1` closed 5m candles, plus enough history to locate the most recent session open (at most 24h, since a session opens at most once per UTC day per venue). If MarketView cannot serve the full lookback from `verified` data → `NoTrade(reason=INSUFFICIENT_DATA)` (P-08).

## 5. Deterministic Definitions

Mirroring convention: rules are written for **LONG** (drive up from the session open). SHORT is the exact mirror (swap high↔low, >↔<, above↔below). Both directions share one implementation and one parameter set [PROPOSED].

### 5.1 Session selection — the B-08 research proposal

OW-01 **Candidate session**: at any `evaluation_time`, exactly two session-open instants are considered — the most recent `london_session_window_utc(evaluation_time)` start and the most recent `new_york_session_window_utc(evaluation_time)` start (both already-approved, DST-aware, mechanical computations, `docs/07` §4/§5). The **active session** is whichever of the two opened most recently at or before `evaluation_time` (i.e., `max(london_open, ny_open)` among instants `<= evaluation_time`). **This is the proposal that answers `docs/07` §11's "London open, New York open, or both" question: both, independently, with whichever most recently opened taken as the current candidate at any evaluation instant** — not a claim that both are equally likely to show drift (that is exactly the open empirical question DOC-15 validation exists to answer; §13 requires the validation report to break results out by session, precisely so "London-only," "New York-only," or "both" can be distinguished as a finding, not assumed as a premise).

OW-02 **Opening window**: the first `opening_window_candles` closed 5-minute candles whose `open_time >= active_session_open`. The window is **ineligible** (not yet fully formed) until all `opening_window_candles` have closed — before that, this strategy has nothing to evaluate for the active session (`NoTrade(reason=OPENING_WINDOW_NOT_FORMED)`), and does **not** fall back to the previous session's now-stale window (a session's own drift opportunity, per the hypothesis, is a property of *that* session's open, not a persistent state).

### 5.2 Opening range

OR-01 **Opening range**: `OR.high` = the maximum `high`, `OR.low` = the minimum `low`, across the opening window's candles (§5.1 OW-02). `OR.established_candle_id` = the `candle_id` of the opening window's *last* candle (the instant the range becomes final).

### 5.3 Drive direction and minimum size

OR-02 **Drive size**: `drive = close[last candle of opening window] − open[first candle of opening window]` (long: positive; short: negative — computed once, its sign determines which direction, if any, is even eligible for this session).

OR-03 **Minimum drive threshold**: `|drive| >= min_drive_atr × atr(atr_period)`, else `NoTrade(reason=DRIVE_TOO_SHALLOW)` — the initial push is indistinguishable from ordinary noise around the open under this spec's own numeric boundary (mirrors DOC-24 SW-02's role for its sweep excursion, applied here to the opening push itself). If `drive > 0` and the threshold holds, only the **long** direction is eligible for this session/cycle; if `drive < 0` and the threshold holds, only **short** is eligible; if the threshold does not hold, neither direction is eligible this session (`NoTrade(reason=DRIVE_TOO_SHALLOW)`) — unlike Failed Breakout, both directions are never simultaneously eligible from one opening window, because a single opening range has exactly one net directional push, not two independent level-based cycles.

### 5.4 Trigger (continuation confirmation)

TR-01 **Confirmation trigger**: the first closed candle, within `trigger_window` candles after the opening window's last candle, whose `close > OR.high` (long) or `close < OR.low` (short) — the drive continuing beyond the range it first established, the same "structural close beyond a specific reference extreme" pattern DOC-14 §7 C-04 and DOC-24 §5.5 TR-01 both use, reused deliberately rather than inventing a new momentum concept a third time.

### 5.5 Duplicate prevention

DUP-01 **One candidate per `(session_kind, session_date, direction)` cycle**: `session_kind` ∈ `{"london", "new_york"}`, `session_date` = the UTC calendar date of the active session's own open instant. Once a cycle reaches TR-01, `DRIVE_TOO_SHALLOW`, `TRIGGER_EXPIRED`, or an I-01 invalidation, that exact tuple may not requalify — a session opens at most once per day per venue, so (unlike Failed Breakout's re-establishable price levels) there is no mechanism by which the same cycle could ever legitimately re-arm; DUP-01 exists purely to prevent re-emission across repeated evaluations of the *same already-resolved* cycle, not to bound repeated attempts the way DOC-24's ATT-01 does. The pipeline's existing duplicate/leg-suppression mechanism (Milestone 5, `pipeline.validation`) enforces this via a `session_cycle_key`, structurally analogous to Trend Pullback's `leg_key` and Failed Breakout's `sweep_key`.

## 6. Setup State Machine [PROPOSED]

```mermaid
stateDiagram-v2
    [*] --> AWAITING_SESSION_OPEN
    AWAITING_SESSION_OPEN --> WINDOW_FORMING: active session opens (OW-01)
    WINDOW_FORMING --> WINDOW_FORMING: fewer than opening_window_candles closed
    WINDOW_FORMING --> RANGE_ESTABLISHED: opening_window_candles closed (OW-02, OR-01)
    RANGE_ESTABLISHED --> DRIVE_QUALIFIED: OR-02/OR-03 threshold met
    RANGE_ESTABLISHED --> AWAITING_SESSION_OPEN: OR-03 threshold not met (DRIVE_TOO_SHALLOW)
    DRIVE_QUALIFIED --> TRIGGER_ARMED: within trigger_window
    TRIGGER_ARMED --> CANDIDATE_EMITTED: TR-01 trigger, C-01..C-07 all true
    TRIGGER_ARMED --> INVALIDATED: I-01 close beyond opposite side of OR
    TRIGGER_ARMED --> AWAITING_SESSION_OPEN: trigger_window elapses (TRIGGER_EXPIRED)
    INVALIDATED --> AWAITING_SESSION_OPEN
    CANDIDATE_EMITTED --> [*]: handed to pipeline
```

State is recomputed from MarketView at every 5m close (stateless re-derivation — no hidden memory, P-01). All transitions are recorded with rule-ID reasons (P-13).

## 7. Entry Conditions (long) — all must hold at one 5m close [PROPOSED]

| ID | Condition |
|---|---|
| C-01 | Regime = `bull_trend` (long) or `bear_trend` (short) (R-01) |
| C-02 | Opening window has fully formed for the active session (OW-02) |
| C-03 | Drive direction and minimum size qualify (OR-02, OR-03) and match the current regime's direction — a drive up in a `bear_trend` regime (or vice versa) is `NoTrade(reason=DRIVE_REGIME_MISMATCH)`, never silently reinterpreted as the opposite direction |
| C-04 | Trigger: current 5m close satisfies TR-01, within `trigger_window` of the opening window's close |
| C-05 | Volatility floor: `atr(atr_period) >= atr_floor` |
| C-06 | Data health: all manifest items `verified` (else `INSUFFICIENT_DATA`) |
| C-07 | Planned R:R ≥ `min_rr` computed per §9 (else `NoTrade(reason=RR_TOO_LOW)`), and no candidate already emitted for this `(session_kind, session_date, direction)` cycle (DUP-01) |

If all true → emit `SetupCandidate`; else `NoTrade` with the first failing rule ID as reason code. *No Trade is the expected majority outcome* (P-12). Blackout windows, spread, position limits, and account risk are **not** checked here — they belong to the pipeline gates and Risk Engine (§12).

## 8. Invalidation and Expiry [PROPOSED]

| ID | Condition | Result |
|---|---|---|
| I-01 | Any closed candle between the opening window's close and the trigger closes beyond the *opposite* side of `OR` (long: `close < OR.low`; short: `close > OR.high`) — the drive has structurally reversed before continuation confirmed | INVALIDATED (reason `INVALIDATED_OPENING_RANGE_REBREAK`) |
| I-02 | Regime record changes away from `bull_trend`/`bear_trend` (matching the cycle's own direction) | INVALIDATED (reason `INVALIDATED_REGIME_CHANGED`) |
| I-03 | `trigger_window` closed candles elapse after the opening window's close without C-01..C-07 all true | EXPIRED (reason `TRIGGER_EXPIRED`) |

Unlike Failed Breakout, there is no "superseding level" invalidation (I-03 in DOC-24): a session opens once per day per venue, so there is no competing, more-recently-established opening range that could ever supersede the active one mid-cycle.

## 9. Entry, Stop, Target [PROPOSED]

- E-01 Entry logic: **market entry** at the close of the TR-01 trigger candle, plus `entry_buffer_atr × atr(atr_period)` in the trade direction — identical pattern and identical open-decision status to DOC-24 §9 E-01 (an alternative limit-at-retest mechanism remains undecided, §15 OD-1).
- S-01 Initial stop: `OR.low − stop_buffer_atr × atr(atr_period)` (long) / `OR.high + stop_buffer_atr × atr(atr_period)` (short) — beyond the opening range's own opposite extreme, the level at which the drive-continuation thesis itself is falsified. The strategy never proposes a wider stop later; stop modification other than tightening-by-rule is prohibited system-wide (PD-12, enforced by Risk Engine).
- T-01 Target: single target at `entry + target_r × (entry − stop)` (long; mirrored `−` for short).
- C-07 check: `target_r >= min_rr` must hold by construction; if `stop − entry >= 0` (long, degenerate) or `entry − stop >= 0` (short, degenerate) → `NoTrade(reason=DEGENERATE_GEOMETRY)`.
- M-01 In-trade management: none in v0.1 — no trailing, no partials, no break-even moves. Any management feature is a new spec version (P-06).

All arithmetic uses the deterministic feature values captured in the fingerprint's source candle IDs; the candidate payload (§10) carries the exact numbers so the Risk Engine and audit can recompute them (T-REPLAY).

## 10. SetupCandidate Payload

`strategy_id`, `spec_version`, `direction`, entry logic type + `OR.high`/`OR.low`, stop, target, computed planned R:R, `session_kind`, opening window's first and last candle IDs, `OR.established_candle_id`, trigger candle ID, all parameter values used, rule-ID trace (which conditions passed), regime record ref. No free text — rationale codes only; narrative belongs to the AI plane (P-04).

## 11. Parameters and Allowed Ranges [PROPOSED]

Defaults are starting points for validation, not tuned values. Robustness testing (DOC-05 P5) must perturb across the allowed range; performance cliffs at range edges are a validation red flag per `docs/27` (B-11).

| Parameter | Default | Allowed range | Unit / note |
|---|---|---|---|
| `opening_window_candles` | 3 | 2–6 | 5m candles (15–30 min at default) |
| `min_drive_atr` | 0.15 | 0.05–0.40 | × ATR |
| `trigger_window` | 6 | 3–12 | 5m candles |
| `atr_period` | 14 | 7–28 | 5m candles |
| `atr_floor` | open | open | unit unresolved: absolute USD vs trailing percentile — see §15 OD-2, identical open item to DOC-14 OD-3 / DOC-24 OD-2 |
| `entry_buffer_atr` | 0.10 | 0.0–0.25 | × ATR |
| `stop_buffer_atr` | 0.15 | 0.05–0.40 | × ATR |
| `target_r` | 1.5 | 1.0–2.5 | R multiple; floor = `min_rr` |
| `min_rr` | 1.5 | fixed | PD-12 system floor — not tunable below |

Constraint rules (validated at config load): `target_r >= min_rr`. Any parameter change = new configuration version (P-06).

## 12. What This Strategy Does NOT Do (boundary restatement)

No position sizing, no exposure checks, no daily/weekly loss awareness, no blackout awareness, no spread checks, no publication — all pipeline/Risk Engine authority (P-05). No AI input of any kind reaches these rules (P-04). The strategy is a pure function: `(MarketView, regime, config) → SetupCandidate | NoTrade`.

## 13. Validation Requirements (pre-promotion)

Per DOC-05 Phase 5 and `docs/27` (B-11, thresholds pending): in-sample/OOS split, walk-forward, parameter perturbation across §11 ranges, seeded Monte Carlo on trade sequence, stress scenarios (data-gap injections, spread shocks per fill model, delayed-entry, missed-trade), regime-conditional breakdown. **Report must additionally state trade counts and outcome broken out by `session_kind` (London vs. New York) separately** — this is the concrete mechanism by which §5.1's "both, whichever is current" proposal gets tested rather than assumed: if one session shows a real, robust effect and the other does not, that is itself a valid, useful validation finding (and would justify a narrower `v0.2` spec restricting to the effective session), not a spec defect. Verdicts: `promote-to-shadow`, `revise`, or `insufficient evidence`. This spec makes no performance prediction.

## 14. Non-Goals (this spec, v0.1)

No multi-target ladders; no trailing logic; no volume/order-flow confluence (features not yet confirmed, B-01); no asymmetric long/short parameters; no 1m refinement; no news-blackout awareness (identical posture to DOC-14/DOC-24 — a future news-aware version is a new spec version, B-10 also still open); no Asian-session opening drive (DOC-16 §4 does not claim a comparable liquidity step-change for the Asian open, and DOC-07 §7 explicitly scopes the Asian window as "descriptive/contextual only... not used for any regime or blackout decision" — extending to Asia would need its own DOC-15 registration, not a silent inclusion here).

## 15. Open Decisions Within This Spec

| # | Question | Options |
|---|---|---|
| OD-1 | Entry mechanism (E-01) | market-at-trigger-close-plus-buffer (proposed) vs limit at a subsequent retest of the trigger candle's own extreme |
| OD-2 | `atr_floor` unit | absolute USD vs trailing-window percentile (deterministic) vs drop C-05 entirely — identical open item to DOC-14 OD-3 / DOC-24 OD-2 |
| OD-3 | Session scope (§5.1 OW-01) | both London and New York, whichever most recently opened (proposed) vs London-only vs New York-only vs both independently as separate concurrent cycles (this spec's proposal treats them as mutually exclusive by "most recent," never concurrent) |
| OD-4 | Target style (T-01) | fixed R (proposed) vs structural (opposite side of a higher-timeframe reference) vs min(structural, fixed) |
| OD-5 | Drive-regime alignment (C-03) | require drive direction to match current trend regime (proposed, this document) vs allow a counter-trend drive as an independent (weaker) signal — the proposed version is the more conservative reading of "OD [PROPOSED]" appearing only in `docs/17`'s Bull Trend/Bear Trend rows, never as a Balanced-Range-permitted entry |
| OD-6 | Opening-window length (§11) | 3 candles / 15 minutes (proposed) vs a session-relative fraction vs a volatility-adaptive window |

## 16. Approval Checklist (B-07 remains open until all signed)

- [ ] §3 regime compatibility (R-01), including resolution of OD-5
- [ ] §5 definitions (session selection incl. OD-3, opening window, opening range, drive direction/size, trigger)
- [ ] §7 entry conditions C-01…C-07
- [ ] §8 invalidation I-01…I-03
- [ ] §9 entry/stop/target E-01, S-01, T-01, M-01
- [ ] §11 parameter defaults and ranges
- [ ] §15 open decisions OD-1…OD-6 resolved
- [ ] Reviewer attests: two independent implementers reading §5–§9 would produce identical logic (DOC-05 P5 exit criterion)

## 17. Acceptance Criteria (implementation, once approved)

- [ ] AC-25-1: Implementation consumes only the §4 manifest via MarketView (T-IMPORT, T-LOOKAHEAD).
- [ ] AC-25-2: Every rule ID (R/OW/OR/TR/C/I/E/S/T/M/DUP) has at least one T-UNIT case, including boundary cases: `|drive| = min_drive_atr × atr`, trigger at exactly `OR.high`/`OR.low`, opening window exactly `opening_window_candles` long.
- [ ] AC-25-3: T-PROP invariants: never emits with planned R:R < `min_rr`; never emits outside `bull_trend`/`bear_trend`; never emits with a drive direction that disagrees with the regime's own direction; stateless re-derivation — evaluating any historical instant twice yields identical state (P-01).
- [ ] AC-25-4: Golden-file fixture set covering each state-machine path (§6), including EXPIRED and both INVALIDATED causes, for both London-anchored and New York-anchored sessions.
- [ ] AC-25-5: NoTrade reason codes exactly match first-failing-rule semantics (§7) on fixtures (T-INT).
- [ ] AC-25-6: Backtest determinism on a snapshot manifest — two runs byte-identical (T-REPLAY).
- [ ] AC-25-7: `docs/17` §3.2's own cross-check test (strategy-manifest regime mask == compatibility table) passes once both this document's §3 and `docs/17`/`docs/10`'s own OD row are actually signed off — not claimed satisfied by this document alone (§17 §13 lists this as one of `docs/17`'s own still-open decisions).

## 18. Failure Conditions

Missing/non-`verified` manifest data → `NoTrade(INSUFFICIENT_DATA)`, never a guess (P-08, P-11). Regime record absent or stale → `NoTrade(REGIME_UNAVAILABLE)`. Config failing §11 constraint rules → strategy refuses to load (registry rejects the config version). Live replay mismatch involving this strategy → auto-disable per P-01.

## 19. Traceability

| Section | Tests | Principles / blockers |
|---|---|---|
| §5–§8 rules | T-UNIT, T-PROP, golden files | P-01, P-02 |
| §9 geometry | T-UNIT, T-VETO (risk recompute) | P-05, PD-12 |
| §11 config | registry validation tests | P-06 |
| §13 validation | T-REPLAY, experiment records; session-split breakdown resolves B-08's research half | B-08, B-11, P-14 |
| Whole spec | T-PARITY (shadow window) | P-03 |

---
*End of DOC-25. Status remains PROPOSED until §16 is complete.*
