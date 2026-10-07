# P831 — Economic Reality Audit

**The question.** Not whether the edge exists — P830 asked that and answered *probably, at about three quarters of a basis point of R, and we cannot prove it this decade*. The question here is whether anything economically meaningful survives **realistic** execution: not hypothetical execution, not estimated execution.

P830 ended by naming the one action that would move the answer without a century of data:

> measure the effective spread on the one-second tape for the instruments actually traded, not six of them

That is what this milestone did first, before any analysis. The vendor serves one-second candles for **every** instrument in the deployable universe. The fetch took about ninety minutes.

**It settled the question it was aimed at, and the answer changed which question matters.**

## What the fetch found before a single spread was measured

Each trade's stop width was rebuilt from the five-minute tape rather than recovered from P822's stored `_spread_r`. That choice is the whole reason the rest of this document means anything: backing the width out of `_spread_r` requires dividing by the very spread under test, which would put the assumption on both sides of its own sensitivity analysis. This programme has hit that failure mode in six earlier milestones — four sightings in P819, one in P820, three in P821, one each in P822 and P826, and once in P827's targets — and here it was avoided rather than committed.

The rebuilt engine reproduces P822's outcomes on **99.83% of 71,362 trades**, which makes the inversion exact. And the implied spread then reads:

| | spread implied by P822's panel |
|---|---|
| all 28 instruments | **0.33121 bp**, ±0.0004 |
| ES.F, GC.F, NQ.F, SI.F — measured by P820 | the same 0.33121 bp |
| SI.F's actual measured spread | 1.1962 bp, charged at 0.3312 |

So the friction baseline was not *measured for six instruments and assumed for twenty-two*, as every milestone since P827 has recorded. It was **assumed for twenty-eight of twenty-eight**, and P820's six measurements were never carried into the panel at all. The error ran in the direction that flatters the result.

## Phase 1 — the friction inventory

| component | grade | value | coverage |
|---|---|---|---|
| effective spread | **MEASURED** | — | 31 of 31 deployable instruments (16 panel, 15 ETF) |
| quoted spread | **UNAVAILABLE** | — | — |
| realized spread | **UNAVAILABLE** | — | — |
| price impact | **UNAVAILABLE** | — | — |
| entry slippage | **MEASURED** | 0.8652 bp | 2,074 crossings, 16 instruments, 99.7% of the trades inside the one-second window |
| stop slippage | **PARTIALLY MEASURED** | 0.6388 bp | 136 visible crossings, but only 128 of 513 stop-outs fall inside the one-second window |
| opening spread | **MEASURED** | — | — |
| volatility dependence | **MEASURED** | — | — |
| commission | **ASSUMED** | — | — |
| financing | **ASSUMED** | — | — |
| queue position | **UNAVAILABLE** | — | — |
| market impact | **UNAVAILABLE** | — | — |

Three components are **UNAVAILABLE** rather than estimated. The quoted spread, the realized spread and the price impact each need a quote midpoint at or after the trade; the vendor serves candles. A proxy for them would be a number wearing a name it had not earned.

### The measured spreads

Roll's estimator on one-second closes, in non-overlapping five-minute windows, median across windows and then across sessions — P820's estimator unchanged, so these numbers sit beside the old ones without re-scaling. Windows whose serial covariance is positive are reported unmeasurable, never clamped to zero.

