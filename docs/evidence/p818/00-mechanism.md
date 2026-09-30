# P818 — What creates opening-range profitability, and can a system adapt to it

**The mission.** Stop optimising the opening-range breakout. Find the
mechanism underneath it, establish when it works and when it fails,
rank what creates and destroys it, and build a framework that detects
its own obsolescence.

**The answer, in four sentences.** The mechanism is the opening
auction itself, and the evidence is that displacing the identical rule
away from the open destroys it monotonically — the 09:30 anchor is the
only one of eight with a positive expectancy. It is a liquidity
phenomenon rather than a microstructure one: liquidity interaction
carries fourteen times the out-of-sample explanatory spread that the
eleven microstructure variables do. The edge does not survive being
traded: on twenty-eight instruments with no filters the pooled result
is **+0.0061 R at t = 1.37**, every value of every parameter axis is
net-negative after costs, and the best of 6,510 cells reaches t = 2.61,
which is what the maximum of 6,510 looks like when nothing is there.
And the self-adapting framework works, but not for the reason it was
built: it beats a static rule by trading less often, its state labels
fail their randomisation control at p = 0.30, and it captures under
five per cent of the available skill.

**What this milestone is mostly about.** Four defects, three inherited
from published milestones and each large enough to have produced a
result. A one-cent stop floor that deleted eight of twelve FX pairs
from P817. A bar boundary read backwards that manufactured a
t-statistic of 65.8. Two vendor series spliced from different price
scales that produced the highest expectancy in the study. And half a
feature scan that was measuring which instrument a trade came from.
The programme's recurring lesson holds: **the largest effects found
were artefacts of how the study was built.**

---

## 1. The panel

| | |
|---|---|
| instruments probed | 37 |
| **usable** | **28** |
| trades on the reference rule | **67,814** |
| span | 2016-01 to 2026-09 |
| long-history panel for Phase 19 | 15 US equity ETFs, **2008–2026**, 4,667 sessions each |
| one-minute panel | 4 CME contracts, for the 1m and 3m opening ranges the 5-minute cache cannot reach |
| causal variables | 77 |
| parameter cells | 7,350 enumerated, 6,510 with ≥ 500 trades |

Nine instruments are excluded and the reasons differ. Five — JP225,
HK33 and the four agricultural contracts — have almost no complete
09:30–16:00 Eastern sessions, because a US clock applied to a Tokyo or
Chicago-grain instrument measures nothing. Three — DE30/EUR,
UK100/GBP, EU50/EUR — fail on that ground *and* are corrupt (§2.3).
Rates and micro futures remain unavailable from the vendor, as P817
established; the brief names Rates as a class to test and it still
cannot be tested.
## 2. What was built, and the four things it broke

### 2.1 The generalised engine, and the proof it is the same rule

P804 reconstructed one published opening-range rule. P815 froze it.
P818 unfreezes it along the five axes the brief names — opening-range
length, entry cutoff, target, stop model, entry logic — and the first
obligation is to show that the general engine is still the specific
one where they overlap.

The cell (30-minute range, 2R, 11:00 cutoff, structural stop, immediate
entry) **is** P815's rule. Run against P817's stored trades on six
instruments spanning four asset classes:

| | |
|---|---|
| shared trades | **14,222** |
| R values that disagree | **0** |
| sessions P818 trades that P817 did not | 392, all of them in each instrument's first three months |

The 392 are P817's feature warm-up window, which needed sixty sessions
of history before a percentile could be computed. Every session both
engines traded, they traded identically.

### 2.2 The grid is affordable because of two facts, not because it was trimmed

Nine opening-range lengths, five cutoffs, seven targets, five stop
models and six entry logics is 9,450 cells, and the panel is seventy
thousand sessions. Re-walking the tape per cell does not finish.

It does not have to. An entry is the *first* qualifying bar, so an
earlier cutoff admits either the same entry or none — never a
different one — and the entry search runs once per (range length,
entry logic) rather than once per cell. And from a fixed entry the
running maximum high and running minimum low are monotone, so the
first bar to reach any price is a bisection. All thirty-five
target-and-stop combinations then resolve off one pair of arrays.

The result is exact. Nothing is sampled and nothing is approximated;
the cost falls by three orders of magnitude and the answers are the
same answers.

### 2.3 Four defects, three of them inherited

This milestone's failure register is longer than its predecessors' and
three of the four entries were already in the codebase, producing
published numbers.

**One. A one-cent minimum stop, applied to exchange rates.** P815 set a
floor of `MIN_STOP = 0.01` on the stop distance — one cent, sensible
for a fifty-dollar ETF. P816 imported it. P817 ran it over twelve FX
pairs. A thirty-minute opening range on EUR/USD is about 0.0012 wide,
which is under a cent, so the trade was rejected. Silently.

| pair | trades in P817 | trades here |
|---|---|---|
| EUR/USD | **0** | 2,687 |
| AUD/USD | **0** | 2,692 |
| EUR/GBP | **0** | 2,708 |
| GBP/USD | 1 | 2,690 |
| USD/CAD | 1 | 2,689 |
| NZD/USD | 1 | 2,663 |
| USD/CHF | 9 | 2,698 |
| EUR/CHF | 8 | 2,696 |
| the four JPY crosses | 10,431 | 10,599 |

**P817's "twelve FX instruments" were four.** Ten thousand four hundred
and thirty-one of its 10,451 FX trades came from USD/JPY, EUR/JPY,
GBP/JPY and AUD/JPY, which quote in the hundreds and clear a one-cent
floor. Here the floor is two ticks and the tick is measured from the
instrument's own price history rather than assumed.

P817's conclusion survives — FX still has no edge, and §6 shows it is
worse than that — but it was a conclusion about four instruments
wearing the label of twelve.

**Two. The retest entry read the bar backwards.** A retest long fills
when price comes back down to the range high. The engine then let that
same bar's *high* — the excursion above the level that happened before
the pullback — count as post-entry profit. With a tight target that
look-ahead always pays. The first run of the atlas put retest entries
in the top eleven cells with a t-statistic of **65.8**, which is not an
edge, it is a bar boundary being read in the wrong direction. Retest
entries are now exposed from the following bar, and the same cell's
pooled gross fell from +0.0308 to +0.0129.

**Three. Two vendor series are spliced from two price scales.** DE30/EUR
carries an open of 826.55 and a high of 23,471.70 inside one session.
UK100/GBP carries 1,034.34 and 10,444.15. A guard rejecting any session
whose high exceeds three times its low finds the extent of it:

| instrument | complete US sessions | of those, spliced |
|---|---|---|
| DE30/EUR | 207 | **102 (49%)** |
| UK100/GBP | 203 | **102 (50%)** |
| EU50/EUR | 125 | **65 (52%)** |
| every other instrument in the panel | — | **0** |

Before the guard, DE30/EUR produced the **highest reference-cell
expectancy in the entire panel**, +0.1288 R, ahead of NQ. A corrupted
series makes an excellent breakout strategy. All three are European
indices, all three were already below the threshold for having a real
US trading history, and all three are excluded on both grounds.

**Four. Half the feature scan was measuring which instrument the trade
came from.** Average true range spans a factor of three million across
this panel, because NQ is quoted in thousands and EUR/USD in units.
Sorting trades by raw ATR sorts them by instrument; since index futures
earn and FX loses, "high ATR pays" arrives with a large t-statistic
while saying nothing about volatility. Every ordered variable is now
ranked inside its own instrument's discovery-slice distribution before
it is binned, and §5 reports both versions, because the gap between
them is the size of the confound.
## 3. Phase 2 — the Global Parameter Atlas

Six thousand five hundred and ten cells with at least five hundred
trades, out of 7,350 enumerated. Every one measured. None selected.

### 3.1 The frozen rule is net-negative

| | |
|---|---|
| **rank of P815's rule** (30m, 2R, 11:00, structural stop, immediate) | **1,135 of 6,510** |
| its gross expectancy | **+0.0062 R** |
| its net expectancy, at each instrument's own cost | **−0.0470 R** |
| its barrier proxy | 0.282 |

This is not a contradiction of P817, which measured the same rule at
+0.1110 R on a four-contract CME basket with three filters applied.
It is the same rule with no filters over twenty-eight instruments,
twelve of which are FX. §6 is what happened to FX.

### 3.2 Every axis points the same way, and every value loses money

| axis | value → net R | best |
|---|---|---|
| **opening range** | 5m −0.145 · 10m −0.099 · 15m −0.120 · 20m −0.075 · 30m −0.052 · 45m −0.043 · **60m −0.038** | longest |
| **entry cutoff** | 10:00 −0.122 · 10:30 −0.097 · 11:00 −0.088 · 11:30 −0.085 · **12:00 −0.084** | latest |
| **target** | 0.5R −0.102 · 1R −0.093 · 1.25R −0.092 · 1.5R −0.090 · 2R −0.088 · 3R −0.087 · **4R −0.086** | largest |
| **stop model** | volatility −0.129 · ATR −0.091 · hybrid −0.080 · structural −0.078 · **adaptive −0.076** | adaptive |
| **entry logic** | immediate −0.113 · micro-confirmed −0.094 · acceptance −0.091 · multi-close −0.083 · retest −0.071 · **volume-confirmed −0.053** | volume |

Two things to read off this table. The first is the direction: **fewer,
later, more-confirmed, longer-held trades**, monotonically, on four of
the five axes. The second is that **not one value of any axis has a
positive net expectancy** when averaged over the cells containing it.
The parameter space is a loss-making space with a few profitable
corners, not a profitable space with a few bad corners.

The mechanism behind the opening-range axis is arithmetic rather than
mysterious. A wider opening range is a wider stop, and cost in R is
`cost × entry / stop width`. Halving the stop doubles the cost burden
on every trade. A five-minute range is not worse at predicting
direction than a sixty-minute one; it is four times as expensive to
trade.

### 3.3 Phase 3 — only one entry logic is worth anything

| entry logic | gross R | net R | share of its cells net-positive |
|---|---|---|---|
| **volume-confirmed** | **+0.0143** | −0.0530 | **4.9%** |
| retest | +0.0128 | −0.0705 | 0.0% |
| multi-close | −0.0002 | −0.0829 | 0.0% |
| acceptance | −0.0094 | −0.0907 | 0.0% |
| micro-confirmed | −0.0131 | −0.0940 | 0.0% |
| **immediate** | **−0.0338** | −0.1134 | 0.0% |

The published rule's own entry — take the first touch of the level —
is the **worst of the six**, gross and net. Requiring the breakout bar
to carry at least 1.5 times the opening range's mean volume is the
best, and it is the only logic with any net-positive cells at all.

Confirmation costs entry price and buys selectivity, and on this panel
the selectivity is worth more than the price. That is the opposite of
the usual advice about breakouts and it is what the measurement says.

### 3.4 The best cell, and why it is not a finding

| | |
|---|---|
| configuration | 45-minute range, 10:30 cutoff, 3R target, ATR stop, volume-confirmed entry |
| trades | 2,582 |
| gross | +0.0615 R |
| net | +0.0283 R |
| t | **+2.61** |
| breakeven cost | 3.44 bps |

A t of 2.61 would be a finding if it were the only hypothesis tested.
It is the maximum of 6,510, and the maximum of a family that large is
large under a null in which nothing is there. §7 runs that test.
## 4. Phase 19 — what is invariant, answered first because it is the answer

The brief's last question is the one the rest of the programme was
circling. If the opening-range breakout has survived decades of
changing market structure, what stayed the same?

### 4.1 Displace the range from the open and the edge dies, monotonically

The identical rule — thirty-minute range, 2R target, structural stop,
immediate entry, one-hour entry window, close exit — applied to a range
that starts progressively later in the session. Nothing else changes:
same instruments, same sessions, same arithmetic.

| where the range starts | n | gross R |
|---|---|---|
| **09:30, the open** | 67,814 | **+0.0061** |
| 10:00 | 66,941 | −0.0036 |
| 10:30 | 65,848 | −0.0173 |
| 11:00 | 66,384 | −0.0293 |
| 12:00 | 66,905 | −0.0585 |
| 12:30 | 67,673 | −0.0651 |
| 13:30 | 67,234 | −0.0511 |
| 14:30 | 66,580 | −0.0641 |

**The open is the only anchor that is not negative**, and the series
falls away from it monotonically for the first two and a half hours.
This is the cleanest statement the programme has produced. It is not a
correlation across instruments, which could be confounded by which
instruments are in the sample; it is the same instruments and the same
sessions with one thing changed.

It also puts a number on the mechanism. A thirty-minute range built at
12:30 is the same geometric object as one built at 09:30 — same
construction, same stop, same target — and it loses money. Whatever
makes the opening range tradeable is a property of the **auction that
happens at the open**, not of the shape of a thirty-minute range.

### 4.2 But the decay is not universal, and that matters

Run the same displacement era by era, on eighteen years of US equity
ETFs (2008–2026, 15 instruments) and on the tradeable panel:

| panel | era | open | +30m | +1½h | +3½h | open's share of day range |
|---|---|---|---|---|---|---|
| equity ETFs | 2008–2011 | +0.0282 | +0.0410 | +0.0401 | −0.0416 | 0.456 |
| equity ETFs | 2012–2015 | +0.0216 | +0.0278 | +0.0376 | −0.0139 | 0.487 |
| equity ETFs | 2016–2019 | +0.0343 | +0.0172 | +0.0136 | −0.0067 | 0.488 |
| equity ETFs | 2020–2022 | +0.0312 | +0.0440 | +0.0070 | +0.0316 | 0.510 |
| equity ETFs | 2023–2026 | +0.0335 | +0.0209 | −0.0112 | −0.0097 | 0.518 |
| tradeable, non-FX | 2016–2019 | +0.0392 | +0.0632 | +0.0368 | −0.0032 | 0.424 |
| tradeable, non-FX | 2020–2022 | +0.0543 | +0.0426 | +0.0264 | +0.0325 | 0.460 |
| tradeable, non-FX | 2023–2026 | +0.0483 | +0.0457 | +0.0139 | +0.0169 | 0.454 |
| **FX control** | 2016–2019 | **−0.0240** | −0.0347 | −0.0275 | −0.0515 | 0.386 |
| **FX control** | 2020–2022 | **−0.0339** | −0.0710 | −0.1301 | −0.1520 | 0.441 |
| **FX control** | 2023–2026 | **−0.0593** | −0.0946 | −0.1284 | −0.1854 | 0.439 |

**Monotone decay holds in 0 of 5 equity eras.** Within the first ninety
minutes the ordering is unstable and sometimes reversed — in 2008–2011
the range built at 10:00 outperformed the one built at 09:30. What
*is* stable is the far end: the afternoon anchor is materially worse
than the open in four of five equity eras and in all three of the
tradeable panel's.

So the honest invariant is **"the morning works and the afternoon does
not"**, not "expectancy decays smoothly with distance from the open".
The pooled monotone curve in §4.1 is an average over eras whose
individual shapes differ, and reporting only the average would have
overstated what is known.

### 4.3 The structural fact drifted while the edge did not

Across the five equity eras the share of the whole session's range laid
down in the first thirty minutes rose steadily: **0.456 → 0.487 → 0.488
→ 0.510 → 0.518**, a gain of 6.3 points over eighteen years. Over the
same eighteen years the edge at the open moved between +0.0216 and
+0.0343, a range of 0.0127 with no trend.

That cuts against the simplest version of the mechanism. If the edge
came from the open's dominance of the day, an open that has become
progressively more dominant should have produced a progressively
larger edge. It did not. The cross-sectional relation — instruments
with a bigger open have a bigger edge, which P817 measured at r = +0.386
— does not hold as a time-series relation within an instrument.

**The candidate invariant that survives both tests** is narrower than
either: *there is an auction at the open whose resolution is
directionally informative, and there is no equivalent auction later in
the day.* Its size does not track how big the opening range is, and it
is absent in a market that never closes.
## 5. Phases 4-8 and 10 — what the edge is made of

### 5.1 Attribution, out of sample

Conditional means for each family of variables were fitted on discovery
and validation, summed into one score per trade, and judged only on the
holdout. A family with many levels can explain any amount of in-sample
variance; this is the harder question.

| family | variables | top quintile | bottom quintile | **spread** | correlation |
|---|---|---|---|---|---|
| **liquidity** | 30 | +0.1611 | −0.2632 | **+0.4243** | +0.1440 |
| **overnight** | 10 | +0.0742 | −0.1986 | **+0.2728** | +0.0958 |
| volatility | 10 | +0.0306 | −0.0406 | +0.0712 | +0.0287 |
| calendar | 16 | −0.0090 | −0.0492 | +0.0402 | +0.0106 |
| **microstructure** | 11 | −0.0005 | −0.0307 | **+0.0302** | +0.0128 |

The brief asks directly whether opening-range profitability is
fundamentally a microstructure phenomenon. **It is not.** The eleven
microstructure variables — relative volume, opening volume shock,
participation, auction efficiency, price-discovery efficiency, opening
aggression, range efficiency, close location value, wick asymmetry,
rotation, and the order-imbalance proxy — rank **last of the five
families**, with a holdout spread of 0.030 R against liquidity's 0.424.

The brief also asks whether it is fundamentally a liquidity event.
**By this measurement, yes**: liquidity interaction with reference
levels carries fourteen times the microstructure families' spread and
is the only family whose holdout correlation exceeds 0.10.

And the two strongest families are the same family seen twice.
Liquidity's contribution is dominated by distances to the overnight
high and low; the overnight family measures the same session from the
other side. What both are measuring is **how far price travelled
before the open, relative to where the open happened**.

### 5.2 Volatility compression, again

Phase 7 asks whether the opening range needs compression before
expansion. Across four estimators — close-to-close, Parkinson,
Garman-Klass and true range — the volatility family ranks third of
five with a holdout spread of 0.071 R. `vol_compression` itself does
not reach the top twenty-two of the scan.

P815 found a compression effect. P817 found it replicated only
partially and then failed a randomisation control. P818 finds it third
of five families and not individually significant. **Three milestones,
three progressively weaker readings, one direction.** The folk theory
that a quiet period stores energy the open releases is not supported by
this panel.

### 5.3 Phase 11 — transfer, on a panel where FX is finally visible

| asset class | n | gross R | t | net R |
|---|---|---|---|---|
| **index** | 14,524 | **+0.0605** | **+6.47** | +0.0285 |
| metal | 14,589 | +0.0379 | +4.07 | −0.0065 |
| energy | 6,467 | +0.0370 | +2.38 | +0.0024 |
| **FX** | **32,234** | **−0.0391** | **−6.04** | **−0.1096** |

Index is the only class that is positive after costs at any size. FX is
now the largest class in the panel — 32,234 trades against P817's
10,451 — and is **significantly negative**, not merely flat.

Across twenty-eight instruments, the correlation between an
instrument's opening range relative to its own ATR and its expectancy
is **r = +0.364**, close to P817's +0.386 on the polluted panel. That
cross-sectional relation survives the repair.
## 6. Phase 11 — FX, measured properly for the first time

P817 reported FX at −0.0064 R with t = −0.56 and called it "no edge".
That figure came from four JPY crosses; the other eight pairs had been
rejected by the one-cent stop floor. With the floor set from each
instrument's own tick, all twelve trade, and the picture changes in
kind rather than in degree.

