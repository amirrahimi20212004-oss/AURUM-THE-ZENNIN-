# EDC-02 — PHASE 4 — Feature x Regime

Spearman IC at h=12 inside each regime. Every IC is compared to a
**size-matched** permutation ceiling null(n) = 2.739/sqrt(n), because a
smaller cell produces a larger |IC| from noise alone. `x null` is the
multiple of that cell's own ceiling; the pre-registered bar to beat the
unconditional result is **4.5x**.


Bonferroni over 96 tests: alpha=5.21e-04


## regime=bull_trend  (n=106,453, ceiling=0.0084)

| feature | Pearson | Spearman | x null | MI(bits) | p | beats uncond |
|---|---|---|---|---|---|---|
| atr | -0.0012 | +0.0083 | 1.0x | 0.01182 | 6.7e-03 |  |
| candle_body | -0.0056 | -0.0017 | 0.2x | 0.00138 | 5.7e-01 |  |
| candle_lower_wick | -0.0045 | +0.0012 | 0.1x | 0.00110 | 7.0e-01 |  |
| candle_return | -0.0022 | -0.0111 | 1.3x | 0.00161 | 2.8e-04 |  |
| candle_upper_wick | -0.0010 | +0.0038 | 0.5x | 0.00095 | 2.2e-01 |  |
| close_price | -0.0093 | -0.0111 | 1.3x | 0.00253 | 2.8e-04 |  |
| distance_from_prev_high | -0.0003 | -0.0172 | 2.0x | 0.00200 | 2.0e-08 |  |
| distance_from_prev_low | -0.0047 | -0.0138 | 1.6x | 0.00146 | 6.8e-06 |  |
| ema_close_1h | -0.0092 | -0.0095 | 1.1x | 0.00215 | 1.9e-03 |  |
| rolling_range | -0.0011 | +0.0102 | 1.2x | 0.01237 | 8.8e-04 |  |
| true_range | -0.0064 | +0.0004 | 0.1x | 0.00201 | 8.9e-01 |  |

## regime=bear_trend  (n=95,817, ceiling=0.0088)

| feature | Pearson | Spearman | x null | MI(bits) | p | beats uncond |
|---|---|---|---|---|---|---|
| atr | -0.0158 | -0.0151 | 1.7x | 0.01763 | 2.8e-06 |  |
| candle_body | -0.0099 | -0.0114 | 1.3x | 0.00278 | 4.2e-04 |  |
| candle_lower_wick | -0.0060 | -0.0025 | 0.3x | 0.00126 | 4.4e-01 |  |
| candle_return | -0.0070 | -0.0130 | 1.5x | 0.00301 | 5.8e-05 |  |
| candle_upper_wick | -0.0101 | -0.0067 | 0.8x | 0.00185 | 3.7e-02 |  |
| close_price | +0.0070 | +0.0111 | 1.3x | 0.00207 | 6.0e-04 |  |
| distance_from_prev_high | -0.0006 | -0.0091 | 1.0x | 0.00251 | 4.8e-03 |  |
| distance_from_prev_low | -0.0102 | -0.0176 | 2.0x | 0.00333 | 5.4e-08 |  |
| ema_close_1h | +0.0070 | +0.0128 | 1.4x | 0.00253 | 7.9e-05 |  |
| rolling_range | -0.0134 | -0.0160 | 1.8x | 0.01644 | 7.7e-07 |  |
| true_range | -0.0141 | -0.0134 | 1.5x | 0.00489 | 3.6e-05 |  |

## regime=balanced_range  (n=15,720, ceiling=0.0218)

