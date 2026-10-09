# P825 — Edge Concentration & Capital Acquisition Programme

**Question.** If Aurum trades only its strongest opportunities, does the
existing edge become sufficient to produce reliable payouts?

**Answer: No.** The concentration the question assumes is a property of the
return distribution rather than of the strategy, and the trade-level
selection that would exploit it does not survive its own placebo.

One thing did survive, and it is not concentration.

---

## The tautology this milestone had to avoid first

Ranked by what they actually returned, the top 10% of trades average
**+0.991 R** and the bottom 10% **−1.029 R** — a spread of 2.02 R, the most
impressive-looking number in this programme and entirely worthless. The
ranking is only knowable afterwards, and any heavy-tailed record produces it.

So every concentration measure was computed twice: ex post as the brief asks,
and ex ante on a forecast that existed before the trade. And the ex-post curve
was compared against a null — P822's forced-both-sides population, the same
geometry on the same instruments with the direction chosen at random.

## Q2 — the concentration curve matches its null

| share of trades reaching | strategy | random side |
|---|---:|---:|
| 50% of the curve's peak | 17.8% | 17.0% |
| 75% | 26.8% | 25.6% |
| 90% | 34.0% | 32.8% |
| 100% | 49.6% | 48.7% |

Gini over gains: **0.2589** for the strategy, **0.2761** for the null. The
strategy is fractionally *less* concentrated than no information at all.

**Concentration is a property of the return distribution. It is not a property
of this strategy and there is nothing in it to exploit.**

## Q1 — what a usable ranking actually gives

| | ex post | ex ante |
|---|---:|---:|
| top 10% mean | +0.99098 | +0.02630 (t +2.42) |
| bottom 10% mean | −1.02829 | −0.06569 (t −5.94) |
| **spread** | **+2.01927** | **+0.09199** |

The tradeable spread is **22× smaller**. Note the asymmetry: the model
identifies bad trades far better than good ones.

## Q5, Q10 — selection on the double holdout

Fitted on one set of instruments in an early period, applied to *different*
instruments in a later one.

| keep | n | mean R | t | total R | P(payout) | P(ruin) |
|---:|---:|---:|---:|---:|---:|---:|
| 1% | 222 | +0.04004 | +0.76 | +8.9 | 52.23% | 15.3% |
| 5% | 1,113 | +0.02175 | +0.93 | +24.2 | 48.60% | 31.5% |
| **10%** | 2,227 | **+0.03102** | **+1.85** | +69.1 | 54.17% | 42.3% |
| 20% | 4,455 | +0.01507 | +1.27 | +67.1 | 49.17% | 41.8% |
| 30% | 6,683 | +0.00957 | +0.99 | +64.0 | 37.37% | 61.4% |
| 100% | 22,279 | −0.00536 | −1.02 | −119.3 | 34.67% | 63.6% |

**No band clears t = 2.** Exclusion is the same experiment: dropping the worst
90% gives t +1.82 against keeping the top 10% at t +1.85.

## The payout null nobody computed

Every payout figure from P816 onward was quoted without a null. A
funded-account challenge is close to symmetric — 10% profit against 10%
maximum drawdown — and a driftless series clears it often. Measured by
shifting the daily returns to exactly zero mean, variance untouched:

| policy | P(payout) | **null** | lift |
|---|---:|---:|---:|
| keep all | 34.67% | 39.97% | **−5.30%** |
| keep top 30% | 37.37% | 31.87% | +5.50% |
| keep top 10% | 54.17% | 38.33% | +15.83% |
| keep top 1% | 52.23% | 25.13% | +27.10% |

**The null is 25–40%.** P822's 36.33% and P824's 45.70% were mostly barrier
geometry. Read as a lift, trading everything is *negative*.

A second correction: P(payout) has always been computed by resampling observed
days, which treats the measured edge as certain. Integrating over the sampling
distribution of the mean instead (`uncertainty.py`) moves it by 0.3–3.6 points
— upward, because P(payout) is convex in the edge in this region.

## Q3 — the states carry nothing

Fifteen state definitions, each with its best level chosen on the early period
and reported on the late one:

- **6 of 15** still positive out of sample
- **0 of 15** reach t = 2
- `on_alignment`, chosen as the best level in sample, came back at **t −2.97**

## Q4 — where profitability originates

