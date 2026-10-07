# P833 — Stop Exit Reality Audit

**The objective.** Resolve the largest remaining execution uncertainty. P832 ranked stop-exit slippage as the widest band any available action could close — 0.02199 R against a statistical band of 0.02822 R — and named the action: fetch the one-second tape from 11:00 to 16:00.

**Verdict B. Realistic stop execution has negligible impact. Measured at 0.3107 bp per trade it costs 0.00476 R against a zero-cost exit, leaving the panel at +0.00946 R (t +1.31). Every scenario from the optimistic to the pessimistic end stays positive, and the whole span is 0.00493 R -- a sixth of the statistical band.**

## Phase 1 — the hole, and closing it

The one-second window P831 and P832 worked in ends at 11:00. The rule can hold until 15:55. **1,724 of 2,007 trades — 85.9% — cross that boundary still open**, so every stop-slippage figure the programme had quoted rested on the fast 14%.

This milestone fetched 1,726 instrument-days (2 empty, 1 failed) and measured **347 valid afternoon stop exits** against the 132 P832 could see. The tape was streamed and discarded -- each day fetched, walked, reduced to the crossing second and its neighbours, and dropped. Disk use did not move.

## Phase 2 — three prices, not one

- **Trigger** — the stop level. Where the resting order becomes a market order. Known in advance, never paid.

- **First executable** — the first price at which a trade could actually occur. If the breaching second *traded through*, price was available at the level and the first executable price *is* the level. If it *gapped through*, no price at the level existed.

- **Realized fill** — the first executable price plus the half-spread the market order crosses.

A stop that TRADES through its level had liquidity there, so what it pays beyond the level is the spread. One that GAPS through had no price at the level at all, and that distance is a true gap no order type can decline. Different remedies, so summing them hides the only avoidable part.

### Exit mix, over the trades still open at 11:00

| exit | share |
|---|---|
| stop | 20.1% |
| target | 20.5% |
| time | 59.1% |

Over the 1,720 trades still open at 11:00. Three in five never reach either barrier and exit on the clock, which is why the time-exit half-spread is a larger term than the stop gap.

### Was price available at the stop?

| case | share | mean gap |
|---|---|---|
| traded through | 62.5% | 0.0000 bp |
| gapped through | 37.5% | 1.1575 bp |

In five cases of eight price was available AT the stop level and the gap is exactly zero -- what those exits pay is the spread and nothing else. The mean is carried entirely by the three in eight that gap, and even there it is 1.16 bp.

### The distribution

| quantity | mean | median | p95 | p99 |
|---|---|---|---|---|
| gap, bp of price | **+0.4337** | -0.0000 | +1.9470 | +5.0943 |
| gap + half-spread, bp | **+0.7546** | +0.2856 | +2.7543 | +6.3769 |
| total exit cost, in R | **+0.0082** | +0.0037 | +0.0264 | +0.0529 |
| to the second's extreme, in R | **+0.0185** | +0.0092 | +0.0680 | +0.1713 |

## Two defects found in the raw measurement

Neither was anticipated, and both had to be handled before any number could stand.

### A bad print

GC.F on 2026-04-14 shows a one-second open of 4536.00 against a previous close of 4861.70 — gold falling 6.7% in a second. Its own five-minute session that day ranged 4803 to 4870, so 4536 sits **556 bp below the session low**. Gold never traded there.

That single observation carried a 526.3 bp gap and a 6.54 R cost, and it alone moved the mean gap across 348 exits from 0.43 bp to 1.94 bp. A print outside its own day's five-minute range is a vendor error. The test uses independent data the programme already held.

### Sparsity, and a confound that could not be resolved

The vendor stores only seconds that printed. Median density across these days is 75.2% of the window, but 32.9% are under 50% and 13.0% under 25%. On a sparse day two *consecutive stored* seconds can be minutes apart, so a multi-minute move reads as a one-second gap — and the ten largest gaps sat on days with a median of 3,935 stored seconds against an overall median of 13,533.

| population | n | gap mean | trimmed 90% | median | cost R |
|---|---|---|---|---|---|
| all, as fetched | 348 | 1.9449 | 0.2108 | 0.0000 | 0.02697 |
| valid prints only | 347 | 0.4337 | 0.2051 | -0.0000 | 0.00818 |
| valid, density ≥ 50% | 220 | 0.3009 | 0.1246 | -0.0000 | 0.00539 |
| valid, density ≥ 75% | 145 | 0.1458 | 0.0720 | 0.0000 | 0.00440 |
| valid, density ≥ 90% | 96 | 0.1525 | 0.0741 | 0.0000 | 0.00440 |

Restricting to dense days takes the cost from 0.7546 to 0.3114 bp per stop, which looks like removing holes. But sparse days are ALSO more volatile -- median five-minute range 177.5 bp against 130.0 -- and within instruments the cells are one to three observations pointing both ways. The restriction cannot be shown to de-bias rather than to select calm days. The conservative all-valid figure is the headline; the dense figure is the optimistic end of the band. They differ by 0.00137 R.

## Phase 3 — what makes a stop exit expensive

**By opening-range width:** flat. Gap 0.17 to 0.62 bp across quintiles with no ordering, and cost in R between 0.0059 and 0.0125.

**By time of exit:** flat. 0.32 to 0.45 bp across thirds -- which is the opposite of what the morning window showed, where P832 measured +3.491 bp in the earliest third against +0.337 in the latest. The steep decay was a feature of the first ninety minutes, not of the day.

**By instrument — the one real gradient:**

