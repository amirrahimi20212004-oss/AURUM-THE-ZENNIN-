# Phase 4 Errata

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Authority | Owner Phase 8 direction A16 ("Approve creation of Phase 4 errata E4-1 and E4-2") |
| Corrects | `research/gmi_review/PHASE4_GOVERNANCE_DECISION_PACKAGE.md` at `1d89bff` |
| Original | **Not edited.** It remains the record of what was presented |
| Wording source | Phase 7 K-12 (`5d8d021`), reproduced exactly |

> **E4-1 (Phase 4 §A, B3).** The B3 block omitted two lines. They read:
> "* **Dependencies:** SUI-2 v1.1; derivation (DV) update; SYN2-14 re-check. None for ACI / OIMSI / EID.
> * **Irreversible:** nothing before the first real-data load; thereafter as decided under B5 (K-7)."
> The text of `1d89bff` is unchanged and remains the record of what was presented.

> **E4-2 (Phase 4 §A, B4-c).** The phrase "no new simulation needed if per-replicate rates are recomputed from the
> same seeds" is incorrect. Per-replicate rates are not stored, and recomputing them requires a synthetic re-run that
> replays the full derivation stream (Phase 7 K-6). B4-c dependencies therefore include
> SUI2-NULL-REPLICATE-RERUN-1. The text of `1d89bff` is unchanged.

**Status notes (Phase 8, not part of the errata wording):**
* "B5 (K-7)" in E4-1 has since been decided by direction A10. That decision is recorded in
  `research/mbil/SUI2_FREEZE_GOVERNANCE.md`.
* SUI2-NULL-REPLICATE-RERUN-1, cited in E4-2, has since been executed once, under Phase 8 §B. Its output is in
  `research/mbil/sui2/out_null_replicates_v1/`.
