# Phase 6: User Decision Package

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Base commit | `25bbd21` (branch `claude/wonderful-gauss-o1nb5r`) |
| Nature | **Read-only decision preparation.** Nothing in this document is decided, ratified, applied, frozen, executed or purchased. "Recommendation" = Claude's recommendation only |
| Prepared from (read in full or at the cited lines) | See the source table below |

**Authoritative sources:**

| Source | Path | Used for |
|---|---|---|
| Phase 4 package | `research/gmi_review/PHASE4_GOVERNANCE_DECISION_PACKAGE.md` (`1d89bff`) | All decisions |
| SUI-2 prereg (frozen) | `research/mbil/sui2/SUI2_PREREGISTRATION.md` v1.0 | B1–B3 |
| SUI-2 synthetic spec (frozen) | `research/mbil/sui2/SUI2_SYNTHETIC_SPEC.md` v1.0 | B4 |
| SUI-2 derivation code and output | `derive_sui2.py`, `out_derivations_v2/sui2_derivations.json` | B1, B4 |
| SUI-2 audit and B1–B4 brief | `research/mbil/sui2_audit/SUI2_SPEC_INTEGRITY_AUDIT.md`, `SUI2_B1_B4_DECISION_BRIEF.md` | B1–B4 |
| SUI-1 revision governance | `research/mbil/SUI1_SYNTHETIC_REVISION_GOVERNANCE.md` | A3 precedent |
| Governance requirements (ratified) | `research/mission/AURUM_GOVERNANCE_REQUIREMENTS.md` | GR-03 / 12 / 14 / 18 / 19 / 21 / 28, §5 |
| Ratification record | `research/mission/GMI_RATIFICATION_RECORD.md` | R5 |
| Governance addendum draft | `research/mission/GMI_GOVERNANCE_ADDENDUM_v1_DRAFT.md` | GR-31 … 37, S-1 / S-2, C-1 … C-6 |
| Earlier decision documents | `research/gmi_review/OUTSTANDING_DECISIONS_2026-11-20.md`, `DECISION_INDEX_2026-11-20.md` | Wording variants |
| ACI | `research/aci/TIMESTAMP_SPEC_v1_2.md`, `research/aci/schemas.py` | GR-35, GR-36 |
| OIMSI-E1 | `research/oimsi/e1/OIMSI_E1_DESIGN_SPEC_v0_3.md` | GR-33 consistency |
| EID6-E1 | `research/eid/EID6_E1_PREREGISTRATION.md`, `EID6_E1_CLARIFICATION.md`, `EID6_E1_CLARIFICATION_v2.md` | Sources; GR-33 consistency |
| Source sheets | `research/gmi_review/AR8_SOURCE_ACCESS_SHEETS.md` | S1–S8 |

---

## 0. Contradictions and unresolved wording (found in this review; **not resolved here**)

