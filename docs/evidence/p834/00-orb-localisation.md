# P834 — ORB Edge Localisation

**Question.** If ORB possesses a real edge, where is that edge
concentrated?

**Answer. Nowhere this study can defend. Verdict A.**

The pre-registered grid — 52 instruments × four five-minute
opening-range lengths, plus 28 instruments at a one-minute range, 236
cells counted before the first was run — produced 193 cells and
574,523 trades. On the evidence-grade subset the expectancy is
**+0.00140 R per trade at a day-clustered t of +0.36**, on 365,987
trades over 4,696 sessions.

---

## The finding that reorganised the study

Phase 2 swept the opening range over 1, 5, 15, 30 and 60 minutes with
everything else frozen. The result was monotone, and in the direction
the programme had been hoping for since P811:

| range | bars of its own tape | gross R | net R | t |
|---|---|---|---|---|
| 1 min | 1 | +0.07343 | +0.03617 | +6.55 |
| 5 min | 1 | +0.03609 | +0.02050 | +6.88 |
| 15 min | 3 | +0.00571 | −0.00083 | −0.31 |
| 30 min | 6 | +0.01027 | +0.00260 | +1.10 |
| 60 min | 12 | +0.00541 | +0.00452 | +2.39 |

The two cells that look like an edge are the two that occupy a
**single bar of their own tape**. That is the shape of an artefact, so
the ladder was re-run as a control before any of it was believed.

### Control one: the same range, two resolutions

Twenty-one instruments have both a one-minute and a five-minute tape.
Running 5, 15, 30 and 60-minute ranges on both, on the sessions both
serve:

| range | cells | mean(1m tape − 5m tape) | t | lower on the finer tape |
|---|---|---|---|---|
| 5 | 21 | −0.03424 | −12.44 | 21/21 |
| 15 | 21 | −0.00390 | −4.29 | 16/21 |
| 30 | 21 | −0.00210 | −2.57 | 15/21 |
| 60 | 21 | −0.00030 | −0.67 | 11/21 |

The penalty for seeing the session properly is a near-perfect function
of how few bars make up the range. At one bar it is −0.034 R, **larger
than the cell's entire net expectancy**. At twelve bars it is zero.

### The mechanism, measured rather than assumed

The exit convention cannot be the cause. `evaluate` checks the stop
before the target, so a bar touching both resolves as a loss, which
makes a coarser bar *more* pessimistic. The direction is wrong.

It is the entry. On 33,699 paired sessions at a five-minute range:

| | share | 5m tape | 1m tape |
|---|---|---|---|
| direction agrees | 94.5% | +0.03526 R | +0.03887 R |
| direction differs | 5.5% | −0.02133 R | **−0.69837 R** (t −42.3) |

Those 5.5% of sessions carry **110%** of the total gap — more than all
of it, because on the agreeing 94.5% the coarse tape is slightly
conservative, exactly as the stop-first convention predicts.

They are the whipsaw sessions: price leaves the range on one side,
comes back, and leaves on the other. The honest trade is the first
break and it loses almost certainly. The coarse tape does not have to
take it, because a five-minute bar that breaks both sides does not say
which came first, and P828's convention breaks the tie **by the bar's
own close** — five minutes of information that does not exist at the
moment of the break.

### Control two: the one-minute range against the one-second tape

The one-minute range is the same shape one tape finer, and it was the
strongest-looking family in the study. Eighteen instruments have a
one-second cache; on 2,190 sessions the two tapes disagree about the
break direction on **6.5%** of them, and on those the honest direction
returns −0.535 R against the one-minute tape's −0.183. The look-ahead
is **+0.02706 R day-clustered, t +2.63, interval +0.007 to +0.047** —
against a cell family whose net expectancy was +0.036 R.

Four guards each changed that answer and are recorded in `onesec.py`:
the Eastern clock's sign, which placed the open in the pre-market and
gave a 47.9% disagreement rate; nineteen cached days beginning after
the entry minute; four seconds that leave the range on both sides; one
break past the cached window.

### The ladder, after both controls

