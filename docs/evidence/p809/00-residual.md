# P809 — Residual Gap Report

**Question.** A validated momentum-driven simulation reproduced 52.2% of
the measured wide-versus-narrow expectancy gap. What generates the other
47.8%?

**Answer.** Two things, in this order.

1. **A simulator misspecification.** P808 measured a drift that arrives
   as a ramp — 55.3% of it lands in the first hour — and then handed the
   simulator one flat number spread evenly over the session. Feeding the
   measured shape instead, with nothing else changed and nothing fitted,
   takes the reproduced share from 44.5% to **79.9%** of the raw observed
   gap once each configuration's own zero-point bias is removed.

2. **A measurement convention.** A five-minute candle records four prices
   and no order. On 199 of 4,000 sessions the narrow side's stop and
   target both sit inside one candle, and the backtest has to guess. That
   guess is worth **0.547 R** of ambiguity — more than twice the whole
   observed gap. Re-reading the same trades at one minute moves the gap
   from +0.2353 to +0.2078; extrapolating the measured resolution rate to
   the sixty trades still ambiguous at one minute puts it at **+0.1960**
   [+0.1868, +0.2013].

Against that resolution-corrected observed gap, the bias-corrected
simulation with the measured drift shape reproduces **96.0%**.

**And the residual was never statistically established.** The observed
gap is +0.2353 with a standard error of 0.0627. P808's residual of
+0.1124 is **1.8 standard errors** from zero (paired test: +0.1141 ±
0.0627, t = 1.82, **p = 0.069**). The "52.2% explained" figure carries a
95% interval of roughly **[34%, 109%]**. After the drift-shape correction
the residual is +0.0268 ± 0.0627, **t = 0.43, p = 0.669**.

**Verdict: B and C, resolved into E. Not F.** No second market mechanism
is required, and none is detectable at this sample size.

Attribution only. No entry, exit or parameter is changed, no filter is
added, nothing is optimised, and no deployment advice is given.

