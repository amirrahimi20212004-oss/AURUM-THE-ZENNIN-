# H-XI-1 Stage 1: Results of the Single Corrected Execution (2026-11-16)

## Verdict

**COST_EXCLUDED.**

**Primary.** The combined aligned PSP → SMT signal shows **no statistically significant relative-strength effect**.
Its one-sided 95% upper bound (+1.53 bp) is **below the 3 bp base round-trip cost**, so an economically meaningful
1-hour edge is excluded.

**Secondary.** One test (SMT alone) is **statistically significant after Holm**, but its effect (+0.71 bp) is also
far below cost.

**Run facts.**
* Run: `run_xi_stage1_v2.py` (v2 = v1 + the authorised S5 timestamp fix), executed once on 2026-11-16 after approval
  (`APPROVAL_XI_STAGE1_V2.json`). Exit 0; log `xi_stage1_v2_run.log`.
* Results: `xi_stage1_results.json`, SHA-256 `b0099999…48be4f6`.
* **Preserved:** the v1 runner (`frozen/run_xi_stage1_v1.py`), the v1 freeze record, the failed-run log and the defect
  report.
* **Not reused:** no value computed in memory during the failed run was inspected, recovered or used.
* **Unchanged:** specification, definitions, β method, exclusions, costs and tests are all frozen v1.0.
* **Data:** $0; only the held free LSE NQ + ES 1m 2017-04 → 2021-12; no protected data.

## Integrity

* Primary events **239** on **208** event-days, which reproduces Stage 0 (verified before any outcome).
* Excluded: 179 trading days (expiry weeks + NQ step days), 3,055 hours.

## Primary (H-XI-1: combined aligned, next-hour beta-hedged relative return R_rel)

| Statistic | Value |
|---|---|
| n / event-days | 239 / 208 |
| **Mean R_rel (gross)** | **+0.46 bp** |
| Day-clustered SE / iid SE | 0.64 / 0.66 bp |
| Design effect / effective n | 0.96 / 248 |
| p (bootstrap / clustered t / **used = max**) | 0.238 / 0.237 / **0.238** |
| **95% CI (day bootstrap)** | **[−0.79, +1.74] bp** |
| One-sided 95% upper bound | **+1.53 bp** (< 3 bp base cost) |
| Net of base cost (3 bp) / stress (5 bp) | **−2.54 / −4.54 bp** per round trip |
| Median / share positive | +0.57 bp / 52.3% |
| By year (2017 … 2021) | +1.17, −0.06, +0.79, +0.79, −0.27 (3 of 5 positive) |
| Without the two largest events (2020-04-21 +56.0, 2020-03-24 +35.3) | +0.08 bp |
| By strong index | NQ strong (135): +0.83; ES strong (104): −0.01 |
| By SMT side | low (72): +0.56; high (106): −0.38; two-sided (61): +1.81 |
| By PSP hour | 09: +0.33 (77); 10: +0.04 (49); 11: +2.48 (43); 12: −0.71 (45); 13: +0.34 (25) |
| Misaligned combined (32) | PSP-strong +0.25, SMT-strong −0.29 (not larger than the primary) |

**Criteria.**
* Not met: p < 0.05.
* Met: ≥ 3/5 years, leave-two-out > 0, misaligned not larger.
* Verdict: neither SUPPORTED nor NEGATIVE (the mean is > 0). The **upper bound is < 3 bp, so COST_EXCLUDED**.

The breakdowns by subgroup above are descriptive only. No subgroup was tested or selected.

## Secondary family (Holm, m = 5)

| Test | n (days) | Mean (gross) | 95% CI | p | **Holm p** | Net base / stress |
|---|---|---|---|---|---|---|
| S1 PSP alone, next hour | 878 (616) | +0.75 bp | [−0.00, +1.54] | 0.030 | 0.121 | −2.25 / −4.25 |
| **S2 SMT alone, next hour** | 1,747 (891) | **+0.71 bp** | **[+0.16, +1.26]** | 0.006 | **0.032** | −2.29 / −4.29 |
| S3 combined, 4-hour | 239 (208) | +1.26 bp | [−0.83, +3.28] | 0.117 | 0.351 | −1.74 / −3.74 |
| S4 combined, absolute direction | 178 (158) | +1.41 bp | [−2.12, +5.02] | 0.222 | 0.443 | −1.59 / −3.59 |
| S5 primary − magnitude-matched control | 239 vs 4,442 | +0.01 bp | [−1.33, +1.41] | 0.480 | 0.480 | — |

**What S2 does and does not show.**
* The index that "wins" an SMT hour tends to outperform its beta-hedged counterpart in the next hour by about
  0.7 bp, which survives Holm.
* The **one-sided upper bound (1.18 bp) is far below the 3 bp cost**, so the effect is **statistically detectable but
  economically irrelevant** at the 1-hour horizon.
* It is development evidence only. Nothing was optimised around it.

**S5 ≈ 0.** The combined signal adds **nothing beyond what any hour with a relative move of the same size predicts**:
the control earned +0.45 bp against the primary's +0.46 bp. The specific PSP → SMT pattern carries no incremental
information.

## Descriptive controls and placebos

| Control | n | Mean R_rel |
|---|---|---|
| Matched-frequency random hours (5,000 sets of 239) | — | +0.23 bp (p95 +1.35); 35.9% of sets ≥ the primary |
| Time-shifted ES placebo (desynchronised) | 1,552 | +0.01 bp |
| Role reversal (predict the weak index) | 239 | −0.46 bp |
| NQ-only previous-hour sweep (ES ignored) | 4,067 | −0.02 bp |

**Reading.**
* The primary is not distinguishable from random hours with the same frequency.
* The desynchronised placebo and the NQ-only sweep are about 0, so synchronised cross-index structure does carry a
  *tiny* signal (consistent with S1/S2). It is nowhere near tradeable.

## Costs (for interpretation only)

Both legs, beta-hedged: **base 3 bp, stress 5 bp per round trip.** Every primary and secondary net figure is
negative: from −1.6 to −2.5 bp (base) and −3.6 to −4.5 bp (stress).

## Limitations

* **ES roll minute unverified.** Mitigated by excluding expiry weeks. Residual risk only for an intraday ES roll
  outside expiry weeks.
* **LSE minute closes are reference prices**, not executable quotes. Real costs are at least the modelled ones.
* **Heavy-tailed residuals** (kurtosis about 7). A 2020 event is the largest observation; leave-two-out
  +0.08 bp.
* **Data scope.** 2017–2021 is the first test of the cross-index structure (NQ alone was explored extensively). No
  independent confirmation was run or authorised.
* **The beta window** includes the current session's earlier hours (point-in-time; frozen).
* **Pre-registered horizon.** The 1-hour horizon is the hurdle-setting choice. The 4-hour secondary is also cost-excluded
  (upper bound 2.97 bp < 3 bp base).

## Conclusion

* The transcript's PSP + SMT claim, that back-to-back divergences "provide a stronger indication of which index is
  taking control", is **not supported**. The combined signal is no better than a generic relative-move control
  (S5 ≈ 0) or random hours.
* A small, statistically detectable hourly relative-strength persistence after SMT disagreements exists (+0.7 bp),
  but it is **an order of magnitude too small to pay for two-leg execution**.
* **No trading, paper trading, optimisation, confirmation testing or further experiment follows from this run.**
