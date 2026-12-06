# SUI-2 v1.1 — Proposed Expected Results and Derivations

> **STATUS: DRAFT — NOT APPROVED — NOT FROZEN.** Revision r2 (post-audit; addresses independent-audit findings
> F1–F11). Proposed G-3 material only. No derivation, simulation, test or gate was run to produce it, and no new
> random draws were made. It authorises nothing. SUI-2 v1.0 expected values (`SUI2_SYNTHETIC_SPEC.md` v1.0,
> `out_derivations_v2/sui2_derivations.json`) remain frozen and unchanged. **G-3 is incomplete** until the blocking
> owner decisions (OD-2, OD-5, OD-6, OD-7, OD-8) and OD-11 are resolved.

| Field | Value |
|---|---|
| Definitions | `SUI2_V1_1_PROPOSED_SPECIFICATION.md` (Part A = proposed preregistration v1.1; Part B = gate rules) |
| Frozen evidence used | `research/mbil/sui2/out_derivations_v2/sui2_derivations.json` (sha256 `958dc488ce4a49f8e1769dce78f61797dd228e1e5375c6504c431e53755541e4`), listed in the v1.0 freeze record `FREEZE_RECORD_SUI2_SPEC.json` |
| **Post-freeze** evidence used | `research/mbil/sui2/out_null_replicates_v1/null_replicates.json` (sha256 `0481d6f11fa20cb13bcbb61ee57433b6fb514c0c676a2e8495e738d1b0efdb6e`), `review_figures.json` (`ebbe8d617a8c9e7cd9c3c9dbff1d3a7fd47ad45ef565e3acbd24ed5bbd43249b`), `acceptance.json` (`4e8af6024e39f57fbf6992441ef93f9bd3b97f67a9647f3400d59f21f6ef3fa6`); run SUI2-NULL-REPLICATE-RERUN-1 (commits `67b1a17` wrapper, `7645431` output), seed 20261121, acceptance 12/12 incl. `null_w4_pooled: true` and `per_replicate_sums_equal_pooled: true`. **These files are not in the v1.0 freeze record**; their hashes are recorded in `out_null_replicates_v1/HASH_RECORD.json`. They would have to be listed in any future v1.1 freeze record |
| Computation | Closed-form arithmetic on stored counts (means, sample variances, thresholds) and on Poisson / binomial distributions. No random draws |
| Labels | **EXACT** = follows by proof from the definitions; **STORED** = read from a hash-recorded output; **CALC** = exact arithmetic on stored values; **APPROX** = relies on a stated distributional approximation; **UNVERIFIED** = cannot be reproduced from stored material; **⟦OD-n⟧** = depends on an owner decision |

---

## 1. Summary of status by gate

| Gate | v1.1 status | Basis |
|---|---|---|
| SYN2-1 … SYN2-8 | **Unchanged** v1.0 values | §2 (EXACT: the B1–B4 changes do not touch these statistics) |
| SYN2-9 | **Revised threshold rule (B4-c candidate).** V1 limits reproduced from stored evidence (leading candidate, assumptions disclosed); V2 has no fixed limit; C→E not a calibrated 3σ gate | §5; ⟦OD-6⟧ ⟦OD-8⟧ |
| SYN2-10 | Derived values unchanged. Threshold rule for null rows ⟦OD-7⟧ (leading proposal 7a: v1.0 rule retained). w = 4 replicate-level limit reproducible; w = 3 / 5 replicate-level variance **UNVERIFIED** (no stored evidence) | §6 |
| SYN2-11, 13, 15, R | **Unchanged** | §2 |
| SYN2-16 | **Unchanged** (405 of 750). Contains invalid bars, but reads no confirmed values | §2 item 5 (r2, F9) |
| SYN2-12 | **Revised deterministic expectations** (B1-c, B2-c). ⟦OD-2⟧ affects **two** cases (L2, L3) (r2, F7); placement of imputed minutes ⟦OD-11⟧ | §3, §4 |
| SYN2-14 | **Revised deterministic invariants** (B2-c, B3-a); 14-disj depends on ⟦OD-5⟧ | §4.4 |