Published report: [Nothing Left To Explain](https://claude.ai/artifact/Hnpwn1QehqPEyvvro7U53X)

---

## 1. Exact Expectancy Reconciliation

Every trade ends at the stop, the target or the close, so both the
measured and the simulated expectancy split into three buckets that sum
to the total by construction. The identity is checked, not assumed.

**Measured, 4,000 sessions, five-minute tape:**

| exit | wide | narrow | gap |
|---|---|---|---|
| stop | −0.770000 | −0.914500 | +0.144500 |
| target | +0.232500 | +0.680000 | −0.447500 |
| close | +0.615496 | +0.077150 | +0.538345 |
| **total** | **+0.077996** | **−0.157350** | **+0.235345** |
| identity check | −0.000000 | −0.000000 | 0.000000 |

**Simulated, P808's configuration (one seed, so that the buckets sum to
that seed's own total), and the residual:**

| bucket | simulated | measured | residual |
|---|---|---|---|
| stop | +0.1421 | +0.1445 | **+0.0024** |
| target | −0.5377 | −0.4475 | **+0.0902** |
| close | +0.5241 | +0.5383 | **+0.0143** |
| **total** | **+0.1285** | **+0.2353** | **+0.1069** |

Two facts fall out immediately and they determine everything that
follows.

**The residual is 84% one bucket.** +0.0902 of +0.1069 sits in the
target bucket — the simulator hands out more ten-R wins than the tape
does.

**The residual is 91% one side.** Averaged over four seeds, simulated
wide +0.0682 against a measured +0.0780 leaves +0.0098; simulated narrow
−0.0548 against a measured −0.1573 leaves +0.1025, for a total of
+0.1123 — P808's +0.1124. The narrow side is where the whole
question lives, and the narrow side is the one whose stop is close enough
for a single five-minute candle to span both barriers.

The exact discrepancy is one number: the simulator gives the narrow side
a **7.63%** chance of a ten-R target against the tape's **6.80%**. That
0.0083 of probability, times eleven R, is 0.091 R.

---

## 2. Falsification First: is there a residual at all?

The brief says to attempt to kill the residual before proposing anything.
The first attempt succeeds well enough to reframe the rest of the report.

The observed gap is a mean over 4,000 sessions of a per-session
difference whose standard deviation is **3.97 R** — the narrow side swings
between −1 and +10 R and does so often.

| statistic | value |
|---|---|
| observed gap | **+0.235345** |
| standard deviation | 3.9684 |
| standard error | **0.062746** |
| t | 3.751 |
| p | 0.00018 |
| 95% interval | **[+0.1124, +0.3583]** |
| bootstrap 95% (4,000 draws) | [+0.1122, +0.3591] |

**The simulated gap of +0.1230 falls inside that interval** — in fact
almost exactly on its lower bound.

Formed as a paired per-session difference, which is the sharpest
available test because the simulation runs on the same sessions with the
same geometry:

| configuration | observed | simulated | residual | se | t | p |
|---|---|---|---|---|---|---|
| P808 flat drift | +0.2353 | +0.1212 | **+0.1141** | 0.0627 | 1.82 | **0.069** |
| measured drift ramp | +0.2353 | +0.2085 | **+0.0268** | 0.0627 | 0.43 | **0.669** |
| ramp + vol shape | +0.2353 | +0.1817 | +0.0537 | 0.0626 | 0.86 | 0.392 |

**P808's residual was never significant.** At p = 0.069 it is a point
estimate consistent with zero. Propagating the interval on the observed
gap through the ratio, "52.2% explained" means "somewhere between about
34% and 109% explained." Reporting 47.8% as a quantity to be explained
overstated what the sample could resolve.

That does not make the residual zero, and the rest of this report treats
it as a real point estimate worth attributing. It does set the bar: any
mechanism proposed to explain 0.11 R has to beat a null that is already
not rejected.

---

## 3. Resolution Sensitivity Analysis

The vendor serves one-second, five-second, fifteen-second, thirty-second
and one-minute candles as well as five-minute. The identical rule — same
opening range, same 09:35 entry, same stop, same ten-R target, same close
— was re-run at one minute across the whole sample, and at one second on
the window where the sub-minute tape exists (from 2026-04-27, 91
sessions). The one-minute tape reproduces the five-minute entry and close
prices **exactly** on every session checked, so the two are consistent
aggregations of the same data.

### The wide side is resolution-proof

| | 5 min | 1 min | 1 sec |
|---|---|---|---|
| ambiguous trades | **0** | **0** | **0** |
| convention width | 0.0000 | 0.0000 | 0.0000 |
| expectancy (full sample) | +0.077996 | +0.077996 | — |

No wide trade in 4,000 sessions has a candle that spans both its
barriers. Its expectancy is identical under both conventions at every
resolution. Category C is empty on the wide side.

### The narrow side is not

| | 5 min | 1 min | 1 sec (91-session window) |
|---|---|---|---|
| ambiguous trades | **199** (4.98%) | **60** (1.50%) | **0** |
| convention width, full sample | **0.5473 R** | **0.1650 R** | — |
| convention width, 1s window | 1.6923 R | 0.9670 R | **0.0000 R** |
| expectancy, full sample | −0.157350 | −0.129850 | — |

**The ladder converges.** At one second the ambiguity is not small, it is
gone: every barrier race on that window resolves to an observed order,
and the narrow side's expectancy is the same number under both
conventions.

**The correction has a measured direction and size.** Of the 139 trades
that were ambiguous at five minutes and resolved at one minute, **10
resolved in the target's favour** — a rate of 7.19%, Wilson 95%
[3.95%, 12.74%]. Each such trade moves by 11 R, so:

| | gap | narrow |
|---|---|---|
| five-minute tape, stop-first | +0.235345 | −0.157350 |
| one-minute tape, stop-first | **+0.207846** | −0.129850 |
| measured correction | **−0.027500** | +0.027500 |
| extrapolating 7.19% to the remaining 60 | **+0.195975** | −0.117979 |
| 95% on that extrapolation | [+0.186830, +0.201321] | |
| hard bounds if all 60 or none flip | [+0.042846, +0.207846] | |

The flip rate does not rise with how far the candle overshot the target
(10.0%, 9.1%, 6.5% across overshoot bands), so extrapolating it to the
sixty largest-range candles is if anything generous to the correction.
The ambiguity is spread across the sample, not one era: 2008 contributes
14 of the 199, 2022 contributes 30, 2024 contributes 31.

**Resolution error is real, confined to the narrow side, and worth about
−0.039 R of the observed gap — roughly a third of P808's residual.**

---

## 4. Simulator Validation Report

### The zero-point test

Optional stopping says a driftless price gives the same expectancy at
every stop width, so the driftless wide-versus-narrow gap must be exactly
zero. That is a theorem and it holds on this exact problem set, not on a
grid of round numbers. Whatever a configuration returns instead of zero
is its own bias, and subtracting it is the only honest way to read its
answer.

| configuration | driftless gap (theory: 0) | wide | narrow |
|---|---|---|---|
| P808 baseline | **+0.0183** | −0.0020 | −0.0203 |
| measured drift ramp | **+0.0183** | −0.0020 | −0.0203 |
| ramp + vol shape | **+0.0593** | +0.0030 | −0.0563 |
| ramp + vol + empirical | **+0.0945** | −0.0124 | −0.1069 |
| target wins ties | **−0.2409** | −0.0020 | +0.2389 |

This table is the reason the rest of the report reads the way it does.
Adding the measured volatility profile and real increment tails makes the
simulator look better and *be* worse: its zero-point bias rises from
0.018 to 0.095, and most of the apparent improvement is that bias. Only
the drift-shape correction leaves the bias untouched.

### The convention, inside the simulator

| | gap | narrow | narrow p(target) |
|---|---|---|---|
| stop wins a tied candle | **+0.1285** | −0.0562 | 0.0763 |
| target wins a tied candle | **−0.1293** | +0.2015 | 0.0997 |
| **swing** | **0.2578** | 0.2577 | |

Changing which barrier wins a tied candle moves the simulated gap by
0.258 R — **larger than the entire observed gap of 0.235 R** and 2.4
times P808's residual. The same choice on the tape is worth 0.547 R. The
residual sits comfortably inside the ruler's own graduation.

### Monitoring

| method | theorem error in P(stop) | verdict |
|---|---|---|
| Brownian bridge | **0.0046** | used |
| sixty sub-steps a bar | 0.0178 | worse, at sixty times the cost |
| bar closes only | 0.1356 | rejected |
| real donor paths with real intrabar extremes | 0.0909 | rejected |

P808's bridge is the most accurate barrier monitor available here, not a
convenience. Sub-step monitoring converges as √Δt and is still four times
worse at sixty sub-steps a bar, so it was validated and not run on the
population. The donor construction — replaying whole real paths with
their real highs and lows — fails the theorem badly enough to be unusable,
and is reported as rejected rather than as a result.

### Every configuration, on one scale

For completeness, the configurations that vary a distributional
assumption without the drift-shape correction. All raw; the zero-point
readings in the first table of this section are what to subtract.

| configuration | gap | narrow | narrow p(target) | theorem error |
|---|---|---|---|---|
| baseline, four seeds | +0.1285 / +0.1238 / +0.1186 / +0.1210 | −0.055 avg | 0.0765 avg | 0.0046–0.0071 |
| empirical increments | +0.1505 | −0.0895 | 0.0731 | 0.0092 |
| measured vol shape | +0.1246 | −0.0703 | 0.0749 | 0.0046 |
| empirical + vol shape | +0.1652 | −0.1216 | 0.0705 | 0.0092 |
| measured drift ramp | **+0.2064** | −0.1011 | 0.0725 | **0.0046** |
| **measured (the tape)** | **+0.2353** | **−0.1573** | **0.0680** | — |

The distributional corrections all move the narrow target rate towards
the tape's 0.0680 — and all of them buy that by raising the simulator's
own zero-point bias. The drift ramp moves it just as far and does not.

### Monte Carlo error

Four seeds of the baseline: +0.1285, +0.1238, +0.1186, +0.1210. Standard
deviation **0.00425**, standard error on the mean 0.0021. P808's residual
is 26 Monte Carlo standard deviations. **Simulation noise is not the
answer.**

**Maximum plausible simulator-induced error: 0.258 R** from the intrabar
convention alone, plus a zero-point bias of up to 0.095 R in the
configurations that add distributional detail. Both exceed the residual
they were being asked to explain.

---

## 5. Residual Mechanism Investigation

### What P808 assumed without knowing it

P808 measured the drift as a ramp. Its own persistence profile rises from
+0.25 bps at 09:40 to +5.90 bps at 14:35. It then took the endpoint,
+5.296 bps, and handed the simulator a constant per-bar drift of
5.296/77.

That is not what the tape does:

| by | share of the total drift arrived | uniform would be | ratio |
|---|---|---|---|
| bar 1 (09:40) | 0.048 | 0.013 | **3.66×** |
| bar 6 (30 min) | 0.355 | 0.078 | **4.56×** |
| bar 12 (60 min) | **0.553** | 0.156 | **3.55×** |
| bar 24 (120 min) | 0.691 | 0.312 | 2.22× |
| bar 48 | 0.965 | 0.623 | 1.55× |
| bar 60 | 1.115 | 0.779 | 1.43× |
| bar 77 (close) | 1.000 | 1.000 | 1.00× |

**More than half the day's drift has arrived by the first hour, and the
profile overshoots before giving back in the last hour.** The narrow side
has a median life of one bar and is 93% resolved within an hour. Flat
drift gives it almost none of the effect it actually experiences.

### What correcting it does

| configuration | raw gap | zero-point bias | **corrected** | share of +0.2353 | share of +0.1960 |
|---|---|---|---|---|---|
| P808 baseline | +0.1230 | +0.0183 | **+0.1047** | 44.5% | 53.4% |
| **measured drift ramp** | +0.2064 | +0.0183 | **+0.1881** | **79.9%** | **96.0%** |
| ramp + vol shape | +0.1780 | +0.0593 | +0.1187 | 50.4% | 60.6% |
| ramp + vol + empirical | +0.2198 | +0.0945 | +0.1253 | 53.3% | 63.9% |
| ramp + per-quintile drift | +0.1903 | +0.0183 † | +0.1720 | 73.1% | 87.8% |

† the per-quintile run differs from the ramp run only in the drift it
feeds each session, and every one of those is zero in the driftless
calibration, so it inherits the ramp's zero point exactly.

The drift ramp also fixes the bucket that held the residual: the narrow
side's simulated target rate falls from **0.0763 to 0.0725**, against a
measured 0.0680 at five minutes and 0.0705 at one minute.

Nothing here is fitted. The drift shape is the population-mean oriented
path, which is P808's own published §1 finding; the volatility profile is
the measured per-bar dispersion with total variance held fixed; the
increment pool is the tape's own returns. No parameter was searched. The
rule for the terminal configuration was specified in advance — take every
input the simulator needs from the tape rather than assuming it — and the
ladder is reported in full, including that the volatility and
distributional corrections make things worse once their bias is removed.

### Is the ramp a measurement or a fit?

A seventy-seven element vector read off the same 4,000 sessions it then
explains is the shape of an overfit, so it was tested out of sample. The
sample is split in half by date; each half's drift level and shape are
measured on that half alone and used to simulate the other half, which
contributes nothing to either number. (These are raw, not bias-corrected
— each half carries its own zero point.)

| trained on | applied to | flat drift | measured ramp | front-loaded, two segments |
|---|---|---|---|---|
| early | late (obs +0.2335) | +0.1811 (77.5%) | **+0.2733 (117.0%)** | +0.2641 (113.1%) |
| late | early (obs +0.2372) | +0.0632 (26.6%) | **+0.1453 (61.3%)** | +0.1228 (51.8%) |

The ramp roughly doubles the explained share out of sample in both
directions. And a **one-parameter** version — all the front-loading, none
of the detail: the measured first-hour share, flat before and after —
recovers **90% and 73%** of the full vector's gain (0.0830 of 0.0922
early-to-late, 0.0596 of 0.0821 late-to-early). The correction has an
effective dimensionality of about one, so there is nothing for
seventy-seven elements to overfit.

