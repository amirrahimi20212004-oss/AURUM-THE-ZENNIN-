# ONZ — Overnight, Multi-Day Supply/Demand Zone Study: Exploratory Preregistration

**Frozen 2026-11-11, before any outcome was computed.** The engine (`onz.py`), data layer (`onz_data.py`), runner
(`run_onz.py`), synthetic tests and the outcome-blind calibration are committed with this file.

**Status: EXPLORATORY.**
* Authorised as "AURUM — AUTHORIZE SCREENSHOT-FAITHFUL OVERNIGHT ZONE STUDY".
* Data: held full-session CME NQ 1-min bars, 2017-04 → 2021-12, already used by earlier Aurum studies. **Nothing
  here can validate an edge.**
* $0 spend. No 2022–2026 data. The 2026 screenshot episode is not used as research data.
* This study is registered separately from the earlier regular-hours study (SDZ). SDZ's results are preserved and
  are **not** treated as evidence for or against this setup.
* The study is run **once**.

## 1. What the screenshots require, and how each point is met

| Screenshot feature | This study |
|---|---|
| 23-hour chart; touch, rebound and payoff outside regular hours | Full Globex session, 18:00 → 17:00 ET |
| Zone drawn around the base before a sharp move | Zone = the complete 15-min consolidation base before a displacement bar (§3) |
| Zone still in use 1.5 days later | Zones stay active for five trading days |
| A wick through the far edge did not end the zone | Only a completed 15-min close beyond the far boundary counts (§4) |
| First break failed, a later one ran | Failed break, second break and retest confirmation are defined and traded separately (§5, §7) |

## 2. Data

* **Source:** `NQ_c0_ohlcv1m_DEV_20170402_20220101.dbn.zst` (Databento GLBX.MDP3, front contract). The loader refuses
  anything after 2021-12-31.
* **Trading day:** 18:00 ET of the previous calendar day → 17:00 ET; 1,380 one-minute slots; 92 fifteen-minute bars
  aligned to the clock.
* **Minutes without a trade** are flat, forward-filled bars flagged as untradeable. Nothing is decided or filled on
  them. 98.0% of usable minutes have a trade.
* **Contract rolls.** Sessions in the roll window are excluded: the day before the second Thursday of Mar/Jun/Sep/Dec
  through the third Friday. This is the rule already used by the earlier Aurum pipeline.
* **Degraded data.** A session touching one of Databento's 12 "degraded" dates is excluded.
* **Segments.** Excluded sessions split the timeline into 29 segments, each on one contract. **No zone, sequence,
  control window or trade may span two segments.**
* **Size:** 1,227 trading days; 1,059 usable.

**Volatility unit U.** The mean true range of the 20 most recently *completed* regular-hours (09:30–16:00 ET) 15-min
bars, carried through the overnight session.
* It is causal: the value at a minute uses only bars already closed.
* It is the same yardstick as the earlier study, so "1 U" keeps its meaning.
* It does not shrink overnight. Measured before the freeze, an average 15-min range is 1.02 U in regular hours and
  0.55 U overnight.
* Median U by year, in points: 6.9 (2017), 15.9 (2018), 12.6 (2019), 30.2 (2020), 28.4 (2021).

## 3. Zone definition (forward-only)

Written for a **demand** zone; a supply zone is the mirror image.

1. **Displacement.** A completed 15-min bar with close − open ≥ **K_D × U**, where U is the value known before the
   bar opened. **K_D = 1.25** (set by the rule below).
2. **Base.** Starting from the bar just before the displacement and moving backward inside the same trading day,
   add bars while:
   * the bar has trades;
   * the combined range (highest high − lowest low) stays ≤ **1.5 U**;
   * the base has at most **8** bars.

   The base must have at least **2** bars and a height of at least 0.1 U.
3. **Zone** = the full range of the base, lowest low to highest high.
   * *Near boundary* = the top (the side price returns to).
   * *Far boundary* = the bottom (the side a failure breaks).
