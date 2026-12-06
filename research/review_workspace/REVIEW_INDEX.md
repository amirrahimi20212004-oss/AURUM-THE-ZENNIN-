# AURUM Review Index

Register of every submission in `research/review_workspace/`. Protocol: `REVIEW_PROTOCOL.md`.
Status values: AWAITING REVIEW · UNDER REVIEW · REVISION REQUIRED · OWNER DECISION REQUIRED · OWNER APPROVED.
**OWNER APPROVED is set only on the repository owner's explicit statement.** A listing here authorises nothing.

## Summary

| Submission ID | Project / subject | Revision | Date | Status |
|---|---|---|---|---|
| SUI2-V1_1-R1 | SUI-2 — proposed v1.1 specification revision | r1 | 2026-12-06 (archived) | REVISION REQUIRED (superseded by r2) |
| SUI2-V1_1-R2 | SUI-2 — proposed v1.1 specification revision | r2 | 2026-12-06 | AWAITING REVIEW |

---

## SUI2-V1_1-R1

| Field | Value |
|---|---|
| Project / subject | SUI-2 — proposed v1.1 revision (B1-c, B2-c, B3-a, B4-c), pre-audit drafts |
| Revision | r1 |
| Directory | `sui2/v1_1/r1/` (read `SUBMISSION.md` first) |
| Submission date | 2026-12-06 (archived retrospectively) |
| Source commit | `a04770d385552bc34a4f7c8589e21affdbfaa943` |
| Submission commit | PENDING (recorded after the commit is created) |
| Review objective | Historical record of the version examined by the independent audit; enables r1 → r2 diff. Not for further review |
| Status | REVISION REQUIRED — superseded by SUI2-V1_1-R2 |
| Outstanding questions | None for r1 (see r2) |

| Document | SHA-256 |
|---|---|
| `sui2/v1_1/r1/SUI2_V1_1_PROPOSED_SPECIFICATION.md` | `15d3904853b18392aa463e5463c7f9c6b66008acaa12659c551092c098cc8a50` |
| `sui2/v1_1/r1/SUI2_V1_1_PROPOSED_EXPECTED_RESULTS.md` | `73333592616de92023b257ab75b57ca488e9388fe90e8f19a50ec0e621e19aed` |
| `sui2/v1_1/r1/SUI2_V1_1_CHANGE_IMPACT_AND_GOVERNANCE_MATRIX.md` | `c50fb353a2fae76e6a030236a164701b5685e4d903b3171288cfcc439c0183c6` |
| `sui2/v1_1/r1/SUI2_V1_1_UNRESOLVED_OWNER_DECISIONS.md` | `8cc69880cb2181e19f1c21e75c15c6af03f506aa7cc56069277ec4521b3c5ff5` |

History: 2026-12-06 archived with status REVISION REQUIRED (independent audit F1–F15; superseded by r2).

## SUI2-V1_1-R2

| Field | Value |
|---|---|
| Project / subject | SUI-2 — proposed v1.1 revision (B1-c, B2-c, B3-a, B4-c), post-audit drafts addressing F1–F11 |
| Revision | r2 |
| Directory | `sui2/v1_1/r2/` (read `SUBMISSION.md` first) |
| Submission date | 2026-12-06 |
| Source commit | `a04770d385552bc34a4f7c8589e21affdbfaa943` |
| Submission commit | PENDING (recorded after the commit is created) |
| Review objective | Verify that F1–F11 are resolved; reproduce the B4 V1 limits from stored evidence and check the V1 assumptions, V2 conditionality and C→E sparse-event treatment; check cross-document consistency and the SUI2-G / R5 governance statements |
| Status | AWAITING REVIEW |
| Outstanding questions | Owner decisions OD-1…OD-11 (blocking: OD-2, OD-5, OD-6, OD-7, OD-8; OD-11 needed for G-3); G-2 confirmation for B4; F12–F15 not re-examined; SYN2-10 w = 3/5 evidence UNVERIFIED |

| Document | SHA-256 |
|---|---|
| `sui2/v1_1/r2/SUI2_V1_1_PROPOSED_SPECIFICATION.md` | `bf861803a26c7e007e0e32238f02d0c3a4699580b9be944d359b9363a02f3ee6` |
| `sui2/v1_1/r2/SUI2_V1_1_PROPOSED_EXPECTED_RESULTS.md` | `9fbe3e6b5deb5e17c92c4eba513d6c44db1bb1f40a72b70be67d01704df5950f` |
| `sui2/v1_1/r2/SUI2_V1_1_CHANGE_IMPACT_AND_GOVERNANCE_MATRIX.md` | `4b122dd78c5b6bb7bee594f0a895a7932af370fd2ab216f17fb08d9615688b9b` |
| `sui2/v1_1/r2/SUI2_V1_1_UNRESOLVED_OWNER_DECISIONS.md` | `b66acba063213ad0d32422d09bef55ede19e740a2773659e48f1632eb189fb29` |

History: 2026-12-06 submitted, AWAITING REVIEW.

SUI-2 restrictions: DRAFT — NOT APPROVED — NOT FROZEN; SUI-2 v1.0 remains frozen and governing; SUI2-G G-1…G-5 and
GMIS R5 apply in full; no implementation, derivation, simulation, test, gate run or data access is authorised.
