# R1 Round-Number Asymmetry: Stage 0 Report (outcome-blind; 2026-11-17)

**Authority.** Owner message "AURUM — R1 ROUND-NUMBER ASYMMETRY STAGE 0" (design-only feasibility).

**What was done.**
1. The definitions were frozen in `R1_STAGE0_DESIGN.md` together with `r1_events.py` and 9 synthetic tests (commit dd37a33) **before any NQ data was read**.
2. Structural counting was run once per script:
   * `r1_stage0.py` → `r1_stage0.json`, `r1_stage0_events.parquet`
   * `r1_stage0_supplement.py` → `r1_stage0_supplement.json`

**What was not done.**
* **No post-completion return was computed**, in any form.
* No VAL or holdout data was used (all inputs are ≤ 2021-12-31).
* No purchase was made. Cost: $0.

**Recommendation: NO-GO for Stage 1** (§11). The decisive finding is in §4: in 2017–2021 the placebo levels are not a valid control.

---

## 1. Literature: what is established vs what we propose

| Claim | Status |
|---|---|
| FX stop-loss and take-profit orders cluster at round numbers; take-profits sit **at** round numbers and stop-losses **just beyond** them | **Direct empirical finding.** One bank's order book, 1999–2000 (Osler 2003, *JF* 58(5):1791–1819; NY Fed SR 125) |
| FX trends accelerate when rates reach stop clusters; the stop response is larger and longer than the take-profit response; it lasts hours, not days | **Direct empirical finding**, FX only (Osler 2005, *JIMF*; NY Fed SR 150) |
| Limit orders cluster at round prices in equities | Direct findings for individual stocks; not futures |
| NQ futures stops cluster beyond 100-point levels and take-profits at them | **Not established. Our hypothesis.** No verified NQ/ES evidence was found |
| Price after crossings / touches of 100-point NQ levels differs from placebo levels | **Our testable implication.** It is not a mechanism test (§10) |

Verification was at abstract / working-paper level. The full papers (afajof.org, JIMF) are not reachable from this environment.

## 2. Level grid (frozen before outcomes)

* **L = 100·k on the traded contract's futures price.** No other spacing was introduced.
* Placebo grids are 100·k + offset, where the offset is drawn from {10–20, 30–40, 60–70, 80–90} (5 per session, seed = date).

## 3. Event definitions, repeated interactions and data

The causal rules are in `R1_STAGE0_DESIGN.md` §2 and `r1_events.py`: armed at ≥ A = 1.0u; touch; penetration ≥ 1 tick; CROSS = a 1-minute close ≥ 1 tick beyond L; rejection = low ≤ L − 0.5u before a cross; timeout 60 min; completion by 15:29; and re-arming required before a new event. The 9 synthetic tests pass.

**Data used.**

| Segment | Source | RTH sessions used |
|---|---|---|
| 2010-06 → 2016-12 | CME calendar front from the NQ.FUT all-outrights file (one contract per trading day) | 1,591 |
| 2017-04 → 2021-12 | CME NQ.c.0 | 1,163 |

Excluded:
* 106 sessions had fewer than 380 RTH bars (half-days and gaps).
* No 2017–2021 session had an intra-session contract change.
* 20 sessions lacked 20 prior sessions for u.

The volatility unit u (median 30-minute RTH range over the 20 prior sessions) changed greatly over time:

| Year | 2010 | 2012 | 2014 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|---|---|---|---|
| median u (points) | 6.3 | 7.5 | 8.5 | 11.3 | 10.0 | 20.5 | 19.3 | 43.0 | 39.0 |
| 100 points in u | 16 | 13 | 12 | 9 | 10 | 4.9 | 5.2 | **2.3** | **2.6** |

### Event counts (real 100-point grid)

