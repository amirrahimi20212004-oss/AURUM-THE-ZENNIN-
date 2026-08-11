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
| Sign-off status | **PENDING OWNER POLICY on mechanism requirements.** §1.1 cannot be signed until the owner rules on a prior question this spec cannot settle for itself: DOC-16 §0 forbids a strategy *relying* on a `[H]`-tier claim, and GM-11 — the only claim DOC-16 routes to this spec — is `[H]`. So it may be structurally impossible to satisfy `docs/13` §4.2 before GM-11's own DOC-15 validation obligation is discharged. The Milestone 72 decision memo enumerated six candidate mechanisms and five candidate counterparties; **none passed all four applicable filters**, and no candidate was selected. This is a policy question about what evidence standard sign-off requires, not a drafting gap. |
| Template conformance | **Structurally conforming to `docs/13` (Milestone 72); not substantively complete.** §§1–18 keep their original numbers, §§19–21 are new, Traceability moved §19 → §22. Four `docs/13` requirements are recorded as **UNKNOWN** rather than inferred — §1.1 mechanism, §1.2 counterparty, §20's RSK-08/09 conformance, §21's degradation signal. Conformance is not approval (`docs/13` §2): §16 remains unsigned and B-07 remains open. |
| Milestone 72 scope | Retrofit only. **No rule, threshold, parameter, indicator, or behaviour changed.** Regime labels in §3 are corrected to `docs/10` §5's taxonomy, which the implementation (`strategies/trend_pullback/strategy.py`) has always mapped internally — a spelling correction, not a rule change. |

Conventions: principles P-xx (DOC-02), blockers B-xx (DOC-01 §7), tests T-xx (DOC-02 §4), MarketView contract (DOC-03 §6). All conditions evaluate on **closed candles only** via MarketView; all rule IDs are stable for tests and audit reason codes.

---

## 1. Purpose and Hypothesis

Hypothesis (to be tested, not assumed — DOC-16 **GM-11**, tier **[H]**): *"HTF trend persistence exploitable at 1h/4h"* — specifically, during established directional regimes in XAU/USD, price movements that retrace a bounded fraction of a qualified impulse leg and then resume in the regime direction offer entries whose risk can be structurally defined at the pullback extreme. This spec expresses that idea as deterministic rules so the hypothesis can be validated or rejected by the DOC-05 Phase 5 battery.

Following DOC-25's citation pattern, the empirically-supported substrate is separated from the hypothesised tradeable consequence: DOC-16 §7 records that gold exhibits long directional phases at secular scale, tier **[E]**; that any of this is *exploitable at 1h/4h after costs* is **[H]** and is exactly what validation must decide.

**Citation added by the Milestone 72 GM-ID compliance fix.** DOC-16 §11's normative rule — *"a strategy spec or engine doc citing this document must cite GM-IDs, and any [E]/[C]/[H] citation creates a validation obligation in DOC-15 before the dependent rule may be approved"* — was previously unmet here: this spec cited no GM-ID at all, despite GM-11 being routed to DOC-14 by name in DOC-16's own claim register. Two consequences follow, neither of which changes any rule:

- A **DOC-15 validation obligation** is now formally on the record for GM-11 (§13, §22).
- DOC-16 §0 states a `[H]` claim **may not be relied on** by a strategy. Citing GM-11 therefore records this spec's provenance; it does **not** authorise reliance on it, and it does **not** discharge §1.1 — GM-11 is a persistence claim, not a participant-level causal mechanism (§1.1).

### 1.1 Mechanism Reasoning — **UNKNOWN / NOT STATED**

`docs/13` §4.2 requires a causal claim about market participants or structure, explicitly distinguished from a restatement of the pattern.

**No mechanism linking market participants to this strategy's structure is stated in any source, and none is inferred here.** The audit that produced this retrofit (Milestone 72) established:

- §1's hypothesis above describes *what price does* (retrace a bounded fraction, then resume) and *what that affords the trader* (a structurally definable risk point). Neither is a statement about who acts, or why. Under `docs/13` §4.2's own test, this is a pattern restatement.
- The one real pre-registered hypothesis for this strategy records `mechanism_reasoning = "See docs/14 §1 / docs/24 §1."` — a pointer back to this document. `research.hypotheses.register_hypothesis` hard-rejects an *empty* mechanism, so the non-empty check passed on a **circular reference**, not on a stated mechanism.