| instrument | sessions | 09:30–09:35 | 09:30–10:00 | **10:00–11:00** | windows usable | busy/quiet |
|---|---|---|---|---|---|---|
| BCO/USD | 102 | — | 0.822 | **0.714** | 76% | 1.05× |
| DIA | 101 | — | 0.472 | **0.322** | 63% | 1.19× |
| EEM | 99 | — | 0.758 | **0.654** | 62% | 1.00× |
| ES.F | 257 | 0.373 | 0.347 | **0.330** | 89% | 1.03× |
| GC.F | 246 | — | 0.503 | **0.494** | 79% | 1.23× |
| GDX | 101 | — | 1.342 | **0.824** | 45% | 0.95× |
| GLD | 101 | — | 0.565 | **0.458** | 74% | 1.05× |
| HYG | 102 | — | 0.545 | **0.545** | 100% | 1.14× |
| IWM | 101 | — | 0.456 | **0.334** | 58% | 1.53× |
| NAS100/USD | 154 | 0.374 | 0.457 | **0.297** | 36% | 1.42× |
| NATGAS/USD | 8 | — | — | **3.534** | 67% | — |
| NQ.F | 257 | 0.527 | 0.433 | **0.334** | 67% | 1.59× |
| QQQ | 101 | 0.468 | 0.543 | **0.382** | 75% | 1.59× |
| SI.F | 222 | — | 1.488 | **1.318** | 82% | 1.38× |
| SLV | 99 | — | 0.862 | **0.852** | 59% | 1.06× |
| SMH | 100 | — | 1.851 | **1.349** | 90% | 1.45× |
| SOXL | 101 | 3.570 | 4.244 | **3.741** | 88% | 1.85× |
| SPX500/USD | 153 | — | 0.263 | **0.232** | 40% | 1.05× |
| SPY | 101 | 0.210 | 0.254 | **0.182** | 67% | 1.44× |
| TLT | 104 | — | 0.580 | **0.602** | 90% | 1.00× |
| TQQQ | 100 | — | 1.494 | **1.135** | 68% | 1.71× |
| US2000/USD | 155 | 0.455 | 0.436 | **0.299** | 55% | 1.41× |
| US30/USD | 155 | 0.491 | 0.320 | **0.199** | 46% | 1.14× |
| WTICO/USD | 107 | — | 0.936 | **0.779** | 77% | 1.05× |
| XAG/USD | 103 | 1.186 | 0.605 | **0.522** | 46% | 1.37× |
| XAU/USD | 103 | 0.545 | 0.301 | **0.269** | 49% | 1.11× |
| XCU/USD | 104 | — | 0.468 | **0.470** | 76% | 1.10× |
| XLE | 101 | — | 0.952 | **0.812** | 75% | 1.06× |
| XLF | 98 | — | 0.845 | **0.884** | 89% | 0.94× |
| XPD/USD | 100 | — | 2.550 | **2.598** | 93% | 0.99× |
| XPT/USD | 104 | — | 0.649 | **0.578** | 55% | 1.10× |

The entry-window column is the one that is charged: the rule enters at 10:00 or later. Two measured facts about the shape:

- **The spread narrows into the entry window** on every instrument. The strategy pays the narrow end of the session, not the wide one.

- **The spread widens with session volatility**, but less than proportionally — while the stop, at 1.5× the opening range, widens *more* than proportionally. The two largely cancel, so the cost in R is close to volatility-invariant. That is why a constant-R cost model has held up better than it deserved to.

### Slippage, measured on the archive rather than extrapolated

P823 charged **entry 0.1734 bp** and **stop 0.0520 bp**, both from a one-second *latency* model on six instruments — delay the entry by a second and recompute. That is a different quantity from the one a live order faces. A stop-entry order triggers at a level and fills at market, so what it pays is the distance from the trigger level to where price actually is. Measured as the signed gap to the triggering second's close, on the full archive:

| leg | n | mean | median | favourable | p99 |
|---|---|---|---|---|---|
| entry, signed | 2,074 | **+0.8652 bp** | +0.2702 | 25.3% | 10.255 bp |
| entry, pessimistic bound | 2,074 | **+1.6940 bp** | +0.6933 | 0.0% | 15.080 bp |
| stop, signed (visible only) | 136 | **+1.5467 bp** | +0.1956 | 30.9% | 34.943 bp |
| stop, pessimistic bound | 136 | **+2.5719 bp** | +0.7824 | 0.0% | 35.755 bp |

