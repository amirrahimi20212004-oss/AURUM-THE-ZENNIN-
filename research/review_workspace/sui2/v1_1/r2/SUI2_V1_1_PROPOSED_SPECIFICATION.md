# SUI-2 Proposed Specification v1.1 — Preregistration (Part A) and Synthetic-Gate Rules (Part B)

> **STATUS: DRAFT — NOT APPROVED — NOT FROZEN.** Revision r2 (post-audit; addresses independent-audit findings F1–F11).
> Proposed text only. Not frozen, not authorised, not committed. It authorises no
> implementation, no derivation or gate run, no v1.1 freeze and no real-data load. **SUI-2 v1.0
> (`research/mbil/sui2/SUI2_PREREGISTRATION.md`, sha256 `fcf76dcd…`; `SUI2_SYNTHETIC_SPEC.md`, sha256 `75b37009…`;
> `FREEZE_RECORD_SUI2_SPEC.json`) remains the governing frozen version and is not modified.**
>
> **How to read this draft.** Part A is the complete v1.0 preregistration text with the v1.1 changes applied in
> place. **Change markers (r2, F10):**
> * **[v1.1-B1] … [v1.1-B4]** — content change implementing the owner-approved direction B1-c, B2-c, B3-a or B4-c;
> * **[v1.1]** — version, status, authority, cross-reference or governance text required by the revision itself;
> * **[v1.1-ED]** — editorial correction of v1.0 wording with no intended change of rule; **each requires owner
>   confirmation (⟦OD-9⟧)**;
> * **⟦OD-n⟧** — the passage depends on an unresolved owner decision in `SUI2_V1_1_UNRESOLVED_OWNER_DECISIONS.md`;
>   where alternatives exist, each alternative's exact wording is given and **none is selected**.
>
> Every row or passage whose content differs from v1.0 carries at least one of the first three markers. Text with no
> marker is carried over from v1.0 unchanged (checked by a read-only diff against v1.0 in r2).
>
> **Owner decisions this draft implements** (owner message "SUI-2 v1.1 — Specification Revision and
> Preregistration Draft"): B1-c, B2-c (direction), B3-a, B4-c (candidate direction). Acceptance authorises this
> draft only.

| Field | Value |
|---|---|
| Study | **SUI-2**, a new study, independent of SUI-1 (A3 G-6) |
| Version | **v1.1 (proposed)**. Would supersede v1.0 only after the SUI2-G procedure (G-1 … G-5) is completed, including a v1.1 freeze record and owner approval |
| Status | **DRAFT — NOT APPROVED — NOT FROZEN.** v1.0 stays FROZEN (`FREEZE_RECORD_SUI2_SPEC.json`). Implementation and synthetic execution are **not** authorised |
| Authority (v1.0) | Owner message "AURUM GMI-1.6 — SUI-2 SPECIFICATION FREEZE AUTHORIZATION" (Decisions 1–5) |
| Authority (v1.1) | **[v1.1]** Owner B1–B4 acceptance (draft preparation only). Revision governance: `research/mbil/SUI2_FREEZE_GOVERNANCE.md` (SUI2-G) |
| Defect basis (G-2) | **[v1.1]** `research/mbil/sui2_audit/SUI2_SPEC_INTEGRITY_AUDIT.md` (E3, L1, L2, N1, N2) and `SUI2_B1_B4_DECISION_BRIEF.md` |
| Supersedes | `SUI2_PREREGISTRATION_DRAFT.md` (preserved). Architecture `SUI2_ARCHITECTURE.md` remains the rationale document. Where they differ, **this document governs** (differences in §10) |
| SUI-1 | v1.2 permanently frozen; D2 = INSUFFICIENT_EVIDENCE; nothing reclassified |
| Seeds | Gate seed **20261122**; derivation seed **20261121**. SUI-1 seeds 20261119 / 20261120 are never reused |
| Owner decisions after derivation run 1 | **S-1:** directional confirmation window C = 3. **S-2:** G4 diagnostic-only for B→D / D→B (§6, §10) |

## 1. Data (no data is used before separate authorisation)

| Stage | Data | Label |
|---|---|---|
| Synthetic gates | Frozen SUI-1 generator (`sui1/synth.py`) | — |
| Exploratory (separate approval) | Held CME NQ 2010–2016 / 2017–2021 (SUI-1 files and hashes) | **EXPLORATORY.** Hindsight-informed; no confirmation claim |
| Confirmatory (separate approval) | Data never inspected in SUI-1 / SUI-2 design (`SUI2_DATA_REQUIREMENTS.md` §3) | CONFIRMATORY |

## 2. Minutes, bars, validity (Decision 3)

| Term | Exact definition |
|---|---|
| **Observed minute** | An RTH minute (09:30–15:59 ET) with a vendor 1-minute bar in the raw data |
| **Leading-missing minute** | An RTH minute before the session's first observed minute. It is left empty (NaN) by the frozen `build_sessions` |
| **Imputed minute** | An RTH minute without a vendor bar **after** the first observed minute. It is flat-filled by the frozen `build_sessions` (O = H = L = C = last observed close, volume 0) and flagged `imp` |
| **Bar-leading unobserved minute** **[v1.1-B1]** | A minute in 30-min bar b that has no vendor bar and lies **before the first observed minute of bar b**. It is either a leading-missing minute (session start) or an imputed minute (an **in-bar leading imputed minute**, flat-filled from a close in an earlier bar). A bar has one if and only if **its first minute (minute offset 0 within the bar) is not observed** |
| **Permitted in-bar imputed minute** **[v1.1-B1]** | An imputed minute in bar b that lies **after** the first observed minute of bar b (internal or trailing). Its fill value is the close of an observed minute **of the same bar** |
| **Missing bar** | A 30-min bar with **zero observed minutes** (all leading-missing, or all imputed, e.g. every bar after an early close). Always invalid |
| **Invalid bar** **[v1.1-B2]** | A bar meeting any one of the conditions below. An invalid bar contributes **no** ρ, r, S, D, F, raw value, trigger or baseline value (v1.0 wording: "contributes **nothing**: no ρ, r, S, D, F, trigger, baseline value or confirmation step"). Its evaluation is **skipped for persistence** and the previous confirmed value is **carried** (§3, "Confirmation"); the evaluation still exists on the session clock and counts toward t₁ + C (§4.3) |
| **Valid bar** | Not invalid. Its first minute is observed **[v1.1-B1]**. It may contain 1–15 imputed minutes, all of them permitted in-bar imputed minutes **[v1.1-B1]**. It is flagged `LOW_QUALITY` if it has ≥ 5 imputed minutes |
| **Imputation-touched window** | A window (S, D or F) containing at least one valid bar with ≥ 1 imputed minute |

**Conditions that make a bar invalid:**
1. any leading-missing minute;
1a. **[v1.1-B1]** any **in-bar leading imputed minute**, i.e. the bar's first minute (offset 0) is an imputed minute.
    Conditions 1 and 1a together are equivalent to: *the bar's first minute is not observed*. One such minute
    suffices; the 15-minute allowance of condition 2 does not apply to it;
2. **more than 15 imputed minutes** (exactly 15 is not invalid by this rule alone). **[v1.1-B1]** Counted over all
   imputed minutes of the bar; under condition 1a every counted minute in a valid bar is a permitted in-bar imputed
   minute;
3. any non-finite or non-positive O / H / L / C, or H < L;
4. a minute whose contract differs from the session's first observed contract;
5. no slot baseline (§3).

**[v1.1-B1] Corrected premise (replaces the v1.0 sentence "Flat-filled minutes can only shrink a bar's range and its
return magnitude", which is false: audit E3, `sui2_audit/edge_imputation_check.py`).**

* **Proposition (exact, by construction).** In a valid bar (first minute observed, conditions 1 and 1a), every imputed
  minute is filled with the close of an earlier observed minute **of the same bar**. Therefore O_b, H_b, L_b and C_b
  **equal** the open, high, low and close of the bar's observed minutes alone. Imputation adds no price that was not
  observed in the bar.
* **Relative to the true (complete) bar**, the effect depends on why minutes are missing. This is **UNVERIFIED** for
  real data:
  * *no trade occurred* (vendor emits no bar): the observed-minute bar is the true bar; range and return are exact;
  * *trades occurred but were not delivered* (outage; the frozen synthetic generator models this,
    `sui1/synth.py` `minute_frame`): range is a **lower bound** of the true range (it can only be under-stated).
    Internal imputed minutes leave r exact (O and C are observed). **Trailing** imputed minutes set C_b to the last
    observed close instead of the true close, so |r_b| **can be either under- or over-stated**.
* The v1.0 rule below is kept for **range-based** quantities on the basis of the proposition (range is never inflated).
  For **return-based** quantities it is kept as owner policy with the disclosed limitation above (trailing
  imputation under outage semantics can inflate |r|). ⟦OD-1⟧

**Rule against artificial reduced volatility or movement** (v1.0 table, unchanged):

| Quantity | In an imputation-touched window |
|---|---|
| raw `vol_change` | May be `expanding` if S ≥ 1.50. **Otherwise `insufficient_data`** (never `contracting` or `neutral`) |
| raw `directionality` | May be `directional_up` / `directional_down` if \|D\| ≥ 2.0. **Otherwise `insufficient_data`** (never `balanced` or `intermediate`) |
| D→B trigger (s·F ≤ 0) | Is **not** evaluated when bar k−1 or k has any imputed minute |
| E→N trigger | Requires raw_k ∈ {neutral, contracting}. It is therefore never produced by an imputation-touched window |

**Baselines** use only valid bars with **zero** imputed minutes. **[v1.1-B1]** (Unchanged in effect: a bar with an
in-bar leading imputed minute has ≥ 1 imputed minute and was already excluded from baselines in v1.0.)

## 3. State (unchanged formulas and thresholds; session-local per Decision 5)

**Baseline (unchanged).** For session s: the 20 most recent **included** sessions before s (included = ≥ 380 RTH
observed minutes and a single contract; post-hoc).
* Per slot: med_b = median ln(H/L) and σ_b = sample s.d. (ddof 1) of ln(C/O), over usable baseline bars (valid,
  zero imputed minutes).
* At least 15 usable values are required, with med_b > 0 and σ_b > 0; otherwise the bar has no baseline and is
  invalid.

| Quantity | Definition | Window (**within the session only**) |
|---|---|---|
| ρ_b | ln(H_b/L_b) ÷ med_b | Bar b |
| r_b | ln(C_b/O_b) | Bar b |
| S_b | Median of ρ over bars b−3 … b (w = 4) | Defined for b ≥ 3, all 4 bars valid |
| D_b | Σ_{j=b−5..b} r_j ÷ √(Σ σ²_j) | b ≥ 5, all 6 bars valid |
| F_b | (r_{b−1} + r_b) ÷ √(σ²_{b−1} + σ²_b) | b ≥ 1, both bars valid |

**Raw values** (thresholds unchanged from SUI-1):
* `vol_change`: contracting (S ≤ 0.70), expanding (S ≥ 1.50), neutral, insufficient_data (S undefined, or the §2
  imputation rule).
* `directionality`: directional_up (D ≥ 2.0), directional_down (D ≤ −2.0), balanced (\|D\| ≤ 0.5), intermediate,
  insufficient_data.

**Confirmation** **[v1.1-B2]** (the frozen SUI-1 rule, session-local, extended to invalid bars by skip-and-carry):

*Definitions.*
* An evaluation b is **valid** if bar b is valid, otherwise **invalid**. Every b = 0..12 is an evaluation on the
  session clock, valid or not.
* At a valid evaluation, raw_b is defined by the formulas above and may be `insufficient_data`. At an invalid
  evaluation raw_b is **undefined (∅)**. ∅ is not a value: it is not `insufficient_data` and never equals any raw
  value.
* prev(b) = the largest j < b **in the same session** with evaluation j valid; undefined if there is none.

*Rule.*
* confirmed_0 = insufficient_data at the first bar of **every** session (valid or invalid bar 0);
* for b ≥ 1 and evaluation b **invalid**: confirmed_b = confirmed_{b−1} (**carried**; the invalid observation is
  skipped);
* for b ≥ 1 and evaluation b **valid**: confirmed_b = raw_b if prev(b) is defined and raw_b = raw_{prev(b)},
  else confirmed_{b−1}.

*Properties (exact consequences of the definitions).*
* **P-B2-1.** In a session with no invalid bar, prev(b) = b − 1 for every b ≥ 1 and the rule is identical to v1.0.
* **P-B2-2.** Every S, D and F window is defined only if all its bars are valid, so for an invalid bar k the raw
  values at the valid evaluations among k+1 … k+3 (`vol_change`) and k+1 … k+5 (`directionality`) that exist in the
  session are `insufficient_data`, and F is undefined at k+1. In particular raw at the first valid evaluation after a gap is `insufficient_data`.
* **P-B2-3.** Let a gap of g ≥ 1 consecutive invalid bars end at k, with the next two evaluations k+1, k+2 valid and
  the last pre-gap raw value not `insufficient_data`. Then the pre-gap confirmed value is carried through
  k−g+1 … k+1, and confirmed becomes `insufficient_data` at k+2. (Under the rejected B2-a reading it would have become
  `insufficient_data` at k−g+2 for g ≥ 2, and at k+1 for g = 1.) Missing data therefore still surfaces as `insufficient_data`, but later.
* **P-B2-4.** Confirmed values at invalid evaluations are confirmed values for **every** purpose: transition-source
  look-backs, cv_{b−1} / cd_{b−1} trigger conditions, decisions (§4.3), post-terminal events, M7 and M10.

**Decision 5: no overnight bridging.**
* S, D, F, confirmation persistence and the transition source look-back never use bars of another session.
* Valid observed bars of short (early-close) sessions contribute within their own session. Their missing bars are
  invalid.
* Short sessions are excluded from baselines and from the metric evaluation set (post-hoc).
* The SUI-1 "chain" concept is not used for state. It is kept only for the retrospective estimator (§6) and M8 (§7).

**Smoothing reference.** w = 4. Variants w = 3 and w = 5 exist **only** in the synthetic suite (§8).

## 4. Transition types and lifecycle (exact)

**Notation:**
* b = bar index in the session (0..12);
* cv / cd = confirmed `vol_change` / `directionality`;
* rv / rd = raw values;
* s = sign.

### 4.1 Families and precedence

| Family | Types | Open-candidate rule |
|---|---|---|
| VOL-UP | C→E, N→E | At most one open candidate per family |
| VOL-DOWN | E→N | At most one |
| DIR-ON | B→D | At most one |
| DIR-OFF | D→B | At most one |

* A candidate is open on the closed interval [t₁, terminal evaluation].
* A new candidate in the same family may open only at an evaluation strictly after the previous terminal.
* Families are independent.

### 4.2 Triggers (t₁ = the evaluation at which the trigger holds)

**[v1.1-B2]** At an invalid evaluation no trigger of any family holds (ρ_b, rv_b, rd_b and F_b are undefined), so no
SIGNAL record is emitted and no candidate opens there. Where a trigger condition below reads a confirmed value
(cv_j, cd_j, cv_{b−1}, cd_{b−1}) at an invalid evaluation, it reads the carried confirmed value (P-B2-4).

| Type | Trigger at b (all inputs at ≤ b) |
|---|---|
| **C→E** | Bar b valid; ρ_b ≥ 1.50; b ≥ 1; **C→E source**: some j ∈ [max(0, b−13), b−1] has cv_j = contracting, and no position after the last such j up to b−1 has cv = expanding |
| **N→E** | Bar b valid; ρ_b ≥ 1.50; b ≥ 1; C→E source does **not** hold; cv_{b−1} = neutral |
| (no candidate) **[v1.1-ED]** | Bar b valid; ρ_b ≥ 1.50 and cv_{b−1} = expanding: disposition **IN_TARGET_STATE**. Otherwise (b = 0, or cv_{b−1} = insufficient with no C→E source): **NO_SOURCE**. ⟦OD-9: editorial correction of audit L5 — v1.0 wording "cv_{b−1} ∈ {contracting without source, insufficient}" lists an impossible case, because cv_{b−1} = contracting is always a C→E source (j = b−1); the rule is unchanged⟧ |
| **E→N** | b ≥ 1; cv_{b−1} = expanding; rv_b ∈ {neutral, contracting} |
| **B→D** | F_b defined; \|F_b\| ≥ 2.0; **B→D source**: some j ∈ [max(0, b−13), b−1] has cd_j = balanced, and no position after the last such j up to b−1 has cd ∈ {directional_up, directional_down}. Sign s = sign(F_b). If the source fails: NO_SOURCE |
| **D→B** (Decision 1) | b ≥ 1; cd_{b−1} = directional with sign s (+1 up, −1 down); F_b defined; bars b−1, b with zero imputed minutes; **absence of continuation: s·F_b ≤ 0**. Continuation ⇔ s·F_b > 0 |

**D→B trigger classes** (recorded on the signal and the CANDIDATE; never merged):
* **NO_CONTINUATION** if −2.0 < s·F_b ≤ 0;
* **OPPOSITE_MOVE** if s·F_b ≤ −2.0. This is a qualifying opposite-direction move: potential reversal behaviour,
  reported separately.

**Signal dispositions** (one SIGNAL record per trigger evaluation per family):
* OPENED_<type>;
* SUPPRESSED_CANDIDATE_OPEN (a same-family candidate is open at b, including one that reached its terminal at b);
* NO_SOURCE;
* IN_TARGET_STATE (VOL-UP only).

### 4.3 Decision rules (window C = 3 for all five types; Decision 2: E→N uses 3; owner decision S-1: DIR types use 3)

**Processing order at each evaluation b** (the steps run in this order at **every** b = 0..12, valid or invalid;
**[v1.1-B2]** at an invalid evaluation step 3 produces nothing):
1. State.
2. Decisions for open candidates (t₁ < b):
   * **CONFIRMED** at the first b ∈ [t₁+1, t₁+C] with the target hit;
   * otherwise, at b = t₁ + C, the outcome from the confirmed value.
   * **[v1.1-B2]** Both rules read confirmed_b, which is defined at valid **and** invalid evaluations (§3). The
     window is **fixed in clock evaluations**: t₁ + C is never extended or shortened because of invalid bars. If
     bar t₁ + C is invalid, the outcome is given by the ⟦OD-2⟧ terminal rule below — **at this step**.
3. Triggers and signals; new candidates (CANDIDATE version emitted; LATE flag set).
4. Post-terminal events.
5. At b = 12: every **still-open** candidate (including one opened at b = 12) becomes **CENSORED_SESSION_END**.
   **[v1.1-B2]** A candidate with t₁ + C = 12 is not still open at step 5: it received its terminal at step 2 of
   b = 12 (CONFIRMED, or the outcome table, or — if bar 12 is invalid — the ⟦OD-2⟧ rule). Step 5 therefore applies
   only to candidates with t₁ + C > 12 (LATE) that have not CONFIRMED, whatever the validity of bar 12.

| Type | Target hit (confirmed value) | Outcome at t₁ + C if not hit |
|---|---|---|
| C→E | cv = expanding | neutral → **NORMALISED**; contracting → **FAILED_REVERTED**; insufficient → **CENSORED_DATA** |
| N→E | cv = expanding | neutral → **FAILED_REVERTED**; contracting → **FAILED_CONTRACTED**; insufficient → CENSORED_DATA |
| E→N | cv ∈ {neutral, contracting} → **CONFIRMED_NEUTRAL** / **CONFIRMED_CONTRACTED** | expanding → **FAILED_REEXPANDED**; insufficient → CENSORED_DATA |
| B→D | cd = directional with sign s | balanced → **FAILED_REVERTED**; intermediate → **NORMALISED**; directional −s → **OPPOSITE**; insufficient → CENSORED_DATA |
| D→B | cd = balanced | intermediate → **NORMALISED**; directional s → **FAILED_RESUMED**; directional −s → **REVERSED**; insufficient → CENSORED_DATA |

**[v1.1-B2] Invalid evaluations inside the decision window (exact).**
* **Intermediate evaluation b ∈ [t₁+1, t₁+C−1] invalid.** confirmed_b = confirmed_{b−1}. A target hit at b is
  recognised as at any evaluation. **Proof that this is uniquely determined (r2, F5):**
  1. *A hit at an invalid b requires b = t₁ + 1.* If b ≥ t₁ + 2, then confirmed_b = confirmed_{b−1} with
     b − 1 ∈ [t₁+1, t₁+C−1]; had that value been the target, the candidate would already have CONFIRMED at b − 1.
  2. *So a hit at invalid t₁ + 1 means confirmed_{t₁} = target.* Next, confirmed_{t₁} cannot equal the target by
     carry-over from t₁ − 1, because each trigger excludes confirmed_{t₁−1} = target:
     * **N→E:** trigger requires cv_{t₁−1} = neutral ≠ expanding;
     * **C→E:** the source condition requires no cv = expanding after the last contracting up to t₁ − 1, so
       cv_{t₁−1} ≠ expanding;
     * **E→N:** cv_{t₁} = expanding necessarily (E→N lifecycle below), which is never the target {neutral,
       contracting}; hence a hit at invalid t₁ + 1 is impossible for E→N;
     * **B→D:** the source condition requires no cd ∈ {directional_up, directional_down} after the last balanced up
       to t₁ − 1, so cd_{t₁−1} is not directional, hence not the target;
     * **D→B:** trigger requires cd_{t₁−1} directional ≠ balanced (the target).
     The bar at t₁ is valid (every trigger needs a valid bar t₁: ρ_{t₁}, rv_{t₁} or F_{t₁} defined). Therefore
     confirmed_{t₁} = target only through the persistence branch: raw_{t₁} = raw_{prev(t₁)} = target.
  3. *Under v1.0 semantics (bar t₁ + 1 valid) the hit would also occur at t₁ + 1.* With confirmed_{t₁} =
     raw_{t₁} = target, at a valid t₁ + 1 either raw_{t₁+1} = raw_{t₁} (confirmed becomes raw_{t₁+1} = target) or
     not (confirmed carries = target). Either way confirmed_{t₁+1} = target.
  Hence the B2-c carry produces exactly the v1.0 outcome (CONFIRMED at t₁ + 1). This is a consequence of the
  definitions and **not** an owner choice. (Case L1, Expected Results §4.2.)
* **Final evaluation t₁ + C invalid.** confirmed_{t₁+C} = confirmed_{t₁+C−1} (carried) and is never the target
  (otherwise the candidate would already have CONFIRMED). The outcome is: ⟦OD-2 — alternatives, none selected⟧
  * **T-A (literal B2-c):** the outcome is read from the carried confirmed value by the table below, exactly as at
    a valid evaluation (`insufficient_data` → CENSORED_DATA).
  * **T-B (terminal-only censor):** the candidate ends **CENSORED_DATA** at t₁ + C whatever the carried value.
  * **T-C (window censor):** if any evaluation in [t₁+1, t₁+C] is invalid and the candidate has not CONFIRMED by
    t₁ + C, it ends **CENSORED_DATA** at t₁ + C.
* **Expiry (r2, F6).** The terminal is emitted at t₁ + C at step 2 (or earlier if CONFIRMED); LATE = (t₁ + C > 12)
  is unchanged. Exactly one of the following applies to each candidate:
  * t₁ + C ≤ 12, bar t₁ + C valid: outcome table at step 2 of b = t₁ + C;
  * t₁ + C ≤ 12, bar t₁ + C invalid (including t₁ + C = 12 with bar 12 invalid): ⟦OD-2⟧ rule at step 2 of
    b = t₁ + C — **before** step 5;
  * t₁ + C > 12 (LATE) and not CONFIRMED by b = 12: CENSORED_SESSION_END at step 5 of b = 12, **whether or not bar
    12 is valid**.
* **Consequence disclosed (B2-c; r2, F3/F4).** Under T-A, an invalid bar at t₁ + C − 1 or t₁ + C makes the outcome
  rest on a confirmed value last updated before the gap (by P-B2-2/P-B2-3 the post-gap raw is `insufficient_data`
  and does not match the pre-gap raw). v1.0 does **not** determine these cases unambiguously (audit L2); the
  comparison is with the **rejected B2-a reading**, under which case L2 would end CENSORED_DATA but case L3 would end
  FAILED_REVERTED. Across the ⟦OD-2⟧ alternatives, **exactly two** of the original gap cases differ: L2 (T-A, T-B:
  FAILED_REVERTED; T-C: CENSORED_DATA) and L3 (T-A: FAILED_REVERTED; T-B, T-C: CENSORED_DATA). B2-c therefore does
  **not** necessarily produce fewer CENSORED_DATA outcomes than B2-a: under T-B, L3 is CENSORED_DATA where B2-a is
  not. The additional processing-order case L6 (t₁ + C = 12, bar 12 invalid) is a further instance of the L3
  pattern and follows L3 under each alternative. The case table is in `SUI2_V1_1_PROPOSED_EXPECTED_RESULTS.md` §4.

**E→N lifecycle** (Decision 2, exact): signal at t₁ with cv_{t₁−1} = expanding and rv_{t₁} ∈ {neutral, contracting}.
* cv_{t₁} = expanding necessarily: raw changed, so the confirmed value carries over.
* Confirmation needs two consecutive non-expanding raw values with the same label, at t₁+1 … t₁+3.
* The decision is made at t₁ + 3.

**LATE flag.** At t₁, LATE = (t₁ + C > 12). A LATE candidate may still confirm before the close. If unresolved, it
ends CENSORED_SESSION_END.

**Post-terminal events** (separate records; first occurrence each; same session; never alter the terminal):

| Event | When it fires |
|---|---|
| **REVERTED_AFTER_CONFIRMATION** | After a CONFIRMED terminal, the confirmed value returns to the source value. C→E: contracting; N→E: neutral; E→N: expanding; B→D: balanced; D→B: directional with sign s |
| **NORMALISED_AFTER_CONFIRMATION** | C→E / N→E: cv becomes neutral. B→D: cd becomes intermediate. **[v1.1-B3]** Only when that value is **not** the candidate's source value (so never for N→E) |

**[v1.1-B3] Classification precedence (exact).** Evaluated at each evaluation b > t₂ (t₂ = the CONFIRMED
evaluation) of the same session, for each CONFIRMED candidate:
1. Let v = the confirmed value of the candidate's dimension at b.
2. If v equals the candidate's **source value** and REVERTED_AFTER_CONFIRMATION has not yet been recorded for the
   candidate: record **REVERTED_AFTER_CONFIRMATION only**. Do not evaluate step 3 at this b.
3. Else, if the type has a normalisation value (C→E, N→E: neutral; B→D: intermediate), v equals it, v is **not** the
   source value, and NORMALISED_AFTER_CONFIRMATION has not yet been recorded: record
   **NORMALISED_AFTER_CONFIRMATION**.
4. Otherwise record nothing at b.

Consequences:
* One evaluation produces **at most one** post-terminal record per candidate, so the two event categories are
  mutually exclusive per record. For N→E the normalisation value equals the source value, so N→E can produce only
  REVERTED_AFTER_CONFIRMATION (this resolves audit L1). For C→E and B→D the two values differ, so a candidate can
  still record both events at **different** evaluations (two distinct state changes; for example C→E: E → N, then
  N → C).
* The precedence mirrors the frozen terminal table, where a return to the source takes precedence
  (N→E: neutral → FAILED_REVERTED, not NORMALISED).
* **[v1.1-B2]** A confirmed value at an invalid evaluation equals the previous one, so no post-terminal event is
  ever first recorded at an invalid evaluation, and `insufficient_data` fires no event.
* Unchanged omissions (audit L4, a note in v1.0): no post-terminal event for D→B → intermediate, or for B→D / D→B →
  opposite direction.

**Distinct record categories** (owner list; never combined). The rows are the v1.0 owner list unchanged; the
"Kind" column is **[v1.1-B3]** added in r2 (F1) and is part of ⟦OD-5⟧:

| Category | Records | Kind **[v1.1-B3] ⟦OD-5⟧** |
|---|---|---|
| Initial signal | SIGNAL records | Non-outcome record |
| Confirmed transition | CONFIRMED / CONFIRMED_* terminals | Outcome class |
| Failed confirmation | FAILED_* and OPPOSITE terminals | Outcome class |
| Normalisation | NORMALISED terminals, **⟦OD-5⟧** CONFIRMED E→N, and NORMALISED_AFTER_CONFIRMATION events | Outcome class |
| Reversion after confirmation | REVERTED_AFTER_CONFIRMATION events | Outcome class |
| Late candidate | The LATE flag on the CANDIDATE | **Attribute** (cross-classifying) |
| Session-end censoring | CENSORED_SESSION_END | Outcome class |
| Data-quality censoring | CENSORED_DATA | Outcome class |
| Reversal behaviour | The D→B OPPOSITE_MOVE trigger class and the REVERSED terminal | **Mixed:** REVERSED terminal = outcome class; OPPOSITE_MOVE = **attribute** |

**[v1.1-B3] Outcome-classification exclusivity (r2, F1; proposed, ⟦OD-5⟧ — blocking).** The r1 statement "each
record belongs to exactly one category above" was false and is withdrawn: the list mixes record categories with
attributes. Proposed exact statement:
* **Outcome records** are (i) terminal records (exactly one per candidate) and (ii) post-terminal event records.
* Each outcome record belongs to **exactly one outcome class**:
  * **Confirmed:** CONFIRMED; CONFIRMED_NEUTRAL, CONFIRMED_CONTRACTED (E→N — see ⟦OD-5(b)⟧);
  * **Failed:** FAILED_REVERTED, FAILED_CONTRACTED, FAILED_REEXPANDED, FAILED_RESUMED, OPPOSITE;
  * **Normalisation:** NORMALISED terminals; NORMALISED_AFTER_CONFIRMATION events;
  * **Reversion:** REVERTED_AFTER_CONFIRMATION events;
  * **Reversal:** REVERSED terminal (D→B) — retained as in the v1.0 "Reversal behaviour" row (⟦OD-5(c)⟧);
  * **Session-end:** CENSORED_SESSION_END;
  * **Data-quality:** CENSORED_DATA.
* **Non-outcome records:** SIGNAL records (category "Initial signal") and CANDIDATE records (versioning only; no
  outcome class).
* **Attributes (cross-classifying, never outcome classes):** LATE (set on the CANDIDATE, carried to its terminal);
  OPPOSITE_MOVE / NO_CONTINUATION (D→B trigger class on the SIGNAL and the CANDIDATE). An attribute may co-occur with
  any outcome class (for example a LATE candidate that CONFIRMED; an OPPOSITE_MOVE candidate that ends NORMALISED).
  The "Late candidate" and "Reversal behaviour" reports are attribute-based cross-tabulations, not exclusive classes.
* Post-terminal events satisfy exclusivity through the precedence rule above.
* **Remaining violation, unresolved ⟦OD-5(b)⟧:** CONFIRMED_NEUTRAL / CONFIRMED_CONTRACTED (E→N) are listed under
  both "Confirmed transition" and "Normalisation" in v1.0 (audit L3). Until OD-5(b) is decided, the exclusivity
  statement does **not** hold for E→N terminals. Alternatives, none selected:
* **L3-i:** list them under "Confirmed transition" only (M3 for E→N is then 0 by definition, since E→N has no
  NORMALISED terminal; report it as structurally not applicable);
* **L3-ii:** list them under "Normalisation" only (M2 for E→N is then defined over Normalisation records; the M2
  definition must name them explicitly);
* **L3-iii:** keep the v1.0 table and record the dual listing as a declared exception to mutual exclusivity.

**Versioning.** CANDIDATE then exactly one terminal per candidate. All records are immutable, with independent
event / available / recorded times (ADR G7).

## 5. Metrics (per cell: type × segment; resolvable = not LATE)

| ID | Metric |
|---|---|
| M1 | Counts of every terminal outcome, for all candidates and for resolvable candidates |
| M2 | Confirmation rate = CONFIRMED (all CONFIRMED_* variants) ÷ resolvable candidates whose terminal ≠ CENSORED_DATA |
| M3 | Normalisation rate = NORMALISED ÷ the same denominator |
| M4 | Each failure / reversal outcome ÷ the same denominator |
| M5 | Latency t₂ − t₁ (CONFIRMED) |
| M6 | Post-terminal event shares (÷ CONFIRMED). **[v1.1-B3]** Counted per event type under the §4.3 precedence rule; an N→E return to neutral counts once, as REVERTED_AFTER_CONFIRMATION |
| M7 | Flap rate per dimension: confirmed / raw changes per session. **[v1.1-B2] ⟦OD-4⟧** Proposed: confirmed changes counted between b−1 and b over all evaluations (none occurs at an invalid evaluation); raw changes counted between prev(b) and b over valid evaluations only |
| M8 | Agreement diagnostic (§7) |
| M9 | Signal dispositions, including IN_TARGET_STATE and the D→B trigger classes |
| M10 | Confirmed-state transition matrices (b−1 → b), per dimension. **[v1.1-B2] ⟦OD-4⟧** Proposed: all evaluations included; a step into an invalid evaluation is a self-transition, reported with a separate count of such steps |
| M11 | Onset-accuracy classes (§6) |

**Uncertainty:** 95% session-block bootstrap, B = 10,000, seed 20261122 child 11.

## 6. Retrospective onset estimator and accuracy (Decision 4)

**Window.** 13 chain positions [t₁ − 8, t₁ + 4].
* Retrospective use only. It may span adjacent sessions of the same chain: same contract, ≤ 4 calendar days apart.
* Each value is a **within-bar** quantity, so no overnight return enters.
* All 13 bars must exist and be valid; otherwise **NA_INCOMPLETE**. **[v1.1-B1]** Bars made invalid by condition 1a
  count as invalid here; the rule itself is unchanged. **[v1.1-B2]** Carried confirmed values are not used by the
  estimator (it reads bar quantities only).

**Series x**, oriented so the change is an increase:

| Types | x |
|---|---|
| C→E, N→E | ln ρ |
| E→N | −ln ρ |
| B→D | s·r/σ_slot |
| D→B | −s·r/σ_slot |

A bar with ρ = 0 (ln undefined) makes the window NA_INCOMPLETE.

**Estimator:**
* Single least-squares mean shift; split index m ∈ [3, 10] (each segment ≥ 3 points); m* = argmin SSE, ties to the
  smallest m.
* σ̂² = SSE(m*) ÷ 11.
* Onset interval I = {m : SSE(m) ≤ SSE(m*) + 3.84·σ̂²}; width = max I − min I.
* t₀ = position t₁ − 8 + m*; **d = t₁ − t₀ ∈ [−2, 5]**.

**Classes** (precedence in this order):

| Class | Condition |
|---|---|
| **AMBIGUOUS** | width > 3 |
| **EARLY** | d < 0 (signal before the estimated onset; **never accurate**) |
| **ACCURATE** | 0 ≤ d ≤ 2 |
| **LATE** | d > 2 |

**Numerator and denominator (exact):**
* **Population** = CONFIRMED candidates, all CONFIRMED_* variants, **including LATE-flagged ones that confirmed**,
  in the cell.
* **N_all** = population size = ACCURATE + LATE + EARLY + AMBIGUOUS + NA_INCOMPLETE.
* **N_est** = ACCURATE + LATE + EARLY + AMBIGUOUS. EARLY and AMBIGUOUS **are included**.
* **Accuracy share** = ACCURATE ÷ N_est.
* **Lateness share** = LATE ÷ N_est.

**Acceptance (G4, per sufficient cell; owner decision S-2: verdict-deciding for C→E, N→E and E→N only):**
* accuracy share ≥ **0.50** **and** lateness share ≤ **0.25**;
* **and** N_est ≥ 50;
* **and** NA_INCOMPLETE ÷ N_all ≤ 0.50.

If either of the last two conditions fails, G4 = **NOT_ASSESSABLE** for the cell. Rationale for those two: a minimum
sample for a share, and protection against selective non-estimation. Both are a-priori.

**Reporting.** All five classes, with shares over **N_all** as well as over N_est, plus the full signed distribution
of d. **A negative d is never counted as accurate.**

**Directional types (B→D, D→B).** The onset classes are computed and reported in full, but G4 is **DIAGNOSTIC-ONLY**
for them (owner decision S-2). The derived accuracy of the estimator itself is too low at directional
signal-to-noise: even a perfectly timed signal is only 41–47% ACCURATE, with about 41% AMBIGUOUS
(`estimator_dir` in both derivation runs: `out_derivations/` and `out_derivations_v2/`). The test could not certify detection quality there.

**Isolation.** t₀ rows live in the separate SideStore, with `available_time` = computation time, and are never an
input.

## 7. M8 v2 agreement (diagnostic only; Decision 5)

**History.** Calendar-contiguous valid bars with **zero imputed minutes** from included and short sessions of the
segment, up to and including b.
* It ignores session boundaries and chains: these are the "continuous historical session data".
* Its data-quality control is independent of the SUI-2 state.

**Governed computation.**
* Functions: governed `true_range`, `average_true_range(14)`, `rolling_range(20)`, `ema_close(50, burn_in 12)` and
  `regime._classify_raw`, unchanged.
* **The original warm-up is retained:** ≥ 600 history bars, else `uncertain` (INSUFFICIENT_HISTORY).

**SUI-2 label.** Session-local confirmed values projected per ADR-MBIL-001 v1.1 §2.

**Agreement.** Cross-tab; Cohen's κ on the pre-declared coarse mapping:

| Class | Governed labels |
|---|---|
| trend | bull_trend, bear_trend |
| expansion | bull_expansion, bear_expansion |
| compression | compression |
| balanced | balanced_range |
| other | transition, uncertain |

Labelled DIAGNOSTIC (UNVALIDATED adaptation).

**Secondary.** Session-scale comparison against `mr1.conditions`.

## 8. Synthetic suite

**[v1.1]** See Part B of this document (gate rules) and `SUI2_V1_1_PROPOSED_EXPECTED_RESULTS.md` (derived
expected values). v1.0 text, retained for the unchanged selection rule: see `SUI2_SYNTHETIC_SPEC.md` (frozen, with
derived expected values from **[v1.1-ED]** `out_derivations_v2/sui2_derivations.json`). (Editorial correction, r2
F11: v1.0 §8 cites `out_derivations/`, the superseded derivation run 1; `SUI2_SYNTHETIC_SPEC.md` v1.0 line 7 and
`FREEZE_RECORD_SUI2_SPEC.json` name `out_derivations_v2/` as governing. Owner confirmation required, ⟦OD-9(b)⟧.) It
includes the frozen **window-variant selection rule**. A variant w ∈ {3, 5} replaces w = 4 only if, **by derived
values**, all of the following hold relative to w = 4:
* null VOL-UP false-confirm rate ≤;
* median C→E latency ≤;
* spike-confirm rate ≤;

**and** the owner approves. Otherwise w = 4 stays.

## 9. Acceptance and verdicts (exploratory runs carry the prefix EXPLORATORY)

| ID | Criterion |
|---|---|
| G1 | All synthetic gates pass |
| G2 | Truncation 0 mismatches; rebuild hash identical; leakage tests pass |
| G3 | ≥ 100 CONFIRMED (resolvable) per cell; otherwise INSUFFICIENT_EVIDENCE for the cell |
| G4 | §6 (C→E, N→E, E→N; diagnostic-only for B→D, D→B) |
| G5 | Diagnostics (M7, M8, M10) reported; never verdict-deciding |

**Verdicts** (first match):

| Verdict | Condition |
|---|---|
| NOT_FEASIBLE | G1 or G2 fails |
| INSUFFICIENT_EVIDENCE | G3 fails in any cell |
| PARTIAL | G4 fails or is NOT_ASSESSABLE in any sufficient volatility-type cell |
| FEASIBLE | Otherwise |

## 10. Differences from the design package (all made before any SUI-2 code)

| Item | Design / draft | v1.0 | Reason |
|---|---|---|---|
| Overnight bridging | Chains kept across short sessions for state windows | **Session-local state, confirmation and source look-back** | Decision 5 |
| Short sessions | Chain bridge | Their valid bars contribute within their own session only | Decision 5 |
| Imputation | > 15 imputed minutes invalid | Plus: imputation-touched windows can evidence only expansion / direction, never reduced volatility or movement; baselines use zero-imputed bars | Decision 3 ("never create artificial compression or reduced-volatility observations") |
| D→B | s·F ≤ 0 | Plus the trigger classes NO_CONTINUATION / OPPOSITE_MOVE | Decision 1 |
| Onset window | ±6, previous sessions only | **[t₁−8, t₁+4]**, both directions within the chain | ±6 with ≥ 3 points per segment can only express d ∈ [−4, 3], leaving lateness almost unmeasurable. The asymmetric window gives d ∈ [−2, 5] (LATE observable up to 5). EARLY stays representable and never accurate |
| G4 | 0.50 / 0.25 | Exact numerator and denominator; N_est ≥ 50; NA ≤ 50%, else NOT_ASSESSABLE | Decision 4 |
| M8 | Contiguous history | The same, with zero-imputed bars and the original warm-up retained | Decision 5 |
| **DIR window** | C = 6 | **C = 3** | **Owner decision S-1** (2026-11-19, after derivation run 1). Under session-local state, D exists from bar 5 and confirmed directionality from bar 6, so B→D / D→B can trigger only at b ≥ 7. With C = 6, every directional candidate would be LATE by construction (derivation run 1: B→D conditional set empty; D→B 73–92% CENSORED_SESSION_END). D, F and every threshold are unchanged |
| **G4 for DIR** | Verdict-deciding | **Diagnostic-only for B→D, D→B** | **Owner decision S-2**, from the derived estimator accuracy (above) |

**[v1.1] Differences v1.0 → v1.1 (proposed; all before any SUI-2 engine code and before any real-data load):**

| Item | v1.0 | v1.1 (proposed) | Reason (G-2 defect) |
|---|---|---|---|
| **B1** Leading in-bar imputation | Valid if ≤ 15 imputed minutes; flat fill from the previous bar's close enters O / H / L | **Invalid** if the bar's first minute is imputed (condition 1a); premise sentence replaced by an exact proposition plus a disclosed mechanism limitation | Audit E3: the premise "can only shrink range and return" is false (`edge_imputation_check.py`). Owner decision B1-c |
| **B2** Invalid bar in confirmation | "contributes nothing … no confirmation step" (§2) conflicts with "confirmed_b … for every b ≥ 1" (§3) | Skip-and-carry: raw undefined, confirmed carried, persistence compares with prev(b); fixed clock window; terminal rule ⟦OD-2⟧ | Audit L2 (blocking) and Area 1. Owner decision B2-c |
| **B3** N→E return to neutral | Fires REVERTED and NORMALISED (two disjoint categories) | Precedence: return to source → REVERTED only | Audit L1. Owner decision B3-a |
| **B4** SYN2-9 null thresholds | Binomial-form SE with clamp; n_gate undefined (sessions vs replicates) | Replicate-level empirical SE, n = replicates, no clamp; variant ⟦OD-6⟧; C→E treatment ⟦OD-8⟧; SYN2-10 scope ⟦OD-7⟧ | Audit N1, N2. Owner-approved **candidate direction** B4-c; its mathematical details are **not** thereby approved |
| **B3 / F1** Category kinds | Owner list mixes record categories and attributes; E→N dual listing | Outcome-class exclusivity over outcome records; LATE / OPPOSITE_MOVE as attributes ⟦OD-5⟧ | Audit L3; independent-audit F1 |
| **Editorial** **[v1.1-ED]** | NO_SOURCE wording lists an impossible case; §8 cites superseded `out_derivations/` | Corrected wording; `out_derivations_v2/` | Audit L5; independent-audit F11. ⟦OD-9⟧ |

## 11. Prohibitions

* No implementation before separate authorisation.
* No historical NQ evaluation without separate approval, and then only labelled EXPLORATORY.
* No threshold, window or class change based on historical outcomes.
* No SUI-1 rerun or reclassification.
* No 2022+ or protected data.
* No purchases or downloads.
* No MTI-01, GMI-3, prediction ledger, forecasting or trading.
* **[v1.1]** No v1.1 freeze, implementation, derivation run or gate run without separate owner authorisation under
  SUI2-G (G-3 … G-5).

---

# Part B — Synthetic-gate rules v1.1 (proposed; replaces `SUI2_SYNTHETIC_SPEC.md` v1.0 §1 and amends §2–§3)

> **STATUS: DRAFT — NOT APPROVED — NOT FROZEN.** The numerical expected values are in
> `SUI2_V1_1_PROPOSED_EXPECTED_RESULTS.md`.
> `SUI2_SYNTHETIC_SPEC.md` v1.0 is unchanged and remains the frozen governing text.

| Field | Value |
|---|---|
| Governs | The future single SUI-2 synthetic gate run (**not authorised**) |
| Definitions | Part A of this document (proposed v1.1) |
| Derived expectations | `out_derivations_v2/sui2_derivations.json` (v1.0, seed 20261121; in the v1.0 freeze record) for every stochastic gate, plus `out_null_replicates_v1/` (SUI2-NULL-REPLICATE-RERUN-1, same seed, acceptance 12/12) for the replicate-level SYN2-9 / SYN2-10 (w = 4) statistics. **[v1.1]** RERUN-1 outputs are **post-freeze evidence**: they are **not** in `FREEZE_RECORD_SUI2_SPEC.json` (their hashes are in `out_null_replicates_v1/HASH_RECORD.json`) and would have to be listed in any future v1.1 freeze record. Whether a v1.1 derivation must be regenerated is ⟦OD-3⟧ |
| Gate seed | 20261122 (unchanged). Gate replicates n_gate = 1,000 per scenario; null **200 replicates × 40 sessions** (unchanged). ⟦OD-10⟧ |
| Generator | Frozen SUI-1 generator, unchanged |

## B.1 Threshold rules

| Gate kind | Rule |
|---|---|
| "≥" gates (unchanged) | Pass iff observed ≥ p − 3·√(p̃(1 − p̃)·(1/n_gate + 1/n_deriv)) |
| "≤" gates (unchanged), **except SYN2-9** | Pass iff observed ≤ p + 3·√(p̃(1 − p̃)·(1/n_gate + 1/n_deriv)) |
| **SYN2-9 null per-session rates [v1.1-B4]** | §B.2 (replicate-level empirical SE). The binomial form and the clamp p̃ are **not** used |
| SYN2-10 null VOL-UP false-confirm rows | ⟦OD-7⟧. Leading proposed direction **7a** (not decided): v1.0 binomial rule retained for w = 3, 4, 5 in this revision. Alternative 7b (§B.2 applied) is computable for w = 4 only; replicate-level variance evidence for w = 3 and w = 5 does **not** exist in stored material |
| Deterministic gates | Must hold in 100% of cases |

Notation for the unchanged rows (v1.0 text): p is the derived value; n_gate is the realised gate denominator;
n_deriv is the derivation denominator; p̃ = min(max(p, 0.005), 0.995). **[v1.1-B4] Clarification (audit N1):** for
SYN2-1 … SYN2-8 and SYN2-13 each scenario replicate is one independent scenario session, so the denominator is the
number of scenario replicates in the statistic's denominator (for a conditional statistic, the realised size of the
conditioning set). This clarifies but does not change those rows.

## B.2 [v1.1-B4] Replicate-level rule for SYN2-9 (exact)

**Unit of independence.** A **replicate** is one independent draw of the null scenario: 20 null baseline sessions
followed by 40 null scenario sessions (v = 1, μ = 0), with rolling 20-session baselines. Sessions **within** a
replicate are **not** treated as independent: each session's baseline uses the preceding 20 sessions of the same
replicate, so session outcomes share inputs. Replicates are independent (independent random draws; a different
master seed for gate and derivation).

**Estimand.** For transition type T ∈ {C→E, N→E, E→N, B→D, D→B}:
μ_T = E[ (1/40) · Σ_{s=1..40} N_{s,T} ], where N_{s,T} = the number of CONFIRMED (all CONFIRMED_* variants) terminals
of type T in scenario session s. μ_T is an expected count **per session** (a session can hold more than one; the
stored derivation has 3 sessions with 2), averaged over the 40 session positions of the replicate design. It is
specific to this design (20-session warm-up, 40 sessions, rolling baselines).

**Replicate statistic.** R_{i,T} = (1/40) · Σ_{s=1..40} N_{i,s,T} for replicate i.

**Estimates.**
* Derivation (n_d = 1,000 replicates): p_T = mean_i R_{i,T}; s_{d,T} = sample s.d. of R_{i,T} (ddof 1).
* Gate (n_g = 200 replicates): o_T = mean_i R_{i,T} (the observed gate rate); s_{g,T} = sample s.d. (ddof 1).

**Standard error.** ⟦OD-6 — alternatives, none selected; leading recommendation V1⟧
* **V1 (pre-specified):** SE_T = s_{d,T} · √(1/n_d + 1/n_g). The threshold is a fixed number known **before** the
  run and does not depend on the gate sample. **Assumptions (disclosed; not validated):**
  (a) the derivation and gate replicate distributions are identical under H0;
  (b) the derivation replicate s.d. s_{d,T} is used for **both** samples;
  (c) the derivation and gate sample means are independent (independent seeds);
  (d) the sampling uncertainty of s_{d,T} itself is **not** incorporated into the threshold;
  (e) o_T − p_T is approximately normal (fails for C→E; §B.2 item 2).
* **V2 (two-sample, Welch-form):** SE_T = √(s_{d,T}²/n_d + s_{g,T}²/n_g). Only the **formula** can be frozen before
  the run. Because s_{g,T} is computed from the gate's own replicates, the acceptance threshold τ_T is a function of
  the gate sample: the same gate count k_T can pass or fail depending on how the k_T events are distributed across
  the 200 gate replicates. **V2 has no fixed preregistered count limit.** (C→E example: with events in distinct
  replicates the pass condition holds up to k = 13; 14 events spread over 13 replicates, one holding two, also pass.)

**Threshold and decision.** τ_T = p_T + 3·SE_T. **SYN2-9 passes for T iff o_T ≤ τ_T** (one-sided; each of the five
types separately, as in v1.0). No clamp. Because o_T = k_T / 8,000 for an integer count k_T, the rule is equivalent
to k_T ≤ ⌊8,000·τ_T⌋. Under V1 that integer is fixed in advance (C→E 7, N→E 246, E→N 263, B→D 107, D→B 99;
`SUI2_V1_1_PROPOSED_EXPECTED_RESULTS.md` §5); under V2 it is not.

**Approximation and assumptions (stated, not validated).**
1. Replicates are i.i.d. within each run, and gate and derivation replicates are identically distributed under H0
   (same frozen model, same scenario, independent seeds).
2. The 3-SE bound assumes o_T − p_T is approximately normal. For N→E, E→N, B→D and D→B (expected gate counts
   72–215) this is a reasonable approximation. **For C→E it is not, and the C→E threshold is not a calibrated
   3-sigma gate:** expected gate count 2.4; 988 of 1,000 derivation replicates are zero; p and s_d rest on 12
   isolated events (no derivation replicate held more than one, so C→E clustering cannot be assessed from the
   stored evidence); under a Poisson model with the derived rate taken as true, the V1 false-failure probability is
   ≈ 0.00334, about 2.5 × the nominal 0.00135, and this figure is itself conditional on that model. Leading
   recommendation ⟦OD-8⟧ **8b**: C→E SYN2-9 reported, not gating, pending a defensible small-count procedure (not
   decided).
3. s_{d,T} is itself estimated; its sampling error is ignored by the rule.
4. Agreement, not validity: passing shows that the engine agrees with the derivation model of the same frozen text
   within combined sampling error (v1.0 §3.1 shared-authorship limitation applies unchanged).
5. **B4-c is an owner-approved candidate direction only.** Approval of the direction is not approval of these
   mathematical details (estimand, V1/V2, C→E handling, SYN2-10 scope), and nothing in this draft validates it.

## B.3 Gate list changes (definitions; values in the expected-results file)

| Gate | v1.1 change |
|---|---|
| SYN2-1 … SYN2-8, SYN2-10 (non-null rows), SYN2-11, SYN2-13, SYN2-15, SYN2-R | Definitions unchanged. These scenarios contain no invalid bars and no imputed minutes (SYN2-R uses constructed confirmation sequences without bars), so B1 and B2 do not apply; B3 does not enter any of their statistics |
| SYN2-16 **[v1.1]** (r2, F9) | Definition unchanged. Its scenario **does** contain invalid bars: every 13th of 80 sessions is an early close with 7 valid bars, so bars 7–12 of those sessions are missing (zero observed minutes) and invalid under v1.0 already (`derive_sui2.py` `m8_computability`, lines 409–415). B1-c does not alter them (missing bars have no observed first minute and were invalid before). B2-c does not apply because M8 computability counts calendar-contiguous valid zero-imputed history bars (§7) and reads no confirmed value. Expected value 405 of 750 unchanged |
| SYN2-9 | Threshold rule replaced by §B.2 **[v1.1-B4]** |
| SYN2-12 | Scenario and expectations extended for B1-c and B2-c **[v1.1-B1, B2]**; the 15-imputed-minute bar must have an **observed first minute** |
| SYN2-14 | Invariant "disjoint classes" made exact under the §4.3 precedence rule; new invariants for B2 and B3 **[v1.1-B2, B3]** |

## B.4 Assumptions and limitations (additions to v1.0 §3, which is retained unchanged)

7. **[v1.1-B1]** Whether real missing minutes are no-trade or outage cases is UNVERIFIED; the B1 proposition is exact
   for the observed minutes, but its relation to the true bar is not.
8. **[v1.1-B2]** Skip-and-carry can make an outcome rest on a confirmed value set before a data gap (Part A §4.3).
   No stochastic gate exercises invalid bars; B2 is tested by deterministic cases only (SYN2-16 contains invalid
   bars but does not read confirmed values).
9. **[v1.1-B4]** The SYN2-9 C→E gate has very low information under any rule (≈ 2.4 expected gate events); see
   §B.2 item 2 and ⟦OD-8⟧.
10. **[v1.1]** Nothing in this document states or implies that any SUI-2 implementation, derivation regeneration or
    gate run has occurred. None has. v1.1 is not ready for implementation or execution: G-3 is incomplete and G-4 /
    G-5 are outstanding.
