# SUI-2 v1.0 Specification Integrity Audit

| Field | Value |
|---|---|
| Date | 2026-11-19 |
| Scope | Read-only audit of the frozen SUI-2 v1.0 package (`research/mbil/FREEZE_RECORD_SUI2_SPEC.json`) |
| Changes to frozen files | **None.** This file and `edge_imputation_check.py` are new, and are not part of the frozen package |
| Data / cost | No market data, no historical evaluation, no downloads, no engine code. £0. The one check that was run uses the frozen SUI-1 synthetic generator and loader only |
| Status | **Findings presented. No revision is proposed. Awaiting the owner's decision** |

References: **P** = `sui2/SUI2_PREREGISTRATION.md` v1.0; **SS** = `sui2/SUI2_SYNTHETIC_SPEC.md` v1.0;
**FR** = `sui2/SUI2_SPEC_FREEZE_REPORT.md`; **DV** = `sui2/derive_sui2.py`.

## Summary

| Area | Verdict | Main reason |
|---|---|---|
| 1 Imputation asymmetry | **FAIL** | P §2 (line 40) says flat-filled minutes "can only shrink a bar's range and its return magnitude". This is false when a bar's first minutes are imputed (counterexample E3). Separately, how invalid bars enter the confirmation sequence is unresolved |
| 2 Directional reversal | **PASS** | The units, the boundaries and the separation of REVERSED, OPPOSITE_MOVE and NORMALISED are exact |
| 3 Confirmation lifecycle | **UNRESOLVED** | N→E's post-terminal return to neutral is recorded in two categories the spec calls "never combined". It is not defined whether invalid bars count as evaluations. Some events are omitted. C and w are unambiguous |
| 4 Null false confirmations | **PASS, with one ambiguity to settle** | The values are predeclared and were not tuned. n_gate is ambiguous for the per-session null rates, and the threshold differs about 2× between the two readings |
| 5 Synthetic expectations | **PASS, with notes** | Agreement framing and limitations are stated. There is no per-value "not market evidence" label. Several gates hold by construction |
| 6 Causal isolation | **UNRESOLVED** | Boundaries, availability, look-backs, M8 history and exclusions pass. Invalid-bar semantics and the timing of stability within an evaluation are undefined |
| 7 Reproducibility | **PASS** | All frozen hashes match. SUI-1 v1.2 is unchanged and the D2 verdict INSUFFICIENT_EVIDENCE is preserved |

**Not yet precise enough for an independent implementation.** Four items need an owner decision first: B1–B4 in the
last section.

## Area 1 — Imputation asymmetry: FAIL

**Frozen rule (P §2, lines 27 and 40–50):**
* An imputed minute is flat at the last observed close.
* An imputation-touched window may give only `expanding` / `directional_*` or `insufficient_data`.
* D→B is not evaluated on imputed bars.
* Baselines use bars with zero imputed minutes.

The stated justification is that flat fills "can only shrink" range and return.

