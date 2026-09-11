# M84 PHASE 4 — TIMESCALE AUDIT

Not edge. **Information density**: bias-corrected mutual information in bits
between a state's features and its forward outcome, on contamination-free
labels (`label_start_offset=1`), measured at each timeframe's own horizons.

MI from equal-count bins is biased upward as n falls, and n falls 77× from 5m
to 4h. The bias is removed empirically, not analytically: every figure is
**MI(real) − mean MI(label-shuffled)** at the same n, same binning, 5 seeded
shuffles.

**Daily could not be measured.** `build_daily_candles` considered 538 windows
and built 0: gold's 17:00–18:00 NY pause leaves 23 hourly bars in a 24-hour
window and the builder refuses to fabricate from a partial one. Four of the
five requested timescales exist.

## Information density

| timeframe | horizon | n | best feature | net bits/obs | mean bits/obs | **bits per calendar day** |
|---|---|---|---|---|---|---|
| 5m | 5 min | 243,676 | `atr` | +0.005395 | +0.001191 | **+1.554** |
| 5m | 15 min | 243,676 | `atr` | +0.007616 | +0.001853 | **+2.193** |
| 5m | 30 min | 243,676 | `atr` | +0.010004 | +0.002604 | **+2.881** |
| 15m | 15 min | 81,258 | `atr` | +0.014785 | +0.004028 | +1.419 |
| 15m | 45 min | 81,258 | `atr` | +0.019788 | +0.004474 | +1.900 |
| 15m | 90 min | 81,258 | `atr` | +0.027824 | +0.005824 | +2.671 |
| 1h | 60 min | 19,319 | `atr` | +0.038860 | +0.008254 | +0.933 |
| 1h | 180 min | 19,319 | `atr` | +0.051025 | +0.008053 | +1.225 |
| 1h | 360 min | 19,319 | `atr` | +0.068405 | +0.010468 | +1.642 |
| 4h | 240 min | 3,170 | `distance_from_prev_low` | +0.004845 | +0.001299 | +0.029 |
| 4h | 720 min | 3,170 | `rolling_range` | +0.010345 | +0.003581 | +0.062 |
| 4h | 1440 min | 3,170 | `atr` | +0.012974 | +0.003049 | +0.078 |

Two readings, and they point opposite ways:

- **Per observation**, information rises with coarser bars: 0.0054 bits at 5m,
  0.0148 at 15m, 0.0389 at 1h. A one-hour bar tells you ~7× more about its
  successor than a five-minute bar tells you about its.
- **Per unit of calendar time**, it falls: 1.55 bits/day at 5m, 1.42 at 15m,
  0.93 at 1h. You get 12× fewer 1h bars, and that outweighs the gain.

The 4h row breaks the pattern and should not be trusted: at n=3,170 with 8×8
bins the MI estimator's variance swamps the signal, which is why its
"best feature" changes at every horizon. It is reported, not relied on.

## The finding that matters more than the ranking

**The best-informing feature at every reliable timeframe is `atr` — not any
directional feature.** `distance_from_prev_low`, the subject of all of M82 and
M83, never wins a single cell above n=3,170.

Mutual information is direction-agnostic. What `atr` predicts is the *width* of
the forward return distribution, not its sign — volatility clustering, which is
among the best-established facts in finance and cannot be traded directionally.
So the most information-dense channel Aurum has is one that says how far price
will move and nothing about which way.

That is a real answer to "where is the information?", and it is not an edge.

## The friction barrier falls with horizon — and the measurement fails first

Break-even requires `IC × sd(y) × E[z|decile] × ATR_median ≥ 0.25`. `sd(y)`
grows with horizon while friction stays fixed in price units, so the **required**
IC collapses as the horizon lengthens. The observed IC does not.

| timeframe | horizon | days | n | observed IC | required IC | shortfall |
|---|---|---|---|---|---|---|
| 5m | 5 min | 0.00 | 243,676 | −0.00836 | 0.17200 | 20.6× |
| 5m | 60 min | 0.04 | 243,676 | −0.01124 | 0.04654 | 4.1× |
| 5m | 360 min | 0.25 | 243,676 | −0.00801 | 0.01721 | 2.1× |
| 15m | 180 min | 0.12 | 81,258 | −0.01739 | 0.02490 | 1.4× |
| 15m | 1080 min | 0.75 | 81,258 | −0.00995 | 0.00838 | **0.8×** |
| 1h | 1440 min | 1.00 | 19,319 | −0.01278 | 0.00805 | **0.6×** |
| 1h | 4320 min | 3.00 | 19,319 | −0.00547 | 0.00464 | **0.8×** |
| 4h | 1440 min | 1.00 | 3,170 | −0.01473 | 0.00819 | **0.6×** |
| 4h | 2880 min | 2.00 | 3,170 | −0.02283 | 0.00577 | **0.3×** |
| 4h | 5760 min | 4.00 | 3,170 | **+0.00504** | 0.00398 | 0.8× |
| 4h | 17280 min | 12.00 | 3,170 | −0.02068 | 0.00212 | **0.1×** |

The required IC falls **81×** from 5 minutes to 12 days. Seven cells cross
below 1.0×. Taken at face value this says the edge becomes affordable at
multi-day horizons — and M76–M83 never measured past 6 hours.

**It does not survive calibration.** M77 once asserted an n/h effective-sample
correction and retracted it, because for a correlation what matters is the joint
dependence of X and Y, established empirically. So every crossing cell was block-
permuted: Y shuffled in contiguous blocks of length h, 2h and 4h, 400
permutations, ceiling at the 95th percentile of |IC|.

