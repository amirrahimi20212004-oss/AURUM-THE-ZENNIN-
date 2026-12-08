# Appendix B: Two-model per-variant statistics (copied from stored results)

Sources: `research/two_model/results/main_results.json`, `n1_results.json`, `v2_results.json`, `execution_sensitivity.json`. Nothing here is recomputed. R = per-trade net R after base costs ($4.50 RT + 1 tick in/out, +1 tick on volatility-spike stop bars). VAL = 2022-01-01 → 2023-12-31 (LSE tape), evaluated on 2026-11-08. Holdout 2024-01-01 → 2026-11-06 never evaluated (`holdout.py`: no G3 survivor). Profit factor, maximum drawdown and Sharpe were **not computed** by these studies.

| File | Split | Variant | n | Mean R | 95% CI | Total R | Win rate | P(+1R first) | Exit shares | Random-control mean R | p vs control |
|---|---|---|---|---|---|---|---|---|---|---|---|
| main_results.json | DEV | A1 | 344 | -0.060 | [-0.174, +0.060] | -20.6 | 0.328 | 0.490 | stop 0.462, target 0.247, breakeven 0.160, time 0.131 | -0.022 | 0.763 |
| main_results.json | DEV | A2 | 491 | -0.096 | [-0.184, -0.006] | -47.2 | 0.340 | 0.461 | stop 0.422, time 0.261, target 0.187, breakeven 0.130 | -0.037 | 0.957 |
| main_results.json | DEV | A3 | 400 | -0.003 | [-0.105, +0.100] | -1.3 | 0.375 | 0.502 | stop 0.410, target 0.238, time 0.230, breakeven 0.122 | -0.038 | 0.320 |
| main_results.json | DEV | A4 | 1126 | -0.011 | [-0.071, +0.052] | -12.5 | 0.349 | 0.513 | stop 0.439, target 0.258, breakeven 0.162, time 0.141 | -0.024 | 0.328 |
| main_results.json | DEV | B-A | 2723 | -0.132 | [-0.172, -0.092] | -360.4 | 0.448 | 0.459 | stop 0.532, partial+be 0.215, partial+runner 0.203, time 0.030, partial+time 0.020 | -0.062 | 1.000 |
| main_results.json | DEV | B-B | 713 | -0.102 | [-0.175, -0.026] | -73.0 | 0.467 | 0.472 | stop 0.509, partial+be 0.196, partial+runner 0.194, partial+time 0.050, time 0.050 | -0.064 | 0.865 |
| main_results.json | DEV | B-Bt | 760 | -0.107 | [-0.179, -0.040] | -81.3 | 0.467 | 0.471 | stop 0.509, partial+be 0.192, partial+runner 0.192, partial+time 0.058, time 0.049 | -0.059 | 0.925 |
| main_results.json | DEV | B-E | 292 | -0.213 | [-0.317, -0.100] | -62.2 | 0.418 | 0.422 | stop 0.558, partial+be 0.209, partial+runner 0.164, time 0.038, partial+time 0.031 | -0.065 | 0.992 |
| main_results.json | DEV | B-F | 137 | -0.319 | [-0.471, -0.156] | -43.7 | 0.372 | 0.375 | stop 0.584, partial+be 0.197, partial+runner 0.117, time 0.073, partial+time 0.029 | -0.054 | 0.999 |
| main_results.json | VAL | A1 | 165 | -0.071 | [-0.227, +0.110] | -11.8 | 0.291 | 0.485 | stop 0.515, target 0.285, breakeven 0.194, time 0.006 | -0.023 | 0.711 |
| main_results.json | VAL | A2 | 241 | -0.010 | [-0.151, +0.138] | -2.4 | 0.311 | 0.510 | stop 0.485, target 0.307, breakeven 0.199, time 0.008 | -0.039 | 0.394 |
| main_results.json | VAL | A3 | 204 | -0.094 | [-0.239, +0.071] | -19.1 | 0.294 | 0.453 | stop 0.544, target 0.294, breakeven 0.157, time 0.005 | -0.032 | 0.833 |
| main_results.json | VAL | A4 | 562 | -0.061 | [-0.145, +0.041] | -34.2 | 0.295 | 0.484 | stop 0.516, target 0.295, breakeven 0.189 | -0.037 | 0.719 |
| main_results.json | VAL | B-A | 1265 | -0.077 | [-0.141, -0.014] | -97.0 | 0.485 | 0.490 | stop 0.515, partial+be 0.303, partial+runner 0.181, partial+time 0.001 | -0.073 | 0.550 |
| main_results.json | VAL | B-B | 171 | -0.133 | [-0.292, +0.043] | -22.8 | 0.474 | 0.480 | stop 0.526, partial+be 0.310, partial+runner 0.164 | -0.049 | 0.819 |
| main_results.json | VAL | B-Bt | 175 | -0.097 | [-0.253, +0.059] | -16.9 | 0.474 | 0.486 | stop 0.526, partial+be 0.286, partial+runner 0.189 | -0.063 | 0.647 |
| main_results.json | VAL | B-E | 136 | -0.070 | [-0.276, +0.125] | -9.5 | 0.485 | 0.485 | stop 0.515, partial+be 0.309, partial+runner 0.176 | -0.077 | 0.470 |
| main_results.json | VAL | B-F | 30 | +0.068 | [-0.289, +0.437] | +2.0 | 0.600 | 0.600 | partial+be 0.433, stop 0.400, partial+runner 0.167 | -0.053 | 0.267 |
| n1_results.json | DEV | A1 | 366 | -0.195 | [-0.311, -0.075] | -71.5 | 0.265 | 0.434 | stop 0.566, target 0.265, breakeven 0.169 | -0.087 | 0.969 |
| n1_results.json | DEV | A2 | 494 | -0.071 | [-0.168, +0.026] | -35.1 | 0.300 | 0.504 | stop 0.492, target 0.291, breakeven 0.202, time 0.014 | -0.120 | 0.245 |
| n1_results.json | DEV | A3 | 400 | -0.067 | [-0.179, +0.044] | -26.8 | 0.310 | 0.497 | stop 0.500, target 0.300, breakeven 0.188, time 0.012 | -0.103 | 0.263 |
| n1_results.json | DEV | A4 | 1272 | -0.101 | [-0.164, -0.038] | -128.6 | 0.297 | 0.477 | stop 0.523, target 0.296, breakeven 0.180, time 0.001 | -0.101 | 0.506 |
| n1_results.json | DEV | B-A | 2915 | -0.339 | [-0.382, -0.298] | -987.4 | 0.387 | 0.399 | stop 0.612, partial+be 0.259, partial+runner 0.129 | -0.220 | 1.000 |
| n1_results.json | DEV | B-B | 316 | -0.253 | [-0.375, -0.131] | -79.9 | 0.427 | 0.440 | stop 0.573, partial+be 0.253, partial+runner 0.174 | -0.211 | 0.736 |
| n1_results.json | DEV | B-Bt | 345 | -0.261 | [-0.373, -0.145] | -90.0 | 0.429 | 0.441 | stop 0.571, partial+be 0.258, partial+runner 0.171 | -0.198 | 0.860 |
| n1_results.json | DEV | B-E | 308 | -0.290 | [-0.399, -0.168] | -89.3 | 0.425 | 0.432 | stop 0.575, partial+be 0.279, partial+runner 0.136, partial+time 0.010 | -0.212 | 0.877 |
| n1_results.json | DEV | B-F | 50 | -0.544 | [-0.791, -0.298] | -27.2 | 0.300 | 0.320 | stop 0.700, partial+be 0.200, partial+runner 0.100 | -0.214 | 0.974 |
| n1_results.json | VAL | A1 | 170 | -0.091 | [-0.249, +0.085] | -15.5 | 0.294 | 0.471 | stop 0.529, target 0.294, breakeven 0.176 | -0.061 | 0.635 |
| n1_results.json | VAL | A2 | 241 | -0.150 | [-0.290, -0.001] | -36.1 | 0.278 | 0.442 | stop 0.556, target 0.274, breakeven 0.166, time 0.004 | -0.067 | 0.894 |
| n1_results.json | VAL | A3 | 204 | -0.097 | [-0.257, +0.061] | -19.8 | 0.309 | 0.441 | stop 0.559, target 0.309, breakeven 0.132 | -0.064 | 0.668 |
| n1_results.json | VAL | A4 | 577 | -0.066 | [-0.152, +0.028] | -37.8 | 0.298 | 0.492 | stop 0.508, target 0.298, breakeven 0.194 | -0.058 | 0.565 |
| n1_results.json | VAL | B-A | 1267 | -0.181 | [-0.255, -0.102] | -229.3 | 0.425 | 0.433 | stop 0.575, partial+be 0.291, partial+runner 0.133, partial+time 0.001 | -0.168 | 0.640 |
| n1_results.json | VAL | B-B | 100 | -0.070 | [-0.316, +0.221] | -7.0 | 0.480 | 0.490 | stop 0.520, partial+be 0.320, partial+runner 0.160 | -0.132 | 0.324 |
| n1_results.json | VAL | B-Bt | 95 | -0.209 | [-0.450, +0.080] | -19.8 | 0.432 | 0.442 | stop 0.568, partial+be 0.316, partial+runner 0.116 | -0.127 | 0.758 |
| n1_results.json | VAL | B-E | 136 | -0.141 | [-0.379, +0.160] | -19.1 | 0.419 | 0.426 | stop 0.581, partial+be 0.287, partial+runner 0.132 | -0.178 | 0.368 |
| n1_results.json | VAL | B-F | 15 | +0.414 | [-0.344, +1.319] | +6.2 | 0.600 | 0.600 | stop 0.400, partial+be 0.333, partial+runner 0.267 | -0.125 | 0.067 |
| v2_results.json | DEV | AV2-S | 592 | -0.103 | [-0.180, -0.020] | -60.9 | 0.321 | 0.472 | stop 0.426, time 0.235, target 0.203, breakeven 0.137 | -0.113 | 0.769 |
| v2_results.json | DEV | AV2-SD | 136 | -0.168 | [-0.324, -0.011] | -22.8 | 0.287 | 0.453 | stop 0.426, time 0.243, target 0.169, breakeven 0.162 | -0.091 | 0.860 |
| v2_results.json | DEV | BV2-VA-4R | 1234 | -0.085 | [-0.171, +0.006] | -104.5 | 0.151 | 0.475 | stop 0.515, breakeven 0.326, time 0.066, main+runner_time 0.062, main+runner_be 0.032 | -0.068 | 0.754 |
| v2_results.json | DEV | BV2-VA-VW | 1234 | -0.106 | [-0.187, -0.020] | -131.2 | 0.162 | 0.475 | stop 0.515, breakeven 0.314, main+runner_time 0.066, time 0.062, main+runner_be 0.043 | -0.072 | 0.880 |
| v2_results.json | DEV | BV2-PD-4R | 1228 | -0.061 | [-0.147, +0.024] | -75.3 | 0.152 | 0.500 | stop 0.490, breakeven 0.344, time 0.066, main+runner_time 0.061, main+runner_be 0.038 | -0.048 | 0.624 |
| v2_results.json | DEV | BV2-PD-VW | 1228 | -0.050 | [-0.132, +0.036] | -61.6 | 0.186 | 0.500 | stop 0.490, breakeven 0.310, main+runner_be 0.072, main+runner_time 0.065, time 0.062 | -0.052 | 0.516 |
| v2_results.json | VAL | AV2-S | 295 | -0.118 | [-0.241, +0.011] | -34.8 | 0.264 | 0.485 | stop 0.512, target 0.258, breakeven 0.224, time 0.007 | -0.099 | 0.814 |
| v2_results.json | VAL | AV2-SD | 88 | -0.176 | [-0.393, +0.051] | -15.5 | 0.227 | 0.477 | stop 0.523, breakeven 0.250, target 0.227 | -0.027 | 0.904 |
| v2_results.json | VAL | BV2-VA-4R | 671 | -0.013 | [-0.133, +0.109] | -8.9 | 0.133 | 0.472 | stop 0.528, breakeven 0.340, main+runner_be 0.082, main+runner_time 0.051 | -0.053 | 0.266 |
| v2_results.json | VAL | BV2-VA-VW | 671 | -0.023 | [-0.138, +0.097] | -15.6 | 0.148 | 0.472 | stop 0.528, breakeven 0.325, main+runner_be 0.097, main+runner_time 0.051 | -0.057 | 0.294 |
| v2_results.json | VAL | BV2-PD-4R | 666 | -0.129 | [-0.259, +0.015] | -85.7 | 0.111 | 0.441 | stop 0.559, breakeven 0.330, main+runner_be 0.068, main+runner_time 0.042, time 0.002 | -0.057 | 0.871 |
| v2_results.json | VAL | BV2-PD-VW | 666 | -0.157 | [-0.281, -0.027] | -104.4 | 0.131 | 0.441 | stop 0.559, breakeven 0.311, main+runner_be 0.087, main+runner_time 0.042, time 0.002 | -0.053 | 0.940 |

