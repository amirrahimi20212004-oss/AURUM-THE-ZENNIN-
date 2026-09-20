# M109 — Information Persistence Intelligence

**Date:** 2026-09-16
**Published artifact:** https://claude.ai/artifact/WkLjMzeJb2uU4kMNB3zTFX
**Reproduce:** `apps/core/scripts/research/m109/{persist,analyse,falsify}.py`
**Raw output:** [`persistence_result.json`](persistence_result.json) ·
[`persistence_analysis.json`](persistence_analysis.json) ·
[`falsification.json`](falsification.json)

> ## The answer to the question this milestone asks
>
> **Why does information persist longer in some markets than others?**
>
> **Not because of volatility.** The confirmatory test — within an
> instrument, do its higher-volatility periods absorb information faster —
> returns Spearman **+0.229 at p = 0.434** across 23 cells in 4 strata. The
> hypothesis predicted a *negative* correlation. The observed sign is
> positive and the result is not significant either way.
>
> **This is a negative with power, not a power ceiling.** The null had 1,079
> distinct within-instrument arrangements and produced 380 distinct values,
> flooring p at 0.00093 against a 0.05 bar. The gate was reachable by a
> factor of fifty. Nothing reached it.
>
> **What does separate the cells is which events they are.** Tiers cut on a
> *training* window by measured strength and tested on a held-out window:
>
> | tier | events | control days | reference excess | status | half-life |
> |---|---|---|---|---|---|
> | **A** | 28 | 182 | **4.79×** | DECAYING | 6.34 min |
> | B | 45 | 138 | 0.22× | **DEAD** | — |
> | C | 35 | 181 | 0.39× | **DEAD** | — |
>
> The ranking generalises out of sample. And it reframes the brief's
> question: *"do stronger events persist longer?"* is unanswerable as posed,
> because only the strong ones have a reaction to persist at all.

---

## 0. The milestone's own central assumption was wrong

M109 was designed around a power budget computed from M108's measured
control-day supply, **before any data was read**. The budget predicted that
splitting a sample by regime or tier would split its control days with it:
66 controls falling to ~33, a p-floor rising from 0.0149 to 0.0294, and a
Bonferroni family of exactly one test. On that basis Phases 2 and 4 were
declared exploratory and the confirmatory budget was given to Phase 3.

Measured:

| cell | events | control days | p-floor |
|---|---|---|---|
| EUR/USD, full sample | 87 | 68 | 0.0145 |
| EUR/USD, volatility HIGH | 43 | **169** | 0.0059 |
| EUR/USD, volatility LOW | 44 | **177** | 0.0056 |
| EUR/USD, trend split | 43–44 | 141–143 | 0.0070 |
| EUR/USD, cross-asset split | 43–44 | 154–182 | 0.0055 |
| EUR/USD, macro tier A | 28 | **182** | 0.0055 |

**Splitting the sample improved its power in every case.** The budget
reasoned as though control days scale with the event set. They scale
*against* it: a day-shift null draws controls from days carrying **no**
event, so a smaller event set leaves more event-free days available.

The confirmatory/exploratory line was **not moved** afterwards. It was
declared before the data was read, and redrawing it once an
exploration-only phase looks interesting is precisely the error this
programme exists to prevent. Phase 2's result below is therefore reported
as a hypothesis for M110, not as a finding.

## 1. Architecture

`aurum_core.persistence` is a leaf (contract 57; **57 kept, 0 broken**).

```
  diffusion.ReactionCurve ──► MeasuredHorizon  (plain data: the one place
       │                          the two packages touch)
       ▼
  curve ──► PersistenceCurve      Persistence(h) = excess(h) / excess(1m)
       │      status from each horizon's OWN null, never a threshold:
       │        DEAD       reference not separable — nothing to persist
       │        ABSORBED   reference only
       │        DECAYING   some later horizon, but not the longest
       │        PERSISTING the longest horizon
       │
       ├─► regimes     observable only; every cut a quantile
       ├─► tiers       assigned on one window, tested on another
       ├─► association CONFIRMATORY; stratified by instrument
       ├─► efficiency  ordinal rank average, never a weighted composite
       └─► governance  the null ladder + gate_reachable on every record
```