| cell | n | \|IC\| | feature autocorr at lag h | worst ceiling | **\|IC\| / ceiling** |
|---|---|---|---|---|---|
| 15m h=72 (18h) | 81,258 | 0.00995 | +0.028 | 0.01181 | **0.84×** |
| 1h h=24 (1d) | 19,319 | 0.01278 | +0.054 | 0.01814 | **0.70×** |
| 1h h=72 (3d) | 19,319 | 0.00547 | +0.027 | 0.02282 | **0.24×** |
| 4h h=6 (1d) | 3,170 | 0.01473 | +0.004 | 0.04435 | **0.33×** |
| 4h h=12 (2d) | 3,170 | 0.02283 | +0.021 | 0.04658 | **0.49×** |
| 4h h=24 (4d) | 3,170 | 0.00504 | +0.034 | 0.05004 | **0.10×** |
| 4h h=72 (12d) | 3,170 | 0.02068 | −0.012 | 0.05218 | **0.40×** |

A control cell was included: `5m h=72`, the only cell that is both fully
measurable (n=243,676) and close to affordable (2.1× friction). It is **not**
below its ceiling — but it is barely above it:

| cell | n | \|IC\| | feature autocorr at lag h | worst ceiling | **\|IC\| / ceiling** |
|---|---|---|---|---|---|
| 5m h=72 (6h) — *control* | 243,676 | 0.00801 | +0.020 | 0.00766 | **1.05×** |

**Seven of seven crossing cells sit below their own noise ceiling.** Not marginally above,
not ambiguous — below. Block-permuted data routinely produces larger ICs than
the real data does at these horizons. The feature autocorrelations (+0.004 to
+0.054) confirm M77's retraction was correct and this calibration is the right
one.

## How much history would it take?

A ceiling falls as 1/√n. For each crossing cell, the history needed for its
observed IC to reach **2× its own ceiling**:

| cell | n now | \|IC\|/ceiling | n needed | **years of history needed** |
|---|---|---|---|---|
| 15m h=72 | 81,258 | 0.84× | 457,910 | **20 years** |
| 1h h=24 | 19,319 | 0.70× | 155,689 | **28 years** |
| 4h h=12 | 3,170 | 0.49× | 52,784 | **58 years** |
| 4h h=72 | 3,170 | 0.40× | 80,728 | **89 years** |
| 4h h=6 | 3,170 | 0.33× | 114,948 | **127 years** |
| 1h h=72 | 19,319 | 0.24× | 1,344,935 | **244 years** |

## Did Aurum spend years searching the wrong timescale?

**No — and the reason is more useful than a yes would have been.**

Per unit of calendar time, 5m carries the **most** information of any timescale
measured (1.55 bits/day against 0.93 at 1h). Aurum searched where its
information density was highest. That choice was correct.

The timescale where friction becomes affordable is not a timescale Aurum
searched and failed at. It is one where **3.5 years of history yields 3,170
observations and a noise ceiling 2–5× larger than any effect present** — and
closing that gap needs 20 to 244 years of data, not a better method.

So the correct statement is neither "the right timescale was searched" nor "the
wrong one was". It is: **there are exactly two timescale regimes available to
this platform — one where the measurement works and the economics cannot, and
one where the economics might and the measurement cannot.** Aurum has been
working in the first. The second is not reachable by any amount of effort on a
3.5-year history.

## The two curves cross where nothing is left

Put the signal-to-noise ratio and the friction shortfall on the same horizon
axis. The first uses M81's clean block-permutation ratios at short horizons and
this milestone's at long ones.

Both columns are now on **one estimator**: block-permutation ceilings measured
at every horizon (400 permutations × 3 block lengths). The earlier version of
this table mixed M81's size-matched null with block ceilings and was corrected
once the h=1 and h=12 block ceilings were measured.

| horizon | \|IC\| | block ceiling | \|IC\| / ceiling | friction shortfall |
|---|---|---|---|---|
| 5 min | 0.00836 | 0.00426 | **1.96×** | 20.6× |
| 60 min | 0.01124 | 0.00568 | **1.98×** | 4.1× |
| 360 min (6h) | 0.00801 | 0.00766 | **1.05×** | **2.1×** |
| 18 h *(15m tf)* | 0.00995 | 0.01181 | **0.84×** | 0.8× |
| 1 day *(1h tf)* | 0.01278 | 0.01814 | **0.70×** | 0.6× |
| 2 days *(4h tf)* | 0.02283 | 0.04658 | **0.49×** | 0.3× |
| 12 days *(4h tf)* | 0.02068 | 0.05218 | **0.40×** | 0.1× |

Signal-to-noise is **flat at ~1.97× from 5 minutes to 60 minutes**, then
collapses: 1.05× by six hours and below 1.0 beyond. Friction shortfall falls
monotonically throughout. **They cross at around six hours — where the effect
has decayed to 1.05× its own noise ceiling and is still 2.1× short of paying
for itself.**

The corrected shape is not the smooth decline the mixed-estimator table implied.
Signal-to-noise holds steady across the entire range where friction is
unaffordable (20.6× to 4.1×), and falls away precisely where friction becomes
reachable.

There is no horizon anywhere on this axis where the effect is both meaningfully
above its noise floor and within reach of friction. That is the whole result of
the timescale audit, and it is not a statement about which timescale Aurum
chose.
