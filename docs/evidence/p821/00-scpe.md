# P821 — A state-conditioned probability engine, and what it can honestly say

**Published report:** https://claude.ai/artifact/JNhkyV6geHVohBzN8oNDpB

**The change of objective.** P819 and P820 established that direction
is unknowable, magnitude is partly knowable, and friction decides the
economics. P821 stops looking for a setup and asks instead: under what
states should this be traded, ignored, sized up or sized down — and
can the answer be stated as calibrated probabilities?

**What P821 found.**

1. **The single hard question becomes six easy ones.** Decomposed into
   a cascade, five of its six nodes are forecastable with positive
   out-of-sample Brier skill and expected calibration error between
   1.0% and 4.2%. The thing nobody could predict as one number is
   partly predictable as a chain.
2. **"No break" is not a state.** Over a session, 99.39% of
   thirty-minute ranges are exited. What varies is *when*: half of all
   breaks happen in the first five minutes.
3. **The simple auction-clock features cannot do it.** Sixteen
   pre-open and in-range variables produce *negative* Brier skill at
   every node and every clock — worse than always predicting the base
   rate. The skill improves monotonically as the clock advances but
   never crosses zero. Information arrives through the auction and it
   is not enough.
4. **Two of the strongest "states" are geometry, not information**,
   and §3 separates them.

---

## 1. Q9 — the cascade

Twenty milestones tried to predict one thing: whether an opening-range
breakout makes money. That is a single hard question whose answer is
mostly noise. P821 replaces it with a chain of easier ones, each
estimated on the subset that reached the previous node, so each has
its own sample, base rate and calibration.

| node | conditional on | n | **P** | se | cumulative |
|---|---|---|---|---|---|
| **break** — leaves the range within 30 min | every session | 71,802 | **0.8574** | 0.0013 | 0.8574 |
| **hold** — no whipsaw across the far edge | break | 61,562 | **0.8533** | 0.0014 | 0.7316 |
| **0.5R** | hold | 52,531 | **0.6300** | 0.0021 | 0.4610 |
| **1R** | 0.5R | 33,097 | **0.5400** | 0.0027 | 0.2489 |
| **2R** | 1R | 17,871 | **0.2828** | 0.0034 | 0.0704 |
| **3R** | 2R | 5,054 | **0.3178** | 0.0065 | 0.0224 |

R is 1.5 opening-range widths throughout — P820's signal-to-friction
peak, fixed, because this milestone is forbidden from searching for
parameters and the parameter was already chosen on evidence.

### 1.1 One row of that table is not monotone, and it matters

P(3R | 2R) = **0.3178** is *higher* than P(2R | 1R) = **0.2828**. Once
a trade has reached two stops, reaching three is easier than reaching
two was. The pattern holds in all eleven years (0.245 to 0.419 against
0.215 to 0.344) and in all four asset classes.

That is a statement about the tail: extension is not a memoryless
decay. It has a direct consequence — capping the structure at 2R
discards the one part of the distribution where the conditional
probability is improving — and it is visible only because the cascade
separates the conditionals. In an expectancy figure it is invisible.

### 1.2 Two node definitions were degenerate, and the repairs are findings

The first version asked *does price leave the range at any time before
the close* and got **P = 0.9939**. Over six and a half hours a
thirty-minute range is almost always exited. So:

> **"No break" is not a state that exists at the session horizon.**

The node is now the prompt window — 30 minutes — at P = 0.857, and the
timing is reported instead, because the timing is where the variation
actually lives:

| | |
|---|---|
| 25% of breaks happen within | **0 minutes** |
| 50% | **0 minutes** |
| 75% | 15 minutes |
| 90% | 35 minutes |

Half of all breaks occur in the first five-minute bar after the range
closes. A rule that waits for confirmation is not waiting for
information; it is waiting through the event.

The second node asked *does the break survive its first retest* and
got **P = 0.9961** — because a stop at one and a half range widths is
rarely reached before price revisits the edge, so the node was mostly
measuring "was never retested". The first replacement — *reaches 0.5R
before crossing the far edge* — then made the **next** node degenerate
at 0.9991, since requiring half a stop to hold makes asking whether it
reached half a stop not a question. The node is now a pure whipsaw
test with no reference to the R ladder, and all six are informative.

Three definitions, two of them wrong, and both wrongnesses were only
visible because a probability came back at 0.999.

