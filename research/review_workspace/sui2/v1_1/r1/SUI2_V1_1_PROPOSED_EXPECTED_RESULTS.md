# SUI-2 v1.1 — Proposed Expected Results and Derivations

> **STATUS: DRAFT — NOT APPROVED.** Proposed G-3 material only. No derivation, simulation, test or gate was run to
> produce it. It authorises nothing. SUI-2 v1.0 expected values (`SUI2_SYNTHETIC_SPEC.md` v1.0,
> `out_derivations_v2/sui2_derivations.json`) remain frozen and unchanged.

| Field | Value |
|---|---|
| Definitions | `SUI2_V1_1_PROPOSED_SPECIFICATION.md` (Part A = proposed preregistration v1.1; Part B = gate rules) |
| Evidence used | Stored, hash-recorded outputs only: `research/mbil/sui2/out_derivations_v2/sui2_derivations.json` (sha256 `958dc488…`, frozen in `FREEZE_RECORD_SUI2_SPEC.json`); `research/mbil/sui2/out_null_replicates_v1/null_replicates.json` (sha256 `0481d6f1…`) and `review_figures.json` (sha256 `ebbe8d61…`), run SUI2-NULL-REPLICATE-RERUN-1, seed 20261121, acceptance 12/12 (`acceptance.json`, includes `per_replicate_sums_equal_pooled: true`) |
| Computation | Closed-form arithmetic on the stored per-replicate counts (mean, sample s.d., thresholds) and on Poisson distributions. No random draws |
| Labels | **EXACT** = follows by proof from the definitions; **STORED** = read from a hash-recorded output; **CALC** = arithmetic on stored values; **APPROX** = relies on a stated approximation; **UNRESOLVED** = cannot be established from existing evidence; **⟦OD-n⟧** = depends on an owner decision |

---

## 1. Summary of status by gate

| Gate | v1.1 status | Basis |
|---|---|---|
| SYN2-1 … SYN2-8 | **Unchanged** v1.0 values | §2 (EXACT argument: the B1–B4 changes do not touch these statistics) |
| SYN2-9 | **Revised threshold rule (B4-c).** V1 thresholds computed; V2 formula only; C→E behaviour flagged | §5; ⟦OD-6⟧ ⟦OD-8⟧ |
| SYN2-10 | Derived values unchanged; threshold rule for null rows ⟦OD-7⟧; w = 3 / 5 replicate-level s.d. **UNRESOLVED** | §6 |
| SYN2-11, 13, 15, 16, R | **Unchanged** | §2 |
| SYN2-12 | **Revised deterministic expectations** (B1-c, B2-c) | §3, §4; ⟦OD-2⟧ for three cases |
| SYN2-14 | **Revised deterministic invariants** (B2-c, B3-a) | §4.4 |

---

## 2. Why the stochastic expectations are unchanged (EXACT, with one ⟦OD-3⟧ formality)

1. **No imputed minutes or invalid bars in any stochastic scenario.** The derivation builds bars directly from
   complete minute paths (`derive_sui2.py` `bars()`, lines 32–39: H = max, L = min, O = first open, C = last close of
   all 30 minutes). The frozen generator's sessions carry `imp = np.zeros(N_MIN, bool)` (`sui1/synth.py` line 50).
   Minutes are only omitted through `minute_frame(sess, drop)` with an explicit `drop` set, which is used for
   constructed deterministic cases. Hence B1-c (condition 1a) never fires, and every evaluation is valid.
2. **B2 reduces to v1.0 without invalid bars.** Property P-B2-1 (Part A §3): with no invalid evaluation,
   prev(b) = b − 1 and the confirmation rule is identical to v1.0 (`derive_sui2.py` `confirm()`, lines 76–80).
3. **B3 changes only post-terminal records, which no stochastic statistic reads.** The only post-terminal emissions
   are `derive_sui2.py` lines 179–193 (`kind="P"`). No gate statistic in SYN2-1 … SYN2-10 or SYN2-13 counts `P`
   records (SYN2-9 counts `T` records with status CONFIRMED*, `scen_null`, lines 334–344). `session()` consumes no
   random numbers, so changing its post-terminal branch cannot shift the random stream of later scenarios.