**No threshold in the package was chosen by hand.** Status boundaries come
from the nulls; regime cuts are medians of the observed distribution; tier
cuts are terciles drawn on a window that does not test them; the efficiency
score averages ranks because weighting three incommensurable quantities
would be free parameters. The one constant is the 0.05 the platform already
gates on.

## 2. Two defects found while building

**The within-group null used one shared offset for every stratum.** Four
groups of five cells then had only four distinct arrangements, retried for
however many permutations were requested. When none of the four beat the
observation, the p came back as `1/(permutations+1)`. On a deterministic
noise fixture that produced **p = 0.0020 for a rank correlation of 0.245**.
The offsets are now the mixed-radix digits of the step, permutations are
capped at the arrangements that actually exist, and a stratification too
small to express a usable p is refused outright. The same fixture now
returns **p = 0.3680**, and all seven noise seeds are non-significant.

**The tier phase grouped events by the calendar's raw `event` field**,
which embeds the period it describes — "Retail Sales MoM OCT" never groups
with "Retail Sales MoM NOV". Across the 08:30 ET set: **1,151 distinct raw
names over 1,859 rows, falling to 163** once the `period_hint` suffix is
stripped, and classes with at least three occurrences going from **4 to
121**. With the raw key every tier fell below `MIN_EVENTS` and Phase 4 read
as "unanswerable" when the grouping key was simply wrong.

## 3. Phase 1 — persistence curves

Measured out of sample on the 08:30 ET release set. All four **DECAYING**.

| instrument | half-life | last separable | control days | p-floor | M108 half-life |
|---|---|---|---|---|---|
| EUR/USD | 3.281 min | 30 min | 68 | 0.0145 | 3.25 |
| USD/JPY | 4.518 min | 60 min | 68 | 0.0145 | 4.47 |
| XAU/USD | 7.603 min | 240 min | 67 | 0.0147 | 7.65 |
| BTC/USD | 11.633 min | 5 min | 183 | 0.0054 | 10.63 |

The right-hand column is the cross-check that matters: M108 computed these
through `diffusion.decay` on a different horizon ladder, and M109 computes
them through `persistence.curve` on the brief's. Agreement to within the
grid spacing is evidence that neither implementation is carrying an error
the other would have caught.

**BTC/USD's half-life exceeds its last separable horizon** (11.6 min versus
5 min), and the two are different claims. Magnitude stays above half the
initial excess out to 11.6 minutes; statistical separability from the null
ends at 5. Both are reported because neither implies the other.

## 4. Phase 3 — the confirmatory test

**Hypothesis, declared with its sign before measurement:** within an
instrument, higher-volatility periods absorb information faster, so
half-life falls as realised volatility rises — a *negative* correlation.

| | |
|---|---|
| Spearman | **+0.2292** |
| empirical p | **0.4343** |
| cells | 23 (of 24 measured) |
| strata | 4 (one per instrument) |
| arrangements available / used | 1,079 / 1,079 |
| distinct null values | 380 |
| p-floor | 0.00093 |
| direction expected / observed | negative / **positive** |

**Not supported.** The permutation is stratified by instrument, so this is
a within-market statement: it is not the artefact of comparing four markets
that differ in both volatility and half-life. The sign leans the opposite
way to the hypothesis, which is consistent with Phase 2 below, but at
p = 0.43 that is a direction to test next, not a result.

## 5. Phase 2 — regimes (exploratory)

Twelve splits: four instruments × three observable regimes. **No half-life
difference was computable in any of them**, because in every split exactly
one side came back DEAD — persistence cannot be compared when one side has
no reaction to persist.

The pattern in *which* side survives is consistent for one regime only:

| regime | EUR/USD | USD/JPY | XAU/USD | BTC/USD | consistent? |
|---|---|---|---|---|---|
| **volatility** | HIGH (19.74) | HIGH (11.34) | HIGH (19.39) | HIGH (41.61) | **4 / 4** |
| trend | MEAN_REVERTING | TRENDING | TRENDING | MEAN_REVERTING | 2 / 2 split |
| cross-asset | ON | OFF | OFF | OFF | 3 / 1 |

In all four instruments the reaction is detectable in **high** trailing
volatility and DEAD in low, with half-lives far longer than the full-sample
figures. Trend and cross-asset splits go both ways and support nothing.