| instrument | n | gap bp | cost R | gapped |
|---|---|---|---|---|
| NQ.F | 30 | 0.0000 | 0.00218 | 0.0% |
| ES.F | 37 | 0.0140 | 0.00379 | 5.4% |
| XAG/USD | 16 | 0.2147 | 0.00429 | 37.5% |
| GC.F | 43 | 0.0859 | 0.00440 | 14.0% |
| NAS100/USD | 18 | 0.2724 | 0.00535 | 83.3% |
| SI.F | 35 | 0.1138 | 0.00617 | 17.1% |
| XPT/USD | 17 | 0.4485 | 0.00627 | 41.2% |
| US30/USD | 13 | 0.2895 | 0.00744 | 53.8% |
| WTICO/USD | 27 | 0.5715 | 0.00778 | 29.6% |
| SPX500/USD | 19 | 0.3135 | 0.00863 | 73.7% |
| US2000/USD | 18 | 0.7828 | 0.01015 | 55.6% |
| XCU/USD | 19 | 0.4727 | 0.01131 | 73.7% |
| BCO/USD | 18 | 1.4088 | 0.01172 | 72.2% |
| XAU/USD | 18 | 1.4055 | 0.02294 | 50.0% |
| XPD/USD | 19 | 1.4443 | 0.02449 | 68.4% |

Liquidity, and it is clean. NQ.F never gaps -- 0 of 30 exits -- ES.F gaps 5.4% of the time and GC.F 14%. The CFDs gap on 30% to 83% of exits. The four CME futures are the four cheapest instruments to exit and the twelve CFDs the dearest, which is the ordering a book-depth story predicts and the opposite of what the entry-side spread ordering showed.

## Phase 4 — a charging convention corrected

P823 measured 0.00122 R over 143 stop EXITS and the cost model charged it to every TRADE. With P(stop) = 0.2017 that over-charges by 4.96×. The correct form is P(stop) x E[cost | stop] + P(time) x half-spread + P(target) x 0, because a target is a limit order and crosses no spread.

Assembled: **0.3107 bp per trade**.

On P831's full deployable panel, 36,862 trades, 2,654 sessions, measured spreads, CME commission, resting-stop entry:

| stop-exit model | bp per trade | net R | t | p |
|---|---|---|---|---|
| P823's 0.0520, charged to every trade | 0.0520 | **+0.01342** | +1.86 | 0.0622 |
| P831's selection-corrected 0.6388 | 0.6388 | **+0.00442** | +0.61 | 0.5388 |
| P832's raw visible 1.5467 | 1.5467 | **-0.00950** | -1.32 | 0.1872 |
| P833 measured, bad print included | 0.6154 | **+0.00478** | +0.66 | 0.5064 |
| P833 MEASURED (headline) | 0.3107 | **+0.00946** | +1.31 | 0.1890 |
| P833 measured, dense days only | 0.2214 | **+0.01083** | +1.50 | 0.1326 |
| zero | 0.0000 | **+0.01422** | +1.98 | 0.0482 |

## Phase 5 — best, most likely, worst

| scenario | bp per trade | net R | t | p | challenge lift |
|---|---|---|---|---|---|
| **best** | 0.2214 | +0.01083 | +1.50 | 0.1326 | +0.155 |
| **most likely** | 0.3107 | +0.00946 | +1.31 | 0.1890 | +0.135 |
| **worst** | 0.5429 | +0.00590 | +0.82 | 0.4129 | +0.085 |

- **best** — restricted to days dense enough that consecutive stored seconds are plausibly adjacent. Optimistic because that restriction may be selecting calm days rather than removing holes.

- **most likely** — the first executable price plus the exit half-spread, on every valid print, with one vendor error excluded.

- **worst** — the adverse extreme of the crossing second on every valid exit -- the worst price printed while the order was live.

**Every scenario is positive.**

## The success criterion

| band | width | share of statistical |
|---|---|---|
| stop slippage, P832 (before) | 0.02199 R | 78% |
| measurement error, now | 0.00107 R | 4% |
| density confound | 0.00137 R | 5% |
| fill-model choice | 0.00493 R | 17% |
| statistical, on the edge | 0.02822 R | 100% |

The stop-exit band fell from 78% of the statistical band to 17%. The success criterion asked for it below statistical uncertainty and it is below it by a factor of six.

## Verdict B

**Realistic stop execution has negligible impact. Measured at 0.3107 bp per trade it costs 0.00476 R against a zero-cost exit, leaving the panel at +0.00946 R (t +1.31). Every scenario from the optimistic to the pessimistic end stays positive, and the whole span is 0.00493 R -- a sixth of the statistical band.**

### Does realistic stop execution materially change the economic conclusion?

**No** -- and it changes it in the opposite direction from the one P832 feared. P832's working figure of 1.5467 bp put the panel at -0.00950 R; the measured 0.3107 bp puts it at +0.00946 R. The sign flips back to positive. What does not change is significance: t +1.31, p 0.189. The edge survives realistic execution on every axis now measured and remains indistinguishable from zero.

**What this closes:** three milestones named stop-exit slippage as the binding unmeasured quantity. It is now measured on 347 valid exits rather than 132 selected ones, its band is 17% of the statistical band, and it is no longer the place to look.

**What remains:** statistical power, exactly where P830 put it. The edge under the best execution the programme can demonstrate is +0.01083 R at t +1.50; under the honest central case +0.00946 R at t +1.31. P830 measured the minimum detectable effect at 80% power as +0.01763 R -- larger than the edge -- and the sessions needed at about a century. No execution work can move that.

---

*1,726 instrument-days and 347 valid afternoon stop exits on 16 instruments for the measurement; 36,862 trades and 2,654 sessions for the economics. Every figure generated from `p833_atlas.json`.*
