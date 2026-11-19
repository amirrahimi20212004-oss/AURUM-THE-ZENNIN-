# SUI-1 / GMI-1 Authorisation Checklist v1.1 (2026-11-19)

Supersedes `SUI1_AUTHORIZATION_CHECKLIST.md` (v1.0, preserved). Authority: owner message "AURUM GMI — MISSION
RATIFICATION AND GMI-1 PRE-IMPLEMENTATION".

## A. Documents

| # | Item | File | Status |
|---|---|---|---|
| A1 | Canonical State ADR | `ADR-MBIL-001-CANONICAL-STATE_v1_1.md` | **FINAL v1.1**, accepted for the GMI-1 synthetic scope |
| A2 | SUI-1 preregistration | `SUI1_PREREGISTRATION_v1_1.md` | **FINAL v1.1**; D1 authorised, D2 not |
| A3 | Synthetic-only revision and calibration governance | `SUI1_SYNTHETIC_REVISION_GOVERNANCE.md` | **FINAL v1.1** |
| A4 | Real-data acceptance criteria | `SUI1_REAL_DATA_ACCEPTANCE.md` | **FINAL v1.1**: F3 diagnostic only; < 100 confirmed per type per segment = INSUFFICIENT_EVIDENCE. Applies to D2 (not authorised) |
| — | Mission ratification; WTA historical context | `research/mission/GMI_RATIFICATION_RECORD.md` | Recorded |

## B. Owner clarifications: where each is incorporated

| Clarification | Incorporated in |
|---|---|
| Confirmation windows have exact deterministic semantics | Prereg v1.1 §2.0 (chains, fixed windows), §2.3, §2.4 (processing order, open interval, session end) |
| Every initial signal, confirmation, failure, reversion and censoring event is preserved | Prereg v1.1 §2.4 (signal events with dispositions; CANDIDATE / CONFIRMED / FAILED_REVERTED / FAILED_OTHER / CENSORED; REVERTED_AFTER_CONFIRMATION); ADR G11; A4 §4 |
| Three confirmed changes per session is diagnostic only | A4 F3 |
| Fewer than 100 transitions per type per segment means insufficient evidence | A4 F2 and the verdict table |
| Synthetic revisions need a logical defect, revised expected results and a new frozen version | A3 §2 (G-2, G-3, G-4) |

## C. Verified (read-only, 2026-11-19)

| # | Check | Result |
|---|---|---|
| C1 | `build_catalogue.py` | `308cbddf…91ed0` = TPI Stage I freeze record |
| C2 | `tpi_catalogue.py` | `b3a6c507…2e332f` |
| C3 | `jdata.py` | `2aa65f2d…94948b` |
| C4 | `mr1/pit_store.py` | `8ab31e57…28ff` |
| C5 | v1.0 ADR / prereg / checklist unchanged | Hashes = `FREEZE_RECORD_SUI1_PREREG.json` |

## D. Implementation stages

| Stage | Content | Status |
|---|---|---|
| **D1-a** | Publish and freeze A1–A4 (before code) | This commit |
| **D1-b** | Implement the synthetic foundation; unit tests on hand-constructed inputs; freeze the code hash | Authorised |
| **D1-c** | One frozen SYN-1…SYN-10 run under the data-isolation audit hook; report | Authorised |
| **D2** | Real-data run on CME 2010–2021 | **NOT AUTHORISED** (separate approval) |
| GMI-3 and beyond | Prediction ledger, forecasting, new experiments | **NOT AUTHORISED** |

## E. Protections

* £0.
* No market data in D1.
* No 2022+ data.
* No downloads, network, paid services, live or paper trading or broker connectivity.
* No modification of frozen research; no deletion of duplicate modules.
