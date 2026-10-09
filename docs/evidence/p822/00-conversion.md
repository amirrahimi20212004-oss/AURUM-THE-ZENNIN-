# P822 — Probability Conversion Engine

**Question.** P821 delivered a calibrated forecast and returned NO TRADE on
every one of 60,608 sessions. P822 asks what stands between a calibrated
forecast and a funded-account payout, and whether anything closes it.

**Answer.** One number closes it, and it is not an information number.

```
  selection lift on instruments and periods never seen   +0.02132 R
  effective spread, crossed twice                        -0.01513 R
  what a stop order pays past its level                  -0.01013 R
                                                         ----------
  what is left                                           +0.00090 R   (t +0.09)
```

The information is real. It transfers to instruments the model never saw, in
periods it never saw, and it is worth **+0.02132 R per trade** there. The bill
it has to pay is **0.02526 R**. Conversion fails by the difference, and the
difference is friction.

---

## Q0 — the identity, and the null that was not a null

The decomposition is built as a telescoping chain of nested populations, so it
closes by construction, and the residual is computed and printed rather than
absorbed. Every level is mean R **per trade**.

| link | n | gross R | t | step | net R | net t |
|---|---:|---:|---:|---:|---:|---:|
| coin flip, pooled trades | 71,776 | −0.00709 | −2.41 | | −0.04008 | −13.62 |
| the side that broke | 48,608 | +0.01265 | +3.47 | +0.01974 | −0.01936 | −5.31 |
| model's top quartile | 11,452 | +0.04561 | +5.98 | +0.03296 | **+0.01683** | **+2.21** |
| best state within it | 1,392 | +0.05460 | +2.47 | +0.00899 | +0.02611 | +1.18 |

Gross +0.05460 − spread 0.01836 − stop gap 0.01013 = **+0.02611 implied**,
against **+0.02611 observed**. **Residual +0.00000.** The identity closes.

**The error this chain made first, recorded because it is the one this
programme keeps making.** The coin-flip baseline forced both sides of every
session — a long at the range high if touched, a short at the range low if
touched — then averaged the two *within* each session and averaged those
session numbers equally. That read **+0.12982 R at t +47.48**. A null with a
t of 47 is not a null.

A session offers a second side only if price came back to the other edge, so
the number of sides is an *outcome*, not a property of the session:

| | mean R | t | n |
|---|---:|---:|---:|
| sessions offering one side | **+0.49361** | +188.82 | 38,155 |
| sessions offering two | **−0.29039** | −141.97 | 33,208 |
| of those two, the edge touched *first* | −0.55265 | −145.45 | 33,208 |
| of those two, the edge touched *second* | −0.02814 | −6.82 | 33,208 |

Equal-per-session weighting therefore pays the null for trending days. Pooled
per trade the same rule reads **−0.00709**, and a flip that commits to a side
*before* the session and trades it only if touched realises **−0.00344 at
t −1.00**. That is what a null looks like.

The state link is also picked out of sample: the tercile is chosen on the
first half (+0.06138) and reported on the second (+0.05460), a shrinkage of
−0.00678. Choosing the best of three by realised outcome and quoting that
outcome is the winner's curse, and P820 already paid for it once.

## Q1 — where the missing points are

For a symmetric ±1R barrier, expected net is `2p − 1 − c`, so breakeven sits at
`p = (1 + c) / 2`. **The required premium over a coin flip is exactly half the
cost.** None of it is anything but friction. Tracked along the chain:

| link | n | win % | needs % | gap |
|---|---:|---:|---:|---:|
| coin flip, pooled trades | 71,776 | 49.15 | 51.65 | +2.50 |
| the side that broke | 48,608 | 50.30 | 51.60 | +1.30 |
| model's top quartile | 11,452 | 52.17 | 51.44 | **−0.74** |
| best state within it | 1,392 | 52.23 | 51.42 | −0.80 |

P821's 1.4-point gap is the second row. The model's selection closes it and
crosses, with 0.74 points to spare. Of the cost, **69.1% is spread**
(0.02264 R) and the rest is the stop gap (0.01013 R).

## Q2 — geometry cannot do it

144 cells: 9 stop widths × 8 targets × 2 bases (range, ATR).
**0 are net positive. 0 clear t = 2.**

The shape confirms the analytical prediction exactly. For a symmetric ±kR
barrier, net ≈ (2p − 1) − c/k, so cost falls as 1/stop and the widest stops come
closest — but a wider stop cannot manufacture p > 0.5.

| basis | stop | gross | cost | net | t |
|---|---:|---:|---:|---:|---:|
| range | 0.25 | **−0.55160** | 0.18678 | −0.73838 | −229.68 |
| range | 0.50 | −0.16876 | 0.09339 | −0.26215 | −71.13 |
| range | 0.75 | −0.02969 | 0.06226 | −0.09195 | −25.48 |
| atr | 4.00 | **+0.00127** | 0.00318 | −0.00191 | −4.22 |