4. **B4 changes the SYN2-9 decision rule, not the derived means.** p_T is the pooled derived mean, unchanged.

**Conclusion (EXACT):** a v1.1 derivation would reproduce every stored stochastic value bit-for-bit. Whether the
owner requires a regenerated v1.1 derivation file anyway (for a self-contained freeze record) is ⟦OD-3⟧; it would
need separate authorisation.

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

SYN2-2(c), 5, 7(d), 11, 15, R: deterministic, unchanged. SYN2-16 is unaffected by B1-c: M8 uses only valid bars with
zero imputed minutes, and condition 1a bars always carry ≥ 1 imputed minute.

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
⟦OD-1⟧

### 3.2 Revised SYN2-12 scenario (proposed)

v1.0 scenario retained (session 25: early close after b6, minutes ≥ 210 missing; a 15- and a 16-imputed-minute bar),
with **placement now specified**, plus new bars. Minute offsets are within the bar (0–29). All other minutes
observed. Bars are in sessions other than session 25's post-close part unless stated.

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
and trigger events are given directly. Notation: raw values N (neutral), E (expanding), C (contracting),
I (`insufficient_data`), ∅ (invalid evaluation, raw undefined). C = 3.

### 4.1 Confirmation function (EXACT, from Part A §3)

| Case | b: 0 1 2 3 4 5 6 7 8 | Expected confirmed |
|---|---|---|
| **B2-1** single gap | raw: I N N E E ∅ I I · | I I N N E **E E** I · |
| **B2-2** invalid bar 0 | raw: ∅ N N · | I I N · (bar 1: prev undefined → carried) |
| **B2-3** two-bar gap | raw: · · · N N ∅ ∅ I I | · · · c N **N N N** I (carried through 5–7; I at 8 = P-B2-3 with k = 6) |
| **B2-4** persistence across a gap (function-level only; unreachable from real windows by P-B2-2) | raw: I N N E ∅ E · | I I N N N **E** · (b = 5 matches prev(5) = 3) |