### 1.3 The cascade is stable

| | break | hold | 0.5R | 1R | 2R | 3R |
|---|---|---|---|---|---|---|
| range across 11 years | 0.842–0.873 | 0.838–0.871 | 0.575–0.671 | 0.472–0.581 | 0.215–0.344 | 0.245–0.419 |
| energy | 0.895 | 0.808 | 0.705 | 0.600 | 0.357 | 0.355 |
| FX | 0.916 | 0.827 | 0.649 | 0.548 | 0.281 | 0.320 |
| index | 0.899 | 0.917 | 0.586 | 0.505 | 0.248 | 0.272 |
| metal | 0.904 | 0.869 | 0.605 | 0.528 | 0.281 | 0.328 |

Nothing here moves by more than about a fifth of its level across a
decade. These are base rates a forecast has to beat, and they are
solid enough to be worth beating.
## 2. Q8 and Q12 — is the cascade forecastable, and is the forecast honest?

Two feature sets, the same cascade, the same rolling origin, the same
isotonic recalibration fitted only on earlier blocks. The contrast
between them is the section.

### 2.1 The auction-clock features cannot do it

Sixteen variables a person actually watches — where price sits in its
overnight range, the gap, overnight volatility and efficiency, then
the forming range's width, position, drive, body share, rotation and
volume — evaluated at nine clock times from 08:00 to 10:00.

**Brier skill score against always predicting the base rate:**

| clock | break | hold | 0.5R | 1R |
|---|---|---|---|---|
| 08:00 | −0.0186 | −0.0031 | −0.0196 | −0.0171 |
| 09:00 | −0.0140 | −0.0040 | −0.0181 | −0.0490 |
| 09:15 | −0.0214 | −0.0036 | −0.0189 | −0.0520 |
| 09:25 | −0.0196 | −0.0025 | −0.0271 | −0.0100 |
| 09:30 | −0.0254 | −0.0043 | −0.0510 | −0.0046 |
| 09:35 | −0.0112 | −0.0024 | −0.0162 | −0.0202 |
| 09:40 | −0.0087 | −0.0035 | −0.0138 | −0.0049 |
| 09:45 | −0.0053 | −0.0037 | −0.0060 | −0.0031 |
| **10:00** | **−0.0042** | **+0.0002** | **−0.0061** | **−0.0006** |

**Every cell is negative except one.** A forecast built on these
sixteen variables is worse than the base rate at every node and almost
every moment.

And yet the column is monotone. From 09:30 to 10:00, as each
five-minute bar closes, skill improves at every node without
exception: break −0.0254 → −0.0042, 0.5R −0.0510 → −0.0061, 1R
−0.0046 → −0.0006. **Information does arrive through the opening
auction**, steadily, in the order the clock runs — and it is not
enough to beat a constant.

That is the brief's Q8 answered in both directions at once: the
probability does evolve, and the evolution is real and measurable, and
at the end of it the forecast still should not be traded.

### 2.2 The full causal feature set can

The same cascade, same recalibration, 77 causal features (91 columns
after encoding) rather than 16:

| node | n scored | base rate | IC | Brier | **skill** | ECE | sharpness |
|---|---|---|---|---|---|---|---|
| break | 44,609 | 0.9087 | +0.1315 | 0.0819 | **+0.0132** | 0.0112 | 0.0455 |
| hold | 39,103 | 0.8553 | +0.2242 | 0.1183 | **+0.0444** | 0.0099 | 0.0836 |
| **0.5R** | 30,584 | 0.6215 | +0.2495 | 0.2223 | **+0.0552** | 0.0241 | 0.1320 |
| 1R | 21,644 | 0.5320 | +0.2206 | 0.2387 | **+0.0414** | 0.0270 | 0.1264 |
| 2R | 8,150 | 0.2622 | +0.1959 | 0.1878 | **+0.0291** | 0.0222 | 0.1080 |
| 3R | 1,842 | 0.2660 | +0.1102 | 0.1964 | −0.0060 | 0.0418 | 0.0745 |

**Five of six nodes beat their base rate**, and the calibration is
good: expected calibration error runs from **1.0% to 4.2%**, so when
the engine says seventy percent, between sixty-six and seventy-four
percent happens. The deepest node, 3R, fails — it has 1,842
observations and that is simply not enough.

