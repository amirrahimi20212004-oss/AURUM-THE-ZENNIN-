# SDZ — 15-min Supply/Demand Rejection → Revisit → Breakout: Results

**Classification: NO INCREMENTAL EDGE**, by the frozen rule in `SDZ_PREREG.md` §8.

* For the frozen zone definition this verdict is power-limited: there were only 7–10 breaks, so on its own that sample
  is really *insufficient evidence*.
* The verdict carries practical weight because a disclosed post-hoc looser definition, with about ten times as many
  events, gives the same answer with a much narrower interval.

**Status: EXPLORATORY.**
* Data: DEV 2017-04 → 2021-12 only, already explored by earlier Aurum studies. Nothing here validates an edge.
* $0 spend. No VAL (2022–2023) or holdout (2024–2026) data touched.
* The three TradingView screenshots named in the brief arrived only after these results. They show an overnight,
  multi-day version of the pattern that this study did not test (§8). The verdict covers the regular-hours version
  tested here, not the screenshot pattern.

## 1. Bottom line

* **The frozen definition almost never fires.** 992 sessions produced 38 meaningful rebounds and 10 confirmed breaks
  (about 2.5 a year). That cannot support any conclusion about profitability.
* **Most zones do not fail in the same session.**
  * After a meaningful rebound, the zone breaks by the session close about a quarter of the time: 28.9% frozen,
    25.2% looser.
  * By the next session's close it breaks about two-thirds of the time: 71.1% and 62.5%.
* **Bigger rebounds mean less eventual failure.** This is the one robust finding.
  * It survives a check for how much of the session is left.
  * It is at least partly geometric: a bigger rebound leaves price further from the zone.
* **The break carries no extra continuation.**
  * With the looser zones, the mean 60-min move after the break is +0.10 ATR [−0.16, +0.40] (n = 75).
  * That is indistinguishable from matched random entries: difference +0.11 [−0.14, +0.41].
  * An incremental effect larger than about +0.4 ATR is ruled out; a smaller one is not.
* **No trade rule has positive expectancy with a CI excluding zero.**
  * T1, the primary rule, nets +1.31 points per trade [−5.42, +8.23] (n = 91) and is positive in only 2 of 5 years.
  * T2 and T3 also have CIs spanning zero.
* **No condition reliably improves the post-break move.** None of the 11 prespecified variables survives Holm
  correction for the 60-min continuation.

## 2. What was run, and what changed after the freeze

| Item | Status |
|---|---|
| `SDZ_PREREG.md`, `sdz.py`, `test_sdz.py`, `run_sdz.py` | Frozen in commit `326f254` **before any outcome was computed** |
| Primary run → `out/` | Frozen definitions, unchanged |
| `SDZ_LOOSE_POSTHOC=1` switch in `run_sdz.py` → `out_loose_posthoc/` | **Post-hoc**, added after seeing the primary's small counts. Displacement ≥ 1.0 × ATR15 (frozen: 1.5); zone width ≤ 1.5 × ATR15 (frozen: 1.0). Everything else is identical. It does not replace the primary |
| `make_charts.py` | Descriptive charts, written after the runs |
| `supp_sdz.py` → `supp.json` | **Post-hoc** descriptive checks, written after seeing the main results: corrected continuation share, time-left check, hour table, durations, direction split, exit reasons |
| Reporting bug in `run_sdz.py` | `share_ret60_gt_0.5atr` in `sdz_results.json` counted breaks with no 60-min window (late in the session) as "no continuation". `supp.json` corrects it, and this report uses the corrected figures |
| Bug in the first draft of `supp_sdz.py` | The hour table's bin edges dropped first touches between 09:30 and 09:59. Fixed before reporting; nothing else in `supp.json` changed |

**Method notes**
* Data: 992 tradeable DEV sessions of the CME NQ 1-min RTH grid.
* Inference: session-clustered bootstrap (B = 2,000, seed 7). Brackets are 95% CIs.
* "ATR" is the causal ATR15 at the event. Moves are measured in the break direction.
* "Frozen" means the preregistered definition; "Looser" means the post-hoc variant.

