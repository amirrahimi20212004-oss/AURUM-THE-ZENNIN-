# P832 — Execution Reality Discovery

**The question.** Not whether prediction can improve. Whether the same information can be *executed* differently.

P831 measured entry slippage at 0.8652 bp against the 0.1734 the programme had been charging, deducted the difference, and reached verdict D: no economically meaningful edge survives realistic execution.

**That verdict does not survive this milestone, and the reason is a double count.**

## What was checked first, and did not hold

P831's figure was the distance from the trigger level to the close of the second in which price crossed it. For a long breakout that distance is positive partly *because price kept going* — which is the continuation the strategy exists to capture. The first suspicion was that P831 had deducted the signal.

It had not. Re-running every trade with the bracket anchored to the actual fill — so a worse fill shifts the stop and target into the price path rather than being subtracted — costs **0.00850 R** against P831's **0.01017 R** deduction. The arithmetic of the deduction was sound. The error was in what it was being added to.

## Phase 1 — the decomposition, and the double count

P823 established that a round trip crosses the effective spread **once**: half on the way in, half on the way out. P831 charged that full spread, and then charged 0.8652 bp of entry slippage on top of it.

A resting stop order's fill *is* the level plus half the spread:

| quantity | measured |
|---|---|
| resting-stop fill gap | 0.2938 bp |
| mean measured half-spread, same instruments | 0.2938 bp |
| chasing excess over resting | 0.5940 bp |
| P831's charge | 0.8652 bp |

The same number, necessarily, because that is the quantity the convention computes. So P831's 0.8652 bp decomposes into **0.2938 bp that was already inside the spread term** — a double count — and **0.5940 bp that a chasing order pays and a resting one does not**, which is an implementation choice rather than a market cost.

This is the programme's recurring failure mode in its eighth sighting — a quantity on both sides of a comparison — and this time it was in the cost model rather than the signal.

## Phase 2 — does waiting help?

No, and it is not close. Every delay is worse than filling at the level, paired on the same trades and clustered by session:

| entry timing | vs resting stop |
|---|---|
| next second open | -0.00391 R |
| delay 1s | -0.00619 R |
| delay 5s | -0.00756 R |
| delay 15s | -0.00930 R |
| delay 30s | -0.00302 R |

Every delay is worse than filling at the level, the cost is roughly flat after the first second, and the 30-second figure recovering to -0.00302 is noise rather than a floor -- the sequence is not monotone and 245 sessions cannot resolve 0.003 R.

## Phase 3 — which order type captures the most signal?

**The plain resting stop order. Nothing beat it per attempt.**

| order type | per-attempt R |
|---|---|
| resting stop | +0.03802 |
| marketable limit 0.5bp | +0.03725 |
| marketable limit 0.25bp | +0.03586 |
| marketable limit 2.0bp | +0.03358 |
| chasing | +0.03301 |
| marketable limit 1.0bp | +0.03215 |
| passive limit | +0.02474 |
| stop limit 0.5bp | +0.02466 |
| pessimistic bound | +0.02143 |

Two metrics were needed, because an order type can change the PRICE you get and WHICH trades you get. A paired test holds selection fixed and measures price; a per-attempt mean, scoring a missed trade as zero because no position was held, measures the two together. Reporting only the per-fill mean makes a fussy limit order look profitable: stop_limit_0.5bp has the best per-fill figure in the whole table at +0.04734 R and the fourth worst per attempt, because it fills 41% of the time.

**The selection trap.** The stop-limit thresholds are non-monotone in their selection effect -- -0.00719, +0.00932, -0.02679, -0.03382 across 0.25, 0.5, 1.0 and 2.0 bp. A real effect would be ordered. These are noise, and the +0.00932 that makes stop_limit_0.5bp look good is the same noise.

**The passive limit** prices perfectly -- a fill gap of exactly zero -- and earns less than the resting stop, because the 2.1% of breakouts it never fills are worth about +0.74 R each. Insisting on a good price misses precisely the trades that do not come back.

## Phases 4 and 5 — the denominator, again

The fill gap *is* forecastable, and better than profit ever was. Opening-range width predicts a bad fill at **AUC 0.6548**, against the 0.5245 P829 managed on a profit target.

Then the same question P829 had to ask: is the forecastable quantity the rule's own denominator? The gap is in basis points, and what converts basis points to R is the stop width — which is 1.5× the opening range, the very feature doing the forecasting.

| opening-range quintile | 1 | 2 | 3 | 4 | 5 | widest ÷ narrowest |
|---|---|---|---|---|---|---|
| fill gap, basis points | 0.228 | 0.631 | 0.910 | 0.960 | 1.708 | **7.50×** |
| fill gap, in R | 0.00440 | 0.00912 | 0.01012 | 0.00804 | 0.00772 | **1.75×** |
| net R | +0.044 | +0.053 | -0.051 | +0.016 | +0.045 | — |