## Execution sensitivity (DEV; mean R and CI as stored)

| Variant | ambiguous_share | base | latency_+1bar | mnq_costs | no_spike_extra | optimistic_ordering | runner_2R | stop_10 | stop_15 | stop_20 | stop_30 | stress | target_1R | tol_3 | tol_8 | zero_cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A1 | — | -0.060 | -0.050 | -0.081 | -0.059 | -0.060 | — | — | — | -0.085 | -0.068 | -0.072 | -0.042 | — | — | -0.040 |
| A2 | — | -0.096 | -0.134 | -0.117 | -0.096 | -0.096 | — | — | — | -0.075 | -0.094 | -0.125 | -0.077 | — | — | -0.064 |
| A3 | — | -0.003 | +0.013 | -0.024 | -0.003 | -0.003 | — | — | — | -0.034 | -0.028 | -0.023 | -0.028 | — | — | +0.025 |
| A4 | — | -0.011 | -0.020 | -0.032 | -0.011 | -0.011 | — | — | — | +0.006 | -0.018 | -0.032 | +0.004 | — | — | +0.012 |
| B-A | — | -0.132 | -0.094 | -0.174 | -0.132 | -0.128 | -0.131 | -0.147 | -0.128 | — | — | -0.169 | — | — | — | -0.077 |
| B-B | — | -0.102 | -0.098 | -0.144 | -0.101 | -0.101 | -0.116 | -0.154 | -0.117 | — | — | -0.139 | — | -0.099 | -0.104 | -0.056 |
| B-Bt | — | -0.107 | -0.079 | -0.149 | -0.106 | -0.104 | -0.094 | -0.143 | -0.102 | — | — | -0.147 | — | -0.092 | -0.102 | -0.059 |
| B-E | — | -0.213 | -0.163 | -0.255 | -0.212 | -0.203 | -0.204 | -0.255 | -0.238 | — | — | -0.253 | — | -0.213 | -0.213 | -0.174 |
| B-F | — | -0.319 | -0.246 | -0.361 | -0.318 | -0.319 | -0.328 | -0.387 | -0.273 | — | — | -0.358 | — | -0.244 | -0.260 | -0.270 |