**Reproduce** (from `research/two_model/sdz/`):
```
python -m pytest -q test_sdz.py          # 6 synthetic tests
python run_sdz.py                        # frozen primary        -> out/
SDZ_LOOSE_POSTHOC=1 python run_sdz.py    # post-hoc looser zones -> out_loose_posthoc/
python make_charts.py && python supp_sdz.py
```

## 3. Answers to the ten questions

### Q1. How often does the complete pattern occur?

| Count over 992 sessions | Frozen | Looser (post-hoc) |
|---|---|---|
| Zone interactions (A) | 106 | 1,058 |
| … no substantial rebound (< 0.25 ATR) | 10 | 108 |
| … smaller rebound (0.25 to < 1 ATR) | 58 | 542 |
| … **meaningful rebound (B, ≥ 1 ATR)** | **38** (27 supply, 11 demand) | **408** (238 supply, 170 demand) |
| Full A → B → C → D within one session | 11 | 103 |
| **Primary breaks after de-duplication** | **10 (≈ 2.5 a year)** | **98 (≈ 25 a year)** |
| T1 trades taken (one per session) | 9 | 91 |

Over the same sessions, ordinary swing levels (control 3) produced 3,627 interactions.

### Q2. After a meaningful rejection, how often does the zone eventually break?

The denominator is every meaningful rebound, including those that never come back.

| Outcome | Frozen (n = 38) | Looser (n = 408) |
|---|---|---|
| Revisits the zone (C) by the close | 60.5% [43.2, 76.3] | 59.6% [54.5, 64.3] |
| **Breaks by the close** (5-min close beyond the far boundary) | **28.9% [13.5, 44.7]** | **25.2% [20.9, 29.7]** |
| Revisits but holds | 31.6% [15.8, 47.5] | 34.3% [29.5, 39.3] |
| Unresolved (no revisit by the close) | 39.5% [23.7, 56.8] | 40.4% [35.7, 45.5] |
| Breaks by the next session's close | 71.1% [55.6, 85.0] | 62.5% [57.2, 68.0] |

The break definitions give different answers (same session):

| Break definition | Frozen | Looser |
|---|---|---|
| Wick, 1 tick beyond | 34.2% | 27.7% |
| 1-min close | 34.2% | 27.0% |
| **5-min close (primary)** | **28.9%** | **25.2%** |
| 15-min close | 21.1% | 21.8% |

By direction:

| Zone (failure direction) | Same session | By next close |
|---|---|---|
| Looser: demand (bearish), n = 170 | 26.5% [19.1, 34.3] | 56.5% [48.2, 64.7] |
| Looser: supply (bullish), n = 238 | 24.4% [18.9, 30.3] | 66.8% [59.3, 74.0] |
| Frozen: demand (bearish), n = 11 | 27.3% | 45.5% |
| Frozen: supply (bullish), n = 27 | 29.6% | 81.5% |

Caveats on the next-close horizon:
* An overnight trade beyond the far boundary counts as a break. Only the overnight range is known, not overnight
  closes, so this is a wick-type criterion.
* Rebounds whose next session is not contiguous count as "not broken" (17 of 408 looser, 2 of 38 frozen). The
  figure is therefore a slight lower bound.

### Q3. How long does the process take?

Minutes, as median (interquartile range):

| Interval | Frozen | Looser |
|---|---|---|
| A → B (rebound confirmed) | 20.5 (10–42.5) | 27 (14–49) |
| A → rebound high | 60.5 (26.5–127.5) | 55 (27–113) |
| B → revisit (C) | 17 (13–66.5) | 28 (12–62) |
| Revisit → break (D) | 18 (9–48.5) | 82 (37–142) |
| **B → break** | **79 (25.5–104.5)** | **128 (70–188)** |

After the rebound confirms, the rest of the sequence typically takes two hours or more. That is a large part of a
6.5-hour session, which is why the same-session failure rate depends so heavily on when the first touch happens
(Q10).

