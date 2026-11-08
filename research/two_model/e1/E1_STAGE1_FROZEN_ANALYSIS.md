# E1 Stage-1 Frozen Analysis (FROZEN 2026-11-08, before any Stage-1 data or outcome)

Implementation: `stage1_analysis.py` (committed with this file). Amends E1_SEQUENTIAL_PLAN.md **only** by fixing the
multiplicity gap found in the condition-4 audit (`fwer_check.py`, `fwer_check.json`). No feature, threshold, signal or
exit definition changes.

* **Population:** CME DEV BV2-VA base signals in the 119 Stage-1 sessions (`ie_session_order.csv`, first 20% by
  cost), after the frozen exclusions (roll window, cross-contract prior day, degraded days, two-sided bars).
* **Features:** E1 v1.3.1. Episode RR and LASTMIN on `mbp-1`, causal cut on `ts_recv`.
  A1 = RR ≥ 5 & LASTMIN ≥ 0; A2 = RR ≥ 2 & LASTMIN ≥ 0. A signal with no defended episode has RR = 0.
* **Outcome:** net R per signal under BV2-VA-4R:
  * stop 12.5 pts; break-even on +1R touch, next bar; 80% at +4R through-fill; 20% runner to break-even or 15:55;
  * base costs; pessimistic intrabar ordering; entry at the open of minute k on CME 1m bars;
  * each signal evaluated independently (signal level). Sequenced trades are reported only.
* **Estimand:** Δ_H = E[R | H-absorbed] − E[R | not H-absorbed] among base signals, H ∈ {A1, A2}.
* **Inference:** z_H = Δ̂_H / SE, with SE from a session (day-block) bootstrap (B = 10,000, seed 1); 95% percentile CI.
  If fewer than 10 absorbed signals, z is not computed and counts as z < 0 for futility.
* **Multiplicity (corrected):** Bonferroni α = 0.0125 one-sided per hypothesis. Boundaries per hypothesis, calibrated by
  simulation to the actual information fractions (0.20 / 0.499 / 1.0): **z ≥ 5.041 / 3.191 / 2.254**. Simulated FWER
  ≤ 0.0248 for correlations 0–1 between the tests, with or without futility. The previous plan (both at the 0.025
  boundaries) would have allowed FWER up to 0.0498.
* **Fallback rule:** before any outcome, if A1 prevalence on Stage-1 features is < 5% or > 95%, A1 is not tested. A2
  keeps its 0.0125 boundaries.
* **Efficacy at look 1:** z_H ≥ 5.041 **and** mean R of H-absorbed > 0 (G1). Even then, G2/G3 remain as preregistered.
* **Futility (non-binding):** STOP if the maximum z over tested hypotheses is < 0. Otherwise CONTINUE: the next step is
  a separate Stage-2 approval request ($15.55 official incremental quote, to be re-quoted).
* **Step order:** integrity → features and prevalence → baseline outcomes → interim statistics. Results are reported as
  computed; nothing is re-run with altered settings.