4. **The displacement must close beyond the base** (above the top).
5. **Created** at the close of the displacement bar. It cannot be used earlier.
6. **Active life:** five trading days (6,900 trading minutes) from creation, cut short at the end of the contract
   segment. A zone can start a pattern only while active.
7. **Overlap.** A new zone is discarded if it overlaps a same-kind zone still on the chart by more than half the
   smaller zone's height. A zone leaves the chart at its first completed 15-min close beyond the far boundary, or at
   expiry. The older zone has priority.

### Outcome-blind calibration of K_D

Every parameter above was fixed a priori except K_D. Its rule was written into `calibrate_blind.py` before any count
was seen:

> Grid K_D ∈ {1.0, 1.25, 1.5, 2.0}. Choose the **largest** K_D that yields at least 600 meaningful rebounds. If none
> does, use 1.0.

The rationale is to use the strictest "significant displacement" that still leaves enough events to study first
breaks, failed breaks and second breaks. The script reports only counts and pre-event descriptors of zones, first
touches and rebounds. It reports nothing that happens after a rebound.

| K_D | Zones detected | After overlap rule | Touched (A) | Meaningful rebounds (B) |
|---|---|---|---|---|
| 1.0 | 2,377 | 2,168 | 1,998 | 1,189 |
| **1.25** | **1,306** | **1,246** | **1,117** | **661** |
| 1.5 | 724 | 708 | 620 | 372 |
| 2.0 | 307 | 306 | 256 | 156 |

At K_D = 1.25 (pre-event descriptors only):
* **Zones:** 570 demand, 676 supply; 767 created in regular hours; median height 1.29 U; median base 4 bars.
* **First touches:** 645 in regular hours, 472 overnight; 286 on a later trading day than the zone's creation;
  median zone age at the touch 78 minutes.
* **Rebounds:** 176 of the 661 follow a touch on a later trading day; 286 follow an overnight touch.

Most touches come soon after the zone forms. The multi-day cases the screenshots show are a minority, so they are a
prespecified split (§8), not the whole sample.

## 4. Zone invalidation versus breakout signal

Both use the same physical test, **a completed 15-min close beyond the far boundary**, but in different states, so
the two rules cannot contradict each other.

| State of the zone | A completed 15-min close beyond the far boundary means |
|---|---|
| Touched, **no meaningful rebound yet** | **Invalidation.** The pattern can never start. The event is an *ordinary zone break* (a control) |
| After a meaningful rebound and a return | **The breakout signal** (first confirmed break, D1) |

Wicks, 1-min closes and 5-min closes beyond the far boundary never invalidate a zone and are never a signal. They
are recorded separately, because the four break definitions are not interchangeable.

## 5. The sequence (1-min bars; demand zone, mirror for supply)

| Event | Definition |
|---|---|
| **A — touch** | First minute, while the zone is active, whose low is at or below the near boundary after the previous 1-min close was above it. One sequence per zone: the first touch |
| **B — meaningful rebound** | First 1-min close ≥ near boundary + **R × U** (U at A), at least 5 minutes after A and before any 15-min close beyond the far boundary. **R = 1.0** primary; sensitivity {0.5, 1.5}. There is no time limit: rebound duration is a studied variable |
| Rebound classes | *Meaningful*: B exists. *None* / *smaller*: closed through with no B, and the largest move away from the zone was below / at least 0.25 U. *Unresolved*: neither by expiry |
| Rebound size, duration | Highest high from A until the return (or expiry), in U above the near boundary; minutes from A to that high |
| **C — return** | After B: first minute whose low is at or below the near boundary + 0.25 U |
| Return structure | Confirmed 15-min swing highs (higher than the two bars before and the two after) that form after the rebound high and below it. Counted only once the second following bar has closed, by C or by D1. These are lower highs; for supply, higher lows |
| **D1 — first confirmed break** | First completed 15-min close beyond the far boundary after C. Also recorded: first wick (1 tick beyond), 1-min close and 5-min close |
| **F1 — failed break** | After D1: a completed 15-min close back beyond the **near** boundary (the zone is fully reclaimed) within one trading day |
| **D2 — second confirmed break** | After F1: a completed 15-min close beyond the far boundary within one trading day of F1 |
| **P3 — retest confirmation** | After D1, before any F1 and within one trading day: price trades back up to the far boundary, then a completed 15-min bar closes beyond it again |