**Raw material exists but has not been made into a mechanism.** `docs/16` §8 records the family-level premise this strategy descends from — *"Trend persistence at higher timeframes… whether 1h/4h persistence is exploitable after costs is [H] → Trend Pullback family (DOC-14 tests one expression of it)"* (claim **GM-11**). `docs/16` §8's own preamble calls these "*raw hypotheses… recorded here as untested mechanisms, not endorsements*," and §0's tier table is explicit that a `[H]` claim may **not** be relied on by a strategy.

Two gaps therefore remain between GM-11 and a conforming §1.1: GM-11 is still a *persistence* claim rather than a participant-level causal one, and no source connects it to this spec's specific pullback-and-resume structure. Constructing that connection is a design act, not a derivation — so it is left undone here rather than assembled from adjacent material.

Consequence: `docs/13` conformance item **C-2 is NOT met**, and cannot be met by a retrofit — supplying a mechanism is a strategy-design act reserved to the owner, and inventing one to satisfy a checklist is precisely the fabrication P-11/P-14 forbid. This section must be filled before §16 can be signed (new checklist item, §16).

Until then, per `docs/13` §4.3's own standard: a spec whose mechanism is unstated is **describing a pattern, not an edge**, and validation must be read in that light.

### 1.2 Counterparty Reasoning — **UNKNOWN / NOT STATED**

`docs/13` §4.3 requires the structural counterparty to be named with the reason they accept the other side, *or* an explicit "not applicable, because …".

**No counterparty is named for this strategy in any source.** Nothing in this document, in `strategies/trend_pullback/`, or in the registered hypothesis identifies who takes the other side or why.

**A participant inventory does exist, and is the right starting point — but it is not an answer.** `docs/16` §2 ("Participants and Flow Structure") catalogues the XAU/USD participant classes with epistemic tiers: bullion banks/LPs `[F]`, central banks `[C]`, managed money/CTAs `[F]` (with *"trend-following flow can amplify directional moves"* `[E]`), ETF investors, price-sensitive physical demand `[C]`, and producers/hedgers/refiners `[C]` (*"largely irrelevant at intraday horizons"*).

That inventory says which participants exist. It does not say which of them is systematically on the losing side of *this* strategy's entries, nor why they would accept that. Selecting one and asserting the link would be exactly the fabrication `docs/13` §4.3 exists to prevent — the section demands a structural reason, and an inventory is not a reason.

Recorded as an open gap rather than an N/A: an N/A is a *reasoned* claim that no counterparty is identifiable, and no one has made that claim either. `docs/13` conformance item **C-3 is NOT met**. Blocked on the same owner decision as §1.1.

## 2. Dependencies and Interactions

| Dependency | Status | Effect on this spec |
|---|---|---|
| Regime definitions (`docs/10`, B-06) | **Written (Milestone 9); B-06 partially resolved** | §3's labels are now corrected to DOC-10 §5's real taxonomy. Every RP-xx threshold remains `[RESEARCH DEFAULT — UNVALIDATED]`, and DOC-10 §12 records that **no RP-xx threshold has ever been exercised against real data** — the Milestone 68 campaign resolved every evaluation to `uncertain` via `ema_close_1h` warm-up insufficiency before any condition was reached. Per `docs/13` §4.5, this spec therefore **may not claim its regime gating is empirically supported**. |
| Fill model (`docs/11`, B-09) | **Written (Milestone 4); B-09 partially resolved** | §9 defines entry *logic*; fill semantics are DOC-11's. Numeric spread/slippage magnitudes remain unset — see §19. |
| Bid/ask availability (B-03) | **Unresolved** | §11 spread-related parameter units and §19's cost magnitudes both depend on it. Milestone 65 confirmed empirically that the real vendor corpus carries no bid/ask at any layer (`docs/11` §11). |
| Broker/account model (B-04/B-05) | Unresolved | Sizing is not this strategy's concern (§12); no dependency on rules here. See §20 for what this strategy *requires* of the Risk Engine. |
| Sessions doc (`docs/07`) | **Written (Milestone 3)** | This strategy proposes **no session filter** in v0.1 (§14); any later session filter is a new spec version. Unchanged by DOC-07's existence. |
| Gold market knowledge base (`docs/16`) | **Written; GM-11 cited (Milestone 72)** | Supplies this spec's provenance claim **GM-11 `[H]`** (§1) and the participant inventory §1.2 draws on. DOC-16 §11 creates a DOC-15 validation obligation for every `[E]`/`[C]`/`[H]` citation *before the dependent rule may be approved*; DOC-16 §0 forbids a strategy *relying* on a `[H]` claim. Both bear directly on whether §1.1 can be signed at all — see the sign-off policy note in the header table. |
| Observability (`docs/19`) | **Written (Milestone 12)** | Supplies the metrics catalogue §21 references. B-12 remains open — no alert delivery channel exists, so §21's monitoring is defined but not deliverable. |
| Spec template (`docs/13`) | **Written (Milestone 71); retrofitted (Milestone 72)** | DOC-13 was extracted from this document's structure, as this row originally anticipated. The retrofit added §1.1, §1.2, §19, §20, §21, extended §13, and renumbered Traceability §19 → §22. **Structurally conforming; substantively incomplete** — four requirements are recorded as UNKNOWN rather than inferred (see the header table and §16). |

