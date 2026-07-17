# /docs/01-vision-and-scope.md

# Project Aurum — Vision and Scope

| Field | Value |
|---|---|
| Document ID | DOC-01 |
| Status | APPROVED-DRAFT (pending blocker resolution in §7) |
| Version | 0.1.0 |
| Owners | Architecture lead |
| Change policy | Versioned; changes require an ADR reference; never edited silently |

Cross-references: engineering principles → DOC-02; architecture → DOC-03; data/reproducibility → DOC-04; roadmap → DOC-05.

---

## 1. Vision

Project Aurum is an auditable, deterministic trading-signal platform for XAU/USD in which every number is computed by versioned deterministic code and every word of interpretation is produced by clearly-labelled AI agents that cannot influence calculations. Each published signal — and each deliberate *No Trade* — is reproducible from recorded inputs via a reproducibility fingerprint (DOC-04 §9). Strategies are independent, versioned modules that earn the right to publish through a fixed validation pipeline and can lose it through monitored demotion. The platform measures decision quality separately from outcome quality and makes no promise of profit, ever.

## 2. Goals

Goal IDs are stable and referenced by tests and documents.

| ID | Goal | Verified by |
|---|---|---|
| G-01 | All prices, indicators, sizing, risk checks and statistics computed by deterministic, versioned code | T-UNIT, T-PROP (DOC-02 §4) |
| G-02 | One strategy/risk code path shared by backtest, shadow and live | T-PARITY |
| G-03 | Every decision replayable bit-for-bit from its fingerprint | T-REPLAY |
| G-04 | No look-ahead: no decision may consume data unavailable at evaluation time | T-LOOKAHEAD |
| G-05 | Structurally un-overridable Risk Engine veto before publication | T-VETO |
| G-06 | AI agents restricted to interpretation; enforced by schema, not convention | T-SCHEMA, T-IMPORT |
| G-07 | Full audit trail; corrections never overwrite history | T-LINEAGE |
| G-08 | *No Trade* is a recorded, first-class, expected-frequent output | T-INT |
| G-09 | Decision quality classified independently of outcome (2×2 model) | T-INT |
| G-10 | Fail-closed: any doubt about data or system health halts signal production | T-FAIL |

## 3. Scope of Version 1

### 3.1 Instrument and context

| Item | Value | Status |
|---|---|---|
| Primary instrument | XAU/USD spot | Decided (PD-01) |
| Contextual series (DXY, US 2y/10y yields, COMEX GC) | Architecture supports; disabled until a feed is confirmed | Blocked (B-01) |

### 3.2 Timeframes

Daily (broad context), 4h (major structure), 1h (directional context), 15m (regime), 5m (setup detection and entry logic — finest decision timeframe in v1). 1m is a reserved future precision layer. Tick/1-second data is used only for execution simulation, where available.

### 3.3 Time

Internal timestamps: UTC, always, at every layer (PD-02). Presentation timezone: Europe/London (PD-03). Conversion happens only at the UI/report boundary. DST handling requirements are specified in DOC-04 §5.

### 3.4 Strategies (planned, not specified)

Four independent strategy modules: Trend Pullback, Failed Breakout, Opening Drive Continuation, Range Mean Reversion. **No strategy rules exist yet.** Each requires an approved deterministic specification (see Documentation Completion Checklist, DOC-05 §8) before any implementation. Strategies are never blended into a single discretionary decision.

### 3.5 Users

Single operator. Authentication exists; the user model is unresolved (B-13).

### 3.6 Outputs

Published signals (direction, entry logic, stop, targets, size basis, versions, rationale codes), *No Trade* records with reason codes, performance and health analytics, and audit/replay artifacts. V1 publishes signals only — it never places orders (NG-01).

## 4. Provisional Decisions (PD register)

Provisional decisions are working defaults. They may be revised before Phase 2 (DOC-05) without an ADR; after that, changes require an ADR.