* A, B, C and D1 must fall inside the zone's active life.
* F1, D2 and P3 are tracked for fixed windows after D1, so every first break gets the same follow-up. They never
  cross a contract segment.

## 6. Research questions and estimands

**A. Return and break after the rebound.** Denominator: every meaningful rebound.
* Share that return, and share that break (D1), within 1, 2 and 3 trading days of B.
* Each rate is computed among zones with at least that much active life left, so that time left cannot drive it.
* Also reported: rates by expiry, all four break definitions, and times between events.

**B. Rebound size and duration.**
* Break rate by rebound-size tercile.
* Among returns: slope of the break rate (within one trading day of C) on rebound size, rebound duration, minutes
  from A to B, and return duration.
* Slope of the 240-min continuation on rebound size.

**C. Return structure.**
* Break rate after a return, with and without lower highs, by count, and adjusted for rebound size and return
  duration.
* The same contrast for the 240-min continuation after D1.

**D. Failure of the first break.** Among first breaks with a full trading day of follow-up:
* share reclaimed (F1);
* share closing back inside or above the zone;
* share trading beyond the stop level;
* time to the reclaim.

**E. Second break versus first.**
* Continuation after D2 minus after D1.
* Policy P2 minus P1, in net points and in R.

**F. Continuation after costs.** After D1:
* moves at +15, 30, 60, 120, 240 minutes and +1 trading day, in U;
* favourable and adverse excursions over 60 min, 240 min and 1 day;
* comparison with the controls (§8);
* the three policies (§7).

The **primary continuation horizon is 240 trading minutes.**

## 7. Entry policies (fixed now; no retrospective tuning)

| Policy | Signal |
|---|---|
| **P1 — first confirmed break** | D1 |
| **P2 — second confirmed break** | D2, which exists only after a failed first break |
| **P3 — wait for additional confirmation** | Retest confirmation P3. No trade at D1 itself |

Common rules, in the break direction:
* **Entry:** open of the next traded minute after the signal bar closes, 1 tick worse.
* **Stop:** 1 tick beyond the zone's near boundary. It triggers on a 1-min trade at the stop and fills 1 tick worse.
  A bar opening beyond the stop fills at its open, 1 tick worse.
* **Target:** 1.5 × initial risk. It fills at the target only once price trades 1 tick through it.
* **Maximum hold:** one trading day (1,380 trading minutes), then exit at the next traded open. A trade is closed at
  the end of its contract segment.
* **Ordering:** inside one bar the stop is checked before the target.
* **One position at a time** per policy.
* **Costs:** $4.50 round trip plus 1 tick per market fill. Stress: $5.50 plus 2 ticks. A table of +1 to +3 extra
  ticks per fill is also reported.
* **Secondary exit (sensitivity only):** the same stop and maximum hold with no target.

The three policies with the 1.5 R target are the **primary economic endpoints** (Holm across the three).

## 8. Controls and splits

**Controls**
1. **Ordinary zone breaks:** zones closed through with *no* rebound (< 0.25 U). Same continuation measures and the
   same trade rules.
2. **Smaller rebounds:** zones closed through after a rebound of 0.25 U to < R.
3. **Matched random entries:** 20 per signal, in the same direction, matched on:
   * year;
   * U tercile within the year;
   * clock hour;
   * the sign of the prior 240-min move in the trade direction.

   Entries within one trading day of the signal are excluded. Control trades use the event's stop distance (in U),
   target multiple and maximum hold.

The incremental value of the complete sequence is the **paired difference** between each first break and the mean of
its matched entries. Differences from controls 1 and 2 are also reported.

**Prespecified splits**
* regular hours (09:30–16:00 ET) versus overnight, by the time of the touch or signal;
* touch on a later trading day versus the same trading day as the zone's creation;
* bearish (demand fails) versus bullish (supply fails);
* calendar year.

