# P827 — Information Source Discovery

**Question.** The bottleneck is no longer conversion. It is information quality.
What information source contains more predictive power than the opening range?

**Answer: none of them.** Thirty-six candidate sources were inventoried, thirteen
were reachable, thirty-four reference instruments were loaded, and **317 strictly
causal cross-market features** were measured against four targets on a held-out
period. On the target that pays — the trade's net R — the entire family produces
**zero features clearing a Bonferroni bar, on every one of the thirteen sources.**

The one apparently enormous result, execution cost at |t| = 24.13 with 114 hits,
was **the opening range measured upside down.**

---

## Q1 — the inventory

| grade | n | what it means |
|---|---:|---|
| MEASURABLE | 19 | served by the vendor, already fetched |
| PROXY | 7 | a bar-level footprint standing in for the real thing |
| CONSTRUCTED | 4 | built here from served series |
| UNAVAILABLE | 6 | probed and absent |

The six absences were probed directly rather than assumed:

| source | result |
|---|---|
| VIX | `VIX`, `^VIX`, `VIXY`, `UVXY`, `VXX` — all 404 or 400 |
| DXY | `DXY`, `UUP`, `USDX` — all 404 |
| yield curve | TLT is the long end alone; no 2y or 10y series |
| market internals | TICK, TRIN, advance–decline are exchange internals |
| dealer positioning | needs a venue feed |
| gamma / options positioning | needs an option chain with open interest |

A **404 rather than a 401** means the endpoint answered and the key
authenticated. These are clean negatives, not estimates.

Two further references the vendor nominally serves turned out to be effectively
unserved and were excluded with their coverage recorded, not quietly dropped:
**JP225USD at 0.7%** and **HK33HKD at 7.1%** of sessions.

## Q2 — the feature layer, and the rule that makes it causal

The ORB decision lands at **10:00 Eastern**, when the opening range closes. So
for any *other* instrument two things are legitimately known: every previous
session, and everything today up to 10:00 — including that instrument's own
09:30–10:00 window, and, for anything trading around the clock, the whole
overnight.

The second has never been used by this programme. Not "what did treasuries do
yesterday" but "what are treasuries doing right now, while my opening range
forms".

| | |
|---|---|
| references | 34 across 13 sources |
| sessions | 2,821, 2016-01-04 → 2026-09-29 |
| features built | 337 (317 measured, 299 dense) |
| right edge | half-open: nothing stamped at or after 10:00 ET on the decision day |

Round-the-clock references are assigned to sessions on the 17:00→17:00 Eastern
convention, so a session carries the Asian and European hours that *precede* its
own US open — which is what makes DAX, EuroStoxx and FTSE genuinely upstream
rather than contemporaneous.

## The methodological point that governs every number below

An intermarket feature takes **one value per session** and is then attached to
every instrument traded that session. On a sixteen-instrument universe that is
sixteen copies of the same number. Treat them as sixteen observations and the
standard error shrinks by four, the t-statistic quadruples, and a feature with
no content clears any threshold you like.

Every statistic here therefore **resamples sessions, not trades** — analytically,
via a cluster-robust variance that collapses to three numbers per session. That
collapse is also what makes the placebos affordable: a permutation costs
O(sessions), not O(trades).

## Q3, Q4, Q6 — content, after every confound is removed at once

Three confounds, all removed rather than argued about: the **divisor** (targets
measured in basis points as well as in R), **composition** (targets rank-demeaned
within instrument), and **replication** (inference clustered on the session).

| target | max \|t\| | clearing \|t\| > 3.76 |
|---|---:|---:|
| net outcome, in R | 3.64 | **0** |
| net outcome, in bp | 2.95 | **0** |
| direction, in R | 2.86 | **0** |
| direction, in bp | 3.06 | **0** |
| magnitude, in R | 4.16 | 2 |
| magnitude, in bp | 6.03 | 36 |
| *the opening range itself* | *19.94* | *80* |

Every source, on the only target that pays:

| source | features | max \|t\| | hits |
|---|---:|---:|---:|
| dollar | 73 | 3.64 | 0 |
| equity index | 24 | 3.19 | 0 |
| treasuries | 8 | 3.13 | 0 |
| sector rotation | 24 | 3.11 | 0 |
| size / breadth | 8 | 3.07 | 0 |
| emerging markets | 8 | 2.96 | 0 |
| metals | 24 | 2.81 | 0 |
| foreign session | 30 | 2.77 | 0 |
| energy | 30 | 2.50 | 0 |
| leveraged risk | 16 | 2.10 | 0 |
| softs | 33 | 2.00 | 0 |
| risk-on / risk-off | 21 | 0.90 | 0 |

The spread between the best and the worst source is smaller than the spread
between two placebo draws.

## The cost result, and why it was not one

The first scan found execution cost spectacularly predictable: **114 of 375
features clearing Bonferroni, the best at |t| = 24.13**, where a pure-noise
family of the same size reaches 4.54. It would have been the headline of the
milestone.

It was the denominator. Cost in R is

```
cost_R  =  spread in price  /  stop width
```