## 3. Compatible Regimes [PROPOSED]

**Taxonomy correction (Milestone 72, no behaviour change).** This section previously used the labels `bullish_trend`/`bearish_trend`, which predate ADR-0002's adopted taxonomy and are not names DOC-10 defines. The canonical names are `bull_trend`/`bear_trend`. The implementation has always carried this mapping explicitly (`strategies/trend_pullback/strategy.py`, `_REGIME_TO_DIRECTION`: *"DOC-14 §3 uses the legacy labels… this is that mapping — DOC-14's rule (R-01) is unchanged, only the taxonomy's own spelling of it"*), so correcting the spelling here changes **nothing** about which records the strategy accepts. The table is also completed: it previously omitted three real regimes and named a fourth (`Volatility expansion`) that does not exist as a single label.

Regime records are classified on the **primary timeframe** — `5m` in the live pipeline (DOC-10 §3, classification-input timeframe: *"primary (whatever `FeatureEngine` was constructed with — `5m` in the live pipeline)"*). This section previously said `15m`; that was never implemented — the strategy consumes whatever `context.regime_record` carries and performs no timeframe selection of its own.

| Regime (DOC-10 §5 taxonomy, primary tf) | Tier | Long setups | Short setups |
|---|---|---|---|
| `bull_trend` | A | Permitted | Never |
| `bear_trend` | A | Never | Permitted |
| `bull_expansion` | A | Never | Never |
| `bear_expansion` | A | Never | Never |
| `compression` | A | Never | Never |
| `balanced_range` | A | Never | Never |
| `transition` | A | Never | Never |
| `uncertain` | A (fallback) | Never | Never |
| `accumulation`, `distribution` | B | Never | Never |

This is a verbatim transcription of the strategy's own registry declaration (`pipeline.strategy_bootstrap`: `supported_regimes=["bull_trend", "bear_trend"]`, `prohibited_regimes=["uncertain", "balanced_range", "compression", "transition", "bull_expansion", "bear_expansion", "accumulation", "distribution"]`), not a new decision. Tier B is structurally unreachable by the current engine (DOC-10 §5) and is listed for completeness.

R-01: If the current regime record is not `bull_trend` or `bear_trend`, the strategy returns `NoTrade(reason=REGIME_INCOMPATIBLE)` without further evaluation. The pipeline additionally enforces this via the strategy manifest (defence in depth, DOC-03 §5.3).

**Empirical status (`docs/13` §4.5).** This spec's regime gating is **not empirically supported**. DOC-10 §12 records that the only campaign ever run against real data never reached a single RP-xx condition, and DOC-10 §12.4.1 records a second, independent reason: a ~14-day window is plausibly one regime, so it carries no evidence about the others. Trend Pullback correctly produced zero `SetupCandidate`s across that entire run — a structural consequence of `uncertain` never being in its accepted set, not a result about the strategy.

## 4. Required Data and Features (strategy manifest)

