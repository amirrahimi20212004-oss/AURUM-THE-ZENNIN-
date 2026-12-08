# Phase 8: Governance Ratification and Authorised Follow-Through — Consolidated Report

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Base | `5d8d021` (Phase 7) |
| Branch | `claude/wonderful-gauss-o1nb5r` |
| Authority | Owner Phase 8 instruction: §A directions A1–A16, §B (one synthetic re-run), §C–§E (versioned documentation and specifications), §G (integrity) |
| Overall | **All authorised work completed.** One synthetic execution, accepted. **No existing file modified.** No real or protected data, no network, no vendor call, no purchase, no SUI-2 gate run, no freeze, no B4 selection |

## 1. Exact changes

**No existing file was modified or deleted.** `git diff --diff-filter=MDR 5d8d021` is empty. All changes are new files.

| Commit | Type | Files |
|---|---|---|
| `67b1a17` | Code (authorised, §B) | `research/mbil/sui2/rerun_null_replicates_v1.py`: the re-run wrapper, committed and pushed **before** its execution |
| `7645431` | Synthetic output (§B) | `research/mbil/sui2/out_null_replicates_v1/`: `acceptance.json`, `null_replicates.json`, `review_figures.json`, `HASH_RECORD.json` |
| *(this commit)* | Documentation (§A, §C–§E) | The seven documents in §2 and this report |

## 2. New versions and hashes (sha256)

| File | Content | Directions | sha256 |
|---|---|---|---|
| `research/mission/GMI_GOVERNANCE_ADDENDUM_v2.md` | Adopted GR-36 (+ .a / .b / .c), GR-33 (+ GR-33.L), S-2, C-1 … C-6, GR-35, T-1; adoption record | A1–A9, A15 | `a1ec4964a35a4997156f5c757d46fab031344a06890ec95344ec7455994ed094` |
| `research/mission/GR36_TEST_REGISTER.md` | The authoritative GR-36 suite list, with file hashes | A4 | `012dd22a93fd11a9e88a6e69d3a73cc0c11d1c8f7858bb18022d96ea91cb32e9` |
| `research/mission/GR35_TAXONOMY_REGISTER.md` | The layered taxonomy (design only); GOV-GR35-K5 withdrawn | A8, A9 | `8ee1a899cd8c425ef7d915c3907621cfe0873c04b5fa74e1d45aaae1786ff19b` |
| `research/mbil/SUI2_FREEZE_GOVERNANCE.md` | SUI-2 Option 3, with the defect and new-study-ID provisions | A10 | `31479bf11d69472074b485c43219795efa677ccd47cd5269e52c3a637e2a3bf3` |
| `research/oimsi/e1/OIMSI_E1_DESIGN_SPEC_v0_4.md` | E1 v0.4: Option E, paired estimator, alpha, sizing, horizon, statistical review, terminology | A11, A13, §D | `f0ab75c97b79b5aa31449f9ec876035ce0d4fc11c4ec803bc8e5ec695db5119f` |
| `research/eid/EID6_E1_MEASUREMENT_SPEC_v3.md` | EID6 coverage framework (provisional), four classes, verdict terminology | A11, A12, A14, §E | `f008453fc162b88d77e590be2dc1992eff2d678a990f9c6734aea7d2934e825c` |
| `research/gmi_review/PHASE4_ERRATA.md` | E4-1, E4-2 (exact Phase 7 wording), plus status notes | A16 | `949161c207360ad6ac0667874f0a3aa171cdf8c9f96fb65eaa2f311c2861229c` |
| `research/mbil/sui2/rerun_null_replicates_v1.py` | Re-run wrapper | §B | `23c5d6e6532797f2be6a1fde4969e283745b1d22ddd142e3fda689cfefc8e44d` |
| `…/out_null_replicates_v1/acceptance.json` | Acceptance record | §B | `4e8af6024e39f57fbf6992441ef93f9bd3b97f67a9647f3400d59f21f6ef3fa6` |
| `…/out_null_replicates_v1/null_replicates.json` | Per-replicate and per-session counts | §B | `0481d6f11fa20cb13bcbb61ee57433b6fb514c0c676a2e8495e738d1b0efdb6e` |
| `…/out_null_replicates_v1/review_figures.json` | Dispersion and candidate thresholds (review only) | §B | `ebbe8d617a8c9e7cd9c3c9dbff1d3a7fd47ad45ef565e3acbd24ed5bbd43249b` |
| `…/out_null_replicates_v1/HASH_RECORD.json` | Hash record of the run | §B | `523d252bd4cc6519ba6a9b8c56fbdd069bb9f5b52498df2934ab7982214e79c7` |