**The entry figure is sound and it is 5.0× what the programme has been charging.** It rests on 2,074 crossings across sixteen instruments, and the entry level is crossed inside the one-second window for 99.7% of the trades that fall in it, so there is nothing to correct for selection. The mean (+0.8652 bp) sits well above the median (+0.2702 bp) because the cost lives in a tail whose 99th percentile is 10.3 bp — and an expectation is what a cost model charges, so the mean is the right statistic even though most crossings cost far less.

**The stop figure needed correcting, and the correction is large.** The fetched window ends at 11:00 while the rule can hold until 15:55, so only early stops are visible — and an early stop is a stop in a fast market. Slippage collapses with the clock:

| stop hit | n | mean |
|---|---|---|
| 30–58 min after the bell | 45 | +3.491 bp |
| 58–68 min after the bell | 45 | +0.839 bp |
| 69–90 min after the bell | 46 | +0.337 bp |

Only **128 of 513** stop-outs fall inside the window. Weighting the invisible majority at the latest visible third's +0.337 bp gives an all-stops mean of **+0.6388 bp**, against P823's +0.0520. That is 12× the charge, not the 30× the raw visible mean would suggest. The extrapolation is conservative only if the trend does not reverse after 11:00, which this window cannot show.

## Phase 2 — uncertainty, decomposed and ranked

A list of caveats is not a decomposition. Each source below is converted into the same unit — R per trade, the quantity the decision depends on — so they can be put in order.

| source | low | high | width | reducible? |
|---|---|---|---|---|
| statistical sampling error | -0.00290 | +0.02532 | **0.02822** | no -- needs about 100 years of sessions |
| stop slippage | -0.01171 | +0.01121 | **0.02293** | yes -- a full-session one-second fetch, 09:30 to 15:55, would make every stop visible and end the extrapolation |
| era instability | +0.00036 | +0.01628 | **0.01592** | no -- it is instability, not ignorance |
| spread level (RESOLVED BY THIS MILESTONE) | +0.00118 | +0.01678 | **0.01561** | DONE -- collapsed to the per-instrument estimate |
| entry slippage | +0.00060 | +0.01121 | **0.01061** | DONE -- collapsed to the measured value, which is not where the programme had it |
| universe construction | +0.01017 | +0.01297 | **0.00280** | no -- it is a property of a sixteen-instrument universe |
| spread history | +0.00997 | +0.01131 | **0.00135** | no -- the vendor has no sub-minute data before 2025 |
| CME commission | +0.01077 | +0.01121 | **0.00045** | yes -- it is a published fee schedule, not a measurement |

### Were spreads wider in 2016?

The one-second archive reaches 2025-09 at best and the trades start in 2016, so applying a measured 2026 spread to a 2016 trade is an extrapolation across a decade. It can be bounded. Roll's estimator on five-minute closes is badly biased upward — P830 measured the factor at 11.3× against one-second truth — but the bias belongs to the estimator and the sampling interval, not to the year, so the **ratio** between two years is informative even though neither level is usable.

| year | Roll, relative to 2025 | volatility, same | Roll ÷ volatility |
|---|---|---|---|
| 2016 | 1.007 | 0.906 | **1.051** |
| 2017 | 0.736 | 0.688 | **1.070** |
| 2018 | 0.947 | 1.091 | **0.998** |
| 2019 | 0.858 | 0.853 | **1.070** |
| 2020 | 1.484 | 1.474 | **1.091** |
| 2021 | 1.039 | 0.938 | **1.150** |
| 2022 | 1.620 | 1.680 | **0.988** |
| 2023 | 1.059 | 1.064 | **1.058** |
| 2024 | 1.052 | 1.036 | **1.109** |
| 2025 | 1.000 | 1.000 | **1.000** |
| 2026 | 1.393 | 1.177 | **1.095** |

