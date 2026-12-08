# SUI-2 v1.1 — Unresolved Owner Decisions

> **STATUS: DRAFT — NOT APPROVED — NOT FROZEN.** Revision r2 (post-audit; addresses independent-audit findings
> F1–F11). This lists the decisions the accepted B1–B4 directions do not settle. Each item now carries a **leading
> recommendation, which is not a decision**: no alternative is selected, and the owner decides. Where the accepted
> direction literally implies one answer, that is stated as a fact about the text, and the owner is still asked to
> confirm it because it has policy consequences. Nothing here authorises implementation, a derivation, simulation,
> test or gate run, a v1.1 freeze, real-data loading, commit or publication. **Not ready for implementation.**

Each item says: what is open, the smallest set of alternatives, the consequences, the leading recommendation, and
what the draft does meanwhile (⟦OD-n⟧ marker in `SUI2_V1_1_PROPOSED_SPECIFICATION.md` /
`SUI2_V1_1_PROPOSED_EXPECTED_RESULTS.md`).

| OD | Topic | Kind | Leading recommendation (not a decision) |
|---|---|---|---|
| OD-1 | Return-based asymmetry (B1) | Confirmation | 1a, limitation disclosed |
| OD-2 | Terminal on invalid bar (B2) | **Blocking** | T-A, subject to explicit confirmation of the literal B2-c consequence |
| OD-3 | Regenerated derivation file | Confirmation | 3a, if stored evidence is accepted as sufficient |
| OD-4 | M7 / M10 at invalid evaluations | Confirmation | Explicit diagnostic semantics as drafted |
| OD-5 | Outcome-class exclusivity (F1, L3, REVERSED) | **Blocking** | An explicit exclusivity ruling (scope + E→N + REVERSED) |
| OD-6 | SYN2-9 gate-side SE (B4) | **Blocking** | V1, assumptions disclosed |
| OD-7 | SYN2-10 null rows scope (B4) | **Blocking** | 7a |
| OD-8 | C→E under B4-c | **Blocking** | 8b (report-only) |
| OD-9 | Editorial corrections (L5 wording; F11 path) | Confirmation | Correct both |
| OD-10 | Seeds, sizes, revision count | Confirmation | Retain |
| OD-11 | SYN2-12 / 14 case set and offsets | Confirmation, **required for G-3** | Explicit approval of the offsets and cases |

**Blocking for a v1.1 freeze:** OD-2, OD-5, OD-6, OD-7, OD-8 (they change frozen text or expected results); OD-11 is
also required before G-3 can be complete. **Confirmations:** OD-1, OD-3, OD-4, OD-9, OD-10.

---

## OD-1 (B1) — Return-based asymmetry after the premise correction

**Open.** B1-c makes the old premise unnecessary for **range**: in a valid v1.1 bar, imputation adds no unobserved
price (exact proposition, Part A §2). For **return**, the proposition shows r_b equals the observed-minute return,
but under outage semantics a **trailing** gap can make |r_b| larger or smaller than the true bar's. The v1.0
asymmetric rule (imputation-touched windows may give `directional_*` but never `balanced` / `intermediate`) therefore
no longer has an exact justification for directionality.

| Alternative | Effect |
|---|---|
| **1a** Keep the v1.0 rule for both dimensions, with the limitation disclosed (draft text) | No further definition change; directional evidence from trailing-imputed windows can be over-stated under outage semantics (frequency UNVERIFIED) |
| **1b** Additionally treat directionality as `insufficient_data` in windows containing a bar with **trailing** imputed minutes | Removes the residual case; more `insufficient_data` / CENSORED_DATA for DIR types; new SYN2-12 cases; goes beyond the accepted B1-c and needs an explicit owner decision |

**Leading recommendation (not a decision): 1a**, with the limitation disclosed. **Draft meanwhile:** 1a text, ⟦OD-1⟧.

## OD-2 (B2) — Final evaluation t₁ + C on an invalid bar (blocking)