MarketView must serve, all `verified`, all versioned:

| Item | Timeframe | Used by |
|---|---|---|
| Candles | 5m (primary), 1h | leg/pullback/trigger logic; alignment filter |
| `ema(close, ema_period)` | 1h | C-02 alignment |
| `atr(atr_period)` | 5m | leg qualification, buffers, volatility floor |
| Swing points `swing(k)` (feature-engine primitive, §5.1) | 5m | leg identification |
| Current regime record | primary (5m) — corrected from `15m`, §3 | R-01 |

Lookback requirement: `max(leg_lookback, ema_period × 12, atr_period) + swing confirmation lag` closed 5m candles. If MarketView cannot serve the full lookback from `verified` data → `NoTrade(reason=INSUFFICIENT_DATA)` (P-08).

**Minimum history before a first valid evaluation (`docs/13` §4.6).** The binding term is `ema_close_1h`'s own burn-in: `ema_period (50) × 12 = 600` **1h** candles — roughly 25 days of continuous real history — which must exist *before* the evaluated window begins, not within it. This is not a theoretical concern: DOC-10 §12.3 records that the Milestone 65 corpus held only ~229–244 1h candles per instrument, so every evaluation in the only real campaign ever run returned `uncertain` via `INSUFFICIENT_DATA:ema_close_1h:WARMUP`, and no regime condition was ever reached. Any validation of this spec that does not first clear this floor is measuring the warm-up, not the strategy.

Clearing it is a floor, not a sufficient condition — DOC-10 §12.4.1 additionally requires that the evidence window actually *contain* the regimes being relied upon (see §13).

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
| C-04 | Trigger: current 5m close > high of the deepest pullback candle AND > previous 5m candle's high. **`reference_level`** — the anchor E-01 builds entry from — is `max(H_pb, H_prev)` for a long and `min(L_pb, L_prev)` for a short, and is deliberately **not** the trigger candle's own high or low: that bar's extreme is whatever it happened to print and may be an unrepresentative wick, whereas `reference_level` is the level price was required to clear (OD-2, resolved). |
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

- E-01 Entry logic: **stop-entry order** at `reference_level + entry_buffer_atr × atr(atr_period)` for a long and `reference_level − entry_buffer_atr × atr(atr_period)` for a short, where `reference_level` is defined in C-04 (§7) — the structural level the trigger close was required to clear, **not** the trigger candle's own high. Order validity: `trigger_expiry` closed 5m candles. (Fill semantics per DOC-11/B-09.) Both alternatives were fully specified, measured against the verified XAU/USD population, and rejected **on that measured evidence** — see `docs/evidence/od1-od2-decision-memo.md`. **Any change to E-01 voids the §20 measurement** (entry enters both the numerator and denominator of `distance_fraction`) and requires re-running `scripts/rsk08_conformance_report.py` with a re-baselined `EXPECTED_FRACTION_DIGEST` and a recorded reason.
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
| `atr_floor` | `0` (placeholder) | `0`–`0` | unit unresolved (OD-3) — see note below |
| `entry_buffer_atr` | 0.10 | 0.0–0.25 | × ATR |
| `stop_buffer_atr` | 0.25 | 0.10–0.50 | × ATR |
| `target_r` | 2.0 | 1.5–3.0 | R multiple; floor = `min_rr` |
| `min_rr` | 1.5 | fixed | PD-12 system floor — not tunable below |
| `trigger_expiry` | 6 | 3–12 | 5m candles |

Constraint rules (validated at config load): `r_min < r_max < inval_ratio ≤ 1.0`; `target_r ≥ min_rr`. Any parameter change = new configuration version (P-06).

**`atr_floor` — recorded, not resolved (Milestone 72).** This row previously read "open / open", which understated what actually exists. The research implementation registers `atr_floor` with default `0` and allowed range `0`–`0`, described in source as *"the honest 'structurally present, never filtering' placeholder … not a researched threshold"* (`strategies/trend_pullback/parameters.py`). Recording it here is transcription of an existing value, **not** a resolution of OD-3 and **not** a new threshold: the unit question stays open in §15, the range stays pinned so no configuration can vary it, and no researched value is being asserted.

