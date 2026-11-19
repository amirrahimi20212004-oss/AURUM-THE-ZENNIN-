# GMI-1 / SUI-1 D1 Report: Synthetic Foundation and Gate Run

| Field | Value |
|---|---|
| Date | 2026-11-19 |
| Authority | Owner message "AURUM GMI — MISSION RATIFICATION AND GMI-1 PRE-IMPLEMENTATION" |
| Verdict | **DESIGN_INVALID.** 6 of 10 synthetic gates pass; SYN-3, SYN-4, SYN-6 and SYN-7 fail. Under A3, the design is **stopped**. No definition, threshold, seed or gate was changed |
| Integrity | Data-isolation violations **0**; frozen-file hashes match; code unchanged since its freeze record; every change in this milestone is a new file (27 added, 0 modified) |
| Cost | **£0** |
| Real data | **None accessed.** No 2010–2021 evaluation, no 2022+ access, no downloads, no paid services, no trading |

**Commits (in order):**

| Commit | Content |
|---|---|
| `6f6ff76` | A1–A4 published and frozen, before any code |
| `ba752b1` | Code implemented and frozen, before the gate run |
| `efdec30` | The single gate run, committed as produced |
| this commit | Post-hoc diagnosis + this report |

---

## 1. Final architecture decisions

| # | Decision | Where |
|---|---|---|
| AD-1 | GMI is the umbrella architecture; the Blueprint and MBIL-1 are its designs; corrections C1–C4 are binding | `research/mission/GMI_RATIFICATION_RECORD.md` R1–R3 |
| AD-2 | **WTA = Wisdom Trading Architecture** (Function Library, Decision Gate, Risk Modulator): historical conceptual context only; no artefact, specification or implementation | Same, §2 |
| AD-3 | Canonical state is a factorised StateVector. S = **median** of 4 (fixed positions); directionality from **D / F** (the ADR v1.0 ER statistic is removed) | `ADR-MBIL-001-CANONICAL-STATE_v1_1.md` R-1, R-2 |
| AD-4 | Windows count **chain positions**. A chain continues only after an included, same-contract session | ADR R-3; prereg v1.1 §2.0 |
| AD-5 | Inclusion is **post-hoc** (G10). It never alters a session's own records | ADR G10 |
| AD-6 | Every lifecycle event is preserved: signals with dispositions, CANDIDATE, CONFIRMED, FAILED_REVERTED, FAILED_OTHER, CENSORED, REVERTED_AFTER_CONFIRMATION | ADR G11; prereg §2.4 |
| AD-7 | Retrospective and outcome rows live in **separate side stores**, not in a PITStore. Reason: the frozen PITStore refuses `available_at` ≥ 2022, and retrospective rows' availability is their real computation time (2026). This is a disclosed implementation choice consistent with ADR G5 | `sui1/availability.py` |
| AD-8 | F3 is a diagnostic only. Fewer than 100 confirmed per type per segment = INSUFFICIENT_EVIDENCE | A4 |
| AD-9 | Synthetic revisions need a logical defect, derived revised expectations, a new frozen version and owner approval; at most 2 | A3 |

## 2. Updated authorisation checklist

See `SUI1_AUTHORIZATION_CHECKLIST_v1_1.md`. Status after this run:

| Stage | Status |
|---|---|
| D1-a: publish and freeze A1–A4 | **Done** (`6f6ff76`) |
| D1-b: implement the synthetic foundation; freeze code | **Done** (`ba752b1`; 16 files hashed; 56 unit tests pass) |
| D1-c: single gate run | **Done**: **DESIGN_INVALID** (`efdec30`) |
| D1 revision (v1.2, synthetic only) | **Needs an owner decision** (§9) |
| D2: real data | **NOT AUTHORISED**; also blocked by the D1 result |

## 3. Files created or modified

**Modified: none** (`git diff --name-status 9f2bca1 HEAD`: 27 A, 0 M, 0 D).

**Created:**

| Group | Files |
|---|---|
| Ratification | `research/mission/GMI_RATIFICATION_RECORD.md` |
| A1–A4 and records | `research/mbil/ADR-MBIL-001-CANONICAL-STATE_v1_1.md`, `SUI1_PREREGISTRATION_v1_1.md`, `SUI1_SYNTHETIC_REVISION_GOVERNANCE.md`, `SUI1_REAL_DATA_ACCEPTANCE.md`, `SUI1_AUTHORIZATION_CHECKLIST_v1_1.md`, `FREEZE_RECORD_SUI1_PREREG_v1_1.json`, `FREEZE_RECORD_GMI1_D1_CODE.json` |
| Code (`research/mbil/sui1/`) | `__init__`, `guards`, `sessions`, `availability`, `bars30`, `state`, `transitions`, `engine`, `retro`, `synth`, `gates`, `run_d1`, `diagnose_d1` (post-hoc, not frozen with the gate code) |
| Tests | `tests/conftest.py`, `test_guards_sessions_availability.py`, `test_state_transitions.py`, `test_engine_synth.py`; `tests_pre_run.log` |
| Outputs | `out_d1/d1_gate_results.json` (write-once), `d1_run.log`, `out_d1_diagnostics/d1_failure_diagnosis.json` (write-once), this report |