### Mechanisms searched and not needed

The brief asks for a targeted search among mechanisms capable of
explaining the measured residual magnitude. Each was tested against it.

**State-dependent persistence.** Drift by opening-range-width quintile:
+1.72, +6.93, +2.59, +5.72, +9.52 bps (t = 0.80, 2.60, 0.81, 1.44, 1.50).
No monotone relation survives, and the narrow side's stop in volatility
units is nearly constant across quintiles (0.711 to 0.779), so state
dependence has almost no lever on the wide-narrow split. Feeding each
quintile its own measured drift gives +0.1720 corrected — **worse than one
number with the right shape**.

**Path-shape, recovery asymmetry and barrier interaction.** These share
one test: replay whole real sessions bar by bar, with the highs and lows
the tape recorded, against other sessions' geometry. That construction
carries real recovery structure, real intraday volatility shape, real
autocorrelation and real intrabar range all at once.

It was built, and its first version was wrong: a side trading *against*
the session's signal needs the path negated and its favourable and
adverse extremes swapped, and the first version did neither. The error
showed up in the gate — replay each session against its **own** path,
un-recentred, and the answer must be the tape's. It was not. After the
fix it is, to 4×10⁻¹⁷:

| | replay | tape |
|---|---|---|
| wide | +0.077996 | +0.077996 |
| narrow | −0.157350 | −0.157350 |