### Q4. Does the size of the initial rebound affect the probability of failure?

Yes. This is the clearest result in the study.

Zone broken by the session close, by rebound class (all zone interactions):

| Rebound class | Frozen | Looser |
|---|---|---|
| None (< 0.25 ATR) | 80.0% [50.0, 100] (n = 10) | 88.0% [81.1, 94.3] (n = 108) |
| Smaller (0.25 to < 1 ATR) | 69.0% [56.9, 81.0] (n = 58) | 63.8% [59.9, 68.1] (n = 542) |
| Meaningful (≥ 1 ATR) | 28.9% [13.5, 44.7] (n = 38) | 25.2% [20.9, 29.7] (n = 408) |

Within meaningful rebounds, by tercile of rebound size (looser, n = 136 per tercile):

| Rebound tercile (median size) | Same session | Same session, first touch before 12:00 ET | By next close |
|---|---|---|---|
| Low (1.28 ATR) | 35.3% [26.3, 44.2] | 52.0% [39.5, 64.5] (n = 75) | 71.3% [63.2, 79.0] |
| Mid (1.93 ATR) | 30.1% [22.8, 38.0] | 51.4% [39.7, 62.5] (n = 70) | 72.1% [64.4, 79.1] |
| High (3.51 ATR) | **10.3% [5.6, 15.6]** | **14.3% [8.2, 21.6]** (n = 98) | **44.1% [35.6, 53.0]** |

* **Frozen sample** (n = 13 / 12 / 13): 38.5% / 41.7% / 7.7% in the same session; 76.9% / 75.0% / 61.5% by the
  next close.
* **Slope:** −0.106 per SD of rebound size, looser (Holm p < 0.002); −0.159 per SD, frozen (Holm p = 0.02).

**Interpretation**
* *Time-left check.* Big rebounds take longer, which leaves less session in which to fail. That does not explain
  the effect: it holds when the first touch is before noon and at the next-session horizon. (Supplementary,
  post-hoc.)
* *Geometry.* The effect is at least partly geometric. A larger rebound leaves price further from the zone, so
  failure needs a larger reversal.
* *What it shows.* Large rebounds rarely fail. It does not show that harder-"defended" zones carry information
  beyond that distance.

### Q5. Do lower highs or higher lows add predictive value?

Both structures are defined causally at the revisit:
* a lower high before a demand-zone revisit;
* a higher low before a supply-zone revisit.

| | With lower high / higher low | Without |
|---|---|---|
| Looser: breaks after a revisit | 39.9% [32.0, 48.1] (n = 153) | 46.7% [34.8, 57.9] (n = 90) |
| Looser: 60-min move after the break | +0.36 ATR [+0.01, +0.70] (n = 44) | −0.29 [−0.65, +0.11] (n = 35) |
| Frozen: breaks after a revisit | 42.9% (n = 14) | 55.6% (n = 9) |
| Frozen: 60-min move after the break | +1.61 (n = 4) | −0.50 (n = 4) |

**Not established.**
* *Whether the zone breaks:* the structure makes a break slightly *less* likely, not more (clustered slope
  p = 0.39).
* *Continuation after the break:* breaks preceded by the structure moved further (slope +0.30 per SD, raw
  p = 0.03). That does not survive Holm across the 11 variables (p = 0.30), and it comes from the post-hoc sample.

It is recorded as a lead for a possible future preregistered test, not as a finding.

### Q6. How often does price continue significantly after the break?

Entry is the next 1-min open after the 5-min break close. Moves are in ATR.

