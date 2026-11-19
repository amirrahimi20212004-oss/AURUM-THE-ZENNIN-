# GMI-1 / SUI-1 D2 Report: Single Historical Evaluation (CME NQ 2010–2021)

| Field | Value |
|---|---|
| Date | 2026-11-19 (run started 07:54:37 UTC; runtime 1,864 s) |
| Authority | Owner message "GMI-1 — D2 HISTORICAL EVALUATION AUTHORIZATION" |
| **Verdict (A4)** | **INSUFFICIENT_EVIDENCE** |
| Why | Integrity criteria F1, F5 and F6 all pass. **C→E has fewer than 100 confirmed transitions in both segments (71 and 65)**, so those cells cannot be characterised. **B→D is sufficient in both segments (170 and 119), and F4 passes in both** |
| Implementation | Frozen SUI-1 v1.2: engine / state / transitions unchanged (D1 code record `0a5235e6…`); v1.2 record `136b4bee…`; D2 code record `5d705802…` (frozen before data, commit `d5ed573`) |
| Data | The two held CME NQ files only, hashes verified: `1aa81ebb…` (2010–16 NQ.FUT), `ee2435ea…` (2017–21 NQ.c.0). No 2022+, LSE, download, paid service or trading |
| Cost | £0 |

## Governance disclosures

1. **The D1 synthetic validation was not entirely blind.**
   * The SYN-4 v1.2 expectation (0.7342) was derived after the v1.1 observed value (0.734) was known.
   * The derivation used independent code and an independent seed (v1.2 report §3), but the outcome was known.
2. **D2 operational details were fixed before data in `SUI1_D2_EXECUTION_SPEC.md`.** It covers the truncation sample,
   bootstrap computation, M8 sampling and outputs. It changed no definition, threshold or metric.
3. **A synthetic end-to-end smoke test of the D2 runner was executed before the code freeze.** It used scratch outputs,
   with integrity checks off and no market data. Its verdict was not used for anything.

## 1. Data integrity and session verification

| Check | A 2010–2016 | B 2017–2021 | Expected | Result |
|---|---|---|---|---|
| Total sessions | 1,684 | 1,228 | 1,684 / 1,228 | ✔ |
| Included (≥ 380 RTH bars, single contract) | 1,591 | 1,163 | 1,591 / 1,163 | ✔ |
| **Evaluation set** (included + 20-session baseline) | **1,571** | **1,143** | **1,571 / 1,143** | ✔ |
| Session-by-session equality with TPI `session_audit.csv` | Equal | Equal | Equal | ✔ |

**Data-quality exclusions:**

| Reason | A | B |
|---|---|---|
| Short sessions (< 380 RTH bars) | 93 | 65 |
| No baseline (first 20 included sessions) | 20 | 20 |
| Intra-session contract change | 0 | 0 |

**Evaluation-set bar quality:**

| Measure | A | B |
|---|---|---|
| LOW_QUALITY | 0.005% of 20,423 evaluations | 0% of 14,859 |
| INVALID_BAR | 0% | 0% |

## 2. A4 criteria

| ID | C→E \| A | B→D \| A | C→E \| B | B→D \| B |
|---|---|---|---|---|
| **F1** causal truncation (1,300 per segment) | 0 mismatches | (same run) | 0 mismatches | (same run) |
| **F2** CONFIRMED ≥ 100 | **71: INSUFFICIENT** | 170: sufficient | **65: INSUFFICIENT** | 119: sufficient |
| F3 mean confirmed changes per session (diagnostic; 3.0 reference) | vol_change 1.09 | directionality 1.88 | vol_change 1.14 | directionality 1.83 |
| **F4** median t₁−t₀ ≤ 2 and share ≤ 2 ≥ 0.50 | n/a (insufficient) | **pass** (median −1; share 0.94) | n/a | **pass** (median −1; share 0.89) |
| **F5** rebuild content hash (independent second pipeline) | `f389dcc9…` = `f389dcc9…` | | `fe80573b…` = `fe80573b…` | |
| **F6** leakage | Allow-list 0 violations; mutation: hash identical (A, B); side-store rows visible `as_of` the last record: 0; F1 pass | | | |

**Verdict:** NOT_FEASIBLE does not apply (F1, F5 and F6 pass). F2 fails in 2 of 4 cells, so the verdict is
**INSUFFICIENT_EVIDENCE**.

**Per-cell status:**

| Cell | Status |
|---|---|
| C→E \| A | INSUFFICIENT_EVIDENCE |
| C→E \| B | INSUFFICIENT_EVIDENCE |
| B→D \| A | SUFFICIENT, F4 pass |
| B→D \| B | SUFFICIENT, F4 pass |

## 3. Transition metrics (evaluation set; 95% session-bootstrap intervals, B = 10,000)

