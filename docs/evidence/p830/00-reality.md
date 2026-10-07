# P830 — Edge Reality Audit

**Question.** Is the remaining +0.0135 R likely to be real?

**Answer: not at that size.** A smaller positive edge probably is. The pooled
estimate is **+0.00780 R ± 0.00492** and P(edge > 0) runs **87% to 98%** across
priors. But P(edge > 0.0135) is **0.3% to 14.9%**, and P(edge > 0.0200, the level
worth deploying) is at most **0.6%**.

**The binding uncertainty is not sampling. It is friction.** The edge dies at
**0.406 extra basis points** of spread, and the band of plausible spreads is
**1.2× the size of the edge itself**.

**Verdict: B** — a possible edge, insufficient data. Confidence: B 70%, C 18%,
A 10%, D 2%.

---

## The replication — a sample nothing was fitted to

P826 recorded explicitly that the 28-instrument CFD and futures panel "carries no
ETFs". Fifteen equity ETFs are cached from 2008 — eight years before the panel's
history begins. Nothing about the incumbent (the 30-minute range, the 1.5× stop,
the 1R target, the close exit, the no-FX and no-FOMC rules) was chosen with any
knowledge of them.

The rule was run on them frozen, with P828's two corrections in place.

| | |
|---|---|
| instruments | 15 |
| span | 2008–2026 |
| trades | 63,274 |
| sessions | 4,584 |
| **net** | **+0.00576 R** |
| **t** | **+1.06** |
| 95% CI | [−0.00491, +0.01643] |

The t is *identical* to the panel's +1.06 and the effect is **43%** of the size —
because the ETF sample has 1.7× the sessions, so a smaller effect yields the same
t.

### How independent is it, honestly

Calling this fully independent would overstate it. Four of the fifteen track
markets the panel already trades through another vehicle: SPY↔ES.F, QQQ↔NQ.F,
GLD↔GC.F, SLV↔SI.F. Those are a different *vehicle* on the same market.

| cut | net R | t | sessions |
|---|---:|---:|---:|
| all 15 ETFs | +0.00576 | +1.06 | 4,584 |
| **pre-2016 only** (era untouched) | **−0.00121** | **−0.14** | 1,997 |
| **no panel analogue** (11 instruments) | **+0.01221** | **+2.21** | 4,584 |
| no analogue AND pre-2016 (cleanest) | +0.00932 | +1.02 | 1,997 |
| has a panel analogue (4) | −0.00851 | −1.17 | 4,584 |
| 2016 onward (overlaps the panel era) | +0.01114 | +1.64 | 2,587 |

**The uncomfortable pattern:** the era no milestone has ever examined gives
−0.00121 R at t −0.14. The era examined thirty times gives +0.01114 R at t +1.64.
A regime difference and a rule shaped by the data it was found in leave the same
fingerprint, and **this audit cannot separate them.**

## Phase 1 — power, governed by the design effect

A trade-level standard error would say this question is nearly settled. It is not,
because sixteen instruments trade the same session and move together.

| | ETF panel |
|---|---:|
| trades | 63,274 |
| sessions | 4,584 (13.8 per session) |
| se, naive | 0.00292 |
| se, day-clustered | 0.00544 |
| inflation | **1.86×** |
| **design effect** | **3.47** |
| effective n | **18,224** of 63,274 |

| | |
|---|---:|
| power to detect +0.0135 R | **60.2%** |
| **minimum detectable effect at 80% power** | **+0.01763 R** |

The minimum detectable effect is **larger than the claim being audited**.

### Sessions required

