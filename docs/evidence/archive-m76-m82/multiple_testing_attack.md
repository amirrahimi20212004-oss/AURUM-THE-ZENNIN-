# ATTACK 5 — MULTIPLE TESTING

| search space | tests |
|---|---|
| EDC-01 buckets (phase 6) | 99 |
| EDC-01 feature x horizon | 66 |
| EDC-02 session x regime cells x horizon | 240 |
| EDC-02 feature x session | 60 |
| EDC-02 feature x regime | 132 |
| EDC-02 interactions (phase 5) | 588 |
| **total across EDC-01 + EDC-02** | **1,185** |

At a nominal alpha of 0.05, **59 findings are expected by chance alone**.
Program-wide family-wise correction: alpha = 0.05/1,185 = **4.22e-05**.


| finding | p | survives program-wide alpha? |
|---|---|---|
| candle_return h=1 | 3.5e-55 | YES |
| distance_from_prev_low h=1 | 2.6e-48 | YES |
| distance_from_prev_high h=1 | 3.3e-47 | YES |
| distance_from_prev_low h=12 | 3.0e-19 | YES |
| session=new_york x dist_prev_low | 5.9e-17 | YES |
| new_york x bear_trend expectancy | 7.0e-08 | YES |
| session=none x dist_prev_low | 1.2e-13 | YES |
| balanced_range expectancy h=12 | 3.7e-04 | **NO** |

The h=1 mean-reversion family clears the program-wide bar by 40+ orders of
magnitude. The weakest regime and cell findings do not, and are discarded.