The skill peaks in the middle of the cascade. `break` is nearly
determined (base rate 0.909, little room) and `3R` is starved of data;
the forecastable part is **hold through 2R**, which is also the part
that decides the money.

### 2.3 Sharpness, which is why the calibration figures are not a victory

Sharpness — the spread of the forecasts themselves — runs from 0.046
to 0.132. The forecasts move, but they move in a narrow band around
the base rate. A perfectly calibrated forecast that never leaves its
base rate is useless, and these are closer to that end than to a
confident one. Calibration and sharpness have to be read together or
the pair can be gamed, which is why both are in the table.
## 3. Q1 and Q2 — which candidate dimensions are states, and which are rulers

The brief lists twenty-six candidate dimensions and says do not assume
they matter. Thirty columns in this panel map onto them; six do not
exist here at all and are listed rather than quietly dropped:

> **market breadth, market internals, dealer positioning, gamma
> environment, cross-asset positioning, macro regime.** Breadth and
> internals need a constituent feed. Dealer and gamma need an options
> chain joined to the tradeable universe, which P819 established does
> not exist for these instruments.

Each dimension is cut into terciles **inside each instrument** — a
global cut would make "high volatility" a list of index futures — and
each node is re-estimated per level, with the spread between levels
tested against a permutation null that shuffles level labels within
instrument.

**Twenty-six of thirty dimensions move at least one node past its
control**, and nine move all six.

| dimension | break | hold | 0.5R | 1R | 2R | 3R |
|---|---|---|---|---|---|---|
| **range efficiency** (range/ATR) | 0.075 | 0.167 | **0.254** | **0.252** | 0.209 | 0.179 |
| **range expansion** (range/median) | 0.080 | 0.170 | **0.241** | **0.233** | 0.196 | 0.162 |
| discovery efficiency | 0.020 | 0.089 | 0.140 | 0.116 | 0.083 | 0.077 |
| auction efficiency | 0.029 | 0.086 | 0.121 | 0.098 | 0.077 | 0.091 |
| pools untouched | 0.029 | 0.062 | 0.113 | 0.095 | 0.076 | 0.051 |
| participation | 0.033 | 0.072 | 0.111 | 0.097 | 0.076 | 0.098 |
| relative volume | 0.031 | 0.068 | 0.097 | 0.077 | 0.122 | 0.121 |

A spread of 0.25 on a node whose base rate is 0.63 is enormous. If it
were all information this would be the strongest result in the
programme.

### 3.1 It is not all information, and separating the two is the point

The two largest dimensions are **range over ATR** and **range over its
own trailing median**. Both are "how wide is today's range". And the
cascade's R is *defined* as 1.5 range widths.

So a session whose range is wide relative to the day's volatility is a
session whose stop and target sit far apart relative to how far price
actually travels, and it is less likely to reach either. **That is
geometry.** It is useful — it says the trade is mis-scaled today — but
it is not information about the market, and reporting it as a
discovered state would repeat the error P819 and P820 each found once:
a quantity on both sides of a comparison.

Holding range-over-ATR fixed inside terciles and re-testing every
dimension:

| dimension | nodes clearing in **all three** strata | verdict |
|---|---|---|
| range efficiency (range/ATR) | 5/6 | the stratifier itself; terciles are coarse |
| range expansion | 4/6 | largely the same quantity |
| **discovery efficiency** | **3/6** | **informational** |
| auction efficiency | 1/6 | weak |
| **participation** | **0/6** | **geometric — nothing survives** |
| **relative volume** | **0/6** | **geometric — nothing survives** |

**Participation and relative volume go from six nodes out of six to
zero.** They looked like two of the strongest states in the panel and
they are the width of the range wearing a volume label: a busy open
makes a wide range, a wide range sets the bet's scale, and the scale
sets the probability.

The one that survives cleanly is **discovery efficiency** —
|range close − range open| ÷ the path length travelled to get there.
It contains no range term at all, which is exactly why it survives,
and it says something a person would recognise: a range that arrived
at its close directly is a different object from one that wandered
there.

## 4. Q7 — how states evolve, and the trap in the answer

P(state tomorrow | state today), counted only between consecutive
sessions of the same instrument, against what pure independence would
give at the same state sizes:

| dimension | state | persistence | if independent | **excess** |
|---|---|---|---|---|
| **volatility** | low | 0.9377 | 0.3306 | **+0.6072** |
| | mid | 0.8756 | 0.3140 | **+0.5616** |
| | high | 0.9456 | 0.3554 | **+0.5902** |
| range efficiency | low | 0.4547 | 0.3327 | +0.1219 |
| | mid | 0.3517 | 0.3327 | +0.0190 |
| | high | 0.4388 | 0.3346 | +0.1042 |
| **discovery efficiency** | low | 0.3332 | 0.3320 | **+0.0012** |
| | mid | 0.3394 | 0.3333 | **+0.0061** |
| | high | 0.3356 | 0.3347 | **+0.0009** |

Volatility is almost perfectly persistent: a session in the low
volatility tercile is followed by another one **94%** of the time
against 33% by chance. That is volatility clustering, measured
directly on 60,581 consecutive pairs, and it is the strongest
regularity anywhere in this programme.

Range efficiency is mildly persistent — about twelve points of excess
at the extremes and almost none in the middle, which is the signature
of mean reversion toward the middle tercile rather than of a regime.

**Discovery efficiency has no persistence at all.** Excess of one
tenth of one percent. Today's value says nothing about tomorrow's.

### 4.1 Which is the trap

Put §3 and §4 together and the result is uncomfortable in a familiar
way.

| | survives the geometry control? | persistent? |
|---|---|---|
| volatility / range width | **no** — it is the bet's scale | **yes**, overwhelmingly |
| discovery efficiency | **yes** | **no**, not at all |

**The states that can be forecast carry no information, and the state
that carries information cannot be forecast.** A regime model built on
volatility would be extremely accurate and would be predicting the
denominator of its own target. A model built on discovery efficiency
would be predicting something real and would have to observe it fresh
every morning, which means it is not a regime at all — it is a
same-day measurement.

That is the same shape as P819's direction/magnitude split arriving
from a completely different direction, and it is why the engine in §6
conditions on what it can see *today* rather than on an inferred
regime.

### 4.2 The decisive test, and what it reveals

Stratifying is coarse. The clean test rebuilds the whole cascade with
R set by a **per-instrument constant** — 1.5 times the instrument's
median range — so the session's own width leaves the target entirely.
All 71,798 sessions re-walked. The spread at each node, before and
after:

| dimension | 0.5R: own width | 0.5R: **constant width** | change |
|---|---|---|---|
| range efficiency | 0.254 | **0.021** | **−92%** |
| range expansion | 0.241 | **0.017** | **−93%** |
| participation | 0.111 | **0.016** | **−86%** |
| relative volume | 0.097 | 0.042 | −57% |
| discovery efficiency | 0.140 | 0.036 | −74% |
| **volatility** | **0.011** | **0.223** | **+1,930%** |

The last row is the finding.

With R scaled to the session's own range, **volatility barely moves
the cascade at all** (spread 0.011 on a node with base rate 0.63).
With R fixed, volatility becomes the single dominant dimension
(0.223), larger than anything in the original table.

The reason is simple once seen: when the target and stop are set as a
multiple of today's range, the trade **automatically rescales to
today's volatility**, and volatility stops mattering because it has
already been divided out. When the distance is fixed, a volatile day
reaches it far more easily and volatility is everything.

So the whole family of "range width" states — range efficiency, range
expansion, participation, relative volume — were a **volatility
normaliser wearing different labels.** They looked like the strongest
states in the panel because the target was measured in units of the
thing they measure.

**And that is an endorsement of the structure rather than a problem
with it.** P820 chose a stop of 1.5 opening-range widths because that
is where signal-to-friction peaked. P821 arrives independently at the
same place from the opposite direction: scaling the stop to the
session's own range is what makes the strategy volatility-neutral, and
a fixed-distance stop would hand volatility a 0.22 spread to exploit.
The parameter was right for a reason nobody had measured.

Only `break` and `hold` keep their range dependence under both
definitions (0.075 and 0.167, essentially unchanged). They are defined
on the range itself rather than on R, so no rescaling of the target
can remove it — correctly.
## 5. Q0 — why does ORB exist? A mechanism proposed, tested, and refuted

Everything measured across P819, P820 and P821 points away from a
directional story and toward a scaling one:

* direction is unforecastable, now by six independent measurements;
* magnitude is forecastable and **orthogonal** to direction;
* volatility states persist at 0.88–0.95 against 0.33 by chance;
* scaling the stop to the session's own range makes the cascade
  almost volatility-neutral (spread 0.011), while a fixed stop hands
  volatility a spread of 0.223.

