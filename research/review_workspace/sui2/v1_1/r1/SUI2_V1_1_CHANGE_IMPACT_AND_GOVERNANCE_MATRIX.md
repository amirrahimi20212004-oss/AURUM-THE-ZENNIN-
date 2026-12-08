# SUI-2 v1.1 — Change-Impact and Governance Matrix

> **STATUS: DRAFT — NOT APPROVED.** Analysis of the proposed v1.1 (`SUI2_V1_1_PROPOSED_SPECIFICATION.md`). It
> authorises nothing. v1.0 files are unchanged (hashes verified against `FREEZE_RECORD_SUI2_SPEC.json`, §6).

Abbreviations: **P** = `research/mbil/sui2/SUI2_PREREGISTRATION.md` v1.0; **SS** = `SUI2_SYNTHETIC_SPEC.md` v1.0;
**DV** = `derive_sui2.py`; **ARCH** = `SUI2_ARCHITECTURE.md`; **SIA** = `sui2_audit/SUI2_SPEC_INTEGRITY_AUDIT.md`;
**BR** = `sui2_audit/SUI2_B1_B4_DECISION_BRIEF.md`; **GOV** = `research/mbil/SUI2_FREEZE_GOVERNANCE.md`;
**ER** = `SUI2_V1_1_PROPOSED_EXPECTED_RESULTS.md`; **OD** = `SUI2_V1_1_UNRESOLVED_OWNER_DECISIONS.md`.
Line numbers refer to v1.0 files at commit `a04770d` (SUI-2 files identical to `main` `a4cb5b1`).

---

## 1. Change-impact matrix

Impact codes: **CH** = text changed; **ADD** = text added; **UNCH-V** = unchanged, verified unaffected;
**UNCH-E** = unchanged in rule, effect changes (more invalid bars / carried values); **OD** = depends on a decision.

### 1.1 B1-c — leading in-bar imputation makes a bar invalid

| Item (v1.0 location) | Impact | v1.1 handling |
|---|---|---|
| Definitions: imputed minute (P l.27) | UNCH-V | Kept |
| New terms: bar-leading unobserved minute; permitted in-bar imputed minute | ADD | Part A §2 table |
| Valid bar (P l.30) | CH | First minute observed; imputed minutes all permitted in-bar |
| Invalid-bar conditions (P l.33–38) | ADD | Condition 1a; condition 2 note |
| Premise sentence (P l.40–41) | CH | Replaced by exact proposition + UNVERIFIED mechanism disclosure; ⟦OD-1⟧ |
| Asymmetry table (P l.43–48) | UNCH-V (rule) | Justification restated; directional part ⟦OD-1⟧ |
| Baselines (P l.50, l.56–57) | UNCH-V | 1a bars already excluded (≥ 1 imputed minute) |
| ρ, r, S, D, F windows (P l.61–67) | UNCH-E | More windows undefined where 1a bars occur |
| Triggers C→E / N→E / B→D (P l.113–117) | UNCH-E | E3-inflated triggers impossible (ER §3.1 corollary) |
| D→B zero-imputation condition (P l.118) | UNCH-V | Kept |
| Retrospective estimator NA_INCOMPLETE (P l.205) | UNCH-E | More NA_INCOMPLETE possible; note added |
| M8 history (P l.263–264) | UNCH-V | Zero-imputed valid bars only — 1a bars never qualified |
| §10 differences table (P l.319–331) | ADD | v1.1 rows |
| SYN2-12 (SS l.63) | CH | Placement of 15-/16-minute bars fixed; cases 12-viii…12-xiii (ER §3.2) |
| SYN2-16 (SS l.73) | UNCH-V | ER §2 |
| Stochastic gates SYN2-1…10, 13 | UNCH-V | No imputed minutes in stochastic sessions (`sui1/synth.py` l.50; DV l.32–39) |
| ARCH l.55, l.216; Freeze report l.26 (rationale docs) | UNCH (superseded where they differ, P l.8 precedence) | No edit; v1.1 governs |
| Frozen loader `sui1/bars30.py` | UNCH-V | Validity derived in SUI-2 code from per-minute `imp` (bars30 l.15; first minute of bar = index 30·b) |
| SUI-1 v1.2 / D2 | UNCH-V | Not reopened |
| Audit E1, E2, E3 (SIA l.43–45) | E3 resolved; E1/E2 unchanged | Residual trailing-gap return issue disclosed ⟦OD-1⟧ |