---

## 2. Why the stochastic expectations are unchanged (EXACT, with one ⟦OD-3⟧ formality)

1. **No imputed minutes or invalid bars in any stochastic scenario (SYN2-1 … SYN2-10, SYN2-13).** The derivation
   builds bars directly from complete minute paths (`derive_sui2.py` `bars()`, lines 32–39: H = max, L = min,
   O = first open, C = last close of all 30 minutes). The frozen generator's sessions carry
   `imp = np.zeros(N_MIN, bool)` (`sui1/synth.py` line 50). Minutes are only omitted through
   `minute_frame(sess, drop)` with an explicit `drop` set, used for constructed deterministic cases. Hence in these
   scenarios B1-c (condition 1a) never fires and every evaluation is valid.
2. **B2 reduces to v1.0 without invalid bars.** Property P-B2-1 (Part A §3): with no invalid evaluation,
   prev(b) = b − 1 and the confirmation rule is identical to v1.0 (`derive_sui2.py` `confirm()`, lines 76–80).
3. **B3 changes only post-terminal records, which no stochastic statistic reads.** The only post-terminal emissions
   are `derive_sui2.py` lines 179–193 (`kind="P"`). No gate statistic in SYN2-1 … SYN2-10 or SYN2-13 counts `P`
   records (SYN2-9 counts `T` records with status CONFIRMED*, `scen_null`, lines 334–344). `session()` consumes no
   random numbers, so changing its post-terminal branch cannot shift the random stream of later scenarios.
4. **B4 changes the SYN2-9 decision rule, not the derived means.** p_T is the pooled derived mean, unchanged.
5. **SYN2-16 (r2, F9).** Its scenario is **not** free of invalid bars: 80 sessions, every 13th an early close with
   7 valid bars (`derive_sui2.py` `m8_computability`, lines 409–415), so bars 7–12 of those sessions are missing
   bars (zero observed minutes), invalid already under v1.0. B1-c does not change them (a missing bar has no
   observed first minute). B2-c does not apply: M8 computability counts calendar-contiguous valid zero-imputed
   history bars (Part A §7) and reads no confirmed value. The expected value 405 of 750 is unchanged.

**Conclusion (EXACT):** a v1.1 derivation would reproduce every stored stochastic value bit-for-bit. Whether the
owner requires a regenerated v1.1 derivation file anyway (for a self-contained freeze record) is ⟦OD-3⟧ (leading
recommendation 3a: not required); a regeneration would need separate authorisation and is subject to R5.

**Unchanged stochastic expectations (STORED, `SUI2_SYNTHETIC_SPEC.md` v1.0 §2, reproduced for completeness):**

| Gate | Statistic | p (n_deriv) | Kind |
|---|---|---|---|
| SYN2-1 | (a) cv₅ = contracting / (b) first VOL-UP candidate C→E at t₁ = 6 / (c) CONFIRMED | 0.9648 / 0.9570 / 0.9953 (4,000) | ≥ |
| SYN2-2 | (a) first VOL-UP candidate with t₁ ≥ 6 is N→E at 6 / (b) CONFIRMED \| (a) | 0.8668 (4,000) / 0.9994 (3,467) | ≥ |
| SYN2-3 | (a) C→E at t₁ = 6 / (b) NORMALISED \| (a) / (c) CONFIRMED \| (a) | 0.9628 (4,000) / 0.9089 (3,851) / 0.0452 (3,851) | ≥ / ≥ / ≤ |
| SYN2-4 | (a) E→N with t₁ ∈ [7, 10] / (b) CONFIRMED_NEUTRAL or _CONTRACTED | 0.9880 / 0.9903 (4,000) | ≥ |
| SYN2-6 | (a) D→B with t₁ ∈ [7, 9] / (b) CONFIRMED + NORMALISED \| (a) / (c) REVERSED \| (a) | 0.6801 (3,617) / 0.7605 (2,460) / 0.0004 (2,460) | ≥ / ≥ / ≤ |
| SYN2-7 | (a) D→B with t₁ ∈ [7, 9] / (b) REVERSED \| (a) / (c) OPPOSITE_MOVE \| (a) | 0.9978 (3,670) / 0.0797 (3,662) / 0.2354 (3,662) | ≥ |
| SYN2-8 | (a) first B→D with t₁ ∈ [8, 9] / (b) CONFIRMED / (c) sign +1 \| CONFIRMED | 0.5806 / 0.6672 (1,166) / 1.000 (778) | ≥ |
| SYN2-13 | Volatility onset classes (all rows) | v1.0 values unchanged | ≥ / ≤ |
| SYN2-16 | M8 v2 computability | 405 of 750 (exact) | deterministic |