| | 2010–2016 | 2017–2021 | All |
|---|---|---|---|
| Events | 1,016 | 2,582 | 3,598 |
| Unresolved (excluded) | 84 (8.3%) | 272 (10.5%) | 356 (9.9%) |
| **Resolved** | **932** | **2,310** | **3,242** |
| CROSS | 683 | 1,794 | 2,477 |
| Failed crossing (reject, penetrated) | 190 | 446 | 636 |
| Pure touch (reject, no penetration) | 59 | 70 | 129 |
| Up / down approaches | 455 / 477 | 1,161 / 1,149 | 1,616 / 1,626 |
| Event days | 530 | 838 | 1,368 |
| Events per event day (mean) | 1.76 | 2.76 | 2.37 |
| Repeat at the same (level, direction, day) | 26% | 29% | 28% |
| Within 0.5u of the prior-day RTH high/low | 20.4% | 17.9% | 18.6% |

Real resolved events by year:

| Year | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Events | 45 | 148 | 81 | 83 | 148 | 228 | 199 | 155 | 382 | 302 | 755 | 716 |

**45% of all events fall in 2020–2021.**

The placebo grids (5 per session) gave 18,231 events, or 3,646 per grid. That is the same frequency as the real grid (3,598). Touch frequency is a structural count, not an outcome.

**Repeated interactions.** Each repeat requires re-arming (a move ≥ 1u away). Dependence is handled by day clustering.
* First-interaction-only subset: 2,327 events (1,786 CROSS, 451 failed, 90 pure touch).
* Event-day distribution: 609 days have 1 event and 348 have 2. The tail reaches 26 events per day (2020).

## 4. Placebo matching and the decisive defect

Real and placebo events share distance from price, direction, time of day, volatility tercile and regime (strata).
* 95% of real events fall in strata with ≥ 20 placebo events (227 strata).
* Prior-day high/low coincidence is similar: 18.6% real vs 16.8% placebo.

**The placebo is not independent of the real level once u is large.**

| | 2010–2016 | 2017–2021 |
|---|---|---|
| Median distance of a placebo level to the nearest round level, in u | 2.43 | **0.74** |
| Placebo level closer than D = 0.5u to a round level | 0.3% | **32%** |
| Placebo level closer than A = 1.0u | 7.8% | **69%** |
| Placebo event within ±30 min of a real event the same session | 15% | **60%** (2020: 71%; 2021: 71%) |

**Why this is decisive.** The grid is fixed at 100 points, but by 2020 a 100-point gap is only about 2.3u. Every placebo offset (10–90 points) then lies within about 1u of a round level. So a "placebo" crossing is usually the same price episode as a real round-level crossing, observed a few points away.
* Any true round-number effect leaks into the placebo mean.
* This biases the DiD **toward zero**: by roughly the overlap share, so about 60–70% in the segment holding 71% of the events.
* It also makes real and placebo outcomes strongly dependent.

**What a repair would require.**
* Moving the placebo further away is impossible: the largest possible distance from a round level is 50 points, about 1.2u in 2020.
* Restricting to "clean" placebos (≥ 1u from round and no real event within ±30 min) leaves 5,977 events. Only 201 (2020) and 243 (2021) remain, and those come from the calmest sessions. So the clean pool is **no longer volatility-matched** to the real events, which cluster in the high-u sessions.
* The only structural fixes change the level spacing (for example a volatility-scaled grid). The mandate forbids that.

**The 2010–2016 segment is clean** (0.3% / 7.8% / 15%).

## 5. Effective independent events and power (outcome-blind)

Inputs:
* Unconditional s.d. of non-overlapping 30-minute RTH log returns: pooled 25.4 bp; **event-weighted by year 28.9 bp** (2020: 39.9 bp; 2013: 17.0 bp). Excess kurtosis is 14.
* Design effect = 1 + (m − 1)·ICC with m = 2.37 events per event day. ICC is a scenario input of 0.05 or 0.20, because the true ICC needs outcomes.
* The placebo variance factor is 1 + 1/k, with k = 5 independent grids (frozen assumption) or k = 1 (realistic under the §4 overlap).
* Effective independent count = n / deff: about 3,030 (ICC 0.05) to 2,540 (ICC 0.20) of 3,242. Contamination additionally shrinks the effective placebo independence.

