# EDC-02 PHASE 5 — Interaction Discovery

508 conditional relationships at h=12: feature-quartile x feature,
session x feature, regime x feature (session x regime is Phase 2).
Every IC is scored against its own size-matched ceiling null(n)=2.739/sqrt(n).
Bonferroni over 508 tests: alpha=9.84e-05. Pre-registered bar to beat
the unconditional result: **4.5x** (unconditional reference at h=12 = 3.27x).


## Top 40 by size-adjusted multiple

| # | condition | feature | n | IC | x null | p | beats bar |
|---|---|---|---|---|---|---|---|
| 1 | rolling_data_availability Q4 | distance_from_prev_low | 243,690 | -0.0182 | 3.27x | 3.0e-19 | no |
| 2 | session=new_york | distance_from_prev_low | 56,418 | -0.0352 | 3.05x | 5.9e-17 | no |
| 3 | regime=uncertain | close_price | 7,190 | -0.0961 | 2.97x | 3.0e-16 | no |
| 4 | candle_lower_wick Q1 | distance_from_prev_low | 58,713 | -0.0321 | 2.84x | 7.1e-15 | no |
| 5 | session=none | distance_from_prev_low | 11,180 | -0.0700 | 2.70x | 1.2e-13 | no |
| 6 | rolling_data_availability Q4 | distance_from_prev_high | 243,690 | -0.0149 | 2.69x | 1.7e-13 | no |
| 7 | close_price Q2 | distance_from_prev_high | 60,924 | -0.0298 | 2.68x | 2.0e-13 | no |
| 8 | candle_lower_wick Q1 | candle_return | 58,713 | -0.0302 | 2.67x | 2.5e-13 | no |
| 9 | rolling_data_availability Q4 | candle_return | 243,690 | -0.0142 | 2.55x | 2.6e-12 | no |
| 10 | atr Q1 | distance_from_prev_low | 60,890 | -0.0275 | 2.47x | 1.2e-11 | no |
| 11 | candle_body Q4 | distance_from_prev_high | 61,330 | -0.0268 | 2.42x | 3.2e-11 | no |
| 12 | session=new_york | distance_from_prev_high | 56,418 | -0.0271 | 2.35x | 1.2e-10 | no |
| 13 | candle_lower_wick Q1 | distance_from_prev_high | 58,713 | -0.0264 | 2.33x | 1.7e-10 | no |
| 14 | atr Q3 | distance_from_prev_low | 60,924 | -0.0258 | 2.33x | 1.8e-10 | no |
| 15 | candle_body Q4 | distance_from_prev_low | 61,330 | -0.0254 | 2.30x | 3.0e-10 | no |
| 16 | candle_upper_wick Q1 | distance_from_prev_low | 59,122 | -0.0259 | 2.30x | 3.1e-10 | no |
| 17 | session=new_york | candle_return | 56,418 | -0.0265 | 2.29x | 3.3e-10 | no |
| 18 | candle_body Q4 | candle_return | 61,330 | -0.0254 | 2.29x | 3.4e-10 | no |
| 19 | rolling_range Q1 | distance_from_prev_low | 60,768 | -0.0250 | 2.25x | 7.2e-10 | no |
| 20 | session=new_york | close_price | 56,418 | +0.0254 | 2.20x | 1.6e-09 | no |
| 21 | close_price Q2 | distance_from_prev_low | 60,924 | -0.0242 | 2.18x | 2.2e-09 | no |
| 22 | candle_upper_wick Q2 | distance_from_prev_low | 61,840 | -0.0237 | 2.16x | 3.5e-09 | no |
| 23 | true_range Q1 | distance_from_prev_low | 60,660 | -0.0239 | 2.15x | 3.7e-09 | no |
| 24 | close_price Q2 | candle_return | 60,924 | -0.0238 | 2.14x | 4.4e-09 | no |
| 25 | atr Q1 | distance_from_prev_high | 60,890 | -0.0230 | 2.07x | 1.3e-08 | no |
| 26 | session=none | candle_return | 11,180 | -0.0533 | 2.06x | 1.7e-08 | no |
| 27 | regime=bull_trend | distance_from_prev_high | 106,453 | -0.0172 | 2.05x | 2.0e-08 | no |
| 28 | candle_upper_wick Q1 | distance_from_prev_high | 59,122 | -0.0230 | 2.04x | 2.2e-08 | no |
| 29 | candle_upper_wick Q1 | candle_return | 59,122 | -0.0225 | 2.00x | 4.4e-08 | no |
| 30 | regime=bear_trend | distance_from_prev_low | 95,817 | -0.0176 | 1.98x | 5.4e-08 | no |
| 31 | session=none | distance_from_prev_high | 11,180 | -0.0514 | 1.98x | 5.5e-08 | no |
| 32 | true_range Q4 | distance_from_prev_high | 61,034 | -0.0214 | 1.93x | 1.2e-07 | no |
| 33 | atr Q3 | distance_from_prev_high | 60,924 | -0.0210 | 1.89x | 2.1e-07 | no |
| 34 | close_price Q3 | distance_from_prev_low | 60,921 | -0.0210 | 1.89x | 2.1e-07 | no |
| 35 | rolling_range Q1 | candle_return | 60,768 | -0.0204 | 1.83x | 5.1e-07 | no |
| 36 | session=london_ny_overlap | close_price | 38,091 | -0.0257 | 1.83x | 5.3e-07 | no |
| 37 | true_range Q4 | candle_return | 61,034 | -0.0200 | 1.81x | 7.5e-07 | no |
| 38 | atr Q3 | candle_return | 60,924 | -0.0200 | 1.81x | 7.6e-07 | no |
| 39 | regime=bear_trend | rolling_range | 95,817 | -0.0160 | 1.80x | 7.7e-07 | no |
| 40 | candle_body Q2 | distance_from_prev_low | 61,205 | -0.0200 | 1.80x | 7.9e-07 | no |

**0 of 508 conditional relationships beat the pre-registered bar.**


Maximum size-adjusted multiple anywhere in the interaction space: **3.27x** (rolling_data_availability Q4 / distance_from_prev_low).