SYN2-2(c), 5, 7(d), 11, 15, R: deterministic, unchanged.

---

## 3. SYN2-12 — B1-c deterministic expectations

### 3.1 Derivation (EXACT)

**Proposition B1.** If bar b's first minute is observed, then O_b, H_b, L_b, C_b computed from the flat-filled minute
arrays equal the open, high, low and close of the bar's observed minutes alone.

*Proof.* Let m₀ < m₁ < … be the bar's minutes, m₀ observed. Each imputed minute m has O = H = L = C = the close of the
last observed minute before m (frozen `build_sessions`, prereg §2). Since m₀ is observed and in the bar, that minute
is in the bar, so the fill value is an observed close of the bar, which lies in [L_obs, H_obs]. Hence max H and min L
are unchanged. O_b = open of m₀ (observed). If the last minute is imputed, C_b = the close of the last observed minute
of the bar = the observed-only close; otherwise C_b is observed. ∎

**Corollary.** The E3 inflation (audit; `edge_imputation_check.py`: ln(H/L) 0.00655 vs 0.00411 observed-only;
r 0.00602 vs 0.00232) is impossible in a valid v1.1 bar, because E3 requires the bar's first minute(s) imputed, which
condition 1a makes invalid.

**Not proved (UNVERIFIED, disclosed in Part A §2):** the relation of the observed-only bar to the true bar, which
depends on the missingness mechanism. Under outage semantics, trailing imputed minutes can over- or under-state |r|.
⟦OD-1⟧ (leading recommendation 1a: keep the rule, limitation disclosed).

### 3.2 Revised SYN2-12 scenario (proposed; placement subject to ⟦OD-11⟧)

v1.0 scenario retained (session 25: early close after b6, minutes ≥ 210 missing; a 15- and a 16-imputed-minute bar),
with **placement now specified**, plus new bars. Minute offsets are within the bar (0–29). All other minutes
observed. Bars are in sessions other than session 25's post-close part unless stated. v1.0 (SS line 63) does not
specify placement; under B1-c a 15-minute bar starting at offset 0 would be invalid, so fixing the placement is
necessary to keep v1.0 item (ii) meaningful and requires explicit owner approval (⟦OD-11⟧).

| Case | Construction (`drop` set within the bar) | Expected validity | Expected flags / values |
|---|---|---|---|
| **12-ii-a** (v1.0 ii, placement fixed) | 15 imputed minutes at offsets 10–24 | **Valid** | LOW_QUALITY; O/H/L/C = observed-only O/H/L/C (Prop. B1) |
| **12-ii-b** (v1.0 ii) | 16 imputed minutes at offsets 10–25 | **Invalid** (condition 2) | — |
| **12-viii** (new) | 1 imputed minute at offset 0, bar b ≥ 1 | **Invalid** (condition 1a) | — |
| **12-ix** (new; the E3 case) | 5 imputed minutes at offsets 0–4 in bar 2, minutes 65–89 scaled ×1.005 (as `edge_imputation_check.py`) | **Invalid** (condition 1a) | Not used for ρ, r, S, D, F, triggers |
| **12-x** (new) | 5 imputed minutes at offsets 25–29 (trailing) | **Valid** | LOW_QUALITY; C_b = close of offset 24 |
| **12-xi** (new) | 3 imputed minutes at offsets 12–14 (internal) | **Valid** | Not LOW_QUALITY; O/H/L/C = observed-only |
| **12-xii** (new) | 15 imputed minutes at offsets 0–14 | **Invalid** (condition 1a, although ≤ 15) | — |
| 12-vii (v1.0) | Session's first minutes missing (leading-missing) in bar 0 | Invalid (condition 1) | — |
| 12-i (v1.0) | Bars after the early close | Invalid (missing bars) | — |
| **12-xiii** (new, invariant) | Every valid bar in the SYN2-12 sessions | — | O/H/L/C equal the observed-minute values: 100% |

