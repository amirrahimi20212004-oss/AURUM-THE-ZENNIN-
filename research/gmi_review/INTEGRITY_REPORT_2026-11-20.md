# Integrity Report (post-implementation review, 2026-11-20)

All checks below were **run in this session**. Commit hashes are on branch `claude/wonderful-gauss-o1nb5r`.

## 1. Freeze records (SHA-256 of every listed file)

| Record | Files | Mismatches |
|---|---|---|
| `research/mbil/FREEZE_RECORD_SUI2_SPEC.json` (SUI-2 v1.0) | 15 | 0 |
| `research/mbil/FREEZE_RECORD_SUI1_V1_2.json` | 7 | 0 |
| `research/mbil/FREEZE_RECORD_GMI1_D1_CODE.json` | 16 | 0 |
| `research/mbil/FREEZE_RECORD_SUI1_D2_CODE.json` | 5 | 0 |
| `research/mbil/FREEZE_RECORD_SUI1_PREREG_v1_1.json` | 13 | 0 |
| `research/oimsi/e0/FREEZE_RECORD_OIMSI_E0.json` (plus the NQ input hash) | 10 + 1 | 0 |

**Other checks:**
* The SUI-1 D2 verdict in `research/mbil/sui1/out_d2/d2_results.json` is **INSUFFICIENT_EVIDENCE**, unchanged.
* The frozen GMI-1 / SUI-1 test suite (`research/mbil/sui1/tests`, synthetic) gives **64 passed**.

## 2. Ratified mission documents and registry

| Item | Last modifying commit | Changed since? |
|---|---|---|
| `research/mission/AURUM_*.md` (6 ratified documents) | `9f2bca1` (2026-11-19) | No |
| `research/mission/GMI_RATIFICATION_RECORD.md` | `6f6ff76` (2026-11-19) | No |
| `research/two_model/EXPERIMENT_REGISTRY.csv` (118 rows) | `8c5c85b` (2026-11-19) | No. Every row hash is identical to `9afa7de` |
| `research/mbil/FINDINGS_MAP.csv` (113 rows) | — | No. Every row hash is identical to `9afa7de` |

## 3. Commits since the consolidated review (`9afa7de`)

| Commit | Content | Tests |
|---|---|---|
| `3ddf58b` | OIMSI-E0 spec and code frozen before the run | Synthetic summary check (not committed) |
| `e635c1d` | OIMSI-E0 single run and report (n = 107) | — |
| `b78eb27` | AR-7 cost quotes (metadata only) | — |
| `9095404` | ACI foundation v1.0 | 32 passed |
| `619f951` | B1–B4 brief; governance addendum v1 DRAFT | — |
| `8f6c306` | AR-8 source sheets; EID6-E1 preregistration (unfrozen) | — |
| `fbd2953` | **ACI timestamp spec v1.1** (corrects v1.0's overwrite of source availability) | **38 passed** |
| `f68c72c` | OIMSI-E0 reading guide; OIMSI-E1 design proposal | — |
| `721e96f` | EID6-E1 clarification; outstanding-decisions document | — |
| *(this report)* | Integrity report | ACI 38 passed; SUI-1 64 passed (re-run) |

## 4. Changes made after the accepted work (`8f6c306`)

* **Modified:** ACI code and tests only (`fbd2953`):
  * `schemas.py`, `store.py`, `stream.py`, `coordinator.py`;
  * tests (fixtures and INV-1, INV-2, INV-3, INV-4, INV-5, INV-8, INV-9) updated to the new field names;
  * new `test_timestamps.py`;
  * `README.md` updated.
  The change is documented in `research/aci/TIMESTAMP_SPEC.md`.
* **Rebuilt, not changed:** the memory seed was rebuilt at its pinned commit `b78eb27`, and the output is
  byte-identical (no diff).
* **Not modified since `8f6c306`** (verified by `git diff`):
  * all OIMSI-E0 files (spec, code, results, report);
  * the AR-7 quotes;
  * the EID6-E1 preregistration;
  * the governance addendum v1 draft;
  * the B1–B4 brief;
  * the AR-8 sheets;
  * the memory seed;
  * the ACI v1.0 proposal.
* **New documents:**
  * `TIMESTAMP_SPEC.md`
  * `OIMSI_E0_READING_GUIDE.md`
  * `OIMSI_E1_DESIGN_PROPOSAL.md`
  * `EID6_E1_CLARIFICATION.md`
  * `OUTSTANDING_DECISIONS_2026-11-20.md`
  * this report

## 5. Activity in this review

No data purchase. No download. No network access (no web search, no vendor call). No historical experiment. No
GMI-3 functionality. No hosting. Cost £0.

**Local data read in this review:** none. The tests use synthetic fixtures under the isolation hook. The NQ input
was hashed (read for SHA-256 only) to verify the E0 freeze record.