| Horizon | Frozen | Looser |
|---|---|---|
| +15 min | +0.12 [−0.37, +0.68] (n = 9) | +0.09 [−0.12, +0.31] (n = 89) |
| +30 min | +0.10 [−0.90, +1.36] (n = 8) | +0.03 [−0.19, +0.29] (n = 86) |
| **+60 min** | **+0.71 [−0.39, +2.17] (n = 7)** | **+0.10 [−0.16, +0.40] (n = 75)** |
| +120 min | −0.03 [−2.15, +2.20] (n = 6) | +0.03 [−0.43, +0.51] (n = 48) |
| Session close | +0.40 [−0.92, +1.83] (n = 10) | +0.18 [−0.18, +0.55] (n = 97) |
| Next session's close | −0.68 [−3.88, +2.22] (n = 10) | −0.32 [−1.15, +0.56] (n = 95) |
| **Share moving > 0.5 ATR by +60 min** (corrected) | 42.9% [14.3, 85.7] (n = 7); matched random 36.4% | **32.0% [22.2, 42.3] (n = 75); matched random 27.8%** |

* About one break in three goes on to move half an ATR in its direction within an hour.
* Matched random entries do that about 28% of the time, so the break adds little.
* Sample sizes fall at longer horizons because late breaks have no full window.

### Q7. How much favourable and adverse movement occurs?

From 1-min highs and lows, in ATR:

| | Frozen (n = 10) | Looser (n = 97) |
|---|---|---|
| Max favourable excursion, 60 min | 1.47 [0.47, 2.88] | 1.04 [0.81, 1.31] |
| Max adverse excursion, 60 min | 0.66 [0.26, 1.13] | 0.90 [0.77, 1.05] |
| Max favourable excursion, to the close | 1.64 [0.63, 3.08] | 1.50 [1.18, 1.83] |
| Max adverse excursion, to the close | 1.17 [0.37, 2.19] | 1.28 [1.07, 1.52] |

**Against matched random entries** (from 1-min closes, 60 min, supplementary):
* the looser pattern's favourable / adverse excursion is 1.04 / 0.83;
* matched entries' is 0.71 / 0.71.

Breaks are followed by bigger swings in *both* directions: more volatility, not more direction.

**By direction:** bearish breaks are the most volatile (1.44 / 1.17 within 60 min); bullish breaks are calmer
(0.73 / 0.70).

### Q8. Is the sequence more predictive than matched controls?

No. 60-min move in the break direction, in ATR:

| Group (same engine) | Frozen | Looser |
|---|---|---|
| **Pattern: rejection → revisit → break** | +0.71 [−0.39, +2.17] (n = 7) | +0.10 [−0.16, +0.40] (n = 75) |
| C1/C4: break with no rebound | −0.56 [−1.21, −0.05] (n = 6) | −0.13 [−0.39, +0.12] (n = 78) |
| C2: smaller rebound, then break | −0.45 [−1.06, +0.17] (n = 26) | −0.05 [−0.20, +0.11] (n = 253) |
| C3: same sequence at ordinary swing levels | −0.17 [−0.44, +0.11] (n = 111) | same (does not depend on the zone definition) |
| C5: matched random entries | +0.18 [−0.07, +0.47] | −0.01 [−0.06, +0.04] |
| **Pattern minus C5 (paired)** | **+0.53 [−0.76, +2.18]** | **+0.11 [−0.14, +0.41]** |

Pattern minus C5 at other horizons (looser):

| Horizon | Difference |
|---|---|
| 30 min | +0.12 [−0.11, +0.40] |
| 120 min | +0.06 [−0.39, +0.53] |
| Session close | +0.24 [−0.19, +0.68] |

**How C5 is built**
* Each break is paired with 20 random entries in the same direction.
* They are matched on year, ATR tercile within the year, the sign of the prior 60-min move, and clock hour.
* The random pool covers 10:30–14:50 ET, so C5 pairs only breaks between 10:00 and 14:59. That is why n is 75 at
  every horizon.

**Reading the result**
* The pattern's point estimate sits above all four structural controls, which is the ordering the hypothesis
  predicts.
* The prespecified test, though, is the comparison with matched random entries, and its CI includes zero at every
  horizon.
* With 75 paired breaks, an incremental 60-min effect above about +0.4 ATR is ruled out; smaller effects remain
  possible.

![Mean move after the break vs controls, post-hoc looser zones](out_loose_posthoc/chart_continuation_paths.png)

### Q9. Is there a realistic trading strategy with positive net expectancy?

Not demonstrated.

