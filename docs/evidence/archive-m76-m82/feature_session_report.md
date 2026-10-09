# EDC-02 — PHASE 3 — Feature x Session

Spearman IC at h=12 inside each session. Every IC is compared to a
**size-matched** permutation ceiling null(n) = 2.739/sqrt(n), because a
smaller cell produces a larger |IC| from noise alone. `x null` is the
multiple of that cell's own ceiling; the pre-registered bar to beat the
unconditional result is **4.5x**.


Bonferroni over 60 tests: alpha=8.33e-04


## session=asia  (n=85,249, ceiling=0.0094)

| feature | Pearson | Spearman | x null | MI(bits) | p | beats uncond |
|---|---|---|---|---|---|---|
| atr | -0.0026 | -0.0038 | 0.4x | 0.02808 | 2.7e-01 |  |
| candle_body | -0.0019 | -0.0025 | 0.3x | 0.00200 | 4.6e-01 |  |
| candle_lower_wick | +0.0011 | +0.0039 | 0.4x | 0.00147 | 2.6e-01 |  |
| candle_return | -0.0055 | -0.0110 | 1.2x | 0.00211 | 1.4e-03 |  |
| candle_upper_wick | +0.0007 | +0.0040 | 0.4x | 0.00127 | 2.5e-01 |  |
| close_price | -0.0144 | -0.0120 | 1.3x | 0.00352 | 4.8e-04 |  |
| distance_from_prev_high | -0.0048 | -0.0110 | 1.2x | 0.00226 | 1.3e-03 |  |
| distance_from_prev_low | -0.0055 | -0.0111 | 1.2x | 0.00226 | 1.2e-03 |  |
| rolling_range | -0.0020 | -0.0057 | 0.6x | 0.02463 | 9.9e-02 |  |
| true_range | -0.0009 | -0.0004 | 0.0x | 0.00441 | 9.0e-01 |  |

## session=new_york  (n=56,418, ceiling=0.0115)

| feature | Pearson | Spearman | x null | MI(bits) | p | beats uncond |
|---|---|---|---|---|---|---|
| atr | -0.0179 | -0.0094 | 0.8x | 0.00781 | 2.6e-02 |  |
| candle_body | -0.0062 | -0.0110 | 1.0x | 0.00142 | 9.2e-03 |  |
| candle_lower_wick | -0.0101 | -0.0084 | 0.7x | 0.00139 | 4.7e-02 |  |
| candle_return | -0.0112 | -0.0265 | 2.3x | 0.00221 | 3.3e-10 |  |
| candle_upper_wick | -0.0040 | -0.0047 | 0.4x | 0.00160 | 2.7e-01 |  |
| close_price | +0.0233 | +0.0254 | 2.2x | 0.00306 | 1.6e-09 |  |
| distance_from_prev_high | -0.0080 | -0.0271 | 2.4x | 0.00249 | 1.2e-10 |  |
| distance_from_prev_low | -0.0172 | -0.0352 | 3.1x | 0.00234 | 5.9e-17 |  |
| rolling_range | -0.0082 | -0.0051 | 0.4x | 0.00499 | 2.2e-01 |  |
| true_range | -0.0099 | -0.0128 | 1.1x | 0.00283 | 2.4e-03 |  |

## session=london  (n=52,752, ceiling=0.0119)

| feature | Pearson | Spearman | x null | MI(bits) | p | beats uncond |
|---|---|---|---|---|---|---|
| atr | -0.0140 | -0.0158 | 1.3x | 0.01051 | 2.9e-04 |  |
| candle_body | -0.0072 | -0.0097 | 0.8x | 0.00136 | 2.6e-02 |  |
| candle_lower_wick | -0.0007 | +0.0019 | 0.2x | 0.00116 | 6.7e-01 |  |
| candle_return | -0.0084 | -0.0150 | 1.3x | 0.00178 | 5.8e-04 |  |
| candle_upper_wick | -0.0043 | -0.0023 | 0.2x | 0.00152 | 6.0e-01 |  |
| close_price | +0.0068 | +0.0028 | 0.2x | 0.00302 | 5.2e-01 |  |
| distance_from_prev_high | -0.0058 | -0.0139 | 1.2x | 0.00208 | 1.4e-03 |  |
| distance_from_prev_low | -0.0094 | -0.0191 | 1.6x | 0.00242 | 1.1e-05 |  |
| rolling_range | -0.0122 | -0.0141 | 1.2x | 0.00711 | 1.2e-03 |  |
| true_range | -0.0079 | -0.0114 | 1.0x | 0.00207 | 8.6e-03 |  |

## session=london_ny_overlap  (n=38,091, ceiling=0.0140)

| feature | Pearson | Spearman | x null | MI(bits) | p | beats uncond |
|---|---|---|---|---|---|---|
| atr | -0.0034 | +0.0011 | 0.1x | 0.04470 | 8.3e-01 |  |
| candle_body | -0.0010 | +0.0085 | 0.6x | 0.00301 | 9.6e-02 |  |
| candle_lower_wick | -0.0067 | -0.0035 | 0.3x | 0.00186 | 4.9e-01 |  |
| candle_return | +0.0053 | -0.0036 | 0.3x | 0.00362 | 4.8e-01 |  |
| candle_upper_wick | -0.0006 | -0.0011 | 0.1x | 0.00219 | 8.3e-01 |  |
| close_price | -0.0133 | -0.0257 | 1.8x | 0.00675 | 5.3e-07 |  |
| distance_from_prev_high | +0.0105 | -0.0076 | 0.5x | 0.00367 | 1.4e-01 |  |
| distance_from_prev_low | +0.0052 | -0.0031 | 0.2x | 0.00278 | 5.4e-01 |  |
| rolling_range | -0.0076 | +0.0049 | 0.3x | 0.03533 | 3.4e-01 |  |
| true_range | -0.0039 | +0.0072 | 0.5x | 0.00452 | 1.6e-01 |  |

## session=none  (n=11,180, ceiling=0.0259)

| feature | Pearson | Spearman | x null | MI(bits) | p | beats uncond |
|---|---|---|---|---|---|---|
| atr | -0.0285 | -0.0028 | 0.1x | 0.03105 | 7.7e-01 |  |
| candle_body | -0.0367 | -0.0189 | 0.7x | 0.00696 | 4.5e-02 |  |
| candle_lower_wick | -0.0115 | -0.0256 | 1.0x | 0.00756 | 6.8e-03 |  |
| candle_return | -0.0128 | -0.0533 | 2.1x | 0.00842 | 1.7e-08 |  |
| candle_upper_wick | -0.0303 | -0.0007 | 0.0x | 0.00696 | 9.4e-01 |  |
| close_price | +0.0272 | +0.0255 | 1.0x | 0.01739 | 7.0e-03 |  |
| distance_from_prev_high | -0.0024 | -0.0514 | 2.0x | 0.00933 | 5.5e-08 |  |
| distance_from_prev_low | -0.0318 | -0.0700 | 2.7x | 0.00973 | 1.2e-13 |  |
| rolling_range | -0.0222 | +0.0109 | 0.4x | 0.02397 | 2.5e-01 |  |
| true_range | -0.0341 | -0.0244 | 0.9x | 0.00804 | 9.9e-03 |  |