# P828 — Action Intelligence Discovery

**Question.** Holding information constant, can different actions applied to the
exact same state produce materially different economic outcomes?

**Answer: no, at the margin.** 1,936 trading rules simulated exactly over 71,363
sessions. The incumbent sits at the **100th percentile of coin-flip policies**
and within noise of the best committed alternative. The two biggest apparent
discoveries in the grid were both artefacts of this milestone's own engine, and
both were found and quantified.

The largest remaining lever is **how much is risked per trade** — which needs no
information at all, and is a frontier rather than a free gain.

---

## The incumbent, and the engine that perturbs it

A counterfactual engine that disagrees with the rule it perturbs measures its own
bugs. So the first thing built was a reconciliation.

| | |
|---|---|
| rule | 30-minute opening range, stop order at the edge, stop at 1.5× the range width, target at **1R**, exit at the close |
| universe | P826's 16 non-FX instruments, no FOMC days |
| **reconciliation** | **16,278 / 16,323 trades reproduced exactly (99.72%)** |

Of the 45 that do not: **32** are sessions where one bar touches *both* range
edges, where a five-minute bar carries no evidence about which came first. The
panel resolves those by the bar's own close direction (87.6% agreement against
67.1% for always-long), which this engine adopts. The other **13** are a
deliberate divergence explained below — the engine is the stricter of the two.

## The action space

| axis | policies | |
|---|---:|---|
| entry | 11 | immediate, retest, acceptance, multiclose, volume, micro, fade, two delays, and the **honest twins** of volume and micro |
| stop | 11 | OR multiples 0.5–3.0, ATR, realised vol, structural |
| exit | 16 | fixed R 0.5–4, close, three time exits, three trailing, breakeven, two partials |
| sizing | 9 | applied to the R series — a size multiplier cannot move a stop fill |
| filter | 8 | applied to the R series |
| **simulated on tape** | **1,936** | |
| full action space | 139,392 | |

Entry × stop × exit resolve on the tape; sizing and filters are transformations
of the resulting series. P818's bisection trick makes the whole grid tractable —
the running extremes are monotone, so every stop and target is a binary search.
Trailing needed a new one: the *giveback from the running peak* is not monotone,
but **its own running maximum is**, so every trail distance is a bisection too.

## Costing an action grid without rigging the stop axis

Every cost the programme has measured is quoted in R. R is not a unit — it is a
ratio whose denominator is the stop width, and this milestone varies the stop
width by a factor of six.

Carried across unchanged, a six-times wider stop would pay the same cost in R as
a narrow one when in truth it pays a sixth, and "wide stops are free" would be an
artefact of the accounting. So every cost is converted to **basis points of
price** at the stop width it was measured on, and back at the width simulated.

```
incumbent median stop width    42.61 bp of price
entry slippage  0.00407 R  ->   0.1734 bp
stop  slippage  0.00122 R  ->   0.0520 bp
spread (P820, 6 measured)       0.3312 bp median
```

## Artefact 1 — the look-ahead on the break bar

The fit-period best of all 1,568 policies was **`micro + struct + close`**, and
it held up out of sample at **+0.10777 R**, eight times the incumbent, at the
**99.7th percentile** of held-out means.

The `micro` entry takes the break only when the break **bar closes** in the outer
third of its range — while filling at the range edge, **intrabar**. The close is
five minutes in the future at the moment of the fill.

Timed honestly — read the close, enter at the next bar's open:

| | net R | t |
|---|---:|---:|
| selection, edge fills (look-ahead) | **+0.09948** | +6.53 |
| cost of waiting one bar | **−0.08579** | −17.05 |
| honest, next-open fills | +0.01397 | +0.91 |
| the incumbent | +0.01361 | +1.06 |

The look-ahead was worth **100% of the apparent gain**. Measured across all
**176** stop × exit combinations, every one flips from positive (+0.105 to
+0.112) to negative (−0.007 to −0.022); the look-ahead is worth +0.115 to +0.127
R depending on the combination.