| target effect | 80% | 90% | 95% | years at 252/yr |
|---|---:|---:|---:|---:|
| +0.0135 (the panel's) | 4,607 | 6,382 | 8,065 | **18** |
| +0.00576 (the replication's) | 25,309 | 35,058 | 44,303 | **100** |
| +0.00445 (re-costed) | 42,404 | 58,737 | 74,226 | **168** |

*Sessions, not trades — a session is the unit the standard error is computed on.*

## Phase 2 — temporal stability

| era | net R | 95% CI | t | sessions |
|---|---:|---|---:|---:|
| 2008–2011 | +0.00424 | [−0.02221, +0.03070] | +0.31 | 1,002 |
| 2012–2015 | −0.00669 | [−0.02937, +0.01598] | −0.58 | 995 |
| 2016–2019 | +0.00650 | [−0.01593, +0.02892] | +0.57 | 965 |
| 2020–2022 | +0.01506 | [−0.01119, +0.04132] | +1.12 | 724 |
| 2023–2026 | +0.01295 | [−0.00792, +0.03383] | +1.22 | 898 |

**4 of 5 positive. 0 of 5 reach t = 1.96.** Every interval straddles zero. The two
strongest eras are the two most recent.

## Phase 3 — instrument stability

**10 of 15 positive.** 4 reach t > +1.96; 1 reaches t < −1.96.

| | instrument | net R | t |
|---|---|---:|---:|
| best | SOXL | +0.04989 | +3.76 |
| worst | **SPY** | **−0.02825** | **−2.33** |

Leave-one-out spans **+0.00396** (drop GDX) to **+0.00862** (drop SPY) — a factor
of 2.2 from removing one instrument of fifteen.

**The awkward detail.** SPY and QQQ are the *only two* ETFs whose spread P820
actually measured on the one-second tape, and **both are negative** (−0.02825 and
−0.00388). The largest positive edges — SOXL, GDX, SMH — all belong to instruments
carrying an *assumed* 0.3312 bp.

## Phase 4 — the friction boundary, and the calibration it needed

That observation forced a spread measurement. Roll's estimator on five-minute
closes returned **2.30 to 23.65 bp** — at which every instrument dies and the
pooled edge falls to **−0.05487 R at t −10.06**.

That number cannot be used. Roll recovers the spread from the *negative serial
covariance* that quote bounce induces; over five minutes, real price movement
dominates the bounce and the estimate inflates. P820 measured six instruments on
the **one-second** tape, where the estimator is in its intended regime — and all
six have five-minute tape here, so the bias is measurable rather than guessed.

| instrument | 5-min Roll | 1-sec truth | factor |
|---|---:|---:|---:|
| SPY | 3.789 | 0.1787 | 21.2× |
| QQQ | 4.766 | 0.3312 | 14.4× |
| ES.F | 3.443 | 0.3210 | 10.7× |
| NQ.F | 4.639 | 0.2718 | 17.1× |
| GC.F | 3.240 | 0.4691 | 6.9× |
| SI.F | 6.334 | 1.1962 | 5.3× |

Geometric mean **11.3×**, range 5.3× to 21.2×. Calibrated spreads come out at
**0.204 to 2.100 bp**, and **9 of 15** instruments then sit above their own
breakeven.

### The pooled edge under each spread assumption

| spread source | net R | t |
|---|---:|---:|
| assumed 0.3312 bp (the incumbent) | +0.00576 | +1.06 |
| **calibrated per instrument** | **+0.00445** | **+0.82** |
| raw 5-minute Roll (biased high) | −0.05487 | −10.06 |
| **a flat 1.0 bp everywhere** | **−0.00394** | **−0.72** |
| a flat 2.0 bp everywhere | −0.01811 | −3.33 |

### Sensitivity

| extra bp charged | 0.00 | 0.25 | 0.50 | 1.00 | 2.00 | 4.00 |
|---|---:|---:|---:|---:|---:|---:|
| net R | +0.00576 | +0.00222 | **−0.00133** | −0.00842 | −0.02259 | −0.05094 |

**Exact breakeven: 0.406 extra basis points.** A quarter of a basis point halves
the edge. Half a basis point kills it.

> The friction uncertainty band is 0.00970 R — **1.2× the size of the pooled
> edge**. Whether the edge exists is, almost exactly, the question of whether the
> average effective spread is below three quarters of a basis point. Thirteen of
> fifteen ETFs and twenty-two of twenty-eight panel instruments have never had
> theirs measured.

## Phase 5 — the Bayesian estimate

| | net R | se |
|---|---:|---:|
| CFD/futures panel | +0.01125 | 0.00709 |
| ETF replication | +0.00576 | 0.00544 |
| **pooled** | **+0.00780** | 0.00432 |
| pooled, 30% correlation allowance | +0.00780 | **0.00492** (t +1.58) |

P(edge > threshold), by prior. The prior is an argument, not a hidden assumption —
a programme with thirty failed searches behind it should not carry one centred on
the edge it hopes for.

| threshold | sceptical | neutral | optimistic |
|---|---:|---:|---:|
| **zero — does it exist** | **87.0%** | **93.8%** | **97.8%** |
| the replication's own estimate, +0.00576 | 30.4% | 63.0% | 76.2% |
| **the claim under audit, +0.0135** | **0.3%** | **9.9%** | **14.9%** |
| survives a flat 1.0 bp spread | 5.1% | 31.2% | 42.9% |
| **worth deploying, +0.0200** | **0.0%** | **0.4%** | **0.6%** |

*Priors: sceptical N(0, 0.005), neutral N(0, 0.020), optimistic N(0.0135, 0.010).*

## Phase 6 — randomisation

| test | result |
|---|---|
| sign flip, 4,000 draws (zero-drift null) | 95th +0.00903, observed +0.00576, **p = 0.1432** |
| day bootstrap, 4,000 draws | CI [−0.00527, +0.01681], **P(>0) = 85.0%** |
| placebo, direction randomised per trade | −0.00962 R at t −3.27 |

The placebo is the measure of what the rule has to overcome: randomise the
direction and only the cost drag remains, at −0.00962 R.

## Phase 7 — if real, does it matter?

13.8 trades per session, 252 sessions a year, at the pooled +0.00780 R:

| risk per trade | annual return | on 50k | on 150k |
|---|---:|---:|---:|
| 0.25% | +6.78% | +3,389 | +10,168 |
| 0.50% | +13.56% | +6,779 | +20,336 |
| 1.00% | +27.11% | +13,557 | +40,672 |

Payout, on the replication:

| risk | payout | null | lift | ruin |
|---|---:|---:|---:|---:|
| 0.25% | 42.70% | 35.20% | **+7.50%** | 39.83% |
| 0.50% | 38.53% | 34.47% | +4.07% | 61.40% |
| 1.00% | 23.63% | 22.00% | +1.63% | 76.37% |

The CFD panel's payout lift at the same risk was **+23.00%**. On the replication
it is **+7.50%**, because the edge is 43% of the size. So even if real, the
capital-acquisition properties are roughly a third of what P828 measured.

## Phase 8 — if false, what explains it?

| # | failure mode | could explain | evidence |
|---:|---|---:|---|
| 1 | **Spread understatement** | **+0.00970 R** | dies at 0.406 extra bp; a flat 1.0 bp gives −0.00394 R; 13/15 ETFs and 22/28 panel instruments carry an assumed 0.3312 bp |
| 2 | **Era effect, or 30 milestones of exposure** | +0.01234 R | pre-2016 −0.00121 R at t −0.14; 2016+ +0.01114 R at t +1.64 |
| 3 | Instrument composition | +0.02072 R | the 4 duplicating panel markets give −0.00851 R; the 11 others +0.01221 R; dropping GDX takes the pooled edge to +0.00396 R |
| 4 | Rule selection in P815/P818 | unquantifiable | the 30m range, 1.5× stop and 1R target came from a 9,450-cell grid; no out-of-sample test undoes selection |
| 5 | Intrabar resolution | unquantifiable | 5-minute bars cannot order the stop and the target; P828's convention costs 0.00186 R; P809 bounded the residual but did not remove it |

Modes 1, 2 and 3 can each individually account for the whole of the pooled
+0.00780 R. That is the single most important sentence in this audit.

## Phase 9 — the verdict

**B — Evidence supports a possible edge but data is insufficient.**

| option | confidence |
|---|---:|
| A — evidence supports a real edge | 10% |
| **B — possible edge, insufficient data** | **70%** |
| C — evidence currently favours no edge | 18% |
| D — cannot determine | 2% |

**Why not A.** An edge of the audited size has a posterior probability between
0.3% and 14.9%. The independent replication returns 43% of it. The minimum
detectable effect at 80% power is *larger* than it. No era and no instrument cut
reaches t = 2 except by multiplicity.

**Why not C.** P(edge > 0) is 87–98% under every prior tried. The replication is
positive. 10 of 15 instruments and 4 of 5 eras are positive. The bootstrap puts
P(>0) at 85%. The evidence does not favour zero.

**Why not D.** A great deal *can* be determined: the sign is probably positive,
the magnitude is probably half the claim, the binding uncertainty is friction
rather than sampling, and the data needed to settle it statistically is quantified
at a century of sessions. "Cannot determine" would understate what was measured.

## The one experiment that would settle it

> **Measure the effective spread on the one-second tape for the instruments
> actually traded — not six of them.**

The audit reduces to a single unmeasured quantity. Settling the edge
*statistically* needs a century of sessions. Settling the *spread* needs a data
fetch and a rerun of P823's estimator.

If the average effective spread is above about **0.74 bp**, the edge is gone and
the programme has its answer. If it is below, the edge stands at roughly half the
audited size — and the question becomes whether half is worth deploying, which
P828 already answered: at +0.0078 R the payout lift is +7.50%, not +23%.

---

> The +0.0135 R is probably not real at that size. Something positive probably is,
> at about half of it. And the thing standing between "probably" and "certainly"
> is not more data about the market — it is one measurement of what it costs to
> trade.
