# Statistical Validation

All numbers in this document are rendered by `src/report.py` from `results/*.json`; none was typed by hand.

## 1. Protocol (preregistered, commit `2066bcc`, before any result existed)

* Chronological splits: **DEV** 2017-04-03 → 2021-12-31 (991 tradeable sessions), **VAL** 2022-01-01 → 2023-12-31
  (428), **HOLDOUT** 2024-01-01 → 2026-11-06 (617, **unopened**).
* No parameter was fitted. Each ambiguous rule is a separate hypothesis; every hypothesis has fixed parameters.
* Look-ahead controls: bars are used only after their close; entries are at the next bar's open; 15m pivots count only
  once confirmed by three closed bars; prior-day profiles use the previous session only; the 20-session range median
  is lagged one session; consolidation levels freeze at the 5m close before the sweep bar.
* Warm-start contamination: indicators that need history (20-session median range, 15m swing pivots) start from the
  first data bar in 2017-04. Sessions without a 20-session history are not tradeable, and no state carries from DEV
  into VAL beyond those causal rolling windows.
* Uncertainty: day-block bootstrap (2,000 resamples of sessions) for mean R; Wilson intervals for P(+1R first).
* Controls: 200 replications each of C-rand (same session, random time and direction) and C-time (same clock time
  and direction, random other session in the same split), with exits and costs identical to the strategy. The
  p-value is the one-sided normal tail of the strategy mean against the replication-mean distribution
  (the empirical rank p-value is also stored in `main_results.json`).
* Multiple testing: Holm over the 9 testable FA/FB hypotheses (main) and over all 18 tests once N1 was added.

## 2. Main families — DEV

| ID | n | sessions | mean net R [95% CI] | P(+1R first) [95% CI] | C-rand mean | C-time mean | p vs C-rand | p vs C-time |
|---|---|---|---|---|---|---|---|---|
| A1 | 344 | 306 | -0.060 [-0.174, 0.060] | 0.490 [0.435, 0.546] | -0.022 | -0.022 | 0.751 | 0.763 |
| A2 | 491 | 471 | -0.096 [-0.184, -0.006] | 0.461 [0.412, 0.511] | -0.037 | -0.019 | 0.919 | 0.957 |
| A3 | 400 | 391 | -0.003 [-0.105, 0.100] | 0.502 [0.448, 0.555] | -0.038 | -0.027 | 0.243 | 0.320 |
| A4 | 1126 | 842 | -0.011 [-0.071, 0.052] | 0.513 [0.483, 0.544] | -0.024 | -0.034 | 0.328 | 0.233 |
| B-A | 2723 | 988 | -0.132 [-0.172, -0.092] | 0.459 [0.440, 0.478] | -0.062 | -0.063 | 1.000 | 1.000 |
| B-B | 713 | 460 | -0.102 [-0.175, -0.026] | 0.472 [0.435, 0.510] | -0.064 | -0.059 | 0.821 | 0.865 |
| B-Bt | 760 | 488 | -0.107 [-0.179, -0.040] | 0.471 [0.435, 0.507] | -0.059 | -0.053 | 0.919 | 0.925 |
| B-E | 292 | 215 | -0.213 [-0.317, -0.100] | 0.422 [0.366, 0.480] | -0.065 | -0.065 | 0.989 | 0.992 |
| B-F | 137 | 123 | -0.319 [-0.471, -0.156] | 0.375 [0.296, 0.461] | -0.054 | -0.069 | 0.999 | 0.997 |

## 3. Main families — VAL

| ID | n | sessions | mean net R [95% CI] | P(+1R first) [95% CI] | C-rand mean | C-time mean | p vs C-rand | p vs C-time |
|---|---|---|---|---|---|---|---|---|
| A1 | 165 | 138 | -0.071 [-0.227, 0.110] | 0.485 [0.410, 0.561] | -0.023 | -0.036 | 0.711 | 0.669 |
| A2 | 241 | 226 | -0.010 [-0.151, 0.138] | 0.510 [0.447, 0.573] | -0.039 | -0.030 | 0.339 | 0.394 |
| A3 | 204 | 197 | -0.094 [-0.239, 0.071] | 0.453 [0.386, 0.522] | -0.032 | -0.021 | 0.790 | 0.833 |
| A4 | 562 | 372 | -0.061 [-0.145, 0.041] | 0.484 [0.443, 0.525] | -0.037 | -0.033 | 0.702 | 0.719 |
| B-A | 1265 | 428 | -0.077 [-0.141, -0.014] | 0.490 [0.463, 0.518] | -0.073 | -0.083 | 0.550 | 0.425 |
| B-B | 171 | 125 | -0.133 [-0.292, 0.043] | 0.480 [0.406, 0.554] | -0.049 | -0.077 | 0.819 | 0.734 |
| B-Bt | 175 | 132 | -0.097 [-0.253, 0.059] | 0.486 [0.413, 0.559] | -0.063 | -0.065 | 0.646 | 0.647 |
| B-E | 136 | 98 | -0.070 [-0.276, 0.125] | 0.485 [0.403, 0.569] | -0.077 | -0.079 | 0.470 | 0.462 |
| B-F | 30 | 26 | 0.068 [-0.289, 0.437] | 0.600 [0.423, 0.754] | -0.053 | -0.080 | 0.267 | 0.248 |

