# AURUM OMNIS — Pre-Implementation Authorisation Matrix

| Field | Value |
|---|---|
| Date | 2026-12-06 |
| Version | **v3** (supersedes v2 and v1 of the same date) |
| Status | **Nothing below is granted.** Each line is a separate permission the owner may approve, reject or amend. |
| Companions | `AURUM_OMNIS_GOVERNANCE_DECISION_PACKAGE.md` v3 (evidence, reasoning, owner questions Q-1…Q-8); `AURUM_OMNIS_C9_EVIDENCE_GRADE_CORRECTION_PROPOSAL.md` |
| Repository state when written | HEAD `749f37c`, working tree clean, **not modified** |

## Revision history

| Version | Date | Change |
|---|---|---|
| v1 | 2026-12-06 | First issue |
| v2 | 2026-12-06 | M-1 … M-8 (owner's independent governance review) |
| v3 | 2026-12-06 | N-1 … N-9 below (owner's final pre-authorisation review); aligned with package v3 D-1 … D-12 |

### Corrections in v3

| # | Review item | Where | Correction from v2 |
|---|---|---|---|
| N-1 | 1 | 1.7, 4.1, 6.2 | Replay scope **T2 and T3 only**. T1, T4 and M-R2 removed (v2 had them optional). Each would need a later, separate approval; M-R2 first needs its own mapping specification. |
| N-2 | 1 | 4.1 | Replay purpose limited to record integrity, extraction correctness and ledger functionality. No accuracy metric; no recomputation of reported metrics. |
| N-3 | 1 | 4.1 | Exposure statement corrected: VOL-EDGE pinned T2 only. VCOD-1 (read-only design audit) pinned all four hashes. T3 has no other downstream use found (package D-2). |
| N-4 | 2 | 1.8 | Exact may / may-not boundary. Header-only reading is limited to T2/T3, conditional on Q-3. |
| N-5 | 3 | 1.3, 5.2, 5.3, 6.4 | Six-step anchoring sequence, failure handling and FORWARD qualification criteria (package §4.3–4.5) made mandatory conditions. No provider assumed. |
| N-6 | 3 | 1.3 | 1.3 approves the F1 design **with the GR-03 timing conflict (Q-4) explicitly open**; 6.4 blocked until Q-4 is decided. |
| N-7 | 1 | 4.1, 6.2 | Replay anchoring no longer depends on 5.3. Without an approved method, the head hash is only recorded in the run report. |
| N-8 | 5 | New section | **Owner decision sheet**: the first tranche (1.1, 1.3, 1.4, 1.7, 1.8), each with explicit non-implications; all others listed as unapproved. |
| N-9 | 6 | New section | Governance-integrity confirmations (package Part 8) restated as standing conditions on every approval. |

---

## How to read this

1. **Seven risk classes, lowest to highest.** Approving a permission never implies a permission in a higher class, nor another permission in the same class.
2. **Approve by ID**, e.g. "Approve 1.1, 1.3, 1.4, 1.7, 1.8".
3. **Unconditional bans, whatever is approved:**
   - live or paper trading;
   - account purchases;
   - market-data or service purchases;
   - LSE data;
   - 2022+ data;
   - VAL or holdout data;
   - modification of frozen research or stored research outputs;
   - edits to ratified documents;
   - deletion of duplicate modules.
4. **R5 stays in force** (`mission/GMI_RATIFICATION_RECORD.md` l.17) for everything not explicitly approved.
5. **Standing conditions on every approval:**
   - GMIS remains the ratified umbrella;
   - OMNIS remains non-ratified;
   - REPLAY is never presented as FORWARD (GR-03, `mission/AURUM_GOVERNANCE_REQUIREMENTS.md` l.25);
   - synthetic test fixtures are never research;
   - no synthetic output is presented as real payout probability or proof of edge.

---

## OWNER DECISION SHEET — first tranche (recommended)

| ID | Approve? | Permits exactly | Output (scratchpad only) | Does NOT permit |
|---|---|---|---|---|
| **1.1** | ☐ Yes ☐ No | Writing a dated decision record of the owner's OD-1 ruling (REC: alternative A, OMNIS = vision layer under GMIS) | One decision record | Ratifying OMNIS content; any milestone; any R5 change; committing the record |
| **1.3** | ☐ Yes ☐ No | Approving the F1 forward protocol design (package Part 4, incl. §4.3 anchoring sequence, §4.4 failure handling, §4.5 qualification criteria) as the standard for any later implementation. **Q-4 (timing conflict) stays open.** | Approval note against the package v3 text | Source access (F3); implementation (F4); recording (F5); choosing an anchoring method (5.3); settling Q-4 |
| **1.4** | ☐ Yes ☐ No | Preparing F2 AR-8-style sheets for candidate £0 intraday NQ sources, **from repository content and owner-supplied information only** | Source sheets | Any network access; contacting, testing or accessing a source; purchases |
| **1.7** | ☐ Yes ☐ No | Writing the OD-2 replay specification and preregistration for **T2 and T3 only** (six-field record; separation method; acceptance tests; prohibitions) | Specification document | Extraction; hashing or reading the CSVs; ledger code; any R5 amendment |
| **1.8** | ☐ Yes ☐ No | Preparing the T2/T3 column-role dictionary within the boundary below | Dictionary with per-column evidence | Data rows; metrics; raw data; modifying files |

**1.8 boundary:**

| May | May not |
|---|---|
| Inspect MMF source code and documentation | Read any data row |
| Read the header line only of `forecasts_T2.csv` and `forecasts_T3.csv`, **if Q-3 is answered yes**, with the command and byte count recorded | Recalculate metrics |
| Classify each column as forecast / outcome / metadata | Read raw market data |
| Cite file and line evidence for every classification | Modify, move, re-save or hash any existing file |

If Q-3 is answered no or left open, the dictionary uses code and documentation only, and any column name not established there is marked **UNVERIFIED**.

**The first tranche, taken together, does not imply:**
- repository commits;
- historical extraction;
- market-data access;
- external access;
- implementation;
- research execution;
- synthetic eligibility;
- any R5 amendment.

**Remaining unapproved after the tranche:** 1.2, 1.5, 1.6, 2.1-<provider>, 2.2, 2.3, 3.1, 3.2, 3.3-<ID>, 4.1, 5.1-<source>, 5.2, 5.3, 6.1, 6.2, 6.3, 6.4, 6.5, and class 7.

**Owner questions** (package v3 Part 10). Q-1 is decided with 1.1 and Q-3 with 1.8. Q-2 and Q-4 … Q-8 can wait; each blocks only later permissions.

---

## Class 1 — Documentation-only

No code, no market data, no network. Scratchpad only unless 1.2 is approved.

| ID | Permission | Decision / stage | Does NOT enable | Risk | Tranche |
|---|---|---|---|---|---|
| 1.1 | Record the OD-1 ruling | OD-1 | Milestones, R5 change, commit | Very low | **First** |
| 1.2 | Commit OMNIS documents to `research/mission/` as **non-ratified** vision documents, editing no existing file | OD-1 | Ratification | Low (repository write) | No |
| 1.3 | **F1** protocol design approval | OD-3 F1 | F3, F4, F5, 5.3, Q-4 | Very low | **First** |
| 1.4 | **F2** no-network source research | OD-3 F2 | Any access | Very low | **First** |
| 1.5 | Per-provider rule sheets for owner-named providers, no network | OD-4 | Reading provider pages | Very low | No |
| 1.6 | Rule-record schema and versioning procedure | OD-4 | Simulation | Very low | No |
| 1.7 | OD-2 replay spec and preregistration, **T2/T3 only** | OD-2 | Extraction, code, amendment | Very low | **First** |
| 1.8 | T2/T3 column-role dictionary (boundary above) | OD-2 | Data rows, metrics, modification | Very low | **First** |

## Class 2 — Public-source research

Per-source approval (AR-8, `gmi_review/AR8_SOURCE_ACCESS_SHEETS.md` l.6); each host must be allowlisted.

| ID | Permission | Decision | Does NOT enable | Risk |
|---|---|---|---|---|
| 2.1-<provider> | Read one named provider's official public rule pages; record verbatim text, URL, retrieval time, page hash | OD-4 | Accounts, logins, purchases, third-party sources, scraping against site terms | Low |
| 2.2 | Owner supplies rule documents (alternative to 2.1) | OD-4 | — | Lowest |
| 2.3 | Read the ICMA document (allowlist or owner upload) | Audit OD-8 | Architectural change without a GMIS proposal | Very low |

Providers referenced in the repository: Topstep, FTMO, QT INSTANT, Apex, FundedNext, Bulenox, Tradeify, Alpha Futures, Phidias (package v3 Part 5). None added. **P200 / P200X are internal programmes, not providers** (owner statement).

## Class 3 — Synthetic testing

No market data, including parameters estimated from market data.

| ID | Permission | Decision | Does NOT enable | Risk |
|---|---|---|---|---|
| 3.1 | GR-18 test fixtures, only inside an approved class-6 implementation | GR-18 (`mission/AURUM_GOVERNANCE_REQUIREMENTS.md` l.50) | Any research finding; registration as a study | Very low |
| 3.2 | Framework ruling: synthetic research studies *eligible* only via the ten-field charter | OD-5 | **Any study** | Low |
| 3.3-<STUDY-ID> | One chartered study (first candidate `SYN-CAP-001`; charter not written) | OD-5 | Other studies; market-calibrated parameters; real or paper orders | Low per study |

Every 3.3 output is labelled **SYNTHETIC — ASSUMPTION-DEPENDENT** and is never described as edge evidence, real payout probability or proof of funded-account success.

## Class 4 — Historical-data permissions

| ID | Permission | Decision | Does NOT enable | Risk |
|---|---|---|---|---|
| 4.1 | **Narrow R5 amendment:** one audit extraction of `forecasting/out_2010_2016/forecasts_T2.csv` and `forecasts_T3.csv` **only** into a REPLAY ledger under the approved 1.7 spec | OD-2 | T1, T4, M-R2; raw market data; model runs; accuracy metrics or recomputed metrics; AP-H23; confirmatory use; forward recording | Low |

**Conditions on 4.1:**
- **Purpose:** record integrity, extraction correctness and ledger functionality only.
- **Six-field record** (package §3.2): actual issuance time and historical batch execution time are both `UNAVAILABLE`; evidence mode `REPLAY`.
- Source hashes verified before and after (`vcod/VCOD1_DEPENDENCIES.json` l.18–19); source files left byte-for-byte unchanged.
- Outcomes go to an evaluator-only store; a lossless re-join must reproduce the source hash.
- Disclosure of exposure: MMF outcomes evaluated (registry l.85); T2 pinned by VOL-EDGE (`volatility_edge/stage0/FREEZE_RECORD_STAGE0.json` l.19, l.38); both pinned by the VCOD-1 design audit.
- **Prerequisites:** 1.7 and 1.8 approved and completed; Q-2 answered (amendment wording covering `y`, `y_1m`).
- Replay head anchoring only if 5.3 has been approved.

## Class 5 — Prospective data collection (F3, F5)

F1 = 1.3, F2 = 1.4, F4 = 6.4. The stages are approved separately.

| ID | Permission | Stage | Does NOT enable | Risk |
|---|---|---|---|---|
| 5.1-<source> | Approve one named intraday NQ source after reviewing its 1.4 sheet (host, terms, £ cost; £0 ceiling unless changed) | F3 | Other sources; purchases above the stated cost; recording | **UNRESOLVED:** no candidate |
| 5.2 | Start the preregistered forward window | F5 | Trading; acted-on decisions; model changes during the window | Low–medium |
| 5.3 | Choose the anchoring class, venue (outside the recorder's write control), fallback method, pre-target margin, and an always-on host (Q-5) | F4/F5 support | Any provider not named by the owner | Low (cost must be stated) |

**Conditions on 5.2:**
- An approved 5.1-<source> exists. **No recording without it.**
- Every record follows the six-step sequence (package §4.3), completed before `target_start`.
- Failures are handled per package §4.4: `ANCHOR_PENDING`, `LATE_ANCHOR`, `MISSED`, incident records, `NOT_FORWARD_QUALIFIED`. Nothing is deleted or back-dated.
- A record counts as FORWARD evidence only if all six criteria of package §4.5 hold.
- **Prerequisites:** 1.3, 5.1, 5.3, 6.4, and Q-4 decided.

## Class 6 — Repository modification

Each item is a separate code-change authorisation on the working branch, reviewed before merge. No other ID authorises a commit or merge.

| ID | Permission | Decision / stage | Does NOT enable | Risk |
|---|---|---|---|---|
| 6.1 | GMI-P: promote the verified SUI-1 foundation into `aurum_core`, outputs byte-identical, frozen files untouched | Roadmap Rev 3 §14.1 | Any data run | Low |
| 6.2 | Implement the REPLAY ledger (six-field record, byte-preserving separation) and run 4.1 once, for T2/T3, with frozen code | OD-2 | Forward recorder; T1/T4/M-R2 | Low |
| 6.3 | Rule-record store and synthetic lifecycle simulator, as a new module (`prop.py` not modified) | OD-4, OD-5 | Unapproved studies | Low |
| 6.4 | **F4:** forward recorder, evaluator store and anchoring code implementing package §4.3–4.5, tested with GR-18 fixtures. **Blocked until Q-4 is decided.** | OD-3 F4 | Data access (F3); recording (F5) | Low–medium |
| 6.5 | Install the platform's locked dependencies in the session and run the existing test suite (no code change) | Audit OD-7 | Dependency changes; claims before the run completes | Very low |

## Class 7 — Live trading or execution

| ID | Permission | Status |
|---|---|---|
| 7.x | Any paper trading, order routing, broker connection, funded-account evaluation purchase or live trade | **Not requested. Not recommended.** No item in classes 1–6 moves toward this class without a new, separate decision package. |

---

## Test evidence (unchanged from v2; package v3 §1.4)

| Figure | Source | Label |
|---|---|---|
| ACI suite, 57 passed | `gmi_review/PHASE5_FINAL_INTEGRITY_REPORT.md` l.14 | PR |
| SUI-1 suite, 64 passed | same, l.30; the only saved log shows 56 (earlier state) | PR |
| Combined, 121 passed | Session run, 2026-12-06, not saved; disjoint suites | VI (session only) |
| Platform suite | Collection only; no test executed; 10,874 UNVERIFIED | **Platform verification: NONE** |

---

## Minimum path, by recommendation

| Step | Approvals (in order) | Result |
|---|---|---|
| Governance clarity | **1.1** | OD-1 recorded |
| Replay readiness | **1.7 + 1.8** → (Q-2) → 4.1 → 6.2 | T2/T3 REPLAY ledger; integrity only |
| Forward readiness | **1.3 + 1.4** → (Q-4, Q-5) → 5.1 → 5.3 → 6.4 → 5.2 | Anchored forward records. **Blocked at 5.1** (no source) and Q-4. |
| Capital research | (Q-6) 1.5 → 2.1/2.2; (Q-7) 3.2 → charter → 3.3 + 6.3 | Not in the first tranche |

## Outside this matrix (open, not decided here)

- GR-33.L wording confirmation (`gmi_review/PHASE8_CONSOLIDATED_REPORT.md` l.131).
- SUI-2 B4 (same file, l.70–93).
- Draft clauses GR-31, GR-32, GR-34, GR-37, S-1, P-0, P-1.
- ASTRA Phase 1 (not authorised).
- ACI OD-1…OD-7.
- Q-8 (E-grade scale) and the C-9 text correction (separate proposal file; it needs its own approval to edit the audit report and roadmap).