### 1.2 B2-c — invalid observation skipped, confirmed value carried, fixed window

| Item (v1.0 location) | Impact | v1.1 handling |
|---|---|---|
| Invalid-bar definition "no confirmation step" (P l.29) | CH | Skip for persistence; carried confirmed; evaluation exists on clock |
| Confirmation rule (P l.75–77) | CH | prev(b); carry at invalid; P-B2-1…4 |
| Decision 5 session-locality (P l.79–84) | UNCH-V | prev(b) restricted to the same session |
| Triggers (P l.111–118) | ADD | No trigger at invalid evaluation; carried values read by sources and cv_{b−1}/cd_{b−1} |
| Processing order, decision rules (P l.133–140) | ADD | Fixed clock window; decisions read carried values |
| Outcome table (P l.142–148) | UNCH (table); OD | Terminal-invalid case ⟦OD-2⟧ T-A / T-B / T-C |
| E→N lifecycle (P l.150–153) | UNCH-E | Same rules; carried values apply |
| LATE flag (P l.155–156) | UNCH-V | Clock-based, unchanged |
| Session-end censoring (P l.140) | UNCH-V | Applies whether or not bar 12 valid |
| Post-terminal events (P l.158–163) | ADD | No first event at an invalid evaluation |
| CENSORED_DATA (P l.144–148; ARCH l.139) | UNCH-E | Arises later after a gap (P-B2-3); fewer CENSORED_DATA than the B2-a reading |
| M7, M10 (P l.192, l.195) | ADD | ⟦OD-4⟧ |
| SYN2-12 (SS l.63) | ADD | ER §4.1–4.3 |
| SYN2-14 (SS l.71) | ADD | 14-B2a…d |
| SYN2-R (SS l.74) | UNCH-V | Constructed v1.2 sequences contain no invalid bars; P-B2-1 |
| DV `confirm()` (DV l.76–80) | Code change needed at implementation (not now) | Stochastic outputs unchanged (P-B2-1) |
| Brief statement "each option needs a t₁+C rule" (BR l.70–71) | Addressed | Part A §4.3, ⟦OD-2⟧ |
| Audit L2 (SIA l.114) | Resolved subject to OD-2 | — |

### 1.3 B3-a — return to source → REVERTED_AFTER_CONFIRMATION only

| Item (v1.0 location) | Impact | v1.1 handling |
|---|---|---|
| Post-terminal table (P l.160–163) | CH | NORMALISED only when value ≠ source |
| Precedence rule | ADD | Part A §4.3 steps 1–4 |
| Category table (P l.165–177) | CH (marker) | Exclusivity statement; L3 ⟦OD-5⟧ |
| Terminal outcome table (P l.142–148) | UNCH-V | Precedent: N→E neutral → FAILED_REVERTED (l.145) — consistent |
| M6 (P l.191) | CH | Count per precedence rule |
| SYN2-14 "disjoint classes" (SS l.71) | CH | 14-disj, 14-B3a…d |
| Any stochastic gate | UNCH-V | No statistic reads post-terminal records (ER §2.3) |
| DV post-terminal code (DV l.179–193) | Code change needed at implementation (not now) | Lines 185–190 emit both for N→E |
| ARCH l.141–146 (rationale) | UNCH | Consistent with B3-a (NORMALISED "VOL-UP / DIR-ON only"); v1.1 governs |
| Audit L1 (SIA l.113) | Resolved | — |
| Audit L3 (SIA l.115) | Open | ⟦OD-5⟧ |
| Audit L4 (SIA l.116) | Unchanged | Note retained |

### 1.4 B4-c — replicate-level empirical SE for SYN2-9