| feature | Pearson | Spearman | x null | MI(bits) | p | beats uncond |
|---|---|---|---|---|---|---|
| atr | -0.0121 | -0.0118 | 0.5x | 0.02454 | 1.4e-01 |  |
| candle_body | -0.0039 | -0.0087 | 0.4x | 0.00640 | 2.8e-01 |  |
| candle_lower_wick | -0.0100 | -0.0134 | 0.6x | 0.00652 | 9.3e-02 |  |
| candle_return | +0.0043 | -0.0031 | 0.1x | 0.00543 | 7.0e-01 |  |
| candle_upper_wick | -0.0022 | -0.0012 | 0.1x | 0.00496 | 8.8e-01 |  |
| close_price | +0.0241 | +0.0253 | 1.2x | 0.00989 | 1.5e-03 |  |
| distance_from_prev_high | +0.0061 | -0.0022 | 0.1x | 0.00469 | 7.8e-01 |  |
| distance_from_prev_low | +0.0025 | -0.0112 | 0.5x | 0.00792 | 1.6e-01 |  |
| ema_close_1h | +0.0241 | +0.0251 | 1.2x | 0.00976 | 1.6e-03 |  |
| rolling_range | -0.0121 | -0.0058 | 0.3x | 0.02605 | 4.7e-01 |  |
| true_range | -0.0082 | -0.0156 | 0.7x | 0.00821 | 5.0e-02 |  |

## regime=transition  (n=14,933, ceiling=0.0224)

| feature | Pearson | Spearman | x null | MI(bits) | p | beats uncond |
|---|---|---|---|---|---|---|
| atr | -0.0102 | -0.0064 | 0.3x | 0.02107 | 4.4e-01 |  |
| candle_body | -0.0042 | +0.0026 | 0.1x | 0.00499 | 7.5e-01 |  |
| candle_lower_wick | -0.0044 | -0.0010 | 0.0x | 0.00526 | 9.0e-01 |  |
| candle_return | -0.0042 | -0.0290 | 1.3x | 0.00648 | 4.0e-04 |  |
| candle_upper_wick | +0.0009 | +0.0001 | 0.0x | 0.00382 | 9.9e-01 |  |
| close_price | -0.0001 | -0.0030 | 0.1x | 0.00475 | 7.1e-01 |  |
| distance_from_prev_high | -0.0039 | -0.0294 | 1.3x | 0.00618 | 3.2e-04 |  |
| distance_from_prev_low | -0.0110 | -0.0339 | 1.5x | 0.00624 | 3.4e-05 |  |
| ema_close_1h | +0.0009 | -0.0010 | 0.0x | 0.00421 | 9.0e-01 |  |
| rolling_range | -0.0091 | -0.0083 | 0.4x | 0.01886 | 3.1e-01 |  |
| true_range | -0.0048 | +0.0004 | 0.0x | 0.00328 | 9.6e-01 |  |

## regime=uncertain  (n=7,190, ceiling=0.0323)

| feature | Pearson | Spearman | x null | MI(bits) | p | beats uncond |
|---|---|---|---|---|---|---|
| atr | -0.0334 | -0.0207 | 0.6x | 0.04577 | 8.0e-02 |  |
| candle_body | -0.0172 | -0.0165 | 0.5x | 0.00777 | 1.6e-01 |  |
| candle_lower_wick | -0.0239 | -0.0168 | 0.5x | 0.01038 | 1.6e-01 |  |
| candle_return | -0.0102 | -0.0313 | 1.0x | 0.01120 | 8.0e-03 |  |
| candle_upper_wick | -0.0146 | -0.0110 | 0.3x | 0.00956 | 3.5e-01 |  |
| close_price | -0.0539 | -0.0961 | 3.0x | 0.02930 | 3.0e-16 |  |
| distance_from_prev_high | +0.0014 | -0.0161 | 0.5x | 0.01426 | 1.7e-01 |  |
| distance_from_prev_low | -0.0222 | -0.0401 | 1.2x | 0.01084 | 6.7e-04 |  |
| rolling_range | -0.0048 | -0.0088 | 0.3x | 0.04663 | 4.6e-01 |  |
| true_range | -0.0281 | -0.0198 | 0.6x | 0.01440 | 9.3e-02 |  |

## regime=bull_expansion  (n=1,448, ceiling=0.0720)