**Cost and fill model**
* Costs: $4.50 round trip plus 1 tick of slippage per fill. Stress: $5.50 plus 2 ticks per fill.
* Pessimistic intrabar ordering (the stop is checked first). One trade per session.
* Figures are net points per trade.

**Looser (post-hoc)**

| Rule | n | Net pts/trade | Stress | R/trade | Win | Avg win / loss | PF | Max DD (pts) | Years > 0 |
|---|---|---|---|---|---|---|---|---|---|
| **T1**: 5-min break; stop beyond zone; 1.5R target; exit 15:55 | 91 | **+1.31 [−5.42, +8.23]** | +0.50 | +0.06 [−0.14, +0.27] | 50.5% | +28.4 / −26.4 | 1.10 | −309 | 2 of 5 |
| T2: 5-min break; no stop; exit +60 min | 90 | +3.75 [−1.76, +9.51] | +3.20 | — | 46.7% | +25.8 / −15.5 | 1.45 | −132 | 3 of 5 |
| T3: 15-min break; stop beyond zone; exit 15:55 | 77 | +4.10 [−5.06, +14.50] | +3.55 | +0.15 [−0.11, +0.43] | 49.4% | +37.7 / −28.6 | 1.28 | −204 | 3 of 5 |
| Matched random entries, T2 exit | 75 | −0.69 [−1.92, +0.58] | | | | | | | |

* **T1 by year:** 2017 −0.36 (9 trades), 2018 +11.75 (23), 2019 −0.67 (15), 2020 +1.47 (27), 2021 −10.42 (17).
* **T1 exits:** 39 time, 32 stop, 20 target.

**Frozen**

| Rule | n | Net pts/trade | Stress | Win | PF | Max DD (pts) | Years > 0 |
|---|---|---|---|---|---|---|---|
| T1 | 9 | +4.08 [−9.70, +18.11] | +3.73 | 66.7% | 1.51 | −31.5 | 3 (no trades in 2017; 2021 −1.98 over 5 trades) |
| T2 | 9 | +11.52 [−8.25, +37.11] | +10.98 | 66.7% | 2.63 | −31.2 | 4 of 4 with trades |
| T3 | 8 | +14.31 [−11.41, +46.25] | +13.76 | 62.5% | 2.68 | −34.5 | 4 of 4 with trades |
| Matched random entries, T2 exit | 7 | +3.83 [−2.08, +10.35] | | | | | |

**Reading the result**
* **Frequency:** about 23 T1 trades a year with the looser zones; about 2 with the frozen ones.
* **T2 and T3:** their point estimates are higher than T1's, but their CIs span zero. Choosing either now would be
  selection after seeing the results.
* **Stress costs** take about 0.3–0.8 points per trade.
* **Contract size:** costs are modelled at NQ rates. On micro contracts the commission per point is higher, which
  would lower every figure.

### Q10. Which market conditions, if any, improve the result?

Each of the 11 prespecified variables was analysed alone (clustered slope; Holm across the 11 within each outcome).

**Break by the session close** (looser, n = 408 rebounds):

| Variable | Slope per SD | Holm p | Reading |
|---|---|---|---|
| Rebound size | −0.106 | < 0.002 | Larger rebound, fewer failures (Q4) |
| Rebound duration | −0.132 | < 0.002 | Largely the same effect, plus session time used up |
| Hour of first touch | −0.160 | < 0.002 | Mostly mechanical (table below) |
| Zone width | +0.045 | 0.32 | Raw p = 0.04 only |
| Return speed | +0.049 | 0.81 | |
| ATR, trend, zone age, prior touches, approach distance, lower high | — | 1.00 | No effect |

The frozen sample (n = 38) agrees on rebound size (Holm p = 0.02) and rebound duration (Holm p < 0.002). Every other
variable there has Holm p = 1.00.

Failure by hour of first touch (looser; supplementary):