| Item (v1.0 location) | Impact | v1.1 handling |
|---|---|---|
| Threshold rule (SS l.12–26) | CH | SYN2-9 excluded from binomial rule; Part B §B.2 |
| n_gate meaning (SS l.22; audit N1) | CH (clarification) | Replicates for SYN2-9; scenario replicates / conditioning counts elsewhere |
| SYN2-9 (SS l.59) | CH | Estimand, statistic, SE (V1/V2 ⟦OD-6⟧), threshold, decision; C→E ⟦OD-8⟧ |
| SYN2-10 null rows (SS l.60–61, l.78–82) | OD | ⟦OD-7⟧; w = 3/5 data UNRESOLVED |
| Clamp p̃ in other gates (SYN2-1c, 2b, 6c, etc.) | UNCH | Outside B4 scope; noted in §4 |
| Derived p values | UNCH-V | Pooled means unchanged |
| Gate size 200 × 40, seed 20261122 (SS l.9) | UNCH | ⟦OD-10⟧ |
| SS §3 assumptions (l.91–107) | ADD | Part B §B.4 items 7–9 |
| Stored RERUN-1 outputs | Used read-only | `per_replicate_counts` available for w = 4 only |
| Audit N1, N2 (SIA l.128–142) | Resolved subject to OD-6/7/8 | — |

### 1.5 Documents that would need new versioned files at freeze (not created)

| File | Needed? | Note |
|---|---|---|
| `SUI2_PREREGISTRATION_v1_1.md` | Yes | From Part A |
| `SUI2_SYNTHETIC_SPEC_v1_1.md` | Yes | From Part B + ER |
| `derive_sui2_v1_1.py` (or versioned DV) | Yes, at implementation stage | B2 `confirm()`, B3 post-terminal; ⟦OD-3⟧ for regenerated outputs |
| `FREEZE_RECORD_SUI2_SPEC_v1_1.json` | Yes | G-4 |
| ARCH, design docs, freeze report v1.0 | No | Rationale documents; precedence clause |

---

## 2. Internal consistency check

| Check | Result |
|---|---|
| B1-c vs v1.0 condition 1 (leading-missing) | Consistent; 1 ∪ 1a ≡ "first minute not observed" |
| B1-c vs SYN2-12 (ii) "15-minute bar valid" | **Conflict if the 15 minutes start at offset 0** → resolved by fixing placement (ER §3.2; ⟦OD-11⟧) |
| B1-c vs baselines / M8 | Consistent (already excluded) |
| B1 proposition vs v1.0 asymmetry rule | Range: consistent. Return: residual limitation ⟦OD-1⟧ |
| B2-c vs P l.29 "no confirmation step" | Reconciled: "skipped for persistence, confirmed carried" |
| B2-c vs Decision 5 | Consistent: prev(b) within session |
| B2-c vs fixed window / LATE | Consistent: clock evaluations |
| B2-c vs v1.0 when no invalid bars | Identical (P-B2-1) → stochastic derivations unchanged |
| B2-c terminal case | Literal implication T-A; alternatives ⟦OD-2⟧ |
| B2-c vs B3 post-terminal | Consistent: no event first recorded at invalid evaluation |
| B3-a vs terminal table | Consistent (source-return precedence, P l.145) |
| B3-a vs category table | Consistent for post-terminal events; L3 remains ⟦OD-5⟧ |
| B3-a vs M6 | Consistent; N→E counted once |
| B4-c vs derived means | Consistent (unchanged) |
| B4-c vs SYN2-10 | Inconsistent unless ⟦OD-7⟧ decided |
| B4-c C→E | Approximation invalid ⟦OD-8⟧ |
| v1.1 vs audit open decisions (SIA l.197–200) | B1, B2, B3, B4 each addressed; L3, L5 surfaced as OD-5, OD-9 |
| v1.1 vs brief (BR) | Uses accepted options B1-c, B2-c, B3-a, B4-c only; brief's "B1-c: simplest; more CENSORED_DATA" — under B2-c, carry reduces CENSORED_DATA relative to B2-a |
| v1.1 vs GOV | §3 below |
| Design doc "maximum 2 revisions" (`SUI2_SYNTHETIC_TEST_DESIGN.md` l.52; SUI-1 §5) | v1.1 is the first revision |

---

## 3. SUI2-G compliance (GOV §1–§3)