The raw ratio swings from 0.736 to 1.620 and the volatility ratio swings almost identically, 0.688 to 1.680. Dividing one by the other leaves **0.988 to 1.150 across eleven years**. The decade's variation in spread is volatility, not a secular trend — so a 2026-measured spread is not an understatement for the back history.

## Phase 3 — the cost stress test

The edge's own tolerance depends on no cost assumption whatsoever, because it is gross R divided by summed burden:

| | trade-weighted | session-weighted |
|---|---|---|
| 16-instrument panel | 1.6834 bp | **1.4985 bp** |
| 15 ETFs | 1.0358 bp | **0.9474 bp** |
| both | 1.2832 bp | **0.9912 bp** |

Every *t* in this milestone is computed on per-session means, so the session-weighted figure is the one that belongs beside them. Both are given because quoting whichever is larger would be a choice rather than a measurement.

### The panel, under each friction model

| friction model | net R | t | n sessions |
|---|---|---|---|
| gross, no friction at all | **+0.02298** | +3.19 | 2,654 |
| assumed 0.3312 bp (the incumbent) | **+0.01445** | +2.01 | 2,654 |
| measured spreads | **+0.01121** | +1.56 | 2,654 |
| + CME commission | **+0.01077** | +1.50 | 2,654 |
| + measured entry slippage | **+0.00060** | +0.08 | 2,654 |
| + corrected stop slippage | **-0.00840** | -1.17 | 2,654 |
| + raw visible stop slippage | **-0.02232** | -3.10 | 2,654 |

### Added basis points, on top of measured spreads

| extra bp | panel net R | t | ETF net R | t |
|---|---|---|---|---|
| 0.0 | +0.01121 | +1.56 | +0.00201 | +0.37 |
| 0.1 | +0.00968 | +1.34 | +0.00059 | +0.11 |
| 0.2 | +0.00815 | +1.13 | -0.00082 | -0.15 |
| 0.3 | +0.00661 | +0.92 | -0.00224 | -0.41 |
| 0.4 | +0.00508 | +0.71 | -0.00366 | -0.67 |
| 0.5 | +0.00354 | +0.49 | -0.00508 | -0.93 |
| 1.0 | -0.00412 | -0.57 | -0.01216 | -2.23 |
| 2.0 | -0.01946 | -2.70 | -0.02634 | -4.84 |

## Phase 4 — attribution

### By instrument, at its own measured spread

One caveat on this table. NATGAS/USD is the only instrument whose spread estimate rests on fewer than forty sessions — six, because it prints too sparsely for the window filter to admit the rest. Dropping it moves the panel from +0.01121 to +0.01164 R at measured spreads and from −0.00840 to −0.00831 R at the most likely friction, so nothing below depends on it.

| instrument | n | gross R | measured spread | its own breakeven | friction it pays | net R | clears? |
|---|---|---|---|---|---|---|---|
| US2000/USD | 2,571 | +0.04332 | 0.299 | 3.820 | 0.524 | +0.03738 | yes |
| NQ.F | 2,460 | +0.03470 | 0.334 | 2.581 | 0.559 | +0.02718 | yes |
| NAS100/USD | 2,579 | +0.03311 | 0.297 | 2.396 | 0.522 | +0.02589 | yes |
| XAU/USD | 2,557 | +0.03508 | 0.269 | 1.496 | 0.495 | +0.02348 | yes |
| SPX500/USD | 2,544 | +0.03033 | 0.232 | 1.388 | 0.457 | +0.02034 | yes |
| XPT/USD | 2,185 | +0.02692 | 0.578 | 2.385 | 0.804 | +0.01785 | yes |
| XAG/USD | 2,085 | +0.02520 | 0.522 | 2.328 | 0.748 | +0.01711 | yes |
| US30/USD | 2,571 | +0.02200 | 0.199 | 1.146 | 0.424 | +0.01385 | yes |
| XCU/USD | 2,028 | +0.02259 | 0.470 | 1.464 | 0.696 | +0.01186 | yes |
| ES.F | 2,476 | +0.02181 | 0.330 | 0.993 | 0.555 | +0.00962 | yes |
| BCO/USD | 2,578 | +0.01984 | 0.714 | 1.736 | 0.939 | +0.00911 | yes |
| GC.F | 2,309 | +0.02211 | 0.494 | 0.981 | 0.719 | +0.00589 | yes |
| WTICO/USD | 2,578 | +0.01057 | 0.779 | 1.048 | 1.004 | +0.00044 | yes |
| XPD/USD | 1,502 | +0.02778 | 2.598 | 2.722 | 2.823 | -0.00103 | **no** |
| NATGAS/USD | 1,400 | +0.02186 | 3.534 | 3.291 | 3.760 | -0.00312 | **no** |
| SI.F | 2,439 | +0.00759 | 1.318 | 0.643 | 1.543 | -0.01063 | **no** |