Those four together suggest a mechanism with nothing to do with
breakouts:

> **The opening range is a same-day volatility estimate, and the
> rule's value is that it sizes the trade to it.**

That is falsifiable. If it is right, the range must be a *better*
estimator of the rest of the session's travel than the trailing
average anyone could have computed yesterday. Three estimators, out
of sample on a rolling origin, 55,789 scored sessions:

| estimator available at 10:00 | IC against the rest of the session |
|---|---|
| the opening range alone | +0.3244 |
| **the trailing 14-session ATR alone** | **+0.4565** |
| both together | +0.3870 |

| | |
|---|---|
| range adds to ATR | **−0.0695** |
| ATR adds to range | **+0.0626** |

**The mechanism is refuted.** The opening range is a *worse* volatility
estimator than the trailing average, by thirteen points of IC, and
adding it to the ATR makes the forecast worse rather than better. The
two correlate at ρ = +0.627, so 61% of the range's variation is not in
the trailing average — and that extra variation is noise, because
including it costs accuracy.

### 5.1 What that leaves, and what it implies

The honest answer to *why does ORB exist* on this evidence is that it
does not exist as a market mechanism. Across sixteen candidate
mechanisms named by the brief, P819 refuted dealer hedging outright,
found no evidence for overnight inventory rebalancing, and left
liquidity migration and volatility clustering as magnitude-only
effects. P821 adds that the range's one plausible remaining job —
measuring today's volatility — is done better by a number computed
from yesterday's data.

What survives is narrow and structural: **the thirty-minute range is a
volatility-adaptive position-sizing denominator that is slightly worse
than the obvious alternative.** It works well enough to make the
strategy volatility-neutral (§4.2), which is why it has never looked
obviously broken, and it is not the best available choice.

That has a direct consequence, and it is the one actionable
recommendation this milestone produces that is not a negative:

> **Scale the stop to the trailing ATR rather than to the opening
> range.** It forecasts the session better by +0.13 IC, it is known
> before the open rather than at 10:00, and it is not contaminated by
> the same-day noise that makes the range a worse estimator.

That is a change to the sizing denominator, not a new entry rule, a
new indicator or a new pattern — the three things this brief forbids.
It falls out of a mechanism test that was designed to confirm
something and refuted it instead.

### 5.2 Two numbers in that run that are not findings

The same test reported IC −0.158 against magnitude and −0.267 against
volatility expansion. Both targets are normalised **by the opening
range** — magnitude is |move| ÷ range — so a wide range mechanically
lowers them and a predictor of width is guaranteed a negative
correlation. They are the denominator effect P819 §6.2 and P820 §1
each caught once, appearing for a third time, and they are recorded
here as artifacts rather than reported as results.
## 6. The engine, and what it says

The SCPE holds, per node, a ridge score model and an isotonic
recalibrator fitted strictly on earlier blocks, and a **skill gate**: a
node whose out-of-sample Brier skill score is at or below zero falls
back to its base rate rather than acting on an ordering it cannot
calibrate.

| node | skill | engine uses |
|---|---|---|
| break | +0.01319 | model |
| hold | +0.04438 | model |
| 0.5R | +0.05516 | model |
| 1R | +0.04140 | model |
| 2R | +0.02179 | model |
| 3R | −0.00914 | **base rate** |

Five of six pass. The gate works, and it caught the one node that
needed catching without being told which.

### 6.1 A correction that changed the answer by half an R

The first version computed each session's realised outcome by
reconstructing it from the cascade — treating any session that failed
a node as a one-R loss. That is wrong: **`hold` is a whipsaw
indicator, not an exit.** Crossing the far edge of the range is one
range width from entry and the stop is one and a half, so a whipsawed
session is still live and can still reach the target.

Reconstructed that way, realised outcomes came out near **−0.5 R per
session** — a loss no actual trade would have taken — and the value
curve looked spectacular because the forecast was ordering an artifact.
Resolving the trade properly instead gives a base win rate of
**0.5013** and realised outcomes between −0.08 and +0.005 R.

The cascade is the descriptive decomposition. The money has to come
from resolving the trade.

### 6.2 The honesty check

Sessions sorted by the engine's **own** expected net R, against what
actually happened:

| decile | n | forecast | **realised** | t |
|---|---|---|---|---|
| 0 (worst) | 6,060 | −0.0765 | **−0.0819** | −6.91 |
| 1 | 6,061 | −0.0527 | −0.0577 | −5.15 |
| 2 | 6,061 | −0.0442 | −0.0399 | −3.69 |
| 3 | 6,061 | −0.0380 | −0.0200 | −1.92 |
| 4 | 6,061 | −0.0327 | −0.0266 | −2.62 |
| 5 | 6,060 | −0.0281 | −0.0322 | −3.19 |
| **6** | 6,061 | −0.0243 | **+0.0049** | +0.48 |
| 7 | 6,061 | −0.0213 | +0.0031 | +0.31 |
| 8 | 6,061 | −0.0189 | −0.0041 | −0.42 |
| 9 (best) | 6,061 | −0.0164 | −0.0152 | −1.66 |

Top minus bottom: **+0.0667 R**.

Read it carefully, because it does two different things.

**The bottom is ordered and it is real.** Decile 0 realises −0.0819 at
t = −6.91 and the first six deciles rise monotonically. The engine
knows which sessions are worst.

**The top is not ordered.** The best realised deciles are 6 and 7, not
9, and the engine's most favourable decile realises −0.0152. So the
forecast is useful for **avoiding** and useless for **selecting** — and
no decile is meaningfully positive. The best cell in the table is
+0.0049 R at t = +0.48.

### 6.3 What the engine actually recommends, on every session

| action | n | mean net R | t |
|---|---|---|---|
| **NO TRADE** | **60,608** | −0.02695 | −8.18 |
| REDUCED / NORMAL / INCREASED / MAXIMUM | **0** | — | — |

**The engine returns NO TRADE on all 60,608 sessions in ten years.**

That is not a bug and it is not a hedge. The arithmetic is explicit:

    expected net R = 2 × P(win) − 1 − cost

With a base win rate of **0.5013** and a measured round-trip cost of
about **0.030 R**, a session needs **P(win) > 0.515** to be worth
taking. The calibrated forecast's sharpness is 0.063 — it moves, but
it almost never moves 1.5 points of probability above the base rate
with enough confidence to clear the bar.

> **The win rate required to cover friction is 51.5%. The base rate is
> 50.1%. The forecast is well calibrated and not sharp enough to
> bridge the gap.**

That single comparison is what twenty-one milestones have been
circling.

---

## 7. Q15 — refutation

**Placebo.** The same pipeline with training targets permuted, and
again with features permuted, on the strongest node:

| | Brier skill |
|---|---|
| **real** | **+0.05516** |
| shuffled targets, 3 draws | −0.0239 to −0.0072 |
| shuffled features, 3 draws | −0.0106 to −0.0074 |

The real skill sits well outside both placebo ranges. **The node
forecasts survive.**

**Leave one year out**, measured on the value curve's decile spread:

| removed | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| spread | +0.069 | +0.056 | +0.075 | +0.065 | +0.063 | +0.066 | +0.061 | +0.069 | +0.063 | +0.073 | +0.053 |

Eleven refits, every one positive, range +0.053 to +0.075. **Stable
through time.**

**Leave one asset class out:**

| removed | spread |
|---|---|
| energy | +0.0886 |
| index | +0.0614 |
| metal | +0.0785 |
| **FX** | **−0.0263** |

**Remove FX and the ordering inverts.** FX is 32,234 of the sessions —
nearly half the panel and all ten of its deepest instruments — and the
engine's ability to rank sessions does not survive its removal. What
looked like a panel-wide result is an FX result that the other three
classes do not contradict strongly enough to notice.

That is the single most important limitation in this milestone, and it
was invisible until the class was held out.
## 8. What the engine is, and what it is for

The brief asked for a live state-conditioned probability engine, and
one exists: `scpe.py`, fitted and validated, returning for any session
a full cascade of calibrated probabilities, an expected excursion, an
execution-adjusted expected net R, and one of five sizes.

Run across ten years it says **NO TRADE** every time.

That makes it sound like a failure and it is not quite one, because
the brief's own framing was that the output is not a signal. Three
things the engine does that a signal cannot:

1. **It states its own competence.** Five nodes have measured skill
   and one does not; the sixth falls back to a base rate
   automatically. Nothing in the previous twenty milestones could say
   which of its own numbers to believe.
