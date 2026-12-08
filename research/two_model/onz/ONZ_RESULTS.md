# ONZ — Overnight, Multi-Day Supply/Demand Zone Study: Results

**Classification: NO INCREMENTAL EDGE**, by the rule frozen in `ONZ_PREREG.md` §9.

**Status: EXPLORATORY.**
* One run of the code frozen in commit `3e78ce5`, made before any outcome was computed.
* Data: held full-session NQ bars, 2017-04 → 2021-12, already used by earlier Aurum studies. Nothing here validates
  or refutes anything beyond this sample.
* $0 spend. No 2022–2026 data. The 2026 screenshot episode was not used.
* This study is separate from the earlier regular-hours study (SDZ), whose results are not used as evidence here.

**Reading the numbers**
* **U** is the volatility unit: the average range of a regular-hours 15-min bar over the last 20 such bars. Its
  median was 6.9 points in 2017 and about 30 in 2020–2021.
* Brackets are 95% intervals from a bootstrap that resamples calendar weeks.
* Moves are measured in the direction of the break.
* "First break" means the first completed 15-min close beyond the zone's far boundary, after a rebound and a return.

## 1. Bottom line

* **The pattern is common.** 1,246 zones produced 661 meaningful rebounds, about 157 a year.
* **After a rebound, the zone usually goes on to fail.**
  * Price returns to the zone 94% of the time.
  * It closes through the zone within one trading day in 59% of cases, and within the zone's five-day life in 77%.
  * Zone failure is therefore the normal outcome, which is why it is not a signal by itself.
* **The break does not continue.**
  * Four hours after the first break, price is on average 0.12 U *against* the break.
  * Compared with matched random entries, the difference is **−0.19 U [−0.48, +0.06]** (n = 487).
  * The study can rule out an extra continuation of 0.42 U, the smallest effect it was designed to care about.
* **First breaks usually fail, at about the rate chance predicts.**
  * 66% are fully reclaimed within a day.
  * Random matched entries move the same distance against the trade 62% of the time (post-hoc baseline).
* **Waiting for a second break does not help.** The four-hour move after a second break differs from the first by
  −0.04 U [−0.44, +0.36].
* **No entry policy made money.** Net points per trade:
  * first break −1.97 [−5.92, +2.13];
  * second break −1.45 [−6.82, +4.56];
  * retest confirmation −1.36 [−6.95, +4.30].
* **Unplanned observation.** Breaks of zones that never gave a meaningful rebound continued *more* than breaks
  after the full sequence. The rebound seems to take continuation away, not add it.

## 2. What was run

| Item | Status |
|---|---|
| `ONZ_PREREG.md`, `onz.py`, `onz_data.py`, `run_onz.py`, `test_onz.py`, calibration, catalyst calendar | Frozen in commit `3e78ce5` before any outcome |
| `run_onz.py` → `out/` | Run once, unchanged |
| `make_charts.py` | Written after the run; draws only what is in `out/`. Example events are chosen by rule |
| `supp_onz.py` → `out/supp.json` | **Post-hoc.** Two baselines for interpretation and one prespecified split read from the frozen trade files (§9). It changes no definition and no classification |

**Reproduce** (from `research/two_model/onz/`):
```
python -m pytest -q test_onz.py     # 13 synthetic tests
python onz_data.py                  # rebuilds the full-session grid from the held file
python run_onz.py                   # the frozen run -> out/
python make_charts.py && python supp_onz.py
```

## 3. Event counts

| Stage | Count |
|---|---|
| Zones (after the overlap rule) | 1,246 (570 demand, 676 supply) |
| Touched within five trading days | 1,117 |
| … meaningful rebound (≥ 1 U) | **661** |
| … closed through after a smaller rebound | 372 |
| … closed through with no rebound | 78 |
| … neither by expiry | 6 |
| Returned to the zone after the rebound | 619 |
| First confirmed break | 511 |
| First break reclaimed within a day | 335 |
| Second confirmed break | 224 |
| Retest confirmation | 361 |

* **Per 252 sessions:** 157 rebounds, 122 first breaks, 86 retest confirmations, 53 second breaks.
* **After de-duplication** (same direction, less than 60 minutes apart): 491 first-break signals, 224 second-break,
  353 retest and 444 ordinary-break signals.

![Event counts from rebound to second break](out/chart_funnel.png)

## 4. Answers to the six questions

### A. After the rebound, how often does price return and break through?

Each horizon uses only zones with at least that much active life left, so time left cannot drive the rate.