The threshold curve is the clearest version. As the filter tightens, the
look-ahead number climbs monotonically to +0.141 while the honest number never
exceeds +0.036 and its t never exceeds 1.85.

**The signal is real.** A bar closing hard in the break direction does predict
continuation, at t +6.53. And the price of acting on it is exactly what it is
worth. That is not a backtesting artefact once corrected — it is an efficient
market measured directly.

## Artefact 2 — the entry bar's favourable excursion

With the look-ahead entries excluded, the grid's new best was
**`fade + or_0.5 + target_0.5R`** — taking the *opposite* side of the break — at
**+0.13558 R** held out, 99.9th percentile.

A bar reports its high and its low and **not their order**. A trade filled
intrabar at a level is filled at an unknown moment inside that bar. So the entry
bar's **adverse** extreme must be charged (it may have come after the fill) and
its **favourable** extreme must *not* be credited (it may have come before).

A fade **sells the range high**, so its entry-bar favourable extreme is that
bar's **low** — very likely printed before price rose to the level being sold.
Crediting it hands the fade the entire downswing that preceded the breakout it is
fading.

| policy | entry bar credited | entry bar withheld | difference |
|---|---:|---:|---:|
| incumbent | −0.01178 (t −1.20) | −0.01365 (t −1.39) | +0.00186 |
| **fade, tight stop** | **+0.13780 (t +19.97)** | **−0.08241 (t −9.89)** | **+0.22021** |
| fade, 1.0 stop | −0.02010 (t −1.84) | −0.03333 (t −3.04) | +0.01323 |

The incumbent barely moves — it *buys* the high, so there is almost nothing above
the fill to credit. The fade swings by **+0.220 R**. The conservative convention
is now the engine's default, which is why it diverges from the panel on 13 trades.

With both corrections in place, the best look-ahead-free, intrabar-honest policy
chosen on the fit period is `immediate + atr_2.0 + time_240m`, at the **86.6th**
percentile of held-out means.

## Phase 5 — the two regrets

The brief defines regret as best-possible minus actual. Computed per trade with
hindsight, that is the maximum of 1,936 random variables minus one of them.

| | R per session |
|---|---:|
| best action per session (hindsight) | +3.57014 |
| the incumbent | +0.01343 |
| worst action per session | −2.03512 |
| **oracle regret** | **+3.55670** |
| **the same calculation on shuffled outcomes** | **+3.56456** |

**Oracle regret is 100.2% reproducible on data with no edge in it at all.** It
measures the width of the action space and nothing else. P825 destroyed this
shape of claim for trade selection; it applies unchanged to action selection.

## Phase 1 — committed value by axis

One policy per axis, chosen on the fit period, applied unchanged, paired against
the incumbent on the same sessions, clustered by day.

| axis | fit picks | held-out Δ | t | a random pick from the axis |
|---|---|---:|---:|---:|
| stop | `or_1.0` | **+0.00815** | +1.06 | −0.02416 |
| exit | `time_240m` | **+0.00500** | +0.64 | −0.13734 |
| entry | `immediate` | **+0.00000** | +0.00 | −0.04406 |

The fit period selects the **incumbent** on the entry axis out of eleven
candidates. Nothing clears t = 2, let alone the Bonferroni bar of 3.18 for 36
axis policies. The committed total is **0.4%** of the oracle ceiling.

**The axis findings that are strong are all negative**, and they are the real
deliverable of Phases 3–4:

| policy | held-out Δ | t |
|---|---:|---:|
| `trail_2R` | −0.98890 | −40.64 |
| `trail_1.5R` | −0.74047 | −37.02 |
| `trail_1R` | −0.49930 | −31.65 |
| `multiclose` | −0.15063 | −23.65 |
| `vol_1.0` | −0.12949 | −8.73 |
| `or_0.5` | −0.12064 | −8.39 |
| `acceptance` | −0.09349 | −19.25 |
| `micro_next` (honest) | −0.08663 | −16.81 |

Trailing stops destroy this strategy. That is the largest, most stable and most
actionable fact in the grid.

## Phase 2 — the information ceiling