| Metric | C→E \| A | B→D \| A | C→E \| B | B→D \| B |
|---|---|---|---|---|
| Candidates | 369 | 562 | 236 | 355 |
| CONFIRMED / FAILED_REVERTED / FAILED_OTHER / CENSORED | 71 / 7 / 218 / 73 | 170 / 46 / 154 / 192 | 65 / 2 / 125 / 44 | 119 / 25 / 95 / 116 |
| CONFIRMED per 100 sessions | 4.5 | 10.8 | 5.7 | 10.4 |
| **M2** confirmation rate (CENSORED excluded) | 0.240 [0.194, 0.287] | 0.459 [0.410, 0.510] | 0.339 [0.272, 0.407] | 0.498 [0.438, 0.557] |
| **M3** false alarms (FAILED_REVERTED) per 100 sessions | 0.45 [0.13, 0.83] | 2.93 [2.10, 3.76] | 0.17 [0.00, 0.44] | 2.19 [1.40, 3.06] |
| **M4** confirmed / raw changes per session (flapping) | 1.09 [1.05, 1.14] / 1.63 | 1.88 [1.83, 1.94] / 3.95 | 1.14 [1.08, 1.20] / 1.59 | 1.83 [1.76, 1.89] / 3.75 |
| **M5** latency t₂−t₁, mean [CI]; median | 2.27 [2.11, 2.42]; 2 | 2.27 [2.06, 2.48]; 2 | 2.40 [2.24, 2.56]; 2 | 2.07 [1.85, 2.29]; 2 |
| M5 distribution (bars: count) | 1: 9, 2: 34, 3: 28 | 1: 78, 2: 25, 3: 27, 4: 24, 5: 15, 6: 1 | 1: 6, 2: 27, 3: 32 | 1: 54, 2: 29, 3: 15, 4: 16, 5: 5 |
| **M6** t₁−t₀ (RETROSPECTIVE): n; t₀ NA; median; share ≤ 2 [CI] | 64; 7; 0; 0.94 [0.87, 0.99] | 132; 38; −1; 0.94 [0.89, 0.98] | 59; 6; 0; 0.95 [0.89, 1.00] | 96; 23; −1; 0.89 [0.82, 0.95] |
| **M9** signal dispositions: OPENED / SUPPRESSED / NO_SOURCE | 369 / 202 / 3,424 | 562 / 326 / 444 | 236 / 165 / 2,968 | 355 / 234 / 460 |
| **M10** reversions after confirmation (share of confirmed; median delay) | 2 (0.03; 6.5) | 42 (0.25; 5.5) | 2 (0.03; 4.5) | 26 (0.22; 6.0) |

### Interpretation (descriptive; no claim about prediction or profitability)

* **C→E is rare and mostly unconfirmed.**
  * 86% (A) and 88% (B) of C→E triggers (ρ ≥ 1.5) occur with **no preceding confirmed compression** (NO_SOURCE
    3,424 of 3,995 in A; 2,968 of 3,369 in B). Most single-bar expansions do not follow a compression state.
  * Of the resolved candidates, most end FAILED_OTHER (218 vs 7 FAILED_REVERTED in A). After a spike the confirmed
    state usually returns to `neutral`, not `contracting`.
  * This is the even-window median behaviour identified in the D1 diagnosis. The definition is unchanged, as
    instructed.
* **B→D is about twice as frequent, with a confirmation rate near 0.46–0.50.**
  * About a third of candidates are CENSORED: they arise late in the session, and candidates never cross sessions.
  * About a quarter of confirmed B→D transitions revert to balanced within the session (M10).
* **Flapping is low.** Confirmed values change 1.1–1.9 times per session, against 1.6–3.9 raw changes, so the
  2-evaluation hysteresis roughly halves label changes. All are well under the 3.0 diagnostic reference line.
* **Retrospective delay (M6, F4) needs care.**
  * Negative values mean the retrospective mean-shift onset t₀ is estimated *after* the real-time first signal t₁.
  * For B→D, 58% (A) and 57% (B) of defined delays are negative. Only 36% / 31% fall in [0, 2], and 6% / 11% exceed
    2 bars.
  * The frozen F4 criterion (median ≤ 2 and share ≤ 2 ≥ 0.50) counts negative delays as "≤ 2", so it is met.
  * That shows the real-time signal is rarely *late* relative to the retrospective onset. It does not show close
    agreement between the two times.
  * This is a property of the preregistered criterion, reported without reinterpreting the verdict.
  * t₀ is NA (window shorter than 8 valid bars) for 22% / 19% of confirmed B→D, mostly near session edges.

## 4. Results by year (evaluation set; CONFIRMED / FAILED_REVERTED / FAILED_OTHER / CENSORED)

| Year | Sessions | C→E | B→D |
|---|---|---|---|
| 2010 (from Jun) | 120 | 8 / 5 / 21 / 7 | 11 / 1 / 13 / 16 |
| 2011 | 244 | 11 / 0 / 34 / 11 | 24 / 7 / 22 / 28 |
| 2012 | 238 | 7 / 0 / 34 / 14 | 23 / 7 / 27 / 34 |
| 2013 | 239 | 10 / 0 / 27 / 9 | 27 / 9 / 21 / 26 |
| 2014 | 237 | 16 / 2 / 28 / 11 | 28 / 9 / 24 / 29 |
| 2015 | 246 | 12 / 0 / 33 / 9 | 33 / 5 / 21 / 32 |
| 2016 | 247 | 7 / 0 / 41 / 12 | 24 / 8 / 26 / 27 |
| 2017 (from Apr) | 164 | 11 / 1 / 15 / 4 | 16 / 5 / 13 / 16 |
| 2018 | 244 | 11 / 0 / 34 / 11 | 26 / 2 / 22 / 29 |
| 2019 | 245 | 17 / 0 / 31 / 10 | 26 / 4 / 21 / 20 |
| 2020 | 243 | 15 / 0 / 22 / 10 | 21 / 6 / 22 / 30 |
| 2021 | 247 | 11 / 1 / 23 / 9 | 30 / 8 / 17 / 21 |

