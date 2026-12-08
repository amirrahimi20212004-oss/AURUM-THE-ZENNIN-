# Trapped Positioning Intelligence (TPI): Mechanism, Data and Overlap Audit (2026-11-17)

**Authority.** Owner message "AURUM — TRAPPED POSITIONING INTELLIGENCE (TPI)". Audit and design only, $0.

**What was not done.** No backtest, no forward-return analysis, no purchase, no protected data, no frozen experiment
touched.

**Status of the hypothesis.** Forced exits creating exploitable moves is a **research hypothesis, not an edge**.

**Key constraint (it governs everything below).** **Stop orders are not observable.** CME stop orders are held by the
exchange until triggered and never appear in market data. Retail and discretionary stops are not visible either. All
"trapped positioning" is **inferred**. The only *observable* footprint of a forced exit is what happens when it
executes: a burst of same-direction **aggressive** volume, book depletion and price acceleration. That is visible only
in trade-level, aggressor-signed data.

## 1. Mechanism map

| Group | Likely entry (inferred) | Thesis invalidated when | Plausible stop location (inferred) | Forced exit creates | Observable footprint if it occurs |
|---|---|---|---|---|---|
| 1. Upside breakout buyers | Buy as price trades above a salient level (prior-day / overnight high, range top, OR high, round number) | Price falls back below the level and fails to hold | Below the broken level, the breakout bar's low, the range midpoint (cf. S1's OR-mid stop) or a round number below | **Selling** (stop = sell market) | Aggressive-sell burst on re-entry below the level; bid depletion; acceleration down |
| 2. Downside breakout sellers | Sell below a salient low | Price recovers above the level | Above the broken low or the breakdown bar's high | **Buying** | Aggressive-buy burst; ask depletion; acceleration up |
| 3. Failed-breakout reversal sellers | Fade the upside break after reclaim (Aurum Model A shorts) | Price makes a new high beyond the failed-break extreme | Just above the sweep high | **Buying** (short covering) | Buy burst through the sweep high: a *second* break |
| 4. Failed-breakdown reversal buyers | Buy the reclaim of a swept low | New low beyond the sweep low | Just below the sweep low | **Selling** | Sell burst through the sweep low |
| 5. Pullback buyers / sellers | Buy a retracement to a moving average, VWAP or level in an uptrend (sell the mirror) | Retracement extends beyond the level or trend structure breaks (lower low) | Below the pullback low, a swing low or a round number | Selling (buyers) / buying (sellers) | Burst through the swing extreme |

**Observable vs inferred.**
* **Observable:** prices, highs/lows, volume, level breaches and reclaims. Where held, also trade aggressor side, the
  top-of-book and spread.
* **Inferred:** who entered, where their stops are, whether exits were forced, and their size.

**Literature on stop location.** The only direct order-level evidence that applies here is Osler (2003, *Journal of
Finance*; 2005, *Journal of International Money and Finance*; FX dealer order books; to verify):
* take-profit orders cluster **at** round numbers;
* stop-loss orders cluster **just beyond** round numbers;
* consistent with trend reversal at round numbers and acceleration after they are crossed ("price cascades").

No comparable public evidence exists for NQ futures.

## 2. Existing data suitability

| Need | Held | Coverage | Suitable for |
|---|---|---|---|
| Price, volume, intraday highs/lows | **Yes**: CME NQ.FUT 1m (all outrights) 2010-06 → 2016-12; CME NQ.c.0 1m 2017-04 → 2021-12; LSE NQ 1m 2017-04 → 2026 (**2022+ protected**); LSE ES 1m 2017-04 → 2021-12 | Full | Price-only level-event studies |
| Bid/ask | **Partial**: CME mbp-1 for 20 full Stage-A sessions (2017–2021) + 597 event-window pieces (BV2-VA touches, about 2% of DEV RTH); QQQ option snapshots (irrelevant) | Sparse and **event-selected** | Mechanism spot-checks only |
| Order-book depth | Top of book only (mbp-1); no mbp-10 / MBO | Same windows | Book-depletion check at the touch |
| Trade-level aggressor side | CME mbp-1 trades (reliable side) for the same windows; LSE ticks (40 files) **not usable** for signing (OF-F0: < 90% agreement) | 20 sessions + windows | Stop-burst detection, very limited sample |
| Historical liquidity | Spreads in mbp-1 windows; 1m volume everywhere | Partial | Cost modelling |
| Positioning (aggregate) | None held. **Free:** CFTC Traders in Financial Futures (weekly, by trader type, point in time: as-of Tuesday, released Friday) | Weekly | Multi-day crowding only, not intraday stops |
| Stop orders | **Unobtainable** (not disseminated) | — | — |

**Paid, not requested** (from earlier quotes):
* full-DEV mbp-1 about $53.5 (or about $16 for 300 stratified sessions);
* full-DEV bbo-1m about $2.25;
* independent 2010–2016 trade-level data would also be paid.

**No free source of CME trade-level aggressor data exists.**