| First touch (ET) | n | Same session | By next close |
|---|---|---|---|
| 09:30–10:59 | 146 | 45.9% [37.2, 54.4] | 72.6% [64.6, 79.7] |
| 11:00–11:59 | 97 | 22.7% [14.9, 31.0] | 55.7% [45.0, 65.3] |
| 12:00–13:59 | 76 | 14.5% [6.8, 23.0] | 53.9% [41.6, 65.8] |
| 14:00–15:59 | 89 | 3.4% [0.0, 7.7] | 60.7% [48.9, 71.6] |

* Same-session failure collapses from 46% to 3% across the day, while next-close failure stays between 54% and 73%.
* The remaining gap points the way time-left predicts: an early touch has almost two sessions in which to fail, a
  late one about one.

**Continuation after the break** (60-min move, looser, n = 75): **nothing survives Holm.**

| Variable | Slope per SD | Raw p | Holm p |
|---|---|---|---|
| Return speed (faster return, weaker continuation) | −0.25 | 0.012 | 0.13 |
| Lower high / higher low (Q5) | +0.30 | 0.03 | 0.30 |
| Rebound size | +0.25 | 0.10 | 0.92 |
| The other 8 | — | ≥ 0.29 | 1.00 |

In the frozen sample, n = 7 is below the 20-event minimum, so these slopes were not estimated.

**Volatility regime** (ATR tercile within year), looser:

| ATR tercile | Rebounds | Same-session break | 60-min move after break |
|---|---|---|---|
| Low | 137 | 28.5% | +0.24 |
| Mid | 131 | 29.0% | −0.10 |
| High | 140 | 18.6% | +0.20 |

No consistent pattern (frozen: 38.9% / 33.3% / 9.1% breaks, n = 18 / 9 / 11).

**Direction (looser)**

| | Bearish (demand zone fails) | Bullish (supply zone fails) |
|---|---|---|
| Primary breaks | 43 | 55 |
| 60-min move | −0.00 [−0.56, +0.59] (n = 33) | +0.19 [−0.03, +0.38] (n = 42) |
| Move to the close | +0.26 [−0.39, +0.93] | +0.13 [−0.26, +0.49] |
| Move to the next close | −1.44 [−2.81, +0.06] | +0.52 [−0.55, +1.57] |
| T1 net pts/trade | +7.88 [−2.63, +18.08] (n = 38) | −3.39 [−11.97, +5.25] (n = 53) |

* The two metrics disagree on which side is better, so there is no robust directional asymmetry.
* Next-close moves favour longs, consistent with NQ's 2017–2021 uptrend.

**By year**

| Year | Rebounds | Same-session break | Breaks | 60-min move | T1 net pts/trade |
|---|---|---|---|---|---|
| 2017 (from April) | 51 | 21.6% | 11 | −0.34 | −0.36 |
| 2018 | 102 | 27.5% | 27 | −0.00 | +11.75 |
| 2019 | 83 | 19.3% | 15 | +0.19 | −0.67 |
| 2020 | 89 | 31.5% | 28 | +0.31 | +1.47 |
| 2021 | 83 | 24.1% | 17 | +0.13 | −10.42 |

Looser variant shown. In the frozen sample, breaks were 0 / 2 / 1 / 2 / 5 in 2017–2021.

### Rebound threshold R: prespecified sensitivity

| R (ATR) | Rebounds | Same-session break | Breaks | 60-min move | T1 net pts/trade |
|---|---|---|---|---|---|
| Looser, 0.5 | 632 | 34.5% [30.3, 38.5] | 205 | −0.02 [−0.18, +0.16] (n = 161) | −2.11 [−6.97, +2.96] (n = 189) |
| **Looser, 1.0 (primary)** | 408 | 25.2% [20.9, 29.7] | 98 | +0.10 [−0.16, +0.40] (n = 75) | +1.31 [−5.42, +8.23] (n = 91) |
| Looser, 1.5 | 272 | 20.6% [15.7, 25.8] | 55 | +0.15 [−0.20, +0.49] (n = 41) | +4.57 [−5.04, +14.58] (n = 50) |
| Frozen, 0.5 | 60 | 38.3% [25.4, 51.6] | 20 | +0.02 [−0.86, +1.07] (n = 14) | +2.27 [−7.48, +11.95] (n = 18) |
| Frozen, 1.5 | 26 | 23.1% [7.7, 38.5] | 6 | +1.37 [+0.38, +3.08] (n = 5) | +16.88 [+6.38, +26.82] (n = 5) |