| pair | trades in P817 | reference-cell gross here |
|---|---|---|
| EUR/CHF | 8 | **−0.1500** |
| EUR/GBP | 0 | **−0.1026** |
| NZD/USD | 1 | −0.0875 |
| USD/CHF | 9 | −0.0828 |
| AUD/USD | 0 | −0.0384 |
| EUR/JPY | 2,629 | −0.0287 |
| EUR/USD | **0** | −0.0127 |
| GBP/USD | 1 | −0.0240 |
| GBP/JPY | 2,608 | +0.0009 |
| AUD/JPY | 2,615 | +0.0029 |
| USD/JPY | 2,579 | +0.0151 |
| USD/CAD | 1 | +0.0415 |

The four pairs P817 could see are the four closest to zero. The eight
it could not see are, with one exception, the losing ones — and some
of them lose a great deal. The opening-range breakout applied to spot
FX at 09:30 New York is not a strategy with no edge; **it is a
reliably losing strategy**, and the era table in §4.2 shows it getting
worse: −0.0240, then −0.0339, then −0.0593.

That is a stronger result than P817's and it points the same way. A
market with no opening auction does not merely fail to reward a
breakout at an arbitrary time — it punishes one, because the
arbitrary time is chosen by the rule rather than by the market, and
what the rule is systematically buying is the tail of a mean-reverting
range.

FX is therefore the control this programme needed and did not have: a
population where the mechanism is absent by construction, behaving
exactly as the mechanism's absence predicts.
## 7. The refutation report

### 7.1 A large t-statistic is not evidence, and here is the proof

Seventy-seven causal variables were scanned. Thirty-nine are
nominally significant at p < 0.05, against 3.9 expected by chance;
fifteen survive Bonferroni and thirty-three survive Benjamini-Hochberg.
The family-wise maximum-|t| test over all seventy-seven clears at
p = 0.00025, so *something* in the family is real.

Then each of the top twelve was shuffled inside month blocks —
preserving its marginal distribution exactly, destroying only its
alignment to outcomes. **Nine of the twelve failed.**

| variable | t | randomisation p | verdict |
|---|---|---|---|
| distance, open to overnight high | **+18.81** | 0.0013 | **survives** |
| distance, open to overnight low | **−15.12** | 0.0013 | **survives** |
| pools left untouched by the range | **+10.14** | 0.0013 | **survives** |
| Asia and London aligned | +14.98 | 0.0824 | fails |
| overnight low, five-way state | +13.24 | 0.6529 | fails |
| overnight low, P815 taxonomy | +13.66 | **0.7940** | fails |
| overnight high, P815 taxonomy | +11.63 | 0.8090 | fails |
| overnight high, five-way state | +11.14 | 0.5805 | fails |
| **FOMC statement day** | +7.20 | 0.3645 | fails |
| pools swept | +5.67 | 0.5306 | fails |
| liquidity consumption | +5.67 | 0.5306 | fails |
| weekday | +5.20 | — | — |

A variable with **t = 13.66 and p below 10⁻¹⁵ has a randomisation
p-value of 0.79.** It is separating expectancy no better than a random
relabelling of itself would.

The reason is mechanical and worth stating because it generalises. The
contrast for a categorical variable is *best level against the rest* —
a maximum over levels. A maximum over five correlated levels on
sixty-eight thousand serially-dependent trades is large under the null,
and a Welch t-test does not know that. The three survivors are all
continuous distances whose contrast was declared in advance as
top-bin-minus-bottom-bin, a fixed direction with no maximisation in it.

**The FOMC effect is the most seductive casualty.** A contrast of
+0.1944 R on statement days, t = +7.20, exactly the kind of result a
trading desk would act on. Its randomisation p-value is 0.3645.

### 7.2 What survives

Three variables, all measuring the same thing from different sides:
how far the overnight session ranged relative to where the regular
session opened, and how much of the surrounding liquidity the opening
range left alone. A wide overnight range and an opening range that
does not consume the levels around it predicts a better trade.

### 7.3 No parameter cell survives its own family

The atlas's best cell has t = 2.61 and was selected from 6,510. The
month-block sign-flip null was run over the 61-candidate set the
walk-forward is allowed to choose from — a family a hundred times
smaller than the grid, and therefore a *generous* test:

| | |
|---|---|
| candidates | 60 with ≥ 400 trades |
| observed maximum \|t\| in the family | 4.477 |
| null median maximum | 2.748 |
| null 95th percentile maximum | **4.509** |
| **p family-wise** | **0.0535** |

**It does not clear**, and the atlas's own best cell at t = 2.61 sits
below the null's *median* maximum of 2.75. Under a null in which no
configuration has any edge, the best of sixty correlated candidates
routinely reaches 2.7 and reaches 4.5 one time in twenty.

The correct reading of the Global Parameter Atlas is therefore: it
establishes a **direction** for each axis, which §3.2 reports and
which is consistent across the marginals, the one-minute extension and
the quarterly modes. It does not establish a **cell**. There is no
optimal configuration in this study that survives having been chosen.

### 7.4 Leave one out

| | full | worst single removal | positive without any one? | t > 2 without any one? |
|---|---|---|---|---|
| **by instrument** | +0.0061 (t = 1.37) | drop US2000/USD → +0.0024 (t = 0.53) | yes | **no** |
| **by year** | +0.0061 (t = 1.37) | drop 2022 → +0.0026 (t = 0.56) | yes | **no** |

No single instrument or year carries the result, and the result is not
significant with or without any of them. The pooled edge on the
unfiltered twenty-eight-instrument panel is **+0.0061 R at t = 1.37**,
which is not an edge.

### 7.5 Placebos

| tape | n | gross R | t |
|---|---|---|---|
| **real** | 2,357 | **+0.0646** | **+2.88** |
| time-reversed | 2,361 | +0.0071 | +0.25 |
| bars scrambled within the day | 2,316 | −0.9199 | −152.21 |

(NQ.F, reference cell.) Reversing time removes the edge without
removing anything else: same bars, same distributions, no arrow. The
scrambled tape is destroyed rather than merely neutralised, because
scrambling makes the "range" meaningless and nearly every trade stops
out — it confirms the machinery does not manufacture profit from noise,
and its magnitude makes it uninformative beyond that.

The **displaced anchor** placebo is in §4.1 and is the one that carries
weight.

### 7.6 Multiplicity accounting, stated plainly

| | |
|---|---|
| parameter cells enumerated | 7,350 |
| parameter cells with ≥ 500 trades | 6,510 |
| causal variables scanned | 77 |
| entry logics | 6 |
| session-state cells in the meta-model | 23 |
| **total distinct hypotheses touched** | **≈ 6,600** |
| expected number at p < 0.05 by chance alone | ≈ 330 |