(c in B2-3 = whatever bar 3's rule gives from earlier values; not part of the check.)

**Comparison with the rejected B2-a reading (for disclosure, EXACT):** B2-1 would give I at b = 6 instead of E;
B2-3 would give I at b = 6 instead of N.

### 4.2 Lifecycle cases: N→E candidate opened at t₁ = 6, decision at t₁ + 3 = 9

| Case | Validity / raw b4…b9 | Confirmed b5…b9 | T-A | T-B | T-C | B2-a (rejected, disclosure) |
|---|---|---|---|---|---|---|
| **L1** invalid at t₁+1, target already confirmed | raw4 N, raw5 E, raw6 E, **7 ∅** | cv5 N, cv6 E, cv7 E | CONFIRMED at 7 | CONFIRMED at 7 | CONFIRMED at 7 | CONFIRMED at 7 |
| **L2** invalid at t₁+2 | raw4–7 N, **8 ∅**, raw9 I | N N N N N | FAILED_REVERTED at 9 | FAILED_REVERTED at 9 | **CENSORED_DATA** at 9 | CENSORED_DATA (cv9 = I) |
| **L3** invalid at t₁+3 (terminal) | raw4–8 N, **9 ∅** | N N N N N | FAILED_REVERTED at 9 | **CENSORED_DATA** at 9 | **CENSORED_DATA** at 9 | FAILED_REVERTED (raw9 = I ≠ raw8) |
| **L4** invalid at t₁+1, gap surfaces | raw4–6 N, **7 ∅**, raw8 I, raw9 I | N N N N **I** | CENSORED_DATA at 9 | CENSORED_DATA at 9 | CENSORED_DATA at 9 | CENSORED_DATA |
| **L5** expiry with invalid bar 12 | LATE N→E at t₁ = 11, cv never E, **12 ∅** | — | CENSORED_SESSION_END at 12 | same | same | same |

L1: the hit at an invalid evaluation is uniquely determined (Part A §4.3). L2 and L3 show the policy content of
⟦OD-2⟧. In L2 and L3 the outcome under T-A rests on the confirmed value last updated at b = 7 / 8.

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
| 14-disj (revised) | Every record is in exactly one category of Part A §4.3, with ⟦OD-5⟧ resolved for E→N | All scenarios |
| 14-B3a (new) | No NORMALISED_AFTER_CONFIRMATION for N→E | All scenarios |
| 14-B3b (new) | At most one post-terminal record per candidate per evaluation | All scenarios |
| 14-B3c (new) | Constructed: N→E CONFIRMED, cv later returns to neutral → exactly one REVERTED_AFTER_CONFIRMATION, zero NORMALISED_AFTER_CONFIRMATION | Constructed case |
| 14-B3d (new) | Constructed: C→E CONFIRMED, cv E → N → C → one NORMALISED (at the N step) and one REVERTED (at the C step), at different evaluations | Constructed case |
| 14-B2a (new) | No SIGNAL at an invalid evaluation | SYN2-12 sessions (vacuous elsewhere) |
| 14-B2b (new) | Confirmed values never change at an invalid evaluation | SYN2-12 sessions |
| 14-B2c (new) | Every non-CONFIRMED, non-session-end terminal is at exactly t₁ + C, whatever the validity of the bars in between | All scenarios |
| 14-B2d (new) | No post-terminal event is first recorded at an invalid evaluation | SYN2-12 sessions |

---

## 5. SYN2-9 — B4-c revised thresholds

### 5.1 Inputs (STORED, CALC)

Derivation: n_d = 1,000 replicates × 40 sessions (seed 20261121). Gate: n_g = 200 replicates × 40 sessions
(seed 20261122). R_{i,T} = (replicate count) / 40.

| T | Σ counts (STORED) | p_T = mean R (STORED/CALC) | s_d (STORED `sd_per_replicate_rate_empirical`; CALC agrees to 6 d.p.) | Zero replicates | Max per replicate | Expected gate count 8,000·p_T |
|---|---|---|---|---|---|---|
| C→E | 12 | 0.000300 | 0.0027235 | 988 | 1 | 2.4 |
| N→E | 1,001 | 0.025025 | 0.0248745 | 365 | 7 | 200.2 |
| E→N | 1,075 | 0.026875 | 0.0260103 | 339 | 5 | 215.0 |
| B→D | 394 | 0.009850 | 0.0152712 | 668 | 3 | 78.8 |
| D→B | 358 | 0.008950 | 0.0147518 | 694 | 4 | 71.6 |

Variance ratio empirical / binomial (STORED): 0.989, 1.014, 1.035, 0.956, 0.981. Max events in one session: 2 (3 of
2,837 non-zero session counts; CALC).

### 5.2 V1 (pre-specified) thresholds (CALC, EXACT given the inputs)

SE_T = s_d·√(1/1000 + 1/200) = s_d · 0.0774597. τ_T = p_T + 3·SE_T. Pass iff k_T ≤ ⌊8000·τ_T⌋.

| T | SE_T | τ_T | **Pass iff gate count k_T ≤** | Matches `review_figures.json` B4c |
|---|---|---|---|---|
| C→E | 0.00021096 | 0.00093288 | **7** | 0.0009329 ✓ |
| N→E | 0.00192678 | 0.03080533 | **246** | 0.0308053 ✓ |
| E→N | 0.00201475 | 0.03291925 | **263** | 0.0329192 ✓ |
| B→D | 0.00118290 | 0.01339871 | **107** | 0.0133987 ✓ |
| D→B | 0.00114266 | 0.01237800 | **99** | 0.0123780 ✓ |

### 5.3 V2 (two-sample) — formula only

τ_T = p_T + 3·√(s_d²/1000 + s_g²/200), with s_g from the gate run. **The numerical threshold cannot be stated before
the run** (UNRESOLVED by construction; the formula is the preregistered object). For C→E, if the gate's k events
fall in k distinct replicates (s_g² = (k/200)(1 − k/200)(1/40)²·200/199), the pass condition holds for every
k ≤ **13** and fails from k = 14 (CALC): the gate's own events widen its tolerance.

### 5.4 Approximate operating characteristics (APPROX — not validation)

Approximation: gate count k_T ~ Poisson(8,000·m·p_T), with p_T treated as known (derivation uncertainty ignored);
justified for the four common types by variance ratios ≈ 1; for C→E it is a model assumption.

| T | P(false fail \| m = 1), V1 | Nominal one-sided 3σ |
|---|---|---|
| C→E | **0.0033** | 0.00135 |
| N→E | 0.00077 | 0.00135 |
| E→N | 0.00068 | 0.00135 |
| B→D | 0.00104 | 0.00135 |
| D→B | 0.00087 | 0.00135 |

C→E power, P(fail) when the engine's true rate is m × p_T:

| m | V1 (k ≤ 7) | V2 (k ≤ 13, distinct-replicate case) |
|---|---|---|
| 2 | 0.113 | 0.0005 |
| 3 | 0.431 | 0.016 |
| 5 | 0.910 | 0.318 |
| 10 | 1.000 | 0.989 |

**Reading (for ⟦OD-6⟧ / ⟦OD-8⟧, no option selected):**
* For the four common types V1 behaves close to nominal and is practically identical to the v1.0 binomial rule with
  n = sessions (pass counts 246 / 262 / 107 / 99 under that rule, `review_figures.json`), because within-replicate
  dependence is empirically negligible for counts (variance ratios ≈ 1). B4-c makes this robustness explicit rather
  than assumed.
* For C→E, V1's false-fail probability is about 2.5 × nominal (normal approximation at 2.4 expected events), and V2
  is markedly more lenient. Neither is validated. Options are in `SUI2_V1_1_UNRESOLVED_OWNER_DECISIONS.md` ⟦OD-8⟧.

---

## 6. SYN2-10 window-variant null rows

Derived values unchanged (STORED): null VOL-UP false-confirm per session 0.0858 (w = 3), **0.0253** (w = 4),
0.0127 (w = 5); latency medians and other rows unchanged. The frozen selection result (keep w = 4) is unchanged,
because it compares derived values only.

| w | Replicate-level s.d. of R_{i,C→E}+R_{i,N→E} | B4-c V1 threshold |
|---|---|---|
| 4 | 0.0251226 (CALC from stored per-replicate counts; same draws as SYN2-9) | p 0.025325 + 3·0.0019460 = **0.031163** (k ≤ 249) |
| 3 | **UNRESOLVED** — `derive_sui2.py` main() draws `scen_null(rng, 1000, 40, w=3)` but stores pooled rates only; no per-replicate record exists | needs authorised replicate-level re-derivation, or keep v1.0 rule (⟦OD-7⟧) |
| 5 | **UNRESOLVED** — as w = 3 | as w = 3 |

Note: the w = 4 SYN2-10 null value is the stored pooled sum 0.00030 + 0.025025 = 0.025325 (the v1.0 table rounds it
to 0.0253).

---

## 7. What remains unresolved for G-3

| Item | Why unresolved | What would resolve it |
|---|---|---|
| SYN2-9 under V2 | Threshold depends on gate data by design | Owner choice of V1 (fixed numbers above) or acceptance of a formula-only G-3 entry ⟦OD-6⟧ |
| SYN2-9 C→E | Normal approximation invalid at 2.4 expected events | Owner decision ⟦OD-8⟧ |
| SYN2-10 null rows w = 3 / 5 | No stored replicate-level data | Owner decision ⟦OD-7⟧; if B4-c is extended, a separately authorised replicate-level re-derivation (seed 20261121 stream replay, as RERUN-1) |
| SYN2-12 L2, L3 | Depend on the terminal rule | ⟦OD-2⟧ |
| SYN2-14 14-disj for E→N | Depends on L3 categorisation | ⟦OD-5⟧ |
| Self-contained v1.1 derivation file | Formality only (§2 proves the values are identical) | ⟦OD-3⟧ |