**Do not read the frozen R = 1.5 row as an edge.**
* It is one of many sensitivity cells, and it rests on 5 trades in 5 sessions. A bootstrap over 5 clusters
  understates uncertainty.
* The adequately sized looser sample at R = 1.5 shows +4.57 points with a CI spanning zero.
* Expectancy drifts upward with R, but it is not significant at any R.

## 4. Classification (frozen rule, `SDZ_PREREG.md` §8)

| Criterion for PROMISING | Frozen | Looser (post-hoc) |
|---|---|---|
| T1 net > 0 with CI excluding 0 | No: +4.08 [−9.70, +18.11] | No: +1.31 [−5.42, +8.23] |
| Continuation beats C5 with CI excluding 0 | No: +0.53 [−0.76, +2.18] | No: +0.11 [−0.14, +0.41] |
| Positive in ≥ 3 of 5 years (T1) | Yes: 3 (only 9 trades) | No: 2 |

* The frozen rule assigns **NO INCREMENTAL EDGE** when continuation is not distinguishable from control 5. That
  holds at every horizon (30 and 60 min, 120 min, close), so the verdict does not depend on which horizon is chosen.
* For the frozen definition the honest reading is "too rare to tell", because a large effect is also inside its CI.
* The looser sample is adequately sized, and it is the one that shows the pattern behaving like ordinary matched
  price action.

**Multiplicity ledger.** The research ledger gains two exploratory entries, SDZ-PRIMARY and SDZ-LOOSE-POSTHOC (37 → 39
tested). Neither has a CI excluding zero on its primary endpoints, so neither comes near the ledger's first Holm step
(p ≤ 0.05 / 39 ≈ 0.0013).

## 5. Limitations

* **The screenshots arrived after the results** and show a version this study did not test (§8). The zone and the
  sequence here are one reasonable objective reading of the written brief. A different zone definition (for example consolidation-base zones or multi-candle origins) could behave
  differently. Only one was tested, as the brief required.
* **Already-explored data.** DEV 2017–2021 has been used by many Aurum studies, so even a positive result here would
  only have justified validation.
* **Post-hoc elements.**
  * The looser variant, the supplementary analyses and the charts were all chosen after seeing results.
  * The lower-high and return-speed hints come from the post-hoc sample.
* **RTH only.** Globex bars are not used.
  * The next-session horizon treats an overnight trade beyond the zone as a break.
  * Zones carried overnight are invalidated only by the overnight range.
* **Cost model.** Fixed per-fill slippage on 1-min bars, not bid/ask. One trade per session.
* **Regime labels and C5 matching** use within-year ATR terciles computed from the whole year. That is fine for
  description, but it would not be available in real time.
* **Next-close horizon.** Non-contiguous next sessions count as "not broken" (a slight lower bound).

## 6. Recommendation

Close SDZ as **NO INCREMENTAL EDGE** and do not spend VAL (2022–2023) confirmation data on it.

* The only lead is that a lower high / higher low before the revisit goes with a larger post-break move (raw
  p = 0.03, Holm 0.30, post-hoc sample).
* It would need its own preregistration on unexplored data, and its prior is weak. I do not recommend pursuing it
  now.

## 7. Files

Each of `out/` (frozen) and `out_loose_posthoc/` (post-hoc) holds the following.

**Event data**

| File | Contents |
|---|---|
| `interactions_all.csv` | One row per zone or swing-level interaction (frozen: 3,733 rows; looser: 4,685; 3,627 of each are swing levels). Zone fields; event minutes A, B, Cv, D_wick, D_1m, D_5m, D_15m (−1 = none); rebound and condition variables; next-session fields; continuation and excursions for breaks |
| `primary_breaks.csv` | De-duplicated primary breaks (10 / 98) with continuation |
| `matched_controls.csv` | Per-break means of the 20 matched random entries (`ctrl_*`) beside the event values (`evt_*`) |
| `trades_T1.csv`, `trades_T2.csv`, `trades_T3.csv` and `_stress` versions | One row per trade: entry, exit, net points, R, exit reason |

