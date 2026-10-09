# ATTACK 1 — SAMPLE SIZE AND CONCENTRATION

Every candidate is assumed to be carried by a small, lucky subset until shown otherwise.


| candidate | n | eff. n | top-year share | top-month share | top-session share | drop-worst-year IC | survives? |
|---|---|---|---|---|---|---|---|
| unconditional / distance_from_prev_low | 243,690 | 243,690 | 29% (2022) | 3% | 35% | -0.0166 (real -0.0182) | yes |
| unconditional / candle_return | 243,690 | 243,690 | 29% (2022) | 3% | 35% | -0.0110 (real -0.0142) | yes |
| unconditional / distance_from_prev_high | 243,690 | 243,690 | 29% (2022) | 3% | 35% | -0.0099 (real -0.0149) | yes |
| session=new_york / distance_from_prev_low | 56,418 | 56,418 | 29% (2022) | 3% | 100% | -0.0323 (real -0.0352) | yes |
| session=none / distance_from_prev_low | 11,180 | 11,180 | 29% (2022) | 4% | 100% | -0.0558 (real -0.0700) | yes |
| regime=bull_trend / distance_from_prev_high | 106,453 | 106,453 | 30% (2023) | 4% | 36% | -0.0129 (real -0.0172) | yes |
| regime=uncertain / close_price | 7,190 | 7,190 | 100% (2021) | 76% | 36% | n/a (real -0.0961) | **NO** |
| cell:new_york x bear_trend | 23,671 | 23,671 | 32% (2022) | 4% | 100% | delta +0.0379 (real +0.0812) | yes |

`eff. n` equals n here: every observation is one 5m state, none is weighted.
But 5m states are NOT independent — see Attack 3 (autocorrelation), which is the
real sample-size problem and makes every n above an overstatement.