**Preserved unchanged:**
* earlier records: `GMI_GOVERNANCE_ADDENDUM_v1_DRAFT.md`, the Phase 4 package (`1d89bff`), OIMSI-E1 v0.3 (sha256 `4e40a4ac…35d9a7`), the EID6 prereg, clarification and clarification v2;
* frozen records: all SUI-2 v1.0 files, including `derive_sui2.py` (`189f9310…`) and `out_derivations_v2` (`958dc488…`);
* ratified records: `AURUM_GOVERNANCE_REQUIREMENTS.md` and `GMI_RATIFICATION_RECORD.md`.

**GR-36 text check:** the adopted GR-36 body is word-identical to Phase 4 §B.1 lines 150–165 (re-wrapped only).

## 3. Synthetic re-run SUI2-NULL-REPLICATE-RERUN-1

### 3.1 Execution

| Item | Value |
|---|---|
| Command | `python3 -I -B research/mbil/sui2/rerun_null_replicates_v1.py` |
| Start / end (UTC; self-attested, T-1) | 2026-11-20T20:45:07Z / 20:46:54Z (1 min 47 s) |
| Environment | Python 3.13.18, NumPy 2.5.3 |
| Seed | 20261121 (derivation). The gate seed 20261122 was not used |
| Stream | The seven preceding scenarios (CE_onset_w4, NE_onset, CE_spike_normalisation, EN, DB_balance, DB_reversal, BD_onset; 4,000 replicates each), then null_w4 (1,000 × 40), in the original order |
| Data | Synthetic, from the frozen SUI-1 generator. GMI-1 isolation hook active: **0 violations** |
| Frozen-file checks before running | `derive_sui2.py` and `out_derivations_v2/sui2_derivations.json` match `FREEZE_RECORD_SUI2_SPEC.json`; `G.frozen_hash_check()` passed |

### 3.2 Acceptance result: **PASSED (all 12 checks true)**

| Check | Result |
|---|---|
| CE_onset_w4, NE_onset, CE_spike_normalisation, EN, DB_balance, DB_reversal, BD_onset equal the stored values exactly | 7 / 7 true |
| Pooled null_w4 equals the stored value exactly (40,000 sessions; C→E 0.0003, N→E 0.025025, E→N 0.026875, B→D 0.00985, D→B 0.00895) | true |
| Per-replicate sums equal the pooled rates | true |
| 1,000 replicates, 40,000 sessions | true |
| Seed equals the stored seed | true |
| No data-isolation violations | true |

### 3.3 Output (for B4 review; **no option selected**)

The per-replicate rate is the confirmed count divided by 40 sessions. Thresholds are upper ("≤") bounds at gate size
(200 replicates × 40 sessions):
* B4-a: `p + 3·√(p̃(1−p̃)(1/8000 + 1/40000))`;
* B4-b: replicate denominators;
* B4-c: `p + 3·√(s²/200 + s²/1000)`, with s the empirical SD of per-replicate rates.

| Transition | Mean rate | SD empirical / binomial | Variance ratio | Replicates with 0 events | B4-a | B4-b | B4-c |
|---|---|---|---|---|---|---|---|
| C→E | 0.00030 | 0.00272 / 0.00274 | 0.99 | 988 / 1000 | 0.00289 | 0.01669 | 0.00093 |
| N→E | 0.02503 | 0.02487 / 0.02470 | 1.01 | 365 | 0.03076 | 0.06132 | 0.03081 |
| E→N | 0.02688 | 0.02601 / 0.02557 | 1.03 | 339 | 0.03282 | 0.06445 | 0.03292 |
| B→D | 0.00985 | 0.01527 / 0.01561 | 0.96 | 668 | 0.01348 | 0.03280 | 0.01340 |
| D→B | 0.00895 | 0.01475 / 0.01489 | 0.98 | 694 | 0.01241 | 0.03084 | 0.01238 |

**Facts for the B4 review:**
1. **No overdispersion was found.**
   * The variance ratios are 0.96–1.03.
   * With 1,000 replicates, a variance ratio has an SE of about √(2/999) ≈ 0.045, so every ratio is within about one SE of 1.
   * The within-replicate dependence that Phase 4 feared for B4-a is not visible in these counts.
2. **B4-c ≈ B4-a for N→E, E→N, B→D and D→B** (differences ≤ 0.0001). B4-b is about twice as loose for all five.
3. **C→E is the only transition where the options differ materially.**
   * Under B4-a, the p̃ clamp (0.005) sets the threshold at 0.00289, about 23 events in 8,000 gate sessions.
   * B4-c gives 0.00093, about 7.5 events.
   * At the expected 2.4 events (Poisson), a correct engine would exceed 7 events with probability ≈ 0.0033 under B4-c, and essentially never under B4-a.
   * The derivation's C→E rate itself rests on 12 events.
   * Whether C→E keeps a floor (the clamp) or takes an exact Poisson rule is an owner question if B4-c is chosen.
