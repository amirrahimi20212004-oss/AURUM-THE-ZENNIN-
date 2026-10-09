# EDC-02 PHASE 6 — Adversarial Validation

Every relationship that cleared the corrected alpha is re-tested under six
attacks. Per the pre-registration, failing A, B, E or F REMOVES the finding;
C and D are reported but cannot confirm anything (EDC-01 showed they have no
discriminating power on sign-consistency).


| condition | feature | real IC | A perm-label | B perm-feat | E bootstrap CI | F leave-one-year-out | verdict |
|---|---|---|---|---|---|---|---|
| rolling_data_availability Q4 | distance_from_prev_low | -0.0182 | PASS (0.0043) | PASS (0.0049) | [-0.0218,-0.0142] PASS | PASS (4 folds) | **SURVIVES** |
| session=new_york | distance_from_prev_low | -0.0352 | PASS (0.0086) | PASS (0.0084) | [-0.0432,-0.0268] PASS | PASS (4 folds) | **SURVIVES** |
| regime=uncertain | close_price | -0.0961 | PASS (0.0206) | PASS (0.0241) | [-0.1199,-0.0766] PASS | FAIL (0 folds) | REMOVED |
| candle_lower_wick Q1 | distance_from_prev_low | -0.0321 | PASS (0.0062) | PASS (0.0080) | [-0.0397,-0.0246] PASS | PASS (4 folds) | **SURVIVES** |
| session=none | distance_from_prev_low | -0.0700 | PASS (0.0240) | PASS (0.0206) | [-0.0873,-0.0528] PASS | PASS (4 folds) | **SURVIVES** |
| rolling_data_availability Q4 | distance_from_prev_high | -0.0149 | PASS (0.0051) | PASS (0.0053) | [-0.0182,-0.0106] PASS | PASS (4 folds) | **SURVIVES** |
| close_price Q2 | distance_from_prev_high | -0.0298 | PASS (0.0085) | PASS (0.0098) | [-0.0365,-0.0205] PASS | PASS (3 folds) | **SURVIVES** |
| candle_lower_wick Q1 | candle_return | -0.0302 | PASS (0.0081) | PASS (0.0078) | [-0.0378,-0.0219] PASS | PASS (4 folds) | **SURVIVES** |

**7 of 8 strongest relationships survive all of A, B, E and F.**