Rates are stable across years. No year dominates either type.

**By `vol_stratum`** (diagnostic): full counts are in `d2_results.json`.

| Segment | Low | Normal | High | Insufficient (first 250) |
|---|---|---|---|---|
| A sessions | 111 | 858 | 352 | 250 |
| B sessions | 152 | 352 | 389 | 250 |

**Time of day** of t₁ (M7): spread across all 13 bars. B→D is somewhat more frequent at the 10:00 bar (66 in A, 41 in
B).

## 5. Agreement with existing regime classifications (M8; DIAGNOSTIC, UNVALIDATED adaptation)

| Item | A | B |
|---|---|---|
| Sampled evaluations | 2,000 | 2,000 |
| Governed label computable (≥ 600 chain-local bars) | **69** | **23** |
| Governed INSUFFICIENT_HISTORY | 1,931 | 1,977 |
| Both labelled (SUI-1 not uncertain / transition; governed not uncertain) | 36 | 13 |
| Agreement where both labelled | 0.17 | 0.00 |

**M8 is essentially uninformative. This is a limitation of the frozen D2 execution choice, not a result.**
* The spec required the governed engine's own burn-in (12 × 50 = 600 bars) on **chain-local** bars.
* Chains break after every short session (93 in A, 65 in B), so chains are typically far shorter than 600 30-minute
  bars.
* On the few computable cases, the governed raw table mostly labels trend or balanced where SUI-1 projects
  balanced_range or compression. With n = 36 and n = 13, no conclusion is drawn.
* A meaningful comparison would need a different, separately authorised design (e.g. governed features with
  cross-chain history or a shorter burn-in). It was not attempted.
* `analytics.regime` and `mr1.conditions` were out of M8 scope (spec §3).

**SUI-1 projection distribution** (sample; full cross-tab in `d2_results.json`):

| SUI-1 projection | A | B |
|---|---|---|
| `uncertain` (largely `intermediate` directionality) | ~45% | ~41% |
| `balanced_range` | ~27% | ~28% |
| `transition` | ~13% | ~11% |
| `compression` | ~9% | ~11% |

## 6. Reproducibility, leakage and isolation evidence

| Check | Result |
|---|---|
| Pre-run hash checks | v1.1 frozen files, D1 code, v1.2 files and D2 code all matched; data files matched the prereg pins |
| Engine content hashes | A `f389dcc9…969d7` (29,186 records); B `fe80573b…b4801` (21,713 records) |
| F5 rebuild | Independent second load → sessions → engine: identical hashes |
| F1 truncation | 2,600 truncations (200 seeded sessions × 13), 0 mismatches (1,816 s) |
| F6 | AST allow-list clean; mutation (941 / 598 retro rows + injected t₀ + injected outcomes): identical hashes; 0 side rows visible `as_of` |
| D2 isolation hook | Opens under `/home/user/aurum_data`: only the two pinned data files and the D2 output directory; **0 refused**. (Python-level opens only) |
| Outputs | `research/mbil/sui1/out_d2/d2_results.json` (write-once); `d2_run.log`. Large outputs: `/home/user/aurum_data/mbil/sui1_d2/` (outside git): `records_A…jsonl.gz` `457170bd…`, `records_B…` `652d430c…`, `retro_A…` `cb3d70fb…`, `retro_B…` `a70e05b0…` |
| Environment | Python 3.13.18, numpy 2.5.3, pandas 3.0.5 |

## 7. What this does and does not show

**Shown:**
* The SUI-1 v1.2 state and transition machinery runs causally and reproducibly on 2,714 real sessions, with zero
  look-ahead mismatches and zero leakage.
* It produces stable, low-flap state records and versioned transition events with every lifecycle event preserved.
* B→D transitions are frequent enough to characterise. Their real-time first signal is rarely late relative to a
  retrospective onset estimate.

**Not shown:**
* C→E cannot be characterised: insufficient evidence in both segments.
* Nothing about prediction, returns or profitability. No outcome was computed.
* Nothing about agreement with the governed regime engine (M8 uninformative).
* 2010–2021 is previously explored data. This is a feasibility study, not independent confirmation.

## 8. Status

| Item | Status |
|---|---|
| D2 | **Complete. Verdict INSUFFICIENT_EVIDENCE** (C→E insufficient; B→D sufficient with F4 pass; integrity pass) |
| Further SUI-1 work (C→E redesign, M8 redesign, MTI-01), GMI-3, prediction ledger, forecasting | **Not authorised** |

**Stopped. Awaiting further authorisation.**