| Condition | Requirement (GOV l.22–28) | Status | Evidence / outstanding |
|---|---|---|---|
| **Precondition** | No SUI-2 version has loaded real data (GOV §3) | **Satisfied** as far as the repository shows | GOV l.38 "Current state: no SUI-2 version has loaded real data"; no SUI-2 engine code exists; only synthetic outputs in `sui2/out_*`; latest change to SUI-2 files 2026-11-20 (`7645431`) |
| **G-1** | A gate failed, or an implementation or specification defect was found | **Satisfied** | Specification defects found in SIA (commit `655cd15`): E3, L1, L2, N1/N2 |
| **G-2** | Documented logical defect | **Satisfied for B1, B2, B3; satisfied for B4 as an ambiguity/inadequacy** — owner confirmation recommended | B1: false premise (P l.40) with counterexample. B2: P l.29 vs l.75–77 contradiction (SIA L2 "blocking"). B3: disjointness contradiction (SIA L1). B4: n_gate undefined (N1) and SE form inappropriate for dependent per-session counts (N2); B4-c is a rule replacement chosen by the owner, which goes beyond the minimum needed to resolve N1 |
| **G-3** | Revised expected results written **before** the revised run, with derivation | **Partially satisfied (draft)** | ER: unchanged stochastic values with exact argument; SYN2-9 V1 thresholds; SYN2-12/14 cases. **Outstanding:** OD-2, OD-5, OD-6, OD-7 (w = 3/5 data), OD-8, OD-11 |
| **G-4** | New frozen version: new versioned files and freeze record; earlier versions and outputs preserved | **Outstanding** | Nothing created or frozen; v1.0 preserved (hashes verified, §6) |
| **G-5** | Owner approval before the revised run | **Outstanding** | Owner acceptance covers this draft only |
| Seeds part of the frozen version | GOV l.30 | **Satisfied in draft** | Unchanged seeds ⟦OD-10⟧ |
| Revision record contents (SUI-1 §3: defect statement, minimal diff, revised expectations, impact on other gates, version, approval) | — | Items 2–5 present in draft; 6–7 outstanding | Impact on other gates: §1 above; all gates to be re-run in full in any future run (SUI-1 §3.5) |

**Exact steps remaining before any implementation (each a separate owner action):** (1) decide OD-1…OD-11;
(2) confirm G-2 defect statements; (3) approve the final G-3 expected results (and, if OD-7b or OD-3b, separately
authorise the replicate-level / regenerated derivation first); (4) create versioned v1.1 files and freeze record
(G-4); (5) approve v1.1 (G-5); (6) separately authorise implementation; (7) separately authorise one full synthetic
gate run.

---

## 4. Ratified GMIS governance and R5 check

| Restriction (GMIS ratification record R5, `research/mission/GMI_RATIFICATION_RECORD.md` l.17; prereg §11) | This draft |
|---|---|
| No historical (2010–2021) evaluation | None. No data opened |
| No 2022+ access | None |
| No downloads, paid services | None |
| No GMI-3, prediction-ledger development, new forecasting models | None |
| No additional research experiments | None run. Only arithmetic on stored, hash-recorded synthetic outputs. **Note:** OD-7b and OD-3b would require new derivation runs and therefore separate authorisation |
| No modification of frozen research | None. v1.0 files, freeze records and outputs unchanged (§6) |
| No live trading | None |
| R4 scope (GMI-1 synthetic foundation) | Unaffected |
| SUI-1 frozen verdict | Not reopened |

Also outside scope and not touched: the clamp in other near-0/1 gates (SYN2-1c 0.9953, SYN2-2b 0.9994, SYN2-6c
0.0004) — a related B4-type question the owner has not raised.

---

## 5. Risks of the accepted directions (disclosed, not re-litigated)

| Decision | Disclosed consequence |
|---|---|
| B1-c | More invalid bars on real data (frequency UNVERIFIED); one imputed first minute invalidates a bar |
| B2-c | Outcomes can rest on pre-gap confirmed values (ER §4.2 L2/L3 under T-A); missing data surfaces as `insufficient_data` one evaluation later than under B2-a |
| B3-a | None material; C→E and B→D can still carry both events at different evaluations |
| B4-c | C→E approximation invalid; V2 lenient; w = 3/5 data missing; not validated |

## 6. Integrity of v1.0 (verified read-only)

sha256 prefixes match `FREEZE_RECORD_SUI2_SPEC.json`: P `fcf76dcd…`, SS `75b37009…`, DV `189f9310…`, derivations
`958dc488…`, ARCH `eba85604…`. RERUN-1 outputs match `HASH_RECORD.json`: `null_replicates.json` `0481d6f1…`,
`review_figures.json` `ebbe8d61…`, `acceptance.json` `4e8af602…`. Working tree clean at `a04770d`.