## 3. Research overlap assessment

| TPI hypothesis | Prior Aurum test(s) | Overlap | Status |
|---|---|---|---|
| A. Failed upside breakout → reversal (trapped breakout buyers sell) | Model A **A1/A4** (sweep of PD/ON high and reclaim), **AV2-S/SD** (short-only sweeps), **BV2-PD** (failed auction at the prior-day high/low), Model B **B-A … F** (60-min extreme / VA failures), **SDZ**, **H-XI SMT** (previous-hour extreme with ES) | **Same mechanism** at every level type Aurum used | **NEG** (adequately powered: random-entry-equivalent; Model B worse than random) |
| B. Failed downside breakout → reversal | The long side of the same families | Same | **NEG** |
| C. Failed breakout → stop-driven continuation (trapped faders covered) | **ONZ P2** (second break after a reclaimed first break), **A3** (breakout), **S1 ORB** (breakout continuation), **AV2** | Same | **NEG / INC (economically nil)** |
| D. Failed breakdown → stop-driven continuation | Same, long/short mirror | Same | **NEG** |
| Short-horizon stop-cascade continuation (any breach) | **E-ECON-0** (60-s OFI: decisively non-viable, bound 0.0067 vs a 0.104 break-even); **F2** (extreme 1-s sweeps; designed, closed untested because of the same cost/latency hurdle) | Same economic channel | **NEG (economically)** at ≤ 60 s |
| E. Stop concentration around structural levels | Never measured. Aurum only traded *outcomes* at levels, never the *flow mechanism* | **New** (mechanism measurement) | **NT** |
| F. Trapped positioning × regimes | C1 / C1-EXPL (≈ 200 conditions incl. volatility, trend, drawdown), EX1 regime selectors, VE-R3 | Same conditioning machinery | **NEG** |
| R. Round-number stop/take-profit asymmetry | **Never** (no round-number level anywhere in Aurum) | **New level class, with external order-level evidence about where orders sit** | **NT** |
| P. Multi-day crowded-positioning squeeze (CFTC leveraged-fund net positions vs adverse moves) | Never | New (horizon and data) | **NT** |

**Conclusion.** A–D and F are the **same forced-exit stories already embedded in Aurum's rejected families**. Re-testing
them under the TPI label would be repackaging. **Genuinely new:** E (mechanism measurement), R (round-number
asymmetry) and P (weekly positioning squeeze).

## 4. Phase 4: separating the causal stories

| Story | Distinguishing prediction |
|---|---|
| Failed breakout merely predicts reversal | Reversal at **any** level type equally, including **placebo levels** (random prices, same distance from price) |
| Failed breakout creates trapped positions | The reversal (or acceleration) is **larger at levels where stops plausibly cluster** (salient or round numbers) than at placebo levels, holding volatility and distance constant |
| A trapped-position event produces forced selling | **At breach time:** an aggressive-volume burst *in the breach direction*, concentrated in seconds, plus depletion of the opposite book side, beyond what placebo-level breaches show. **Afterwards:** partial reversal once the cascade exhausts (Osler: cascades are temporary) |
| Ordinary momentum or volatility | Continuation that is **equally present** after placebo-level crossings and scales with volatility, not with level salience |

**Minimum evidence for the forced-exit mechanism** (all three needed):
1. Level-specific: salient or round levels ≠ placebo levels.
2. Direction-specific asymmetry: the touch-without-cross response differs from the cross response, in the direction
   the order-type theory predicts.
3. A **flow footprint** at the breach: aggressor-signed. Price correlation alone cannot establish forced exits.

## 5. Economic validation design (if ever approved)

**Gross before net.** First measure a gross conditional move net of the placebo-level move, then subtract realistic
costs. Never assume that a trapped trader's loss is the counterparty's gain: a losing stop fills against liquidity
providers and other aggressors.

**Execution realism.**
* The entry is a stop-type market order at breach (aggressive). Slippage *during* a cascade is adverse by
  construction: fills occur *into* the move. **Model it with an extra 1–2 ticks** over the Aurum base (0.725 pt),
  with stress 1.30 pt + 1 tick.
* Horizon ≥ 5 minutes. E-ECON-0 showed that ≤ 60-s horizons require ρ ≥ 0.10 to break even; at 5–30 minutes the
  required ρ is about 0.04–0.06.

**Outcome-blind feasibility gate first:** event counts, placebo construction, and the cost hurdle in information
coefficient units.

**Independence.**
* **2010–2016 CME NQ.FUT** (held, unseen for any level-event hypothesis) is the independent test set for a
  price-only hypothesis.
* 2017–2021 is development data (explored).
* 2022+ is protected.

## 6. Falsifiable hypotheses (for the genuinely new directions)