## 4. Gates

| ID | G1 DEV mean>0 | G2 supported | G3 robust OOS | Holm p DEV | Holm p VAL |
|---|---|---|---|---|---|
| A1 | FAIL | FAIL | FAIL | 1.000 | 1.000 |
| A2 | FAIL | FAIL | FAIL | 1.000 | 1.000 |
| A3 | FAIL | FAIL | FAIL | 1.000 | 1.000 |
| A4 | FAIL | FAIL | FAIL | 1.000 | 1.000 |
| B-A | FAIL | FAIL | FAIL | 1.000 | 1.000 |
| B-B | FAIL | FAIL | FAIL | 1.000 | 1.000 |
| B-Bt | FAIL | FAIL | FAIL | 1.000 | 1.000 |
| B-E | FAIL | FAIL | FAIL | 1.000 | 1.000 |
| B-F | FAIL | FAIL | FAIL | 1.000 | 1.000 |

**The holdout was not opened.** `src/holdout.py` refuses to evaluate it for any hypothesis that failed G3, and none
passed G1.

## 5. Do Model B's filters add value beyond their own base signal? (signal-level, every base signal simulated independently)

| Split | Filter | signals with / without | mean R with | mean R without | difference [95% CI] |
|---|---|---|---|---|---|
| DEV | B-B | 976 / 5180 | -0.108 | -0.130 | 0.023 [-0.048, 0.106] |
| DEV | B-Bt | 1054 / 5102 | -0.104 | -0.131 | 0.028 [-0.042, 0.101] |
| DEV | B-E | 313 / 5843 | -0.202 | -0.123 | -0.080 [-0.199, 0.038] |
| DEV | B-F | 153 / 6003 | -0.315 | -0.122 | -0.193 [-0.358, -0.029] |
| VAL | B-B | 176 / 2454 | -0.128 | -0.125 | -0.002 [-0.157, 0.172] |
| VAL | B-Bt | 176 / 2454 | -0.093 | -0.128 | 0.035 [-0.128, 0.207] |
| VAL | B-E | 136 / 2494 | -0.070 | -0.129 | 0.059 [-0.130, 0.264] |
| VAL | B-F | 30 / 2600 | 0.068 | -0.128 | 0.195 [-0.145, 0.548] |

No filter has a difference whose confidence interval excludes zero in a favourable direction in either split. The
only interval excluding zero is B-F on DEV, and it is **harmful** (−0.19R). B-F's +0.20R on VAL rests on 30 signals
with an interval of [−0.15, +0.55].

## 6. Phase 8 cycle 1 — N1, price-scaled (trader-era) geometry

Motivation: a fixed 25-point stop was ~0.42% of price in 2017 and ~0.17% in 2023 (`results/regime.json`), so DEV/VAL
test a wider relative bracket than the trader uses at NQ ≈ 25,000. N1 rescales stop, target and profile tolerance by
the prior close / 25,000 and keeps everything else unchanged. It was preregistered and committed before it was run.

| ID | n | sessions | mean net R [95% CI] | P(+1R first) [95% CI] | C-rand mean | C-time mean | p vs C-rand | p vs C-time |
|---|---|---|---|---|---|---|---|---|
| N1-A1 | 366 | 306 | -0.195 [-0.311, -0.075] | 0.434 [0.385, 0.486] | -0.087 | -0.110 | 0.969 | 0.926 |
| N1-A2 | 494 | 471 | -0.071 [-0.168, 0.026] | 0.504 [0.460, 0.548] | -0.120 | -0.106 | 0.165 | 0.245 |
| N1-A3 | 400 | 391 | -0.067 [-0.179, 0.044] | 0.497 [0.449, 0.546] | -0.103 | -0.118 | 0.263 | 0.169 |
| N1-A4 | 1272 | 842 | -0.101 [-0.164, -0.038] | 0.477 [0.450, 0.505] | -0.101 | -0.109 | 0.506 | 0.398 |
| N1-B-A | 2915 | 988 | -0.339 [-0.382, -0.298] | 0.399 [0.381, 0.417] | -0.220 | -0.240 | 1.000 | 1.000 |
| N1-B-B | 316 | 247 | -0.253 [-0.375, -0.131] | 0.440 [0.386, 0.495] | -0.211 | -0.229 | 0.736 | 0.646 |
| N1-B-Bt | 345 | 263 | -0.261 [-0.373, -0.145] | 0.441 [0.389, 0.493] | -0.198 | -0.219 | 0.860 | 0.741 |
| N1-B-E | 308 | 215 | -0.290 [-0.399, -0.168] | 0.432 [0.378, 0.488] | -0.212 | -0.229 | 0.877 | 0.822 |
| N1-B-F | 50 | 47 | -0.544 [-0.791, -0.298] | 0.320 [0.208, 0.458] | -0.214 | -0.258 | 0.974 | 0.967 |