| range | net R | status |
|---|---|---|
| 1 min | +0.00911 | corrected, unverified |
| 5 min | −0.00187 | 21 re-measured, 22 unmeasurable |
| 15 min | −0.00083 | stands |
| 30 min | +0.00260 | stands |
| 60 min | +0.00452 | stands |

Flat. **The entire "shorter range is better" pattern that P811 and
P818 both reported was the entry bar being used twice — once to choose
the direction and once to score it.** Ninth sighting of this
programme's recurring failure mode.

---

## Where the edge is, and is not

### By instrument (31 with a measured spread, pooled over the cleared ranges)

Best: SOXL +0.03356 (t +3.17), US2000/USD +0.03371 (t +3.11),
XAU/USD +0.02724 (t +2.69), XPT/USD +0.02403 (t +2.20).

Worst: **SPY −0.03446 (t −3.89)**, SLV −0.01601 (t −1.95),
SI.F −0.01830 (t −1.77), ES.F −0.01708 (t −1.51).

SPY's −3.89 is more extreme than SOXL's +3.17. With 31 instruments and
no edge anywhere, the extremes are what you see, and here the worst is
further from zero than the best.

### By session

The best 10% of sessions make **+231.39 R** and the other 90% lose
**−233.60 R**. At every cut — 1%, 5%, 10%, 20%, 50% — the top and the
remainder cancel to within 1%. That is not a concentrated edge; it is a
symmetric distribution with no centre.

### By year

Nine of nineteen positive. No year reaches |t| = 2. The most recent
year is the second-worst in the sample.

### By regime

Six of the seven pre-registered partitions could be built.
`macro_event_day` could not: P804 established that Aurum holds no event
calendar, and inventing the dates would be fabrication.

The overnight gap is the only monotone partition — −0.02071 R in the
smallest quintile (t −3.07) to +0.02102 R in the largest (t +2.69).
But **day of week**, a partition with no mechanism anyone would
defend, reaches −0.02456 R at t −2.86 on Wednesday and +0.01729 at
t +2.02 on Friday. That is the calibration: a five-bucket split of
this population produces t's near 3 for free.

No regime cell clears. The best is t +2.24 against a ceiling of +3.06.

---

## The placebo, and the guard it needed first

The null is the exact Rademacher sign flip by session date — every
instrument and every cell flipped together, 400 replicates, statistic
the maximum day-clustered t over the family. The family is all 223
cells (193 grid + 30 regime buckets), not the 113 that came out
evidence-grade: narrowing it after seeing the results would lower the
ceiling in the direction that flatters the finding.

**A guard had to be fixed before any of it meant anything.** The
minimum cell size was written as 10 *trades* and has to be 100
*clusters*. Fourteen weekend session dates exist in the cache, all
EUR/CHF or USD/CHF, carrying 22 trades between them — so a six-bucket
day-of-week partition contained a cell with twelve clusters. Flipping
twelve days moves a twelve-cluster mean a very long way: that one cell
returned t +5.483 in **23% of replicates** and was setting the entire
family-wise ceiling by itself. Under day-clustered inference the
cluster count *is* the sample size.

After the fix:

| | median | 95th | max | real | p |
|---|---|---|---|---|---|
| one-sided (pre-registered) | +2.18 | **+3.22** | +4.46 | **+3.811** (SOXL/60) | **0.0050** |
| two-sided (what the mirror requires) | 5.92 | 7.29 | 8.76 | 5.288 (EUR/CHF/60) | 0.8055 |

The two-sided null is far wider because **friction does not flip**: a
cell's mean is ±R minus cost, so a flip that makes the gross return
strongly negative has the cost added to it, and the negative tail
reaches much further. The one-sided test is where the power is, which
is why the pre-registration chose it.

**The pipeline placebo is the result that matters most.** Running the
entire selection chain on flipped data — rank on discovery, carry the
winner to validation, report it on holdout — produced a winner positive
on *both* later splits in **92 of 400 replicates (23.0%)** on data with
no edge in it. "It transferred" is worth about two bits.

---

## The two bars, and the two cells that each fail one

The pre-registration required both: clear the family-wise null on
discovery, **and** stay positive on validation and holdout.

