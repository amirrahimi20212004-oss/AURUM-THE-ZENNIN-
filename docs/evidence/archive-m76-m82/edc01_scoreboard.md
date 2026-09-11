# EDC-01 PHASE 6 — Discovery Scoreboard

284 candidate relationships scored: pooled feature x horizon, regime and
session buckets x horizon, and feature IC conditioned inside each regime/session
at h=12.


## Scoring formula (fixed before ranking)

```
score = min(5, effect / null_ceiling)      # multiples of the Phase-5 permutation null
        x significant(p < Bonferroni alpha)   # 0 or 1
        x min(1, log10(n)/log10(50000))       # sample-size credit, saturating
        x (0.5 + 0.5 x year_sign_stability)   # halves an unstable relationship
```


null ceiling (Phase 5, worst of 40 permutations) = 0.0071
Bonferroni alpha = 7.576e-04


## Top 100

| # | what predicts | under what conditions | n | effect | signed | x null | stable | p | score |
|---|---|---|---|---|---|---|---|---|---|
| 1 | candle_return | pooled, h=1 | 243,690 | 0.0318 | -0.0318 | 4.5x | 100% | 1.5e-55 | 4.468 |
| 2 | distance_from_prev_low | pooled, h=1 | 243,690 | 0.0296 | -0.0296 | 4.2x | 100% | 2.6e-48 | 4.156 |
| 3 | distance_from_prev_high | pooled, h=1 | 243,690 | 0.0292 | -0.0292 | 4.1x | 100% | 3.3e-47 | 4.107 |
| 4 | regime=uncertain | h=24 | 6,253 | 0.1243 | -0.5276 | 5.0x | 100% | 7.4e-18 | 4.039 |
| 5 | distance_from_prev_high | pooled, h=3 | 243,690 | 0.0276 | -0.0276 | 3.9x | 100% | 2.6e-42 | 3.880 |
| 6 | distance_from_prev_low | pooled, h=3 | 243,690 | 0.0262 | -0.0262 | 3.7x | 100% | 2.8e-38 | 3.682 |
| 7 | candle_return | pooled, h=3 | 243,690 | 0.0258 | -0.0258 | 3.6x | 100% | 3.5e-37 | 3.626 |
| 8 | distance_from_prev_low | pooled, h=6 | 243,690 | 0.0231 | -0.0231 | 3.2x | 100% | 5.1e-30 | 3.240 |
| 9 | distance_from_prev_high | pooled, h=6 | 243,690 | 0.0222 | -0.0222 | 3.1x | 100% | 5.7e-28 | 3.120 |
| 10 | session=new_york | h=72 | 56,418 | 0.0410 | +0.3182 | 5.0x | 25% | 2.4e-41 | 3.103 |
| 11 | regime=uncertain | h=12 | 6,253 | 0.1137 | -0.3232 | 4.6x | 67% | 2.2e-17 | 3.088 |
| 12 | candle_return | pooled, h=6 | 243,690 | 0.0208 | -0.0208 | 2.9x | 100% | 1.1e-24 | 2.918 |
| 13 | distance_from_prev_low | pooled, h=12 | 243,690 | 0.0182 | -0.0182 | 2.6x | 100% | 3.0e-19 | 2.553 |
| 14 | distance_from_prev_low | session=new_york, h=12 | 56,418 | 0.0352 | -0.0352 | 4.9x | 0% | 5.9e-17 | 2.474 |
| 15 | regime=uncertain | h=6 | 6,253 | 0.0757 | -0.1470 | 3.1x | 100% | 1.6e-09 | 2.468 |
| 16 | close_price | regime=bear_trend, h=12 | 35,276 | 0.0363 | -0.0363 | 5.1x | 0% | 8.8e-12 | 2.419 |
| 17 | distance_from_prev_low | pooled, h=24 | 243,690 | 0.0169 | -0.0169 | 2.4x | 100% | 6.4e-17 | 2.379 |
| 18 | regime=bear_trend | h=72 | 35,276 | 0.0253 | -0.1966 | 2.4x | 100% | 2.1e-07 | 2.348 |
| 19 | session=new_york | h=6 | 56,418 | 0.0187 | +0.0364 | 2.3x | 100% | 4.5e-08 | 2.271 |
| 20 | candle_return | session=none, h=12 | 11,180 | 0.0533 | -0.0533 | 7.5x | 0% | 1.7e-08 | 2.154 |
| 21 | distance_from_prev_high | session=none, h=12 | 11,180 | 0.0514 | -0.0514 | 7.2x | 0% | 5.5e-08 | 2.154 |
| 22 | distance_from_prev_low | session=none, h=12 | 11,180 | 0.0700 | -0.0700 | 9.8x | 0% | 1.2e-13 | 2.154 |
| 23 | distance_from_prev_high | pooled, h=12 | 243,690 | 0.0149 | -0.0149 | 2.1x | 100% | 1.7e-13 | 2.099 |
| 24 | session=new_york | h=24 | 56,418 | 0.0275 | +0.1168 | 3.3x | 25% | 1.2e-17 | 2.085 |
| 25 | session=new_york | h=12 | 56,418 | 0.0269 | +0.0765 | 3.3x | 25% | 3.1e-15 | 2.038 |
| 26 | atr | regime=uncertain, h=12 | 6,253 | 0.0501 | +0.0501 | 7.0x | 0% | 7.4e-05 | 2.020 |
| 27 | candle_return | regime=uncertain, h=12 | 6,253 | 0.0524 | -0.0524 | 7.4x | 0% | 3.3e-05 | 2.020 |
| 28 | distance_from_prev_high | regime=uncertain, h=12 | 6,253 | 0.0673 | -0.0673 | 9.5x | 0% | 1.0e-07 | 2.020 |
| 29 | distance_from_prev_low | regime=uncertain, h=12 | 6,253 | 0.0600 | -0.0600 | 8.4x | 0% | 2.0e-06 | 2.020 |
| 30 | candle_return | pooled, h=12 | 243,690 | 0.0142 | -0.0142 | 2.0x | 100% | 2.6e-12 | 1.992 |
| 31 | distance_from_prev_high | session=new_york, h=12 | 56,418 | 0.0271 | -0.0271 | 3.8x | 0% | 1.2e-10 | 1.905 |
| 32 | candle_return | session=new_york, h=12 | 56,418 | 0.0265 | -0.0265 | 3.7x | 0% | 3.3e-10 | 1.859 |
| 33 | session=asia | h=72 | 85,249 | 0.0165 | -0.1283 | 2.5x | 50% | 2.8e-09 | 1.846 |
| 34 | close_price | session=new_york, h=12 | 56,418 | 0.0254 | +0.0254 | 3.6x | 0% | 1.6e-09 | 1.784 |
| 35 | close_price | session=london_ny_overlap, h=12 | 38,091 | 0.0257 | -0.0257 | 3.6x | 0% | 5.3e-07 | 1.760 |
| 36 | candle_return | pooled, h=24 | 243,690 | 0.0125 | -0.0125 | 1.8x | 100% | 7.7e-10 | 1.751 |
| 37 | distance_from_prev_high | regime=bull_trend, h=12 | 36,560 | 0.0251 | -0.0251 | 3.5x | 0% | 1.6e-06 | 1.712 |
| 38 | regime=UNRECORDED | h=72 | 152,206 | 0.0133 | +0.1037 | 2.7x | 25% | 7.6e-18 | 1.660 |
| 39 | regime=uncertain | h=3 | 6,253 | 0.0503 | -0.0673 | 2.0x | 100% | 3.8e-05 | 1.640 |
| 40 | distance_from_prev_high | pooled, h=24 | 243,690 | 0.0113 | -0.0113 | 1.6x | 100% | 2.3e-08 | 1.592 |
| 41 | distance_from_prev_low | regime=UNRECORDED, h=12 | 152,206 | 0.0224 | -0.0224 | 3.1x | 0% | 2.3e-18 | 1.574 |
| 42 | atr | pooled, h=72 | 243,690 | 0.0149 | -0.0149 | 2.1x | 50% | 1.8e-13 | 1.572 |
| 43 | session=london | h=72 | 52,752 | 0.0170 | -0.1321 | 2.0x | 50% | 3.5e-04 | 1.495 |
| 44 | regime=UNRECORDED | h=12 | 152,206 | 0.0116 | +0.0331 | 2.3x | 25% | 6.2e-14 | 1.448 |
| 45 | regime=UNRECORDED | h=24 | 152,206 | 0.0116 | +0.0493 | 2.3x | 25% | 7.1e-14 | 1.446 |
| 46 | true_range | regime=UNRECORDED, h=12 | 152,206 | 0.0204 | -0.0204 | 2.9x | 0% | 1.5e-15 | 1.436 |
| 47 | distance_from_prev_low | pooled, h=72 | 243,690 | 0.0102 | -0.0102 | 1.4x | 100% | 5.1e-07 | 1.430 |
| 48 | regime=bull_trend | h=72 | 36,560 | 0.0175 | -0.1360 | 1.7x | 67% | 1.6e-04 | 1.382 |
| 49 | session=london | h=12 | 52,752 | 0.0133 | -0.0378 | 1.6x | 75% | 4.7e-04 | 1.363 |
| 50 | atr | regime=UNRECORDED, h=12 | 152,206 | 0.0193 | -0.0193 | 2.7x | 0% | 4.8e-14 | 1.357 |
| 51 | distance_from_prev_high | regime=bear_trend, h=12 | 35,276 | 0.0198 | -0.0198 | 2.8x | 0% | 2.0e-04 | 1.345 |
| 52 | distance_from_prev_low | session=london, h=12 | 52,752 | 0.0191 | -0.0191 | 2.7x | 0% | 1.1e-05 | 1.342 |
| 53 | session=london | h=6 | 52,752 | 0.0126 | -0.0244 | 1.5x | 75% | 3.9e-04 | 1.289 |
| 54 | close_price | regime=bull_trend, h=12 | 36,560 | 0.0185 | -0.0185 | 2.6x | 0% | 4.0e-04 | 1.264 |
| 55 | close_price | pooled, h=72 | 243,690 | 0.0085 | -0.0085 | 1.2x | 100% | 2.8e-05 | 1.192 |
| 56 | regime=uncertain | h=72 | 6,253 | 0.0548 | -0.4254 | 2.2x | 33% | 9.7e-05 | 1.190 |
| 57 | regime=balanced_range | h=12 | 6,326 | 0.0360 | -0.1025 | 1.5x | 100% | 3.7e-04 | 1.183 |
| 58 | true_range | pooled, h=72 | 243,690 | 0.0134 | -0.0134 | 1.9x | 25% | 4.1e-11 | 1.174 |
| 59 | regime=UNRECORDED | h=6 | 152,206 | 0.0092 | +0.0179 | 1.8x | 25% | 3.1e-09 | 1.146 |
| 60 | atr | session=london, h=12 | 52,752 | 0.0158 | -0.0158 | 2.2x | 0% | 2.9e-04 | 1.110 |
| 61 | atr | pooled, h=24 | 243,690 | 0.0104 | -0.0104 | 1.5x | 50% | 2.9e-07 | 1.095 |
| 62 | candle_lower_wick | pooled, h=72 | 243,690 | 0.0104 | -0.0104 | 1.5x | 50% | 3.0e-07 | 1.093 |
| 63 | candle_body | regime=UNRECORDED, h=12 | 152,206 | 0.0153 | -0.0153 | 2.1x | 0% | 2.7e-09 | 1.072 |
| 64 | rolling_range | regime=UNRECORDED, h=12 | 152,206 | 0.0151 | -0.0151 | 2.1x | 0% | 4.1e-09 | 1.059 |
| 65 | candle_return | session=london, h=12 | 52,752 | 0.0150 | -0.0150 | 2.1x | 0% | 5.8e-04 | 1.052 |
| 66 | rolling_range | pooled, h=72 | 243,690 | 0.0091 | -0.0091 | 1.3x | 50% | 7.8e-06 | 0.954 |
| 67 | candle_return | regime=UNRECORDED, h=12 | 152,206 | 0.0134 | -0.0134 | 1.9x | 0% | 1.8e-07 | 0.941 |
| 68 | true_range | pooled, h=24 | 243,690 | 0.0099 | -0.0099 | 1.4x | 25% | 9.2e-07 | 0.873 |
| 69 | close_price | session=asia, h=12 | 85,249 | 0.0120 | -0.0120 | 1.7x | 0% | 4.8e-04 | 0.841 |
| 70 | regime=UNRECORDED | h=3 | 152,206 | 0.0067 | +0.0090 | 1.3x | 25% | 1.6e-05 | 0.838 |
| 71 | rolling_range | pooled, h=24 | 243,690 | 0.0079 | -0.0079 | 1.1x | 50% | 9.3e-05 | 0.834 |
| 72 | candle_lower_wick | pooled, h=1 | 243,690 | 0.0074 | -0.0074 | 1.0x | 50% | 2.6e-04 | 0.779 |
| 73 | candle_upper_wick | regime=UNRECORDED, h=12 | 152,206 | 0.0102 | -0.0102 | 1.4x | 0% | 6.6e-05 | 0.719 |
| 74 | candle_lower_wick | regime=UNRECORDED, h=12 | 152,206 | 0.0095 | -0.0095 | 1.3x | 0% | 2.2e-04 | 0.665 |
| 75 | atr | pooled, h=1 | 243,690 | 0.0008 | -0.0008 | 0.1x | 50% | 7.1e-01 | 0.000 |
| 76 | atr | pooled, h=3 | 243,690 | 0.0002 | +0.0002 | 0.0x | 50% | 9.3e-01 | 0.000 |
| 77 | atr | pooled, h=6 | 243,690 | 0.0006 | -0.0006 | 0.1x | 50% | 7.5e-01 | 0.000 |
| 78 | atr | pooled, h=12 | 243,690 | 0.0034 | -0.0034 | 0.5x | 50% | 9.3e-02 | 0.000 |
| 79 | candle_body | pooled, h=1 | 243,690 | 0.0005 | +0.0005 | 0.1x | 50% | 7.9e-01 | 0.000 |
| 80 | candle_body | pooled, h=3 | 243,690 | 0.0010 | -0.0010 | 0.1x | 50% | 6.3e-01 | 0.000 |
| 81 | candle_body | pooled, h=6 | 243,690 | 0.0034 | -0.0034 | 0.5x | 50% | 9.7e-02 | 0.000 |
| 82 | candle_body | pooled, h=12 | 243,690 | 0.0054 | -0.0054 | 0.8x | 50% | 7.6e-03 | 0.000 |
| 83 | candle_body | pooled, h=24 | 243,690 | 0.0068 | -0.0068 | 1.0x | 50% | 8.0e-04 | 0.000 |
| 84 | candle_body | pooled, h=72 | 243,690 | 0.0067 | -0.0067 | 0.9x | 50% | 9.7e-04 | 0.000 |
| 85 | candle_lower_wick | pooled, h=3 | 243,690 | 0.0011 | -0.0011 | 0.2x | 50% | 5.9e-01 | 0.000 |
| 86 | candle_lower_wick | pooled, h=6 | 243,690 | 0.0014 | -0.0014 | 0.2x | 50% | 4.9e-01 | 0.000 |
| 87 | candle_lower_wick | pooled, h=12 | 243,690 | 0.0016 | -0.0016 | 0.2x | 50% | 4.4e-01 | 0.000 |
| 88 | candle_lower_wick | pooled, h=24 | 243,690 | 0.0045 | -0.0045 | 0.6x | 50% | 2.5e-02 | 0.000 |
| 89 | candle_return | pooled, h=72 | 243,690 | 0.0041 | -0.0041 | 0.6x | 100% | 4.2e-02 | 0.000 |
| 90 | candle_upper_wick | pooled, h=1 | 243,690 | 0.0052 | +0.0052 | 0.7x | 50% | 1.0e-02 | 0.000 |
| 91 | candle_upper_wick | pooled, h=3 | 243,690 | 0.0045 | +0.0045 | 0.6x | 50% | 2.7e-02 | 0.000 |
| 92 | candle_upper_wick | pooled, h=6 | 243,690 | 0.0014 | +0.0014 | 0.2x | 50% | 5.0e-01 | 0.000 |
| 93 | candle_upper_wick | pooled, h=12 | 243,690 | 0.0011 | -0.0011 | 0.2x | 50% | 6.0e-01 | 0.000 |
| 94 | candle_upper_wick | pooled, h=24 | 243,690 | 0.0049 | -0.0049 | 0.7x | 50% | 1.6e-02 | 0.000 |
| 95 | candle_upper_wick | pooled, h=72 | 243,690 | 0.0061 | -0.0061 | 0.9x | 50% | 2.7e-03 | 0.000 |
| 96 | close_price | pooled, h=1 | 243,690 | 0.0014 | +0.0014 | 0.2x | 100% | 4.9e-01 | 0.000 |
| 97 | close_price | pooled, h=3 | 243,690 | 0.0001 | +0.0001 | 0.0x | 100% | 9.7e-01 | 0.000 |
| 98 | close_price | pooled, h=6 | 243,690 | 0.0004 | +0.0004 | 0.1x | 100% | 8.3e-01 | 0.000 |
| 99 | close_price | pooled, h=12 | 243,690 | 0.0011 | -0.0011 | 0.2x | 100% | 5.7e-01 | 0.000 |
| 100 | close_price | pooled, h=24 | 243,690 | 0.0041 | -0.0041 | 0.6x | 100% | 4.2e-02 | 0.000 |