| feature | Pearson | Spearman | x null | MI(bits) | p | beats uncond |
|---|---|---|---|---|---|---|
| atr | -0.0443 | -0.0263 | 0.4x | 0.04278 | 3.2e-01 |  |
| candle_body | -0.0201 | -0.0261 | 0.4x | 0.03554 | 3.2e-01 |  |
| candle_lower_wick | -0.0145 | -0.0079 | 0.1x | 0.03535 | 7.6e-01 |  |
| candle_return | -0.0203 | -0.0500 | 0.7x | 0.04998 | 5.7e-02 |  |
| candle_upper_wick | +0.0080 | +0.0044 | 0.1x | 0.03921 | 8.7e-01 |  |
| close_price | +0.0076 | -0.0197 | 0.3x | 0.04851 | 4.5e-01 |  |
| distance_from_prev_high | -0.0004 | -0.0263 | 0.4x | 0.04983 | 3.2e-01 |  |
| distance_from_prev_low | -0.0231 | -0.0444 | 0.6x | 0.04404 | 9.2e-02 |  |
| ema_close_1h | +0.0107 | -0.0137 | 0.2x | 0.05859 | 6.0e-01 |  |
| rolling_range | -0.0340 | -0.0236 | 0.3x | 0.06322 | 3.7e-01 |  |
| true_range | -0.0167 | -0.0279 | 0.4x | 0.03609 | 2.9e-01 |  |

## regime=bear_expansion  (n=1,318, ceiling=0.0755)

| feature | Pearson | Spearman | x null | MI(bits) | p | beats uncond |
|---|---|---|---|---|---|---|
| atr | +0.0247 | +0.0373 | 0.5x | 0.05545 | 1.8e-01 |  |
| candle_body | +0.0294 | +0.0414 | 0.5x | 0.03747 | 1.3e-01 |  |
| candle_lower_wick | +0.0243 | +0.0059 | 0.1x | 0.03793 | 8.3e-01 |  |
| candle_return | -0.0041 | -0.0197 | 0.3x | 0.04175 | 4.7e-01 |  |
| candle_upper_wick | -0.0162 | +0.0171 | 0.2x | 0.04452 | 5.4e-01 |  |
| close_price | +0.0132 | -0.0447 | 0.6x | 0.06124 | 1.0e-01 |  |
| distance_from_prev_high | -0.0041 | -0.0395 | 0.5x | 0.05040 | 1.5e-01 |  |
| distance_from_prev_low | +0.0141 | -0.0168 | 0.2x | 0.03877 | 5.4e-01 |  |
| ema_close_1h | +0.0111 | -0.0422 | 0.6x | 0.07670 | 1.3e-01 |  |
| rolling_range | +0.0264 | +0.0304 | 0.4x | 0.06014 | 2.7e-01 |  |
| true_range | +0.0250 | +0.0415 | 0.5x | 0.04746 | 1.3e-01 |  |

## regime=compression  (n=811, ceiling=0.0962)

| feature | Pearson | Spearman | x null | MI(bits) | p | beats uncond |
|---|---|---|---|---|---|---|
| atr | +0.0231 | +0.0496 | 0.5x | 0.14777 | 1.6e-01 |  |
| candle_body | -0.0236 | +0.0064 | 0.1x | 0.05553 | 8.6e-01 |  |
| candle_lower_wick | +0.0333 | +0.0538 | 0.6x | 0.09469 | 1.3e-01 |  |
| candle_return | +0.0132 | -0.0061 | 0.1x | 0.08843 | 8.6e-01 |  |
| candle_upper_wick | +0.0151 | +0.0106 | 0.1x | 0.08336 | 7.6e-01 |  |
| close_price | +0.1169 | -0.1099 | 1.1x | 0.14767 | 1.7e-03 |  |
| distance_from_prev_high | +0.0157 | -0.0226 | 0.2x | 0.08791 | 5.2e-01 |  |
| distance_from_prev_low | +0.0263 | +0.0157 | 0.2x | 0.11065 | 6.6e-01 |  |
| ema_close_1h | +0.1170 | -0.1085 | 1.1x | 0.15819 | 2.0e-03 |  |
| rolling_range | +0.0016 | +0.0240 | 0.2x | 0.13734 | 5.0e-01 |  |
| true_range | +0.0075 | +0.0202 | 0.2x | 0.09697 | 5.7e-01 |  |