| Scenario | SE(DiD) | MDE(DiD), 80% power, α = 0.05 one-sided | MDE S1 (cross, Holm) | MDE S2 (reject, Holm) |
|---|---|---|---|---|
| Full sample, ICC 0.05, k = 5 | 1.35 bp | **3.4 bp** | 2.0 bp | 3.6 bp |
| Full sample, ICC 0.20, k = 5 | 1.48 bp | 3.7 bp | 2.2 bp | 4.0 bp |
| Full sample, ICC 0.20, k = 1 | 1.90 bp | 4.7 bp | 2.9 bp | 5.1 bp |
| **2010–2016 only** (clean), ICC 0.05–0.20, k = 5 | 1.96–2.07 bp | **4.9–5.1 bp** | 3.1–3.3 bp | 5.2–5.5 bp |

**These full-sample MDEs ignore the §4 attenuation.** With 60–70% leakage in 2017–2021, the true round-number effect would have to be roughly 1.5–2× the tabled MDE to be detected.

**Power of the DiD at an effect equal to the base cost:**
* full sample (median cost 1.30 bp): 0.26–0.30;
* 2010–2016 only (cost 2.50 bp): 0.33–0.36.

## 6. Economic break-even hurdle

Costs per round trip: 0.725 pt fee/spread plus 1 tick of cascade slippage = 0.975 pt base, and 1.55 pt stress. Converted at each real event's reference price:

| | Median | p10–p90 | 2010–2016 median | 2017–2021 median | Event-weighted mean |
|---|---|---|---|---|---|
| Base | 1.30 bp | 0.66–3.15 | **2.50** | 1.03 | 1.60 |
| Stress | 2.07 bp | 1.05–5.01 | 3.97 | 1.63 | — |

**Gross effect needed for an 80%-powered ECONOMIC verdict** (Holm m = 4; net > 0 at the base cost):
* continuation after crossings ≥ **3.4–3.6 bp** per 30-minute trade (full sample);
* reversal after rejections ≥ **4.9–5.2 bp**;
* 2010–2016 alone: continuation ≥ **5.4–5.5 bp**.

Aurum's previous breakout and failed-breakout families found no economically positive 30-minute effect at any other level type (§9). A level-specific increment of that size would be large.

## 7. Confounders

| Confounder | Control in the frozen design | Residual concern |
|---|---|---|
| Generic breakout momentum / failed-breakout reversal | Placebo levels with identical rules (DiD) | **Broken in 2017–2021** (§4) |
| Distance from price | A = 1.0u arming, the same for real and placebo | — |
| Time of day | Completion-hour stratum | — |
| Volatility | u-ratio tercile stratum; u-scaled A/D | The **grid-to-volatility ratio** varies from 16u to 2.3u across years. The "round level" is not a stationary object, and the 2020–21 regime dominates the count |
| Market regime | Sign of the trailing 20-session return | Coarse |
| Direction | Stratum; up and down are balanced (1,616 / 1,626) | — |
| Coincident structural levels (prior-day high/low) | Descriptive; 18.6% real vs 16.8% placebo | Small imbalance; secondary to §4 |
| Options strikes (NDX/QQQ strike hedging or pinning at round index levels) | None | An alternative non-stop mechanism. The futures–index basis (tens of points) partly separates futures-round from index-round levels, but testing it would need an index-price grid, which is a new reference and is not introduced |
| Futures price vs index | The grid is on the futures price (what NQ traders see) | Index-level placement is untested |
| Contract rolls | One contract per session; state resets each session | — |

## 8. Can the held data separate round-number effects from breakout, reversal and momentum?

* **2010–2016: yes in principle.** The placebo is clean. But it is underpowered (§5) relative to its 2.5 bp cost.
* **2017–2021: no.** It holds 71% of the events, and its placebo is contaminated by the real grid (§4).
* The frozen verdict rule SUPPORTED_LEVEL_SPECIFIC requires the same sign in both segments, so it **cannot be satisfied credibly**.
* Price data cannot separate a stop-cascade mechanism from other round-number mechanisms (§10).

