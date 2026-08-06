# /docs/07-sessions-and-time.md

# Project Aurum — Sessions and Time

| Field | Value |
|---|---|
| Document ID | DOC-07 |
| Status | APPROVED-DRAFT — **B-08 partially resolved** (mechanical session/time semantics fixed; Opening Drive strategy definition explicitly left open, see §11) |
| Version | 0.1.0 |
| Normative for | All session/calendar/DST mechanics referenced by `docs/03` §4 (Sessions category), `docs/04` §5, `docs/17` §4.1, `docs/18` §4 |

Conventions: P-xx (DOC-02), B-xx (DOC-01 §7), PD-xx (DOC-01 §4), GM-xx claims (DOC-16 §11).

---

## 0. Purpose and Boundary (read first)

This document defines **mechanical time facts only**: when sessions occur, how the trading week is bounded, how DST is handled, what a "gap" mechanically is. It contains **zero trading hypotheses**. Every session-behaviour claim in `docs/16` §4 (e.g., "London open produces frequent directional impulses") is explicitly tiered there as [E]/[H] and is **not repeated or relied upon here** — this document only needs to know *when* a session is, never *what it does to price*. Any document that wants to claim a session boundary is tradeable must go through DOC-15 registration, citing the relevant GM-xx claim, and must not cite this document as if it were that evidence.

Corollary: nothing in this document may be read as resolving B-08's strategy-design question ("is Opening Drive compatible with which session open"). §11 states that explicitly.

## 1. Canonical Timezone

- **Internal representation**: UTC, always, timezone-aware, never naive, at every layer (PD-02, confirmed in `docs/04` §5; unchanged here). Every rule below is defined precisely enough to compute in UTC; the named "sessions" (London, New York, Asia) are anchors expressed in their **local civil time** via the IANA tz database, then converted to UTC instants for storage and computation — never a hand-rolled fixed offset (`docs/04` §5 restated, not amended).
- **Presentation timezone**: Europe/London (PD-03), applied only at the UI/report boundary. Not used in any computation.
- **IANA zones used by this document**: `Europe/London` (UK, for London-session anchors and UK DST/BST transitions), `America/New_York` (US, for New York-session anchors, CME-aligned maintenance pause, and US DST/EDT transitions). No fixed-offset arithmetic is permitted anywhere sessions are computed — DST transition dates must be resolved from the tz database for the actual calendar year in question, per P-01/NFR-07 (deterministic, injectable clock; no hand-computed offset tables that silently go stale).

## 2. Trading-Week Boundaries

Per `docs/16` §1 [F]: *"Trading week: effectively Sunday ~23:00 London → Friday ~22:00 London (following CME/LP conventions; exact hours vendor-specific and DST-dependent)."* This document fixes Aurum's own internal convention, distinct from (and pending reconciliation with) whatever the confirmed vendor (`docs/06`) actually does:

- **Week open**: `22:00 UTC` on Sunday.
- **Week close**: `22:00 UTC` on Friday.
- **Rationale for a fixed-UTC, not local-time, weekly boundary**: the trading week's open/close is a liquidity-provider convention, not a civil-calendar event tied to one IANA zone's midnight; anchoring it to a fixed UTC instant is deterministic, DST-transition-proof (no ambiguity during the one weekend a year each region's DST shift lands on), and matches the industry-standard "5pm New York" framing at the point in the year New York is on standard time (`17:00 EST = 22:00 UTC`). During New York daylight time the *true* practitioner convention drifts to `21:00 UTC` at many venues — Aurum does **not** adopt that drift for the weekly boundary specifically (see the explicit non-goal below), because a boundary that itself moves with DST twice a year is exactly the kind of "hand-rolled offset table" P-01/`docs/04` §5 warns against; a single fixed UTC instant is simpler, deterministic by construction, and the discrepancy (at most one hour, only near each weekend the boundary would otherwise be ambiguous) is immaterial at 5m-and-coarser decision cadence (NG-05).
- **Explicit non-goal**: this document does **not** claim `22:00 UTC` matches any specific vendor's actual last-quote instant to the second. `docs/06` §5.8 already flags vendor-specific boundary conventions as unverified without credentials. Aurum's integrity service (`marketdata.integrity`) treats the region `[Friday 22:00 UTC, Sunday 22:00 UTC]` as *expected closure* (§8) for the purpose of gap classification; if live reconciliation against the confirmed vendor later shows a different true close/open instant, this section amends, and the amendment is a **data-fact correction**, not an architecture change.

## 3. Weekend Closure Treatment

- The interval `[Friday 22:00 UTC, Sunday 22:00 UTC]` is **expected closure**, not a data gap. `marketdata.integrity`'s missing-interval check (Milestone 2) currently reports every gap as undifferentiated `MISSING_INTERVAL` (its own module docstring states this explicitly, blocked pending this document). This document unblocks that: a future integrity-service change may classify a missing interval as `EXPECTED_CLOSURE` when it falls entirely within a weekly closure window (per this section) or a published holiday window (§8), and `UNEXPLAINED_GAP` otherwise. **This document defines the classification rule; it does not itself change `marketdata.integrity`'s code** — that is a follow-up implementation item against the now-unblocked rule, tracked in this milestone's completion report, not executed silently as a side effect of writing this document.
- Weekend gaps are structural and fat-tailed (GM-03, [F/E] per DOC-16) — restated here only as the *reason a closure window is expected*, not as a trading claim.

## 4. London Session

- **Definition (mechanical)**: `08:00`–`16:30` `Europe/London` local civil time, converted to UTC per the active DST rule for that calendar date. This window is derived from LBMA OTC dealing-day convention and standard institutional session definitions (`docs/16` §4, [E]) — restated here as a fixed, computable window, not re-derived as a new claim.
- **UTC instants**: `07:00`–`15:30` UTC during UK standard time (GMT, late Oct–late Mar); `07:00`–`15:30` UTC during UK daylight time (BST, late Mar–late Oct) is **incorrect to state as a fixed UTC window** — BST is UTC+1, so during BST the same `08:00`–`16:30` London-local window is `07:00`–`15:30` UTC only if computed from local time; a naive fixed-UTC constant would be wrong for half the year. **Normative rule**: always compute from `Europe/London` local time via the tz database for the candle's actual date; never store a fixed UTC constant for this session anywhere in code.

## 5. New York Session

- **Definition (mechanical)**: `08:00`–`17:00` `America/New_York` local civil time (standard COMEX/CME-hours-adjacent institutional convention referenced descriptively in `docs/16` §4), converted to UTC per the active US DST rule for that calendar date.
- Same normative rule as §4: compute from `America/New_York` local time via the tz database; never a fixed UTC constant.

## 6. London/New York Overlap

- **Definition (mechanical)**: the intersection of §4 and §5's UTC-converted windows on a given date. Per `docs/16` §4 this is typically `13:00`–`16:30` UTC (London session's last 2.5 hours coinciding with New York's first hours) during periods when both regions share the same DST phase, and shifts by up to one hour during the ~2–3 week windows each year when UK and US DST transitions are not simultaneous (§7). **Normative rule**: compute as the literal set intersection of the two already-computed UTC windows for the date in question — never a separately hand-maintained constant, precisely because the divergence windows are exactly where a hand-maintained constant would silently be wrong.

## 7. Asian Session

- **Definition (mechanical)**: `00:00`–`08:00` `Europe/London` local civil time (i.e., anchored to the London-local clock per `docs/16` §4's framing "Asia ~00:00–08:00," which that document itself expresses in Europe/London time, not a separate Asia-local anchor) — converted to UTC per the active UK DST rule. Used only as a descriptive/contextual time window (docs/18 §4 "Sessions" category, F-SES-xxx feature inputs) — **not used for any regime or blackout decision in this milestone** (regime/blackout thresholds remain B-06/B-10, both open).

## 8. DST Handling

- **UK (Europe/London)**: BST (UTC+1) begins the last Sunday in March, ends the last Sunday in October (EU/UK rule, resolved by the IANA `Europe/London` database entry for the given year — never hand-computed).
- **US (America/New_York)**: EDT (UTC-4 from EST's UTC-5) begins the second Sunday in March, ends the first Sunday in November (US rule, resolved by the IANA `America/New_York` database entry for the given year).
- **Divergence windows**: because the UK and US transition on different Sundays, there are two short annual windows (typically 1–3 weeks: one in March, one in late Oct/early Nov) where UK and US clocks are offset by 5 hours instead of the usual 4 — during these windows, §4–§7's computed UTC windows shift relative to each other exactly as their respective tz-database rules dictate. **No special-case code is needed or permitted for these windows** — they are automatically correct as a *consequence* of always computing from local civil time via the tz database (§4–§7's normative rule) rather than from any fixed-UTC or fixed-offset constant. This is precisely the property T-PROP DST tests (§12) exist to verify.
- **Determinism requirement (P-01)**: any code computing a session boundary must accept the *evaluation date* as an explicit parameter (from the injected `Clock`, never a bare `datetime.now()`) and resolve DST via the tz database for that specific date — never a cached/memoized "current" DST offset that could go stale across a long-running process spanning a transition.

## 9. Candle Boundary Conventions

- **Intraday timeframes** (`1m, 5m, 15m, 1h, 4h` — the timeframes `marketdata` actually builds, Milestone 2): UTC-epoch-aligned, as already implemented (`marketdata.candles.TIMEFRAME_SECONDS` windowing, unchanged by this document). E.g., a `5m` candle's window is `[floor(t/300)*300, +300)` in UTC epoch seconds — no session anchoring, no DST sensitivity, because these are pure UTC-clock windows.
- **Daily candle boundary — decision made here.** `docs/04` §5 flagged this as consequential and deferred it to "the vendor decision record" (`docs/06`); `docs/06` §5.8 confirms the vendor's actual convention is unverifiable without credentials. Rather than leaving daily candles permanently blocked, this document adopts **Aurum's own internal convention**, as a mechanical, DST-aware rule, reconcilable later against the confirmed vendor without any architecture change (only a data-lineage note if they differ):

  > **Daily candles close at 17:00 `America/New_York` local time**, converted to UTC per the active US DST rule for that date (`22:00 UTC` during EST, `21:00 UTC` during EDT).

  **Rationale**: this is the single most standard daily-bar convention across the retail FX/CFD industry and matches the CME's own daily maintenance-pause anchor (`docs/16` §1, §4: "CME settlement ~18:30 London," "maintenance pause 22:00 or 21:00 per DST alignment" — the same instant, described from the London-local side). Adopting the market's own near-universal convention is not "guessing an arbitrary boundary" — it is applying the one boundary essentially every other participant in this market already uses, which is precisely why it is the least-surprising, most-reconcilable default if the confirmed vendor later turns out to use something else. This is a **mechanical decision about where a bar starts and ends**, not a research or predictive claim — it does not touch determinism, look-ahead prevention, lineage, risk authority, or AI safety, and is exactly the class of "implementation detail" this milestone's instructions authorize deciding without escalation.
  **What remains open**: whether the confirmed vendor (`docs/06` §8 acceptance steps) actually cuts its own daily bars at this instant. If not, Aurum's daily candles remain a *derived* Aurum convention (built by aggregating intraday bars to this boundary, as `marketdata.candles` already does for every other timeframe) rather than a passthrough of vendor-native daily bars — which is actually the more robust position, since it makes daily-candle semantics independent of vendor internals entirely.
  **Follow-up implementation item — done (Milestone 65).** `marketdata.candles.build_daily_candles` now applies this exact convention: a dedicated function (not a `build_candles` parameterisation, since the window is non-uniform — 23 or 25 hours, not a fixed 24, on the two annual US DST-transition dates), aggregating `"1h"` normalised bars into `"D"` candles via `zoneinfo`-based, DST-aware boundary computation, with a per-window (not fixed) expected-bar-count. `marketdata.adapters.base.SUPPORTED_TIMEFRAMES` deliberately still excludes `"D"`: Milestone 65 derives daily candles from already-ingested intraday bars (the "more robust position" this section already named) rather than fetching vendor-native daily bars directly, so the live adapter itself never needs to request `resolution="D"`. `marketdata.candles.TIMEFRAME_SECONDS` (the five uniform-window intraday timeframes) is unmodified — `build_daily_candles` is additive, sitting alongside it.

## 10. Half-Days and Holidays

- **Not resolved by this document.** Determining actual half-day/holiday closures (US/UK bank holidays, LBMA/CME published calendars) requires a concrete calendar data source — either the confirmed vendor's own calendar feed (`docs/06`, unconfirmed) or a separately sourced LBMA/CME holiday calendar, neither of which this milestone integrates. `docs/16` §5 notes holiday thinning as a real, [F]-calendar/[E]-effect phenomenon, but a *thinned* session is not a *closed* session — Aurum has no mechanism today to distinguish "quiet holiday session" from "normal session," and inventing placeholder holiday dates would violate this milestone's explicit "do not invent trading-edge claims" instruction in a different guise (inventing calendar facts is the same failure mode as inventing thresholds). **Status: open, blocks nothing in this milestone** (no feature or regime component conditions on holiday status), tracked as a future `marketdata`/`intelligence` calendar-integration item.

## 11. Opening Drive Definition Status — explicitly NOT resolved here

B-08 (`docs/01` §7): *"Opening Drive session definition (London open, New York open, or both) — blocks Opening Drive spec."* This document supplies the **mechanical** London-open (§4) and New York-open (§5) instants that any future Opening Drive spec would reference — but **does not decide which one (or both) defines the strategy's Opening Drive window**, because that is a strategy-design/research question (which session's open shows the hypothesised drift, GM-13, tier [H] in DOC-16), not a mechanical-time question. Resolving it requires the DOC-15 registration and validation process against Aurum's own data, exactly as `docs/14` §14 already insists for the related session-filter question. **B-08 therefore remains open**, narrowed only to its research half; its mechanical half (what time is "London open," what time is "New York open") is now fixed and reusable by whichever spec eventually resolves the research half.

## 12. Expected vs. Unexplained Gaps

Building on §3 and §10: a missing interval in `marketdata`'s candle stream is classified, in priority order, as:

1. **`EXPECTED_CLOSURE`** if it falls entirely within a weekly closure window (§2/§3).
2. **`EXPECTED_CLOSURE` (holiday)** — **not implemented**, since §10 is unresolved; until a holiday calendar exists, a gap coinciding with an actual holiday will be reported as an unexplained gap (a conservative, fail-closed misclassification — treating a benign holiday gap as "needs review" is safe; the reverse would not be).
3. **`UNEXPLAINED_GAP`** otherwise — the only category `marketdata.integrity.check_missing_intervals` currently implements (Milestone 2), and remains structurally correct: everything this document doesn't yet let it classify as (1) or (2), it correctly continues to flag for review rather than silently explaining away.

This document defines the rule; wiring `marketdata.integrity` to actually apply category (1) is a small, explicitly-noted follow-up (§9's pattern) rather than something this document's authorship silently changes in a module outside this milestone's stated scope (Milestone 3 is analytics/feature/regime infrastructure).

## 13. Testing (T-PROP, per DOC-02 §4)

Property-based tests over every UK/US DST transition date within the research period (PD-04: 2018-01-01 onward) must verify: (a) London/New York/overlap window UTC instants are computed correctly on both sides of each transition; (b) the weekly closure boundary (§2, fixed-UTC by design) is *not* DST-sensitive and never shifts; (c) the daily-candle boundary (§9) correctly shifts by exactly one hour in UTC terms across each US DST transition; (d) divergence-window dates (§8) produce a London/NY overlap window whose width and UTC position differ correctly from a non-divergence week. These are implemented as this milestone's T-PROP session/DST tests (see the completion report).

## 14. Explicit Non-Goals

No claim that any session boundary is tradeable (that is `docs/16`'s and any future DOC-15 family's territory, never this document's). No holiday calendar (§10). No resolution of B-08's research half (§11). No change to `marketdata.candles`'s currently-supported timeframe set (§9's follow-up item is noted, not executed). No claim that this document's conventions match the confirmed vendor's internal conventions exactly (`docs/06` §8 acceptance steps own that reconciliation).

## 15. Acceptance Criteria for This Document

- [x] AC-07-1: Canonical timezone, trading-week boundary, weekend closure, London/New York/overlap/Asian session, DST handling, candle boundary conventions, and daily-candle boundary are all defined as deterministic, tz-database-driven mechanical rules (§1–§9).
- [x] AC-07-2: No trading-edge claim appears anywhere in this document; every session-behaviour claim is attributed to `docs/16` with its epistemic tier, never restated as fact here (§0).
- [x] AC-07-3: Opening Drive's research question is explicitly left open and distinguished from its mechanical-time inputs (§11).
- [x] AC-07-4: Half-days/holidays are explicitly marked unresolved rather than invented (§10).
- [x] AC-07-5: Expected-vs-unexplained gap classification rule is defined precisely enough to implement, with today's actual (partial) implementation state stated honestly (§12).

---
*End of DOC-07.*
