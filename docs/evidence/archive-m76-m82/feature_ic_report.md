# EDC-01 PHASE 4 — Feature Information Coefficients

Corpus 243,690 unconditional states. Outcome = forward_return/ATR.
Spearman IC is the headline (rank-based, robust to the fat tails these
returns have). Bonferroni across 66 feature x horizon tests: alpha = 7.576e-04.


## Spearman IC by horizon

| feature | h=1 | h=3 | h=6 | h=12 | h=24 | h=72 | MI(bits) h=12 |
|---|---|---|---|---|---|---|---|
| candle_return | -0.0318* | -0.0258* | -0.0208* | -0.0142* | -0.0125* | -0.0041  | 0.00130 |
| distance_from_prev_low | -0.0296* | -0.0262* | -0.0231* | -0.0182* | -0.0169* | -0.0102* | 0.00154 |
| distance_from_prev_high | -0.0292* | -0.0276* | -0.0222* | -0.0149* | -0.0113* | -0.0020  | 0.00154 |
| atr | -0.0008  | +0.0002  | -0.0006  | -0.0034  | -0.0104* | -0.0149* | 0.01428 |
| true_range | -0.0004  | +0.0008  | -0.0020  | -0.0056  | -0.0099* | -0.0134* | 0.00190 |
| candle_lower_wick | -0.0074* | -0.0011  | -0.0014  | -0.0016  | -0.0045  | -0.0104* | 0.00073 |
| rolling_range | +0.0001  | +0.0011  | -0.0009  | -0.0029  | -0.0079* | -0.0091* | 0.01369 |
| close_price | +0.0014  | +0.0001  | +0.0004  | -0.0011  | -0.0041  | -0.0085* | 0.00090 |
| candle_body | +0.0005  | -0.0010  | -0.0034  | -0.0054  | -0.0068  | -0.0067  | 0.00095 |
| candle_upper_wick | +0.0052  | +0.0045  | +0.0014  | -0.0011  | -0.0049  | -0.0061  | 0.00072 |
| rolling_data_availability | undefined | undefined | undefined | undefined | undefined | undefined | 0.00151 |

`*` = significant at the Bonferroni-corrected alpha.


## Pearson vs Spearman at h=12 (divergence indicates tail-driven correlation)

| feature | Pearson | Spearman | ratio |
|---|---|---|---|
| atr | -0.0094 | -0.0034 | +2.76 |
| candle_body | -0.0062 | -0.0054 | +1.14 |
| candle_lower_wick | -0.0056 | -0.0016 | +3.53 |
| candle_return | -0.0040 | -0.0142 | +0.28 |
| candle_upper_wick | -0.0044 | -0.0011 | +4.12 |
| close_price | +0.0001 | -0.0011 | -0.08 |
| distance_from_prev_high | -0.0000 | -0.0149 | +0.00 |
| distance_from_prev_low | -0.0072 | -0.0182 | +0.39 |
| rolling_data_availability | undefined | undefined | n/a |
| rolling_range | -0.0076 | -0.0029 | +2.59 |
| true_range | -0.0083 | -0.0056 | +1.48 |

## Stability by year (Spearman IC at h=12)

| feature | 2021 | 2022 | 2023 | 2024 | sign-consistent |
|---|---|---|---|---|---|
| atr | +0.0094 | +0.0040 | -0.0213 | -0.0130 | no |
| candle_body | +0.0046 | +0.0001 | -0.0182 | -0.0146 | no |
| candle_lower_wick | +0.0001 | +0.0065 | -0.0132 | -0.0018 | no |
| candle_return | -0.0223 | -0.0119 | -0.0113 | -0.0094 | YES |
| candle_upper_wick | +0.0105 | +0.0001 | -0.0070 | -0.0179 | no |
| close_price | -0.0388 | -0.0124 | -0.0249 | -0.0457 | YES |
| distance_from_prev_high | -0.0275 | -0.0145 | -0.0072 | -0.0052 | YES |
| distance_from_prev_low | -0.0222 | -0.0124 | -0.0217 | -0.0179 | YES |
| rolling_data_availability | n/a | n/a | n/a | n/a | no |
| rolling_range | +0.0032 | +0.0019 | -0.0134 | -0.0082 | no |
| true_range | +0.0078 | -0.0002 | -0.0184 | -0.0233 | no |

## Stability by session (Spearman IC at h=12)