| ID | n | sessions | mean net R [95% CI] | P(+1R first) [95% CI] | C-rand mean | C-time mean | p vs C-rand | p vs C-time |
|---|---|---|---|---|---|---|---|---|
| N1-A1 | 170 | 138 | -0.091 [-0.249, 0.085] | 0.471 [0.397, 0.545] | -0.061 | -0.065 | 0.635 | 0.611 |
| N1-A2 | 241 | 226 | -0.150 [-0.290, -0.001] | 0.442 [0.380, 0.505] | -0.067 | -0.073 | 0.894 | 0.843 |
| N1-A3 | 204 | 197 | -0.097 [-0.257, 0.061] | 0.441 [0.375, 0.510] | -0.064 | -0.071 | 0.668 | 0.630 |
| N1-A4 | 577 | 372 | -0.066 [-0.152, 0.028] | 0.492 [0.452, 0.533] | -0.058 | -0.065 | 0.565 | 0.502 |
| N1-B-A | 1267 | 428 | -0.181 [-0.255, -0.102] | 0.433 [0.406, 0.461] | -0.168 | -0.214 | 0.640 | 0.149 |
| N1-B-B | 100 | 82 | -0.070 [-0.316, 0.221] | 0.490 [0.394, 0.587] | -0.132 | -0.186 | 0.324 | 0.159 |
| N1-B-Bt | 95 | 82 | -0.209 [-0.450, 0.080] | 0.442 [0.346, 0.542] | -0.127 | -0.171 | 0.758 | 0.628 |
| N1-B-E | 136 | 98 | -0.141 [-0.379, 0.160] | 0.426 [0.346, 0.510] | -0.178 | -0.200 | 0.368 | 0.285 |
| N1-B-F | 15 | 14 | 0.414 [-0.344, 1.319] | 0.600 [0.357, 0.802] | -0.125 | -0.119 | 0.067 | 0.058 |

| ID | G1 DEV mean>0 | G2 supported | G3 robust OOS | Holm p DEV | Holm p VAL |
|---|---|---|---|---|---|
| N1-A1 | FAIL | FAIL | FAIL | 1.000 | 1.000 |
| N1-A2 | FAIL | FAIL | FAIL | 1.000 | 1.000 |
| N1-A3 | FAIL | FAIL | FAIL | 1.000 | 1.000 |
| N1-A4 | FAIL | FAIL | FAIL | 1.000 | 1.000 |
| N1-B-A | FAIL | FAIL | FAIL | 1.000 | 1.000 |
| N1-B-B | FAIL | FAIL | FAIL | 1.000 | 1.000 |
| N1-B-Bt | FAIL | FAIL | FAIL | 1.000 | 1.000 |
| N1-B-E | FAIL | FAIL | FAIL | 1.000 | 1.000 |
| N1-B-F | FAIL | FAIL | FAIL | 1.000 | 1.000 |

N1 fails G1 for every hypothesis. With trader-era geometry the costs (1 tick in, 1 tick out, $4.50) become a larger
fraction of R: random-entry controls lose −0.06 to −0.26R per trade, and the signals do not separate from them.

## 7. Regime analysis (DEV+VAL, `results/regime.json`)

* By calendar year, the share of positive years is 14–29% for Model A and 0–14% for Model B (G3 requires ≥60%).
* By prior-20-session volatility tercile, A1 runs from −0.19R (low volatility) to +0.02R (high volatility). That is
  descriptive only; it was not a preregistered hypothesis, and a +0.02R high-volatility subset is not an edge.

## 8. The four outcome levels, kept separate

| Level | Model A | Model B |
|---|---|---|
| Positive backtest expectancy (DEV, base costs) | **No** (best: A3 −0.003R) | **No** (best: B-B −0.10R) |
| Statistically supported expectancy (G2) | No | No |
| Robust out-of-sample expectancy (G3) | No | No |
| Positive prop-firm lifecycle EV | Not established — see PROP_FIRM_LIFECYCLE_RESULTS.md (below the random-entry baseline) | Not evaluated (no edge to carry into funded trading) |

## 9. Power: what these samples could have detected

With ~350–1,100 Model A trades in DEV and an R standard deviation of ~1, the 95% half-width is ≈0.06–0.11R. An edge
of ≈+0.15R or more in A1 would very likely have been visible. Smaller edges (≤0.05R) cannot be excluded, but even at
zero cost the best point estimate is +0.025R, which is too small to survive real costs.