**Behavioural consequence, stated plainly:** with `atr_floor = 0`, §7's C-05 volatility floor **cannot reject anything** — it is inert. Every validation result produced to date was produced with C-05 effectively absent, and any future claim that C-05 contributes must be re-established once OD-3 is resolved.

## 12. What This Strategy Does NOT Do (boundary restatement)

No position sizing, no exposure checks, no daily/weekly loss awareness, no blackout awareness, no spread checks, no publication — all pipeline/Risk Engine authority (P-05). No AI input of any kind reaches these rules (P-04). The strategy is a pure function: `(MarketView, regime, config) → SetupCandidate | NoTrade`.

## 13. Validation Requirements (pre-promotion)

Per DOC-05 Phase 5 and `docs/27` (B-11, thresholds pending; renumbered from displaced `docs/18` per ADR-0001): in-sample/OOS split, walk-forward, parameter perturbation across §11 ranges, seeded Monte Carlo on trade sequence, stress scenarios (data-gap injections, spread shocks per fill model), regime-conditional breakdown. Report must state trade counts per regime and per year; verdicts: `promote-to-shadow`, `revise`, or `insufficient evidence`. This spec makes no performance prediction.

Two further requirements are added by `docs/13` §4.12 (Milestone 72 — additions to what must be *reported*, not changes to any rule or gate):

- **Multiplicity.** The trial budget consumed must be reported per `docs/27` §5's adjustment. `research.experiments.next_trial_number` derives the count from the append-only ledger itself and cannot be supplied by a caller, so every perturbation run listed above inflates `N` for this family whether or not it is reported — the spec's own §11 robustness sweep is not exempt.
- **Regime coverage.** Which DOC-10 §5 regimes the evidence window actually contained must be stated. Per DOC-10 §12.4.1, absence of a regime is **not** evidence about that regime, and any claim covering a regime the data never produced must be recorded as `insufficient evidence`. This strategy is gated to `bull_trend`/`bear_trend` only, so a window containing neither yields no information about it at all — which is exactly what the Milestone 68 campaign produced (§3, §4).

**Prerequisite.** No result from a window failing §4's 600-candle `ema_close_1h` floor may be cited as evidence for or against this spec.

**Cost realism.** Per §19, no run may be advanced toward a verdict on frictionless assumptions; `research.validation` enforces this independently by refusing to advance a `frictionless_diagnostic_only` run past `feasibility`.

## 14. Non-Goals (this spec, v0.1)

No session filter (any London/NY-open bias — including the provisional "London Strategic Edge", PD-08 — must arrive as evidence through validation, not assumption); no multi-target ladders; no trailing logic; no volume/DXY/yield confluence (features not yet confirmed, B-01); no short-only or long-only asymmetric parameters; no 1m refinement (NG-05).

## 15. Open Decisions Within This Spec