| # | Issue | Where | Why it matters | Decision needed |
|---|---|---|---|---|
| **K-1** | **Three versions of GR-36:**<br>(a) addendum draft: "keeps its source-defined availability only if it is received before the processed frontier … RESTAMPED_LATE";<br>(b) Outstanding Decisions §B: v1.1 receipt-based rule;<br>(c) Phase 4 §B.1: v1.2 store-owned frontier, durable log, conflicts | Addendum §1; OUTSTANDING_DECISIONS §B; PHASE4 §B.1 | Only (c) matches the implemented code (`fbd2953` → `688933a`). Text (a) describes the superseded v1.0 behaviour | Which text is ratified (**recommend (c)**) |
| **K-2** | **Three versions of GR-33:**<br>(a) addendum: one online procedure for "every primary hypothesis registered **from the continuous loop**", type and level fixed at ratification;<br>(b) Decision Index recommendation: alpha-spending 0.05 per year, k = 3;<br>(c) Phase 4 Option T: tiered, "confirmatory studies" | Addendum §1; DECISION_INDEX; PHASE4 §B.3 | **Scope differs.** (a) covers only loop-originated studies; (c) covers all confirmatory studies | The text and the scope (§3.3) |
| **K-3** | **Three versions of S-2 item 8:**<br>"GR-36 test families INV-1 … INV-9 pass …" (addendum);<br>"… INV-1 … INV-9 and the timestamp-integrity tests pass …" (Outstanding);<br>"GR-36 test suites pass …" (Phase 4) | Addendum §3; OUTSTANDING §D; PHASE4 §C | The Phase 4 text is broader and less specific | Which text (**recommend** an explicit list: INV-1 … INV-9, timestamp-integrity and Phase-1 suites) |
| **K-4** | **Two wordings of C-1 … C-6:** the addendum §4 "Resolution in this draft" column vs the Phase 4 §D quoted paraphrases | Addendum §4; PHASE4 §D | Not contradictory in substance, but not word-identical | Which wording is the record (**recommend** the addendum §4 text, which is the formal draft) |
| **K-5** | **GR-35 vocabulary vs the ACI implementation.** The Phase 4 GR-35 lists CONFLICTED and CENSORED_*. The ACI `schemas.py` `IGNORANCE` tuple lacks both (the store uses a separate CONFLICTED constant) | `research/aci/schemas.py:17`; PHASE4 §B.1 | A labelling gap: an `AnalogueResult` cannot carry CONFLICTED | Authorise a one-line vocabulary alignment later, or accept the gap (**no change made**) |
| **K-6** | **B4-c side-effect understated.** Phase 4 says B4-c needs "no new simulation … if per-replicate rates are recomputed from the same seeds". The derivation output stores only pooled null rates (`null_w4.confirmed_per_session`), not per-replicate rates. **B4-c therefore requires re-running the null derivation** (synthetic, same seeds, deterministic) | `out_derivations_v2/sui2_derivations.json`; PHASE4 §A B4 | The re-run is an execution step needing its own authorisation | Acknowledge with B4 |
| **K-7** | **"Permanent freeze at first real-data load" is not a SUI-2 rule.** Phase 4 states it for SUI-2 "under the A3 precedent". The rule exists in SUI-1 governance (G-6: "After the first D2 load, every definition is frozen permanently"). The SUI-2 prereg contains no such clause | `SUI1_SYNTHETIC_REVISION_GOVERNANCE.md:25`; SUI-2 prereg | The irreversibility claim for SUI-2 is a proposed extension, not existing law | Adopt G-6 for SUI-2 explicitly, or not |
| **K-8** | **The exploratory verdict wording conflicts with Option T.** Option T: exploratory studies report "unadjusted … without significance claims". But OIMSI-E1 v0.3 §5 specifies "Holm at family-wise α = 0.05" and INCONCLUSIVE verdicts, and the EID6-E1 prereg §4.5 has "SUPPORTED_EXPLORATORY … permutation p < 0.05" | E1 v0.3 §5, §7; EID6 prereg §4.5 | If Option T is ratified, both documents need wording changes before freeze | Required follow-up edits (not made) |
| **K-9** | **OIMSI-E1's forward confirmation is infeasible as specified under Option T.** v0.3 §9 says "≥ 250 forward sessions per instrument". At α_s = 0.0125 / 3 ≈ 0.0042 (Holm first step ≈ 0.0021) and the v0.3 assumptions, 250 sessions give n_eff ≈ 118 per wall type and δ_MDE ≈ **27.7 pp**. Detecting 7.7 pp needs ≈ **3,240 sessions per instrument (≈ 13.8 years)**, or ≈ 2,550 (≈ 10.9 years) at the maximum rolled-forward α_s ≈ 0.0167 | Computed in this review from v0.3 §7 assumptions | Confirmation is practically unattainable at the target effect | Forward window, effect target or per-study alpha (§3.3) |
| **K-10** | **The EID6-E1 auction-date range is inconsistent and incomplete.** AR-8 S1 says 2010-01-01 … 2021-12-31; Clarification §1 says 2009-01-01 … 2021-12-31. M_d needs **every auction of any security maturing 2010–2021**, including 30-year bonds issued from about 1980 | AR8 S1; Clarification §1, §2.3 | Neither stated range suffices for M_d | Correct the range in the S1 request (recommend: auction dates from the dataset start through 2021-12-31, filtered to securities settling or maturing 2010–2021) |
| **K-11** | **"Third-party-timestamped location" (GR-32) is undefined.** A commit pushed to GitHub carries author-set timestamps and is not an independent timestamp authority | GR-32 | Anchoring could be claimed without independent time proof | Define the mechanism when anchoring is authorised (for example an RFC 3161 TSA or OpenTimestamps) |
| **K-12** | **A Phase 4 cosmetic error.** The B3 alternatives table recommends a, but gives no dependencies line, unlike B1, B2 and B4 | PHASE4 §A | — | None (completed in §1.3 below) |

---

## 1. SUI-2 v1.0 decisions (frozen spec; any change requires a new SUI-2 v1.1 with its own freeze record)

**Compatibility rule for all four.** The frozen v1.0 files cannot be edited (GR-28). Every option below, including
"clarification only", is implemented as **SUI-2 v1.1**:
* a new preregistration revision;
* re-derived expectations where a definition changes;
* a new freeze record.

### 1.1 B1

**Exact decision wording (audit):** "E3: imputation at the start of a bar can inflate ρ and r. The P §2 premise is
false. Needs: an owner decision on whether this needs a revision, and in what form."

**Frozen text at issue:**
* P §2, "Rule against artificial reduced volatility or movement": "Flat-filled minutes can only shrink a bar's range
  and its return magnitude."
* P §2, imputed minute: "flat-filled … (O = H = L = C = last observed close, volume 0)".

**Evidence:** in the synthetic counterexample, ln(H/L) goes from 0.00411 to 0.00655 and r from 0.00232 to 0.00602
when a bar's first 5 minutes are imputed.

| Alternative | Technical consequence | Research consequence | Compatibility with frozen v1.0 |
|---|---|---|---|
| **B1-a** Correct the premise text only; disclose E3 | No rule change; derivations unchanged | E3-affected bars can produce expansion / direction evidence partly from a relocated gap; frequency unknown | v1.1 text erratum; rules identical |
| **B1-b** A bar whose first minute(s) are imputed → all raw values insufficient_data, and no trigger | A new rule. SYN2-12 deterministic expectations rewritten. Stochastic derivations unaffected (verified: `derive_sui2.py` contains no imputation path) | Removes E3. Evidence lost only on affected bars | v1.1 rule change, confined to the imputation table |
| **B1-c** Such bars are invalid | Validity counts change; more CENSORED_DATA | As b, with more censoring | v1.1 rule change to the invalidity conditions |
| **B1-d** A SUI-2 bar builder: O from the first observed minute | A new loader version, diverging from the frozen shared loader (SUI-1 not reopened) | Fixes E3 at the source; a larger audit surface | v1.1; new code to freeze |
| **B1-e** Every imputation-touched window insufficient for every value | The simplest symmetric rule | The largest evidence loss | v1.1 rule change |

* **Dependencies:** SUI-2 v1.1 drafting. SYN2-12. None for ACI / OIMSI / EID (they use session-level states).
* **Recommendation: B1-b.** It removes the defect with the smallest rule change and leaves the stochastic derivations
  valid.

### 1.2 B2

