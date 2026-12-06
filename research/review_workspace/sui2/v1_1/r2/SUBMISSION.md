# Submission SUI2-V1_1-R2 — SUI-2 v1.1 proposed revision, drafts r2 (post-audit)

| Field | Value |
|---|---|
| Submission ID | SUI2-V1_1-R2 |
| Project / subject | SUI-2 (`research/mbil/sui2/`) — proposed v1.1 specification revision implementing owner-accepted directions B1-c, B2-c, B3-a, B4-c |
| Revision | r2 — controlled documentation revision addressing independent-audit findings F1–F11 |
| Submission date | 2026-12-06 |
| Source commit | `a04770d385552bc34a4f7c8589e21affdbfaa943` (repository state the drafts cite and were checked against; SUI-2 v1.0 files identical to `main` `a4cb5b1`) |
| Submission commit | Recorded in `../../../REVIEW_INDEX.md` |
| Origin of the documents | The assistant's private session scratchpad. Copied byte-for-byte; verified with `cmp` and SHA-256 |
| Previous revision | `../r1/` (SUI2-V1_1-R1), unchanged |
| Status | **AWAITING REVIEW** |

## Documents and SHA-256

| Document | Role | SHA-256 |
|---|---|---|
| `SUI2_V1_1_PROPOSED_SPECIFICATION.md` | Part A proposed preregistration v1.1; Part B proposed synthetic-gate rules | `bf861803a26c7e007e0e32238f02d0c3a4699580b9be944d359b9363a02f3ee6` |
| `SUI2_V1_1_PROPOSED_EXPECTED_RESULTS.md` | Proposed G-3 expected results and derivations (incl. B4 arithmetic) | `9fbe3e6b5deb5e17c92c4eba513d6c44db1bb1f40a72b70be67d01704df5950f` |
| `SUI2_V1_1_CHANGE_IMPACT_AND_GOVERNANCE_MATRIX.md` | Change impact vs v1.0, consistency, SUI2-G / R5 compliance, F1–F11 disposition | `4b122dd78c5b6bb7bee594f0a895a7932af370fd2ab216f17fb08d9615688b9b` |
| `SUI2_V1_1_UNRESOLVED_OWNER_DECISIONS.md` | OD-1…OD-11 with alternatives and leading recommendations (not decisions) | `b66acba063213ad0d32422d09bef55ede19e740a2773659e48f1632eb189fb29` |

Verify with `sha256sum -c SHA256SUMS` in this directory.

## What needs independent review

1. **Disposition of F1–F11** (Matrix §7): whether each finding is actually resolved, in particular
   * F1 — outcome-class exclusivity scoped to outcome records; LATE / OPPOSITE_MOVE as attributes (Spec §4.3);
   * F2 — V2 has no fixed limit (Spec §B.2, ER §5.3, OD-6);
   * F3/F4 — CENSORED_DATA comparison with B2-a and the L2/L3 differences across T-A/T-B/T-C (Spec §4.3, ER §4.2);
   * F5 — the case-by-case intermediate-hit proof (Spec §4.3);
   * F6 — processing order at b = 12 and new case L6 (Spec §4.3, ER §4.2, invariant 14-B2c);
   * F8 — the L1 per-bar table (ER §4.2).
2. **B4 statistics** (ER §5): reproduce the V1 limits by hand from the stored histograms (C→E 7, N→E 246, E→N 263,
   B→D 107, D→B 99; VOL-UP w = 4 information-only 249); check the disclosed V1 assumptions (a)–(e); the V2
   conditional examples; the C→E Poisson / binomial figures, rate interval and power table.
3. **Internal consistency** across the four documents (definitions, labels, OD references, thresholds).
4. **Governance**: the SUI2-G status table and R5 statements (Matrix §3–§4).

Evidence files cited (in the repository, read-only, not copied here): `research/mbil/sui2/out_derivations_v2/sui2_derivations.json`;
`research/mbil/sui2/out_null_replicates_v1/{null_replicates,review_figures,acceptance,HASH_RECORD}.json`;
`research/mbil/sui2/derive_sui2.py`; `research/mbil/sui1/synth.py`; `research/mbil/SUI2_FREEZE_GOVERNANCE.md`.

## Completed vs proposed

| Completed (actually done) | Proposed only (not done) |
|---|---|
| Owner accepted directions B1-c, B2-c, B3-a, B4-c (directions only; B4-c mathematical details **not** accepted) | Every text in Part A / Part B of the specification |
| Independent audit of r1 (findings F1–F15) | All v1.1 expected results and thresholds |
| r2 documentation revision for F1–F11 | Resolution of OD-1…OD-11 |
| Closed-form arithmetic on stored, hash-recorded synthetic outputs (no random draws) | Versioned v1.1 files, freeze record (G-4), owner approval (G-5) |
| Read-only verification that v1.0 files match `FREEZE_RECORD_SUI2_SPEC.json` | Any implementation, derivation regeneration, simulation, test or gate run — **none has occurred** |

## Unresolved decisions

OD-1…OD-11 (see `SUI2_V1_1_UNRESOLVED_OWNER_DECISIONS.md`). **Blocking for a freeze:** OD-2 (terminal on an invalid
bar), OD-5 (outcome-class exclusivity incl. F1 scope, E→N, REVERSED), OD-6 (V1 vs V2), OD-7 (SYN2-10 scope),
OD-8 (C→E). OD-11 (case set and offsets) is also required for G-3. Leading recommendations are recommendations,
not decisions.

## Known limitations

* V1 relies on assumptions (a)–(e) and is not statistically validated; V2's threshold depends on the gate sample.
* C→E is not a calibrated 3σ gate: false-fail ≈ 0.00334 holds only under the Poisson model; the rate rests on 12
  isolated events (95% count interval 6.20–20.96); clustering cannot be assessed.
* No stored replicate-level evidence for SYN2-10 w = 3 / w = 5 (UNVERIFIED).
* The relation of observed-only bars to true bars under real missingness is UNVERIFIED (OD-1).
* Audit findings F12–F15 were not in the r2 mandate and were not re-examined.
* RERUN-1 outputs are post-freeze evidence, not in the v1.0 freeze record; any v1.1 freeze record must list them.

## Governance status (as stated in the drafts)

| Condition | Status |
|---|---|
| G-1 | Satisfied |
| G-2 | Satisfied for B1–B3; B4 needs owner confirmation |
| G-3 | Incomplete |
| G-4 | Outstanding |
| G-5 | Outstanding |

## SUI-2 restrictions in force (unchanged by this submission)

DRAFT — NOT APPROVED — NOT FROZEN. SUI-2 v1.0 remains the frozen governing version and was not modified. SUI2-G
G-1…G-5 and binding GMIS R5 restrictions apply in full. This submission does not authorise implementation,
derivations, simulations, tests, gate runs, data access (market, historical, 2022+), downloads, freezing, or changes
to authoritative SUI-2 files. v1.1 is **not ready for implementation**.