**And the counterfactual it was built for still cannot be read.** Pairing
each session's geometry with another session's path gives a gap of
−0.3047 with the measured drift and −0.3823 without it, against a tape
value of +0.2353. That is not a path-shape effect. A session's
volatility is estimated from its own path, so its stop measured in
volatility units is definitionally consistent with the path that
produced it — a quiet session gets a small σ, a large stop-to-σ, and
duly does not reach its stop. Random pairing destroys that
self-consistency, and the 0.54 R it costs cannot be separated from a
genuine coupling between geometry and path.

So the construction is validated and its counterfactual is withheld. It
also flags a limitation of this whole programme that P808 did not state:
every simulator here, P808's included, takes each session's volatility
from the same path whose barrier outcomes it is predicting. The
zero-point test shows that does not bias the driftless answer — scale
cancels — but nothing here establishes that it leaves the drifted answer
alone.

**Fat tails and volatility shape.** Both measured and both fed in. Both
raise the simulator's zero-point bias more than they raise its
explanation, and both are therefore rejected as explanations rather than
adopted.

**Survival-conditioned and conditional momentum.** P808 already measured
the remaining drift given survival and found it flat to sixty minutes
(+6.12 to +6.68 bps) and gone by two hours. The drift ramp is that same
finding fed back into the simulator, which is why it works.