Every headline number in this document is reported against a
correction sized for that count, or it is reported as not surviving
one.
## 8. Phases 12 and 13 — execution, and the sample-size illusion

### 8.1 Cost tolerance, which is the number a broker's fee schedule can be checked against

The champion cell re-walked under each friction world, then the cost at
which each instrument's version of it stops making money.

| instrument | gross R | dies at | its cost | headroom |
|---|---|---|---|---|
| XPD/USD | +0.1633 | 16 bps | 5.0 | **+11.00** |
| XCU/USD | +0.1624 | 12 bps | 3.0 | +9.00 |
| NATGAS/USD | +0.0833 | 12 bps | 4.0 | +8.00 |
| ES.F | +0.1159 | 6 bps | 0.75 | +5.25 |
| GC.F | +0.1094 | 6 bps | 0.8 | +5.20 |
| SPX500/USD | +0.1665 | 6 bps | 1.2 | +4.80 |
| SI.F | +0.0555 | 4 bps | 1.5 | +2.50 |
| WTICO/USD | +0.0330 | 3 bps | 2.0 | +1.00 |
| **NQ.F** | +0.0167 | **1 bps** | 0.75 | **+0.25** |

Nine of twenty-eight have any headroom at all. NQ.F — the instrument
P817 named the best in the universe — has a quarter of a basis point
of it on this configuration, because the champion cell's 45-minute
range and volume filter leave it only ninety-odd trades.

### 8.2 The friction scenarios, and why they are weaker evidence than they look

| scenario | n | gross | net | vs ideal |
|---|---|---|---|---|
| ideal | 2,510 | +0.0574 | +0.0242 | — |
| one-bar delay | 2,504 | +0.0490 | +0.0158 | −0.0084 |
| two-bar delay | 2,475 | +0.0362 | +0.0030 | −0.0212 |
| partial fills 20% | 2,510 | +0.0515 | +0.0217 | −0.0059 |
| **missed fills 10%** | 2,239 | **+0.0667** | +0.0335 | **+0.0093** |
| outages 2% | 2,461 | +0.0598 | +0.0266 | +0.0025 |
| realistic | 2,345 | +0.0496 | +0.0013 | −0.0078 |
| pessimistic | 1,999 | +0.0312 | −0.0437 | −0.0261 |

A two-bar delay costs a third of the gross, consistent with P816. But
randomly **discarding** ten per cent of trades *improved* gross by
+0.0093, which cannot be a real effect — it is the noise floor of a
2,510-trade sample announcing itself. Any scenario difference smaller
than about 0.01 R here is not measurable, which includes four of the
eight. The delays are the only scenarios whose effect exceeds it.

Note also that "wide at the open" changes nothing, correctly: the
champion cell's entries arrive after 10:30, past the window in which
the opening spread is widened.

### 8.3 Deployment, and the number of independent windows behind it

Baskets are constrained per account type before scoring, which is the
error P816 and P817 each made once.

| rule | basket | trades | trading days | 90-day windows | payout ≤90d | holdout net |
|---|---|---|---|---|---|---|
| champion | SPX500 + XCU + XPD | 431 | 386 | 64 | **0.508** | **none** |
| champion | XCU + XPD | 381 | 353 | 58 | 0.448 | **none** |
| champion | NATGAS + XCU + XPD | 595 | 537 | 94 | 0.410 | +0.0885 |
| **reference** | **NQ.F** | **2,357** | **2,357** | **458** | **0.298** | +0.0691 |
| reference | ES.F + NQ.F | 4,790 | 2,512 | 489 | 0.255 | +0.0354 |
| reference | GC.F + NQ.F | 4,581 | 2,548 | 497 | 0.247 | +0.0352 |

The champion rule's baskets look far better and **are not deployable
evidence**. A payout probability of 0.508 estimated from 64 heavily
overlapping ninety-day windows drawn from 386 trading days rests on
perhaps four independent observations, and two of the top four have no
holdout period at all because they did not produce a hundred trades in
it. The champion cell is too selective to measure: 2,582 trades across
twenty-eight instruments over a decade is ninety trades per instrument.

**The best-supported deployment number in this study is NQ.F on the
reference rule: payout 0.298 within ninety days, from 458 windows.**
That is below P817's 0.418, and the difference is P817's three filters,
which are not applied here because §7 could not establish that the
state variables behind them survive their controls.
## 9. Phases 14, 16 and 17 — drift, and the framework built to survive it

### 9.1 The Parameter Drift Atlas: the optimum is not stable

Forty-three quarters, the best value of each axis recomputed in each.

| axis | distinct winners in 43 quarters | carry-over rate | excess over chance | modal winner | its share |
|---|---|---|---|---|---|
| opening range | 6 | 0.24 | **+0.07** | 45m | 37% |
| entry cutoff | 4 | 0.33 | +0.08 | 10:30 | 42% |
| target | 6 | 0.29 | +0.12 | 1.5R | 35% |
| stop model | 5 | 0.21 | **+0.01** | volatility | 35% |
| entry logic | 4 | 0.26 | **+0.01** | volume-confirmed | 44% |

Carry-over is how often this quarter's winner was also last quarter's;
excess is that rate minus what you would get by drawing from the same
set of winners at random. **On the stop model and the entry logic the
excess is one percentage point.** Knowing last quarter's best stop tells
you essentially nothing about this quarter's.

Two of the modal winners disagree with the pooled marginals of §3.2 —
the marginal prefers a 4R target and an adaptive stop, the quarterly
mode prefers 1.5R and a volatility stop. When the average and the
most-frequent winner disagree, neither is a parameter to fix.

### 9.2 Phase 17: nothing detects anything, and the reason is power

The reference rule's monthly return series, 129 observations. Each
detector's threshold is calibrated on shuffled copies of that same
series to a false-alarm budget of one per thousand, so all four are
comparable at a fixed false-positive rate.

| detector | calibrated threshold | alarms | alarms on shuffled |
|---|---|---|---|
| CUSUM | h = 8 | **0** | 0 |
| Page-Hinkley | λ = 30 | **0** | 0 |
| ADWIN | δ = 0.05 | **0** | 0 |
| Bayesian change point | p > 0.4 | **0** | — |

All four were validated first on synthetic series with a known mean
shift, where each fires once within about sixty observations of the
true change and zero times on matched noise. On the real series they
fire zero times.

At a false-alarm budget of one per thousand and a series of 129
points, the expected number of false alarms is 0.129 — so zero alarms
is consistent with *both* "no regime change occurred" and "this series
is far too short to detect one". **The honest answer to the brief's
question is that it cannot be answered with 129 monthly observations**,
and the fix is not a better detector, it is more data or a higher
sampling frequency.