| ID | Hypothesis | Falsified if |
|---|---|---|
| **R1 Round-number asymmetry (price only)** | (a) After NQ **trades through** a 100-point multiple (crossing confirmed by a 1-minute close beyond it), the move continues in the crossing direction over the next 5–30 min more than after crossings of **placebo levels** (non-round levels at matched distance and time). (b) After a **touch without crossing**, price reverses more than at placebo levels | Cross−placebo and touch−placebo differences ≤ 0, or of the *same* sign (generic momentum/reversal, not the order-type asymmetry); or effects equal at 100-pt and placebo levels |
| **E1-TPI Breach-flow footprint (mechanism only)** | At breaches of salient levels (prior-day high/low, round numbers), aggressor-signed volume in the breach direction in the first 5–30 s exceeds that at placebo-level breaches | No excess over placebo; or the excess appears equally at placebo levels |
| **P1 Positioning squeeze (multi-day)** | When CFTC leveraged-fund net NQ positioning is extreme (point-in-time z-score) and price moves against it, subsequent multi-day returns continue in the squeeze direction | No difference from non-extreme weeks |
| A–D, F | Already tested and rejected (§3) | — |

## 7. Statistical and execution requirements

**R1 (round numbers).** Assumptions to be measured outcome-blind before any test.
* **Events:** 100-point crossings at about 0.4–2 per day, so roughly 600–900 in 2010–2016 and about 1,500 in
  2017–2021.
* **Power:** 30-minute s.d. ≈ 30–40 bp gives SE ≈ 1.2–1.5 bp at n ≈ 800, and MDE ≈ 3–4 bp.
* **Costs:** about 2–4 bp at 2010–2016 price levels (0.725 pt plus cascade slippage), so the test is **borderline**
  for an economically meaningful effect.
* **Multiplicity:** one primary (cross − placebo continuation, 30 min, 100-pt levels), with the touch reversal and the
  50-pt and 1,000-pt grids as secondaries. Clustered by day.
* Placebo levels must match distance, volatility and time of day.

**E1-TPI (flow footprint).** Only the 20 held full sessions plus event windows. Expect about 20–60 salient breaches.
* That suffices for a **descriptive mechanism check** only, with no economic inference.
* The 20 Stage-A sessions are already **un-blinded** (E-ECON-0), so the result would be exploratory.
* A powered version needs paid mbp-1 (about $16 for 300 sessions; not requested).

**P1 (positioning squeeze).**
* **Sample:** about 600 weekly observations 2010–2021, but few independent extreme-positioning episodes (perhaps
  10–20).
* **Power:** **low**.
* **Data:** free and point in time.

## 8. Ranked research opportunities

| Rank | Direction | Mechanism strength | Novelty | Data | Power | Execution | Assessment |
|---|---|---|---|---|---|---|---|
| 1 | **R1 Round-number asymmetry** | Moderate: the only direction with **order-level evidence of where stops sit** (Osler, FX); the asymmetric prediction separates stops from momentum | New level class; but the same *trade* family as the rejected breakout/sweep rules | **Held, $0**; independent 2010–2016 unseen | Moderate (MDE about 3–4 bp vs costs about 2–4 bp) | Plausible at 5–30 min; cascade slippage adverse | **Worth a design-only Stage 0** (event counts, placebo construction, cost hurdle; no outcomes) |
| 2 | **E1-TPI Breach-flow footprint** | It is the *causal* test of forced exits | New (mechanism, not outcome) | Held but tiny and un-blinded | Descriptive only | None (mechanism evidence) | Only as a supporting check for R1. **Insufficient alone** |
| 3 | P1 Positioning squeeze | Plausible (forced covering of crowded futures positions) | New horizon | Free (CFTC) | Low (few episodes) | Weekly, cheap | Low priority |
| — | A, B, C, D, F | — | **Repackaging** | — | — | — | **Abandon** |

## 9. Recommendation

**NO-GO** for any TPI strategy built on failed breakouts, failed breakdowns, trapped-reversal continuation, pullbacks
or regime conditioning (A–D, F). These are the forced-exit mechanisms behind families Aurum has already rejected with
adequate power (Model A/B, AV2, BV2, ONZ, SDZ, S1/S2, H-XI-1, E-ECON-0).

**Conditional GO only for a design-only, outcome-blind Stage 0 of R1** (round-number stop/take-profit asymmetry, with
placebo levels), if the owner wants to pursue TPI. It would:
1. count events and build matched placebo levels on the held data;
2. measure the cost hurdle;
3. specify one primary and freeze.

Any outcome test would need separate approval.

**Expected outcome (stated in advance).** Moderate-to-low prior:
* algorithmic NQ markets may not concentrate stops at round index levels the way 1999–2000 FX dealer books did;
* the trade itself resembles breakouts Aurum has repeatedly found to be zero-edge.

**A clean negative would still be informative.** It would show that trapped-stop dynamics at round numbers do not
leave an exploitable footprint in NQ.

**The genuine causal question needs paid trade-level data.** "Do forced exits create the moves?" requires broader
aggressor-signed data (about $16+, not requested). Price-only tests can only show level-specific asymmetries
*consistent with* forced exits.