**Edge cases (frozen loader `sui1/bars30.py` line 38: O = first minute's O, H = max, L = min, C = last C):**

| # | Case | Effect on ρ_b, r_b | Can it create a prohibited class? |
|---|---|---|---|
| E1 | Trailing imputed minutes in bar b | Fill = last in-bar observed close. H and L are unchanged and C equals the last observed close | No |
| E2 | Internal imputed minutes | Fill = an in-bar observed close, inside [L, H] | No |
| **E3** | **The first k ≤ 15 minutes of bar b ≥ 1 are imputed** | Fill = the **previous bar's** last observed close. It becomes O_b and can lie outside the bar's observed range, so **range and return can grow** | Inflates ρ_b and r_b. This feeds the C→E / N→E trigger (ρ_b ≥ 1.50, no imputation condition, P §4.2), the B→D trigger (\|F_b\| ≥ 2.0, no imputation condition), and the "expanding" / "directional" raw values that P §2 deliberately allows |
| E4 | All minutes of a bar imputed | Missing bar, invalid | No |
| E5 | 16 imputed minutes / exactly 15 | Invalid / valid with LOW_QUALITY (SYN2-12 ii) | No |
| E6 | Contraction or neutral in a touched window | raw vol ∈ {expanding, insufficient} only | No. cv can still be `contracting` by carry-over from untouched bars. That is pre-existing evidence, not created by imputation |
| E7 | Balanced or intermediate in a touched window | raw dir ∈ {directional, insufficient} only. D→B is excluded on imputed bars | No |
| E8 | E→N trigger or confirmation | Both need non-expanding raw values, so they need untouched windows. Imputation can only block them (→ CENSORED_DATA) | No |
| E9 | ρ = 0 bar (genuinely flat observed bar, or flat because of imputation) | An observed flat bar is real. A flat bar from imputation sits in a touched window, so its raw value is insufficient | No. Estimator: NA_INCOMPLETE (P §6) |

**E3 counterexample.** `sui2_audit/edge_imputation_check.py` uses the frozen generator and loader. Bar 2's first 5
minutes are missing while the level moves +0.5%:

| Quantity | Observed minutes only | Frozen loader |
|---|---|---|
| ln(H/L) | 0.00411 | 0.00655 (+59%) |
| r | 0.00232 | 0.00602 |

**Interpretation.**
* No price is fabricated: the added range equals a real move between two observed prices.
* But that move is moved from "between bars" into bar b's range and return. So the premise in P §2 line 40 is false.
* The asymmetry rule's claim (imputation cannot add expansion or direction evidence) does not hold for E3.
* Whether E3 inflates relative to the *true* complete bar depends on why the minutes are missing:
  * a data outage on a continuous market: probably no inflation;
  * no trading: inflation.
* How often E3 occurs on real data is **unknown**. Measuring it needs data access, which is not authorised.
* The loader is shared with SUI-1. **The SUI-1 v1.2 freeze and the D2 verdict are not reopened.**

**Separate ambiguity (also Area 6).**
* P §2 line 29 says an invalid bar contributes "no … confirmation step".
* P §3 lines 75–77 define confirmed_b at every b.
* It is not defined whether an invalid evaluation is:
  * **skipped**: persistence compares raw_{b+1} with raw_{b−1}, and confirmed_b is undefined; or
  * evaluated as **raw = insufficient_data**: what SUI-1 and DV (`confirm`, line 76) effectively do.

The two readings diverge. Example: expanding, then an invalid bar, then touched windows. confirmed becomes insufficient
one evaluation later under the skip reading. That can turn a CONFIRMED outcome at t₁ + C into CENSORED_DATA, or the
reverse. DV contains no invalid bars, so the derivation does not pin this.

## Area 2 — Directional reversal: PASS

| Item | Exact definition (P §3, §4.2, §4.3) |
|---|---|
| Statistic | F_b = (r_{b−1} + r_b) ÷ √(σ²_{b−1} + σ²_b). r is the within-bar log return, and σ is the baseline slot s.d. of r (ddof 1, zero-imputed baseline bars). Unit: standard deviations of a 2-bar within-bar return under the baseline |
| Opposite-move threshold | s·F_b ≤ −2.0 → OPPOSITE_MOVE. −2.0 < s·F_b ≤ 0 → NO_CONTINUATION. s·F_b > 0 → continuation (no trigger). F undefined, or imputation on b−1 or b → not evaluated |
| Boundaries | s·F = 0 → NO_CONTINUATION. s·F = −2.0 → OPPOSITE_MOVE (≤) |
| REVERSED | A terminal: cd = directional −s at t₁ + 3. Based on **D** (6-bar, ±2.0), not F |
| Separation | OPPOSITE_MOVE is a trigger class. REVERSED is an outcome. NORMALISED (cd = intermediate) is a third outcome. None is merged (P §4.2 lines 121–122; SS SYN2-7 d) |
| No double counting | s·F ≤ −2 also satisfies \|F\| ≥ 2 for B→D. But cd_{b−1} is directional, so the B→D source fails (NO_SOURCE) |

**Note.** Two different "2.0" thresholds apply: F for the trigger class, D for REVERSED. The spec names them
distinctly. REVERSED is decided only at window end, which explains its low derived rate (SYN2-7 b: 0.080).

## Area 3 — Confirmation lifecycle: UNRESOLVED

**Clear (P §4.1–§4.3):**
* triggers, families and the ≤ 1 open candidate rule;
* the processing order: decisions → triggers → post-terminal → censor at b = 12;
* CONFIRMED in [t₁+1, t₁+C];
* the outcome table at t₁ + C;
* LATE = t₁ + C > 12;
* censoring only at b = 12.

C (decision window, 3 evaluations) and w (S smoothing, 4 bars) are distinct named parameters (P §3 line 86, §4.3
heading). PASS on that point.

**Findings:**

| # | Finding | Reference | Severity |
|---|---|---|---|
| L1 | **N→E double record.** N→E's source value is `neutral`. A confirmed N→E whose cv returns to neutral fires both REVERTED_AFTER_CONFIRMATION and NORMALISED_AFTER_CONFIRMATION. DV does the same (lines 185–190). The category table says Reversion and Normalisation are "never combined" | P §4.3 lines 160–175 | Contradiction. Owner decision |
| L2 | Whether an invalid bar counts as an evaluation for t₁ + C and for "first b" is undefined (see Area 1) | P §2, §4.3 | Blocking |
| L3 | CONFIRMED E→N is listed under both "Confirmed transition" and "Normalisation". M3 (NORMALISED ÷ …) is then 0 for E→N by definition | P §4.3 category table; §5 M3 | Reporting ambiguity |
| L4 | No post-terminal event exists for D→B → intermediate, or for B→D / D→B → opposite direction after confirmation. This is omission, not contradiction | P §4.3 | Note |
| L5 | NO_SOURCE row says "contracting without source". That is impossible, because j = b−1 contracting is always a source. The only real NO_SOURCE cases are b = 0, or cv_{b−1} = insufficient with no earlier contracting | P §4.2 line 115 | Wording |
| L6 | The design docs still say C = 6 for directional types. P §10 and FR §1 state that the v1.0 preregistration governs | `SUI2_ARCHITECTURE.md` §4.3, `SUI2_SYNTHETIC_TEST_DESIGN.md`, `SUI2_PREREGISTRATION_DRAFT.md` | Note (precedence clause covers it) |

## Area 4 — Null false confirmations: PASS, with one ambiguity to settle

**What passes:**
* Null = the frozen generator with v = 1, μ = 0, 40-session runs and rolling baselines (SS SYN2-9).
* Derivation: 1,000 × 40 = 40,000 sessions. Gate: 200 × 40 sessions, seed 20261122.
* Criterion: each type ≤ p + 3·√(p̃(1−p̃)(1/n_gate + 1/n_deriv)) (SS §1).
* These are predeclared derived values. No threshold was chosen against historical performance.

**N1 — n_gate for per-session rates is ambiguous.** "Realised gate denominator" could mean sessions or replicates:

| Type | p | Pass threshold, n = sessions (8,000 / 40,000) | Pass threshold, n = replicates (200 / 1,000) |
|---|---|---|---|
| C→E | 0.0003 | 0.0029 | 0.0167 |
| N→E | 0.0250 | 0.0308 | 0.0613 |
| E→N | 0.0269 | 0.0328 | 0.0645 |
| B→D | 0.0099 | 0.0135 | 0.0328 |
| D→B | 0.0090 | 0.0124 | 0.0308 |

**N2 — the SE formula is approximate for these statistics.** The binomial-style SE is applied to a count per session,
which can exceed 1. Sessions in a run are also dependent through rolling baselines. The two effects pull opposite ways
on the effective sample size. The approximation is a-priori and was not tuned. The p̃ clamp (0.005) makes the C→E
tolerance about 10× p.

## Area 5 — Synthetic expectations: PASS, with notes

**What passes:**
* SS §1 frames every gate as agreement with an engine-independent derivation "within combined sampling error".
* SS §3 lists the limitations: shared authorship, scope, prior knowledge, weak directional estimator, evidence limits.
* FR §5 restates them.

**Note.** No per-value label says "synthetic specification expectation, not market performance evidence". The meaning is
clear from SS §1 and §3, but the explicit label is absent.

**Guaranteed or near-guaranteed by construction:**

| Gate | Why |
|---|---|
| SYN2-2 c, 5, 7 d, 11, 12, 14, 15, 16, R; 13 "d < 0 never ACCURATE" | Deterministic invariants of the rules |
| SYN2-4 conditional rate 1.000; 7 a 0.998; 2 b 0.9994; 8 c 1.000; 1 c 0.995; 6 c 0.0004 | Near-certain under the scenario design. They test plumbing, not discrimination |
| SYN2-10 window selection | The outcome (keep w = 4) is fixed before implementation. The gate checks agreement only |
| All agreement gates | The same author wrote the derivation and the engine, so a shared misreading cannot be caught (SS §3.1). L1 above is an example: DV reproduces the double record, so an engine that does the same would pass |

## Area 6 — Causal isolation: UNRESOLVED

| Item | Reference | Result |
|---|---|---|
| Session boundaries | P §3 Decision 5: S, D, F, confirmation and look-back within the session; confirmed_0 = insufficient every session | PASS |
| Source look-back | P §4.2: [max(0, b−13), b−1], indices within the session | PASS |
| Availability | Inputs at ≤ b; truncation test SYN2-15 | PASS |
| Smoothing / confirmation | Windows within the session; all bars valid | PASS, except the invalid-bar semantics (Area 1) |
| Baselines | 20 prior included sessions; inclusion is post-hoc but uses earlier sessions only. The current session's short status affects only the metric set | PASS |
| Retrospective estimator | [t₁−8, t₁+4] may cross sessions. Retrospective only; mutation test SYN2-15 | PASS |
| M8 history | Contiguous zero-imputed valid bars ≤ b, ignoring sessions; 600-bar warm-up; independent data-quality control (P §7) | PASS |
| Data-quality exclusions | P §2 conditions 1–5; SYN2-12 | PASS for validity. **Open:** invalid-bar confirmation (Area 1) and E3 |
| **Stability** | P §7 projects "per ADR-MBIL-001 v1.1 §2". The projection maps `transitioning` → transition (`sui1/d2.py` line 269). The ADR v1.1 field table says "from open candidates as of the evaluation", and the leakage audit A-3 (design package) says "any family on the dimension". **Not defined:** where in P §4.3's processing order it is read (a candidate opened at b, or terminated at b) | Ambiguity. Affects M8 only (diagnostic) |

## Area 7 — Reproducibility: PASS

| Check | Result |
|---|---|
| `FREEZE_RECORD_SUI2_SPEC.json` | 12 / 12 files match |
| `FREEZE_RECORD_SUI1_V1_2.json` | 7 / 7 |
| `FREEZE_RECORD_GMI1_D1_CODE.json` | 16 / 16 |
| `FREEZE_RECORD_SUI1_D2_CODE.json` | 5 / 5 |
| `FREEZE_RECORD_SUI1_PREREG_v1_1.json` | 13 / 13 |
| `sui1/out_d2/d2_results.json` | Verdict INSUFFICIENT_EVIDENCE. Committed once (55b09b2) and unchanged |

**Minor reference inconsistency.** P §8 line 291 cites `out_derivations/sui2_derivations.json` (run 1, superseded).
SS line 7, FR §1 and the freeze record cite `out_derivations_v2/` as governing. Not fixed: the file is frozen.

## Independent-implementation sufficiency and open decisions

**Verdict: NOT YET SUFFICIENT.** These items would let two independent implementations diverge, or rest on a false
premise:

| # | Item | Needs |
|---|---|---|
| **B1** | E3: imputation at the start of a bar can inflate ρ and r. The P §2 premise is false | An owner decision on whether this needs a revision, and in what form |
| **B2** | Invalid bars in the confirmation sequence and in the evaluation count | An owner decision on the skip vs insufficient reading |
| **B3** | N→E post-confirmation return to neutral: one record, two categories | An owner decision on the categorisation |
| **B4** | n_gate for per-session null rates (sessions vs replicates) | An owner decision |

**Non-blocking:**
* stability timing (M8 only);
* the P §8 reference to run 1;
* E→N category overlap and M3;
* omitted post-terminal events;
* NO_SOURCE wording;
* C = 6 in the design docs;
* the missing explicit "not market evidence" labels.

Per the instruction, **no revision is proposed here**. Any change would follow A3-style governance:
* a new frozen version;
* derivations re-run where a definition changes;
* owner approval;
* completed before any implementation or data load.

**Stopped. Awaiting review.**