At the tight end the structure is **catastrophically negative gross** — stopped
out by the range's own noise, not merely expensive. At the wide end it becomes
100% flat-at-close exits: the best cell in the grid is one that has stopped
being a breakout trade at all.

## Q3, Q5 — the boundary and what information is worth

| keep top | n | net R | t | total R |
|---:|---:|---:|---:|---:|
| 2% | 1,020 | +0.03943 | +1.61 | +40.2 |
| 5% | 2,715 | +0.02943 | +1.94 | +79.9 |
| 10% | 5,447 | +0.01415 | +1.32 | +77.1 |
| **25%** | 13,849 | +0.00731 | +1.08 | **+101.2** |
| 50% | 27,984 | −0.00377 | −0.82 | −105.4 |
| 100% | 55,362 | −0.01836 | −5.48 | −1016.5 |

Net per trade rises monotonically as selection tightens; **total** R peaks at the
top quartile. No band clears t = 2. The entire monetisable pot across 27
instruments and 9 years is **+101 R**.

Value of information, measured in net R rather than in IC, by fitting each
family alone:

| family | cols | IC | net | VOI |
|---|---:|---:|---:|---:|
| calendar | 16 | +0.0379 | +0.00400 | **+0.02515** |
| overnight | 10 | +0.0419 | −0.00244 | +0.01872 |
| microstructure | 7 | +0.0259 | −0.01170 | +0.00945 |
| volatility | 10 | +0.0528 | −0.01225 | +0.00890 |
| liquidity | 48 | +0.0366 | −0.01602 | +0.00513 |
| everything | 91 | +0.0562 | +0.00731 | +0.02846 |

Liquidity supplies 48 of the 91 columns and the least value of any family.

## Q4 — waiting is not worth what it costs

| rule | net R | t | vs. now |
|---|---:|---:|---:|
| enter on the break | −0.02439 | −8.17 | |
| wait 3 bars | −0.02171 | −7.45 | **+0.00268** |
| wait 12 bars | −0.02464 | −9.24 | −0.00025 |
| **wait for a retest of the edge** | **−0.08457** | −29.62 | **−0.06018** |

The best delay is worth +0.0027 R against a 0.034 R bill. The most widely
taught version of the rule — wait for the retest — **destroys 0.060 R per
trade**, and that figure flatters it: the 5% of sessions that never retest are
counted at zero, which is better than the rule's own mean.

## Q6, Q8, Q12 — what destroys it

**The friction ladder.** Breakeven is at **1.48× the measured spread** in
sample. Out of sample the headroom is 5.9% of one spread.

| spread × | cost R | net R | t |
|---:|---:|---:|---:|
| 0.0 | 0.01013 | +0.02243 | +3.33 |
| 1.0 | 0.02526 | +0.00731 | +1.08 |
| 1.5 | 0.03282 | −0.00026 | −0.04 |
| 2.0 | 0.04039 | −0.00782 | −1.16 |

**By asset class.** Index is the only class above +0.015; FX is the drag.

| class | n | gross | net | t | band without it |
|---|---:|---:|---:|---:|---:|
| index | 4,282 | +0.03932 | +0.01885 | +1.59 | +0.00214 |
| energy | 1,703 | +0.02856 | +0.01249 | +0.59 | +0.00658 |
| metal | 4,117 | +0.02188 | +0.00307 | +0.26 | +0.00910 |
| fx | 3,747 | +0.03840 | −0.00359 | −0.27 | +0.01135 |

**Concentration.** Dropping any one of 27 instruments leaves the band between
+0.00456 (without NAS100/USD) and +0.00858 (without GC.F), against +0.00731
for the full set. No instrument carries the result — a cleaner robustness
result than anything earlier in this programme produced.

**Time.** 7 of 9 years positive; 2020 the worst at −0.02390. No monotone decay.

**Permutation.** Shuffling the model's ranking within instrument, 200 draws:
observed +0.00731 against a null mean of −0.00747 and a 95th percentile of
+0.00085. **p = 0.0050.** The ranking carries real information.

## Q9–Q11 — sizing, and a lever that was counted twice

Four of the seven sizers are **one function**. At a ±1R payoff `kelly(p) = 2p − 1`,
so Kelly scaled is exactly the edge-proportional rule, and half- and
quarter-Kelly differ from it only by a scalar that mean-normalisation removes.
The cap at 2.0 binds on 0.40% of trades, and that is the only thing separating
the four Kelly-family rows. **Fractional Kelly and risk-per-trade are one lever,
not two.**

All at FTMO, 1% risk, with every sizer normalised to the same mean size:

| sizer | mean R | t | P(pass) | P(payout) | P(ruin) |
|---|---:|---:|---:|---:|---:|
| flat | +0.00731 | +1.08 | 36.2% | 26.67% | 73.3% |
| volatility | +0.00700 | +0.98 | 35.1% | 25.55% | 74.5% |
| **edge-proportional / Kelly** | **+0.01256** | +1.61 | 39.5% | **29.33%** | 70.7% |
| drawdown-aware | +0.00530 | +0.60 | 36.5% | 27.70% | 72.3% |

