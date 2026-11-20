# Final Review Report (review and clarification phase; from `e388dd4`)

**Scope.** Review and documentation only:
* **No code changed.**
* No experiment, external source, purchase, download, network access, vendor call or GMI-3 functionality.
* Cost £0.

## 1. Confirmed findings

| Area | Finding | Evidence |
|---|---|---|
| ACI source timestamps | Immutable (frozen dataclass; only delivery fields are set at ingestion) | `research/aci/schemas.py:36`, `store.py:77`; `test_timestamps.py::test_5_never_backdated` |
| ACI live causality | Nothing becomes effective before its **recorded** receipt or its source availability | `schemas.py:87–92`; `test_inv9_causal_ordering.py::test_delayed_fact_effective_at_receipt`, `test_timestamps.py::test_1_no_use_before_receipt` |
| ACI replay determinism | Recorded facts reprocess byte-identically in any load order | `store.py:81–87`; `test_timestamps.py::test_2_reprocessing_deterministic` |
| ACI corrections | New vintage; the original is retained; visibility switches at the correction's effective time | `store.py:114–116`; `test_timestamps.py::test_4_corrections_preserve_provenance` |
| ACI committed outputs | Not rewritten by reprocessing (hash-verified segments; version namespaces) | `test_inv5_recovery.py`, `test_inv6_reprocessing.py` |
| ACI fix isolation | ACI code unchanged since `fbd2953`; the change is documented in `research/aci/TIMESTAMP_SPEC.md` | `git diff fbd2953 HEAD -- research/aci/*.py research/aci/tests research/aci/memory` is empty |
| OIMSI-E0 | Unchanged. Report SHA-256 `def9b6cd…`; results SHA-256 `98f4f4ba…`; freeze record 10 / 10 files match | Re-verified this phase |
| Frozen artefacts | 6 freeze records: SUI-2 15, SUI-1 v1.2 7, GMI-1 D1 16, SUI-1 D2 5, SUI-1 prereg v1.1 13, OIMSI-E0 10 files. **0 mismatches.** D2 verdict INSUFFICIENT_EVIDENCE | Re-run this phase |
| Tests | ACI **38 passed**; frozen SUI-1 / GMI-1 suite **64 passed** (synthetic; isolation hook active) | Re-run this phase |
| Repository | No tracked file changed since `e388dd4`; ratified mission documents and registry rows unchanged (see the previous integrity report) | `git diff e388dd4` |

**Data access and activity:**

| Item | Status |
|---|---|
| Protected data | **None accessed in any phase.** Every load path goes through the guard; ACI tests run under the isolation hook; the OIMSI-E0 run read only the 2010–2016 NQ file |
| Market-data reads this phase | **None** (the E0 input hash was not recomputed this time) |
| Market-data experiments | None executed this phase. The only market-data run in the programme's recent phases is the authorised single OIMSI-E0 run (`e635c1d`) |
| Network or vendor calls | **None this phase or in the previous review phase.** The earlier authorised phases made Databento metadata cost calls (AR-7, `b78eb27`) and web searches (literature and source terms) |
| Costs | £0 |

## 2. Remaining technical defects and ambiguities

| ID | Item | Source |
|---|---|---|
| D-1 | The frontier is optional in `FactStore.add()`. A late ingest without a frontier can become effective ≤ watermark, silently missing from committed history (incremental ≠ full) | `research/aci/TIMESTAMP_AUDIT.md`, probe P3 |
| D-2 | `revision_of` and vintage order are not checked | Probe P4 |
| D-3 | No durable ingestion log (FactStore is in memory) | Probe P5 |
| D-4 | First-admitted-wins duplicate policy, so results are order-dependent for conflicting copies or copies with different receipt stamps. TIMESTAMP_SPEC §3 over-claims order independence | Probes P1, P2 |
| A-1 / A-2 (ACI) | `received_at` is caller-supplied; spec wording broader than the code | TIMESTAMP_AUDIT §4 |
| OIMSI-E1 | Sample-size inputs are assumptions (contact and resolution rates, NQ–ES correlation); the MDE is ≈ 7–8 pp. The intraday variance-share estimate for non-expiry days is a known approximation | `research/oimsi/e1/OIMSI_E1_DESIGN_REVIEW.md` |
| EID6-E1 | U-1 … U-8 unverified (dataset, field names, SOMA / FIMA treatment, CMB timing, revisions, intraday settlement timing). NS_d is a proxy for net cash. QE bias in M_d | `research/eid/EID6_E1_MEASUREMENT_AUDIT.md` |

## 3. Outstanding decisions

The full index, with alternatives, consequences, dependencies and labelled recommendations, is in
`research/gmi_review/DECISION_INDEX_2026-11-20.md`:

| Group | Decisions |
|---|---|
| SUI-2 | B1 … B4 |
| Governance | G-0 (addendum), S-1, S-2, C-1 … C-6 (including GR-33 parameters) |
| Data sources | S1 … S8 |
| OIMSI-E1 | E-1, E-2 |
| EID6-E1 | F-1, F-2 |
| ACI | A-1 (authorise D-1 … D-4 fixes) |
| GMI-3 | X-1 (remains prohibited) |

## 4. Recommended next actions (recommendations only)

1. Authorise the ACI fixes D-1 … D-4 (£0, code and tests), then ratify GR-36 and S-2.
2. Decide B1 … B4 (recommended: b / a / a / c), then SUI-2 v1.1 drafting.
3. Approve sources S1 and S4 for field verification only, then finalise EID6-E1 with amendments A-1 / A-2.
4. Adopt the OIMSI-E1 v0.2 resolutions and authorise drafting of a preregistration, with no data purchase.
5. Ratify GR-31, 32, 34, 35, 37 with S-1. Fix the GR-33 parameters. Defer C-1 anchoring until forward operation is
   authorised.

## 5. Commit references

| Commit | Content |
|---|---|
| `9afa7de` | Consolidated review (baseline for this programme phase) |
| `3ddf58b` / `e635c1d` | OIMSI-E0 freeze / single run and report |
| `b78eb27` | AR-7 cost quotes |
| `9095404` | ACI foundation v1.0 |
| `619f951` | B1–B4 brief; governance addendum draft v1 |
| `8f6c306` | AR-8 sheets; EID6-E1 preregistration (unfrozen) |
| `fbd2953` | ACI timestamp spec v1.1 |
| `f68c72c` | OIMSI-E0 reading guide; OIMSI-E1 proposal |
| `721e96f` | EID6-E1 clarification; outstanding-decisions document |
| `e388dd4` | Integrity report |
| *(this commit)* | This phase: `research/aci/TIMESTAMP_AUDIT.md`, `research/oimsi/e1/OIMSI_E1_DESIGN_REVIEW.md`, `research/eid/EID6_E1_MEASUREMENT_AUDIT.md`, `research/gmi_review/DECISION_INDEX_2026-11-20.md`, this report. **Documentation only** |
