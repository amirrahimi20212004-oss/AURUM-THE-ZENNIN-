# AURUM OMNIS — Governance Decision Package (OMNIS-OD-1 … OMNIS-OD-5)

| Field | Value |
|---|---|
| Version | **v3** (2026-12-06), final pre-authorisation review. Supersedes v2 and v1 of the same date. |
| Status | **Decision package only.** Nothing has been decided, authorised, implemented, run, downloaded or browsed. Repository unchanged (HEAD `749f37c`; `git status` clean). |
| Companions | `AURUM_OMNIS_PRE_IMPLEMENTATION_AUTHORIZATION_MATRIX.md` v3 (permissions and owner decision sheet); `AURUM_OMNIS_C9_EVIDENCE_GRADE_CORRECTION_PROPOSAL.md` (separate proposed correction, item 4 of the v3 review) |
| Execution boundary for this revision | Documentation only. No code, test, model, study or experiment run. No external access. No market-data rows or historical observations read. No forecast-file bytes read or hashed in this revision (integrity figures are carried from the v2 check, §1.5). Read: governance documents, source code, the MMF audit report, its JSON section names, dependency/freeze records, git metadata. |

## Labels

Every statement is one of:

| Label | Meaning |
|---|---|
| **VI / VR** | Verified fact, checked in the repository on 2026-12-06 (implementation / research artefact). Path and line given. |
| **PR** | Previously reported in a repository document; the document was read, the underlying claim was not re-derived. |
| **UNVERIFIED** | Cannot be established from repository evidence within this boundary. |
| **REC** | Recommendation of this package. Not a decision. |
| **OWNER** | Owner decision or owner statement. Only recorded when the owner has actually made it. |
| **UNRESOLVED** | Needs an owner decision (listed in Part 10). |

Citations use `file l.N`, with paths relative to `research/` unless they start at the repository root or name a scratchpad file.

**Naming.** The ACI proposal already uses OD-1…OD-7 for other items (`mission/ACI_ARCHITECTURAL_INTEGRATION_PROPOSAL.md` l.544–550), so this package uses **OMNIS-OD-n**. Overlaps: OMNIS-OD-2 = ACI OD-2 (l.545) and GMIS D10 (`mission/AURUM_DEPENDENCY_GRAPH.md` l.67); OMNIS-OD-3 = ACI OD-4 (l.547) and D12 (l.69); OMNIS-OD-4 = D11 (l.68). Any decision is recorded against both identifiers.

---

## Revision history