---

## 6. Counterfactual World Analysis

Each world removes one ingredient and keeps the rest. All figures are raw
gaps; the theorem-mandated value for any driftless world is exactly zero,
so the driftless rows double as the bias readings of §4.

| world | drift | clock | gap | reproduced |
|---|---|---|---|---|
| barrier only | off | off | **+0.0213** | theorem says 0 — so this is bias too |
| clock only | off | on | +0.0183 | 8% — this is bias, not signal |
| drift + clock, flat (P808) | flat | on | +0.1285 | 52% raw, 44.5% corrected |
| drift, no clock, flat | flat | off | **+0.2548** | 108% raw |
| drift + clock, measured shape | ramp | on | **+0.2064** | 88% raw, **79.9% corrected** |
| full observed process, 5-minute tape | — | — | +0.2353 | 100% by definition |
| full observed process, resolution-corrected | — | — | **+0.1960** | — |

Read down the drift rows and the misspecification is visible on its own
terms. A flat drift needs an **unbounded** horizon to deliver the whole
gap (+0.2548); the 77-bar clock cuts it back to +0.1285, a cost of
0.1263 R. The measured ramp reaches +0.2064 **inside** the clock, because
55% of the drift has landed by the first hour and the clock never gets
the chance to truncate it. P808's flat assumption was not just imprecise:
it put the drift in the one place where the session's own deadline could
take it away.

The two remaining worlds the brief names — recovery only, and drift plus
recovery — require replaying real paths, and are handled in §5 under the
path-replay construction. Neither yields a usable number.

The ladder is the whole of P809: pure geometry gives zero, the clock adds
nothing real, flat drift gives half, and the drift's measured shape gives
essentially all of it against a resolution-corrected target.

---

## 7. Falsification Appendix

Attacks on the residual, in the order the brief requires.

**Numerical error.** Monte Carlo sd 0.00425 over four seeds; the residual
is 26 sd. Every identity in §1 reconciles to 0.0 exactly. **Not
numerical.**

**Sampling artifact.** Observed gap se 0.0627; residual +0.1141, t = 1.82,
**p = 0.069**. Not significant. **This attack lands.**

**Resolution artifact.** Measured: −0.0275 at one minute, −0.0394
extrapolated, and the ladder converges to zero ambiguity at one second.
**This attack lands, worth about a third.**

**Simulator artifact.** The intrabar convention swings the simulated gap
by 0.258 R and the tape's by 0.547 R; the zero-point bias runs to 0.095 R
in the richer configurations. **This attack lands, and the drift-shape
correction inside it accounts for the largest single piece.**

**Data artifact.** The one-minute tape reproduces the five-minute entry
and close prices exactly on every session checked; the wide side is
identical at every resolution under both conventions. **This attack does
not land — the tape is sound.**

The same battery run on both residuals, before and after the drift-shape
correction:

| attack | P808's flat drift | with the measured ramp |
|---|---|---|
| paired mean | +0.1141 | **+0.0268** |
| standard error | 0.0627 | 0.0627 |
| t | 1.82 | **0.43** |
| p | **0.069** | **0.669** |
| 95% interval | [−0.0094, +0.2367] | [−0.0966, +0.1492] |
| years positive | 12 of 19 | **10 of 19** |
| leave-one-year-out | [+0.0764, +0.1434] | [−0.0142, +0.0552] |
| 1% trimmed mean | +0.1187 (t 2.03) | +0.0313 (t 0.54) |
| first half | +0.1588 (t 1.68) | +0.0683 (t 0.72) |
| second half | +0.0782 (t 0.94) | −0.0065 (t −0.08) |
| vs the simulator's own zero-point bias | +0.1141 against +0.0183 | +0.0268 against +0.0183 |

**Neither residual survives, and the corrected one is not even a
candidate.** Its leave-one-year-out range straddles zero, its halves have
opposite signs, and it is smaller than the simulator's own bias on a
quantity theory says must be exactly zero. The uncorrected residual only
becomes significant when the largest 1% of session differences are
trimmed away (t = 2.03), which is the wrong direction for an argument
that something real is being measured.

---

## 8. Rejected Explanations Appendix

**A — Measurement error.** Rejected. The one-minute tape reproduces every
checked five-minute entry and close exactly; the wide side's expectancy
is invariant at 5 min, 1 min and 1 s under both conventions.

**B — Simulation error.** **Accepted, dominant.** Flat drift where the
tape shows a ramp is worth +0.0834 R raw, the largest single component.
The intrabar convention is worth a further 0.258 R of ambiguity, and the
richer configurations carry a zero-point bias up to 0.095 R.

**C — Data-resolution error.** **Accepted, secondary.** Worth −0.0275 R
measured and −0.0394 R extrapolated on the observed side, about a third
of the residual, entirely on the narrow side, converging to zero
ambiguity at one second.

**D — Barrier-estimation error.** Rejected as a *deficiency*. The
Brownian bridge is the most accurate monitor tested (0.0046 against
0.0178 for sixty sub-steps and 0.1356 for bar closes). But barrier
*convention* — which is a different thing — is the largest single source
of ambiguity in the whole problem, and belongs under B.

**E — Statistical illusion.** **Accepted as the frame.** The residual was
1.8 standard errors from zero before any correction and 0.4 after. "52.2%
explained" has a 95% interval of about [34%, 109%].

**F — A second genuine market mechanism.** **Rejected.** Not required and
not detectable. Every specific candidate tested — state-dependent
persistence, recovery asymmetry, path-shape asymmetry, barrier
interaction, conditional momentum, fat tails, volatility shape — either
made the reconstruction worse, failed the zero-point theorem, or was
already inside the drift ramp.

**And one rejection of my own earlier work.** P808 reported "52.2%
reproduced, the remaining half unexplained and concentrated on the narrow
side." The concentration was right. The framing was not: the missing half
was mostly P808's own flat-drift assumption, and the part of it that was
not was never distinguishable from sampling noise.

---

## 9. The Final Question

> The observed expectancy gap is real. Momentum explains approximately
> 52.2%. What explains the remaining 47.8%?

**Most of it was never there to explain.**

Of P808's +0.1124 R residual:

| component | value | share |
|---|---|---|
| flat drift where the tape shows a ramp | **+0.0834** | **74%** |
| five-minute barrier ambiguity on the narrow side | **+0.0394** | **35%** |
| what is left | −0.0104 | −9% |
| *(the two corrections together slightly over-close)* | | |
| *and the whole residual, as a statistic* | +0.1141 ± 0.0627, p = 0.069 | |

The observed gap **is** real: +0.2353, t = 3.75, 16 of 19 years positive,
leave-one-year-out [+0.2003, +0.2675]. That is not in question and P809
does not touch it.

What is not real is the *residual*. It was the distance between a
measurement taken under a five-minute convention worth 0.5 R of ambiguity
and a simulation that spread a front-loaded drift evenly across the day,
and its confidence interval always contained zero.

**The answer is artifact, not mechanism** — specifically B (a simulator
misspecification), then C (data resolution), resolved into E (a residual
that was never significant). Momentum, measured with its real shape, is
still the whole story.

---

Measured on the same sessions as P804 through P808, QQQ 2008–2026, 4,000
sessions carrying a full path with both sides placeable, plus the
vendor's one-minute tape for the same span (2,070,666 bars) and its
one-second tape for the 91 sessions from 2026-04-27 where it exists
(2,426,917 bars). Every simulator configuration is calibrated against the
optional-stopping theorem on this exact problem set before its answer is
read, and configurations that fail are reported as rejected rather than
used. Scripts in `apps/core/scripts/research/p809/`; full statistics in
the JSON files beside this one.
