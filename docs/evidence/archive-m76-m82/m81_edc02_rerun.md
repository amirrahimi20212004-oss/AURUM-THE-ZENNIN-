# M81 PHASE 5 — EDC-02 RE-RUN ON CLEAN LABELS

Methodology unchanged: size-matched null calibration, conditional IC, Bonferroni.

## Size-matched null

Recalibrated on clean labels: **null(n) = 2.888/sqrt(n)** (contaminated: 2.739).
130 conditional cells tested, Bonferroni alpha = 3.85e-04.

## Unconditional reference collapses

| | contaminated | clean |
|---|---|---|
| best h=12 \|IC\| | 0.0182 | 0.0112 |
| x size-matched ceiling | **3.27x** | **1.92x** |

## Top conditional cells (clean)

| condition | feature | n | IC | x null | p |
|---|---|---|---|---|---|
| regime=uncertain | close_price | 7,190 | -0.0942 | 2.77x | 1.1e-15 |
| session=new_york | distance_from_prev_low | 56,411 | -0.0286 | 2.35x | 1.0e-11 |
| session=new_york | close_price | 56,411 | +0.0269 | 2.21x | 1.8e-10 |
| regime=bear_trend | rolling_range | 95,814 | -0.0178 | 1.90x | 3.9e-08 |
| session=none | distance_from_prev_low | 11,180 | -0.0502 | 1.84x | 1.1e-07 |

**Cells beating the pre-registered 4.5x bar: 0.** Unchanged from EDC-02.
`regime=uncertain x close_price` remains the top cell and remains the artifact
M80 killed on concentration grounds (100% of its states in 2021, 76% in one
month).

## Expectancy: the split that matters

| bucket | contaminated delta | clean delta | change |
|---|---|---|---|
| **session=new_york** | +0.0812 | **+0.0809** | **-0.4%** |
| session=london | - | -0.0339 | - |
| session=asia | - | -0.0068 | - |
| **regime=uncertain** | -0.3232 | **-0.0678** | **-79%** |
| **regime=balanced_range** | -0.1025 | -0.0312 | **-70%** |
| **regime=bear_expansion** | +0.3363 | **-0.1811** | **SIGN REVERSED** |

Session expectancy is untouched. Regime expectancy collapses or reverses.

**This is predicted, not surprising.** `session_id` is computed from
`close_time` alone -- it touches no price, so it could never have been
contaminated. Every regime input (`close_price`, `atr`, `true_range`,
`rolling_range`, `ema_close_1h`) is price-derived and six of them carry C_t, so
conditioning on regime was conditioning on a function of the very price the
label was anchored to.
