# SUI-2 v1.1 — Unresolved Owner Decisions

> **STATUS: DRAFT — NOT APPROVED.** This lists the decisions the accepted B1–B4 directions do not settle. **No
> alternative is selected here.** Where the accepted direction literally implies one answer, that is stated as a
> fact about the text, and the owner is still asked to confirm it because it has policy consequences.
> Nothing here authorises implementation, a derivation or gate run, a v1.1 freeze, real-data loading or publication.

Each item says: what is open, the smallest set of alternatives, the consequences, and what the draft does meanwhile
(⟦OD-n⟧ marker in `SUI2_V1_1_PROPOSED_SPECIFICATION.md` / `SUI2_V1_1_PROPOSED_EXPECTED_RESULTS.md`).

**Blocking for a v1.1 freeze:** OD-2, OD-5, OD-6, OD-7, OD-8 (they change frozen text or expected results).
**Confirmations** (the draft has a candidate text; approval needed): OD-1, OD-3, OD-4, OD-9, OD-10, OD-11.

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
| **1b** Additionally treat directionality as `insufficient_data` in windows containing a bar with **trailing** imputed minutes | Removes the residual case; more `insufficient_data` / CENSORED_DATA for DIR types; new SYN2-12 cases; this goes beyond the accepted B1-c and needs an explicit owner decision |

**Draft meanwhile:** 1a text, marked ⟦OD-1⟧.

## OD-2 (B2) — Final evaluation t₁ + C on an invalid bar

**Open.** The accepted direction (skip, carry, fixed window) **literally implies T-A**: the decision at t₁ + C reads
the confirmed value, and B2-c defines it as the carried value. The owner asked that this case not be left implicit.

| Alternative | Rule | Consequence (cases in Expected Results §4.2) |
|---|---|---|
| **T-A** | Outcome from the carried confirmed value (`insufficient_data` → CENSORED_DATA) | Literal B2-c. L3 → FAILED_REVERTED. Consistent with how a gap at t₁+C−1 is treated (L2 → FAILED_REVERTED). Outcomes can rest on pre-gap information |
| **T-B** | CENSORED_DATA if bar t₁ + C is invalid | Narrowest exception. **Inconsistent:** a gap at t₁+C−1 (L2) is still decided from stale information, but a gap at t₁+C (L3) is censored |
| **T-C** | CENSORED_DATA if any evaluation in [t₁+1, t₁+C] is invalid and the candidate has not CONFIRMED | Coherent conservative variant: no failure / normalisation outcome is ever decided across a gap. Departs further from "carry forward" in effect (L2 and L3 → CENSORED_DATA) |

Not offered: extending the window to the next valid bar (contradicts the accepted fixed window).
**Draft meanwhile:** all three texts, none selected.

**Already determined (no decision needed, stated for confirmation):** a target hit at an invalid intermediate
evaluation is recognised. It can occur only at t₁ + 1 when confirmed_{t₁} already equals the target, and then v1.0
semantics would confirm at t₁ + 1 too (Part A §4.3; case L1).

## OD-3 — Regenerated v1.1 derivation file

**Open.** Expected Results §2 shows by exact argument that every stochastic expected value is unchanged. The DV code
still needs a v1.1 change (post-terminal precedence, B3) for consistency with the text.

| Alternative | Consequence |
|---|---|
| **3a** Freeze v1.1 citing the v1.0 derivation file and RERUN-1 outputs, plus the §2 argument | No run needed; freeze record references v1.0 outputs |
| **3b** Authorise a v1.1 derivation regeneration (seed 20261121) to produce a self-contained file | Needs a separate authorisation; expected to reproduce stored values exactly; a mismatch would itself be a finding |

## OD-4 (B2) — M7 and M10 at invalid evaluations

**Open.** Reporting definitions only (G5 diagnostics, never verdict-deciding). Draft candidate: M7 raw changes
counted between prev(b) and b; confirmed changes between b−1 and b. M10 includes invalid evaluations as
self-transitions, with a separate count. Alternative: exclude invalid evaluations from M10. **Confirm or amend.**

## OD-5 (B3-related, audit L3) — Category of CONFIRMED E→N terminals

**Open.** v1.0 lists CONFIRMED_NEUTRAL / CONFIRMED_CONTRACTED under both "Confirmed transition" and "Normalisation".
The owner asked that mutually exclusive categories remain mutually exclusive; this listing is the one remaining
violation after B3-a.