2. **It separates "we have no opinion" from "we predict a loss."** The
   bottom decile at −0.082 R, t = −6.91 is knowledge. The top decile
   at −0.015 is an absence of knowledge. Those are different states
   and only the cascade makes them distinguishable.
3. **It gives the exact size of the gap.** Not "the edge is small" —
   **P(win) must exceed 51.5%, the base rate is 50.1%, and the
   calibrated forecast's sharpness is 0.063.** That is a specification
   for what a future finding would have to do.

### 8.1 The answers to the brief's questions

| question | answer |
|---|---|
| **Q0** why does ORB exist | Not as a market mechanism. Its one remaining candidate job — estimating today's volatility — is done **better by the trailing ATR** (+0.457 against +0.324), and adding the range to the ATR makes the forecast worse. |
| **Q1** what states exist | 26 of 30 candidate dimensions move a node past its control. Six the brief names do not exist in this data and are listed. |
| **Q2** do states change probabilities | Yes, by up to 0.25 on a base rate of 0.63 — **and most of that is geometry.** Holding range/ATR fixed, participation and relative volume fall from 6/6 nodes to 0/6. |
| **Q3, Q4** pre-break and at-break state | Sixteen auction-clock variables give **negative** Brier skill at every node and every clock. Information arrives monotonically through the auction and never becomes enough. |
| **Q7** state transitions | Volatility persists at 0.88–0.95 against 0.33 by chance. Discovery efficiency, the one dimension that survives the geometry control, has **zero** persistence. The forecastable states carry no information; the informative state cannot be forecast. |
| **Q8** live Bayesian updating | Built, nine clocks. The probability does evolve and the evolution is measurable; at the end of it the forecast still should not be traded. |
| **Q9** event-tree decomposition | Built. Five of six nodes beat their base rate with the full feature set. P(3R\|2R) > P(2R\|1R) — the tail gets easier once reached. |
| **Q10** volatility vs direction | Volatility expansion is the most knowable aspect measured anywhere in the programme (P820: 11.4% entropy reduction); direction the least (0.02%). |
| **Q12** calibration | ECE 1.0%–4.2% across nodes. Well calibrated and **not sharp** (0.046–0.132), which is why calibration alone is not a result. |
| **Q13, Q14** execution and payout | The engine's own answer: no session clears the friction bar, so there is no payout path to report that is not a fiction. |
| **Q15** refutation | Node skill survives placebos and eleven leave-one-year-out refits. **It does not survive removing FX** — the decile spread inverts to −0.0263. |

### 8.2 The one actionable change

Everything above is a measurement of absence except one thing, and it
came from a mechanism test designed to confirm something else:

> **Scale the stop to the trailing ATR rather than to the opening
> range.** The ATR forecasts the rest of the session at IC +0.457
> against the range's +0.324, it is known before the open rather than
> at 10:00, and adding the range to it costs 0.07 of IC.

That is a change to the sizing denominator, not a new entry rule, a
new indicator or a new pattern — the three things this brief forbids.
It would not make the strategy profitable; it would make the
denominator honest, and §4.2 showed the denominator is doing more work
in this system than anything else.

### 8.3 What P821 got wrong

| defect | caught by | consequence |
|---|---|---|
| **two cascade nodes degenerate** | P = 0.9939 and 0.9961 | "no break" and "survived a retest" were not questions. Both redefined; the repairs are §1.2. |
| **the first repair made the next node degenerate** | P = 0.9991 | requiring 0.5R to "hold" makes asking whether it reached 0.5R not a question. |
| **realised outcome reconstructed from nodes** | −0.5 R per session | treated a whipsaw as an exit when the stop is 1.5 widths away. Fixed by resolving the trade; changed the answer by half an R. |
| **`engine.py` shadowed P818's** | an ImportError on a symbol that does exist | renamed `scpe.py`. P819 lost a run to the same collision over `conditional.py`. |
| **`pkill -f _p821final` killed its own shell** | exit 144, patch never applied | the pattern matched the parent command line, which contained the filename. |
| **the denominator effect, third appearance** | IC −0.158 and −0.267 | targets normalised by the range cannot be regressed on a predictor of the range. Recorded as artifacts in §5.2. |

Three of the six are the same error in different clothes — **a
quantity appearing on both sides of a comparison** — which P819 found
four times and P820 once. It is now the single most reliable source
of false findings in this programme, and the only defence that has
ever worked is noticing that a number is too clean.