(iii)–(vi) of v1.0 are retained unchanged. Expected result for every row: **100%**.

---

## 4. SYN2-12 — B2-c deterministic expectations

Cases are **constructed sequences** at the confirmation and lifecycle level (as SYN2-R): validity flags, raw values
and trigger conditions are given directly. Notation: raw values N (neutral), E (expanding), C (contracting),
I (`insufficient_data`), ∅ (invalid evaluation, raw undefined). C = 3. Raw values are chosen consistent with P-B2-2
(raw at the valid evaluations k+1 … k+3 after an invalid bar k is I).

### 4.1 Confirmation function (EXACT, from Part A §3)

| Case | b: 0 1 2 3 4 5 6 7 8 | Expected confirmed |
|---|---|---|
| **B2-1** single gap | raw: I N N E E ∅ I I · | I I N N E **E E** I · |
| **B2-2** invalid bar 0 | raw: ∅ N N · | I I N · (bar 1: prev undefined → carried) |
| **B2-3** two-bar gap | raw: · · · N N ∅ ∅ I I | · · · c N **N N N** I (carried through 5–7; I at 8 = P-B2-3 with k = 6) |
| **B2-4** persistence across a gap (function-level only; unreachable from real windows by P-B2-2) | raw: I N N E ∅ E · | I I N N N **E** · (b = 5 matches prev(5) = 3) |