74 of 284 candidates scored above zero (i.e. cleared both the
Bonferroni alpha and had any year-stability). 210 scored exactly zero.


## How often, and how much better than baseline

| relationship | condition | frequency (share of all states) | baseline-adjusted mean |
|---|---|---|---|
| candle_return | pooled, h=1 | 100.00% | IC -0.0318 |
| distance_from_prev_low | pooled, h=1 | 100.00% | IC -0.0296 |
| distance_from_prev_high | pooled, h=1 | 100.00% | IC -0.0292 |
| regime=uncertain | h=24 | 2.57% | -0.52757 ATR |
| distance_from_prev_high | pooled, h=3 | 100.00% | IC -0.0276 |
| distance_from_prev_low | pooled, h=3 | 100.00% | IC -0.0262 |
| candle_return | pooled, h=3 | 100.00% | IC -0.0258 |
| distance_from_prev_low | pooled, h=6 | 100.00% | IC -0.0231 |
| distance_from_prev_high | pooled, h=6 | 100.00% | IC -0.0222 |
| session=new_york | h=72 | 23.15% | +0.31817 ATR |
| regime=uncertain | h=12 | 2.57% | -0.32318 ATR |
| candle_return | pooled, h=6 | 100.00% | IC -0.0208 |
| distance_from_prev_low | pooled, h=12 | 100.00% | IC -0.0182 |
| distance_from_prev_low | session=new_york, h=12 | 23.15% | IC -0.0352 |
| regime=uncertain | h=6 | 2.57% | -0.14696 ATR |
| close_price | regime=bear_trend, h=12 | 14.48% | IC -0.0363 |
| distance_from_prev_low | pooled, h=24 | 100.00% | IC -0.0169 |
| regime=bear_trend | h=72 | 14.48% | -0.19664 ATR |
| session=new_york | h=6 | 23.15% | +0.03638 ATR |
| candle_return | session=none, h=12 | 4.59% | IC -0.0533 |