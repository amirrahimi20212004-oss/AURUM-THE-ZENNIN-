# P808 — Path Persistence Report

**Question.** Why does the opening move survive long enough to reach the
close?

**Answer.** Because it keeps going. The opening move is not a shock that
decays — it is a drift that persists for the whole session at **+5.3 bps**
in the direction the opening range closed, rising monotonically from
+0.25 bps at 09:40 to +5.90 bps at 14:35, with twelve of seventeen
horizons surviving Bonferroni correction across the family.

Fed into P807's validated barrier walk as the *only* non-geometric input,
that one number reproduces **52.2%** of the wide-versus-narrow expectancy
gap. The other half is not explained here.

The brief's premise needs correcting before the question can be answered:
endpoint drift is *not* approximately zero. P807 measured it on the
wrong axis and this report shows the measurement that supersedes it.

Explanation only. No entry, exit or parameter is changed, no filter is
added, nothing is optimised, and no deployment advice is given.

Published report: [Still Open](https://claude.ai/artifact/GhfA9EM1zsPYaSP7y51wtn)

---

## 0. A correction to P807

P807 tested H4 — that the wide side carries directional drift — and
rejected it: **+1.00 bps, t = 0.59**. That measurement was taken along the
**wide-stop axis**: it asked whether price drifts in the direction of
whichever side happens to have the further stop.

That is the wrong axis for this question. The strategy's signal is the
first bar's close against its own open, and the wide-stop side agrees with
it on 84.61% of sessions — not 100%. The 15% where they disagree are
exactly the sessions where the two axes carry opposite signs, and they
are enough to halve the estimate.

Measured on the **signal axis**, on the same 3,800 warmed-up sessions
P807 used:

| axis | sample | bps to the close | t |
|---|---|---|---|
| wide-stop direction (P807's H4) | 3,800 | +1.00 | 0.59 |
| signal direction | 3,800 | **+3.68** | **2.19** |
| signal direction | 4,000 | **+5.30** | **2.99** |

P807's number is correct for what it measured. Its stated conclusion —
that there is no drift — was broader than its measurement supported.
**There is drift, and this report is built on it.**

The sample also moves. P807 required a 252-session warm-up because it used
prior-session state; nothing in P808 does, so the full record is the right
sample here. It is reported both ways because the warm-up drops 2008–2009,
the most volatile stretch in the record, and the effect is weaker without
them. A reader is entitled to know that the answer moves with the window:

| sessions | window | bps | t |
|---|---|---|---|
| 4,582 | all placeable | +6.11 | 3.75 |
| 4,000 | full path, both sides placeable | +5.30 | 2.99 |
| 3,800 | P807's warmed-up subset | +3.68 | 2.19 |

All figures below use the 4,000-session sample. It is the weaker of the
two unrestricted choices.

---

## 1. Path Persistence Report

**Design.** Every path is oriented in the signal's direction — the
direction the opening range closed — so a positive number means price
went the way the opening move pointed. The mean is taken over **every
session**, not over surviving trades, so no selection is possible: the
profile is what a passive holder of the opening move's direction would
have earned at each clock time, whether or not any trade was still open.

Seventeen horizons, from the first five-minute bar to the close.
Benjamini–Hochberg and Bonferroni both applied across the family.

| time | bps | 95% CI | t | Bonferroni | survives |
|---|---|---|---|---|---|
| 09:40 | +0.25 | [−0.41, +0.88] | 0.76 | 1.000 | |
| 09:45 | +0.53 | [−0.33, +1.41] | 1.15 | 1.000 | |
| 09:50 | +0.70 | [−0.33, +1.69] | 1.31 | 1.000 | |
| 10:05 | +1.88 | [+0.47, +3.27] | 2.58 | 0.168 | |
| 10:20 | +2.06 | [+0.43, +3.70] | 2.46 | 0.238 | |
| 10:35 | +2.93 | [+1.12, +4.68] | 3.25 | 0.020 | ✓ |
| 11:05 | +3.45 | [+1.44, +5.54] | 3.31 | 0.016 | ✓ |
| 11:35 | +3.66 | [+1.40, +5.91] | 3.28 | 0.018 | ✓ |
| 12:05 | +3.61 | [+1.32, +6.05] | 2.99 | 0.048 | ✓ |
| 12:35 | +4.24 | [+1.73, +6.72] | 3.35 | 0.014 | ✓ |
| 13:05 | +5.02 | [+2.44, +7.63] | 3.80 | 0.002 | ✓ |
| 13:35 | +5.11 | [+2.45, +7.81] | 3.70 | 0.004 | ✓ |
| 14:05 | +5.40 | [+2.59, +8.32] | 3.74 | 0.003 | ✓ |
| 14:35 | +5.90 | [+2.95, +8.75] | 3.95 | 0.001 | ✓ |
| 15:05 | +5.64 | [+2.56, +8.59] | 3.61 | 0.005 | ✓ |
| 15:35 | +5.55 | [+2.20, +8.76] | 3.38 | 0.012 | ✓ |
| close | +5.30 | [+1.81, +8.78] | 2.99 | 0.047 | ✓ |

**The shape is the finding.** The effect is invisible for the first
fifteen minutes, becomes significant at 10:35, and grows monotonically
until 14:35. It does not mean-revert. A shock that decays would produce a
hump; this produces a ramp that flattens.

This immediately rules out the two shapes most often assumed of an opening
move: it is not an impulse that fades, and it is not a burst that
completes inside the first half hour.

### It is momentum, not market exposure

An upward-drifting market would make long-signal sessions profitable and
short-signal sessions unprofitable, with no symmetry. Measured:

| | n | bps to the close |
|---|---|---|
| market baseline (all sessions, long) | 4,000 | **+2.19** (t = 1.24) |
| long-signal sessions, raw | 1,973 | +7.59 |
| short-signal sessions, negated | 2,027 | +3.07 |

Subtract the baseline from the long side and add it to the short side:

```
long side:   +7.59 − 2.19 = +5.40 bps
short side:  +3.07 + 2.19 = +5.25 bps
```

**The two sides sit symmetrically around the market's own drift, within
0.14 bps of each other.** That symmetry is what makes this momentum
rather than beta. The market baseline is itself not significant on this
sample (t = 1.24); the momentum around it is.

---

## 2. Falsification Appendix

The brief asks for an active attempt to falsify "the opening move
persists." Five tests, each designed to kill it.

**Test 1 — Is it bid-ask bounce at the entry print?**
If the effect were an artefact of the entry print sitting on one side of
the spread, it would vanish when the return is measured from a later bar.
Measured from the **09:45 close** instead of the entry: **+4.77 bps,
t = 2.77**. It survives. Not bounce.

**Test 2 — Is it a handful of outliers?**
Mean +5.30 bps, **median +5.32**, 5% trimmed mean **+5.01**. The mean and
the median agree to two hundredths of a basis point. Not outliers.

**Test 3 — Is it one era?**
**13 of 19 years positive.** Leave-one-year-out re-estimates the effect
nineteen times, dropping one calendar year each time: the range is
**[+3.79, +5.81] bps**. No single year carries it.

**Test 4 — Is it noise?**
Sign-flip permutation, 20,000 draws — the null that the sign of each
session's oriented return is arbitrary. **p = 0.00140.**

**Test 5 — Is it the sample?**
Disclosed in §0. Across the three defensible windows the effect ranges
+3.68 to +6.11 bps and stays significant in all three. The weakest is
P807's warmed-up subset, which is also the one whose warm-up has no
methodological purpose here.

**What would have falsified it.** A flat or humped profile; a one-sided
long-only effect; a median far below the mean; a single year carrying it;
a permutation p above 0.05; or a sign change across the sample windows.
None of these occurred. **The opening move persists.**

**What this does not establish.** That the persistence is exploitable
after costs, that it will continue, or that it is the whole mechanism. §9
shows it is about half of it.

---

## 3. Survival Dynamics Analysis

The two sides of the same session — wide stop and narrow stop — start
together and part company almost immediately.

| horizon | wide still open | narrow still open | ratio | gap |
|---|---|---|---|---|
| 5 min | 0.7840 | 0.2765 | 2.84× | 0.508 |
| 10 min | 0.6587 | 0.2030 | 3.25× | 0.456 |
| 15 min | 0.5820 | 0.1655 | 3.52× | 0.417 |
| 30 min | 0.4647 | 0.1087 | 4.28× | 0.356 |
| 60 min | 0.3735 | 0.0695 | 5.37× | 0.304 |
| 90 min | 0.3330 | 0.0535 | 6.22× | 0.280 |
| 120 min | 0.3073 | 0.0440 | 6.98× | 0.263 |
| *reaches the close* | *0.2067* | *0.0175* | *11.81×* | *0.189* |

The last row is a different quantity — nothing is "still open" after the
close, so it reports the share of trades that exit *at* the close rather
than at a barrier. It is included because that bucket is where §8 finds
the entire wide-versus-narrow difference.

**The divergence is front-loaded.** The gap after a **single five-minute
bar** is 0.508, larger than the 0.189 gap in reaching the close: the two
sides separate immediately and then partially reconverge as the wide
side's own trades resolve. The narrow side loses 72% of its trades in the
first bar; the wide side loses 22%.

The *ratio* widens all day while the *gap* narrows all day. Both are
true and they describe different things: the wide side's relative
advantage compounds, but in absolute terms the narrow side has almost
nothing left to lose after the first half hour.

**Hazard by interval** — the share of still-open trades resolving in each
window:

| window | wide | narrow |
|---|---|---|
| 0 → 5 min | 0.216 | 0.724 |
| 5 → 10 min | 0.160 | 0.266 |
| 10 → 15 min | 0.117 | 0.185 |
| 15 → 30 min | 0.202 | 0.343 |
| 30 → 60 min | 0.196 | 0.361 |
| 60 → 90 min | 0.108 | 0.230 |
| 90 → 120 min | 0.077 | 0.178 |

The wide side's hazard falls steadily after the first bar. The narrow
side's hazard falls, then *rises* across the 15–60 minute window before
falling again — but on a base that has already shrunk to a tenth.

---

## 4. Excursion Intelligence Report

Measured **inside each trade's own life**, in units of that trade's own R
— not over the whole session. (P805 originally conflated these two; the
distinction is preserved here.)

| | wide mean | wide median | narrow mean | narrow median |
|---|---|---|---|---|
| MFE (R) | 2.0449 | 1.0862 | 3.9886 | 2.0000 |
| MAE (R) | −1.2480 | −1.1909 | −3.8828 | −2.1667 |
| bars to MFE | 13.78 | 2 | 3.12 | 1 |
| bars to MAE | 9.13 | 3 | 2.57 | 1 |
| bars held | 24.04 | 6 | 4.65 | 1 |

**The narrow side's excursions are larger in both directions, and this is
arithmetic, not behaviour.** Its R is the smaller number, so the same
price move in dollars is a larger move in R. A narrow-side trade sees
+3.99 R of favourable excursion and −3.88 R of adverse excursion; the
wide side sees +2.04 and −1.25. Dividing by a smaller denominator
inflates both tails.

**What is not arithmetic is the timing.** The narrow side reaches its best
point after a median of **one bar** and its worst after **one bar**, and
is out after **one bar**. The wide side reaches its best after a median of
two bars but a mean of **13.8** — the distribution has a long right tail
(p90 = 58 bars) that the narrow side simply does not have (p90 = 4 bars).

**The wide side is the only one of the two that is still in the market
when the persistence of §1 arrives.** The drift is worth +0.25 bps by
09:40 and +5.90 bps by 14:35. A trade with a median life of one bar
collects the first number. A trade with a median life of six bars and a
p90 of the whole session collects somewhere along the ramp.

**One measurement note.** Mean MAE is −1.25 R against a stop at −1.00 R,
and the median is −1.19 R. Excursion here is measured on bar extremes, so
the bar that triggers a stop overshoots it — the *realised* loss is capped
at the stop, the *excursion* is not. The asymmetry to read is that the
realised downside is bounded by the stop while the realised upside is
bounded only by the target ten R away, which is the entire asymmetry the
geometry is built to create.

---

## 5. Conditional Martingale Assessment

The sharpest test in this report. Ask: **given the wide side is still open
at time t, what is the expected return from t to the close?**

Survival to t is known at t, so this is a legitimate conditional
expectation — no look-ahead. A martingale would make it zero at every
horizon. If it is positive, the drift is still *available* to the trade
that has survived.

| survived to | n | bps remaining | 95% CI | t |
|---|---|---|---|---|
| 5 min | 3,136 | **+6.12** | [+2.19, +9.90] | 3.13 |
| 10 min | 2,635 | **+6.10** | [+1.93, +10.28] | 2.88 |
| 15 min | 2,328 | **+6.72** | [+2.38, +10.96] | 3.06 |
| 30 min | 1,859 | **+6.54** | [+1.82, +11.12] | 2.75 |
| 60 min | 1,494 | **+6.68** | [+1.88, +11.47] | 2.74 |
| 90 min | 1,332 | +4.07 | [−0.49, +8.73] | 1.70 |
| 120 min | 1,229 | +2.09 | [−2.63, +6.45] | 0.89 |

**Two findings.**

*First:* out to sixty minutes the remaining drift is **undiminished** —
+6.7 bps at sixty minutes against +6.1 bps at five. Time spent in the
trade does not consume the edge. A trade that has survived an hour faces
the same expected remainder as one that has survived a single bar. This
is the property that makes surviving *worth* something: survival is not
buying a smaller and smaller remainder.

*Second:* **the drift is exhausted by two hours.** At ninety minutes the
interval crosses zero (t = 1.70) and at 120 minutes it is gone
(+2.09 bps, t = 0.89). Everything the opening move has to give is given
in the first two hours. The 30.7% of wide trades still open at 11:35 hold
a position with no measurable remaining expectancy.

The unconditional profile in §1 keeps rising to 14:35, while the
conditional remainder dies at 11:35. Both are true: the *level* keeps
climbing because the drift already delivered is not given back, while the
*increment* available from here on has stopped arriving.

---

## 6. Path Family Taxonomy

Seeded k-means, k = 4, on five standardised shape metrics: efficiency,
reversals, persistence, directional consistency, and log distance
travelled. **No trade outcome and no expectancy enters the clustering** —
the families are built from path shape alone and the outcomes are read off
afterwards.

| family | n | share | efficiency | reversals | persistence | wide R | narrow R | gap | close bps |
|---|---|---|---|---|---|---|---|---|---|
| family_1 | 1,277 | 31.9% | 0.075 | 33.6 | +0.062 | −0.4265 | −0.1681 | −0.2584 | −0.77 |
| family_2 | 565 | 14.1% | 0.236 | 35.3 | −0.024 | −0.2882 | +0.6927 | −0.9809 | −128.71 |
| family_3 | 702 | 17.6% | 0.223 | 36.3 | −0.010 | +2.1077 | −0.3893 | **+2.4969** | +132.08 |
| family_4 | 1,456 | 36.4% | 0.082 | 40.3 | −0.118 | −0.3160 | −0.3660 | +0.0500 | +1.49 |

**Honest reading.** Families 1 and 4 are 68% of sessions and are quiet:
low efficiency, small travel, and neither side earns anything. Families 2
and 3 are the large-travel sessions, split by whether the travel went
*with* the signal (family_3, +132 bps to the close, wide side +2.11 R) or
*against* it (family_2, −129 bps, wide side −0.29 R while the narrow side
makes +0.69 R by being stopped out fast on the wrong side of a large
move).

**This taxonomy locates the effect without explaining it.** The split is
close to tautological: a large move in the signal's direction is what a
profitable session *is*. Distance travelled entered the clustering, and
distance travelled is most of what separates the families. Reporting it
as a mechanism would be circular, so it is reported as a map.

The one non-circular item in the table is the **reversal count**, which is
nearly flat across all four families (33.6 to 40.3 out of 77 bars). Path
roughness does not distinguish a profitable session from an unprofitable
one. What distinguishes them is where the path ended up, which is the
thing being explained.

---

## 7. Reachability Decomposition

Does the wide side survive because it is rarely threatened, or because it
repeatedly recovers?

| | wide | narrow |
|---|---|---|
| share of bars within half an R of the stop | **0.5075** | 0.8223 |
| share of trades ever threatened | **0.8728** | 0.9540 |
| mean recoveries from the threat zone | **0.3200** | 0.1077 |
| median worst adverse excursion | **−1.1909 R** | −2.1667 R |

**Neither side is rarely threatened.** 87% of wide trades and 95% of
narrow trades come within half an R of their stop at some point. The wide
side's stop is not far enough away to keep price away from it.

The difference is in the other two columns. The wide side spends **half**
its life in the threat zone against the narrow side's **82%**, and it
climbs back out **three times as often** (0.32 recoveries per trade
against 0.11).

**The mechanism is recovery, not avoidance.** A wide-stop trade is
threatened, retreats from the threat, and is threatened again — and that
repeated recovery is what keeps it alive into the window where the §5
drift is still paying. The narrow side is threatened once and resolved.

This is the path-level statement of §3's survival curve: the wide side
does not survive by staying away from danger, it survives by surviving
danger.

---

## 8. Exact Path Decomposition

Every trade ends in exactly one of three ways. The contributions sum to
the total by construction, and the identity is checked:

**Wide side** (mean +0.0780 R):

| exit | contribution |
|---|---|
| stop | **−0.7700** |
| target | +0.2325 |
| close | **+0.6155** |
| total | **+0.0780** (identity check: −0.0) |

**Narrow side** (mean −0.1573 R):

| exit | contribution |
|---|---|
| stop | −0.9145 |
| target | +0.6800 |
| close | +0.0771 |
| total | **−0.1573** (identity check: 0.0) |

**The clock bucket is the entire difference.** The wide side earns
+0.6155 R at the close against the narrow side's +0.0771 R — a gap of
+0.538 R. The narrow side actually does *better* on both barrier exits: it
loses 0.9145 to stops against the wide side's 0.7700, but it wins 0.6800
at the target against the wide side's 0.2325, a net barrier advantage of
+0.303 R.

The wide side loses the barrier contest and wins the session on the clock.
This confirms P807's §10 finding on the larger, unrestricted sample, and
§1 through §7 now say why: the clock bucket is where the persistent drift
gets collected, and the wide side is the only side still holding when it
arrives.

---

## 9. Does the measured drift reproduce the gap?

The structural test. Take P807's barrier walk — validated against the
10/11 theorem before any result is computed from it — and give it **one**
non-geometric input: the measured drift of +5.296 bps. Nothing else is
fitted. Each session contributes its own stop distance, target distance
and realised volatility; 300 simulated paths per session per side.

The simulator is re-validated with the drift switched off: worst absolute
error in P(stop) against the 10/11 theorem is **0.0025** across five
stop-to-volatility ratios spanning a factor of sixteen.

| | simulated | measured |
|---|---|---|
| wide | +0.0643 R | +0.0780 R |
| narrow | −0.0586 R | −0.1573 R |
| **gap** | **+0.1229 R** | **+0.2353 R** |

**52.2% of the gap is reproduced by drift alone.**

Read this carefully in both directions.

*In favour:* a single measured number, fed into a simulator that was built
and validated for a different report, reproduces more than half of an
effect that pure geometry says should be exactly zero. The wide side's
simulated expectancy (+0.064) lands within 0.014 R of its measured value.
That is a real structural result — the drift is not a curiosity beside the
effect, it is most of one side of it.

*Against:* the missing half is not spread evenly. The wide side is nearly
exact; **the narrow side is off by 0.099 R**, simulated −0.059 against
measured −0.157. The simulator understates how badly the narrow side does.
And the narrow side is precisely where a five-minute barrier simulator is
weakest: its stop is close enough that intrabar path detail matters most,
and the Brownian-bridge correction that restores continuous monitoring is
an approximation at that scale.

So the honest statement is: **drift explains the wide side. It does not
explain the narrow side, and the unexplained residual sits where the
measurement tool is least trustworthy.** This report does not resolve
whether the remaining half is a second mechanism or a simulator artefact.
It names the question.

---

## 10. Rejected Hypotheses Appendix

Each was tested and each failed.

**H1 — The opening move is a shock that decays.** Rejected. The profile is
a monotone ramp from 09:40 to 14:35 (§1). A decaying shock produces a
hump. No horizon shows mean reversion.

**H2 — It is market exposure.** Rejected. Long-signal and short-signal
sessions sit symmetrically around the market baseline at +5.40 and
+5.25 bps (§1). Beta would produce a one-sided effect.

**H3 — It is bid-ask bounce at the entry print.** Rejected. Measuring from
the 09:45 close instead of the entry gives +4.77 bps, t = 2.77 (§2).

**H4 — It is a few large sessions.** Rejected. Median +5.32 against mean
+5.30; 5% trimmed mean +5.01 (§2).

**H5 — It is one era.** Rejected. 13 of 19 years positive;
leave-one-year-out range [+3.79, +5.81] bps (§2).

**H6 — The wide side survives because it is rarely threatened.**
Rejected. 87.3% of wide trades are threatened at some point (§7). It
survives by recovering, not by avoiding.

**H7 — Surviving longer buys a smaller remaining edge.** Rejected out to
sixty minutes. The conditional remainder is +6.12 bps at five minutes and
+6.68 bps at sixty (§5) — flat, not decaying. *Accepted* beyond ninety
minutes, where the remainder falls to +2.09 bps with t = 0.89.

**H8 — Path shape explains which sessions pay.** Rejected as
non-explanatory. Reversal counts are flat across all four path families
(33.6 to 40.3); what separates the paying families is distance travelled
in the signal's direction, which entered the clustering and is close to a
restatement of the outcome (§6).

**H9 — Drift explains the whole wide-versus-narrow gap.** Rejected.
52.2% (§9). The residual is concentrated on the narrow side.

**H10 — P807's H4 rejection was correct.** Rejected, by re-measurement on
the signal axis (§0). This is a correction to my own earlier work in this
programme.

---

## 11. The final question

> If endpoint drift is approximately zero, what property of the intraday
> path causes the opening-move side to survive long enough to generate
> positive expectancy?

**The premise is wrong and must be corrected first.** Endpoint drift is
not approximately zero. It is +5.30 bps in the signal's direction
(t = 2.99), significant at twelve of seventeen horizons after Bonferroni,
symmetric around the market baseline, robust to the entry print, to
outliers, to era, to a 20,000-draw sign-flip permutation, and present in
all three defensible sample windows. P807 measured it along the
wide-stop axis and stated its null too broadly.

**With the premise corrected, the answer is in three parts.**

*What the path does:* the opening move persists all session, as a ramp
rather than a pulse, at ±5.4 bps of momentum around the market's own
drift. It is not spent in the first half hour.

*Why survival is worth anything:* because the remaining drift is
undiminished for the first hour of a trade's life (+6.1 bps at five
minutes, +6.7 bps at sixty). Survival does not buy a decayed remainder —
it buys the same remainder, still to come. That is what makes the clock
bucket worth 0.6155 R to the wide side and 0.0771 R to the narrow side.

*How the wide side survives:* not by avoiding threat — 87% of its trades
are threatened — but by recovering from it three times as often as the
narrow side, and by spending half rather than four fifths of its life
inside the threat zone.

**And the honest limit.** Fed through the validated barrier walk, that
drift reproduces **52.2%** of the measured wide-versus-narrow gap. The
wide side it explains almost exactly. The narrow side it does not, and the
missing 0.099 R sits at the one scale where a five-minute barrier
simulator is least reliable. Half of this effect now has a mechanism. Half
does not.

---

Measured on the same five-minute candles as P804 through P807, QQQ
2008–2026, on the 4,000 sessions carrying a full path with both sides
placeable; P807's warmed-up 3,800-session subset is reported alongside
wherever the two differ. The drifted simulator is validated against the
10/11 theorem, with the drift switched off, before any result is computed
from it. Scripts in `apps/core/scripts/research/p808/`; full statistics in
`path-mechanism.json` beside this file.