| Horizon after the rebound | Returned | Closed through (15-min) |
|---|---|---|
| 1 trading day (n = 629) | 86.5% [83.7, 89.2] | **58.7% [55.5, 62.0]** |
| 2 trading days (n = 607) | 91.9% [89.9, 93.9] | 71.2% [67.7, 74.6] |
| 3 trading days (n = 581) | 93.1% [91.1, 95.1] | 75.0% [71.5, 78.4] |
| By the zone's expiry (n = 661) | 93.6% [91.7, 95.4] | 77.3% [73.9, 80.7] |

* **Held:** 16.3% [13.4, 19.1] returned without closing through.
* **Never returned:** 6.4% [4.6, 8.3].
* **For comparison:** of the 456 touched zones with *no* meaningful rebound, 450 (98.7%) were closed through.
* 10.9% of rebounds had their zone life cut short by a contract roll or an excluded day.

The break definitions differ (within one trading day):

| Definition | Rate |
|---|---|
| Wick, 1 tick beyond | 65.0% |
| 1-min close | 62.6% |
| 5-min close | 60.3% |
| **15-min close (primary)** | **58.7%** |

Timing, in trading minutes, median (interquartile range):

| Interval | Minutes |
|---|---|
| Touch → rebound confirmed | 38 (15–103) |
| Touch → rebound high | 106 (36–360) |
| Rebound → return | 70 (21–329) |
| Return → first break | 245 (66–813) |
| **Rebound → first break** | **543 (175–1,405)** |

Splits (closed through within one trading day; by expiry):

| Group | Within 1 day | By expiry |
|---|---|---|
| Demand zone (bearish failure), n = 307 | 51.4% [45.6, 57.0] | 70.0% |
| Supply zone (bullish failure), n = 354 | 65.0% [59.9, 70.2] | 83.6% |
| Touch in regular hours, n = 375 | 53.2% [48.2, 57.9] | 74.4% |
| Touch overnight, n = 286 | 66.0% [61.0, 71.0] | 81.1% |
| Touch on the zone's creation day, n = 485 | 58.8% [54.4, 63.0] | 78.8% |
| **Touch on a later day (the multi-day case), n = 176** | 58.4% [50.3, 66.3] | 73.3% |

n is the group size; the one-day rate uses the zones in each group with a full day of life left.

Supply zones failed more often than demand zones. That fits the strongly rising market of 2017–2021.

### B. Do the size and duration of the rebound predict failure?

Only through whether price comes back at all.

| Rebound-size tercile (median) | Returned within 3 days | Closed through within 3 days |
|---|---|---|
| Low (1.33 U) | 100% | 85.1% [79.6, 89.5] |
| Mid (2.07 U) | 100% | 79.8% [73.9, 85.5] |
| High (5.63 U) | 79.4% [73.5, 84.7] | 60.3% [53.4, 67.1] |

This table is partly mechanical: rebound size is measured until price returns, so a zone that never returns records
a large rebound by construction.

The cleaner tests show no effect:
* **Once price has returned** (n = 587), it closes through within a day 71.7% of the time [68.6, 74.7], whatever the
  rebound looked like.

  | Predictor | Change in break rate per SD | p (Holm) |
  |---|---|---|
  | Rebound size | −1.4 points [−5.3, +2.2] | 1.00 |
  | Rebound duration | −2.4 points [−6.5, +1.5] | 0.82 |
  | Minutes from touch to rebound | −0.6 points | 1.00 |
  | Return duration | −0.7 points | 1.00 |

* **Speed of the rebound** (minutes from touch to a 1 U rebound, known when the rebound confirms) does not predict a
  break within three days: 0.0 points per SD [−3.5, +3.5].
* **Continuation after the break** does not depend on rebound size: −0.10 U per SD [−0.38, +0.14].

### C. Do lower highs or higher lows on the way back add information?

No.

| | With the structure | Without | Difference |
|---|---|---|---|
| Closed through within a day of the return | 65.3% [57.7, 72.7] (n = 150) | 73.9% [70.1, 77.7] (n = 437) | −8.6 points [−17, 0], p = 0.055 |
| Four-hour move after the first break | −0.11 U [−0.42, +0.22] (n = 319) | −0.14 U [−0.55, +0.28] (n = 169) | +0.03 U [−0.51, +0.57] |

* A return that forms lower highs is, if anything, slightly *less* likely to close through. Adjusted for rebound
  size and return duration, the gap is −13.9 points [−27.1, +0.4].