## 9. Overlap with previously rejected Aurum research

| Prior test | Overlap with R1 |
|---|---|
| Model A A1/A3/A4, AV2-S/SD, BV2-PD, Model B, SDZ (sweeps, failed auctions, breakouts at PD/ON/VA/60-min extremes; NEG) | **Same trade family**: continuation after a break and reversal after a failed break. R1 changes only the **level class**. A null R1 would be consistent with these; a positive R1 must beat the placebo, not merely be positive |
| S1 ORB / S2 (breakout continuation; NEG / INC, economically nil) | Same continuation channel |
| ONZ P2 (second break; NEG) | Same channel |
| H-XI-1 SMT (previous-hour extreme with ES; COST_EXCLUDED) | Breaks of extremes; different level class |
| E-ECON-0 / F2 (stop-cascade order flow ≤ 60 s; economically non-viable) | **The same mechanism at shorter horizons.** It showed that the economics of cascades fail at ≤ 60 s. R1 moves to 30 min, where Osler finds the effect persists |
| C1 / EX1 / VE-R3 conditioning; FOMC, H-REB-1 | No level overlap. The volatility/regime strata are the same machinery |
| MMF / M-R2 (2010–2016 used) | 2010–2016 was used for hourly momentum and forecasting, not round levels. It is not un-blinded for this hypothesis, but it is not pristine |

**Genuinely new:** only the round-number level class. **Program-wide caution:** separate Holm families do not control Aurum's overall false-discovery rate across the roughly 20 independent families tested so far.

## 10. Evidence needed for the stop-clustering mechanism (beyond a price effect)

A positive price DiD would show only that round levels behave differently. It would not show that stops are the reason; round-number attention, resting limit orders and option-strike hedging all predict level-specific behaviour.

The mechanism needs:
1. **A stop-trigger footprint.** A burst of aggressor-side market volume in the crossing direction starting just **beyond** L (a few ticks), larger than at placebo levels. This requires tick trades with an aggressor flag or MBO (Databento trades/mbo). For 2010–2021 these are **not held** (only 20 un-blinded mbp-1 sessions, which are descriptive only). They are paid.
2. **A take-profit footprint.** Resting depth (mbp-10/mbo) concentrated **at** L, versus placebo levels, before the touch. Not held; paid. Note that CME does not display stop orders before they trigger, so stops can only be seen through their execution footprint.
3. **The spatial asymmetry.** Acceleration begins after penetration by a few ticks (stops beyond the level) while reversal occurs at L itself (take-profits at the level). This needs tick-level timing; 1-minute bars blur it.
4. **The duration asymmetry** (stop response longer than take-profit response). Measurable in Stage 1 price data, but not unique to stops.
5. **A dose-response in "roundness".** This would need other spacings, which the mandate excludes; it is listed only as what the evidence would require.

**Conclusion:** the held data can at most test the price implication, not the mechanism.

## 11. GO/NO-GO

**NO-GO for Stage 1 as frozen.**

1. **The control is invalid for 71% of the events.** In 2017–2021, 69% of placebo levels lie within 1u of a round level, and 60% of placebo events coincide with a real event. The DiD is biased toward zero and dependent. The only repairs change the spacing (prohibited) or break the volatility matching.
2. **The defect-free subset is underpowered.** For 2010–2016 alone, the MDE is about 4.9–5.1 bp against a 2.5 bp cost; power at cost is about 0.35; and an economic verdict needs a gross continuation of at least 5.4 bp. The frozen verdict's two-segment replication cannot be met.
3. **Even ignoring the defect, the economic hurdle is high.** A gross effect of at least 3.4 bp (continuation) or 4.9 bp (reversal) per trade is needed, in a trade family where Aurum's other level classes produced nothing.
4. **The mechanism cannot be identified** without paid order-level data.

The frozen proposal is recorded in `R1_STAGE1_PROPOSAL.md` so the owner can see exactly what would be run and what would have to change. It is **not recommended**. A positive result would never be permission to trade or purchase.

**Status: STOPPED. Awaiting separate authorization.**