(c in B2-3 = whatever bar 3's rule gives from earlier values; not part of the check.)

**Comparison with the rejected B2-a reading (disclosure only, EXACT):** B2-1 would give I at b = 6 instead of E;
B2-3 would give I at b = 6 instead of N. v1.0 itself does not determine these cases unambiguously (audit L2).

### 4.2 Lifecycle cases: N→E candidate

**Common construction for L1–L4 (r2, F8).** One session, `vol_change` dimension only. raw₀ = raw₁ = raw₂ = I
(S undefined for b < 3), raw₃ = N. The N→E trigger at t₁ = 6 is asserted by construction: bar 6 valid, ρ₆ ≥ 1.50,
cv₅ = neutral, and **no C→E source** (no cv_j = contracting for j ∈ [0, 5]). ρ_b < 1.50 at every other valid b (no
other VOL-UP trigger). C = 3, so the decision evaluation is t₁ + 3 = 9; LATE = false. Directional families are not
part of these cases.

**L1 — full sequence (mechanically checkable).** Bar 7 invalid; all other bars valid.

| b | Valid | raw | prev(b) | confirmed cv_b | Event(s) | Phase |
|---|---|---|---|---|---|---|
| 0 | yes | I | — | I (session start) | — | pre-candidate |
| 1 | yes | I | 0 | I (raw₁ = raw₀ = I) | — | pre-candidate |
| 2 | yes | I | 1 | I | — | pre-candidate |
| 3 | yes | N | 2 | I (N ≠ I → carried) | — | pre-candidate |
| 4 | yes | N | 3 | **N** (N = N) | — | pre-candidate |
| 5 | yes | E | 4 | N (E ≠ N → carried) | — | pre-candidate |
| 6 | yes | E | 5 | **E** (E = E) | SIGNAL OPENED_N→E; CANDIDATE t₁ = 6, LATE = false (cv₅ = N; ρ₆ ≥ 1.50; no C→E source) | t₁ |
| 7 | **no** | ∅ | — | **E** (carried) | Step 2: t₁ < 7, target hit → **CONFIRMED at t₂ = 7** (latency 1). No SIGNAL at b = 7 | pre-terminal → terminal |
| 8 | yes | I (window contains bar 7) | 6 | E (I ≠ E → carried) | No E→N trigger (rv₈ = I) | post-terminal |
| 9 | yes | I | 8 | **I** (I = I) | No post-terminal event (`insufficient_data` fires none) | post-terminal |
| 10 | yes | I | 9 | I | — | post-terminal |
| 11 | yes | N (window 8–11 valid) | 10 | I (N ≠ I → carried) | — | post-terminal |
| 12 | yes | N | 11 | **N** (N = N) | **REVERTED_AFTER_CONFIRMATION** at 12 (N is the N→E source); **no** NORMALISED_AFTER_CONFIRMATION (B3-a precedence) | post-terminal |

Expected records: one SIGNAL (b = 6), one CANDIDATE (t₁ = 6), one terminal CONFIRMED (b = 7), one post-terminal
REVERTED_AFTER_CONFIRMATION (b = 12). The terminal is identical under T-A, T-B, T-C (decided at t₁ + 1, before
t₁ + C) and under the rejected B2-a reading (raw₇ = I ≠ E → cv₇ = E carried → hit at 7).

**L2–L5 summary (same common construction; confirmed values listed from b = 5).**

| Case | Validity / raw b4…b9 | Confirmed b5…b9 | T-A | T-B | T-C | B2-a (rejected, disclosure) |
|---|---|---|---|---|---|---|
| **L2** invalid at t₁+2 | raw4–7 N, **8 ∅**, raw9 I | N N N N N | FAILED_REVERTED at 9 | FAILED_REVERTED at 9 | **CENSORED_DATA** at 9 | CENSORED_DATA (cv9 = I) |
| **L3** invalid at t₁+3 (terminal) | raw4–8 N, **9 ∅** | N N N N N | FAILED_REVERTED at 9 | **CENSORED_DATA** at 9 | **CENSORED_DATA** at 9 | FAILED_REVERTED (raw9 = I ≠ raw8) |
| **L4** invalid at t₁+1, gap surfaces | raw4–6 N, **7 ∅**, raw8 I, raw9 I | N N N N **I** | CENSORED_DATA at 9 | CENSORED_DATA at 9 | CENSORED_DATA at 9 | CENSORED_DATA |
| **L5** LATE expiry, bar 12 invalid | LATE N→E opened at t₁ = 11 (t₁ + C = 14 > 12), cv never E, **12 ∅** | — | CENSORED_SESSION_END at step 5 of b = 12 | same | same | same |
| **L6** (new, r2 F6) t₁ + C = 12, bar 12 invalid | N→E opened at t₁ = 9 (raw4–11 N), **12 ∅**, cv11 = N | cv12 = N (carried) | FAILED_REVERTED at **step 2** of b = 12 | CENSORED_DATA at step 2 of b = 12 | CENSORED_DATA at step 2 of b = 12 | FAILED_REVERTED (raw12 = I ≠ raw11) |

In L2–L4 and L6, cv₅ = N because raw₄ = raw₅ = N; t₁ = 6 except in L6. **⟦OD-2⟧ changes the expected outcome in
exactly two of the original cases, L2 and L3** (r2, F7); L6 is the F6 processing-order case and behaves as L3. L6
never reaches step 5 (CENSORED_SESSION_END), because its terminal is emitted at step 2 of b = 12. Under T-A, L2,
L3 and L6 rest on a confirmed value last updated before the gap.

### 4.3 Trigger cases (EXACT)

| Case | Expected |
|---|---|
| **B2-T1** bar b invalid with a ρ that would exceed 1.50 if computed | No SIGNAL record of any family at b |
| **B2-T2** bar b valid, bar b−1 invalid, cv_{b−2} = neutral, ρ_b ≥ 1.50, no C→E source | OPENED_N→E at b (cv_{b−1} = carried neutral) |
| **B2-T3** bar b valid, bar b−1 invalid, cd_{b−2} = directional_up | No D→B trigger at b (F_b undefined; bar b−1 invalid) |

### 4.4 SYN2-14 invariants, v1.1 (deterministic, 100%)

v1.0 invariants retained: one SIGNAL per trigger per family; exactly one terminal per candidate; ≤ 1 open per family;
censoring only at b12 (CENSORED_SESSION_END); post-terminal events only after CONFIRMED, once each. Revised or new:

| ID | Invariant | Applies in |
|---|---|---|
| 14-disj (revised, r2 F1) | Every **outcome record** (terminal or post-terminal event) is in exactly one outcome class of Part A §4.3 (Confirmed, Failed, Normalisation, Reversion, Reversal, Session-end, Data-quality). LATE and OPPOSITE_MOVE / NO_CONTINUATION are attributes and are not tested for exclusivity. **Not testable until ⟦OD-5⟧ is decided** (E→N CONFIRMED_* classification; exclusivity scope; REVERSED class) | All scenarios |
| 14-B3a (new) | No NORMALISED_AFTER_CONFIRMATION for N→E | All scenarios |
| 14-B3b (new) | At most one post-terminal record per candidate per evaluation | All scenarios |
| 14-B3c (new) | Constructed: N→E CONFIRMED, cv later returns to neutral → exactly one REVERTED_AFTER_CONFIRMATION, zero NORMALISED_AFTER_CONFIRMATION (case L1 satisfies this) | Constructed case |
| 14-B3d (new) | Constructed: C→E CONFIRMED, cv E → N → C → one NORMALISED (at the N step) and one REVERTED (at the C step), at different evaluations | Constructed case |
| 14-B2a (new) | No SIGNAL at an invalid evaluation | SYN2-12 sessions (vacuous elsewhere) |
| 14-B2b (new) | Confirmed values never change at an invalid evaluation | SYN2-12 sessions |
| 14-B2c (new) | Every non-CONFIRMED terminal of a candidate with t₁ + C ≤ 12 is at exactly t₁ + C, at step 2, whatever the validity of the bars in between; CENSORED_SESSION_END occurs only for t₁ + C > 12 | All scenarios |
| 14-B2d (new) | No post-terminal event is first recorded at an invalid evaluation | SYN2-12 sessions |

---

## 5. SYN2-9 — B4-c revised thresholds

**Governance note.** B4-c is an owner-approved **candidate direction**. Acceptance of the direction is not acceptance
of the mathematical details below, and nothing here validates the procedure.

### 5.1 Inputs (STORED, CALC) — reproducible by hand

Derivation: n_d = 1,000 replicates × 40 sessions (seed 20261121, post-freeze RERUN-1 output). Gate: n_g = 200
replicates × 40 sessions (seed 20261122). Stored field: `null_replicates.json` → `per_replicate_counts` (list of
1,000 dicts {transition: count}, zero counts omitted; window w = 4). R_i = k_i / 40.

| T | Histogram {k: replicates} (CALC) | S1 = Σk | S2 = Σk² | p_T = S1/40,000 | s_d (CALC; equals STORED `sd_per_replicate_rate_empirical` to ≥ 10 significant figures) | Zero replicates | Max per replicate | Expected gate count 8,000·p_T |
|---|---|---|---|---|---|---|---|---|
| C→E | {0: 988, 1: 12} | 12 | 12 | 0.000300 | 0.0027234936 | 988 | 1 | 2.4 |
| N→E | {0: 365, 1: 366, 2: 196, 3: 54, 4: 16, 5: 2, 7: 1} | 1,001 | 1,991 | 0.025025 | 0.0248745476 | 365 | 7 | 200.2 |
| E→N | {0: 339, 1: 376, 2: 188, 3: 71, 4: 20, 5: 6} | 1,075 | 2,237 | 0.026875 | 0.0260103039 | 339 | 5 | 215.0 |
| B→D | {0: 668, 1: 275, 2: 52, 3: 5} | 394 | 528 | 0.009850 | 0.0152712380 | 668 | 3 | 78.8 |
| D→B | {0: 694, 1: 260, 2: 41, 3: 4, 4: 1} | 358 | 476 | 0.008950 | 0.0147517835 | 694 | 4 | 71.6 |

Each p_T equals the frozen `null_w4.confirmed_per_session` (STORED). Variance ratio empirical / binomial (STORED):
0.989, 1.014, 1.035, 0.956, 0.981. Per-session counts: 2,834 sessions with 1 event and 3 with 2 (CALC).

Formulas: s² = [S2/1600 − n·p²] / (n − 1), n = 1,000.

### 5.2 V1 (pre-specified) limits — leading candidate (CALC, exact given the inputs and the V1 assumptions)

SE_T = s_d·√(1/1000 + 1/200) = s_d · 0.0774596669. τ_T = p_T + 3·SE_T. Pass iff k_T ≤ ⌊8000·τ_T⌋.

| T | S2/1600 | n·p² | s² | SE_T | 3·SE_T | τ_T | 8000·τ_T | **V1 limit** |
|---|---|---|---|---|---|---|---|---|
| C→E | 0.0075 | 0.00009 | 7.417417e-6 | 0.0002109609 | 0.0006328827 | 0.0009328827 | 7.4631 | **7** |
| N→E | 1.244375 | 0.626250625 | 6.187431e-4 | 0.0019267742 | 0.0057803225 | 0.0308053225 | 246.4426 | **246** |
| E→N | 1.398125 | 0.722265625 | 6.765359e-4 | 0.0020147495 | 0.0060442484 | 0.0329192484 | 263.3540 | **263** |
| B→D | 0.33 | 0.0970225 | 2.332107e-4 | 0.0011829050 | 0.0035487150 | 0.0133987150 | 107.1897 | **107** |
| D→B | 0.2975 | 0.0801025 | 2.176151e-4 | 0.0011426682 | 0.0034280047 | 0.0123780047 | 99.0240 | **99** |

Each τ_T equals the stored `candidate_upper_threshold_B4c_empirical` (`review_figures.json`), i.e. the stored B4c
column is V1.

**V1 assumptions (disclosed; V1 is not statistically validated):** (a) derivation and gate replicate distributions
are identical under H0; (b) the derivation s.d. is used for both samples; (c) derivation and gate means are
independent; (d) the sampling uncertainty of s_d is not incorporated; (e) approximate normality of o_T − p_T, which
fails for C→E (§5.4).

### 5.3 V2 (two-sample) — no fixed limit (r2, F2)

τ_T = p_T + 3·√(s_d²/1000 + s_g²/200), with s_g computed from the gate run's own 200 replicates. Because s_g depends
on the gate data, **the acceptance threshold depends on the gate sample**: the same total count k can pass or fail
depending on how the events are distributed over replicates. **V2 has no universal fixed event-count limit, and is
not a preregistered count threshold**; only its formula can be preregistered.

C→E illustration (CALC; s_d² = 7.417417e-6):
* If k events fall in k **distinct** replicates, s_g² = (k/200)(1 − k/200)(1/40)²·200/199. Then 8000·τ = 12.710
  (k = 12, pass), 13.087 (k = 13, pass), 13.447 (k = 14, fail). **The limit of 13 applies only to this
  distinct-replicate configuration.**
* If 14 events fall in 13 replicates (one replicate holding two), 8000·τ = 14.238 and **k = 14 passes**.

### 5.4 C→E — sparse-event limitation (prominent)

**The V1 C→E limit (k ≤ 7) is not a calibrated 3-sigma gate.** Its components, kept separate:

| Component | Value | Status |
|---|---|---|
| Exact arithmetic under the stated V1 model | τ = 0.0009328827; limit 7 | CALC |
| False-failure probability, Poisson model with λ = 2.4 taken as true | P(K ≥ 8) = 1 − Σ_{j=0..7} e^{−2.4}·2.4^j/j! = **0.00333862** (≈ 2.47 × nominal 0.00135 = 1 − Φ(3)) | APPROX — conditional on the Poisson model and on p = 0.0003 being the true rate |
| Binomial cross-check, Binomial(8,000, 0.0003) | P(K ≥ 8) = 0.00333292 | APPROX — ignores sessions with 2 events |
| Uncertainty in the derived rate | 12 events; exact 95% Poisson interval for the count [6.20, 20.96] (chi-square method), i.e. rate 0.000155–0.000524 | CALC; **not** incorporated in any threshold |
| Observed clustering limitation | No derivation replicate held more than one C→E event, so s_d is determined by 12 isolated events and C→E clustering cannot be assessed from stored evidence; under V2 the threshold depends on gate clustering (§5.3) | Limitation |

C→E power, P(fail) when the engine's true rate is m × p_T (APPROX, Poisson(2.4·m)):

| m | V1 (fail at k ≥ 8) | V2, distinct-replicate configuration only (fail at k ≥ 14) |
|---|---|---|
| 1 | 0.00334 | 2.6e-7 |
| 2 | 0.1133 | 0.00047 |
| 3 | 0.4311 | 0.0159 |
| 5 | 0.9105 | 0.3185 |
| 10 | 0.99995 | 0.9893 |

Leading recommendation ⟦OD-8⟧ **8b**: C→E SYN2-9 **reported, not gating**, pending a defensible small-count
procedure. No replacement test or threshold is proposed here. Not decided.

**Common types (APPROX), V1 false-failure probability:** Poisson / Binomial(8,000, p): N→E 0.000767 / 0.000661;
E→N 0.000676 / 0.000574; B→D 0.001037 / 0.000980; D→B 0.000873 / 0.000828 (nominal 0.00135). The v1.0 binomial
rule with n = sessions gives limits 246 / 262 / 107 / 99 (`review_figures.json` B4a column), close to V1 because
variance ratios ≈ 1.

---

## 6. SYN2-10 window-variant null rows

Derived values unchanged (STORED): null VOL-UP false-confirm per session 0.0858 (w = 3; stored 0.08579999…),
**0.025325** (w = 4; v1.0 table rounds to 0.0253), 0.012675 (w = 5); latency medians and other rows unchanged. The
frozen selection result (keep w = 4) is unchanged, because it compares derived values only.

**Leading proposed direction ⟦OD-7⟧ 7a (not decided): retain the v1.0 binomial rule for the SYN2-10 null rows at
w = 3, 4 and 5 in this revision.** The replicate-level calculation below is shown for information only.

| w | Replicate-level evidence | B4-c V1 threshold (information only) |
|---|---|---|
| 4 | Histogram of R_{C→E}+R_{N→E} counts {0: 362, 1: 363, 2: 202, 3: 52, 4: 17, 5: 3, 7: 1}; S1 = 1,013; S2 = 2,035; p = 0.025325 (equals stored `window_variants.values.4.null_volup_false_confirm`); s² = 6.311505e-4; s = 0.0251227094 (CALC) | SE = 0.0019459967; τ = 0.0311629901; 8000·τ = 249.3039 → **249** |
| 3 | **UNVERIFIED — no stored evidence.** `derive_sui2.py` `main()` (lines 442–446) draws `scen_null(rng, 1000, 40, w=3)`; `scen_null` (lines 334–344) returns only pooled rates and `main()` stores only their sum. RERUN-1 replays the stream only up to `null_w4` | Not computable. A Poisson variance assumption would be an assumption, not evidence |
| 5 | **UNVERIFIED — as w = 3** | Not computable |

Any future replicate-level re-derivation (7b) requires separate owner authorisation and is subject to R5
("additional research experiments" are not authorised).

---

## 7. What remains unresolved for G-3

| Item | Why unresolved | What would resolve it |
|---|---|---|
| SYN2-9 rule variant | V1 vs V2 | ⟦OD-6⟧ (leading: V1, assumptions disclosed) |
| SYN2-9 C→E | Sparse events; not a calibrated 3σ gate | ⟦OD-8⟧ (leading: 8b report-only) |
| SYN2-10 null rows | Scope of B4-c; w = 3 / 5 evidence absent | ⟦OD-7⟧ (leading: 7a, v1.0 rule retained) |
| SYN2-12 L2, L3 (and L6) | Terminal rule | ⟦OD-2⟧ (leading: T-A, subject to explicit confirmation) |
| SYN2-12 placements | Offsets not fixed in v1.0 | ⟦OD-11⟧ |
| SYN2-14 14-disj | Outcome-class exclusivity scope, E→N, REVERSED class | ⟦OD-5⟧ (blocking) |
| Self-contained v1.1 derivation file | Formality only (§2 proves the values are identical) | ⟦OD-3⟧ (leading: 3a) |