**Open.** The accepted direction (skip, carry, fixed window) **literally implies T-A**: the decision at t₁ + C reads
the confirmed value, and B2-c defines it as the carried value. The owner asked that this case not be left implicit.

| Alternative | Rule | Consequence (cases in Expected Results §4.2) |
|---|---|---|
| **T-A** | Outcome from the carried confirmed value (`insufficient_data` → CENSORED_DATA) | Literal B2-c. L2 → FAILED_REVERTED; L3 → FAILED_REVERTED. Outcomes can rest on pre-gap information |
| **T-B** | CENSORED_DATA if bar t₁ + C is invalid | Narrowest exception. L2 → FAILED_REVERTED; L3 → CENSORED_DATA. **Inconsistent:** a gap at t₁+C−1 is still decided from stale information, but a gap at t₁+C is censored |
| **T-C** | CENSORED_DATA if any evaluation in [t₁+1, t₁+C] is invalid and the candidate has not CONFIRMED | Coherent conservative variant: L2 and L3 → CENSORED_DATA. Departs further from "carry forward" in effect |

**Exactly two constructed cases differ across T-A / T-B / T-C: L2 and L3** (r2, F7). L1, L4 and L5 are identical
under all three. L6 (t₁ + C = 12 on an invalid bar 12) behaves as L3 and is decided at step 2 of b = 12, **before**
session-end censoring (step 5), so it is never CENSORED_SESSION_END (r2, F6).

**Relation to v1.0 and to the rejected B2-a reading (r2, F3/F4).** v1.0 does not determine these cases
unambiguously. Under B2-a, L2 → CENSORED_DATA and L3 → FAILED_REVERTED. B2-c is therefore **not necessarily lower**
in CENSORED_DATA than B2-a; the comparison depends on this decision.

Not offered: extending the window to the next valid bar (contradicts the accepted fixed window).

**Leading recommendation (not a decision): T-A, subject to the owner explicitly confirming the literal B2-c
consequence** that L2, L3 and L6 are decided as FAILED_REVERTED from a confirmed value last updated before the gap.
**Draft meanwhile:** all three texts, none selected.

**Already determined (no decision needed, stated for confirmation):** a target hit at an invalid intermediate
evaluation is recognised. By the case-by-case proof in Part A §4.3 (r2, F5), it can occur only at t₁ + 1 when
confirmed_{t₁} already equals the target, and then v1.0 semantics would confirm at t₁ + 1 too (case L1).

## OD-3 — Regenerated v1.1 derivation file

**Open.** Expected Results §2 shows by exact argument that every stochastic expected value is unchanged. The DV code
still needs a v1.1 change (post-terminal precedence, B3) for consistency with the text — at implementation, under
separate authorisation.

| Alternative | Consequence |
|---|---|
| **3a** Freeze v1.1 citing the v1.0 derivation file and the RERUN-1 outputs, plus the §2 argument | No run needed; the v1.1 freeze record must list the v1.0 outputs **and** the post-freeze RERUN-1 outputs |
| **3b** Authorise a v1.1 derivation regeneration (seed 20261121) to produce a self-contained file | Needs separate authorisation (R5); expected to reproduce stored values exactly; a mismatch would itself be a finding |

**Leading recommendation (not a decision): 3a**, if the owner accepts the stored evidence and the §2 argument as
sufficient.

## OD-4 (B2) — M7 and M10 at invalid evaluations

**Open.** Reporting definitions only (G5 diagnostics, never verdict-deciding). Draft candidate: M7 raw changes
counted between prev(b) and b; confirmed changes between b−1 and b. M10 includes invalid evaluations as
self-transitions, with a separate count. Alternative: exclude invalid evaluations from M10.

**Leading recommendation (not a decision):** adopt explicit diagnostic semantics (the draft candidate or the
alternative), stated in the frozen text. **Confirm or amend.**

## OD-5 (B3-related; audit L3; independent-audit F1) — Outcome-class exclusivity (blocking)