and **the stop width is the opening range** — the thing that has just finished
forming when the decision is taken.

| check | value |
|---|---:|
| rank corr( cost in R , stop width ), per instrument | **−1.0000** |
| instruments where it is exactly −1.0000 | **16 of 16** |
| within-instrument variance of log spread in bp | **0.0000** |
| within-instrument variance of log stop width in bp | 0.2680 |
| share of log-cost variance coming from the divisor | **100%** |

The panel's spread is `2.0 ×` a per-instrument constant in basis points,
measured by P820 for **six** instruments and set to their median **0.3312 bp**
for the other **twenty-two** — so 22 of 28 instruments carry the same assumed
**0.6624 bp**, palladium and EUR/USD alike. (The `2.0` is P823's double count;
P827 applies the `0.5 ×` correction.)

Project the observable stop width out and the result collapses:

| | max \|t\| | hits |
|---|---:|---:|
| cost in R, as first measured | 24.13 | 114 / 375 |
| cost after the observable divisor is removed | 4.54 | **4 / 317** |
| *what a pure-noise family of the same size reaches* | *4.54* | — |

The surviving maximum **equals the placebo ceiling to two decimals.**

This is the programme's recurring failure — a quantity standing on both sides of
a comparison — found for the tenth time since P819, and the first time in the
**targets** rather than in the features. P826 lost a mechanism to the same error
one milestone ago.

**Correction to carry forward:** cost variation in the P822 panel is a geometry
artefact, not measured market data. Any future work on cost must measure a real
time-varying spread, which the one-second tape supports for six instruments only.

## Q10 — the incumbent against the challengers

One real thing survived the denominator test: cross-market morning range
forecasts **how big today's move will be in basis points**. That is genuine — and
it is not new, because volatility co-movement has been known for forty years.
The question is whether it says anything the opening range has not already said.

| on the day's absolute move, in bp | \|t\| | features clearing the bar |
|---|---:|---:|
| the instrument's **own opening range** | **7.71** | — |
| best cross-market, raw (`GLD_rng_ow`) | 6.07 | **37 / 299** |
| best cross-market, **own opening range projected out** | 4.27 | **2 / 299** |
| *reverse check: own OR after `GLD_rng_ow` projected out* | *4.22* | — |

Thirty-seven becomes two. The two survivors — `USDCHF_rng_prev` at 4.27 and
`AUDUSD_rng_prev` at 3.80 — sit on the noise boundary. And the reverse check
rules out an ordering artefact: the opening range still reaches 4.22 after the
best cross-market feature is removed from the target, while cross-market drops
to 4.27 after the opening range is.

On the target that pays:

| net outcome in R, within instrument | \|t\| | hits |
|---|---:|---:|
| the instrument's own opening range | 3.91 | — |
| best cross-market, raw | 3.86 | 1 / 299 |
| best cross-market, own OR projected out | 3.17 | **0 / 299** |

## The two placebos, and why the second one exists

Shuffling each feature independently destroys the family's internal correlation
and inflates the largest statistic a null family can reach. That is the right
control for claiming something *is* there and the **wrong** one for claiming
nothing is — an inflated ceiling hides a real effect instead of exposing it. So
the whole family was re-run under a permutation of the **session labels**,
applied once to every feature, which keeps three hundred mostly-redundant "how
big was this morning" features as correlated as they really are.

| target | real max \|t\| | feature | corr-preserving 95th | **FWER p** | independent 95th |
|---|---:|---|---:|---:|---:|
| net outcome | 3.64 | `NZDUSD_rng_ow` | 3.72 | **0.0675** | 3.95 |
| direction | 2.86 | `SMH_rng_prev` | 3.66 | **0.5650** | 4.03 |
| magnitude, bp | 6.04 | `GLD_rng_ow` | 3.68 | **0.0000** | 3.73 |

400 replications. The gap between the two nulls is not cosmetic: on net outcome
it is the difference between 3.95 and 3.72, which is the difference between a
comfortable negative and a marginal one.

**And the net-outcome result turns on a secondary choice.** Centring the target
within instrument over the whole panel gives |t| = 3.64 and p = 0.0675. Centring
over the test period alone — which lets the test set choose its own zero — gives
|t| = 3.86 and **p = 0.0275**, on the other side of the line. The full-panel
version is the defensible one and is what the table reports, but a result that
flips on the centring window is not a result, and both are recorded rather than
only the flattering one.

## Q7, Q8, Q9 — robustness

Selection on eight instruments in the early period, applied to the **other eight**
in the late period.

| target | sign agreement | best \|apply t\| | persistence across test halves |
|---|---:|---:|---:|
| net outcome | 8 / 10 | 2.69 | 8 / 10 |
| direction | 5 / 10 | 1.40 | 6 / 10 |
| magnitude | 9 / 10 | 3.10 | 6 / 10 |

Direction is a coin flip. The 8/10 on net outcome looks better than it is: **four
of the ten are the same reference instrument** (natural gas) and five are the
same quantity (morning range), so ten selections are not ten independent tests —
and the largest effect that transfers is |t| = 2.69, below any sensible bar for a
299-feature search.