### 9.3 Phase 16: the walk-forward, and the caveat that governs it

Train 36 months, validate 6, deploy 1, roll forward, 87 deployments.

| arm | deployments | trades | mean R | months positive |
|---|---|---|---|---|
| **static** (best once, then frozen) | 87 | 5,257 | **+0.0649** | 50/87 |
| adaptive (re-selected each month) | 87 | 2,600 | +0.0521 | 51/87 |
| reference (P815's rule) | 87 | 46,936 | +0.0083 | 50/87 |
| random variant each month | 85 | 13,916 | −0.0075 | 37/84 |
| oracle | 87 | 7,618 | +0.2243 | 86/86 |

**Adaptive loses to static at this cadence.** It beats random, so it is
doing something, but re-selecting every month costs more than it earns
against simply picking once and leaving it alone.

Changing the cadence changes the verdict, which is the finding:

| protocol | adaptive | static | random | oracle | skill fraction |
|---|---|---|---|---|---|
| 24 / 6 / 1 | +0.0980 | +0.0538 | +0.0442 | +0.2428 | 0.27 |
| 36 / 6 / 3 | +0.0477 | +0.0649 | +0.0095 | +0.1757 | 0.23 |
| 48 / 12 / 3 | +0.1078 | +0.0575 | −0.0018 | +0.2223 | **0.49** |
| 60 / 12 / 6 | +0.1047 | +0.0725 | −0.0356 | +0.1339 | **0.83** |

Adaptive beats static in three of four protocols and the measured
skill ranges from 0.23 to 0.83. **A result that quadruples depending on
the retraining schedule is a result about the schedule.**

> **The caveat that governs all of §9.3.** The 61 candidates the
> walk-forward chooses among are the atlas's highest-scoring cells,
> and the atlas was built on the whole sample. The selection *within*
> the candidate set is honest — no deployment month is visible to the
> choice that produced it — but the candidate set itself is
> contaminated. That is why every arm here, including the random one
> at some cadences, looks better than the +0.0061 R the unfiltered
> panel actually produced. **These numbers are upper bounds, and the
> gaps between arms are more trustworthy than their levels.**
## 10. Phases 15 and 18 — can the rule pick its own configuration?

Four variants, defined as archetypes rather than as neighbouring grid
cells, because a model choosing among sixty near-identical
parameterisations is overfitting with extra steps.

| variant | configuration | trades | standalone net R | t |
|---|---|---|---|---|
| A, classic | 30m, 11:00, 2R, structural, immediate | 67,789 | −0.0470 | −10.57 |
| B, patient | 60m, 12:00, 4R, adaptive, volume-confirmed | 8,594 | **−0.0229** | −2.25 |
| C, tight | 15m, 10:30, 1R, structural, acceptance | 63,601 | −0.0571 | −15.16 |
| D, wide | 45m, 12:00, 3R, hybrid, multi-close | 53,887 | −0.0362 | −8.97 |

**All four lose money standalone.**

Phase 15 asks whether the best variant depends on the session's state.
A coarse three-by-three-by-three state — volatility compression,
opening expansion, liquidity consumption — gives 23 populated cells,
and **all four variants win at least one**. That looks like a
regime-conditional edge.

Phase 18 tests it properly, on the holdout only, with every arm scored
on **every** session and a session an arm chose not to trade counting
as zero:

| arm | sessions | per-session net R | t | traded | net when traded |
|---|---|---|---|---|---|
| **meta-model** | 24,465 | **+0.0076** | +1.87 | 47% | +0.0162 |
| always A | 24,465 | −0.0518 | −7.14 | 100% | −0.0518 |
| best single in training | 24,465 | −0.0029 | −1.66 | **9%** | −0.0322 |
| random variant | 24,465 | −0.0267 | −5.00 | 69% | −0.0389 |
| oracle | 24,465 | +0.7093 | +143.71 | 100% | +0.4296 |

**Skill fraction: 0.047.** The meta-model captures under five per cent
of the difference between choosing at random and being told the answer.

And the mechanism is not selection skill. The meta-model beats
always-A by **trading 47% of sessions instead of 100%**. The
best-single-variant arm, which does no conditioning at all and simply
inherits B's selectivity, trades 9% of sessions and reaches −0.0029 —
nearly the same per-session result by exactly the same route. The
state randomisation control confirms it: shuffling the state labels
inside month blocks gives **p = 0.2967**. The states do not know
anything.

**The answer to Phase 18 is no.** An adaptive meta-model does not beat
a static rule by choosing better. It beats it by choosing to trade
less, and a filter that simply trades less gets most of the way there
without any model at all.

This was the first version of the comparison's near-miss, and worth
recording: scoring each arm only on the sessions its own variant traded
gave the meta-model 11,431 sessions against the baselines' 24,465 and
turned that selection difference into an apparent +0.0162 R of skill.
## 11. Phase 9 — there are several opening-range breakouts, and none of them is a regime

Twelve causal variables spanning all five feature families, chosen to
span rather than to be the twelve strongest. Fitted on a stratified
subsample of 11,704 sessions from 308 instrument-year strata, then
every one of 67,438 sessions assigned.

### 11.1 The mixture finds real archetypes

BIC falls monotonically from k = 1 (404,071) to k = 7 (327,973) and was
still falling at the edge of the search, which is what a diagonal
mixture does on eleven thousand points — so **seven is where the
search stopped, not a discovered number of archetypes.** What matters
is whether the partition knows anything about the outcome.

| cluster | n | gross R | t | net R | discovery / validation / holdout |
|---|---|---|---|---|---|
| **5** | 8,379 | **+0.0705** | **+5.33** | **+0.0263** | +0.037 / +0.129 / +0.047 |
| 6 | 3,132 | +0.0541 | +2.63 | +0.0212 | +0.110 / +0.060 / +0.019 |
| 3 | 5,997 | +0.0294 | +2.33 | +0.0059 | +0.058 / +0.014 / +0.010 |
| 2 | 9,900 | +0.0248 | +2.12 | −0.0182 | −0.004 / +0.047 / +0.051 |
| 4 | 1,815 | +0.0245 | +0.87 | −0.0106 | +0.131 / +0.099 / −0.094 |
| 1 | 7,524 | −0.0011 | −0.08 | −0.0441 | +0.017 / −0.030 / +0.006 |
| **0** | **30,691** | **−0.0273** | **−4.11** | **−0.0978** | −0.022 / −0.041 / −0.024 |

**Randomisation control: observed +0.0648, null p95 0.0466,
p = 0.0117 — survives.** The partition separates expectancy better
than a relabelling with the same marginal distribution would. Three of
the seven clusters have the same sign in all three splits and are
net-positive; cluster 0, which holds **45% of all trades**, is
net −0.0978 and negative in every split.

So the brief's premise is correct: **ORB is not one strategy.** The
largest single archetype is the one that loses.

### 11.2 But the archetypes are not regimes

The hidden Markov model is the only one of the four algorithms that
knows the sessions came in an order, and it is the one that settles
the question.

| states | BIC | self-transition probabilities |
|---|---|---|
| 2 | 184,363 | **0.448, 0.546** |
| 3 | 181,345 | 0.440, 0.409, 0.144 |
| 4 | 177,300 | 0.242, 0.154, 0.440, 0.150 |

A two-state model fitted to data with no persistence produces
self-transition probabilities equal to the states' marginal
frequencies — about 0.5 each. **That is exactly what it produces**:
0.448 and 0.546. At three and four states the self-transitions fall
further below what persistence would require.

**A session's archetype is a property of that session, not of a market
state that lasts.** You can classify today from today's causal
features — the mixture does, and it survives its control. You cannot
use today's classification to predict tomorrow's, because there is
nothing to carry over.

### 11.3 And they are not clusters either

The density clusterer — core distances, a mutual-reachability minimum
spanning tree, cut where the most components exceed the minimum size —
finds **one cluster over 2,500 sessions and calls 96% of them noise**.

There are no density-separated modes in this feature space. The data
is one continuous cloud, and the mixture's seven components are
**cuts through a continuum rather than a taxonomy of distinct
session types**. That is a meaningful distinction for anything built
on top: the partition works as a scoring function, and a trader who
reads it as "there are seven kinds of day" will be over-reading it.

Three algorithms, three different answers, and together they are
coherent: the feature space is continuous (density), position in it
predicts the outcome (mixture, control survives at p = 0.0117), and
position does not persist from one session to the next (HMM).

That reconciles §11.1 with §10. The mixture's seven-way partition
carries real information; the meta-model's coarse 27-cell state does
not (p = 0.30); and neither supports the word *regime*, which implies
a state that persists long enough to be worth detecting. Phase 17's
detectors found nothing to detect partly because, at the session
level, there is nothing there to persist.
## 12. The fourteen atlases

All fourteen are in `docs/evidence/p818/atlas.json`, keyed as listed.

| # | atlas | where it lives | headline |
|---|---|---|---|
| 1 | **Global Parameter** | `atlas_01_global_parameter` | 6,510 cells; best t = 2.61; none clears family-wise |
| 2 | **Market State** | `atlas_02_market_state` | 77 variables scanned; 3 of the top 12 survive their control |
| 3 | **Microstructure** | `atlas_03_microstructure` | ranks **last** of five families out of sample |
| 4 | **Liquidity** | `atlas_04_liquidity` | ranks **first**, spread +0.4243 R on the holdout |
| 5 | **Volatility** | `atlas_05_volatility` | third of five; the compression theory weakens for a third milestone |
| 6 | **Hidden State** | `atlas_06_hidden_state` | see §11 |
| 7 | **Transfer** | `atlas_07_transfer` | index +0.0605, FX −0.0391 (t = −6.04) |
| 8 | **Execution** | `atlas_08_execution` | 9 of 28 instruments have any cost headroom; NQ.F has 0.25 bps |
| 9 | **Deployment** | `atlas_09_deployment` | best supported payout 0.298, NQ.F, reference rule |
| 10 | **Parameter Drift** | `atlas_10_parameter_drift` | 4–6 winners per axis in 43 quarters; carry-over excess +0.01 to +0.12 |
| 11 | **Regime** | `atlas_11_regime` | the anchor decay; HMM persistence |
| 12 | **Self-Learning** | `atlas_12_self_learning` | adaptive loses to static at the base cadence; skill 0.23–0.83 by protocol |
| 13 | **Refutation** | `atlas_13_refutation` | §7 in full |
| 14 | **Funded Playbook** | `atlas_14_funded_playbook` | per-account baskets, with the window counts that disqualify most of them |

---

## 13. The eleven questions

**1. What causes opening-range profitability?**
The auction at the open, and nothing else that this study could
isolate. The identical rule displaced to a range starting later in the
session loses money at every one of seven later anchors, monotonically
over the first two and a half hours (§4.1). Within that, the variable
that carries the most out-of-sample signal is how far price travelled
overnight relative to where the session opened (§5.1, §7.2).

**2. What destroys it?**
Cost, first and by a distance. Every value of every parameter axis is
net-negative on average after each instrument's own cost (§3.2), and
the gap between gross and net on the reference rule is 0.053 R against
a gross of 0.006. Second, distance from the open. Third, the absence
of an opening auction: FX is significantly negative at t = −6.04.

**3. What variables matter most?**
Liquidity interaction (holdout spread +0.4243 R) and overnight
positioning (+0.2728), which are two views of the same thing. Then
volatility (+0.0712), calendar (+0.0402), and **microstructure last
(+0.0302)**. Only three variables survive a randomisation control:
distance from the open to the overnight high, to the overnight low,
and the count of reference levels the opening range leaves untouched.

**4. What parameters are optimal?**
Directionally: the longest range, the latest cutoff, the largest
target, an adaptive stop and volume-confirmed entry — fewer, later,
more-confirmed, longer-held trades. But **no specific cell survives a
family-wise correction** (p = 0.053 on a 60-candidate set, and the
atlas's best cell is far below that family's null p95 of 4.51), so
there is no optimal parameter to report, only a direction.

**5. When do those parameters change?**
Constantly and unpredictably. Four to six distinct winners per axis
across 43 quarters; the carry-over excess over chance is +0.01 on the
stop model and on the entry logic.

**6. Can those changes be detected automatically?**
Not on this data. All four detectors, calibrated to a common
false-alarm budget and validated on synthetic shifts, fire zero times
on 129 monthly observations. The limit is statistical power, not
method.

**7. Can ORB adapt automatically?**
It can be made to adapt, and the adaptation does not earn its keep.
Adaptive loses to static at the base cadence, and the measured skill
ranges from 0.23 to 0.83 depending on the retraining schedule. The
meta-model's gain over always-trading comes from **trading 47% of
sessions instead of 100%**, and its state labels fail their control at
p = 0.30.

**8. What is the highest-confidence deployable configuration?**
NQ.F alone on the reference rule: 2,357 trades, net +0.0492 R, holdout
+0.0691, payout 0.298 within ninety days from 458 windows. It is the
highest-*confidence* one because it has the most data behind it, not
because it is the best-scoring — the best-scoring baskets rest on
fewer than a hundred independent observations and two have no holdout
at all.

**9. What is the realistic probability of first payout?**
Unchanged from P817 at **≈ 0.05**, and for the same reason: the CME
execution adapter does not exist, so P(live and trading within a
fortnight) is still about 0.20. What P818 changes is the conditional
term. P817 put P(edge survives live) at 0.43; on an unfiltered panel
where the pooled result is t = 1.37, no parameter cell clears its
correction and nine of twelve top state variables fail their controls,
**0.43 is too high. 0.25–0.30 is defensible.** That moves the product
to ≈ 0.03.

**10. What evidence would invalidate the entire ORB programme?**
Three things, each measurable and none yet measured:
* **A range anchored away from the open earning what the open earns**,
  on a panel of this size. §4.1 is the load-bearing result; if it
  reverses, the mechanism claim is empty.
* **A live fill log showing realised slippage above the cost tolerance**
  of the deployed instrument. NQ.F on the champion cell dies at 1 bp.
* **A year of live trading at the reference rule's measured
  expectancy.** At +0.0061 R and 1 trade per day, a year is 250 trades
  and a standard error of 0.06 R — so a live year cannot even
  distinguish this edge from zero. That is itself the verdict.

**11. What invariant mechanism has survived across all market regimes?**
Narrower than the programme hoped. Across eighteen years, five eras
and four asset classes, what is stable is that **the morning is where
it works and the afternoon is where it does not** — the far anchor is
worse than the open in four of five equity eras and all three
tradeable ones. What is *not* stable is the shape of the decay
in between (monotone in 0 of 5 equity eras) or the relation between
the open's dominance and the edge's size: the open's share of the
day's range rose steadily from 0.456 to 0.518 over eighteen years
while the edge moved within a band of 0.013 and did not trend.

So the invariant is: **there is an auction at the open whose
resolution is directionally informative; there is no equivalent
auction later in the day; and a market without an open has no such
effect to find.** Its magnitude is not predicted by how large the
opening range is, which is the part of the story P817's
cross-sectional correlation made look stronger than it is.
## 14. The Self-Learning Framework, as a thing that exists

`apps/core/scripts/research/p818/adaptive.py` and `drift.py` implement
the framework the brief asks for, and it runs. The protocol is:
train on a trailing window, validate on the next slice, deploy on the
slice after that, roll forward. Four detectors watch the deployed
series, each calibrated to a common false-alarm budget on shuffled
copies of that series.

It is delivered working and **not recommended for deployment**, for
three reasons established above: it loses to a static choice at the
base cadence (§9.3), its measured skill quadruples with the retraining
schedule, and there is nothing for its detectors to detect at monthly
resolution (§9.2).

What it is good for is the negative it produced. The framework is the
apparatus that establishes adaptation does not help here, and that is
worth more than a framework that produces a number nobody can check.

---

## 15. Recommendation for P819

**Stop researching the opening-range breakout.** Not because it is
disproven — §4.1 is the strongest mechanism evidence the programme has
produced — but because eight hundred and nineteen milestones of
measurement cannot substitute for the one measurement that has never
been taken.

The binding constraint has been the same since P816: **no live fill
has ever been observed by this programme**. P818 adds a sharper reason
to care. NQ.F on the champion configuration dies at **1 basis point**
of cost. The difference between a strategy that works and one that
does not is now smaller than the uncertainty in the execution
assumption, and no amount of further backtesting can shrink it.

P819 should build the CME execution adapter, log requested level
against achieved price on every entry, and run the reference rule on
demo across ES.F, NQ.F, GC.F and SI.F. Not to make money — at
+0.0061 R the expected profit of a demo year is indistinguishable from
zero — but to measure the one number that decides whether any of this
is tradeable.

---

## 16. Failure register

| # | what | how it was caught | consequence |
|---|---|---|---|
| 1 | P815's one-cent stop floor applied to exchange rates | counting trades per FX pair in P817's stored panel | eight of twelve FX pairs contributed twenty trades between them to a published finding |
| 2 | the retest entry reading the entry bar's pre-entry excursion as profit | a t-statistic of 65.8 in the first atlas | eleven of the top eleven cells were artefacts |
| 3 | three vendor series spliced from two price scales | a session with an open of 826 and a high of 23,471 | the highest reference expectancy in the panel was corrupt data |
| 4 | ordered features compared across instruments on raw scales | ATR spanning a factor of three million | half the feature scan was measuring instrument identity |
| 5 | the meta-model scored only on sessions its own pick traded | its arm had 11,431 sessions against the baselines' 24,465 | a selection difference read as +0.0162 R of skill |
| 6 | baskets scored on the reference rule while labelled as the champion's | reading the driver after it ran | Phase 13 answered the wrong question until re-run |
| 7 | the price-scale guard counting empty days as corrupt sessions | NQ.F showing 554 "rejections" | the data-quality number was meaningless until the guard moved after the completeness check |
| 8 | `rolling_best` called on the wrong module | an AttributeError that aborted the analysis chain | Phase 14 did not run on the first pass |

Five of the eight were found by a number being too good, and the
largest effects in this milestone's first drafts were all artefacts.
That is now a pattern across five consecutive milestones and it is the
strongest argument for the controls in §7: **the t-statistic is not
the discriminator. The control is.**

---

## Appendix

**Published report:** <https://claude.ai/artifact/K4GRPhaein7SFvwr2nz3Po>

**Machine-readable:** `atlas.json` — all fourteen atlases, every
parameter cell, every scanned variable with its raw and
within-instrument statistics, every randomisation control, the
walk-forward arms, the mixture's cluster profiles, and the full
invariance table.

**Code:** `apps/core/scripts/research/p818/` — seventeen modules.
`tape.py` (sessions and the data-quality guards), `engine.py` (the
generalised rule and the bisection that makes the grid affordable),
`grid.py` and `atlas.py` (Phase 2), `micro.py`, `overnight.py`,
`liquidity.py`, `volatility.py`, `events.py`, `build.py` (Phases 4–8),
`latent.py` (Phase 9: k-means, diagonal Gaussian mixture, density
clustering, hidden Markov, all hand-written), `conditional.py`
(scanning and attribution), `drift.py` (Phases 14 and 17: ADWIN,
CUSUM, Page-Hinkley, Bayesian change point), `adaptive.py`
(Phases 15, 16, 18), `execution.py` (Phase 12), `destroy.py` (the
placebos and leave-one-out), `stats.py` (the month-block machinery).

The payout model and the firm table are P815's and P800's, reused
unchanged.