**Exact decision wording (audit):** "Invalid bars in the confirmation sequence and in the evaluation count. Needs: an
owner decision on the skip vs insufficient reading."

**Frozen text at issue:**
* P §2: an invalid bar contributes "nothing: no ρ, r, S, D, F, trigger, baseline value or confirmation step".
* P §3: "for b ≥ 1: confirmed_b = raw_b if raw_b = raw_{b−1}, else confirmed_{b−1}".
* P §4.3: "CONFIRMED at the first b ∈ [t₁+1, t₁+C] … otherwise, at b = t₁ + C, the outcome from the confirmed value"
  (insufficient → CENSORED_DATA).

| Alternative | Technical consequence | Research consequence | Compatibility |
|---|---|---|---|
| **B2-a** raw_b = insufficient_data; normal persistence; counted in clock time | Matches SUI-1 and the derivation; no derivation change | Invalid bars can lead to CENSORED_DATA at t₁ + C | v1.1 clarification; agrees with §4.3's "insufficient → CENSORED_DATA" |
| **B2-b** Skip: no raw; persistence across the gap; not counted toward t₁ + C | Windows stretch; new SYN2-12 cases; the window is capped at b = 12 | Fewer censored outcomes; diverges from SUI-1 | v1.1 rule change |
| **B2-c** Hybrid: no raw; confirmed carried; counted | A new semantics; new tests | Intermediate | v1.1 rule change |

* **Every option needs** a stated rule for a decision evaluation that falls on an invalid bar.
* **Dependencies:** SUI-2 v1.1.
* **Recommendation: B2-a**, with "decide from cv_{t₁+C} as computed; insufficient → CENSORED_DATA". It is consistent
  with SUI-1, the derivation and the frozen outcome table.

### 1.3 B3

**Exact decision wording (audit):** "N→E post-confirmation return to neutral: one record, two categories. Needs: an
owner decision on the categorisation."

**Frozen text at issue:**
* REVERTED_AFTER_CONFIRMATION: "the confirmed value returns to the source value … N→E: neutral".
* NORMALISED_AFTER_CONFIRMATION: "C→E / N→E: cv becomes neutral".
* The category table: "never combined".
* The terminal table: "N→E … neutral → FAILED_REVERTED".

| Alternative | Technical consequence | Research consequence | Compatibility |
|---|---|---|---|
| **B3-a** REVERTED only | DV update; SYN2-14 re-check | Consistent with the terminal table (neutral = reversion for N→E) | v1.1 clarification |
| **B3-b** NORMALISED only | DV update | Inconsistent with terminal semantics | v1.1 change |
| **B3-c** Both, with an exception to "never combined" and a single count in metrics | Metric precedence rule | Weakens the disjointness guarantee | v1.1 change to the owner category list |
| **B3-d** A new N→E-only event | New vocabulary and tests | Clear, but more complex | v1.1 change |

* **Dependencies:** SUI-2 v1.1; derivation (DV) update; SYN2-14.
* **Recommendation: B3-a.**

### 1.4 B4

**Exact decision wording (audit):** "n_gate for per-session null rates (sessions vs replicates). Needs: an owner
decision."

**Frozen text at issue:**
* SS §1: "n_gate is the realised gate denominator; n_deriv is the derivation denominator".
* SYN2-9: per-session confirmed rates; derivation 40,000 sessions; gate 200 × 40.

| Alternative | Technical consequence | Research consequence | Compatibility |
|---|---|---|---|
| **B4-a** Sessions (8,000 / 40,000) | Thresholds: C→E 0.0029, N→E 0.0308, E→N 0.0328, B→D 0.0135, D→B 0.0124 | Strict. Ignores within-replicate dependence, so a correct engine may fail | v1.1 clarification of an ambiguous term |
| **B4-b** Replicates (200 / 1,000) | Thresholds about 2× looser (C→E 0.0167 … E→N 0.0645) | Weak detection of a faulty engine | v1.1 clarification |
| **B4-c** Empirical replicate-level SE, keeping the 3-SE rule | **Rule change.** Needs per-replicate null rates, which are **not stored**, so the null derivation must be **re-run** with the same seeds (K-6) | Statistically appropriate | v1.1 rule change plus an authorised synthetic re-run |

* **Dependencies:** the SUI-2 synthetic gate run only.
* **Recommendation: B4-c**, with the re-run authorised explicitly. If no re-run is wanted, B4-a is the conservative
  fallback.

### 1.5 Related SUI-2 decision raised in this review

| ID | Decision | Alternatives | Recommendation |
|---|---|---|---|
| **B5** (K-7) | Adopt for SUI-2 the SUI-1 G-6 rule "after the first real-data load every definition is frozen permanently; a later change is a new study" | Adopt / do not adopt / adopt with a revision allowance | **Adopt**, consistent with the SUI-1 precedent |

---

## 2. Governance precedence clauses (addendum §0; identical in the draft and Phase 4)

> **P-0.** This addendum adds GR-31 … GR-37. Every existing ratified rule (GR-01 … GR-30, the §5 acceptance
> checklist, the ratification decisions R1 … R5 and the standing programme constraints) remains in force **unchanged**,
> except for the supersession clauses listed in §3. Each supersession clause takes effect only if the owner approves
> that clause individually. Where this addendum and an existing rule appear to conflict and no approved supersession
> clause covers the case, **the existing rule prevails**.
>
> **P-1.** Ratifying this addendum authorises no implementation. In particular it does not lift the GMI-3 prohibition
> (R5; owner AR-4), and it authorises no outward-facing action, purchase, network access or hosting.

**Recommendation: approve P-0 and P-1** as preconditions of any GR ratification.

---

## 3. Governance clauses GR-31 … GR-37 (proposed text = Phase 4 §B.1 unless stated; variants in K-1 … K-3)