**Open.** The owner asked that mutually exclusive categories remain mutually exclusive. v1.0's category table mixes
outcome classes with attributes, so "exclusive" is undefined until its scope is fixed. Three sub-questions:

**(a) Scope of exclusivity (F1).** Draft proposal: exclusivity applies to **outcome records only** (terminal and
post-terminal events). Outcome classes: **Confirmed, Failed, Normalisation, Reversion, Session-end, Data-quality**
(plus Reversal, per (c)). SIGNAL and CANDIDATE records are not outcome records. **LATE** and **OPPOSITE_MOVE /
NO_CONTINUATION** are cross-classifying **attributes** and are not subject to exclusivity. Alternative: exclusivity
over all categories, which would require restructuring the attribute rows. *Owner ruling required.*

**(b) E→N CONFIRMED_NEUTRAL / CONFIRMED_CONTRACTED** (audit L3): listed under both "Confirmed" and "Normalisation" in
v1.0.

| Alternative | Consequence |
|---|---|
| **L3-i** Confirmed only | M2 counts them; M3 for E→N is structurally 0 (no NORMALISED terminal exists for E→N) and reported as not applicable |
| **L3-ii** Normalisation only | M2 for E→N must be redefined to count these records explicitly |
| **L3-iii** Keep both and declare an exception | Exclusivity is no longer universal; SYN2-14 must encode the exception |

**(c) REVERSED:** a class of its own ("Reversal") or a member of an existing class. Draft lists it as its own class,
marked ⟦OD-5(c)⟧.

**Leading recommendation (not a decision):** an explicit exclusivity ruling covering (a), (b) and (c). SYN2-14
14-disj is not testable until it is made.

## OD-6 (B4) — Gate-side standard error (blocking)

**Open.** The accepted B4-c ("SD of per-replicate rates ÷ √n, for both gate and derivation") admits two readings.

| Alternative | Consequence |
|---|---|
| **V1** SE = s_d·√(1/n_d + 1/n_g) | Thresholds fixed in advance: C→E ≤ 7, N→E ≤ 246, E→N ≤ 263, B→D ≤ 107, D→B ≤ 99 gate counts (ER §5.2). Rests on assumptions: (a) derivation and gate distributions identical under H0; (b) derivation s.d. used for both samples; (c) the two means independent; (d) s.d. sampling uncertainty not included; (e) approximate normality (fails for C→E). **Not validated** |
| **V2** SE = √(s_d²/n_d + s_g²/n_g) | Uses the gate's own dispersion. **No fixed event-count limit:** the threshold depends on the gate sample (r2, F2). For C→E, 13 events pass only when they fall in 13 distinct replicates (14 distinct fails); 14 events across 13 replicates (one with two) pass. Only the formula can be preregistered |

**Leading recommendation (not a decision): V1**, with assumptions (a)–(e) disclosed. Accepting B4-c as a direction
does not accept these details.

## OD-7 (B4) — Scope: SYN2-10 null rows (blocking)

**Open.** SYN2-10 also gates per-session null rates (VOL-UP false-confirm at w = 3 / 4 / 5) with the v1.0 binomial
rule. B4-c's rationale (dependence within replicates) applies equally.

| Alternative | Consequence |
|---|---|
| **7a** B4-c for SYN2-9 only; SYN2-10 keeps the v1.0 rule | No new evidence needed; inconsistent treatment of the same statistic type |
| **7b** B4-c for SYN2-9 and SYN2-10 | w = 4 V1 threshold computable now (τ 0.031163; k ≤ 249). **w = 3 and w = 5 replicate-level s.d. do not exist in any stored output (UNVERIFIED)**; obtaining them needs a separately authorised replicate-level re-derivation, subject to R5. Until then G-3 is incomplete for those rows |

**Leading recommendation (not a decision): 7a.** No new derivation is proposed.

## OD-8 (B4) — C→E under B4-c (blocking)

