# Pilot C2 — Model B Value-Area Family on the CME Tape: Frozen Analysis Specification (2026-11-12)

**Status: FROZEN, NOT RUN.**
* **Code:** `run_pilots.py` (`C2_CONDITIONS`, `c2_trades`, `analyse`, `c2`) and `cee/`.
* **Approval gate.** The code refuses to compute outcomes until the owner creates `APPROVAL_C2.json`.

## 0. Already verified before freezing (structural; no outcomes)

The evidence is in `tape_comparison.json`, `tests/test_cee.py::test_c2_cme_signals_regenerate_e1_set_exactly`, and
`e1/cme_rebuild.json`.

| Check | Result |
|---|---|
| Sessions | CME tradeable 992, LSE 991, both 970 |
| Minute closes on common sessions | Equal 38%; differ by > 1 tick 12.8%, or **9.7% outside roll weeks**; > 5 points 3.3% |
| Sessions with median difference > 2 points | 40 sessions, 36 of them in roll weeks: the two vendors switch contracts on different days |
| LSE volume / CME volume | median 0.72 (p10 0.71, p90 0.74). LSE carries about 72% of CME volume |
| Prior-day value-area levels | median \|Δ\| 0.25 points; > 1 point on 14–19% of sessions; > 5 points on 6–7% (VAL, VAH, POC) |
| BV2-VA signals on common sessions | CME 3,311, LSE 3,366, **identical 2,845**; Jaccard 0.74. CME-only 466, LSE-only 521 |
| Implementation | The frozen signal code on the CME grid, with E1's session rules (cross-contract prior-day rule, degraded-day exclusion), **reproduces the stored E1 signal set exactly** |

**Conclusion.** The two tapes are the same market but **not interchangeable** at the level this strategy uses:
* about one signal in four differs;
* value-area levels differ by more than 1 point on about 1 session in 6.

LSE results must **not** be assumed to transfer. C2 therefore recomputes everything on CME.

## 1. Step R0: implementation and transfer check (the first outcome computation; runs before any condition)

1. **LSE reproduction.** Frozen `v2.py` sequencing (BV2-VA-4R and BV2-VA-VW, at most 3 trades per session, base
   costs), run on the guarded LSE DEV slice. It must reproduce the published V2 DEV results **exactly**:
   * BV2-VA-4R: n = 1,234, mean −0.0846 R;
   * BV2-VA-VW: n = 1,234.

   A mismatch stops the pilot and is reported.
2. **CME run.** The same code on the CME grid with E1 session rules: n and mean R.
3. **Paired comparison** on identical signals:
   * the median |ΔR|;
   * the share of trades whose sign agrees.

**Reporting.** Whether the CME unconditional mean lies inside the LSE 95% interval is reported. The pilot then
proceeds on CME whatever the result: the LSE result is history, not the reference.

## 2. Conditions (A: prespecified; session-level; known at or before the earliest entry, 09:45)

Primary variant: BV2-VA-4R. VW is reported as a sensitivity.

| ID | Condition | Mechanism (auction theory) | Seen before for FB? |
|---|---|---|---|
| C2-a | Open inside the prior value area: 0 ≤ open_vs_va ≤ 1 | Balanced auction; value accepted | No (it was EX1 H3 for S3, a different family) |
| C2-b | on_range low (causal tercile) | No overnight imbalance | No |
| C2-c | prev_eff low | Rotational prior day | No |
| C2-d | No FOMC, NFP or CPI that day | No information shock | No |
| C2-e | \|gap\| low | Balanced open | No |

**Time of day.** Trades from 10:30 to 14:30 against others are reported **descriptively** only: the evaluator's
inference unit is the session.

**Falsification tests for the auction-theory explanation.** The effect must be:
* larger when C2-a, C2-b and C2-e hold;
* **non-positive** on their complements (open outside value, high gap).

A uniform effect across conditions refutes the mechanism-specific reading.

## 3. Statistics, multiplicity, grading, exploration

**Statistics, grading and exploration** are identical to C1 (`C1_SPEC.md` §3, §5 and §6), with three differences:
* sessions are the CME tradeable DEV sessions;
* net points = R × 12.5 (the frozen B stop);
* the exploratory discovery includes only features known by 09:45.

**Multiplicity.**

| Scope | m |
|---|---|
| Within the pilot | 5 |
| Family | 19: the 5, plus the 14 prior B-family p-values (B, N1-B and V2 BV2 rows) in `ex1_results.json["prior_pvalues"]` |

**Independence.** The B family's VAL results (LSE) were computed and viewed, so VAL is **not** independent for
C2. Only CME 2010–2016 would be (not held; $9.05 at the earlier quote).

## 4. Power

* **Spread:** 1.586 R per signal (from the published BV2-VA interval).
* **Trades:** about 36% of signals become trades after sequencing (1,234 / 3,414).
* **Clustering inflation:** 1.2.

**Smallest detectable difference** (80% power):

| Conditions | Family Holm | Pilot Holm |
|---|---|---|
| Tercile and value-area conditions | about 0.41–0.44 R (5–5.5 points) | 0.36–0.38 R |
| C2-d | 0.63 R | — |

C2-d's off-condition group is small (137 trades).