**Preserved unchanged:** the v1.0 ADR, preregistration and checklist; all frozen TPI, jdata, mr1, MMF and AP-H23 files;
the research registry; every duplicate platform module.

## 4. Synthetic tests: definitions, expected and observed results

Definitions are exactly `SUI1_PREREGISTRATION_v1_1.md` §4. Seed 20261119. Results are from `out_d1/d1_gate_results.json`.

| Gate | Expected (frozen) | Observed | Result |
|---|---|---|---|
| SYN-1 compression → expansion | (a) ≥ 0.95, (b) ≥ 0.95, (c) ≥ 0.90 | 0.983, 0.981, 0.994 | **PASS** |
| SYN-2 volatility null | ≤ 0.05 per session; contracting share ≤ 0.05 | 0.0016; 0.0105 | **PASS** |
| SYN-3 single-bar spike | (a) ≥ 0.90; **(b) FAILED_REVERTED \| candidate ≥ 0.90**; (c) ≤ 0.05 | 0.995; **0.826**; 0.000 | **FAIL** |
| SYN-4 directional onset | **(a) t₁ ∈ [6, 8] ≥ 0.80**; (b) ≥ 0.80; (c) ≥ 0.99 | **0.734**; 0.912; 1.000 (conditional set 662 / 1,000) | **FAIL** |
| SYN-5 direction null | ≤ 0.15 per session; rate₄ ≥ 5 × rate₀ | 0.087; 0.736 vs 5 × 0.0505 = 0.253 | **PASS** |
| SYN-6 flapping | Every replicate: confirmed changes ≤ max(1, 0.5 × raw) | **649 / 1,000** | **FAIL** |
| SYN-7 session-end censoring | Every replicate: t₁ = 11, CENSORED, none confirmed | **994 / 1,000** | **FAIL** |
| SYN-8 data quality (frozen `build_sessions`) | Every replicate | 200 / 200 | **PASS** |
| SYN-9 causal truncation | 0 mismatches | 0 / 1,300 truncations | **PASS** |
| SYN-10 leakage mutation + allow-list | 100% identical; 0 violations; 0 early side rows | 200 / 200; 0; 0 | **PASS** |

**What passed:**
* The **foundation components** (guard, frozen session builder, availability / as-of controls, causality, leakage
  barriers): SYN-8, SYN-9, SYN-10 and the unit tests.
* Two of the four detection scenarios (SYN-1 and SYN-5).
* Both null false-alarm controls (SYN-2 and SYN-5).

**What failed:** four gates concerning state / transition behaviour or the gates' own expected values.

## 5. Post-hoc failure diagnosis

**Method.** `diagnose_d1.py` re-executes the **frozen** code on the **same** seeds and tabulates the reasons for each
failure. It recomputes no verdict and changes no definition. It ran under the isolation hook with 0 violations.

| Gate | What the failing replicates show | Implementation defect? | Candidate logical defect (A3 G-2): for the owner to judge |
|---|---|---|---|
| SYN-3 | Of 995 t₁ = 7 candidates: 822 FAILED_REVERTED, **173 FAILED_OTHER**. The confirmed value at t₁+3 is `neutral`; raw at bars 8–10 is mostly neutral | No | S is the median of an **even** window (4). With one spike in the window, the median is the mean of the 2nd and 3rd order statistics, which are the two larger of the three low bars. That pushes S above 0.70 in about 17% of replicates, so the confirmed state is `neutral`, not `contracting`. The definition (even-length median) and the gate (which expects reversion to contracting) are inconsistent, and the gate's 0.90 was not derived |
| SYN-4 | t₁ distribution in the conditional set: b6 122, b7 258, b8 106 (sum 486 / 662 = 73.4%); b9–12: 144; no candidate: 32 | No | The 0.80 expectation was not derived from the generator. [I] With drift 1.5 σ_bar per bar: E[F₆] ≈ 1.06, E[F₇] ≈ E[F₈] ≈ 2.12, and F₇ and F₈ share r₇ (correlation 0.5). The approximate P(\|F\| ≥ 2 by bar 8) is about 0.75–0.80, so the gate threshold sits at or above what the scenario can deliver |
| SYN-6 | Failing pairs (confirmed, raw changes): (2, 2) 188, (2, 3) 55, (3, 3) 42, (2, 1) 10, … | No | The bound "≤ 0.5 × raw changes" is **not implied** by 2-evaluation persistence. A raw run of length ≥ 2 is confirmed by design. The scenario also places S ≈ (0.4 + 2.5)/2 ≈ 1.45, at the 1.50 threshold. Confirmed changes can even exceed within-session raw changes: raw changes are counted only from b = 1, while a confirmation at b = 1 can follow a raw change at b = 0 relative to the previous session. **Correction:** the note string inside the write-once diagnosis file ("confirmed ≤ raw") is wrong for this reason. This report supersedes it |
| SYN-7 | All 6 failures: ρ₁₁ < 1.50 (values 1.17–1.49), so no trigger at bar 11 | No | A **100%** requirement on a stochastic single-bar threshold crossing is unreachable in principle: ρ under v = 3 has positive mass below 1.5 (about 0.6% here). The censoring logic itself behaved correctly in every replicate that triggered |