311 states: the opening range, opening location, session context, volatility
state, and the 299 surviving P827 intermarket features.

| | |
|---|---:|
| maximum mutual information, any state | **1.02 millibits** |
| best out-of-sample conditional gain | +0.02483 R |
| family-max null over the **same 311 states**, median | +0.01535 R |
| family-max null, 95th percentile | +0.02736 R |
| **p** | **0.080** |

**Ten of twelve own-instrument states produce a *negative* conditional gain out
of sample.** Conditioning actively hurts.

*A correction worth recording.* The first floor used **one** state and gave
p = 0.000. The second used **62** of the 311 searched and also gave p = 0.000 —
and was worse, because a smaller family has a *lower* null maximum, so it
flatters the search. Only the full 311-state floor is reported.

## Phase 6 — state → best action

Never a best-action label, which would be the oracle in a classifier's clothes.
The model learns where one action beats another **on the fit period** and the
switch is then frozen.

| question | best state | gain R | t | p vs family-max null |
|---|---|---:|---:|---:|
| skip | weekday | +0.02364 | +2.28 | 0.225 |
| exit later | `DIA_clv_prev` | +0.01720 | +2.38 | **0.025** |
| stop tighter | `em_lead_gap` | +0.01699 | +2.11 | 0.900 |
| exit sooner | `USDJPY_clv_prev` | +0.01293 | +1.48 | 0.925 |
| stop wider | `XLE_clv_ow` | +0.00628 | +2.10 | 0.400 |
| entry delayed | `DIA_rng_ow` | +0.00155 | +0.45 | 0.225 |

One of six reaches p = 0.025, where six questions need p < 0.0083. And
`stop_tighter` **fires on 100% of sessions** — it is the stop axis rediscovered,
not a state-conditional action.

## Phase 7 — portfolio

**Concurrency is the second largest lever, and it needs no prediction.**

| instruments per day | payout | lift over its null | ruin |
|---:|---:|---:|---:|
| 1 | 41.63% | **+0.10%** | 54.33% |
| 2 | 48.70% | +9.40% | 49.13% |
| 4 | 57.50% | **+19.60%** | 33.40% |
| 8 | 58.33% | +19.47% | 38.40% |
| 16 | 57.33% | +23.23% | 28.90% |

One instrument a day has essentially **no** payout lift. Four has +19.60%.
Diversification across correlated instruments is real, large, and already taken
by the incumbent — the finding is that it must not be narrowed.

**Instrument selection is worth less than nothing:**

| selection | lift |
|---|---:|
| top 2 by fit-period mean | −6.73% |
| top 4 | −5.47% |
| top 12 | +11.43% |
| all 16 | **+23.23%** |
| all 28 (FX included) | −5.07% |

A search over the same set sizes with **shuffled instrument labels** reaches a
median payout of **66.20%** against the real **57.33%**. **p = 1.000.**
Performance ranking fails for the fourth milestone running.

## Phase 8 — capital acquisition, with the failures counted

The first pass computed rate as P(payout) × 252 / median days to payout and
ranked 3% risk eleven times above 0.25%. That ranking is survivorship:
`median_days_to_payout` is the median over paths that **paid**, and at 3% risk
76% of attempts end in ruin after consuming calendar time and a fee.

The honest denominator is expected days per **attempt**, over every outcome.

| risk | payout | ruin | attempts/payout | days/payout | payouts/yr | null/yr | **lift/yr** |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.25% | **56.57%** | 28.88% | 1.8 | 119 | 2.12 | 1.27 | +0.85 |
| 0.50% | 35.05% | 64.95% | 2.9 | 44 | 5.74 | 4.37 | +1.37 |
| 1.0% | 24.18% | 75.83% | 4.1 | 18 | 14.29 | 12.17 | +2.12 |
| 2.0% | 25.95% | 74.05% | 3.9 | 9 | 27.05 | 23.65 | +3.40 |
| 3.0% | 24.65% | 75.35% | 4.1 | 8 | 31.52 | 28.02 | **+3.50** |
| 5.0% | 23.18% | 76.83% | 4.3 | 7 | 35.10 | 31.91 | +3.19 |