### 3.1 GR-31 Evidence modes (identical in all versions)

> Every DerivedRecord, FindingRecord, report and (when separately authorised under GMI-3) PredictionRecord,
> EvaluationRecord or DecisionRecord SHALL carry exactly one evidence mode from {REPLAY, LIVE_OBSERVATION,
> FORWARD_INDEPENDENT}.
> * REPLAY: produced with a simulated clock over held history.
> * LIVE_OBSERVATION: produced with a real clock from data received in operation.
> * FORWARD_INDEPENDENT: only if all of the following hold:
>   (i) the issuing model or rule version was frozen and hashed before the evaluation window began;
>   (ii) the record was appended, and its chain head externally anchored under GR-32, before its target interval
>   started;
>   (iii) no parameter changed during the window except under a frozen adaptation rule (GR-37);
>   (iv) the window, metrics and decision rule were preregistered.
>
> A record failing any condition is LIVE_OBSERVATION. Claims of predictive skill or economic value SHALL cite
> FORWARD_INDEPENDENT evidence only. No statistic SHALL pool records of different modes. Historical research findings
> are REPLAY and keep their existing EXPLORATORY / DEV labels.

| Item | Content |
|---|---|
| Permits | Three-way labelling of records and reports |
| Prohibits | Skill or value claims from REPLAY / LIVE evidence; pooling across modes |
| Changes | GR-03's two-label clause (only through S-1) |
| Dependencies | GR-32 (no FORWARD_INDEPENDENT without anchoring); S-1 |
| Unintended consequences | Every future report must carry a mode. Until anchoring exists, **no** result can support a skill claim. That is intended, but it means confirmation is impossible until forward operation and anchoring are authorised |
| Recommendation | **Ratify** |

### 3.2 GR-32 External anchoring (identical in all versions)

> For every ledger intended to support FORWARD_INDEPENDENT records, the hash of the chain head SHALL be published to a
> third-party-timestamped location:
> * at a declared cadence; and
> * before the earliest target interval it covers begins.
>
> The anchor SHALL contain hashes only: no record content and no personal identifiers. Anchoring is an outward-facing
> action. It requires a separate owner authorisation naming the location, cadence and mechanism. Until such an
> authorisation exists, no record can be FORWARD_INDEPENDENT.

| Item | Content |
|---|---|
| Permits | Nothing by itself |
| Prohibits | Forward-independent labels without anchoring; content or identifiers in anchors |
| Changes | None |
| Dependencies | A separate anchoring authorisation; forward operation |
| Unintended consequences | The undefined timestamp authority (K-11). Published hashes cannot be withdrawn (outward-facing, irreversible) |
| Recommendation | **Ratify the rule; defer the anchoring authorisation**; define the timestamp mechanism when it is requested |

### 3.3 GR-33 Multiplicity (K-2: choose the text and the scope)

**Variant (a), addendum draft:**

> "Every primary hypothesis registered from the continuous loop SHALL be entered in the experiment ledger with: its
> family; the programme count K; an alpha allocation under one online error-control procedure, whose type
> (alpha-investing or LORD-type) and target level the owner fixes at ratification. The loop's sources are HDE drafts
> originating from ACI monitoring, investigations, OIMSI or EID-01. Within one preregistered study, the existing
> family-wise procedures (Holm within the family; Bonferroni-K where already used, GR-19) remain in force; the online
> procedure governs the sequence of studies. A rate limit of at most k new primary studies per quarter applies in
> addition, with k fixed at ratification (the failure-learning design proposes k = 3)."

**Variant (c), Phase 4 Option T (recommended):**

> "Confirmatory studies draw from an annual family-wise budget of 0.05, allocated quarterly (0.0125 per quarter, with
> unused alpha rolling forward within the year only). Each of at most three confirmatory studies per quarter receives
> one third of the quarter's pool, fixed at registration. Holm applies within a study. Alpha is spent once outcome data
> are accessed. Exploratory studies are registered with family and K count, and report unadjusted results without
> significance claims."

**Option T: mathematical definition.**

| Element | Definition |
|---|---|
| Tiers | **Confirmatory:** a FORWARD_INDEPENDENT evaluation, or a never-viewed dataset under GR-14. **Exploratory:** everything else, including every historical run on explored data |
| Annual confirmatory budget | A_y = 0.05 (family-wise, per calendar year y) |
| Quarterly pool | pool_1 = 0.0125; pool_k = 0.0125 + unused_{k−1} for k = 2, 3, 4. Unused alpha at year end expires. Therefore Σ_k spent_k ≤ 0.05 |
| Per-study alpha | At most 3 confirmatory registrations per quarter. Each receives α_s = pool_k / 3, fixed at registration, before data |
| Co-primary endpoints | Holm within the study at level α_s. With 2 co-primaries: the first step at α_s / 2, the second at α_s |
| Error guarantee | Bonferroni (union) bound across studies: P(≥ 1 false confirmatory claim in year y) ≤ Σ_s α_s ≤ 0.05. Within a study, Holm controls family-wise error at α_s |
| Exploratory tier | Ledger registration (family, K). Estimates, CIs and **unadjusted p-values labelled "exploratory, unadjusted"**. **No significance, edge or confirmation claim.** Not limited by the quarterly cap, but subject to GR-21 |
| Repeated hypotheses | A repeat of a tested hypothesis is a new study with a new α_s. A re-test of a rejected mechanism also needs a new rationale and fresh data (GR-21) |
| Unused alpha | Rolls forward within the year only, never across years |
| Cancellation | Before outcome data are accessed: α_s returns to the pool. After access: α_s is spent |
| Amendments | Before data access: same study, same α_s. After data access: a new study and a new α_s; the original result stays on record |
| Families | Own no alpha. No cross-family borrowing (allocation is per study) |
| Legacy | Prospective from ratification. Existing registry verdicts and Bonferroni-K practice are unchanged |
| **Scope (to decide)** | All confirmatory studies programme-wide (Option T text), or only loop-originated studies (addendum text) |

