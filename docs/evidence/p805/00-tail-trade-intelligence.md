# P805 — Tail Trade Intelligence

**Question.** Why do the trades that carry the ORB's entire return exist?
What conditions produce them? Are they random outliers, or a persistent
hidden state?

**Answer.** They are not random, and they are not a hidden market state.
They are a geometric consequence of the rule's own arithmetic. The target
sits at ten times a distance that varies by a factor of three from day to
day. When that distance is small, the target is physically nearer, and it
gets hit. That single pre-trade condition — a narrow opening range —
produces a **7.15× concentration**. Every other market condition tested
is flat.

This is descriptive work. It creates no filter, changes no entry and no
exit, and runs no tournament.

Published report: [The Narrow Open](https://claude.ai/artifact/6D3SJBF79pXhWaYJVngFWX)

---

## 0. What the tail actually is

P804 reported "the top 1% of trades." That description does not survive
contact with the data.

Every trade that reaches the published 10× target exits at **exactly
+10.0 R**, because the exit price *is* the target. The R series therefore
has a **120-way tie at its maximum** (109 inside the window with a full
trailing year of history, which this analysis requires). A 1% cut takes
43 of those 109 in whatever order the sort produced.

| | |
|---|---|
| trades analysed | 4,328 of 4,574 (a full trailing year is needed for the features) |
| the 1% cut | 43 trades |
| trades tied at exactly +10.0 R | 109 |
| trades exiting at the target | 109 |
| 110th largest R | +9.84 |

**The 45 are not a category. The 120 are.** This analysis uses the target
hits. To confirm nothing rests on that choice, drawing 43 of the 109 at
random a thousand times moves the headline statistic — the share of the
tail whose opening range sits below the median percentile — from 0.697
for the whole tie to a resampled median of **0.698**, with 90% of draws
inside [0.605, 0.791]. The finding does not depend on which slice is taken.

## 1. Method

Fifty-three conditions were measured around each of the 4,328 trades,
split by what could be known:

- **PRE** — knowable at 09:35, when the trade is placed. Built from
  sessions strictly before today plus today's opening range, which has
  closed by then.
- **INTRA** — what happened after entry. Descriptive only. An INTRA
  feature can explain a trade; it can never have selected it.

Three defences against manufacturing findings from 53 tests on a group of
109:

1. **Mann-Whitney rank tests**, so no distributional assumption is made
   of features that are skewed and bounded in different ways.
2. **Cliff's delta with a 95% interval** on every comparison, so a
   difference cannot be significant and tiny and still be reported as a
   result. A feature survives only at Bonferroni p < 0.05 **and**
   |δ| ≥ 0.147, Romano's threshold for an effect that is at least small.
3. **A max-statistic permutation test over the whole family.** Shuffling
   group labels leaves each feature's ranks untouched, so a permuted
   statistic is a rank sum over a random subset. The largest |z| across
   all 53 features is scored against the largest |z| a fishing expedition
   would produce.

**Family-wise result: largest |z| = 17.83, p = 0.00005** across 20,000
permutations. Something in this family is real. Only then is any
individual feature believed.

## 2. What survives

**19 of 53 features survive. Seven are knowable before the entry, and six
of those seven are the same thing.**

### Knowable at 09:35

| feature | tail | rest | Cliff's δ | 95% CI | size |
|---|---|---|---|---|---|
| entry-to-stop distance, % of price | 0.0010 | 0.0020 | **−0.530** | [−0.616, −0.443] | large |
| opening range percentile, trailing 250 | 0.296 | 0.568 | −0.361 | [−0.456, −0.265] | medium |
| opening range ÷ its 250-session median | 0.813 | 1.071 | −0.357 | [−0.456, −0.257] | medium |
| opening range ÷ its 20-session median | 0.818 | 0.990 | −0.338 | [−0.426, −0.249] | medium |
| opening range, % of price | 0.0019 | 0.0027 | −0.327 | [−0.428, −0.225] | small |
| in a compressed regime (rate) | 44.0% | 21.6% | +0.224 | [+0.130, +0.319] | small |
| in an expanded regime (rate) | 9.2% | 31.2% | −0.221 | [−0.277, −0.164] | small |

Six measurements of one condition: **the opening range was narrow.** The
tail's median stop distance is exactly half the rest's.

### What happened once the trade was on

| feature | tail | rest | δ | note |
|---|---|---|---|---|
| favourable excursion in trade, R | 10.50 | 1.10 | +0.999 | definitional |
| breakout distance, R | 12.05 | 2.28 | +0.945 | near-definitional |
| session favourable travel, R | 13.25 | 2.62 | +0.944 | near-definitional |
| **momentum persistence** | **0.667** | **0.400** | **+0.854** | not definitional |
| session range, R | 15.15 | 5.98 | +0.842 | near-definitional |
| adverse excursion in trade, R | −0.33 | −1.21 | +0.820 | bounded by the stop |
| expansion ratio (session ÷ opening range) | 8.40 | 4.47 | +0.733 | |
| session adverse travel, R | −0.42 | −2.43 | +0.634 | |
| session range, % of price | 0.0180 | 0.0121 | +0.336 | |
| bars held | 19 | 5 | +0.258 | |
| session open-to-close return | −0.0071 | +0.0009 | −0.248 | direction artefact |
| exit hour, Eastern | 11:00 | 09:00 | +0.244 | |

Most of these restate what a target hit *is* and are marked so. The one
that does not is **momentum persistence**: on tail days two thirds of the
bars held close the trade's way, against two fifths otherwise. The day
trends, bar after bar, rather than lurching once.

## 3. What was measured and rejected

**34 of 53 failed.** Every one was measured; none is reported as a
finding. The notable rejections, because their absence is the result:

| condition | Cliff's δ | 95% CI | Bonferroni p | verdict |
|---|---|---|---|---|
| realised volatility percentile | −0.017 | [−0.126, +0.092] | 1.000 | rejected |
| ATR percentile | +0.020 | [−0.088, +0.129] | 1.000 | rejected |
| distance from the 200-day mean | −0.005 | [−0.116, +0.106] | 1.000 | rejected |
| distance from the 50-day mean | −0.071 | [−0.171, +0.029] | 1.000 | rejected |
| trend duration | +0.063 | [−0.053, +0.180] | 1.000 | rejected |
| Kaufman efficiency ratio | −0.038 | [−0.144, +0.069] | 1.000 | rejected |
| 60-day return autocorrelation | −0.073 | [−0.199, +0.052] | 1.000 | rejected |
| absolute overnight gap | +0.053 | [−0.052, +0.157] | 1.000 | rejected |
| prior-day return | −0.059 | [−0.156, +0.038] | 1.000 | rejected |
| prior-day close position in range | −0.071 | [−0.173, +0.032] | 1.000 | rejected |
| week-to-date return | −0.019 | [−0.114, +0.076] | 1.000 | rejected |
| drawdown from the 252-day high | −0.004 | [−0.111, +0.102] | 1.000 | rejected |
| Bollinger width percentile | −0.047 | [−0.164, +0.070] | 1.000 | rejected |
| short-over-long volatility ratio | +0.028 | [−0.089, +0.144] | 1.000 | rejected |
| opening-bar volume vs its median | −0.021 | [−0.134, +0.091] | 1.000 | rejected |
| in a crisis (>10% off the high) | +0.017 | [−0.058, +0.092] | 1.000 | rejected |
| in a high-volatility regime | −0.021 | [−0.095, +0.053] | 1.000 | rejected |
| in a bull regime | −0.011 | [−0.095, +0.072] | 1.000 | rejected |

Two near-misses, rejected on the rule declared before testing:

- **direction (long vs short)**: the tail is 38 long and 71 short, 34.9%
  long against 50.7% in the rest. Raw p = 0.0011, but Bonferroni across
  53 tests gives **0.057**, and δ = −0.159 is barely past negligible.
  Rejected. It is also the same phenomenon as the negative session return
  above, counted twice, not a second finding.
- **narrowest opening range of the last seven**: Bonferroni p = 0.007,
  which clears — but δ = +0.123 is **negligible**. Rejected on effect size.

## 4. Regime comparison tables

Rate at which a trade in each regime becomes a tail trade:

| regime | trades | tail | rate |
|---|---|---|---|
| **compressed opening range** | 960 | 48 | **5.00%** |
| normal | 2,040 | 51 | 2.50% |
| **expanded opening range** | 1,328 | 10 | **0.75%** |
| | | | |
| low volatility | 1,144 | 35 | 3.06% |
| middle volatility | 2,301 | 54 | 2.35% |
| high volatility | 883 | 20 | 2.27% |
| | | | |
| bull | 3,264 | 81 | 2.48% |
| bear | 493 | 17 | 3.45% |
| sideways | 571 | 11 | 1.93% |
| | | | |
| crisis | 761 | 21 | 2.76% |
| calm | 3,567 | 88 | 2.47% |

**Every regime taxonomy is flat except compression.** Volatility spans
2.27–3.06%. Trend spans 1.93–3.45%. Crisis against calm is 2.76% against
2.47%. Compression spans 0.75–5.00%, a 6.6× range.

## 5. Concentration analysis

By opening-range quintile, narrowest first. This is the concentration,
quantified:

| quintile | percentile range | trades | tail | **rate** |
|---|---|---|---|---|
| Q1 | 0.000–0.232 | 866 | 43 | **4.96%** |
| Q2 | 0.232–0.448 | 866 | 29 | 3.35% |
| Q3 | 0.448–0.664 | 865 | 17 | 1.97% |
| Q4 | 0.664–0.844 | 866 | 14 | 1.62% |
| Q5 | 0.844–1.000 | 865 | 6 | **0.69%** |

**Monotone across all five. Q1 over Q5 = 7.15×. Difference +4.27 points,
p = 8.4 × 10⁻⁸.**

### Does the tail cluster in time? No.

Six questions about *when* the tail falls, corrected together:

| test | raw p | Bonferroni | verdict |
|---|---|---|---|
| clustering within ±10 sessions | 0.0335 | 0.201 | rejected |
| year | 0.0335 | 0.201 | rejected |
| month | 0.921 | 1.000 | rejected |
| quarter | 0.765 | 1.000 | rejected |
| day of week | 0.743 | 1.000 | rejected |
| week of month | 0.806 | 1.000 | rejected |

Tail trades sit near other tail trades 70 times within ±10 sessions
against 50.4 expected — a ratio of 1.39 — but that is what six tests
produce by chance. **Nothing in the calendar survives.** The tail does not
cluster in time, around volatility events, or around trend events. It
clusters in one place only: narrow opening ranges.

## 6. Hidden-state assessment

A target hit is the statement that the session travelled ten stop
distances the trade's way. In logs that is an exact identity:

```
log(mfe_r) = log(favourable travel / price) − log(stop distance / price)
```

Both terms are measured on the same trades and add to the whole gap by
construction. The tail's advantage over the rest splits:

| | log gap | share |
|---|---|---|
| total | +1.854 | |
| the day was bigger | +1.213 | **65.4%** |
| the opening range was smaller | +0.641 | **34.6%** |

**Only the second term is knowable at 09:35.** About one third of what
makes a tail trade is visible before the trade is placed. Two thirds is
the day happening to run, and nothing measured here forecasts it.

That is the hidden-state answer: **there is no hidden market regime.**
There is a fixed-multiple target applied to a variable distance. The
target's position in price is 10 × the stop, so a narrow opening range
puts it physically nearer and it is reached more often. What remains is
the day, and the day is not predicted by trend, volatility, ATR, gaps,
crisis, prior structure, or the calendar.

### Why this explains P804's null tournament

P804 tested "skip the narrowest opening-range quintile" and rejected it.
P805 shows why: **Q1 is where the tail lives.** But it is also where cost
lives, because cost is charged against the stop distance and Q1's stop is
the smallest:

| quintile | tail rate | gross R | median cost_r | net R |
|---|---|---|---|---|
| Q1 | 4.96% | +0.1264 | 0.0348 | +0.0855 |
| Q2 | 3.35% | +0.1814 | 0.0248 | +0.1517 |
| Q3 | 1.97% | +0.0554 | 0.0195 | +0.0326 |
| Q4 | 1.62% | +0.1279 | 0.0151 | +0.1098 |
| Q5 | 0.69% | +0.0039 | 0.0103 | −0.0074 |

**The tail-rate ladder is monotone. The profit ladder is not.** Q1 has
seven times Q5's tail rate and earns less than Q2. Q3 has more tail
trades than Q4 and earns a third as much. The narrow ranges that produce
the tail also pay the most cost per unit of risk, and the two effects
fight to a draw. Concentration of tail *events* is not concentration of
*profit*, and reading the first as the second is the error this table
exists to prevent.

## 7. The final question

> Are the trades consistent with random extreme outcomes, or do they
> originate from identifiable and repeatable market conditions?

**B, with one condition and a hard limit on what it buys.**

They are **not random**. The concentration is real, monotone across five
quintiles, 7.15× from narrowest to widest, at p = 8.4 × 10⁻⁸, and it
survives a family-wise permutation test over 53 features.

The condition is **identifiable and repeatable**: the opening range is
narrow relative to its own recent history. It is knowable at 09:35, it is
measurable from the tape alone, and it needs no model.

But it is **one condition, and it is mechanical rather than behavioural**.
It is not a market regime. Trend, volatility, ATR, realised volatility,
range expansion, gaps, prior-day structure, weekly structure, crisis,
mean-reversion state and every calendar dimension were measured and all
failed. The concentration comes from the rule's geometry: a target fixed
at ten times a distance that varies threefold.

And it explains only **34.6%** of the gap. The other 65.4% is the day
running, which nothing measured here anticipates.

---

Measured on the same 2,391,926 five-minute candles as P804, 2008–2026.
Scripts in `apps/core/scripts/research/p805/`; full statistics in
`tail-intelligence.json` beside this file.

**Correction to P804.** Its published chart labelled the 10R column 119.
The true count of target exits is 120: one of them carries floating-point
rounding to 9.999999999999979 and fell into the adjacent histogram
bucket. The chart has been corrected; no other P804 figure is affected,
since every other count was taken from the exit reason rather than the
bucket.