| # | Question | Options |
|---|---|---|
| OD-1 | Entry mechanism (E-01) | **RESOLVED 2026-08-11 — stop-entry at buffer.** Both alternatives were fully specified and therefore testable, and both were measured against the real 583-candidate verified population and rejected **on that evidence**: market-on-next-open widens median stop distance +10.2% and makes unmeasured execution cost load-bearing while B-03 is open; limit-at-retest cuts RSK-08 headroom from 18.5% to 5.8% and its measured population assumes fills a resting limit may never receive. Candidate count (583) and long/short split (363/220) were invariant under all three, and all three produced 0 RSK-08 and 0 RSK-09 violations. See `docs/evidence/od1-od2-decision-memo.md`. **This is an owner decision recorded under §15, not a §16 sign-off**: DOC-14 remains **PROPOSED — UNAPPROVED** at spec version `0.1.0-PROPOSED`, no §16 item has been signed through this action, and B-07 remains **OPEN**. |
| OD-2 | Trigger definition (C-04) | **RESOLVED 2026-08-11 — structural close-above, anchored to `reference_level`** (defined in C-04). The spec-literal reading anchoring entry to the trigger candle's own high was fully specified, measured (median stop distance +24.8%, min +28.0%) and rejected **on that evidence**. EMA-reclaim and momentum-threshold are **deferred pending specification — not rejected**: neither names an indicator or a threshold value, so neither can be measured without first inventing the parameter under test, which DOC-16 §0 forbids. **No evidence exists for or against either, and this resolution asserts none.** Adopting either later requires writing that specification first, then a new spec version carrying its own parameters and its own §20 re-measurement. See `docs/evidence/od1-od2-decision-memo.md`. **This is an owner decision recorded under §15, not a §16 sign-off**: DOC-14 remains **PROPOSED — UNAPPROVED** at spec version `0.1.0-PROPOSED`, no §16 item has been signed through this action, and B-07 remains **OPEN**. |
| OD-3 | `atr_floor` unit | absolute USD vs trailing-window percentile (deterministic) vs drop C-05 entirely |
| OD-4 | Target style (T-01) | fixed R (proposed) vs structural (leg extension) vs min(structural, fixed) |
| OD-5 | Shared vs per-direction parameters | shared (proposed) vs separate long/short configs |
| OD-6 | One-attempt-per-leg (C-08) | keep (proposed) vs allow N re-arms |
| OD-7 | Candidate freshness window (**new, Milestone 72**) | Currently **unspecified by this document**, yet implemented: the research build uses a 5-minute (one 5m candle) validity before `pipeline.validation`'s staleness check rejects a candidate, disclosed in source as *"DOC-14 does not specify this … this research implementation's own default, not a DOC-14 rule"* (`strategies/trend_pullback/strategy.py`). Options: adopt one 5m candle as a spec rule vs derive it from `trigger_expiry` vs leave it a pipeline concern outside this spec. Recorded, not resolved — no behaviour changed. |

## 16. Approval Checklist (B-07 remains open until all signed)

- [ ] §3 regime compatibility (R-01)
- [ ] §5 definitions (swing/leg/depth incl. tie-breaks and confirmation lag)
- [ ] §7 entry conditions C-01…C-08
- [ ] §8 invalidation I-01…I-05
- [ ] §9 entry/stop/target E-01, S-01, T-01, M-01
- [ ] §11 parameter defaults and ranges
- [ ] §15 open decisions OD-1…OD-7 resolved
- [ ] Reviewer attests: two independent implementers reading §5–§9 would produce identical logic (DOC-05 P5 exit criterion)

Added by the DOC-13 retrofit (Milestone 72). Each corresponds to a requirement currently recorded as **UNKNOWN**; none may be signed by asserting a value that no evidence supports:

- [ ] §1.1 **mechanism reasoning supplied** — a causal claim about participants or structure, not a restatement of the pattern (DOC-13 C-2). Supplying this also requires correcting the registered hypothesis's circular `mechanism_reasoning` value.
- [ ] §1.2 **counterparty reasoning supplied**, or an explicit reasoned N/A (DOC-13 C-3)
- [ ] §19 cost assumptions reviewed — **blocked on B-03**; signing requires either real magnitudes or explicit acceptance that the hypothesis is untestable until then
- [ ] §20 stop-distance conformance against RSK-08/09 **measured**, not assumed (currently unknown)
- [ ] §21 degradation signal and lifecycle transition defined **before** any promotion to shadow
- [ ] OD-3 resolved, or explicit acceptance that C-05 remains inert and every result to date was produced without a volatility floor (§11)

## 17. Acceptance Criteria (implementation, once approved)

- [ ] AC-14-1: Implementation consumes only the §4 manifest via MarketView (T-IMPORT, T-LOOKAHEAD).
- [ ] AC-14-2: Every rule ID (R/L/C/I/E/S/T/M) has at least one T-UNIT case, including boundary cases: `d = r_min`, `d = r_max`, `d = inval_ratio`, tie-disqualification in swings, `close_time = evaluation_time`.
- [ ] AC-14-3: T-PROP invariants: never emits with planned R:R < `min_rr`; never emits outside permitted regimes; stateless re-derivation — evaluating any historical instant twice yields identical state (P-01).
- [ ] AC-14-4: Golden-file fixture set covering each state-machine path (§6), including EXPIRED and all INVALIDATED causes.
- [ ] AC-14-5: NoTrade reason codes exactly match first-failing-rule semantics (§7) on fixtures (T-INT).
- [ ] AC-14-6: Backtest determinism on a snapshot manifest — two runs byte-identical (T-REPLAY).