| ID | Decision | Confidence |
|---|---|---|
| PD-01 | Primary instrument XAU/USD | Confirmed |
| PD-02 | Internal timestamps UTC | Confirmed |
| PD-03 | Presentation timezone Europe/London | Confirmed |
| PD-04 | Preferred historical depth: 2018-01-01 onward | Provisional |
| PD-05 | Minimum acceptable historical depth: 2020-01-01 onward | Provisional |
| PD-06 | Preferred source resolution: tick or 1-second | Provisional |
| PD-07 | Minimum research resolution: 1-minute | Provisional |
| PD-08 | "London Strategic Edge" concept | **Provisional only — not confirmed; nothing may depend on it** |
| PD-09 | Vendor adapter must be replaceable behind a stable interface | Confirmed |
| PD-10 | TimescaleDB for v1 time-series storage | Confirmed |
| PD-11 | Temporal deferred until Phase 7 of DOC-05 (re-evaluation gate) | Confirmed |
| PD-12 | Default per-trade risk 0.25%; max 0.50% post-validation; 0.75% daily and 2% weekly loss limits; ≤2 full-risk losses/day; one open position; ≥1.5R planned | Provisional defaults (final rules in risk-rules doc, blocked by B-05) |
| PD-13 | Four strategy modules as listed in §3.4 | Confirmed as *module list*, not as rules |

## 5. Explicit Non-Goals (Version 1)

| ID | Non-goal |
|---|---|
| NG-01 | No order execution or broker order routing (execution exists only inside the backtest simulator) |
| NG-02 | No instruments beyond XAU/USD; contextual series are inputs at most |
| NG-03 | No ML-generated strategies; regime engine v1 is rule-based unless an ADR decides otherwise (B-06) |
| NG-04 | No multi-user tenancy, billing, or public signal distribution |
| NG-05 | No 1m/tick strategy logic |
| NG-06 | No autonomous modification of live strategies — humans approve every promotion/rollback |
| NG-07 | No profitability targets, projections, or guarantees anywhere in code, UI, or docs |
| NG-08 | No mobile app; one alert delivery channel (channel itself unresolved, B-12) |
| NG-09 | No high-availability clustering; fail-closed halt is the v1 failure posture |

## 6. System-Level Failure Posture

Aurum prefers a missed signal over a wrong signal. Any of the following conditions halts signal production (states and semantics in DOC-03 §10, data conditions in DOC-04 §11): data integrity not `verified`; feed staleness beyond threshold; spread beyond threshold; risk-state store unavailable; audit log unwritable; version registry unreachable. Halts are alerting events, are recorded, and require deterministic (not AI) conditions to clear. Verified by T-FAIL.

## 7. Unresolved Blockers (B register — single source of truth)

Every other document references these IDs rather than restating them.

| ID | Blocker | Blocks |
|---|---|---|
| B-01 | Confirmed data vendor (live + historical XAU/USD; licensing) | Phase 2 (DOC-05); PD-04–PD-07 confirmation |
| B-02 | Confirmed history depth actually purchasable | MVRS research period |
| B-03 | Spread / bid-ask availability (historical and live) | Backtest fill model; spread monitor thresholds |
| B-04 | Broker contract specifications (lot conventions, margin, quote basis) | Sizing arithmetic spec |
| B-05 | Account and sizing model (nominal account vs read-only broker link vs prop profile; currency) | Risk Engine specification |
| B-06 | RP-xx threshold values and validation campaign for the ten-regime, two-tier taxonomy (structure adopted by ADR-0002; see DOC-17 §3, `docs/10` not yet written) | Regime Engine implementation |
| B-07 | All four deterministic strategy specifications | Any strategy implementation |
| B-08 | Opening Drive session definition (London open, New York open, or both) | Opening Drive spec |
| B-09 | Backtest fill model (spread source, slippage, stop/limit fill rules) | Backtester acceptance |
| B-10 | News blackout rules (event classes, tiering, minutes before/after) | Blackout predicate; Risk Engine rule set |
| B-11 | Strategy promotion thresholds (min trades, OOS tolerance, walk-forward/robustness gates, holdout policy) | Validation pipeline gates |
| B-12 | Live alert delivery channel | Signal Publisher channel adapter |
| B-13 | Authentication and user model | API/UI auth layer |
| B-14 | Broker integration choice (future execution phase) | Phase 9 of DOC-05 only |
| B-15 | Portfolio-level risk parameter thresholds unset (VaR/ES confidence level, lookback window, concentration-index ceiling, correlation-adjusted budget formula) **and** PD-12/RSK-06's single-simultaneous-position scope not yet revisited (added by ADR-0025/`docs/41`, 2026-07-24) | Full activation of Portfolio Intelligence Engine responsibilities PIE-01/03/07/11 (`docs/41` §3.2); Milestone 24 ships PIE-02/04/06/08/09/10 only |