4. **B4 remains undecided** (§F).

## 4. Tests and mutation results

| Check | Result |
|---|---|
| ACI suite `python3 -I -m pytest research/aci/tests` | **57 passed** |
| Mutation tests (`test_phase1_corrections.py -k mutant`) | **5 / 5 passed** (each mutant detected) |
| SUI-1 / GMI-1 suite `research/mbil/sui1/tests` | **64 passed** |
| Freeze records | SUI2_SPEC 15, SUI1_V1_2 7, GMI1_D1_CODE 16, SUI1_D2_CODE 5, SUI1_PREREG_v1_1 13, OIMSI_E0 10 files: **0 mismatches** |
| D2 verdict (`research/mbil/sui1/out_d2/d2_results.json`) | **INSUFFICIENT_EVIDENCE** (unchanged) |
| OIMSI-E0 | Report `def9b6cd…`, results `98f4f4ba…`: unchanged |
| Registry / findings map | 118 / 113 rows; identical to `9afa7de` |
| GR-36 test register | Matches the current files (the hashes were taken from them; the ACI tests are unchanged since `688933a`) |

## 5. Scope compliance

| Boundary | Status |
|---|---|
| Real, historical or protected market data | **Not accessed** |
| Network, vendor calls, source access (S1, S4, others) | **None** |
| Purchases, hosting, paid AI, external timestamp infrastructure | **None; £0** |
| SUI-2 gate run; SUI-2 v1.1 freeze; B1–B4 ratification | **None** |
| OIMSI-E1 or EID6-E1 execution; options purchase | **None** |
| GMI-3, prediction ledger, forecasting, live trading | **None** |
| Existing code | **Unchanged** (only the new wrapper was added) |

## 6. Deviations and interpretations (reported for the owner)

1. **Launch failure before the authorised execution.**
   * The first launch command wrapped the script in `/usr/bin/time`, which does not exist in this environment.
   * The shell exited with 127 before Python started. No output directory was created and no code ran.
   * The script was then launched once without the wrapper. That is the single execution reported in §3.
2. **GR-33.L wording** was written in Phase 8 to meet A5's condition. **Owner confirmation of that wording is requested** (§7).
3. **C-1, C-3, C-5 and C-6 are adopted conditionally.**
   * They resolve conflicts involving GR-31 / GR-32, GR-37, S-1 and P-1, none of which was adopted.
   * They are recorded as taking effect when those clauses are ratified.
4. **OIMSI-E1 v0.4, review item R-b (a refinement of Phase 7).**
   * The confirmatory study is sized on the fixed δ_C = 7.7 pp, not on a shrunk exploratory estimate.
   * The exploratory data supply only the design quantities, which avoids the winner's curse.
   * **Owner confirmation requested.**
5. **OIMSI-E1 v0.4, review item R-a (finding).**
   * v0.3's week-block bootstrap was already paired by construction. Only its MDE used the unpaired formula.
   * C(i) therefore makes the pairing explicit in the variance, the reporting and the sizing. It does not change the point estimator.
6. **OIMSI-E1 v0.4 verdict wording.** "An observed CI that includes 0" becomes NO_EXPLORATORY_SIGNAL, not INCONCLUSIVE. INCONCLUSIVE is kept for NOT_RUN and insufficient samples, which is consistent with the K-8.3 vocabulary.
7. **Re-run review figures.** `review_figures.json` adds candidate thresholds under B4-a / b / c beside the per-replicate rates. These are descriptive aids for the B4 review; nothing is selected.
8. **T-1** is recorded as a documentation rule. No code label was changed.

## 7. Remaining decisions (none taken here)

| Area | Decision |
|---|---|
| SUI-2 | B1, B2, B3 and B4 final selection (B4 with §3.3; including a possible C→E rule); then SUI-2 v1.1, its freeze, and the gate run (each separately) |
| Governance | Confirm the GR-33.L wording. Ratify or reject GR-31, GR-32, GR-34, GR-37, S-1, P-0 and P-1 (still drafts). The GR-32 mechanism (Phase 7 K-11) |
| ACI | Authorise or not an axis-level schema alignment with the GR-35 taxonomy (K-5). Optionally, code labels for T-1 |
| OIMSI-E1 | Confirm R-b; resolve R-1 … R-7 (v0.4 §12); E-2 options purchase; authorisation to draft the exploratory preregistration; later, all confirmatory prerequisites (v0.4 §11.7) |
| EID6-E1 | F-1 (V2-1 … V2-8); S1 VERIFY, then O-1 … O-5; S1 DOWNLOAD; S4; finalise the provisional four-class framework; a new prereg version carrying the §6 verdict terminology |
| Deferred by §F | All source access, downloads, purchases, executions, GMI-3, prediction ledger, forecasting, live trading, hosting, paid AI, external timestamp infrastructure |
