# E1 Sequential Analysis Plan (PROPOSED 2026-11-08; binding only if the owner approves Stage 1)

Adds a staged analysis to the frozen E1 v1.3.1 definitions. **No feature, threshold, signal or exit definition
changes.** Designed without any E1 outcome.

* **Sampling unit:** session. Sessions are ordered by a seeded (20261108), stratified random draw over 28 strata
  (year × prior-20-session volatility tercile × majority signal direction; all known pre-outcome), with proportional
  interleaving (`ie_session_order.csv`). Stages are session-disjoint, cumulative prefixes of that order.
* **Looks (information = signals):** t = 0.20 / 0.50 / 1.00.
  * Stage 1: 119 sessions, 682 signals, official $10.31.
  * Stage 2 (incremental): $15.55.
  * Stage 3 (incremental): $25.86.
  * Total: $51.72, identical to the full DEV request.
* **Primary statistic:** A1 filter-vs-base difference in mean net R (BV2-VA-4R exits, CME signals), signal level, with a
  day-block (session) bootstrap SE → z. Efficacy also requires the A1-filtered mean > 0 (G1).
* **Efficacy boundaries (O'Brien–Fleming form, calibrated by simulation to one-sided α = 0.025 with futility
  ignored):** z ≥ 4.431 / 2.805 / 1.981.
* **Futility (non-binding):** stop if z < 0 at look 1 or 2.
* **Prevalence rule:** evaluated on Stage-1 features **before** any Stage-1 outcome. If A1 prevalence < 5% or > 95%, A2
  (RR ≥ 2 & LASTMIN ≥ 0) becomes primary for all stages; boundaries are unchanged.
* **Base re-baseline:** BV2-VA on CME signals is computed on the same stage data (the first outcome computation) and
  reported alongside.
* **Each stage needs its own owner approval** of an exact official quote and cap. VAL (G3) is untouched unless DEV
  passes. Holdout locked.