**Is Option T internally consistent with OIMSI-E1?**

| Stage | Assessment |
|---|---|
| **Exploratory stage** (2013–2021) | Consistent in tier, because E1's historical run is exploratory and draws no alpha. **But** v0.3's "Holm at α = 0.05" and verdict wording must be restated as descriptive (K-8). Its 7.7 pp MDE then describes estimation precision, not a significance test |
| **Confirmatory stage** (forward) | **Not feasible as specified** (K-9). At α_s ≈ 0.0042 with 2 co-primaries, 250 forward sessions give δ_MDE ≈ 27.7 pp. About 11–14 years per instrument are needed for 7.7 pp |
| Options to restore feasibility (not chosen) | (i) A longer preregistered forward window. (ii) Allow one study to receive a full quarter's (or year's) pool. With α_s = 0.05 and 2 co-primaries, the first step is 0.025 (z = 2.24) and ≈ 2,000 sessions per instrument (≈ 8.5 years) are still needed for 7.7 pp. (iii) Target a larger effect. (iv) One co-primary only |

**Option S and Option F (alternatives):**
* **Option S:** the same budget applied to all studies, exploratory included. OIMSI-E1's exploratory MDE rises to
  about 9.8 pp.
* **Option F:** LORD++ online FDR at 0.10. It controls the false discovery rate, which is weaker than family-wise
  control.