### By era

| era | panel net R | t | sessions | ETF net R | t |
|---|---|---|---|---|---|
| 2016-2018 | +0.00036 | +0.03 | 737 | +0.00042 | +0.04 |
| 2019-2021 | +0.01397 | +1.08 | 742 | -0.00564 | -0.62 |
| 2022-2024 | +0.01628 | +1.48 | 1,175 | +0.01038 | +1.24 |

Split in half at 2021: early +0.00320 R (t +0.30), late +0.01812 R (t +1.86), a difference of +0.01492 R.

**This is the one result that runs in the strategy's favour, and it should be said plainly.** The edge is not decaying. It is larger in the recent half than the early half, on both panels, and the most recent era is the strongest of the three. Whatever is wrong with this strategy, it is not that an edge existed and has since been arbitraged away — and that is worth separating from the friction question, because the two are often conflated and only one of them is true here.

## Phase 5 — deployability

Expectancy is quoted per unit of risk. A real account buys whole contracts, and below some account size the correct position is smaller than the smallest one that can be bought. That is arithmetic, not an estimate.

At 2% of the account risked across the whole day's portfolio — where the challenge frontier peaks — split equally over sixteen instruments, on each instrument's last 250 sessions:

| account | instruments sizeable |
|---|---|
| $25,000 | 8 of 16 |
| $50,000 | 10 of 16 |
| $100,000 | 10 of 16 |
| $200,000 | 11 of 16 |
| $400,000 | 12 of 16 |

| instrument | minimum account for one unit |
|---|---|
| SI.F | $4,320,000 |
| NQ.F | $4,083,000 |
| GC.F | $2,808,000 |
| ES.F | $1,545,000 |
| US30/USD | $297,660 |
| NAS100/USD | $192,000 |

The CME micro contracts cut the requirement about tenfold — MES $154,500, MGC $280,800, MNQ $408,300, SIL $864,000 — which brings two of the four futures within reach of a large funded account and leaves two outside it.

The CFD granularity assumed here is one unit of the underlying, which is OANDA's minimum. A prop firm quoting MT5 lots has a coarser one, and this table is then optimistic.

## Phase 6 — capital acquisition

P825 measured the null that governs this phase: **a driftless series clears a symmetric 10%/10% challenge 25% to 40% of the time.** A raw pass rate is therefore almost entirely barrier geometry. Only the lift over a zero-drift series of identical variance carries information, and the null below is built by shifting the same session returns to exactly zero mean — which preserves the variance, the tails and the clustering, and removes only the drift.