Sevenfold in basis points, 1.75× in R, and the net R is unordered noise. Most of the AUC is the opening range forecasting itself.

**And avoiding the forecast-bad fills loses money at every threshold:**

| skip the widest | per-attempt R |
|---|---|
| 0% | +0.03802 |
| 10% | +0.02840 |
| 20% | +0.02069 |
| 30% | +0.01331 |
| 40% | +0.01502 |
| 50% | +0.01604 |

P829 found survival 7.6× more predictable than profit and worth exactly zero. This is the same finding in a new domain.

## Phases 6 and 7 — shortfall and its ceiling

On the one-second subsample, whose *level* is not transferable:

| stage | net R | % of gross |
|---|---|---|
| idealised fill | +0.04151 | 100.0% |
| resting stop (entry half-spread) | +0.03802 | 91.6% |
| chasing (market on signal) | +0.03301 | 79.5% |
| pessimistic fill bound | +0.02143 | 51.6% |
| resting stop + stop-exit slippage | +0.03502 | 84.4% |
| chasing + stop-exit slippage | +0.03002 | 72.3% |

Execution destroys **15.6%** of gross alpha with a resting stop order and **27.7%** if the order chases. The 12.1 percentage points between them is an implementation choice, not a market cost.

The counterfactual bounds it. Taking only the trades that reach target at the idealised fill — perfect foresight, unattainable — chasing still costs 0.03421 R per trade and flips **2.5% of certain winners into losers**. That is 3.7% of a perfect-foresight edge. Execution is not capable of destroying a large edge; it is only capable of destroying a marginal one.

## Phases 8 and 9 — carried back to the full panel

P832's subsample has a gross alpha of +0.04151 R against the full panel's +0.02298, because the one-second archive is recent and P831 established the recent era is strongest. So the levels above are not transferable. What transfers is the relative cost in basis points, which the burden identity converts at each trade's own stop width.

**On P831's full panel — 36,862 trades, 2,654 sessions, measured spreads and CME commission:**

| execution model | extra bp | net R | t | p | challenge lift |
|---|---|---|---|---|---|
| P831 as published | 0.8652 | **-0.00884** | -1.23 | 0.2194 | -0.040 |
| resting stop order | 0.0000 | **+0.00442** | +0.61 | 0.5388 | +0.066 |
| chasing on signal | 0.5940 | **-0.00469** | -0.65 | 0.5153 | -0.019 |
| pessimistic bound | 1.4338 | **-0.01756** | -2.44 | 0.0148 | -0.071 |
| resting stop, no stop slippage | 0.0000 | **+0.01422** | +1.98 | 0.0482 | +0.202 |

### Verdict C

**Signal is too small for realistic execution. It is NOT true that execution destroys it -- correcting P831's double count and using a resting stop order moves the edge from -0.00884 to +0.00442 R, across zero. But +0.00442 R at t +0.61 is indistinguishable from nothing, and the pessimistic fill bound returns it to -0.01756 R at t -2.44.**

The bottleneck is **prediction, narrowly**. The full execution band is 0.02199 R and the statistical band at the best execution model is 0.02822 R. Execution cannot be the binding constraint when its entire range cannot lift the edge to significance -- the resting-stop model, which is the best available, reaches t +0.61.

What execution is worth: +0.01326 R, the distance from P831's published figure to the resting-stop model. That is larger than the edge itself, which is why P831 reached the opposite verdict, and it is still not enough to make the strategy deployable.

| band | width | note |
|---|---|---|
| execution | 0.02199 R | resting stop +0.00442 to pessimistic -0.01756 |
| statistical | 0.02822 R | 1.96 x the session-clustered standard error of 0.00720, at the resting-stop model |

The statistical band is wider, so prediction is the larger bottleneck -- but execution is 77% as wide, which is far from negligible. P831 treated execution as decisive and that was wrong; treating it as settled would be wrong too.

## The one thing that would change it

stop-exit slippage. Setting it to zero gives +0.01422 R at t +1.98, p 0.048 -- the only configuration in this milestone that clears a two-sided 5% test. It rests on 132 visible stop exits out of 513, all of them early and fast, so the figure charged is an upper bound and the true one is unknown. P831 named the same experiment: fetch 11:00-16:00 at one second.

---

*2,007 trades, 245 sessions, 16 instruments for the execution work; 36,862 trades and 2,654 sessions for the transferred verdict. Every figure generated from `p832_atlas.json`.*
