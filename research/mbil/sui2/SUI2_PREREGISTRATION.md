# SUI-2 Preregistration v1.0 (FINAL; frozen with the specification package)

| Field | Value |
|---|---|
| Study | **SUI-2**, a new study, independent of SUI-1 (A3 G-6) |
| Status | **FROZEN** at the specification freeze (`FREEZE_RECORD_SUI2_SPEC.json`). Implementation and synthetic execution are **not** authorised |
| Authority | Owner message "AURUM GMI-1.6 — SUI-2 SPECIFICATION FREEZE AUTHORIZATION" (Decisions 1–5) |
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
| **Missing bar** | A 30-min bar with **zero observed minutes** (all leading-missing, or all imputed, e.g. every bar after an early close). Always invalid |
| **Invalid bar** | A bar meeting any one of the conditions below. An invalid bar contributes **nothing**: no ρ, r, S, D, F, trigger, baseline value or confirmation step |
| **Valid bar** | Not invalid. It may contain 1–15 imputed minutes. It is flagged `LOW_QUALITY` if it has ≥ 5 imputed minutes |
| **Imputation-touched window** | A window (S, D or F) containing at least one valid bar with ≥ 1 imputed minute |

**Conditions that make a bar invalid:**
1. any leading-missing minute;
2. **more than 15 imputed minutes** (exactly 15 is not invalid by this rule alone);
3. any non-finite or non-positive O / H / L / C, or H < L;
4. a minute whose contract differs from the session's first observed contract;
5. no slot baseline (§3).

**Rule against artificial reduced volatility or movement.** Flat-filled minutes can only shrink a bar's range and its
return magnitude. Therefore:

| Quantity | In an imputation-touched window |
|---|---|
| raw `vol_change` | May be `expanding` if S ≥ 1.50. **Otherwise `insufficient_data`** (never `contracting` or `neutral`) |
| raw `directionality` | May be `directional_up` / `directional_down` if \|D\| ≥ 2.0. **Otherwise `insufficient_data`** (never `balanced` or `intermediate`) |
| D→B trigger (s·F ≤ 0) | Is **not** evaluated when bar k−1 or k has any imputed minute |
| E→N trigger | Requires raw_k ∈ {neutral, contracting}. It is therefore never produced by an imputation-touched window |

**Baselines** use only valid bars with **zero** imputed minutes.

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

**Confirmation** (the frozen SUI-1 rule, session-local):
* confirmed_0 = insufficient_data at the first bar of **every** session;
* for b ≥ 1: confirmed_b = raw_b if raw_b = raw_{b−1}, else confirmed_{b−1}.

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

| Type | Trigger at b (all inputs at ≤ b) |
|---|---|
| **C→E** | Bar b valid; ρ_b ≥ 1.50; b ≥ 1; **C→E source**: some j ∈ [max(0, b−13), b−1] has cv_j = contracting, and no position after the last such j up to b−1 has cv = expanding |
| **N→E** | Bar b valid; ρ_b ≥ 1.50; b ≥ 1; C→E source does **not** hold; cv_{b−1} = neutral |
| (no candidate) | Bar b valid; ρ_b ≥ 1.50 and cv_{b−1} = expanding: disposition **IN_TARGET_STATE**. Otherwise (b = 0, or cv_{b−1} ∈ {contracting without source, insufficient}): **NO_SOURCE** |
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

**Processing order at each evaluation b:**
1. State.
2. Decisions for open candidates (t₁ < b):
   * **CONFIRMED** at the first b ∈ [t₁+1, t₁+C] with the target hit;
   * otherwise, at b = t₁ + C, the outcome from the confirmed value.
3. Triggers and signals; new candidates (CANDIDATE version emitted; LATE flag set).
4. Post-terminal events.
5. At b = 12: every still-open candidate (including one opened at b = 12) becomes **CENSORED_SESSION_END**.

| Type | Target hit (confirmed value) | Outcome at t₁ + C if not hit |
|---|---|---|
| C→E | cv = expanding | neutral → **NORMALISED**; contracting → **FAILED_REVERTED**; insufficient → **CENSORED_DATA** |
| N→E | cv = expanding | neutral → **FAILED_REVERTED**; contracting → **FAILED_CONTRACTED**; insufficient → CENSORED_DATA |
| E→N | cv ∈ {neutral, contracting} → **CONFIRMED_NEUTRAL** / **CONFIRMED_CONTRACTED** | expanding → **FAILED_REEXPANDED**; insufficient → CENSORED_DATA |
| B→D | cd = directional with sign s | balanced → **FAILED_REVERTED**; intermediate → **NORMALISED**; directional −s → **OPPOSITE**; insufficient → CENSORED_DATA |
| D→B | cd = balanced | intermediate → **NORMALISED**; directional s → **FAILED_RESUMED**; directional −s → **REVERSED**; insufficient → CENSORED_DATA |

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
| **NORMALISED_AFTER_CONFIRMATION** | C→E / N→E: cv becomes neutral. B→D: cd becomes intermediate |

**Distinct record categories** (owner list; never combined):

| Category | Records |
|---|---|
| Initial signal | SIGNAL records |
| Confirmed transition | CONFIRMED / CONFIRMED_* terminals |
| Failed confirmation | FAILED_* and OPPOSITE terminals |
| Normalisation | NORMALISED terminals, CONFIRMED E→N, and NORMALISED_AFTER_CONFIRMATION events |
| Reversion after confirmation | REVERTED_AFTER_CONFIRMATION events |
| Late candidate | The LATE flag on the CANDIDATE |
| Session-end censoring | CENSORED_SESSION_END |
| Data-quality censoring | CENSORED_DATA |
| Reversal behaviour | The D→B OPPOSITE_MOVE trigger class and the REVERSED terminal |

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
| M6 | Post-terminal event shares (÷ CONFIRMED) |
| M7 | Flap rate per dimension: confirmed / raw changes per session |
| M8 | Agreement diagnostic (§7) |
| M9 | Signal dispositions, including IN_TARGET_STATE and the D→B trigger classes |
| M10 | Confirmed-state transition matrices (b−1 → b), per dimension |
| M11 | Onset-accuracy classes (§6) |

**Uncertainty:** 95% session-block bootstrap, B = 10,000, seed 20261122 child 11.

## 6. Retrospective onset estimator and accuracy (Decision 4)

**Window.** 13 chain positions [t₁ − 8, t₁ + 4].
* Retrospective use only. It may span adjacent sessions of the same chain: same contract, ≤ 4 calendar days apart.
* Each value is a **within-bar** quantity, so no overnight return enters.
* All 13 bars must exist and be valid; otherwise **NA_INCOMPLETE**.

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

See `SUI2_SYNTHETIC_SPEC.md` (frozen, with derived expected values from `out_derivations/sui2_derivations.json`). It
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

## 11. Prohibitions

* No implementation before separate authorisation.
* No historical NQ evaluation without separate approval, and then only labelled EXPLORATORY.
* No threshold, window or class change based on historical outcomes.
* No SUI-1 rerun or reclassification.
* No 2022+ or protected data.
* No purchases or downloads.
* No MTI-01, GMI-3, prediction ledger, forecasting or trading.