## 8. Acceptance Criteria for This Document

- [ ] AC-01-1: Every goal in §2 maps to at least one test type defined in DOC-02 §4.
- [ ] AC-01-2: Every blocker in §7 is referenced by the roadmap phase it blocks (DOC-05).
- [ ] AC-01-3: No statement in this document promises, projects, or implies profitability.
- [ ] AC-01-4: All provisional decisions are labelled PD-xx and carry a confidence status.
- [ ] AC-01-5: Non-goals NG-01–NG-09 are reflected as absent features in the v1 architecture (DOC-03) — reviewer confirms no v1 component exists to serve a non-goal.
- [ ] AC-01-6: Document is versioned and registered in the docs index before any Phase 1 work starts.

## 9. Traceability

| Artifact | Traces to |
|---|---|
| Goals G-01…G-10 | Test taxonomy DOC-02 §4; CI gates DOC-05 Phase 1 |
| PD register | Vendor decision record (future doc); ADR log |
| B register | Roadmap phase gates DOC-05 §2; Documentation Completion Checklist DOC-05 §8 |
| NG register | Architecture review checklist DOC-03 §12 |

## 10. Mission Addendum (ADR-0025, `docs/41`, 2026-07-24) — recorded, not a rewrite

§1's original vision text is unchanged and remains binding for Version 1. This addendum records a **wider** mission the platform now builds toward, per this document's own change policy (§ header table: "changes require an ADR reference; never edited silently"):

> Aurum's final mission is to continuously discover, validate, deploy, monitor, retire, and replace statistical edges faster than they decay.

The Version-1 trading-signal platform described in §1–§8 is the substrate this wider mission is built on, not a competing plan. Four new subsystems specified in `docs/41` — Portfolio Intelligence Engine, Knowledge Graph, Meta-Research Engine, Research AI Governor — extend the architecture; none relaxes any goal (G-01…G-10), provisional decision (PD-01…PD-13), or non-goal (NG-01…NG-09) above.

**Genuinely unresolved tension, flagged rather than silently overridden:** PD-12's "one open position" default and its derived parameter RSK-06 (`max_simultaneous_positions = 1`, `docs/09`) are in direct tension with the Portfolio Intelligence Engine's inherently multi-strategy premise — correlation modelling, concentration risk, and aggregate VaR/Expected Shortfall all presume more than one simultaneous position can exist. `docs/09`'s own text already states portfolio-level ceilings today are *mathematically derived from* the single-position assumption ("no portfolio-level ceiling can mathematically exceed the per-trade ceiling... with only one position ever allowed open"); that derivation stops holding the day RSK-06 changes. This addendum does not resolve the tension. The Portfolio Intelligence Engine's foundation (Milestone 24) is built with this scope constraint left explicit, and its correlation/concentration/VaR/veto responsibilities are left structurally inert until a future decision revisits PD-12/RSK-06 — tracked as **B-15** (§7).

---
*End of DOC-01.*