| Item | Content |
|---|---|
| Permits | Exploratory work without alpha spend. Up to 3 confirmatory studies per quarter |
| Prohibits | Confirmatory claims beyond the budget; significance claims from exploratory runs; peek-and-cancel; cross-study borrowing |
| Changes | GR-19 practice for new studies (within-study Holm, cross-study budget). Affects the OIMSI-E1 and EID6-E1 wording (K-8) |
| Dependencies | GR-31 (tier definition uses FORWARD_INDEPENDENT); GR-14 |
| Unintended consequences | Confirmatory power is very low for event-based intraday studies (K-9). Rolling-forward alpha can create year-end crowding |
| Recommendation | **Ratify Option T, programme-wide scope**, together with an explicit decision on K-9 (recommend (ii): permit a designated single-study allocation of up to one full year's budget, registered in advance) |

### 3.4 GR-34 Claim promotion path (identical in all versions)

> Content labelled INTERPRETED SHALL NOT be stored as, cited as, or converted into:
> * an OBSERVED, PROXY or INFERRED field;
> * a FindingRecord;
> * a model input.
>
> The only route from an INTERPRETED statement to an established finding is:
> HDE draft citing the InterpretationRecord → EME preregistration → test on data not used to generate the statement →
> FindingRecord citing the ledger row. FindingRecords SHALL cite ledger or repository rows, never InterpretationRecords.

| Item | Content |
|---|---|
| Permits | A tested promotion path |
| Prohibits | AI text becoming fact, a field or a model input |
| Changes | Extends GR-01, GR-23, GR-24 |
| Dependencies | None (already enforced in ACI schemas) |
| Unintended consequences | None identified |
| Recommendation | **Ratify** |

### 3.5 GR-35 Ignorance outputs (the Phase 4 version adds CONFLICTED)

> The values UNAVAILABLE, UNCALIBRATED, NO_COMPARABLE_HISTORY, NOT_ASSESSABLE, INSUFFICIENT_EVIDENCE, CENSORED_*,
> CONFLICTED and insufficient_data are valid results. They SHALL be:
> * recorded;
> * counted in every denominator to which they belong;
> * reported.
>
> No component SHALL replace them with a default, an imputed value or a silent omission. A confidence value SHALL be
> emitted only from a calibration record; otherwise the field is UNCALIBRATED.

| Item | Content |
|---|---|
| Permits | Ignorance values as results |
| Prohibits | Silent defaults; manufactured confidence |
| Changes | Extends GR-09, GR-30 |
| Dependencies | K-5 (ACI vocabulary lacks CONFLICTED / CENSORED_*) |
| Unintended consequences | Denominators must include these values, which may lower reported rates. That is intended |
| Recommendation | **Ratify** (the Phase 4 text), with K-5 decided separately |

### 3.6 GR-36 Incremental–full equivalence and ingestion integrity (K-1: Phase 4 text recommended)

> Every derived stream SHALL satisfy advance-incremental(D, I, V, T) ≡ recompute-full(D, I(T), V), byte-identically
> over content hashes. Here I(T) is the set of facts visible at T and V is the version vector.
>
> Facts SHALL keep source_event_time and source_available_time unmodified. received_at and effective_available_at SHALL
> be set once at ingestion:
> * effective = max(source availability, receipt);
> * if that value is at or behind the store-owned processing frontier, it SHALL be set to the frontier plus one tick
>   and marked LATE_AFTER_FRONTIER.
>
> Consumers SHALL commit the frontier before processing up to it. Every ingestion decision SHALL be recorded in a
> durable hash-chained log that reproduces the store on replay. Corrections SHALL cite an admitted vintage v − 1 of the
> same datum. Conflicting deliveries of one identity SHALL be withdrawn (CONFLICTED) until resolved by a correction,
> never resolved by arrival order.
>
> The INV-1 … INV-9, timestamp-integrity and Phase-1 test suites SHALL pass in CI before any engine consumes the
> stream. A failure blocks the stream.

| Item | Content |
|---|---|
| Permits | — |
| Prohibits | Back-dating; silent history rewrites; arrival-order conflict resolution; engines consuming untested streams |
| Changes | Extends GR-04, GR-29; checklist item 8 via S-2 |
| Dependencies | The Phase 1 implementation (`688933a`; 57 tests); S-2 |
| Unintended consequences | Single-writer stores only. Pending corrections and conflicts can stay unresolved indefinitely (no time-out rule) |
| Recommendation | **Ratify the Phase 4 text**; record the rejection of the addendum draft text (a) |

### 3.7 GR-37 No self-tuning on scored outcomes (the Phase 4 text uses "effective availability")

> No rule, threshold, feature, detector or model parameter SHALL be changed using outcomes on which that version is,
> or will be, evaluated.
>
> Parameter updates are permitted only inside an adaptation rule frozen with the version: prequential, so each update
> uses only data with effective availability earlier than the next issue time. The adaptation rule is the frozen
> artefact. The parameter states it produces are versioned derived records.
>
> Any other change creates a new version (draft → preregistration → synthetic gates → single evaluation on data not
> used to develop it → owner approval → release with the old version preserved → monitoring). Its evaluation uses only
> data after its freeze.

| Item | Content |
|---|---|
| Permits | Frozen adaptive rules (only when models are separately authorised) |
| Prohibits | Outcome-driven tuning |
| Changes | Clarifies GR-28 for adaptive states (C-3) |
| Dependencies | GMI-3 (prohibited), so currently without an operational subject |
| Unintended consequences | None now |
| Recommendation | **Ratify** |

---

## 4. Supersession clauses (K-3: choose the S-2 wording)

| Clause | Exact text | Affected documents / rules | Conflict with frozen or ratified material |
|---|---|---|---|
| **S-1** (identical in all versions) | "In GR-03, the mandatory label 'REPLAY vs FORWARD' is replaced by the GR-31 evidence mode. All other GR-03 requirements are unchanged." | GR-03 in `AURUM_GOVERNANCE_REQUIREMENTS.md` (ratified; **not edited**). GR-03's other requirements (hash-chaining, pre-interval append) remain | **None.** Prospective only. Note: GR-03 concerns PredictionRecords, which GMI-3 prohibits, so S-1 has no operative subject today |
| **S-2** | Phase 4: "The GMIS acceptance checklist (§5) is extended, by this addendum and without editing that document, with item 8: 'GR-36 test suites pass for every new or changed derived stream.'"<br>Addendum: "… item 8: 'GR-36 test families INV-1 … INV-9 pass for every new or changed derived stream.'"<br>Outstanding: "… 'GR-36 test families INV-1 … INV-9 and the timestamp-integrity tests pass …'" | §5 checklist of `AURUM_GOVERNANCE_REQUIREMENTS.md` (items 1–7 unchanged; **not edited**) | **None.** Prospective; past milestone acceptances stand |

* **Versioning.** Any later change is a new addendum version with its own clauses. Ratified documents are never
  edited (GR-28).
* **Recommendation:** approve S-1. Approve S-2 with the explicit-list wording (K-3).

## 5. Conflict resolutions C-1 … C-6 (K-4: the addendum §4 text shown; the Phase 4 paraphrase in brackets)

| # | Exact resolution (addendum §4) [Phase 4 §D paraphrase] | Affected | Recommendation |
|---|---|---|---|
| C-1 | "GR-32 requires a separate authorisation. Until then no record is FORWARD_INDEPENDENT; live records are LIVE_OBSERVATION" ["Anchoring requires a separate authorisation; until then no record is FORWARD_INDEPENDENT."] | GR-31, GR-32; the standing outward-facing rule | **Accept; defer anchoring** |
| C-2 | "Within-study family-wise control unchanged. The online procedure across studies. The rate limit counts studies" ["Family-wise control within a study; the GR-33 budget across studies; the rate limit counts studies."] | GR-19; GR-33; the failure-learning design §4 | **Accept**, with the GR-33 option chosen (§3.3). **Note:** "online procedure" fits variant (a); under Option T the cross-study rule is a fixed budget. The wording must follow the chosen GR-33 |
| C-3 | "The adaptation rule is the frozen artefact. Parameter states are versioned derived records" [same] | GR-28; GR-37 | **Accept** |
| C-4 | "No edit. Supersession clause S-2 adds the item by addendum" ["The ratified checklist is not edited; S-2 adds item 8."] | §5 checklist | **Accept** |
| C-5 | "Supersession clause S-1, explicit" ["S-1 replaces only the GR-03 label clause, explicitly."] | GR-03 | **Accept** |
| C-6 | "P-1. Prediction records are referenced only 'when separately authorised'. Applied now to research and derived records" ["Ratification authorises no implementation and does not lift GMI-3 (P-1)."] | R5; AR-4 | **Confirm** |

---

## 6. Source access S1 … S8 (no access is authorised; "verify" and "download" are separate permissions)

**Definitions:**
* **VERIFY** = read the provider's documentation, terms and data dictionary, and make metadata-only calls (no
  records).
* **DOWNLOAD** = retrieve historical records.

Every DOWNLOAD must be read-only, filtered to ≤ 2021-12-31 (server-side where possible), guarded locally, and
recorded in the exposure ledger (GR-14).