| cell | discovery t | validation | holdout | family-wise | transfer |
|---|---|---|---|---|---|
| SOXL / 60 | +3.40 | +0.055 | **−0.003** | **clears** (t +3.811, p 0.005) | fails |
| SOXL / 30 | +3.32 | +0.018 | +0.018 | **misses by 0.02 t** (t +3.037 vs +3.055) | passes |

Whichever cell is named, the other half of the test rejects it.
Neither has both. The honest default in the pre-registration was A and
the data did not displace it.

---

## Capital acquisition

| cell | 1% risk pass | zero-drift null | lift | deployable? |
|---|---|---|---|---|
| SOXL / 60 | 0.642 | 0.221 | +0.421 | **No** |
| SOXL / 30 | 0.644 | 0.309 | +0.335 | **No** |
| US2000/USD / 30 | 0.629 | 0.354 | +0.274 | Yes (CFD) |

**SOXL cannot be traded at any of the seven target firms.** It is a 3×
leveraged US equity ETF, and P816 established that none of them trade
US equity ETFs; P817's probed universe does not contain it. The
strongest cell in the study buys no capital.

Every frontier has a zero-drift null between 0.22 and 0.44 at the risk
levels that matter. P825's finding holds: a 63% pass rate is a
28-point lift, not a 63-point one.

---

## Where the strongest evidence of a real positive edge is

**SOXL, the 3× leveraged semiconductor ETF, at a thirty to
sixty-minute opening range.** It is the only place in the family where
a cell clears the family-wise null (t +3.811, p 0.005), the only place
with fourteen positive years out of seventeen, and it holds +0.040 R
net of measured friction on 2,400–2,550 trades.

It is also not an edge this programme can use, for three independent
reasons:

1. **No firm will fund it.** Not tradeable at any of the seven.
2. **Each cell fails one half of the test**, as the table above shows,
   and the half SOXL/30 passes happens by chance 23% of the time.
3. **Its record is front-loaded onto two thin years.** 2012 (+0.282 on
   59 trades) and 2017 (+0.221 on 99) carry two t's above 3, in a tape
   that runs 12–195 trades a year before 2018 and 240+ after. The four
   years 2023–2026 average +0.0069 R.

And there is a reason a 3× leveraged ETF should look best that has
nothing to do with an edge. It triples the underlying's moves, so its
opening range is three times as wide, its stop is three times as wide
in basis points, and by P820's burden identity it pays **one third the
friction per basis point of spread**. SOXL's median thirty-minute stop
is **481.14 bp — the widest of all 43 instruments**, 2.07× TQQQ's and
30× EUR/CHF's. The cell that looks best is the cell that pays least to
play.

## Where ORB fails

Everywhere a mechanism would predict it should work. The index futures
the firms actually fund (ES.F t −1.51, NQ.F +0.84). The index ETF the
literature was written about (SPY t −3.89, the most extreme cell in the
evidence-grade population in either direction). The FX cells lose gross,
before any friction: EUR/CHF at sixty minutes is t −5.288.

## The one measurement that would change this

SOXL's five-minute tape is sparse before 2018 and the two years
carrying its result are 2012 and 2017. A dense tape for SOXL and its
siblings — TQQQ, SOXS, SPXL, UPRO — over 2010–2018 would either put the
fourteen positive years on a real footing or show them to be an
artefact of a thin tape. It is the only measurement in this study whose
result is not already determined.

---

## Reproduction

```
apps/core/scripts/research/p834/design.py       the pre-registration (143b24f, 83a64a2)
apps/core/scripts/research/p834/grid.py         the grid runner
apps/core/scripts/research/p834/resolution.py   control one
apps/core/scripts/research/p834/onesec.py       control two
apps/core/scripts/research/p834/phase12.py      Phases 1-2
apps/core/scripts/research/p834/answers.py      Phases 3-8
docs/evidence/p834/p834_atlas.json              eight atlases, 193 cells
```

Friction is the P831/P832/P833 chain: the round-trip spread measured
per instrument on the one-second tape, no separate entry slippage
(P832: a resting stop's fill *is* the half-spread already inside it),
and 0.3107 bp per trade for the stop exit (P833, 347 measured afternoon
exits). Cells with no measured spread are reported gross and flagged,
never given a borrowed number.