| Version | Date | Change |
|---|---|---|
| v1 | 2026-12-06 | First package |
| v2 | 2026-12-06 | Corrections C-1 … C-9 (owner's independent governance review) |
| v3 | 2026-12-06 | Corrections D-1 … D-12 below (owner's final pre-authorisation review) |

### Corrections in v3

| ID | Review item | Section | Correction from v2 |
|---|---|---|---|
| D-1 | 1 | §3.4, Part 7 | **First replay restricted to MMF T2 and T3.** T1, T4 and M-R2 removed from the first extraction authorisation (v2 had them "optional"). Reasons in §3.4. |
| D-2 | 1 | §1.5, §3.4 | **v2 C-4 overstated T3's downstream use.** VOL-EDGE pinned **T2 only** (`volatility_edge/stage0/FREEZE_RECORD_STAGE0.json` l.19, l.38). VCOD-1 was a **read-only design audit** that pinned the hashes of **all four** files (`vcod/VCOD1_DEPENDENCIES.json` l.17–20) and described them (`vcod/VCOD1_STAGE0_2_DESIGN_REPORT.md` l.156). A repository search found no other use of `forecasts_T3` (2026-12-06). T3's exposure rests on MMF's own evaluation of its outcomes (`two_model/EXPERIMENT_REGISTRY.csv` l.85). |
| D-3 | 1 | §1.5, §3.4 | Stated plainly that hash verification and historical exposure apply **equally to T1 and T4**. The T2/T3 restriction is a **scope-minimisation choice**, not a finding that T1/T4 fail a check. |
| D-4 | 1 | §3.1 | Replay purpose narrowed to **record integrity, extraction correctness and ledger functionality**. v2's allowance to recompute already-reported metrics "to confirm they match" is **withdrawn**. |
| D-5 | 2 | §3.5 | Permission 1.8 (column dictionary) given an exact may / may-not boundary. Header inspection limitation identified. Disclosed that the T2 header was already read in an earlier step. |
| D-6 | 3 | §4.3–4.5 | Forward anchoring rewritten as a mandatory six-step sequence, with a failure-handling rule for six failure cases and explicit FORWARD qualification criteria. No anchoring provider assumed. |
| D-7 | 3 | §4.6 | **New finding: timing conflict.** GR-03 requires `issued_time` ≤ target interval start (`mission/AURUM_GOVERNANCE_REQUIREMENTS.md` l.25). For MMF T2/T3 the input cutoff equals the target start (10:00 ET; `forecasting/audit/MMF_AUDIT.md` l.24–25). As defined, they cannot be issued and anchored before their target interval begins. **UNRESOLVED** (Q-4). |
| D-8 | 4 | Separate file; §1.4 | C-9 investigated. **Grade unchanged (E3, not E4); stated reason corrected.** Two conflicting E4 definitions found. Proposed correction is in the separate file; the audit report and roadmap are **not edited**. |
| D-9 | 5 | Part 9 | First authorisation tranche made explicit: 1.1, 1.3, 1.4, 1.7, 1.8, with what each does not imply. |
| D-10 | 6 | Part 8 | Governance-integrity confirmations added, each with its source. |
| D-11 | — | Labels | Added REC and OWNER labels so verified facts, recommendations and owner decisions are kept apart. |
| D-12 | — | §3.3 | Replay chain-head anchoring made conditional on an approved method (5.3). Without one, the head hash is only recorded in the run report. This removes a hidden dependency of 4.1 on 5.3. |

v2 corrections C-1 … C-9 remain in force except where D-1 … D-12 amend them (C-4 by D-2/D-3; C-9 by D-8).

---

## Part 1 — Verified governance baseline

### 1.1 Ratified planning baseline (VR)

| Item | Evidence | Finding |
|---|---|---|
| Ratification | `mission/GMI_RATIFICATION_RECORD.md` l.5–6 | 2026-11-19 |
| R1 | same, l.13 | Aurum = General Market Intelligence System |
| R2 | l.14 | "GMI is the umbrella architecture"; Market Intelligence Blueprint and MBIL-1 remain its underlying designs; MBIL corrections C1–C4 binding |
| R3 | l.15 | The six `mission/AURUM_*.md` documents (commit `9f2bca1`) are the ratified planning baseline |
| R4 | l.16 | GMI-1: "implement **only** the synthetic foundation" |
| R5 | l.17 | Verbatim in §1.3 |
| No parallel architecture | `mission/AURUM_MISSION_ARCHITECTURE.md` l.30 | "GMIS is the umbrella over both, not a third parallel architecture" |
| Capability contracts | same, l.75–86 | OBS, BRE, MSE, XMR, HDE, PIE, EME, DIE |
| OMNIS status | — | **Not ratified.** Scratchpad files only, never committed (VI: `git status` clean). |

### 1.2 GMIS milestones (`mission/AURUM_DEVELOPMENT_ROADMAP.md`) (VR)

The status line (l.6) reads "No milestone is authorised by this document". Each milestone received its own owner authorisation (`mbil/sui1/GMI1_D1_REPORT.md` l.6; `GMI1_D1_V12_REPORT.md` l.6; `GMI1_D2_REPORT.md` l.6).

| Milestone | Line | State |
|---|---|---|
| GMI-0 Ratification | l.15 | Done |
| GMI-1 SUI-1 D1 | l.16 | Done |
| GMI-2 One real-data run | l.17 | Done; INSUFFICIENT_EVIDENCE |
| **GMI-3 Prediction ledger, REPLAY re-emission** | l.18 | **Barred (R5)** |
| GMI-4 … GMI-7 | l.19–22 | Not started |
| **GMI-8 Forward observation; D12 feed (owner)** | l.23 | Not started |
| GMI-9; GMI-P | l.24–25 | Not started |

Dependencies (`mission/AURUM_DEPENDENCY_GRAPH.md`): D10 prediction ledger "Absent" (l.67); D11 verified rules "Missing … £0 (owner supplies)" (l.68); D12 forward feed "Absent … Unknown (owner decision)" (l.69).

### 1.3 Rules (VR)

**R5 verbatim** (`mission/GMI_RATIFICATION_RECORD.md` l.17):

> **Not authorised:** historical (2010–2021) evaluation, any 2022+ access, downloads, paid services, GMI-3, prediction-ledger development, new forecasting models, additional research experiments, modification of frozen research, deletion of duplicate modules, live trading

**Ratified requirements** (`mission/AURUM_GOVERNANCE_REQUIREMENTS.md`):

| Rule | Line | Requirement (quoted or closely paraphrased) |
|---|---|---|
| GR-02 | l.24 | `event_time`, `available_time`, `recorded_time` stored independently; never derived from each other; "`UNAVAILABLE` is a value" |
| **GR-03** | l.25 | "`PredictionRecord` hashed and appended before its target interval starts; `issued_time` ≤ interval start; append-only, hash-chained; **REPLAY vs FORWARD label** mandatory (a replay-issued prediction over a known period is never presented as a forward prediction)" |
| GR-04 | l.26 | `as_of(T)` the only replay read path |
| GR-14 | l.41 | Each confirmatory sample spent once per frozen batch; exposure ledger (PARTIAL) |
| GR-16 | l.43 | No raw market data in git |
| **GR-18** | l.50 | "Preregistration before data: frozen spec + code hash + synthetic tests passing + approval file; one run; defects stop the run (fix only with approval)" |
| GR-19 | l.51 | Multiplicity with family and programme K |

**Adopted by owner direction** (`mission/GMI_GOVERNANCE_ADDENDUM_v2.md`; status l.8; "None is edited" l.9): GR-33 (l.16, l.67–79), exploratory studies "without significance claims" (l.75–76). **GR-33.L** (l.81–86) awaits owner confirmation (`gmi_review/PHASE8_CONSOLIDATED_REPORT.md` l.131, l.151). **Drafts** (addendum l.23): GR-31, GR-32, GR-34, GR-37, S-1, P-0, P-1.

**Source access:** AR-8, "No blanket approval … Wait for source-specific approval before accessing it" (`gmi_review/AR8_SOURCE_ACCESS_SHEETS.md` l.6).

**Standing data restrictions:** 2022+ and holdout refused in code (`mbil/sui1/guards.py` l.4–6, l.23, l.28, l.49); LSE data barred (`gmi_review/WS_B_OIMSI_DESIGN.md` l.315).

### 1.4 Lab capabilities and test evidence (reconciled, unchanged from v2)

| Claim | Supporting evidence | Provenance | Label |
|---|---|---|---|
| ACI suite: 57 passed | `gmi_review/PHASE5_FINAL_INTEGRITY_REPORT.md` l.14; `aci/ACI_PHASE1_COMPLETION_REPORT.md` l.43 | Phase 5 run, 2026-11-20 | PR (report) |
| SUI-1 / GMI-1 suite: 64 passed | same report l.30 (no command shown) | Phase 5 run. Only saved log (`mbil/sui1/tests_pre_run.log`) shows 56 (earlier state) | PR (report) |
| 121 passed | One combined run in the 2026-12-06 audit session | **Not saved to any file**; per-suite split not observed | VI (session only) |
| Platform suite | Collection only: 4,870 collected, 406 errors (`psycopg` missing) | No platform test executed | **Platform verification: NONE.** 10,874 is **UNVERIFIED**. |

The two suites are disjoint, so 121 = 57 + 64 involves no double counting. The platform figure is never added.

**MMF audit (C-9, resolved by D-8):** `forecasting/audit/MMF_AUDIT.md` used import-independent code (l.7–8; VI by code inspection, see the separate correction file) to re-derive targets, features, scores and inference. **No model was fitted** (l.5). The grade remains E3, not E4. The stated reason is corrected in the separate proposal.

### 1.5 Existing forecast records: provenance

**MMF** (`forecasting/out_2010_2016/forecasts_T1..T4.csv`; 875 forecast rows each, PR: `forecasting/audit/MMF_AUDIT.md` l.33).

*Integrity (VI, checked during v2 on 2026-12-06; not re-hashed in v3):* the SHA-256 of all four files equalled the independently recorded hashes in `vcod/VCOD1_DEPENDENCIES.json` l.17–20 (T1 `9b082eb1…`, T2 `81b3fbc8…`, T3 `d1fd8a4b…`, T4 `210f9a26…`). The T2 hash also equals `volatility_edge/stage0/FREEZE_RECORD_STAGE0.json` l.38.

*Columns.* The T2 header was read (first line only) during v2: `day, refit_day, n_train, M0, M1, M1b, M2, M3, HAR, M4, M5, M3_d0401, y, y_1m, d_hat`. T1/T3/T4 headers: **UNVERIFIED**. Column dictionary: **none exists** (UNVERIFIED roles).

*Time evidence:*

| Field | Evidence | Status |
|---|---|---|
| Historical target date | `day` column | Available |
| Historical refit date | `refit_day`; `n_train` = eligible rows strictly before the refit day, 875/875 (PR: `MMF_AUDIT.md` l.26) | Available. **Training-order evidence, not issuance.** |
| Actual issuance timestamp | No forecast was published to an external observer before its outcome | **UNAVAILABLE** |
| Historical batch execution timestamp | Not recorded in the CSVs, `mmf_results.json` or `run_mmf_2010_2016.log` (VI, v2) | **UNAVAILABLE** |
| Git bounds (not execution time) | Freeze `c9786c6` 2026-11-12T06:22:56Z; results `bfbee27` 15:47:43Z (VI, `git log`); committer-reported | Bounds only |

*Downstream use and exposure (corrected, D-2/D-3):*

| File | Pinned or used by | Exposure basis |
|---|---|---|
| T1 | VCOD-1 design audit (hash pin, read-only): `vcod/VCOD1_DEPENDENCIES.json` l.17 | Outcomes evaluated in MMF (registry l.85) |
| **T2** | **VOL-EDGE Stage 0** (`volatility_edge/stage0/FREEZE_RECORD_STAGE0.json` l.19 `true`, l.38 hash); VCOD-1 pin l.18 | MMF GO target (registry l.85); downstream study input |
| **T3** | VCOD-1 pin l.19 only. **No other use found** (repository search for `forecasts_T3`, 2026-12-06) | MMF GO target (registry l.85) |
| T4 | VCOD-1 pin l.20 | Outcomes evaluated in MMF |

VCOD-1's design report describes the files' content (`vcod/VCOD1_STAGE0_2_DESIGN_REPORT.md` l.156) and records that they "were produced in one batch run on 2026-11-12" and "are not real-time records" (PR, same line).

**M-R2** (`market_intelligence/mr2/out_2010_2016/`): four files, `predictions.jsonl`, `evaluations.jsonl`, `forecasts.csv`, `mr2_results.json` (VI, directory listing). Direction model, verdict STOP (PR, `MMF_AUDIT.md` l.34). Its structure (hash-chained JSONL with a separate evaluation file, plus a CSV) differs from the MMF per-target CSVs. Its field mapping was **not** inspected in v3 (UNVERIFIED).

**AP-H23** (`academic/pilot/pilot_results.json`): aggregate metrics only (PR, v2); no per-day records. Not extractable.

**Conclusion (VR basis, REC wording).** No existing forecast is contemporaneous. All are frozen-specification, walk-forward, batch-generated, retrospective forecasts (`vcod/VCOD1_STAGE0_2_DESIGN_REPORT.md` l.156). No replay may present them otherwise (GR-03, l.25).

---

## Part 2 — OMNIS-OD-1: OMNIS and GMIS (unchanged in substance)

**Question.** Is OMNIS the vision/principles/desired-capability layer under the authority of the ratified GMIS baseline?

**Basis (VR):** R2 and R3 (`mission/GMI_RATIFICATION_RECORD.md` l.14–15); no parallel architecture (`mission/AURUM_MISSION_ARCHITECTURE.md` l.30).

**Alternatives:** A. OMNIS = vision, GMIS = authority. B. OMNIS supersedes GMIS (re-ratification). C. Two co-equal authorities. D. Defer.

**REC: A.**
1. **Precedence:** ratification records and adopted addenda > the six ratified mission documents > OMNIS.
2. **Entry path:** OMNIS requirement → written GMIS change proposal → new owner ratification record (no existing document edited; addendum precedent l.9) → separate per-milestone implementation authorisation.
3. **One authority:** OMNIS may not define record types, contracts or milestone order. Such roadmap sections are read as proposals to GMIS.

**Does not authorise:** any milestone, R5 change, commit or implementation. **Status:** resolvable (permission 1.1).

---

## Part 3 — OMNIS-OD-2: Historical forecast replay (revised, D-1 … D-5, D-12)

**Question.** Should R5 be narrowed, later and separately, to allow a one-off **historical audit** extraction of the stored MMF T2 and T3 forecast files into a REPLAY-labelled ledger, with no model execution and no market-data access? **Only the preparatory documents (1.7, 1.8) are in the first tranche. The amendment itself (4.1) is not.**

**Rule in force (VR):** R5 bars GMI-3, prediction-ledger development and historical evaluation (l.17). An explicit, narrow amendment would be needed.

### 3.1 What a historical replay may and may not establish (D-4)

| | A. Historical audit (the only activity proposed) | B. Retrospective validation | C. Prospective validation |
|---|---|---|---|
| Establishes | **Only:** (1) record integrity (source hashes, chain); (2) extraction correctness (field mapping, lossless separation); (3) ledger functionality (append, hash chain, mutation detection, REPLAY label) | Descriptive consistency only | Genuine out-of-sample skill, if preregistered and powered |
| Metrics allowed | Hash equality, row and field counts, structural checks. **No forecast-accuracy metric, no recomputation of reported metrics.** | Exploratory only (GR-33 l.75–76) | Confirmatory |
| Supports a skill or validation claim | **Never** | **Never** | Yes |

### 3.2 Replay record: six separate time and evidence fields (unchanged from v2)

| # | Field | MMF source | Rule |
|---|---|---|---|
| 1 | `historical_target_date` | `day` | Verbatim |
| 2 | `historical_refit_date` | `refit_day` | Verbatim; training-order evidence only |
| 3 | `actual_issuance_time` | none | Literal **`UNAVAILABLE`** (GR-02 l.24: "`UNAVAILABLE` is a value"). Never inferred from fields 1, 2 or 4. |
| 4 | `historical_batch_execution_time` | none recorded | Literal **`UNAVAILABLE`**; separate informational `repository_commit_bounds` (freeze `c9786c6`, results `bfbee27`; "committer-reported git dates; not an execution time") |
| 5 | `replay_audit_time` | Clock at extraction | Actual time of the audit run |
| 6 | `evidence_mode` | — | **`REPLAY`**, fixed, immutable (GR-03 l.25) |

Also carried: `source_file`, `source_sha256`, `source_row_index`, `target` (T2 or T3), `model_column`, `record_hash`, `prev_hash`. No field named or displayed as "issued", "published" or "forecast time" may hold a historical date.

### 3.3 Extraction feasibility and byte-preserving separation (design; D-12)

| Question | Assessment |
|---|---|
| Model execution needed? | No. Forecast values already exist in the CSVs. |
| Raw market data read? | No. `panel.csv` and the raw minute file are not read. |
| Derived outcomes read? | **Yes:** the CSVs contain `y`, `y_1m` (outcome values derived from market data). The amendment wording must name this explicitly (Q-2). |
| Inputs complete? | T2 header known; T3 header UNVERIFIED; column roles UNVERIFIED until 1.8 is approved and completed. |
| Integrity verifiable? | Yes: recorded hashes exist (`vcod/VCOD1_DEPENDENCIES.json` l.18–19). |

**Method (design, executed only under 4.1 + 6.2):**
1. Verify `sha256(source)` equals the recorded hash. Open read-only; never rewrite, move or re-save.
2. Write forecast-side columns to `replay_forecasts.jsonl`; outcome-side columns to a separate evaluator-only `replay_outcomes.jsonl`, both keyed by (`source_sha256`, `source_row_index`, `historical_target_date`).
3. Losslessness: re-join, re-serialise with the original header, order and original text tokens; the reconstruction's hash must equal `source_sha256`. If formatting cannot be reproduced, store each original line's hash per record. The original file remains the authority.
4. Re-verify source hashes after extraction.
5. Record the replay chain-head hash in the run report. **External anchoring of the replay head only if an anchoring method has been approved under 5.3**; otherwise none. 4.1 does not depend on 5.3.

### 3.4 Scope of the first replay: T2 and T3 only (D-1 … D-3) — REC

**Included:** `forecasting/out_2010_2016/forecasts_T2.csv`, `forecasts_T3.csv`.

**Excluded from the first extraction authorisation:** T1, T4, M-R2 (and AP-H23, not extractable).

| Reason | Evidence | Applies only to T2/T3? |
|---|---|---|
| T2 and T3 are the MMF GO targets | Registry l.85 (T2 and T3 results); `MMF_AUDIT.md` l.12 | **Yes** |
| Their source hashes are independently recorded and matched | VCOD-1 l.18–19; VOL-EDGE l.38 (T2) | No: T1/T4 also match (l.17, l.20) |
| They were referenced downstream | T2: VOL-EDGE + VCOD-1; T3: VCOD-1 hash pin only (D-2) | Partly: VCOD-1 pinned all four |
| Historical exposure rules out any independent-validation claim | Outcomes evaluated in MMF (registry l.85); GR-14 l.41 | No: applies to all four |
| M-R2 has a different record structure and needs its own mapping specification | Directory listing (§1.5); mapping UNVERIFIED | — (M-R2 only) |

**Conclusion (REC).** The restriction to T2/T3 is a **scope-minimisation choice**: two files are enough to prove integrity, extraction and ledger functionality, and they are the records most likely to be referred to later. It is **not** a finding that T1/T4 are deficient. T1, T4 or M-R2 would each need a later, separate approval; M-R2 would first need its own mapping specification (a future documentation permission, not offered now).

**Safeguards:** separate outcome store; REPLAY records barred from any confirmatory test, skill claim or leaderboard; any defect found is recorded as a finding and the source files are not modified; issuance and batch execution time stay `UNAVAILABLE`.

### 3.5 Permission 1.8: column-role dictionary boundary (D-5)

| 1.8 **may** | 1.8 **may not** |
|---|---|
| Inspect MMF source code and documentation (`forecasting/mmf_*.py`, `run_mmf.py`, `MMF_PROPOSAL.md`, `MMF_AMENDMENT_1.md`, `audit/MMF_AUDIT.md`) | Read any data row of any CSV, JSONL or panel file |
| Read the **header line only** of `forecasts_T2.csv` and `forecasts_T3.csv`, where code and documentation do not establish the column names | Recalculate any metric |
| Classify each column as **forecast**, **outcome** or **metadata** | Read raw market data |
| Produce a documented mapping citing the evidence (file and line) for each classification | Modify, move or re-save any existing file |
| | Hash or otherwise read full file contents (hash checks belong to 4.1) |

**Limitation (UNRESOLVED, Q-3).** Reading "the header line only" must be shown to have read no row beyond the first. A single-line read (for example `head -n 1`, with the command and byte count recorded) does this. Whether that satisfies the owner's boundary is the owner's call. **If header reading is not allowed**, column names rest on code and documentation alone, and any name not established there stays **UNVERIFIED** in the dictionary. Extraction (4.1) would then be blocked until a later approval resolves it.

**Disclosure:** the T2 header line was already read during the v2 revision (§1.5). No data row was displayed or used. T1, T3 and T4 headers have not been read.

**Known open classification:** `d_hat` (v2 called it forecast-side; it is a fitted parameter). 1.8 must classify it with evidence; it is not decided here.

### 3.6 Status

**Resolvable later**, subject to: an approved 1.7 specification; an approved and completed 1.8 dictionary; amendment wording covering derived outcomes (Q-2). **None of this is in the first tranche except 1.7 and 1.8 as documents.**

---

## Part 4 — OMNIS-OD-3: Prospective forward validation (revised, D-6, D-7)

**Question.** Should the forward prediction-and-observation protocol be approved **as a design** (F1), with no-network source research (F2)? F3–F5 are separate, later decisions.

**Rules in force (VR):** R5 (l.17); GR-02 (l.24); GR-03 (l.25); GR-14 (l.41); AR-8 (l.6); D12 (l.69).

### 4.1 Five separately approvable stages

| Stage | Permission | Grants data access | Grants implementation | Grants recording |
|---|---|---|---|---|
| F1 Protocol design approval | 1.3 | No | No | No |
| F2 Source research (no network) | 1.4 | No | No | No |
| F3 Source-specific access approval | 5.1-<source> | That source only | No | No |
| F4 Repository implementation approval | 6.4 | No | Recorder only | No |
| F5 Operational recording approval | 5.2 | Approved source | — | Yes |

**No prospective recording can begin without an intraday source approved at F3.** The frozen MMF models need intraday inputs (registry l.85). No candidate source is identified; LSE is barred. **F3 and F5 are UNRESOLVED.**

### 4.2 Record fields (design, unchanged)

`prediction_id`, `prev_hash`, `record_hash`; `evidence_mode` = `FORWARD` (GR-03); `issued_time`; `data_available_time` (GR-02); `instrument`, `contract`, `roll_rule_version`; `target`, `target_definition_hash`; `horizon`, `target_start`, `target_end`, `expires_at`; `point_forecast`, `uncertainty`, `benchmarks`; `model_version_hash`, `feature_version_hash`, `code_commit`, `config_hash`; plus the anchoring fields of §4.3. Outcomes go to an evaluator-only store after `target_end`.

### 4.3 Mandatory anchoring sequence (D-6)

For every eligible session, in this order, **all completed before `target_start`**:

| Step | Action | Requirement |
|---|---|---|
| 1 | **Generate forecast** | Inputs all have `available_time` ≤ generation time (GR-02) |
| 2 | **Append immutable forecast record** | Append-only, hash-chained (GR-03); `issued_time` set from the host clock and labelled as host time |
| 3 | **Obtain an independent UTC timestamp** | From a source outside the recording host's control. The host clock alone is never sufficient. Example class (not a provider choice): a standards-based timestamp-authority response over the chain head. Steps 3 and 4 may be one operation if the publication venue assigns a verifiable timestamp. |
| 4 | **Publish the chain head externally** | To a location outside the recording system's write control, such that neither the recorder nor its operator can alter or delete it afterwards |
| 5 | **Confirm coverage** | Recompute the chain from the forecast record to the published head; the record must be included. The confirmation result is itself appended. |
| 6 | **Timing check** | Independent timestamp (step 3) < `target_start` by at least a preregistered margin. Otherwise the record does not qualify (§4.4). |

The anchoring method, venue and margin are fixed in the preregistration (permission 5.3). **No provider or paid service is assumed.** £0 ceiling applies unless the owner changes it.

### 4.4 Failure handling (D-6)

Every outcome is recorded; nothing is deleted, back-dated or repaired silently.

| Failure | Required handling | Counts as FORWARD evidence? |
|---|---|---|
| **Anchor service unavailable** | Record stays appended with status `ANCHOR_PENDING`. Retry; use the preregistered fallback method (also outside write control) if one exists. If no anchor is obtained before `target_start`, status becomes `LATE_ANCHOR`. | Only if anchored in time |
| **Host fails** | Before generation: on recovery append a `MISSED` record (reason `HOST_FAILURE`, outage interval). After append but before anchoring: treat as late anchor. On restart, verify the local chain against the last external anchor before appending anything. | No (for affected sessions) |
| **Recorded but not anchored in time** | Status `NOT_FORWARD_QUALIFIED`, reason `LATE_ANCHOR`. Retained; its outcome is stored for audit only. | **No.** Excluded from FORWARD evaluation; counts against completeness. |
| **Forecast missing** | `MISSED` record with reason, appended as soon as possible and anchored in the next anchor. No late forecast may replace it. | No; counts against completeness |
| **Hash chain breaks** | Recording halts. Append an incident record. Every record after the last externally anchored and verified head is `NOT_FORWARD_QUALIFIED`. A new chain segment starts only after owner approval, linked by the incident record. If losses exceed the preregistered completeness threshold, the window is void. | No (after the break) |
| **Anchor cannot be independently verified** | Records covered only by that anchor become `NOT_FORWARD_QUALIFIED` unless another verified anchor covers them in time. Verification is done by a party without write access to the recorder. | No, unless re-covered in time |

### 4.5 FORWARD qualification criteria (all required)

A record counts as FORWARD evidence only if:
1. the chain is intact from genesis to the record and to its covering anchor;
2. a covering external anchor exists, with an independent UTC timestamp earlier than `target_start` by the preregistered margin;
3. the anchor is verified at evaluation time by a party without write access;
4. all inputs' `available_time` ≤ `issued_time` ≤ anchor time;
5. model, feature, target and config hashes equal the frozen preregistration;
6. the window's completeness (qualifying records ÷ eligible sessions, with MISSED and non-qualifying records counted in the denominator) meets the preregistered threshold.

Otherwise the record is retained, labelled, and excluded. **REPLAY is never presented as FORWARD** (GR-03 l.25).

### 4.6 Timing conflict with the MMF targets (D-7) — UNRESOLVED

| Fact | Evidence |
|---|---|
| GR-03 requires `issued_time` ≤ target interval start | `mission/AURUM_GOVERNANCE_REQUIREMENTS.md` l.25 (VR) |
| MMF features use bars starting before 10:00 ET (09:30–09:59) | `forecasting/audit/MMF_AUDIT.md` l.24 (PR) |
| T2 target = realised variance 10:00 → 16:00; T3 = range over 10:00–15:59 bars | same, l.25 (PR) |

**Consequence.** The last input bar ends at 10:00 and the target interval starts at 10:00. A forecast cannot be generated, appended and anchored before its target interval begins. **As currently defined, T2 and T3 cannot satisfy GR-03 or §4.3 step 6.**

**Options (for owner decision, Q-4; no recommendation is binding):**
- **(a)** Forward target windows start at a preregistered offset Δ after the input cutoff (e.g. 10:00 + Δ → 16:00), with a new `target_definition_hash` and a new study ID. The frozen models are unchanged but were not validated for the shifted target. That mismatch is a disclosed limitation.
- **(b)** Shift the input cutoff earlier (inputs end at 10:00 − Δ). This changes the model inputs, which amounts to a new forecasting model, barred by R5.
- **(c)** Leave MMF out of forward validation. This leaves no current forward candidate.

REC (non-binding): (a), with Δ sized to the anchoring latency and fixed at freeze. **Approving F1 (1.3) does not settle this.** F1 approval approves the protocol with Δ and the target choice explicitly open; F4 cannot start until Q-4 is decided.

### 4.7 Other integrity controls (unchanged)

Fixed eligible-session schedule; definitions hashed at freeze (a change means a new study ID); recorder has no read access to the outcome store; GR-14 one use per frozen batch; parameters frozen for the window.

**REC:** approve F1 (1.3) and F2 (1.4) now; decide F3–F5 later, one at a time.

---

## Part 5 — OMNIS-OD-4: Funded-account rule research (unchanged from v2)

**Question.** Should Aurum read official public rule pages of owner-named providers, one host at a time (or the owner supply the documents), to build versioned rule records?

**Rules (VR):** R5 "downloads" (l.17); AR-8 (l.6); D11 (l.68); "No firm rule has been verified" (`dossier/AURUM_FORENSIC_DOSSIER_2026-11.md` l.624).

**Providers referenced in the repository (none added):** Topstep (`two_model/PROP_FIRM_LIFECYCLE_RESULTS.md` l.5; `two_model/ORIGINAL_INTERVIEW_RECONSTRUCTION_AUDIT.md` l.52, l.246); FTMO (dossier l.605, l.610, l.628–632); QT INSTANT (dossier l.634, l.1029, l.1043); Apex, FundedNext, Bulenox, Tradeify (`two_model/news/NEWS_MACRO_RESEARCH_DESIGN.md` l.99–100); Alpha Futures (same, l.103); Phidias (`vcod/VCOD1_STAGE0_2_DESIGN_REPORT.md` l.47). Rule officiality: UNVERIFIED for all.

**P200 / P200X (OWNER statement, 2026-12-06):** internal Aurum capital-acquisition research programme names, **not providers**. No repository document mentions them (search, 2026-12-06).

**Rule record model:** verbatim text, source URL, retrieval UTC, page hash, effective date, provenance class (OFFICIAL_VERBATIM, OFFICIAL_TERMS, OWNER_SUPPLIED, THIRD_PARTY never used in simulation, UNVERIFIED), versioned and never overwritten.

**REC:** owner names providers (Topstep suggested first); sheets without network (1.5); per-host access (2.1) or owner documents (2.2). **Not in the first tranche. Provider selection UNRESOLVED (owner choice).**

---

## Part 6 — OMNIS-OD-5: Synthetic-data simulations (unchanged from v2)

**R5 text:** does not mention synthetic data; bars "additional research experiments" (l.17). **Ambiguous → UNRESOLVED.** Not read as permitting synthetic research studies. Precedent: synthetic runs were separately authorised after R5 (`mbil/sui1/GMI1_D1_V12_REPORT.md` l.6; `gmi_review/PHASE8_CONSOLIDATED_REPORT.md` l.8).

**Two separate categories:**

| | Synthetic test fixtures (GR-18 l.50) | Synthetic research studies |
|---|---|---|
| Purpose | Prove software correct | Conditional quantitative findings |
| Authorised by | The class-6 implementation approval they belong to (3.1) | Their own study approval (3.3-<ID>) |
| Registered as a study | Never | Yes |
| Can become a finding | **Never** | Only as labelled, assumption-dependent output |

**Charter (ten mandatory fields):** unique ID; named owner; preregistered hypothesis/objective; generator and distribution assumptions; seed policy; risk arms and parameter ranges; output metrics; multiplicity/K (exploratory under GR-33, no significance claims, l.75–76; family and K per GR-19 l.51); stopping conditions; statement of what it cannot establish. Plus rule-set version hash (`GENERIC-TEMPLATE` or a verified provider rule set).

**Every output labelled:** **SYNTHETIC — ASSUMPTION-DEPENDENT.** Never described as edge evidence, real payout probability or proof of funded-account success. No parameter estimated from market data.

**REC:** framework ruling 3.2 + per-study approvals. First candidate `SYN-CAP-001` (charter not written). **Not in the first tranche.**

---

## Part 7 — Decision matrix (D-1 … D-7 applied)

Each decision is independent. **Approving one authorises nothing under another.**

| Field | OMNIS-OD-1 | OMNIS-OD-2 | OMNIS-OD-3 | OMNIS-OD-4 | OMNIS-OD-5 |
|---|---|---|---|---|---|
| **Decision now** | OMNIS = vision layer under GMIS authority (1.1) | Prepare the replay spec (1.7) and column dictionary (1.8). Amendment (4.1) later. | Approve protocol design F1 (1.3) and no-network source research F2 (1.4) | None in this tranche | None in this tranche |
| **Scope** | Precedence and entry path | **T2, T3 only** | Design; Δ / target open (Q-4) | — | — |
| **Evidence** | R2, R3, Mission Arch l.30 | §1.5 (hashes, exposure, UNAVAILABLE times) | No intraday source; GR-03 timing conflict | §5 | §6 |
| **Does NOT authorise** | Milestones, R5 change, commits, code | Extraction, hashing, data rows, metrics, ledger code, R5 amendment | Source access, code, recording | Any access | Any study |
| **Status** | Resolvable | Preparatory documents resolvable; 4.1 conditional (Q-2, Q-3) | F1/F2 resolvable; **F3–F5 and Q-4 UNRESOLVED** | **Provider selection UNRESOLVED** | **R5 text UNRESOLVED** |

---

## Part 8 — Governance integrity confirmations (D-10)

| # | Confirmation | Basis |
|---|---|---|
| 1 | GMIS remains the ratified umbrella authority | `mission/GMI_RATIFICATION_RECORD.md` l.14–15; nothing in this package amends it |
| 2 | OMNIS remains a non-ratified vision layer | Never committed or ratified (§1.1); OD-1 REC A |
| 3 | R5 remains in force except for explicitly approved amendments | l.17; no amendment proposed in the first tranche |
| 4 | Each permission is independent | Matrix v3 "How to read this" §1 |
| 5 | No approval implies another | Matrix v3 per-row "Does NOT enable" column and Part 9 below |
| 6 | Synthetic test fixtures remain separate from synthetic research studies | Part 6; matrix 3.1 vs 3.3 |
| 7 | REPLAY is never presented as FORWARD | GR-03 l.25; §3.2 field 6; §4.5 |
| 8 | No synthetic result is presented as real payout probability or proof of trading edge | Part 6 label rule |
| 9 | No ratified document, frozen research file, source file or database was modified in producing v3 | `git status` clean at HEAD `749f37c` (VI) |

---

## Part 9 — First authorisation tranche (D-9) — REC

| ID | What approval permits | Output |
|---|---|---|
| **1.1** | Record the OD-1 ruling (OMNIS = vision layer under GMIS) as a dated decision record **in the scratchpad** | One document |
| **1.3** | Approve the F1 forward protocol design (Part 4), **with Δ / target choice open (Q-4)** | Approved design standard |
| **1.4** | Prepare F2 source-research sheets for candidate £0 intraday NQ sources **from repository content and owner input only, no network** | Access sheets |
| **1.7** | Prepare the OD-2 replay specification and preregistration for **T2 and T3 only** (six-field record, separation method, acceptance tests) | Specification document |
| **1.8** | Prepare the column-role dictionary for T2 and T3 under the §3.5 boundary | Dictionary document |

**The tranche does not imply:** repository commits (1.2 unapproved); historical extraction (4.1, 6.2); market-data access of any kind; external access of any kind (2.x, 5.1); implementation (class 6); research execution (3.3, 4.1, 5.2); synthetic eligibility (3.2); any R5 amendment.

**Remaining unapproved:** 1.2, 1.5, 1.6, 2.1, 2.2, 2.3, 3.1, 3.2, 3.3, 4.1, 5.1, 5.2, 5.3, 6.1–6.5, class 7.

---

## Part 10 — Questions that genuinely require owner input

| # | Question | Blocks | Default if unanswered |
|---|---|---|---|
| Q-1 | Approve OD-1 alternative A (or B/C/D)? | 1.1 | Nothing recorded |
| Q-2 | For a later 4.1: should the amendment explicitly permit reading the derived outcome columns (`y`, `y_1m`) of T2/T3? | 4.1 | 4.1 cannot be approved |
| Q-3 | Is a recorded first-line-only read of the T2/T3 headers within the 1.8 boundary? | Completeness of 1.8 | Code and docs only; unestablished names stay UNVERIFIED |
| Q-4 | How should forward targets satisfy GR-03 given input cutoff = target start (§4.6): (a) offset Δ, (b) earlier cutoff, (c) exclude MMF? | F4 and later | F1 approved with this open; F4 blocked |
| Q-5 | Which anchoring class and venue (outside the recorder's write control), and is any cost acceptable? | 5.3, F4 | £0 only; method undecided |
| Q-6 | Which providers (if any) to research? | OD-4 | No provider work |
| Q-7 | Does R5 permit chartered synthetic research studies (3.2)? | OD-5 | Barred |
| Q-8 | Which E-grade scale governs: MBIL tiers (E4 = mechanism-specific) or the OMNIS proposal (E4 = independently reproduced)? (separate C-9 file) | Future grading | Both treated as non-binding labels; neither used to authorise anything |

Not decided here: GR-33.L, SUI-2 B4, draft clauses, ASTRA Phase 1, ACI OD-1…OD-7.