| # | Source | Intended use | Coverage [status] | Licensing | Cost | Protected-period implications | Required filters | Read-only? | Recommendation |
|---|---|---|---|---|---|---|---|---|---|
| S1 | US Treasury Fiscal Data: Treasury Securities Auctions Data (`api.fiscaldata.treasury.gov`) | EID6-E1 dose (G_d, M_d) | Reported from 1979 [unverified] | US open data [unverified wording] | Free | The dataset continues past 2022 | Auction dates ≤ 2021-12-31. Range per **K-10**: every auction of any security settling or maturing 2010–2021 | Yes (REST GET) | **VERIFY: approve. DOWNLOAD: approve only after VERIFY and K-10** |
| S2 | FRBNY reference rates (`markets.newyorkfed.org`) | EID H3 | SOFR 2018-04+; EFFR current method 2016-03+ [unverified] | NY Fed Terms of Use | Free | Continues past 2022 | Observation dates ≤ 2021-12-31 | Yes | VERIFY and DOWNLOAD: defer |
| S3 | FRED / ALFRED (`api.stlouisfed.org`; free key) | EID H5; ACI-5 macro vintages | Series-dependent | FRED API Terms | Free (key) | **Vintages published after 2021 carry revised values of earlier data** | Observation dates ≤ 2021-12-31 **and** realtime_end ≤ 2021-12-31 | Yes | Defer both; approve together with ACI-5 |
| S4 | Federal Reserve Board (`www.federalreserve.gov`) | QE window dates (EID6 V2-5); FOMC calendar (OIMSI-E1 flags; ACI-5); H.4.1 | Decades [unverified] | Public US government | Free | Pages include 2022+ items | Dates ≤ 2021-12-31 | Yes | **VERIFY and DOWNLOAD: approve with S1** |
| S5 | GDELT Project (`data.gdeltproject.org`; not BigQuery) | ACI-9 news | GDELT 2.0 from about 2015 [unverified] | Unrestricted; attribution required | Free | Continues past 2022 | File dates ≤ 2021-12-31; theme filter at ingest | Yes | Defer both |
| S6 | IMF PortWatch (`portwatch.imf.org`) | EID H10 | About 2019+ [unverified] | IMF terms [unverified] | Free | **Most relevant events are 2022+**, so the value is mainly forward | Dates ≤ 2021-12-31 | Yes | Defer both |
| S7 | GPSJam (`gpsjam.org`; ADS-B-derived) | EID H8 | From about 2022-02 [unverified] | Unclear; upstream restrictive | Unknown | **Entirely protected** | None possible | Yes | **Do not approve (either)** |
| S8 | ENTSO-E Transparency (`web-api.tp.entsoe.eu`; free token) | EID H7 | About 2015+ [unverified] | ENTSO-E terms [unverified] | Free (token) | Continues past 2022 | Dates ≤ 2021-12-31 | Yes | Defer both |

**Each approval also needs:** a network-allowlist change for the host and, for S3 / S8, a credential via the secure
form.

---

## 7. Research readiness (a completed specification is not authorisation to run)

| Area | Status | Depends on |
|---|---|---|
| **ACI** | Implemented and tested (57 tests). **Not ratified as governed infrastructure** | GR-36 + S-2 for checklist status; K-5 vocabulary; live use additionally needs hosting / feed (deferred) and GR-32 for forward claims |
| **SUI-2** | v1.0 frozen; not implementable | B1–B4 → SUI-2 v1.1 drafting → derivation re-run (B4-c) → v1.1 freeze → implementation authorisation → synthetic gate run → separate real-data authorisation. B5 governs irreversibility |
| **OIMSI-E1** | Design v0.3 ready for prereg drafting; not frozen; no data | E-1 (adopt v0.3); GR-33 choice and K-8 wording; K-9 forward-confirmation design; E-2 data purchase; S4 for event flags; then freeze and execution authorisations |
| **EID6-E1** | Prereg unfrozen; clarification v2 proposed; fields unverified | F-1 (v2 amendments); S1 VERIFY → K-10 → S1 / S4 DOWNLOAD; GR-33 / K-8 verdict wording; dataset confirmation; freeze and execution authorisations |
| **GMI-3** | **Prohibited** (R5 / AR-4) | A separate owner request only. GR-31 / 32 / 37 would then govern it |

## 8. Other open decisions (from Phase 4 §F; unchanged)

| ID | Decision | Recommendation |
|---|---|---|
| E-1 | Adopt OIMSI-E1 v0.3 and authorise preregistration drafting (no data) | Adopt, together with the K-8 / K-9 follow-ups |
| E-2 | OIMSI-E1 data: definitions purchase ($79.33 quoted), then snapshot-quote quotes | Defer until the prereg is frozen |
| F-1 | Adopt the EID6-E1 clarification v2 amendments V2-1 … V2-8 | Adopt |
| F-2 | EID6-E1 freeze conditions (S1 / S4 verification; dataset confirmation; execution authorisation) | Decide after S1 VERIFY |
| X-1 | GMI-3 | Remains prohibited |

---

## USER APPROVAL REGISTER

**Every decision is left unselected.** Mark exactly one column per row.

