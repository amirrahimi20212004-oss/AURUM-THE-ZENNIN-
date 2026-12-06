# Submission SUI2-V1_1-R1 — SUI-2 v1.1 proposed revision, drafts r1 (pre-audit)

| Field | Value |
|---|---|
| Submission ID | SUI2-V1_1-R1 |
| Project / subject | SUI-2 (`research/mbil/sui2/`) — proposed v1.1 specification revision implementing owner-accepted directions B1-c, B2-c, B3-a, B4-c |
| Revision | r1 (first draft set, as handed to the independent audit) |
| Submission date | 2026-12-06 (archived retrospectively; the drafts were written and audited earlier) |
| Source commit | `a04770d385552bc34a4f7c8589e21affdbfaa943` (repository state the drafts cite; SUI-2 v1.0 files identical to `main` `a4cb5b1`) |
| Submission commit | Recorded in `../../../REVIEW_INDEX.md` |
| Origin of the documents | The assistant's private session scratchpad (r1 backups taken immediately before the r2 revision). Copied byte-for-byte; verified with `cmp` and SHA-256 |
| Status | **REVISION REQUIRED** — superseded by r2 (`../r2/`) after the independent audit (findings F1–F15) |

## Documents and SHA-256

| Document | SHA-256 |
|---|---|
| `SUI2_V1_1_PROPOSED_SPECIFICATION.md` | `15d3904853b18392aa463e5463c7f9c6b66008acaa12659c551092c098cc8a50` |
| `SUI2_V1_1_PROPOSED_EXPECTED_RESULTS.md` | `73333592616de92023b257ab75b57ca488e9388fe90e8f19a50ec0e621e19aed` |
| `SUI2_V1_1_CHANGE_IMPACT_AND_GOVERNANCE_MATRIX.md` | `c50fb353a2fae76e6a030236a164701b5685e4d903b3171288cfcc439c0183c6` |
| `SUI2_V1_1_UNRESOLVED_OWNER_DECISIONS.md` | `8cc69880cb2181e19f1c21e75c15c6af03f506aa7cc56069277ec4521b3c5ff5` |

Verify with `sha256sum -c SHA256SUMS` in this directory.

## Purpose of this archive entry

Historical record only. r1 is the version the independent audit examined; it is kept so r1 → r2 changes can be
diffed. **r1 contains statements the audit found wrong** (e.g. a fixed V2 C→E limit of 13; "three" OD-2 cases;
CENSORED_DATA "reduced" under B2-c; unscoped category exclusivity; `out_derivations/` path). Do not rely on r1;
review r2.

## Completed vs proposed

Same as r2 (see `../r2/SUBMISSION.md`): everything in these documents is a **draft proposal**. Nothing is approved,
frozen or implemented, and no gate has been run.

## SUI-2 restrictions in force (unchanged by this archive)

DRAFT — NOT APPROVED — NOT FROZEN. SUI-2 v1.0 (`research/mbil/sui2/`, `FREEZE_RECORD_SUI2_SPEC.json`) remains the
frozen governing version and was not modified. SUI2-G conditions G-1…G-5 (`research/mbil/SUI2_FREEZE_GOVERNANCE.md`)
and the binding GMIS R5 restrictions apply in full. Archiving here does not authorise implementation, derivations,
simulations, tests, gate runs, data access, freezing or changes to authoritative SUI-2 files.