## 6. Data-isolation evidence

| Evidence | Result |
|---|---|
| Audit hook (`sys.addaudithook`, `open` events) active for the whole gate run and the diagnosis | **0** opens under `/home/user/aurum_data` (`data_isolation.violations = []` in both outputs) |
| Probe test (the hook refuses a path under `aurum_data`) | Pass (`test_isolation_hook_blocks_probe`) |
| Guard tests | All 18 frozen-protected names, `market.pkl`, `bias.npy`, the 2022–2026 sidecar, 2024-dated and 2022 `trades_cache` names: **refused** without opening. The two pinned CME names: permitted (not opened) |
| Timestamp guard | ≥ 2022-01-01 refused; the PITStore refuses protected-period records |
| Code paths | No D1 module calls `load_nq` / `load_es` or any reader. The synthetic calendar is 2001, labelled synthetic |
| **Limitation** | The hook observes Python-level opens only, not native-library file access. No native data library (`databento`) is imported by D1 code |

## 7. Reproducibility and hash checks

| Check | Result |
|---|---|
| Pinned frozen files (`build_catalogue.py` `308cbddf…`, `tpi_catalogue.py` `b3a6c507…`, `jdata.py` `2aa65f2d…`, `pit_store.py` `8ab31e57…`) and the v1.0 SUI-1 documents | Match `FREEZE_RECORD_SUI1_PREREG_v1_1.json`; checked by `run_d1.py` before the run |
| Code vs `FREEZE_RECORD_GMI1_D1_CODE.json` (16 files) | Verified before the run and again after it (no change) |
| Determinism | Engine reruns are byte-identical (unit test); content hash is independent of the store instance and `recorded_time` (unit test; SYN-10 200 / 200); same-seed generator outputs identical |
| Output hashes | `out_d1/d1_gate_results.json` `c07f49ca…`; `out_d1_diagnostics/d1_failure_diagnosis.json` `55294b0a…` |
| Environment | Python 3.13.18, numpy 2.5.3, pandas 3.0.5; runtime 139 s |
| Implementation fixes before the freeze (unit-test stage, no gate statistics) | (i) a tuple-construction error in `bars30`; (ii) the content hash wrongly included the store instance name; (iii) one test expectation corrected (sd exactly 0 requires r = 0). All were fixed before `ba752b1`. None occurred after the freeze |

## 8. Cost confirmation

£0. No purchase, download, network access, paid service, BigQuery, broker or trading. Compute: about 2.5 minutes of local
CPU in total.

## 9. GO / NO-GO by implementation stage

| Stage | Recommendation |
|---|---|
| Foundation components (guard, session / roll rules, availability controls, causal and leakage harness) | **Sound**: their gates pass (SYN-8, -9, -10; 56 unit tests). Keep as the GMI-1 foundation |
| SUI-1 state / transition definitions v1.1 | **NO-GO** as frozen (DESIGN_INVALID) |
| **D1 revision v1.2 (synthetic only)** | **HOLD for the owner's decision** under A3. The options below are proposals only; nothing is implemented |
| D2 real-data run | **NO-GO** (D1 failed; not authorised) |
| GMI-3, prediction ledger, forecasting, new experiments | **NO-GO** (not authorised) |

**Revision options** (owner to choose; each needs its revised expected results derived **before** any run, a new
frozen version v1.2 and a full re-run of all 10 gates; A3 allows at most 2 design revisions):

| Gate | Option A: keep the definition, correct the gate | Option B: change the definition |
|---|---|---|
| SYN-3 | Gate on "candidate not CONFIRMED and FAILED (either subtype)" ≥ 0.90, with the reverted share reported; or an analytically derived reverted threshold | Use an odd-length S window (3 or 5), so a single spike cannot move the median. This affects every vol_change gate |
| SYN-4 | Threshold derived from the generator (analytic / independent numerical derivation recorded before the run) | Stronger scenario drift, so detection by bar 8 is well defined. The derivation is required either way |
| SYN-6 | A property the rule implies, deterministically: "no raw run of length 1 is ever confirmed" (100%); with the scenario moved off the 1.50 threshold | — |
| SYN-7 | Condition on the trigger (ρ₁₁ ≥ 1.5), then CENSORED and not confirmed in 100%; trigger rate reported | — |

**Recommendation:**
* Option A for SYN-4, SYN-6 and SYN-7. Their failures are gate-specification defects, and the definitions behaved
  as written.
* An owner decision for SYN-3, where both the gate and the even-window definition are candidates.

All four remain proposals until approved.