**Open.** Expected gate count 2.4; 988 of 1,000 derivation replicates are zero; the derived rate rests on 12
isolated events (no replicate held two), so clustering cannot be assessed. The V1 limit (k ≤ 7) is **not a
calibrated 3-sigma gate**. Separately: exact arithmetic gives the limit 7 under the V1 model; a Poisson model with
λ = 2.4 taken as true gives false-fail 0.00334 (≈ 2.47 × nominal 0.00135) — **conditional on that model**; a
binomial cross-check gives 0.00333; the derived rate itself is uncertain (95% count interval [6.20, 20.96] for 12
events); V2 depends on gate clustering (OD-6). The owner said not to treat B4-c as validated.

| Alternative | Consequence |
|---|---|
| **8a** Apply B4-c to C→E as to the other types, with the limitation disclosed | Simplest; known size distortion under the Poisson model |
| **8b** C→E SYN2-9 becomes **reported, not gating** | No invalid inference; loses the only null check on C→E false confirmations until a defensible procedure exists |
| **8c** Apply B4-c plus a stated small-count rule for types with expected gate count < 10 | Departs from pure B4-c for one type; needs its own preregistered formula, which this draft does **not** propose |

**Leading recommendation (not a decision): 8b.** No replacement test is invented here.

## OD-9 — Editorial corrections

**(a) Audit L5 (NO_SOURCE wording).** v1.0 lists "contracting without source", which cannot occur
(cv_{b−1} = contracting is always a C→E source). The draft corrects the wording; the rule is unchanged.

**(b) Output path (independent-audit F11).** v1.0 prereg §8 cites `out_derivations/` (the superseded derivation
run 1); `SUI2_SYNTHETIC_SPEC.md` v1.0 and `FREEZE_RECORD_SUI2_SPEC.json` name `out_derivations_v2/sui2_derivations.json`
as governing. The draft now cites `out_derivations_v2/`, marked [v1.1-ED].

**Leading recommendation (not a decision):** correct both. **Confirm** inclusion in v1.1, or keep the v1.0 wording.

## OD-10 — Seeds, sizes and revision count

The draft keeps gate seed 20261122, derivation seed 20261121, n_gate 1,000 per scenario and 200 × 40 null. No gate
run has used the gate seed. v1.1 would be the **first** SUI-2 design revision (SUI-1 precedent: at most two before
scope reconsideration, `SUI1_SYNTHETIC_REVISION_GOVERNANCE.md` §5; SUI2-G adopts only the §2 conditions explicitly).

**Leading recommendation (not a decision): retain** seeds and sizes. **Confirm.**

## OD-11 — SYN2-12 / SYN2-14 deterministic case set (required for G-3)

The new and placed cases (Expected Results §3.2, §4, §4.4, including L1 fully specified and L6) are part of the G-3
record. Under B1-c a 15-minute bar starting at offset 0 would be invalid, which would silently change v1.0 SYN2-12
(ii); the draft fixes the 15-imputed-minute bar at offsets 10–24 and the 16-minute bar at offsets 10–25.

**Leading recommendation (not a decision): explicit approval of the offsets** and of the case list. **Approve or
amend.**

---

## Governance status (r2)

| Condition | Status |
|---|---|
| G-1 | Satisfied |
| G-2 | Satisfied for B1–B3; B4 needs owner confirmation |
| G-3 | Incomplete (OD-2, OD-5, OD-6, OD-7, OD-8, OD-11) |
| G-4 | Outstanding (a v1.1 freeze record must include the RERUN-1 post-freeze evidence) |
| G-5 | Outstanding |

No gate has been run under v1.1. No implementation exists. R5 remains intact.

## Items deliberately **not** reopened

* SUI-1 v1.2 and its D2 verdict (frozen; the shared loader is not changed — B1-c is a SUI-2 validity rule computed
  from the existing per-minute `imp` flag).
* Audit L4 (missing post-terminal events for some types) — v1.0 note, unchanged.
* The B1–B4 options the owner did not accept.