## 18. Failure Conditions

Missing/non-`verified` manifest data → `NoTrade(INSUFFICIENT_DATA)`, never a guess (P-08, P-11). Regime record absent or stale → `NoTrade(REGIME_UNAVAILABLE)`. Config failing §11 constraint rules → strategy refuses to load (registry rejects the config version). Live replay mismatch involving this strategy → auto-disable per P-01.

## 19. Cost Assumptions

*New section, `docs/13` §4.10 (Milestone 72). Asserts no magnitude.*

**Components consumed.** The three of DOC-11 §5 — spread (once per round trip, as a worse entry fill), slippage (worse fill at both entry and exit), commission (flat or proportional, one mode per run). This strategy introduces no cost component of its own and performs no cost check itself (§12: spread checks are pipeline authority).

**Magnitudes: UNKNOWN, and deliberately not supplied.** DOC-11 §5 gives all three components no built-in default because "any concrete number here would be an unverified market claim," and B-03 is open — Milestone 65 confirmed the real vendor corpus carries no bid/ask at any layer (DOC-11 §11). Per `docs/13` §4.10 this spec therefore states its *sensitivity* and defers magnitudes.

**Sensitivity.** Structural, and stated qualitatively because the quantitative form requires the unknown above:

- Cost is charged per round trip while this strategy's reward is expressed in R multiples (`target_r`, default `2.0`, floor `min_rr = 1.5`). Cost therefore consumes a fraction of R that scales **inversely with stop distance** — `S-01`'s stop is `stop_buffer_atr × atr` beyond the pullback extreme, so the tighter the ATR regime, the larger the proportional cost bite.
- `C-05`'s volatility floor is the mechanism that would ordinarily bound this, by refusing setups when ATR is too small. **It is inert today** (`atr_floor = 0`, §11). So the spec currently has *no* lower bound on stop distance from its own rules, and no bound on the proportional cost of a trade.

**Consequence, stated per `docs/13` §4.10.** Until B-03 resolves and OD-3 supplies a real `atr_floor`, **this spec's hypothesis is not testable against realistic costs.** That is the conforming answer, not a deficiency to be papered over with an assumed spread.

**Frictionless runs are not a substitute.** DOC-11 §5 permits an all-zero `CostModel`, but tags the run `frictionless_diagnostic_only=True`, and `research.validation` refuses to advance it past `feasibility` toward any verdict. Frictionless results may be cited here as diagnostics only, never as promotion evidence (§13).

## 20. Risk Constraints

*New section, `docs/13` §4.11 (Milestone 72). States what this strategy **requires of** the Risk Engine. It sizes nothing, vetoes nothing, and overrides nothing — DOC-09 holds sole risk authority (§12, P-05).*

**Reward:risk geometry.** `C-07` requires planned R:R ≥ `min_rr` before a candidate is emitted, and §11 pins `min_rr = 1.5` as fixed and not tunable below. This is the same value as **RSK-07** (`min_reward_risk_ratio = 1.5`, PD-12-sourced), so the strategy's own gate and the Risk Engine's gate coincide by construction rather than by coincidence. A candidate from this strategy should never be rejected for `REWARD_RISK_TOO_LOW`; if one ever is, that is a defect in one of the two implementations, not a tuning matter.

**Stop-distance conformance: UNKNOWN.** DOC-09 rejects candidates whose `stop_distance / entry_price` falls outside `[RSK-08 (0.05%), RSK-09 (5%)]`. This spec's stop is `L_pb − stop_buffer_atr × atr` (S-01) — an ATR-relative distance with **no documented bound in either direction**, so whether it lands inside that window is an empirical property of XAU/USD's ATR distribution, not something the rules guarantee.

**It has never been measured.** No real trade has been produced by this strategy (§3, §4 — the only real campaign emitted zero candidates), so there is no evidence about how often, if ever, `STOP_DISTANCE_TOO_SMALL` / `STOP_DISTANCE_TOO_LARGE` would fire. Determining this is a §13 validation obligation, and it is recorded here as unknown rather than assumed benign. Note that the inert `C-05` (§11) removes the one rule that would otherwise bound the small-stop tail.

