# SUI-2 Freeze and Revision Governance (Option 3)

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Authority | Owner Phase 8 direction A10: "Adopt SUI-2 freeze Option 3, including the defect-correction and new-study-ID provisions" |
| Basis | Phase 7 K-7 (`5d8d021`); SUI-1 precedent `research/mbil/SUI1_SYNTHETIC_REVISION_GOVERNANCE.md` (G-1 … G-6); ratified GR-28 |
| Unchanged | The frozen SUI-2 v1.0 files (`FREEZE_RECORD_SUI2_SPEC.json`), including `SUI2_PREREGISTRATION.md`, which is **not** edited. This is a separate governance record |
| Does not decide | SUI-2 B1 … B4 (deferred; Phase 8 §F). It authorises no SUI-2 v1.1 freeze, no gate run and no real-data load |

## 1. Rule

> **SUI2-G.** SUI-2 definitions may be revised only as new frozen versions under the G-1 … G-5 procedure until the
> first load of real data by any SUI-2 version. After that load every definition of the loaded version is frozen
> permanently. A later change, including the correction of a defect found after the load, is a new study with a new
> ID; the original results and verdicts are preserved and annotated with the defect in a decision record.

## 2. The G-1 … G-5 procedure as applied to SUI-2

The SUI-1 conditions (`SUI1_SYNTHETIC_REVISION_GOVERNANCE.md` §2) apply to SUI-2 with "SUI-1" read as "SUI-2":

| # | Condition |
|---|---|
| G-1 | A gate failed in a frozen gate run, or an implementation or specification defect was found |
| G-2 | A documented logical defect is identified (why the definition or gate, as written, cannot do what its stated purpose requires). The B1 … B4 audit items are of this kind |
| G-3 | Revised expected results are written down before the revised run, with their derivation |
| G-4 | The revision is a new frozen version (new versioned files and a freeze record). Earlier versions, freeze records and all run outputs are preserved unchanged |
| G-5 | The owner approves the revision before the revised run |

Random seeds are part of the frozen version, as in SUI-1.

## 3. What counts as the first real-data load

* **It is** the first time any SUI-2 version's code opens market data (anything under `/home/user/aurum_data` or any
  other real source).
* **It is not** a synthetic run. SUI2-NULL-REPLICATE-RERUN-1 (Phase 8, synthetic, isolation hook active, 0
  violations) is not a real-data load.
* **Current state: no SUI-2 version has loaded real data.** v1.0 may therefore still be revised as v1.1 under §2.

## 4. Defects found after the first real-data load

1. The defect is recorded in a decision record. The record quotes the definition and states why it is defective.
2. The loaded version's results and verdicts are kept unchanged, annotated with a reference to that record
   (GR-28 decision-record precedent).
3. A correction is a **new study with a new ID**. By GR-12 and GR-14 it needs data not used by the defective version,
   and under GR-33 a new α_s if it is confirmatory.