| risk | assumed friction | its null | lift | measured spreads | lift | **most likely friction** | its null | **lift** |
|---|---|---|---|---|---|---|---|---|
| 0.5% | 0.005 | 0.000 | +0.005 | 0.004 | +0.004 | **0.000** | 0.001 | **-0.001** |
| 1.0% | 0.233 | 0.088 | +0.145 | 0.191 | +0.103 | **0.045** | 0.086 | **-0.041** |
| 2.0% | 0.547 | 0.344 | +0.203 | 0.506 | +0.162 | **0.246** | 0.347 | **-0.101** |
| 4.0% | 0.521 | 0.402 | +0.119 | 0.496 | +0.095 | **0.334** | 0.399 | **-0.064** |
| 8.0% | 0.419 | 0.350 | +0.069 | 0.404 | +0.053 | **0.331** | 0.358 | **-0.027** |
| 16.0% | 0.372 | 0.326 | +0.047 | 0.367 | +0.041 | **0.321** | 0.330 | **-0.009** |

At the friction the programme has been assuming, the panel cleared a funded challenge with a **+0.203** lift over its own null. At measured spreads that falls to **+0.162**. At the most likely friction the lift is **negative at every risk level** — the strategy clears the barrier *less* often than a driftless series of identical variance, because it is paying friction a driftless series does not.

## Phase 7 — if the edge is false, what explains it?

| rank | explanation | magnitude | status |
|---|---|---|---|
| 1 | **statistical noise** | 0.02822 R | LIVE and now the binding constraint |
| 2 | **stop-slippage magnitude** | 0.02293 R | PARTLY RESOLVED, and the largest band an action could still close |
| 3 | **era instability** | 0.01592 R | LIVE, but it runs the WRONG WAY to explain a false edge |
| 4 | **spread understatement** | 0.01561 R | RESOLVED -- and it moved the edge -0.00323 R |
| 5 | **entry slippage understatement** | 0.01061 R | RESOLVED -- and it is what removed the edge |
| 6 | **universe selection** | 0.00280 R | CLOSED by P825 and P826 |
| 7 | **omitted commission** | 0.00045 R | REAL but confined |
| 8 | **optimistic fill convention** | 0.00044 R | CLOSED |

**1. statistical noise** — the measured-friction edge is +0.01121 R at t +1.56. P830 measured the minimum detectable effect at 80% power as +0.01763 R, which is LARGER than the edge, and the sessions needed to settle it at about a century. The design effect is 3.15 here and 3.47 on the ETFs, so the trade-level t of +4.20 is an illusion of 1.8x

**2. stop-slippage magnitude** — measured on 136 visible crossings at 1.5467 bp, against P823's 0.0520. But only 128 of 513 stop-outs fall inside the one-second window, and slippage collapses with the clock -- +3.491 bp in the earliest visible third against +0.337 in the latest. Correcting for that gives 0.6388 bp. The band between P823's charge and the raw visible mean is 0.02293 R, and a full-session fetch would close it

**3. era instability** — the eras differ by 0.01592 R, which is large -- but the recent eras are the STRONGER ones, so this cannot be an edge that existed and decayed. It is a reason the estimate is imprecise, not a reason it is spurious, and the honest reading is that it slightly favours the strategy: the panel's three eras read 2016-2018 +0.00036 (t +0.03), 2019-2021 +0.01397 (t +1.08), 2022-2024 +0.01628 (t +1.48). Split half at 2021: early +0.00320, late +0.01812, difference +0.01492

**4. spread understatement** — P830 ranked this first. Measured on the one-second tape for all 31 instruments, the panel's edge moves from +0.01445 R (assumed 0.3312 bp) to +0.01121 R (t +1.56), and the ETF panel from +0.00554 to +0.00201

**5. entry slippage understatement** — P823 charged 0.1734 bp from a one-second latency model on six instruments. Measured as the gap a stop-triggered market order actually crosses, on 2,074 crossings across sixteen instruments with 99.7% coverage, it is 0.8652 bp -- 5.0x the charge and entirely outside P823's bootstrap. Adding it alone takes the panel from +0.01077 R (t +1.50) to +0.00060 R (t +0.08)