## Q5 — can the weak features combine?

A family of weak signals can in principle combine into a strong one, so the whole
pipeline was run: ridge on the fit period's top-K features, K swept over eight
values, three keep-shares, scored out of sample.

| | |
|---|---:|
| unfiltered universe, held-out period | +0.01236 R at t +0.97 |
| best combination (K = 1, keep 25%) | **+0.05428 R at t +2.14** |
| the same pipeline on shuffled sessions, 40 reps | median t +1.77, 95th **+2.65**, max +2.72 |
| **family-wise p over the whole pipeline** | **0.225** |

The winning K was **1** — a single feature at the most aggressive keep-share,
after twenty-four grid points of search. That is what a search finding noise
looks like, and the pipeline placebo agrees.

## Q11 — the payout number, and the control that disposes of it

The winning filter lifts the held-out payout probability from **55.0%** to
**89.6%**, with ruin falling from 30.9% to **7.0%**. Taken alone that is the best
number in the programme.

It needs two controls and survives neither. Its selection t of +2.14 sits inside a
placebo band whose 95th percentile is +2.65. And — the point that matters more —
**selecting a quarter of sessions changes the barrier problem itself.** Fewer
trading days means fewer chances to breach a drawdown limit before reaching a
profit target. The zero-edge null printed beside each number controls for the
*series*; nothing in it controls for the *pipeline*.

So the entire pipeline was re-run on shuffled sessions, 25 times, and the payout
of each shuffled winner recorded:

| | payout | lift over its own zero-edge null |
|---|---:|---:|
| unfiltered deployable universe | 55.0% | +21.1% |
| **best real cross-market filter** | **89.6%** | **+52.4%** |
| noise filters: median | 80.2% | +44.8% |
| noise filters: 95th percentile | 95.4% | +62.6% |
| noise filters: maximum | **96.1%** | **+63.0%** |
| | **p = 0.280** | **p = 0.360** |

A filter that knows nothing, built by the same search on shuffled sessions,
beats the real one more than a quarter of the time. The *first* noise draw
reached 91.64% at +55.16% lift.

**Second correction to carry forward.** P825 established that a driftless series
clears a symmetric prop challenge 25–40% of the time, so every payout probability
must be read against a zero-edge null. P827 adds the other half: **any session
filter that keeps a quarter of days inflates the measured payout to 80% whether
or not it knows anything.** A zero-edge null controls for the series. Only a
pipeline placebo controls for the selection.

## Q12 — the grand ranking

Thirteen reachable sources, ranked by the only thing that matters, and the
ranking is flat because the quantity being ranked is noise:

| rank | source | features | max \|t\| on net outcome | hits |
|---:|---|---:|---:|---:|
| 1 | the instrument's own opening range | 1 | **3.91** | — |
| 2 | dollar | 73 | 3.64 | 0 |
| 3 | equity index | 24 | 3.19 | 0 |
| 4 | treasuries | 8 | 3.13 | 0 |
| 5 | sector rotation | 24 | 3.11 | 0 |
| 6 | size / breadth | 8 | 3.07 | 0 |
| 7 | emerging markets | 8 | 2.96 | 0 |
| 8 | metals | 24 | 2.81 | 0 |
| 9 | foreign session | 30 | 2.77 | 0 |
| 10 | energy | 30 | 2.50 | 0 |
| 11 | leveraged risk | 16 | 2.10 | 0 |
| 12 | softs | 33 | 2.00 | 0 |
| 13 | risk-on / risk-off | 21 | 0.90 | 0 |

The incumbent is first on a single feature. The challengers have 299 between them
and a correlation-preserving null whose 95th percentile is 3.72.

## Q13 — what would refute this

Four things, none of them reachable with the data in hand, and that is the useful
part of the result:

1. **A real time-varying spread.** The panel's spread is a per-instrument
   constant, so cost could not be studied here even in principle. The one-second
   tape supports six instruments. Measure a session-by-session spread on those
   six and the cost question becomes answerable for the first time.
2. **VIX, the yield curve, or market internals.** All three are absent from this
   vendor and all three are the sources a practitioner would reach for first.
   Their absence is the largest untested hypothesis in the milestone.
3. **An option book.** Gamma and dealer positioning are the only candidate
   sources with a mechanism that would act *on the opening range itself* rather
   than alongside it.
4. **Intraday rather than daily resolution.** Everything here collapses the
   reference to one number per session. A feature that mattered only in the last
   five minutes before 10:00 would be averaged away.

## The answer

> **The single most valuable source of predictive information available to Aurum
> is the instrument's own opening range. It is also the only one.**

Thirty-four reference instruments across thirteen economically distinct sources
add nothing to direction (p = 0.57), nothing reliable to net outcome (p = 0.068),
and two features out of 299 to the size of the day's move once the opening range
is accounted for — which is where a pure-noise family of the same size already
sits.

The bottleneck was never information quality. P824 found the cost floor, P825
found that concentration is geometry, P826 found the one universe that clears
t = 2, and P827 finds that the market outside the instrument has nothing to add.