* By count of successive lower highs: none 73.9%, one 61.0% (n = 59), two or more 68.1% (n = 91).
* The structure tells nothing about continuation after the break.

### D. How often does the first break fail?

Of the 478 first breaks with a full trading day of follow-up:

| Within one trading day of the first break | Share |
|---|---|
| **Fully reclaimed** (a 15-min close back beyond the zone's near boundary) | **66.1% [61.9, 70.0]** |
| Closed back inside the zone or beyond | 83.9% [80.6, 87.2] |
| Traded beyond the stop level | 73.0% [69.1, 77.0] |

* Median time to the reclaim: 180 minutes (75–484).
* **By session:** regular hours 63.5% (n = 307); overnight 70.8% (n = 171).
* **By direction:** bearish 73.5% (n = 204); bullish 60.6% (n = 274).

**Is that more than chance?** Barely (post-hoc baseline, §9).
* The near boundary sits a median 1.55 U from the entry.
* Random matched entries see a 15-min close that far against them within a day **62.2%** of the time.
* First breaks: 66.2%. The difference is +4.0 points [0.0, +8.1].

A failed first break, as in the screenshots, is therefore the usual case, and mostly reflects how close the zone is
relative to a day's movement.

### E. After a failed first break, is the second break better?

No.

| Comparison | Second break minus first break |
|---|---|
| Move at 1 hour | +0.07 U [−0.18, +0.34] |
| **Move at 4 hours** | **−0.04 U [−0.44, +0.36]** |
| Move at 1 trading day | +0.44 U [−0.16, +1.07] |
| Policy net points per trade (P2 − P1) | +0.52 [−5.95, +7.16] |
| Policy net R per trade (P2 − P1) | −0.09 [−0.28, +0.09] |

Against its own matched random entries, the second break moves −0.12 U [−0.45, +0.20] at four hours. Only 20.7% of
second breaks moved at least 1 U in their direction within four hours, against 27.2% of matched entries.

### F. Does a confirmed break continue, after realistic costs?

No.

**Mean move after the signal, in U**

| Horizon | First break | Second break | Retest confirmation | Ordinary break, smaller rebound | Matched random |
|---|---|---|---|---|---|
| 15 min | −0.02 [−0.10, +0.05] | −0.03 | −0.01 | +0.07 | 0.00 |
| 30 min | −0.08 [−0.18, +0.03] | −0.10 | +0.01 | +0.14 [+0.03, +0.25] | 0.00 |
| 1 hour | −0.09 [−0.21, +0.04] | −0.01 | +0.02 | +0.16 [0.00, +0.32] | 0.00 |
| 2 hours | −0.12 [−0.30, +0.07] | −0.08 | +0.03 | +0.19 [−0.03, +0.43] | +0.05 |
| **4 hours** | **−0.12 [−0.38, +0.13]** | −0.16 [−0.47, +0.18] | −0.02 [−0.32, +0.28] | +0.33 [+0.03, +0.65] | +0.07 [+0.01, +0.13] |
| 1 trading day | −0.08 [−0.64, +0.53] | +0.36 [−0.36, +1.15] | −0.04 [−0.72, +0.69] | +0.75 [+0.14, +1.39] | +0.04 |
| n at 4 hours | 488 | 222 | 351 | 366 | 490 |

"Matched random" is the control for first breaks.

**First break minus its matched random entries (paired)**

| Horizon | Difference, U |
|---|---|
| 30 min | −0.08 [−0.18, +0.03] |
| 1 hour | −0.09 [−0.22, +0.04] |
| 2 hours | −0.17 [−0.36, +0.02] |
| **4 hours (primary)** | **−0.19 [−0.48, +0.06]** |
| 1 trading day | −0.14 [−0.73, +0.49] |

**Full sequence minus ordinary breaks**

| Horizon | Versus breaks after a smaller rebound | Versus breaks with no rebound (n = 77) |
|---|---|---|
| 30 min | −0.21 [−0.37, −0.06] | +0.03 [−0.21, +0.32] |
| 1 hour | −0.25 [−0.45, −0.05] | −0.12 [−0.44, +0.21] |
| 4 hours | −0.45 [−0.87, −0.06] | −0.40 [−1.12, +0.29] |
| 1 trading day | −0.84 [−1.55, −0.05] | −0.21 [−1.78, +1.37] |

The complete sequence continues *less* than a plain zone break. These intervals are not adjusted for the number of
horizons.

![Mean move after a zone break, by horizon](out/chart_continuation.png)

**Favourable and adverse movement after the first break, in U**

| Window | Favourable | Adverse |
|---|---|---|
| 1 hour | 1.10 [0.99, 1.22] | 1.13 [1.02, 1.23] |
| 4 hours | 1.94 [1.76, 2.14] | 2.10 [1.93, 2.30] |
| 1 trading day | 4.20 [3.80, 4.66] | 4.36 [4.03, 4.72] |
| 4 hours, matched random | 1.89 | 1.85 |

* Adverse movement is at least as large as favourable movement at every window.
* Within four hours, 28.5% of first breaks moved at least 1 U in their direction (matched: 31.3%), and 31.6% moved
  at least 1 U against it (matched: 28.4%).

**Entry policies**

All use a stop 1 tick beyond the zone, a 1.5 R target, a one-trading-day limit, $4.50 plus 1 tick per market fill,
and one position at a time.

| Policy | n | Net pts/trade | Stress costs | Net R/trade | Win | Avg win / loss | PF | Max DD (pts) | Years > 0 |
|---|---|---|---|---|---|---|---|---|---|
| **P1** first confirmed break | 466 | **−1.97 [−5.92, +2.13]** | −2.64 | −0.04 [−0.15, +0.06] | 39.3% | +46.9 / −33.6 | 0.90 | −1,012 | 2 of 5 |
| **P2** second confirmed break | 217 | **−1.45 [−6.82, +4.56]** | −1.70 | −0.13 [−0.28, +0.02] | 35.9% | +43.5 / −26.7 | 0.92 | −624 | 3 of 5 |
| **P3** retest confirmation | 338 | **−1.36 [−6.95, +4.30]** | −1.62 | −0.08 [−0.21, +0.06] | 38.5% | +46.9 / −31.5 | 0.93 | −1,103 | 1 of 5 |
| Control: ordinary zone break | 432 | +2.78 [−2.00, +7.43] | +2.07 | +0.05 [−0.07, +0.18] | 43.5% | +50.1 / −33.7 | 1.15 | −609 | 4 of 5 |
| Control: matched random, P1's stop distances | 465 | +0.69 [−0.48, +1.92] | | | | | | | |

* **Multiple testing:** the Holm-adjusted p-value is 1.00 for all three policies.
* **P1 minus matched random entries:** −2.78 points [−7.07, +1.46].
* **P1 detail:** 281 stops, 178 targets, 6 time exits, 1 segment-end exit; median hold 110 minutes; median risk
  25.8 points (1.59 U); about 111 trades a year.
* **Without a target** (sensitivity): P1 +0.85 [−5.28, +7.38]; P2 +5.16 [−3.63, +14.72]; P3 −0.16 [−7.17, +7.19];
  ordinary-break control +5.50 [−1.72, +12.87].

![Net expectancy of the entry policies and controls](out/chart_policies.png)

**Sensitivity to costs** (net points per trade with extra slippage on every market fill)

| Extra ticks per fill | P1 | P2 | P3 |
|---|---|---|---|
| 0 (base) | −1.97 | −1.45 | −1.36 |
| +1 | −2.38 | −1.86 | −1.77 |
| +2 | −2.78 | −2.28 | −2.18 |
| +3 | −3.19 | −2.69 | −2.59 |

Costs are not the problem. Before any cost, P1 loses about 1.3 points a trade, P2 about 0.8 and P3 about 0.7.

## 5. Regular hours versus overnight, zone age, direction

| Split | First break, 4-hour move (U) | P1 net pts/trade |
|---|---|---|
| Signal in regular hours | −0.09 [−0.39, +0.22] (n = 310) | −1.26 [−7.01, +4.53] (n = 296) |
| Signal overnight | −0.17 [−0.58, +0.25] (n = 178) | −3.21 [−9.35, +2.82] (n = 170) |
| Touch on a later day (multi-day) | −0.12 [−0.63, +0.37] (n = 121) | −1.65 [−11.03, +7.42] (n = 115) |
| Touch on the creation day | −0.12 [−0.40, +0.16] (n = 367) | −2.08 [−6.77, +2.93] (n = 351) |
| Bearish (demand zone fails) | −0.21 [−0.67, +0.22] (n = 207) | **−7.70 [−13.56, −1.96]** (n = 205) |
| Bullish (supply zone fails) | −0.06 [−0.34, +0.24] (n = 281) | +2.52 [−3.07, +8.39] (n = 261) |

* The overnight and multi-day cases, which are what the screenshots show, are no better than the rest.
* **Bearish breaks lost money.** Shorting a failed demand zone is the screenshot's own setup. It was the worst cell
  here, though the sample is a rising market, so the long side had the drift behind it.
* The zone-age figures for P1 were read from the frozen trade file after the run (§9).

## 6. By year

| Year | Rebounds | Closed through within 1 day | First breaks | 4-hour move (U) | P1 net pts (n) | P2 net pts (n) | P3 net pts (n) |
|---|---|---|---|---|---|---|---|
| 2017 (from April) | 108 | 60.2% | 81 | −0.22 | −1.34 (74) | +0.96 (41) | −3.02 (55) |
| 2018 | 123 | 49.6% | 86 | +0.39 | +1.31 (84) | −7.73 (33) | +10.16 (58) |
| 2019 | 163 | 63.2% | 127 | −0.53 | −3.58 (122) | +0.66 (59) | −0.61 (88) |
| 2020 | 138 | 57.5% | 99 | −0.06 | +1.57 (92) | +2.74 (43) | −12.18 (63) |
| 2021 | 129 | 61.5% | 98 | −0.02 | −6.78 (94) | −6.23 (41) | −0.82 (74) |

No policy is consistently positive. The four-hour move is negative in four of the five years.

## 7. Scheduled catalysts

| Item | Result |
|---|---|
| First breaks with a known scheduled release within −60 / +240 minutes | 17 of 488 (3.5%): 9 FOMC, 4 jobs reports, 2 CPI, 2 unscheduled Fed actions |
| "Large moves" (top tenth by absolute 4-hour move, at least 4.4 U) | 49 |
| … of which had a known scheduled release | 3 (6.1%), against 3.2% for the other moves |
| 4-hour move excluding the 17 | −0.13 U [−0.39, +0.13] |
| P1 excluding the 17 | −2.24 [−6.04, +1.89] |
| **Earnings** | **UNKNOWN for every event** (SEC filings are not reachable from this environment) |
| **Other news** | **UNKNOWN for every event** (no point-in-time news archive is held) |

* The three known calendars do not explain the result.
* 46 of the 49 large moves have no *known scheduled macro* release. Their cause is unknown, not absent: earnings
  and unscheduled news could not be checked.

## 8. Prespecified sensitivity

| Variant | Rebounds | Closed through within 1 day | First breaks | 4-hour move (U) | P1 net pts/trade |
|---|---|---|---|---|---|
| Rebound ≥ 0.5 U | 803 | 65.2% | 620 | −0.03 [−0.25, +0.20] | −1.68 [−5.30, +2.19] |
| **Rebound ≥ 1.0 U (primary)** | 661 | 58.7% | 491 | −0.12 [−0.38, +0.13] | −1.97 [−5.92, +2.13] |
| Rebound ≥ 1.5 U | 547 | 51.3% | 380 | −0.17 [−0.45, +0.12] | −3.56 [−8.02, +0.91] |
| Displacement ≥ 1.0 U | 1,189 | 58.1% | 838 | +0.06 [−0.13, +0.25] | −0.45 [−3.34, +2.55] |
| Displacement ≥ 1.5 U | 372 | 59.5% | 281 | −0.19 [−0.53, +0.15] | −1.40 [−7.18, +4.49] |

No variant has a positive policy. Requiring a bigger rebound makes the result worse, not better.

## 9. Post-hoc supplement (not part of the frozen plan)

Written after seeing the results, to help read them. It changes no definition and no classification.

**(a) Break failure versus chance.** For each first break, 20 matched random entries were checked for a move of the
same size against the trade within one trading day.

| | First breaks | Matched random | Difference |
|---|---|---|---|
| 15-min close beyond the near-boundary distance | 66.2% [62.1, 70.2] | 62.2% [60.8, 63.8] | +4.0 points [0.0, +8.1] |
| Any trade beyond the stop distance | 73.2% [69.2, 77.1] | 69.0% [67.6, 70.4] | +4.1 points [+0.1, +8.1] |

**(b) Ordinary zone breaks versus matched random entries.** The frozen run compared the full sequence with ordinary
breaks, but not ordinary breaks with random entries.

| Horizon | Ordinary breaks minus matched random (both classes, n = 444) | Smaller-rebound class only (n = 366) |
|---|---|---|
| 30 min | +0.06 U [−0.05, +0.16] | +0.14 [+0.02, +0.25] |
| 4 hours | +0.23 U [−0.06, +0.53] | +0.23 [−0.09, +0.56] |
| 1 trading day | +0.53 U [−0.05, +1.12] | +0.73 [+0.10, +1.38] |

Plain zone breaks lean positive against random entries, but most intervals include zero and none is adjusted for
the number of looks. This is a lead only.

**(c) Zone-age split of the policies.** A prespecified split, read from the frozen trade files; the frozen runner
had applied it only to the rates and the continuation.

| Policy | Touch on a later day | Touch on the creation day |
|---|---|---|
| P1 | −1.65 [−11.03, +7.42] (n = 115) | −2.08 [−6.77, +2.93] (n = 351) |
| P2 | −7.26 [−16.38, +2.60] (n = 49) | +0.25 [−6.29, +7.85] (n = 168) |
| P3 | +1.13 [−11.13, +14.28] (n = 75) | −2.07 [−7.77, +3.81] (n = 263) |

## 10. Classification (frozen rule)

| Test | Result |
|---|---|
| Paired difference, first break − matched random, 4 hours | −0.19 U [−0.48, +0.06] (n = 487; 196 weeks) |
| Smallest effect of interest (0.15 SD of the 4-hour move; SD = 2.82 U) | 0.42 U |
| Is the interval's upper end below it? | Yes: +0.06 < 0.42 |
| Any primary policy with net > 0, Holm p < 0.05 and ≥ 3 positive years? | None (all three are negative; Holm p = 1.00) |
| **Verdict** | **NO INCREMENTAL EDGE** |

* Unlike the earlier study, this is not a power-limited verdict. The sample is large enough to exclude a meaningful
  extra continuation.
* **Multiplicity ledger.** The research ledger gains four exploratory entries: ONZ-SEQ, ONZ-P1, ONZ-P2 and ONZ-P3
  (39 → 43 tested). None is near significance.

## 11. Limitations

* **One zone definition.** The base-then-displacement rule is one objective reading of a hand-drawn zone. Zones here
  are about 1.3 U tall at the median, and may be taller than a discretionary trader would draw.
* **Mostly quick retests.** Among the 661 rebounds, the median zone was touched 88 minutes after it formed. The
  multi-day cases the screenshots show are 176 of the 661. They behave like the rest, with wider intervals.
* **A rising market.** 2017–2021 favoured longs. The poor bearish result may not carry over to a falling market.
* **Unknown news.** Earnings and unscheduled news could not be tagged, so the pattern cannot be separated from news.
* **Cost model.** Fixed slippage on 1-min bars, not quotes. Overnight liquidity is thinner. This cannot rescue the
  result, because expectancy is negative before costs.
* **Explored data.** Development data used by earlier studies.
* **Unplanned observations.** The ordinary-break findings in §4F and §9 were not hypotheses of this study.
* **File convention.** In the trade files, prices for long (supply-zone) trades are stored with a negative sign;
  the engine mirrors prices. Net points and R are unaffected.

## 12. Recommendation

Close ONZ as **NO INCREMENTAL EDGE**. Do not spend validation data on the sequence or on any of the three policies.

* The one lead is that *plain* zone breaks, without a meaningful rebound first, leaned positive (§9b). It is
  post-hoc, close to ordinary momentum, and would need its own preregistration on untouched data. I do not recommend
  pursuing it now.

## 13. Files (`out/`)

**Event data**

| File | Contents |
|---|---|
| `events.csv` | One row per zone (1,246): boundaries, creation and expiry, every event minute (−1 = none), rebound and structure metrics, session and age flags |
| `signals.csv` | One row per de-duplicated signal (first break, second break, retest confirmation, ordinary breaks): continuation, excursions, catalyst tags |
| `matched_controls.csv` | Per signal: the mean of its 20 matched random entries (`ctrl_*`) beside the event values (`evt_*`) |
| `trades_*.csv` | One row per trade, for each policy, exit rule and cost level |

**Summary statistics**

| File | Contents |
|---|---|
| `onz_results.json` | Every statistic of the frozen run |
| `supp.json` | The post-hoc supplement |
| `../calibration_blind.json`, `../null_check.json`, `../data_inventory.json`, `../catalysts.json` | Pre-freeze material |
| `../run_log.txt` | Log of the single run |

**Charts**

| File | Contents |
|---|---|
| `chart_funnel.png` | Event counts from rebound to second break |
| `chart_continuation.png` | Mean move by horizon: full sequence, matched random, ordinary break |
| `chart_policies.png` | Net expectancy of the three policies and two controls |
| `chart_examples.png` | First chronological example of each outcome, chosen by rule (`chart_examples.json` lists them) |