| ID | Decision | Approved | Rejected | Deferred | Requires clarification |
|---|---|---|---|---|---|
| SUI2-B1 | B1: choose B1-a / b / c / d / e (recommended b) | [ ] | [ ] | [ ] | [ ] |
| SUI2-B2 | B2: choose B2-a / b / c, with its invalid-bar decision rule (recommended a) | [ ] | [ ] | [ ] | [ ] |
| SUI2-B3 | B3: choose B3-a / b / c / d (recommended a) | [ ] | [ ] | [ ] | [ ] |
| SUI2-B4 | B4: choose B4-a / b / c (recommended c, including the synthetic derivation re-run, K-6) | [ ] | [ ] | [ ] | [ ] |
| SUI2-B5 | Adopt the SUI-1 G-6 permanent-freeze-at-first-real-data rule for SUI-2 (K-7) | [ ] | [ ] | [ ] | [ ] |
| GOV-P0 | Precedence clause P-0 | [ ] | [ ] | [ ] | [ ] |
| GOV-P1 | Precedence clause P-1 | [ ] | [ ] | [ ] | [ ] |
| GOV-GR31 | GR-31 Evidence modes | [ ] | [ ] | [ ] | [ ] |
| GOV-GR32 | GR-32 External anchoring (rule only) | [ ] | [ ] | [ ] | [ ] |
| GOV-GR33-TEXT | GR-33 option: T / S / F / addendum variant (a) (recommended T) | [ ] | [ ] | [ ] | [ ] |
| GOV-GR33-SCOPE | GR-33 scope: programme-wide confirmatory studies, or loop-originated only (recommended programme-wide) | [ ] | [ ] | [ ] | [ ] |
| GOV-GR33-K9 | Confirmatory-power provision for OIMSI-E1-type studies (options i–iv in §3.3; recommended ii) | [ ] | [ ] | [ ] | [ ] |
| GOV-GR34 | GR-34 Claim promotion path | [ ] | [ ] | [ ] | [ ] |
| GOV-GR35 | GR-35 Ignorance outputs (Phase 4 text) | [ ] | [ ] | [ ] | [ ] |
| GOV-GR35-K5 | Authorise later alignment of the ACI ignorance vocabulary with GR-35 (code change; K-5) | [ ] | [ ] | [ ] | [ ] |
| GOV-GR36 | GR-36, Phase 4 text (K-1; reject the addendum draft text) | [ ] | [ ] | [ ] | [ ] |
| GOV-GR37 | GR-37 No self-tuning | [ ] | [ ] | [ ] | [ ] |
| GOV-S1 | Supersession clause S-1 | [ ] | [ ] | [ ] | [ ] |
| GOV-S2 | Supersession clause S-2, choosing the item-8 wording (K-3) | [ ] | [ ] | [ ] | [ ] |
| GOV-C1 | C-1 resolution (defer anchoring) | [ ] | [ ] | [ ] | [ ] |
| GOV-C2 | C-2 resolution (wording to follow the GR-33 choice) | [ ] | [ ] | [ ] | [ ] |
| GOV-C3 | C-3 resolution | [ ] | [ ] | [ ] | [ ] |
| GOV-C4 | C-4 resolution | [ ] | [ ] | [ ] | [ ] |
| GOV-C5 | C-5 resolution | [ ] | [ ] | [ ] | [ ] |
| GOV-C6 | C-6 confirmation | [ ] | [ ] | [ ] | [ ] |
| GOV-C-TEXT | Record wording for C-1 … C-6: addendum §4 or Phase 4 §D (K-4) | [ ] | [ ] | [ ] | [ ] |
| GOV-K11 | Define the GR-32 timestamp mechanism at anchoring time | [ ] | [ ] | [ ] | [ ] |
| SRC-S1-VERIFY | S1 Treasury auctions: documentation, terms, data dictionary | [ ] | [ ] | [ ] | [ ] |
| SRC-S1-DOWNLOAD | S1 filtered historical extract (after VERIFY and K-10) | [ ] | [ ] | [ ] | [ ] |
| SRC-S1-K10 | S1 required auction-date range (K-10) | [ ] | [ ] | [ ] | [ ] |
| SRC-S2-VERIFY | S2 FRBNY reference rates: verify | [ ] | [ ] | [ ] | [ ] |
| SRC-S2-DOWNLOAD | S2 download | [ ] | [ ] | [ ] | [ ] |
| SRC-S3-VERIFY | S3 FRED / ALFRED: verify | [ ] | [ ] | [ ] | [ ] |
| SRC-S3-DOWNLOAD | S3 download (with the realtime_end restriction) | [ ] | [ ] | [ ] | [ ] |
| SRC-S4-VERIFY | S4 Federal Reserve Board: verify | [ ] | [ ] | [ ] | [ ] |
| SRC-S4-DOWNLOAD | S4 download | [ ] | [ ] | [ ] | [ ] |
| SRC-S5-VERIFY | S5 GDELT: verify | [ ] | [ ] | [ ] | [ ] |
| SRC-S5-DOWNLOAD | S5 download | [ ] | [ ] | [ ] | [ ] |
| SRC-S6-VERIFY | S6 IMF PortWatch: verify | [ ] | [ ] | [ ] | [ ] |
| SRC-S6-DOWNLOAD | S6 download | [ ] | [ ] | [ ] | [ ] |
| SRC-S7-VERIFY | S7 GPSJam: verify | [ ] | [ ] | [ ] | [ ] |
| SRC-S7-DOWNLOAD | S7 download | [ ] | [ ] | [ ] | [ ] |
| SRC-S8-VERIFY | S8 ENTSO-E: verify | [ ] | [ ] | [ ] | [ ] |
| SRC-S8-DOWNLOAD | S8 download | [ ] | [ ] | [ ] | [ ] |
| RES-E1 | Adopt OIMSI-E1 v0.3; authorise preregistration drafting (no data), including K-8 / K-9 follow-ups | [ ] | [ ] | [ ] | [ ] |
| RES-E2 | OIMSI-E1 data purchase steps | [ ] | [ ] | [ ] | [ ] |
| RES-F1 | Adopt EID6-E1 clarification v2 (V2-1 … V2-8) | [ ] | [ ] | [ ] | [ ] |
| RES-F2 | EID6-E1 freeze conditions | [ ] | [ ] | [ ] | [ ] |
| RES-K8 | Restate the OIMSI-E1 / EID6-E1 verdict wording to match the GR-33 exploratory tier | [ ] | [ ] | [ ] | [ ] |
| X-1 | GMI-3 remains prohibited (confirmation) | [ ] | [ ] | [ ] | [ ] |