**Vetoes expected routinely.** None are known. Per `docs/13` §4.11 a strategy that routinely trips a veto is misdesigned — that assessment cannot be made yet, for the same absence-of-evidence reason.

**Out of scope, unchanged.** Position sizing, exposure, daily/weekly loss limits, and the single-simultaneous-position constraint (RSK-06/FP-0009) are all Risk Engine authority and are not this strategy's concern (§12).

## 21. Monitoring Requirements

*New section, `docs/13` §4.13 (Milestone 72). Written before promotion, as required — nothing here is derived from an observed loss, because no live or shadow run has ever occurred.*

**Applicable existing metrics** (DOC-19 §3 catalogue — reused, nothing new proposed): provider uptime/latency and stream state; missing and late candles (both feed §4's data-health gate and `C-06`); per-stage pipeline failures; shadow approvals and vetoes; `shadow.health.compute_system_health`. Research-side: this strategy's own daily opportunity/approval/veto counts and veto-reason distribution.

**Strategy-specific signals to watch.** These follow from the rules above and require no new instrumentation:

- Sustained zero-candidate output while `bull_trend`/`bear_trend` records are being produced (distinguishes "no setups" from "silently broken", the failure the Milestone 68 campaign would otherwise have masked).
- Rising `INSUFFICIENT_DATA` / `REGIME_UNAVAILABLE` share (§18 conditions firing as a proportion of evaluations).
- Veto-reason drift, specifically the RSK-08/09 stop-distance codes flagged unknown in §20.
- Replay divergence (T-REPLAY / T-PARITY), which is already an auto-disable trigger under §18.

**Degradation signal and lifecycle transition: UNKNOWN.** `docs/13` §4.13 requires a stated, quantitative "this has stopped working" condition mapped to a lifecycle transition — `research.edge_lifecycle`'s `EdgeWeakeningDetected` (`monitoring` → `weakening`), with the evidence that would instead justify `retire_edge()`.

**No such threshold is defined, and none is invented here.** Defining one requires a validated performance baseline to degrade *from*, and no baseline exists (§3, §4, §20 — zero real trades, B-11 open). Adopting a number now would be a threshold invented without evidence, forbidden by this milestone's own scope and by P-11/P-14. The signal must be defined before promotion to shadow, and choosing it after observing a drawdown would be a rationalisation, not a threshold (`docs/13` §4.13). Recorded as a §16 approval item.

**Deliverability caveat.** B-12 is open — DOC-19's alert catalogue exists but no delivery channel does. Monitoring defined here is computable but not currently deliverable to an operator.

## 22. Traceability

*Renumbered from §19 (Milestone 72), so Traceability remains the final section once §§19–21 are inserted.*

| Section | Tests | Principles / blockers |
|---|---|---|
| §1 provenance | DOC-15 validation obligation, **open** | DOC-16 **GM-11** `[H]`, DOC-16 §11 citation rule |
| §1.1 mechanism, §1.2 counterparty | — (not testable; owner policy required) | P-11, P-14, B-07; DOC-16 §0 (`[H]` may not be relied on) — see the sign-off policy note in the header table |
| §3 regimes | T-UNIT, regime integration tests | B-06, DOC-10 §12 |
| §4 manifest/warm-up | T-IMPORT, T-LOOKAHEAD | P-02, P-08, B-01 |
| §5–§8 rules | T-UNIT, T-PROP, golden files | P-01, P-02 |
| §9 geometry | T-UNIT, T-VETO (risk recompute) | P-05, PD-12 |
| §11 config | registry validation tests | P-06 |
| §13 validation | T-REPLAY, experiment records | B-11, P-14, DOC-27 §5 |
| §19 cost | — (blocked: no magnitudes) | **B-03**, B-09, DOC-11 §5 |
| §20 risk | T-VETO | RSK-07/08/09, B-04/B-05, B-11 |
| §21 monitoring | — (blocked: no baseline, no channel) | B-11, **B-12**, DOC-19 §3 |
| Whole spec | T-PARITY (shadow window) | P-03 |

---
*End of DOC-14. Status remains PROPOSED until §16 is complete. Structurally conforming to DOC-13; four requirements remain UNKNOWN (§1.1, §1.2, §20 stop-distance, §21 degradation signal).*
