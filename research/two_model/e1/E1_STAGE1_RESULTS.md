# E1 Stage 1 Results — interim look 1 (2026-11-09)

Executed exactly as frozen in `E1_STAGE1_FROZEN_ANALYSIS.md` / `stage1_analysis.py` (commit `9ba33f2`; both files
unchanged since). Raw output: `stage1_results.json`, `stage1_analysis_log.txt`, `stage1_features.csv`. Conditional
power (derived from the frozen statistics, no re-analysis): `stage1_conditional_power.json`.
**No threshold, definition or setting was changed after outcomes were computed. No Stage-2, validation or holdout data
was requested.**

## 0. Preconditions and spend

| Condition | Status |
|---|---|
| ≥ $10.50 unexpired credit; monthly limit ≥ prior usage + cap | Confirmed by the owner (portal; not API-readable) |
| Fresh official re-quote of the fingerprinted 478 pieces ≤ $10.50 | $10.3104 (SHA-256 `e0650965…26edd4de`) |
| FWER across A1, A2, all looks and the fallback rule | **Fixed before data:** Bonferroni 0.0125 each, boundaries 5.041 / 3.191 / 2.254; simulated FWER ≤ 0.0248 (`fwer_check.json`); accepted by the owner |
| Estimand, outcome, inference, stopping rules frozen before outcomes | Committed in `9ba33f2` |

**Download incident.** The stream was reset after 174 pieces, leaving one partial file. That file was quarantined (not
used). The fetch resumed under a stricter fetcher (`fetch_stage1_resume.py`): temp-file-then-rename, and cumulative
worst-case accounting in which each interrupted attempt counts at its full quote. Four interrupted attempts in total.
**Worst-case Stage-1 spend: $10.4214 ≤ $10.50 cap.** The actual bill is on bytes sent; the portal holds the exact figure.
Cumulative E1 worst case: pilot ≤ $2.69 + DEV bars $5.99 + Stage 1 ≤ $10.42 = **≤ $19.10**.

## 1. Integrity, timestamps, ordering, completeness

| Check | Result |
|---|---|
| Stage-1 files present | 478 / 478; 0 `.part` files |
| Records outside requested `ts_recv` interval / files not `ts_recv`-sorted | 0 / 0 |
| Pre-trade BBO equals the immediately preceding book state | **100%** of 3,921,873 trades |
| Signal windows (held pilot + Stage-1 pieces stitched) | 681; **0** coverage gaps; 0 windows without trades |
| Two-sided bars excluded | 1 |

## 2. Prevalence rule (features only, before outcomes)

A1 (RR ≥ 5 & LASTMIN ≥ 0) = **5.58%** (≥ 5%, so A1 tested). A2 (RR ≥ 2 & LASTMIN ≥ 0) = **10.28%**. Both tested.

## 3. CME baseline (BV2-VA-4R, base costs, pessimistic ordering)

| | n | mean net R |
|---|---|---|
| All base signals (signal level) | 681 signals, 119 sessions | **−0.138** |
| Sequenced trades (≤ 3/session, one at a time; report-only) | 249 | −0.176 |

The base failed-auction entries are negative on the CME tape, consistent with the LSE-based V2 result (DEV −0.085 R).

## 4. Interim analysis (look 1, information fraction 0.20)

| | A1 (primary) | A2 (secondary) |
|---|---|---|
| Absorbed signals / sessions | 38 / 26 | 70 / 42 |
| Mean R absorbed / other | −0.175 / −0.136 | −0.123 / −0.140 |
| **Effect Δ (absorbed − other)** | **−0.039 R** | **+0.017 R** |
| Session-bootstrap SE | 0.262 | 0.206 |
| **95% CI** | **[−0.49, +0.53]** | **[−0.38, +0.43]** |
| z | −0.150 | +0.081 |
| Efficacy boundary (look 1) | 5.041: not crossed | 5.041: not crossed |
| G1 (absorbed mean > 0) | no | no |

**Frozen statistical decision: CONTINUE.** No boundary was crossed, and the futility rule (max tested z < 0) did
not fire, because A2's z = +0.08.

## 5. Remaining uncertainty

* Both effects are centred on zero, but the intervals are wide (±0.4–0.5 R). Stage 1 **does not yet exclude** the large
  effects (≥ 0.35 R) that the trader's Model B exits would require.
* Conditional power to cross the final boundary:
  * under the **observed trend**: A1 0.2%, A2 1.0%;
  * under the **design alternative** (effect = full-data MDE): A1 57%, A2 61%.
* Projected Stage-2 precision (cumulative information 0.50): SE ≈ 0.17 (A1) / 0.13 (A2). If the estimates stay near
  zero, the upper 95% bounds would fall to about **+0.29 R (A1) / +0.27 R (A2)**. That would exclude the ≥ 0.35 R effects
  the trader's claim implies. This is a projection under a sqrt-information scaling assumption, not a result.
* Unchanged limitations: 2017–2021 data only; mechanical absorption definition (MBP-1 cannot separate iceberg refreshes
  from new orders); no G2/G3 yet; validation period untouched; holdout locked.

## 6. Recommendation: **CONTINUE**, to a separate Stage-2 approval request, for falsification rather than discovery

* The frozen rule says CONTINUE, and stopping is not statistically required.
* The chance of eventually finding a significant edge is very low (≈ 1% under the observed trend). If the goal were
  only discovery, stopping now (futility is non-binding, so stopping never inflates α) would be reasonable.
* The experiment's stated purpose, however, is to **test the trader's strong claim**. Stage 1 cannot refute it; Stage 2
  very likely can, by pushing the upper bound below ~0.3 R. Stage 2 is the cheapest step that turns "not shown" into
  "large effect ruled out".
* **Next approval (not requested yet):** Stage 2 = the next stratified sessions in `ie_session_order.csv` (20% → 50%).
  The official incremental quote was **$15.55** at the information-efficiency audit and must be re-quoted fresh.
  Proposed cap: the fresh quote + 5% headroom for interrupted-stream re-billing, hard-capped. The monthly limit must
  be raised to ≥ ~$19.10 + that cap. Stage-2 data is downloaded only after your explicit approval of that exact figure.
