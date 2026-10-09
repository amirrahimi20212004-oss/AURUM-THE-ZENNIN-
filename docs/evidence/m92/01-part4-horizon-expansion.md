# M92 Part 4 — Horizon Expansion and the Decay-Rate Question

**The question, from the brief:**

> Does the required significance ceiling decay faster than the observed
> predictive decay?

**The answer: no — and not narrowly.** The ceiling does not decay at all. It
*rises* with horizon, while the effect falls. Long horizons are worse on both
axes at once.

Reproduce: `apps/core/scripts/research/m92/horizon_expansion.py`, run in both
modes against the M81 contamination-free corpus (243,676 states, XAU/USD 5m,
2021-01 → 2024-07).

---

## 1. Method

The subject is M83's surviving relationship, `distance_from_prev_low`. Labels
use the M81 convention — the outcome is anchored at `C_{t+1}`, which no feature
computed at `t` touches — and **raw** price moves, not ATR-normalised ones,
because the ATR denominator inverts every volatility-correlated relationship
(`data_quality/known_failures.yaml` KF-002).

`StateSampler` now takes an explicit horizon set, so 144, 288 and 720 use the
same infrastructure as the M79 set rather than a parallel implementation.

The ceiling is the 95th percentile of |IC| under block permutation with
block = h, 100 draws. It is the level at which block-permuted data — data with
the effect destroyed but the autocorrelation kept — routinely produces a
correlation this large by chance.

### Two definitions of "h bars forward", because they answer different questions

| Mode | Rule | What it measures |
|---|---|---|
| **strict** | the h-bar window must be gap-free (`ts[i+h] − ts[i] == h × 300s`) | uniform sampling, no session break inside the window |
| **calendar** | h bars forward in corpus order, spanning breaks | what a position actually experiences — you hold through the break |

**A structural finding falls out of the strict mode: h ≥ 288 is unmeasurable.**
288 five-minute bars is 24 hours, and XAU/USD has a ~65-minute daily break, so
**no 24-hour window in the entire corpus is gap-free** — n = 0, not a small
sample. Anything at or beyond a one-day horizon on 5m candles necessarily spans
a session break, and must be measured in calendar mode or not at all.

---

## 2. Results — strict

| h | horizon | n | IC | ceiling | **ratio** | MI (bits) |
|---|---|---|---|---|---|---|
| 1 | 5 min | 242,776 | −0.00905 | 0.00390 | **2.318** | 0.04214 |
| 3 | 15 min | 240,978 | −0.01260 | 0.00470 | **2.684** | 0.03673 |
| 6 | 30 min | 238,281 | −0.00981 | 0.00443 | **2.216** | 0.03359 |
| 12 | 1 h | 232,892 | −0.00806 | 0.00569 | **1.415** | 0.02777 |
| 24 | 2 h | 222,155 | −0.00600 | 0.00566 | **1.061** | 0.01989 |
| 72 | 6 h | 179,243 | −0.00364 | 0.00928 | **0.393** | 0.01069 |
| 144 | 12 h | 115,028 | −0.00769 | 0.01025 | **0.750** | 0.00621 |
| 288 | 24 h | **0** | — | — | — | — |
| 720 | 60 h | **0** | — | — | — | — |

## 3. Results — calendar

| h | median elapsed | n | IC | ceiling | **ratio** | MI (bits) |
|---|---|---|---|---|---|---|
| 1 | 5 min | 243,674 | −0.00932 | 0.00414 | **2.253** | 0.04192 |
| 3 | 15 min | 243,672 | −0.01359 | 0.00384 | **3.538** | 0.03691 |
| 6 | 30 min | 243,669 | −0.01182 | 0.00471 | **2.510** | 0.03458 |
| 12 | 1 h | 243,663 | −0.01035 | 0.00554 | **1.867** | 0.02992 |
| 24 | 2 h | 243,651 | −0.00975 | 0.00627 | **1.555** | 0.02347 |
| 72 | 6 h | 243,603 | −0.00564 | 0.00686 | **0.822** | 0.01164 |
| 144 | 13 h | 243,531 | −0.00280 | 0.00904 | **0.309** | 0.00393 |
| 288 | 25 h | 243,387 | −0.00404 | 0.00925 | **0.436** | 0.00270 |
| 720 | 110 h | 242,955 | −0.00328 | 0.01328 | **0.247** | 0.00187 |

**An incidental validation.** The calendar h=3 reading is **−0.01359**. M83
reported **−0.01359** for the same feature. This is an independent
reimplementation, reading the corpus rather than M83's code, and it lands on
the same five decimal places. The measurement pipeline reproduces.

---

## 4. The decay rates

Both series fitted as power laws in h (`log y = a + b log h`):

| | observed exponent | ceiling exponent | ceiling falls faster? |
|---|---|---|---|
| strict | **−0.1501** (r² 0.44) | **+0.2007** (r² 0.91) | **NO** |
| calendar | **−0.2340** (r² 0.75) | **+0.1820** (r² 0.94) | **NO** |

And for every other feature tested — `distance_from_prev_high`,
`candle_return`, `atr`, `true_range`, `rolling_range` — the answer is the same:
**NO**, in both modes, 12 of 12 cells.

The ceiling's positive exponent is the substance of the result. The
block-permutation null does not shrink as the horizon grows; it **grows**,
because longer blocks preserve more autocorrelation and so produce larger
chance correlations. Meanwhile the effect decays. The two curves move apart.

**Crossover.** In calendar mode the ratio passes below 1.0 between h=24 (1.555)
and h=72 (0.822). From six hours onward the effect is **below its own noise
floor**: block-permuted data with the relationship destroyed routinely produces
a larger correlation than the real data does.

---

## 5. Pre-registered expectation — confirmed

`00-preregistration.md` §4 recorded, before the measurement:

> M92 expects the ratio at h=144, 288 and 720 to sit **at or below 1.0**. If
> instead the ratio rises above ~1.3 at any new horizon, that contradicts M84's
> finding and is the single most important result in M92.

Measured: **0.309, 0.436, 0.247** (calendar); **0.750** at h=144 and
unmeasurable beyond (strict). Every new horizon is at or below 1.0. The
expectation holds and the contradiction did not occur.

This also strengthens M84, which measured 1.05× at h=72 against an
ATR-normalised label. On raw returns the same horizon reads **0.822**.

---

## 6. What this settles

**Longer horizons are not the way out.** The friction arithmetic makes them
look attractive — required IC falls sharply with horizon, which is why M84
called option C the one "that looks most attractive from the friction table
alone". Part 4 measures the other half of that trade and finds the measurement
problem worsens faster than the economics improve.

There is no horizon at which the effect is both **measurable** (above its
permutation ceiling) and **affordable** (above measured friction). Below six
hours it is measurable and unaffordable; beyond six hours it is neither.

**Consequence for the invariance matrix:** `distance_from_prev_low` and its two
degenerate siblings **FAIL** the horizon branch at h ≥ 72 and are archived under
KR-2. The finding's own noise floor overtakes it.

## 7. What this does not say

- Nothing about whether some *other* effect might survive at long horizons.
  This is one relationship on one instrument.
- MI at long horizons is small but non-zero (0.00187 bits at h=720). That is
  not evidence of a usable effect; MI has no permutation null attached here and
  the IC ratio is 0.247.
- Neither mode is "correct". Strict answers a sampling question and calendar
  answers a holding question. They agree on the direction of both decay rates,
  which is the result.