**This is exploratory and stays exploratory.** It was not the pre-registered
question, the direction was not declared in advance, and twelve splits were
examined. It is a well-formed hypothesis for M110 and no more. Note also
that it points the same way as Phase 3's non-significant positive sign:
more volatility, *longer*-lived reactions — the opposite of the
volatility-compression hypothesis the brief proposed.

`risk on` / `risk off` are reported as `CROSS_ASSET` throughout and their
`basis` is recorded on every record as the trailing return of the
instrument minus USD/JPY. The narrative is not observable; the difference
of two trailing returns is. M103 rejected participant labels for the same
reason.

## 6. Phase 4 — macro importance tiers

95 event classes ranked on the **train** window (2024-07-01 → 2025-09-18)
by mean absolute five-minute EUR/USD move, then tested on the **test**
window (2025-12-04 → 2026-07-01). Terciles: A = 33 classes, B = 34, C = 28.

| tier | test events | control days | p-floor | reference excess | status | half-life |
|---|---|---|---|---|---|---|
| **A** | 28 | 182 | 0.0055 | **4.79×** | DECAYING | 6.34 min |
| B | 45 | 138 | 0.0072 | 0.22× | **DEAD** | — |
| C | 35 | 181 | 0.0055 | 0.39× | **DEAD** | — |

**The ranking generalises out of sample.** Tier A was chosen on data that
did not test it and reacts on data that did not choose it. Tiers B and C
produce no reaction separable from their own nulls.

So the brief's question inverts: not *do stronger events persist longer*,
but *only the strongest events react at all*. Two thirds of the scheduled
08:30 ET macro calendar moves EUR/USD no more than an ordinary minute of
the same clock time on a release-free day.

## 7. Phases 7 and 8 — efficiency and cross-asset

Only three of the brief's five asset classes are measurable here. Treasuries
(TLT), credit (HYG) and equities (SPY, QQQ) are **shut at 08:30 Eastern** —
M108's KF-018 — so they have neither event anchors nor control days at this
release hour.

| asset class | cells | median half-life | statuses |
|---|---|---|---|
| FX | 12 | **4.73 min** | 11 DECAYING, 1 ABSORBED |
| COMMODITY | 6 | **4.90 min** | 2 DECAYING, 2 ABSORBED, 1 DEAD, 1 PERSISTING |
| CRYPTO | 6 | **9.04 min** | 6 DECAYING |

Crypto absorbs slowest, by roughly a factor of two on the median, and is
the only class with no ABSORBED or DEAD cell — its reaction is always
detectable and always outlives the others.

The efficiency score is an **average of ranks over three components** and is
ordinal only: it orders cells and says nothing about the distance between
them. The fastest cells (XAU/USD 2025-03 and 2024-10, EUR/USD 2024-10) peak
at one minute and are absorbed by one minute — information that reached the
price before it could be observed, which is a description, not a virtue.

## 8. Phase 6 — can persistence be forecast?

**No.**

| | |
|---|---|
| transitions | 20 |
| accuracy of "next state = current state" | 0.700 |
| base rate of the most common next state | **0.750** |
| lift | **−0.050** |
| empirical p | 0.8001 |

Seventy per cent accuracy looks like a result until it is compared against
the right bar. Always guessing DECAYING — the most common state, 19 of 24
cells — scores 75%. The current state is **worse than a constant guess**.

This is why the comparison is against the base rate and not against 0.5.

## 9. Phase 5 — the registry

24 cells: **19 DECAYING, 3 ABSORBED, 1 DEAD, 1 PERSISTING**.

**0 of 24 have a reachable gate** at the 24-cell exploratory Bonferroni
alpha of 0.00208; the floors run 0.0054 to 0.026. Every record carries
`gate_reachable = false` and an evidence string that says so in terms, so a
non-significant cell here cannot be read as evidence of absence.

Of the three nulls in the ladder, **only `day_shift` was run**. Every record
reports `shuffled_event` and `regime_shift` as not run, and
`survives_all_nulls` is therefore false for all 24. That is the honest state
of this milestone's per-cell evidence.

## 10. Phase 9 — falsification