## Q13 — the payout tree

Best risk level per firm, flat sizing, 4,000 paths, 7.51 trades per day:

| firm | risk | P(pass) | P(pay\|pass) | **P(payout)** | P(ruin) | days | grade |
|---|---:|---:|---:|---:|---:|---:|---|
| FTMO | 0.50% | 43.0% | 84.4% | **36.33%** | 61.8% | 34 | PRIMARY_FULL |
| FundedNext | 0.25% | 27.2% | 81.4% | 22.15% | 77.8% | 31 | PRIMARY_FULL |
| Tradeify | 0.25% | 27.2% | 81.4% | 22.15% | 77.8% | 31 | UNVERIFIED |
| Topstep | 1.25% | 25.4% | 52.3% | 13.28% | 86.7% | 4 | PRIMARY_FULL |
| Apex | 0.25% | 27.2% | 41.8% | 11.38% | 88.6% | 49 | SNIPPET_ONLY |
| MyFundedFutures | 0.25% | 27.2% | 41.8% | 11.38% | 88.6% | 49 | PRIMARY_FULL |

The best configuration in the programme offers a **36% chance of a first
withdrawal against a 62% chance of losing the account.**

## Q14 — the double holdout

The hardest test this programme has run: fit on one set of instruments over the
early 70% of days, apply to *different* instruments over the late 30%. Neither
the symbol nor the period appears in training.

| fold | train | test | selected | net R | t | all test |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 31,742 | 7,826 | 1,957 | +0.01540 | +0.88 | −0.01007 |
| 1 | 32,953 | 7,283 | 1,821 | −0.01409 | −0.75 | −0.02346 |
| 2 | 33,471 | 7,170 | 1,793 | +0.00029 | +0.02 | −0.02863 |
| **pooled** | | **22,279** | **5,571** | **+0.00090** | **+0.09** | **−0.02042** |

**Selection lift on instruments and periods never seen: +0.02132.** The
engine genuinely sorts good sessions from bad, on data it has never touched.
It sorts them to exactly zero.

## Q15 — multiplicity

210 configurations were evaluated: 144 stop/target cells, 36 firm × risk cells,
7 selection bands, 7 waiting rules, 7 sizers, 6 feature families, 3 state
terciles.

- the band's permutation p: **0.0050**
- Bonferroni over the 7 bands it was chosen from: **0.0350** — survives
- Bonferroni over all 210: **1.0000** — does not survive

Stated plainly: the *selection mechanism* is real at p = 0.005 and survives the
multiplicity of the choice actually made. The *level* it produces does not
survive the multiplicity of the whole search, and the honest reading is that
the level is zero, which is also what the double holdout says directly.

## Q16 — can it be converted?

**No, and the reason is arithmetic rather than informational.**

Against the seven deployment criteria the engine scores **4 of 7**:

| criterion | |
|---|---|
| out of sample positive | PASS (+0.00090) |
| out of sample significant | **FAIL** (t +0.09) |
| ranking beats its permutation null | PASS (p 0.0050) |
| survives the multiplicity it was chosen under | PASS (0.0350) |
| transfers to unseen instruments and periods | PASS (+0.02132) |
| signal exceeds friction with room to spare | **FAIL** (5.9% of one spread) |
| payout path without a majority chance of ruin | **FAIL** (P(ruin) 61.8%) |

**What specific missing information would change the answer?** None, in the
sense the question implies. Three quantities would move it, in order:

1. **The spread.** Breakeven is 1.48× measured in sample and about 1.06× out of
   sample. Halving the effective spread — direct market access, resting orders
   instead of crossing, or an instrument set chosen for cost rather than for
   edge — puts the band at roughly **+0.0085 R per trade**, which is a real
   number.
2. **The stop gap**, 0.01013 R, which is 40% of the bill and is a pure function
   of stop *width* through the burden identity (`R lost per bp = entry /
   stop_width / 1e4`). Q2 found the widest stops come closest to breakeven, and
   they get there by this mechanism and no other.
3. **The forecast**, which would have to roughly double its lift to matter as
   much as either of the above. Nine years and 71,362 sessions of this
   programme have not doubled it.

The next unit of research effort spent on prediction is worth less than the
first basis point taken off the fill.

---

## Reproduction

| what | where |
|---|---|
| identity chain, win-rate gap | `apps/core/scripts/research/p822/identity.py` |
| stop, target and sizing grids | `apps/core/scripts/research/p822/engines.py` |
| the live engine and its verdict | `apps/core/scripts/research/p822/pce.py` |
| out-of-sample level selection | `apps/core/scripts/research/p821/states.py` (`fit_rows`) |
| fifteen atlases | `docs/evidence/p822/p822_atlas.json` |

Panel: 71,802 sessions, 28 instruments, 2018–2026, 5-minute bars; friction
measured in P820 from one-second tape by Roll's estimator. Stop 1.5× the
opening range, 1R target, 30-minute range, resolved to the session close.
No numpy, scipy, pandas or sklearn.