**Summary statistics**

| File | Contents |
|---|---|
| `sdz_results.json` | All primary statistics |
| `supp.json` | Supplementary, post-hoc statistics |
| `../out_log.txt`, `../out_loose_log.txt` | Run logs |

**Charts**

| File | Contents |
|---|---|
| `chart_q1_by_rebound.png` | Same-session failure by rebound class |
| `chart_continuation_paths.png` | Mean path after the break vs matched random entries and swing levels, with a session-clustered band |
| `chart_examples.png` | First chronological example of each outcome, chosen by rule |

## 8. Addendum: the reference screenshots (received after the results)

The three screenshots arrived after this report was written. They are saved in `reference_screenshots/`.

**Context**
* TradingView, "US 100 Cash CFD" (a 23-hour index CFD), 15-min chart.
* Prices of about 29,000–29,800 put the example in late 2026, inside Aurum's locked 2024–2026 holdout. It was not
  looked up in any data and plays no part in any test.
* All levels below are approximate readings from phone screenshots. The chart's time zone is not shown; the gaps in
  the time axis suggest UK time.

**What the screenshots show**
1. **Zone:** a hand-drawn demand zone ("15 minute orders lying here") at about 29,355–29,415, at the base of a sharp
   rally from about 29,350 to 29,700. It was drawn about a day and a half before price came back.
2. **Touch (A):** price fell back into the zone overnight and wicked about 20 points below it.
3. **Rebound (B):** a rally of about 200–250 points within a few hours, still overnight.
4. **Return (C):** a drift lower for most of the next day with lower highs (the drawn yellow trendline), under an
   indicator-drawn supply zone.
5. **Break (D):** the first push below the zone (a wick to about 29,260) failed, and price rallied back to about
   29,520, above the zone. After a second decline came a drop of about 450–500 points in one or two 15-min bars,
   which appears to have been after the 16:00 ET cash close. The fall continued into the next day.

**How it differs from what was tested**

| Feature | Screenshots | SDZ as tested |
|---|---|---|
| Trading hours | 23-hour; touch, rebound and final drop outside regular hours | 09:30–16:00 ET only; overnight bars not used |
| Zone age at the touch | About 1.5 days | At most to the end of the session after creation |
| Wick through the zone | Zone still treated as valid | A carried zone dies on any overnight trade beyond its far edge |
| Zone construction | Drawn by hand around a multi-candle base | One origin candle, wick to wick, width ≤ 1 ATR (≤ 1.5 post-hoc) |
| Timescale, touch to payoff | About a day | Rebound to break: median 79–128 minutes, same session |
| Breaks | First break failed; the second ran | First 5-min close beyond the zone; one trade per zone |

**Consequences**
* SDZ could not have detected this example even in principle:
  * the zone would have expired;
  * the overnight wick would have invalidated it;
  * the touch and rebound fall outside the bars it uses.
* **The NO INCREMENTAL EDGE verdict covers the regular-hours, same-session version tested here. It does not cover
  the overnight, multi-day pattern in the screenshots.**
* On the example's own path, a T1-style trade would probably have been stopped out on the first break before the
  large drop: its stop sits just above the zone, and price returned to about 29,520.
* A drop of about 450 points in one or two 15-min bars, just after the cash close, has the size of a reaction to
  scheduled news such as earnings. A single example cannot separate the pattern from the news.

**Feasibility of a faithful test**
* The held DEV Databento file has full Globex 1-min bars: 2017-04-02 18:00 ET to 2021-12-31 16:59 ET, 1.64 million
  bars.
* An overnight, multi-day version can therefore be tested on DEV at $0 without touching VAL or the holdout.
* It has not been run. That decision is left to review.