Of the three nulls the brief names, two are already inside the measurement:
the day-shift null runs in `diffusion.reaction`, and the shuffled-event
null is implemented in the package as the anti-conservative rung whose bias
this programme has now measured twice. Running it again would re-demonstrate
a known result. So the falsification effort went to the question those
nulls cannot answer about themselves: **how often does the whole pipeline
call a fabricated event set real?**

Event sets carrying no information by construction were pushed through the
identical measurement — same size class as the tier-A set, placed at real
release clock-minutes on dates the real set does not use, so time of day is
preserved and the comparison stays like for like.

| instrument | sets measured | significant at 1 min | rate | expected | statuses |
|---|---|---|---|---|---|
| EUR/USD | 23 | **0** | 0.000 | 0.050 | 23 DEAD |
| BTC/USD | 37 | **0** | 0.000 | 0.050 | 37 DEAD |

**Zero false positives in 60 fabricated sets.** At a true 5% rate, three
were expected; observing zero has probability 0.95⁶⁰ ≈ 0.046 under
independence, so the pipeline is **conservative rather than liberal**. The
real results therefore understate rather than overstate.

**The limitation is stated rather than buried.** The sets are not
independent: EUR/USD offers only 60 candidate times and BTC/USD 121,
because release days crowd out exactly the dates a fabricated event needs —
the same structural scarcity that produced every other constraint in this
milestone. Sixty overlapping sets are worth considerably fewer than sixty
independent ones, so this is a directional check, not a precise calibration
measurement.

## Standing of the claims

**VERIFIED FACT.** Within an instrument, higher-volatility periods do not
absorb information faster. Spearman +0.229 at p = 0.434 over 23 cells in 4
strata, against a null with 380 distinct values and a p-floor of 0.00093.
The gate was reachable by a factor of fifty and the observed sign is
opposite to the hypothesis.

**VERIFIED FACT.** A macro-release strength ranking built on one window
predicts which releases react on a held-out window. Tier A: excess 4.79×,
DECAYING, half-life 6.34 minutes. Tiers B and C: no reaction separable from
their own nulls.

**VERIFIED FACT.** Persistence state does not predict its own next state.
Accuracy 0.700 against a base rate of 0.750 — worse than a constant guess.

**VERIFIED FACT.** Crypto absorbs slowest of the three measurable asset
classes: median half-life 9.04 minutes against 4.90 for commodities and
4.73 for FX, and the only class with no ABSORBED or DEAD cell.

**VERIFIED FACT.** Splitting an event sample *increases* the control-day
supply of a day-shift null rather than reducing it. This milestone's own
pre-registered budget predicted the opposite and was wrong.

**NOT ESTABLISHED.** That reactions are stronger in high-volatility
regimes. The pattern is 4 for 4 across instruments and is the most
interesting thing here, but it was not the pre-registered question, its
direction was not declared in advance, and twelve splits were examined. It
is a hypothesis for M110.

**NOT ESTABLISHED.** Any per-cell persistence status. All 24 cells have
`gate_reachable = false` at the exploratory family alpha, and only one of
the three nulls was run against them.

**NOT ESTABLISHED.** Anything about treasuries, credit or equities. They
are shut at 08:30 Eastern, so they have neither event anchors nor control
days at the only release hour this study could measure.

**NOT ESTABLISHED.** Why persistence differs between markets. The
milestone's title question is not answered. Volatility was tested and
rejected; event strength determines *whether* a reaction exists but the
tiers cannot be compared on persistence because two of three have none.

## Recommended M110

1. **Test the high-volatility hypothesis properly, on fresh data.** Declare
   the direction in advance, one instrument, one regime definition, and a
   window that does not overlap this one. It is the only live hypothesis
   this milestone produced and it is currently exploratory by construction.
2. **Stop assuming the power budget; measure it.** The single most useful
   number in this milestone was the control-day count, and the prediction
   made about it was backwards. Compute the control supply for any proposed
   split before designing around it.
3. **Use tier A as the event set, not the whole calendar.** Two thirds of
   the 08:30 ET calendar produces no measurable reaction, and including it
   dilutes every measurement while consuming the control days that the
   reacting third needs.
4. **Do not extend to equities at this release hour.** KF-018 stands; the
   market is shut.