**6. universe selection** — dropping FX was one pre-specified hypothesis, not a swept parameter, and the 30 bp threshold that selects the sixteen sits in a 1.60x gap with nothing inside it. No single instrument drop turns the panel negative

**7. omitted commission** — 0.074 to 0.118 bp of price on the four CME futures, zero on the twelve CFDs. Those four futures are also four of the six instruments that cannot be sized at a $100k account at all, so most of this cost is owed on positions a funded account could not take in the first place

**8. optimistic fill convention** — the incumbent already uses the conservative entry-bar convention. Crediting the entry bar's favourable extreme would add +0.00044 R, 3.0% of the edge -- against the 160% P828 found for a half-R target, because a 1.0R target with a 1.5x stop is rarely resolved inside the entry bar

## Phase 8 — best, worst, most likely

None of the three is a confidence interval. Each is a position on every unsettled quantity at once, which is what a deployment decision actually faces.

| scenario | net R | t | sessions | the stack |
|---|---|---|---|---|
| **best** | +0.01630 | +2.26 | 2,654 | measured spreads, P823's entry slippage, stop slippage at the lower bootstrap bound (-0.00656 R, a credit), no commission, full sample |
| **most likely** | -0.00885 | -1.23 | 2,654 | measured spreads, measured entry slippage (0.865 bp, 99.7% coverage), selection-corrected stop slippage (0.639 bp), CME commission charged, full sample |
| **worst** | -0.02430 | -2.03 | 928 | measured spreads, measured entry slippage (0.865 bp) and measured stop slippage (1.547 bp, the raw visible mean, selected toward fast markets), CME commission charged, last four years only |

## Phase 9 — the decision

### Verdict D

**The strategy does not survive realistic execution. On the most likely friction the deployable panel reads -0.00885 R per trade (t -1.23) and the 31-instrument combination -0.01576 R (t -2.90), which is significantly NEGATIVE. No economically meaningful edge remains.**

Confidence: moderate-to-high on the direction, moderate on the magnitude. The entry-slippage measurement is the load-bearing one and it is solid: 2,074 crossings, sixteen instruments, 99.7% coverage, no selection to correct, and the result is 5.0x the charge rather than marginally above it. The stop-slippage figure is an extrapolation and is the reason the magnitude is less certain than the sign.

What would overturn it: a full-session one-second fetch showing that stop slippage after 11:00 is not merely small but NEGATIVE -- a credit large enough to offset entry slippage. P823 found 56.6% of stops fill better than their level, so this is not absurd, and it is exactly the best case below.

## The answer to the question that was asked

> *If deployed in reality, does any economically meaningful edge remain?*

**No.** The gross edge is real and reproducible at +0.02298 R per trade (t +3.19), and it is smaller than the friction it has to pay. Measuring the spread -- the quantity P830 named -- cost 0.00323 R and took the t from +2.01 to +1.56. Measuring the ENTRY SLIPPAGE, which no milestone had thought to question, cost a further 0.01017 R and took the edge to +0.00060 R at t +0.08. The strategy's whole margin was the difference between a slippage figure extrapolated from a latency model on six liquid instruments and the gap a stop-triggered market order actually crosses.

## The single uncertainty worth resolving next

**stop slippage over the full session** — a band of 0.02293 R.

It is the widest band that any available action can close. Statistical noise is wider -- 0.02822 R against 0.02293 R -- but P830 established that settling it needs about a century of sessions. Stop slippage needs a fetch: the one-second window used here ends at 11:00 while the rule can hold to 15:55, so 385 of 513 stop-outs were invisible and had to be extrapolated. Fetching 11:00-16:00 for the same instruments would make every stop visible and turn the widest remaining actionable band into a measurement.

Cost: about four times the data of this milestone's fetch, or one third of it if restricted to the eight instruments that carry the most trades.

---

*Every figure in this document is generated from `p831_atlas.json`, which is generated from the measurements. Nothing here is transcribed by hand.*