## 9. Classification (frozen)

Let Δ be the paired difference (first break − matched entries) in the 240-min move, with its week-clustered 95% CI.
The smallest effect of interest is **0.15 standard deviations** of the first breaks' 240-min move.

| Class | Rule |
|---|---|
| **PROMISING** (worth independent validation only) | The CI of Δ lies above 0, **and** at least one primary policy has net expectancy > 0 with Holm-adjusted p < 0.05 and is positive in ≥ 3 calendar years |
| **NO INCREMENTAL EDGE** | The CI of Δ lies below the smallest effect of interest, **and** no primary policy passes the test above |
| **INCONCLUSIVE** | Anything else, including a sample too imprecise to rule out the smallest effect of interest |

## 10. Scheduled catalysts

A signal is tagged when a known scheduled release falls between 60 minutes before and 240 minutes after it.

| Catalyst | Source | Status |
|---|---|---|
| FOMC statements | federalreserve.gov meeting pages; 14:00 ET assumed for scheduled meetings; unscheduled 2020 actions by date only | 37 scheduled, 6 unscheduled |
| Employment Situation, CPI | First ALFRED vintage containing the reference month; 08:30 ET assumed | 57 each |
| **Earnings** | SEC filings are not reachable from this environment | **UNKNOWN for every event** |
| **Other news** | No point-in-time news archive is held | **UNKNOWN for every event** |

Reported:
* the share of first breaks with a known scheduled release;
* that share among "large moves" (the top decile of absolute 240-min move) versus the rest;
* continuation and P1 with and without a known release.

"No known scheduled release" never means "no news".

## 11. Inference and overlap

* **One sequence per zone**, plus the overlap rule in §3.
* **Signal de-duplication:** signals of one type in the same direction less than 60 minutes apart count as one
  event; the first is kept.
* **Clustering:** all intervals come from a bootstrap that resamples **calendar weeks** (B = 2,000; 1,000 for
  regression slopes; seed 7). Events in one week are therefore not treated as independent.
* **Multiple testing:** Holm within each family of slopes and across the three primary policies.
* **Prespecified sensitivity:** R ∈ {0.5, 1.5}; K_D ∈ {1.0, 1.5}. Reported, never used to reclassify.

## 12. Integrity checks done before the freeze

* **Synthetic tests** (`test_onz.py`, 13 passing):
  * causal unit that ignores overnight ranges;
  * missing minutes; base detection; five-day life and segment limits;
  * wick tolerance; invalidation versus breakout; failed and second breaks; retest confirmation;
  * prefix invariance (changing the future never changes earlier events);
  * mirror symmetry; lower highs counted only once confirmed; overlap rule; trade fills.
* **No-edge check** (`null_check.py`): the engine and all three policies on a synthetic market with no edge by
  construction (3 seeds × 1,500 sessions).
  * No policy shows positive gross expectancy.
  * Mean z = −0.39 across 27 statistics; largest |z| = 2.37.
  * The simulator is, if anything, slightly pessimistic.
* **Smoke test:** the full runner on a synthetic market (`ONZ_SYNTH=1`).
* **What was looked at in real data before the freeze:** bar counts, session structure, contract changes, volume
  around rolls, the volatility unit, and the counts and pre-event descriptors in §3. Nothing after a rebound.

## 13. Known limitations, stated in advance

* The zone is one objective reading of a hand-drawn zone. Other definitions could behave differently.
* The unit is a regular-hours yardstick. A "1 U" rebound is larger relative to overnight noise than to daytime
  noise.
* Earnings and unscheduled news are unknown, so news cannot be separated from the pattern.
* Costs use fixed slippage on 1-min bars, not quotes. Overnight liquidity is thinner; the stress case and the
  extra-tick table are the guard.
* Development data that has been explored before. Even a PROMISING result would only justify validation on
  untouched data.
* Charts are drawn after the run from the frozen outputs. Example events are chosen by rule (first chronological
  case of each outcome), never by appearance.