| Alternative | Consequence |
|---|---|
| **L3-i** Confirmed transition only | M2 counts them; M3 for E→N is structurally 0 (no NORMALISED terminal exists for E→N) and reported as not applicable |
| **L3-ii** Normalisation only | M2 for E→N must be redefined to count these records explicitly |
| **L3-iii** Keep both and declare an exception | Exclusivity is no longer universal; SYN2-14 must encode the exception |

## OD-6 (B4) — Gate-side standard error

**Open.** The accepted B4-c ("SD of per-replicate rates ÷ √n, for both gate and derivation") admits two readings.

| Alternative | Consequence |
|---|---|
| **V1** SE = s_d·√(1/n_d + 1/n_g) | Thresholds fixed now (C→E ≤ 7, N→E ≤ 246, E→N ≤ 263, B→D ≤ 107, D→B ≤ 99 gate counts); fully G-3 compliant as numbers |
| **V2** SE = √(s_d²/n_d + s_g²/n_g) | Uses the gate's own dispersion; threshold known only after the run (formula preregistered); more lenient when the gate shows extra events (C→E passes up to 13) |

## OD-7 (B4) — Scope: SYN2-10 null rows

**Open.** SYN2-10 also gates per-session null rates (VOL-UP false-confirm at w = 3 / 4 / 5) with the v1.0 binomial
rule. B4-c's rationale (dependence within replicates) applies equally.

| Alternative | Consequence |
|---|---|
| **7a** B4-c for SYN2-9 only; SYN2-10 keeps the v1.0 rule | No new data needed; inconsistent treatment of the same statistic type |
| **7b** B4-c for SYN2-9 and SYN2-10 | w = 4 threshold computable now (0.031163; k ≤ 249). **w = 3 and w = 5 replicate-level s.d. do not exist in any stored output**; obtaining them needs a separately authorised replicate-level re-derivation (RERUN-1 pattern). Until then G-3 is incomplete for those rows |

## OD-8 (B4) — C→E under B4-c

**Open.** Expected gate count 2.4; 988 of 1,000 derivation replicates are zero; the derived rate rests on 12 events.
The 3-SE normal bound is not reliable here: approximate false-fail probability 0.0033 under V1 (≈ 2.5 × nominal),
and V2 is lenient. The owner said not to treat B4-c as validated.

| Alternative | Consequence |
|---|---|
| **8a** Apply B4-c to C→E as to the other types, with the limitation disclosed | Simplest; known size distortion |
| **8b** C→E SYN2-9 becomes **reported, not gating** | No invalid inference; loses the only null check on C→E false confirmations |
| **8c** Apply B4-c, plus a stated small-count rule for types with expected gate count < 10 (for example an exact Poisson or conditional-binomial bound) | Departs from pure B4-c for one type; needs its own preregistered formula |

## OD-9 — Editorial correction of audit L5 (NO_SOURCE wording)

v1.0 lists "contracting without source", which cannot occur (cv_{b−1} = contracting is always a C→E source). The draft
corrects the wording; the rule is unchanged. **Confirm** inclusion in v1.1, or keep v1.0 wording.

## OD-10 — Seeds, sizes and revision count

The draft keeps gate seed 20261122, derivation seed 20261121, n_gate 1,000 per scenario and 200 × 40 null. No gate
run has used the gate seed. v1.1 would be the **first** SUI-2 design revision (SUI-1 precedent: at most two before
scope reconsideration, `SUI1_SYNTHETIC_REVISION_GOVERNANCE.md` §5; SUI2-G adopts only the §2 conditions explicitly).
**Confirm** these are retained.

## OD-11 — SYN2-12 / SYN2-14 deterministic case set

The new and placed cases (Expected Results §3.2, §4, §4.4) are part of the G-3 record. **Approve or amend** the case
list, including the fixed placement of the 15-imputed-minute bar at offsets 10–24 (under B1-c a 15-minute bar
starting at offset 0 would be invalid, which would silently change v1.0 SYN2-12 (ii)).

---

## Items deliberately **not** reopened

* SUI-1 v1.2 and its D2 verdict (frozen; the shared loader is not changed — B1-c is a SUI-2 validity rule computed
  from the existing per-minute `imp` flag).
* Audit L4 (missing post-terminal events for some types) — v1.0 note, unchanged.
* The B1–B4 options the owner did not accept.
