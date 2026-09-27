# P807 — Wider Stop Mechanism Report

**Question.** Why does selecting the wider-stop side generate expectancy?

**Answer.** It should not. A driftless price gives the same expectancy at
every stop width — exactly zero, with the session clock or without it,
because the ORB's three exits form a bounded stopping time and optional
stopping applies. That is a theorem, not an estimate.

The wide side nonetheless beats the narrow side by **+0.1975 R within the
same session** (sign-flip permutation p = 0.00125, 15 of 18 years
positive). So the effect is not geometry. It is a measured departure from
martingale behaviour, and this report locates where that departure sits —
entirely in the clock bucket — while rejecting the three most obvious
reasons for it.

Explanation only. No entry, exit or parameter is changed, no filter is
added, and nothing is optimised.

Published report: [Zero At Every Width](https://claude.ai/artifact/3ZszKQGAnQsanw8vmUJMNZ)

---

## 1. Selection is an identity, not a market fact

The opening range is `[L, H]` and the entry is the open of the second
bar. A long risks `entry − L`, a short risks `H − entry`, and the two sum
to `H − L` exactly. Define

```
loc = (entry − L) / (H − L)
```

Then the long's stop is `loc` of the range away, the short's is `1 − loc`,
and **the wider side is long precisely when `loc > 0.5`.**

Measured: the wide side is long on **1,949** of 3,800 sessions, and the
entry sits above the midpoint on **1,949**. The same sessions. Stop-side
selection is that one number and nothing else.

The published rule keys on something slightly different — the first bar's
close against its own open — and therefore agrees with "take the wider
stop" on **84.61%** of sessions. The two part company when price crosses
back over the range's midpoint between the first bar's close and the
second bar's open.

**Can anything predict where the entry lands?** Twelve prior-session
variables were tested against `loc`, with family-wise permutation control:
family p = 0.0040, largest |ρ| = 0.0563, one survivor
(`prior_day_return`, ρ = +0.0563). Essentially nothing. Where the entry
falls inside the opening range is close to unforecastable from the state
that precedes it.

## 2. The benchmark: stop width cannot matter to a martingale

The ORB exits at a stop one unit away, a target ten units away, or the
session close. Two of those are barriers and Brownian motion is
scale-free, so a driftless walk hits the stop first with probability
10/11 at any width. The third exit is a fixed duration, which is *not*
scale-free — so the natural guess is that the clock breaks the symmetry
and hands the wide stop an advantage.

**It does not.** All three exits together are a bounded stopping time, so
optional stopping gives `E[R] = 0` at every stop width, clock or no clock.
The clock changes the mix of exits and cannot change their mean.

Simulation confirms it. Across 28 points on a logarithmic grid of
stop-to-volatility, with barriers watched continuously:

| stop / σ | P(stop) | P(target) | P(close) | E[R] |
|---|---|---|---|---|
| 0.297 | 0.9110 | 0.0890 | 0.0000 | −0.0210 |
| 0.588 | 0.9105 | 0.0895 | 0.0000 | −0.0155 |
| 1.164 | 0.8941 | 0.0723 | 0.0336 | −0.0158 |
| 2.306 | 0.7915 | 0.0077 | 0.2008 | +0.0233 |
| 4.565 | 0.6025 | 0.0000 | 0.3975 | −0.0025 |

Across all 28 points: mean **+0.0065**, sd 0.0203. Flat at zero. The exit
mix swings enormously — P(close) runs from nil to 40% — and expectancy
does not move.

**Building this took two corrections, both of which flatter a small stop
if left in.** A walk stepped bar by bar overshoots a near stop and returns
P(stop) = 0.83 where the answer is 0.9091; between two sampled points the
path is a Brownian bridge whose probability of having touched a barrier
has a closed form, and drawing against it restores continuous monitoring.
And accepting a target because the bar *closed* beyond it, without first
asking whether the path dipped through the stop on the way, credits wins
that never happened — at a stop 0.15 of a bar's volatility away, a bar
closing at +2σ had a better-than-even chance of touching the stop first.
Corrected, the simulator reproduces 10/11 to within **0.0021** for
stop/σ ≥ 0.25. Below that one Gaussian increment per bar is not enough
resolution; 0% of wide trades and 14.3% of narrow trades sit below it, and
the analytic result holds regardless.

## 3. What the two sides actually do

3,800 sessions, both sides taken on each.

| | wide | narrow | driftless theory |
|---|---|---|---|
| expectancy | **+0.0530** | **−0.1445** | **0** |
| P(stop) | 0.7718 | 0.9134 | 0.9091 |
| P(target) | 0.0213 | 0.0689 | 0.0909 |
| P(close) | **0.2068** | **0.0176** | — |
| E[R \| close] | +2.9571 | +4.5056 | — |
| stop contribution | −0.7718 | −0.9134 | |
| target contribution | +0.2132 | +0.6895 | |
| **close contribution** | **+0.6117** | **+0.0794** | |
| **barriers only** | **−0.5587** | **−0.2239** | **0** |
| P(stop \| resolved) | 0.9731 | 0.9298 | 0.9091 |

Read the last two rows first.

**At the barrier game the wide side is the worse of the two.** Counting
only the stop and target buckets it earns −0.5587 against the narrow
side's −0.2239. Conditional on resolving at a barrier it hits its stop
97.31% of the time, against the narrow side's 92.98% and a fair 90.91%.
The narrow side also collects three times as many 10R targets.

**The wide side wins in the clock bucket, +0.6117 against +0.0794**, and
almost all of that is reachability rather than size: it survives to the
close on 20.68% of sessions against 1.76%, an 11.7× ratio, while its
conditional payoff when it gets there is *lower* (+2.96 against +4.51).

### The gap is robust and understated

| | |
|---|---|
| mean gap | **+0.1975 R**, CI [+0.071, +0.326] |
| median gap | 0.0000 — in most sessions both sides stop out and the difference is exactly nothing |
| within-session sign-flip permutation | **p = 0.00125**, 20,000 permutations |
| excluding every session with a target hit (3,457 left) | **+0.7891** |
| 5% trimmed mean | +0.3288 |
| leave-one-year-out range | +0.1707 to +0.2324 |
| years with a positive gap | **15 of 18** |

Removing the 10R events makes the gap four times larger. The target hits
work *against* the wider side, not for it.

## 4. Survival dynamics

| | median bars held | mean | reaches the close | median bars when stopped |
|---|---|---|---|---|
| wide | 6 | 24.08 | 20.68% | 3 |
| narrow | **1** | 4.62 | 1.76% | **1** |

**The narrow side's median trade is over in one five-minute bar.**

Mean R rises monotonically with holding time — −0.90 at one bar, +2.71 at
51–77 — but **this table is a survivorship identity, not a mechanism.**
Surviving N bars without touching a stop one R away means, arithmetically,
that the trade is not down one R. It is reported because the brief asks
for the lifecycle, and it must not be read as showing that time in the
market creates return.

## 5. Dose response

The gap as the two stops become more unequal:

| quintile | asymmetry | wide | narrow | gap | wide P(close) |
|---|---|---|---|---|---|
| Q1 | 0.000–0.231 | −0.0686 | +0.2157 | **−0.2844** | 0.108 |
| Q2 | 0.231–0.447 | +0.0300 | −0.1624 | +0.1924 | 0.142 |
| Q3 | 0.447–0.632 | +0.0251 | −0.0495 | +0.0746 | 0.201 |
| Q4 | 0.632–0.790 | +0.0462 | −0.2329 | +0.2791 | 0.246 |
| Q5 | 0.791–0.992 | +0.2322 | −0.4934 | **+0.7256** | 0.337 |

**Not monotone** — Q1 is negative and Q3 dips — so this is not the clean
dose-response a purely mechanical effect would give. What *is* monotone is
the wide side's clock-exit rate, 0.108 to 0.337, which is the mechanical
part behaving mechanically.

## 6. Three candidate causes, all rejected

**Directional drift.** If the session drifted in the opening move's
direction, going with it would pay. Measured: **+0.00010 of price**, CI
[−0.000232, +0.000422]. In wide-stop units, +0.0272 R, CI [−0.1266,
+0.1807]. Both span zero. There is no measurable drift.

**Microstructure noise-stopping the narrow side.** If a near stop were
being hit by noise a martingale would not produce, the narrow side would
be the one deviating from 10/11. It deviates **+0.0207**; the wide side
deviates **+0.0640**. The narrow side is the *closer* of the two to
martingale at the barrier game. This explanation predicts the opposite of
what is measured.

**Session state.** Seventeen variables tested against the within-session
gap with family-wise permutation control: family p = 0.0116, one survivor
— `opening_range_pct`, ρ = +0.0553. That is a geometry variable. All
sixteen market-state variables fail.

## 7. What the design settles, and what it cannot

**Settles a whole class of hypotheses at a stroke.** Both sides are taken
on the *same session*. Volatility, trend, regime, order flow, the
auction's shape — every session-level state is identical for both and
cannot explain a difference between them. A state variable can only
modify the size of the effect, and section 6 shows none does.

**Cannot settle the confound it is built on.** `loc` determines both which
side is wider *and* which direction that side faces. Wide-is-long happens
exactly when the entry sits high in the range, so "take the wider stop"
and "go with the opening move" are the same instruction in two
vocabularies. No within-session comparison can separate them, because
there is no session in which they differ.

## 8. Hypotheses

| | verdict |
|---|---|
| **H1 pure geometry** | **Rejected by theorem.** A driftless price earns zero at every stop width, clock or no clock; the simulated curve is flat at zero across a 15-fold range of stop/σ. |
| **H2 volatility proxy** | **Rejected by design.** Both sides share a session and so share its volatility. No volatility variable modifies the gap. |
| **H3 trend proxy** | **Rejected by design.** Same session, same trend. No trend variable survives. |
| **H4 directional order flow** | **Rejected as measured.** Drift in the opening move's direction is +0.0001 of price with an interval across zero. |
| **H5 regime proxy** | **Rejected by design.** Same session, same regime. No regime variable survives. |
| **H6 auction structure** | **Rejected as tested.** `loc` *is* the auction-structure variable and it *is* the selection, so it cannot also be an independent explanation. Prior state barely predicts it (largest ρ = 0.056). |
| **H7 latent state** | **Weak.** Stop asymmetry has lag-1 autocorrelation +0.0529 against a permutation null band of [−0.0325, +0.0303]. It persists, barely. Far too little to carry a 0.20 R effect. |
| **H8 merely correlated with the true mechanism** | **Supported, and it is the answer this study can defend.** Stop width is perfectly confounded with direction-relative-to-the-opening-move by construction. The proximate mechanism is identified; the ultimate cause is not. |

## 9. Rejected hypotheses appendix

- **That the clock hands the wide stop an advantage.** The intuition is
  natural and wrong: the clock changes the exit mix dramatically and the
  mean not at all. Optional stopping.
- **That the wide side is better at the barrier contest.** It is worse:
  −0.5587 against −0.2239, and 0.9731 against 0.9298 conditional on
  resolving.
- **That target hits drive the gap.** They shrink it. Removing every
  session containing one takes the gap from +0.1975 to +0.7891.
- **That longer holding produces the return.** A survivorship identity.
- **That any of sixteen market-state variables explains it.** None
  survives family-wise correction; the one survivor is geometry.
- **That prior state picks the wide side.** Twelve variables, largest
  ρ = 0.056.

## 10. The final question

> Why does selecting the wider-stop side generate expectancy?

**Proximately: because it reaches the session close 11.7 times more often,
and the clock bucket is where this strategy's return lives.** Not because
it wins the barrier contest — it loses that contest more heavily than the
narrow side does — and not because its clock exits are larger, since they
are smaller.

**Ultimately: unknown, and the space of explanations is now much smaller.**
Geometry is excluded by theorem. Every session-level state is excluded by
the paired design. Drift and microstructure noise-stopping are excluded by
direct measurement, the latter by predicting the wrong sign. What remains
is a departure from martingale behaviour that shows up in the *path* and
not in the *endpoint*: the session finishes where a driftless process would
leave it, yet the two sides' stopped outcomes do not net to zero.

**And the effect cannot be attributed to stop width alone in principle**,
because the rule that widens the stop is the same rule that picks the
direction. Separating them needs a design in which they can differ, and no
session in this sample provides one.

---

Measured on the same five-minute candles as P804 through P806, QQQ
2008–2026, on the 3,800 sessions that carry both sides with a full
trailing year behind them. The driftless simulator is validated against
10/11 before any result is computed from it. Scripts in
`apps/core/scripts/research/p807/`; full statistics in
`wider-stop-mechanism.json` beside this file.