| asset class | n | mean R | t | total R |
|---|---:|---:|---:|---:|
| index | 15,662 | +0.01613 | +2.64 | +252.6 |
| metal | 15,637 | +0.00838 | +1.37 | +131.1 |
| energy | 6,776 | +0.00245 | +0.23 | +16.6 |
| **fx** | **33,287** | **−0.02448** | **−5.51** | **−815.0** |

FX is 47% of the panel and loses 815 R. Only 2022 of eleven years is
meaningfully positive (t +1.89); 2017 is the worst (t −1.99).

## Q9 — the live-rules simulation

Threshold set on the training period and frozen; each day the engine takes
whatever clears it.

| threshold | trades | days | mean R | t | P(payout) | null | lift |
|---|---:|---:|---:|---:|---:|---:|---:|
| top 10% | 2,637 | 615 | +0.02160 | +1.41 | 47.80% | 35.67% | +12.13% |
| top 5% | 1,444 | 467 | +0.02522 | +1.22 | 49.63% | 33.23% | +16.40% |
| top 1% | 314 | 177 | +0.05466 | +1.26 | 67.00% | 28.97% | +38.03% |

The lifts are large. The edges behind them are not significant.

## Q11 — refutation

**The concentration finding fails three ways.**

| test | result |
|---|---|
| placebo — shuffle the ranking within instrument | 95th percentile **+0.03770** against the real +0.03102, **p = 0.1247** |
| multiplicity — seven bands tried | raw p 0.0320, Bonferroni **0.2237** |
| leave-one-year-out | band moves between +0.01682 and +0.04149 |

Selecting any small slice of a heavy-tailed distribution produces a high mean
by chance. That is exactly what the placebo measures, and the real selection
does not beat it.

## What survived, and it is not concentration

Q4's decomposition produced a single pre-specified hypothesis: drop FX. One
test, decided before the holdout was touched, motivated by t −5.51 in sample
and by the same direction in P822 and P824.

| universe | n held out | mean R | t |
|---|---:|---:|---:|
| all 28 | 22,279 | −0.00536 | −1.02 |
| **no FX** | 12,258 | **+0.01341** | **+1.92** |

Without *any* trade-level selection. And it is far more stable than the
concentration band:

- leave-one-instrument-out: **0 of 16** drops turn it negative (+0.00976 to +0.01588)
- leave-one-year-out: every year-drop stays positive (+0.00867 to +0.01695)
- **placebo**: is "not FX" special, or would any half do? Thirty random
  16-instrument universes, each re-run through the full double holdout,
  average **−0.00475** with a 95th percentile of **+0.00757** against the real
  **+0.01341**. **p = 0.0323.** Dropping FX is specifically right.

And on the objective the brief names:

| | P(pass) | P(payout) | P(ruin) |
|---|---:|---:|---:|
| no FX, 0.25% risk | 56.1% | **49.98%** | **35.7%** |
| zero-edge null | — | 36.40% | 48.9% |
| **lift** | | **+13.58%** | **−13.2%** |

**The edge is concentrated by asset class — a property of the universe — not
by trade quality, which is what the brief asked about.**

It still does not clear t = 2 (+1.92), and halving the universe halves the
trade count, which a challenge expiry cares about. But it is the only thing in
this milestone that improved anything and then survived being attacked, and it
costs nothing to adopt: it is a list of instruments not to trade.

---

## Corrections this milestone makes to the programme

1. **P(payout) has been reported since P816 without a null.** The zero-edge
   null is 25–40%. Several previously reported figures are negative as lifts.
2. **P(payout) was computed conditional on the measured edge being correct.**
   `uncertainty.py` integrates over its sampling distribution instead.
3. **Concentration statistics require a null.** Ex-post concentration is
   distributional and the programme should not quote it again.

## Reproduction

| what | where |
|---|---|
| concentration geometry and its null | `apps/core/scripts/research/p825/concentration.py` |
| unconditional payout | `apps/core/scripts/research/p825/uncertainty.py` |
| the engine and the answer | `apps/core/scripts/research/p825/engine.py` |
| eight atlases | `docs/evidence/p825/p825_atlas.json` |

Panel: 71,362 trades, 28 instruments, 2016–2026. Costs on P824's corrected
model. No numpy, scipy, pandas or sklearn.