Risk fraction is the **largest lever in the milestone** and carries no
information whatsoever. It trades probability against speed. And the trap is
visible in the null column: **88.9% of the high-risk rate is reproducible with no
edge** (28.02 of 31.52 payouts a year) against 60% at low risk. Raw rate rises
with recklessness because a driftless series also reaches a barrier, and reaches
it faster when the steps are bigger.

Which end of the frontier is better depends on the **evaluation fee** — a number
this programme has never measured.

## Phase 9 — the placebo suite

| placebo | result |
|---|---|
| **random policies** | a policy drawn per session from the 32 usable axis rules: median −0.06887 R, best −0.05205 R. The incumbent (+0.01343) sits at the **100th percentile** |
| **shuffled policies** | instrument labels permuted before fit-period ranking: shuffled search reaches a median payout of 66.20% against the real 57.33%, **p = 1.000** |
| **synthetic policies** | the two best policies in the grid both collapsed: +0.10777 → +0.01397, and +0.13780 → −0.08241 |
| **correlation-preserving** | the information ceiling's full 311-state family-max null: **p = 0.080** |
| **pipeline** | instrument selection, filter thresholds and the state→action switch all re-run end to end on data they could not know |

**And one thing survives.** The rank correlation between the fit-period and
held-out means of all 1,568 policies is **+0.9691**. P827's intermarket features
had essentially zero fit-to-test transfer. So the brief's framing is **half
right: actions are far more learnable than predictions.** The catch is *what* is
learnable — that trailing stops lose 0.99 R, that waiting for confirmation costs
0.09 R, that a half-width stop loses 0.12 R. The grid generalises because most of
it is bad, and the incumbent already sits at the top.

## Phase 10 — the ranked bottleneck table

| # | bottleneck | expected value of solving it | needs new information |
|---:|---|---|:---:|
| 1 | **Capital allocation (risk fraction)** | +23.2 points of payout probability, or a 4.1× swing in rate lift | no |
| 2 | **Portfolio concurrency** | +19.5 points of payout lift (1 → 4 instruments) — **already taken** | no |
| 3 | **Stop placement** | +0.00815 R at t +1.06 — inside noise | no |
| 4 | **Exit timing** | +0.00500 R at t +0.64 — inside noise | no |
| 5 | **Information / state conditioning** | +0.02483 R at p = 0.080 — rounds to nothing | yes |
| — | *Entry logic* | *+0.00000 R, exactly. The fit period picks the incumbent* | no |

## The verdict

**D — Capital Bottleneck**, with one qualification that matters more than the
verdict.

- **A, Information bottleneck — refuted.** 311 states, 1.02 millibits at most,
  best conditional gain p = 0.080, ten of twelve own states negative out of
  sample.
- **B, Action bottleneck — refuted at the margin.** 1,936 rules simulated
  exactly; the incumbent is at the 100th percentile of coin-flip policies and
  within noise of the best committed alternative.
- **C, Portfolio bottleneck — already solved.** Concurrency is worth +19.5 points
  and the incumbent takes it. Selection is worth less than nothing.
- **D, Capital bottleneck — supported, and the largest remaining lever.** But it
  is a frontier between probability and speed whose optimum depends on the
  evaluation fee. That is a procurement question, not a research one.
- **E, No exploitable edge — not excluded.** On this split, with the conservative
  entry-bar convention, the incumbent's held-out edge is **+0.01343 R at t +1.05**
  over 11,814 trades. P826 measured +0.01804 at t +2.56 on a double holdout,
  which is a different and also legitimate estimator. **Every lever in the table
  multiplies an edge whose own significance is not established**, and no amount
  of capital geometry fixes that.

> The brief asked whether the same information acted on differently produces
> materially better outcomes. It does not. But the milestone found something
> sharper than a null: twice, the action space produced a policy that looked
> like a discovery, and both times the money was coming from the clock — from
> five minutes of the future in one case, and from the unknown order of a bar's
> high and low in the other. The action space is not where the value is. It is
> where the look-aheads are.