| feature | asia | london | london_ny_overlap | new_york | none | sign-consistent |
|---|---|---|---|---|---|---|
| atr | -0.0038 | -0.0158 | +0.0011 | -0.0094 | -0.0028 | no |
| candle_body | -0.0025 | -0.0097 | +0.0085 | -0.0110 | -0.0189 | no |
| candle_lower_wick | +0.0039 | +0.0019 | -0.0035 | -0.0084 | -0.0256 | no |
| candle_return | -0.0110 | -0.0150 | -0.0036 | -0.0265 | -0.0533 | YES |
| candle_upper_wick | +0.0040 | -0.0023 | -0.0011 | -0.0047 | -0.0007 | no |
| close_price | -0.0120 | +0.0028 | -0.0257 | +0.0254 | +0.0255 | no |
| distance_from_prev_high | -0.0110 | -0.0139 | -0.0076 | -0.0271 | -0.0514 | YES |
| distance_from_prev_low | -0.0111 | -0.0191 | -0.0031 | -0.0352 | -0.0700 | YES |
| rolling_data_availability | n/a | n/a | n/a | n/a | n/a | no |
| rolling_range | -0.0057 | -0.0141 | +0.0049 | -0.0051 | +0.0109 | no |
| true_range | -0.0004 | -0.0114 | +0.0072 | -0.0128 | -0.0244 | no |

## Stability by regime (Spearman IC at h=12)

| feature | UNRECORDED | balanced_range | bear_expansion | bear_trend | bull_expansion | bull_trend | compression | transition | uncertain | sign-consistent |
|---|---|---|---|---|---|---|---|---|---|---|
| atr | -0.0193 | +0.0058 | -0.0047 | +0.0141 | +0.0405 | +0.0160 | +0.0098 | +0.0124 | +0.0501 | no |
| candle_body | -0.0153 | -0.0093 | +0.0076 | +0.0065 | -0.0105 | +0.0048 | +0.0431 | +0.0125 | -0.0021 | no |
| candle_lower_wick | -0.0095 | -0.0176 | -0.0544 | +0.0085 | +0.0571 | +0.0075 | -0.0283 | +0.0174 | +0.0151 | no |
| candle_return | -0.0134 | -0.0009 | +0.0195 | -0.0144 | -0.0342 | -0.0145 | -0.0024 | -0.0191 | -0.0524 | no |
| candle_upper_wick | -0.0102 | +0.0133 | +0.0139 | +0.0020 | +0.0562 | +0.0146 | -0.0059 | +0.0081 | +0.0169 | no |
| close_price | +0.0030 | -0.0161 | -0.0423 | -0.0363 | -0.0956 | -0.0185 | -0.0557 | -0.0216 | -0.0150 | no |
| distance_from_prev_high | -0.0083 | -0.0042 | +0.0143 | -0.0198 | -0.0335 | -0.0251 | -0.0394 | -0.0207 | -0.0673 | no |
| distance_from_prev_low | -0.0224 | -0.0041 | +0.0105 | -0.0071 | +0.0131 | -0.0146 | -0.0458 | -0.0211 | -0.0600 | no |
| rolling_data_availability | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | no |
| rolling_range | -0.0151 | +0.0144 | -0.0189 | +0.0104 | +0.0243 | +0.0069 | +0.0006 | +0.0047 | +0.0405 | no |
| true_range | -0.0204 | -0.0139 | -0.0321 | +0.0136 | +0.0358 | +0.0112 | -0.0082 | +0.0157 | +0.0103 | no |

## Rejection (criteria fixed before inspection)

A feature is REJECTED if any holds: (a) its Spearman IC changes sign across
years; (b) it fails the Bonferroni alpha at every horizon; (c) |IC| never
exceeds the largest |IC| produced by the Phase 5 negative controls.


| feature | sign-stable across years | any horizon significant | verdict |
|---|---|---|---|
| atr | no | YES | REJECTED |
| candle_body | no | no | REJECTED |
| candle_lower_wick | no | YES | REJECTED |
| candle_return | YES | YES | RETAINED |
| candle_upper_wick | no | no | REJECTED |
| close_price | YES | YES | RETAINED |
| distance_from_prev_high | YES | YES | RETAINED |
| distance_from_prev_low | YES | YES | RETAINED |
| rolling_data_availability | no | no | REJECTED |
| rolling_range | no | YES | REJECTED |
| true_range | no | YES | REJECTED |

Retained pending negative controls: candle_return, close_price, distance_from_prev_high, distance_from_prev_low
