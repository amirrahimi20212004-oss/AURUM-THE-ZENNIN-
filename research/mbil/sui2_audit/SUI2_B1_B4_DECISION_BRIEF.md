# SUI-2 v1.0: Outstanding Decisions B1–B4 (Decision Brief; HOLD)

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Authority | Owner decision AR-3: "HOLD. Return the exact wording of all four outstanding decisions, their implications and the alternatives available. Do not infer my decisions." |
| Status | **For owner decision. No alternative is selected or recommended here.** No frozen SUI-2 file changed |
| Sources | Audit: `research/mbil/sui2_audit/SUI2_SPEC_INTEGRITY_AUDIT.md` (commit `655cd15`), its last section<br>Prereg: P = `research/mbil/sui2/SUI2_PREREGISTRATION.md` v1.0<br>Synthetic spec: SS = `research/mbil/sui2/SUI2_SYNTHETIC_SPEC.md` v1.0<br>Derivation: DV = `research/mbil/sui2/derive_sui2.py` |
| Revision governance | Whatever is chosen, a change to a frozen definition means a **new SUI-2 version (v1.1)**, with its own freeze record, re-derived expectations where a definition changes, and owner approval before any implementation (the A3 precedent). v1.0 stays preserved |

## B1 — Imputation at the start of a bar

**Exact open item (audit):** "E3: imputation at the start of a bar can inflate ρ and r. The P §2 premise is false.
Needs: an owner decision on whether this needs a revision, and in what form."

**Frozen text at issue:**
* P §2, line 40: "Flat-filled minutes can only shrink a bar's range and its return magnitude."
* P §2, line 27: an imputed minute is flat-filled with "O = H = L = C = last observed close".

**Evidence.** In the synthetic counterexample (`sui2_audit/edge_imputation_check.py`), bar 2's first 5 minutes are
imputed:

| Quantity | Observed minutes only | With flat fill |
|---|---|---|
| ln(H/L) | 0.00411 | 0.00655 |
| r | 0.00232 | 0.00602 |

The fill takes the *previous bar's* close.

**Implications:**
* Expansion and directional raw values, plus the C→E / N→E (ρ_b ≥ 1.50) and B→D (\|F_b\| ≥ 2.0) triggers, can partly
  reflect a gap between two genuinely observed prices that has been moved into bar b.
* How often this happens on real data is unknown; measuring it needs data access.
* The SUI-1 loader is shared. **SUI-1 v1.2 and its D2 verdict are not reopened by this item.**

**Alternatives:**

| Option | Definition change | Consequence |
|---|---|---|
| B1-a | None. Issue v1.1 correcting the premise text only, and disclose E3 as a known property | Rules unchanged; derivations unchanged; E3-affected expansion / direction evidence is accepted |
| B1-b | A bar whose **first** minute(s) are imputed is treated as imputation-touched for **all** raw values (insufficient, including expanding / directional) and as not triggering | Removes E3. Expansion evidence is lost on such bars. Needs new SYN2-12 deterministic expectations; stochastic derivations unaffected (DV has no imputation) |
| B1-c | A bar with leading in-bar imputation is **invalid** | Simplest. More CENSORED_DATA; affects validity counts |
| B1-d | SUI-2-specific bar construction: O_b = the first *observed* minute's open (imputed minutes excluded from O / H / L) | Removes E3 at the source, but replaces the shared frozen loader semantics for SUI-2 (a new bar-builder version) |
| B1-e | All imputation-touched windows give insufficient for every value (full symmetry) | Most conservative; the largest evidence loss |

## B2 — Invalid bars in the confirmation sequence and evaluation count

**Exact open item (audit):** "Invalid bars in the confirmation sequence and in the evaluation count. Needs: an owner
decision on the skip vs insufficient reading."

**Frozen text at issue:**
* P §2, line 29: an invalid bar contributes "nothing: no ρ, r, S, D, F, trigger, baseline value or confirmation step".
* P §3, lines 75–77: "confirmed_b = raw_b if raw_b = raw_{b−1}, else confirmed_{b−1}" for every b ≥ 1.
* P §4.3: CONFIRMED "at the first b ∈ [t₁+1, t₁+C]"; the outcome is decided at b = t₁ + C.

**Implications.**
* The readings diverge. For example, expanding is followed by an invalid bar and then touched windows; confirmed
  becomes insufficient one evaluation later under "skip". That can flip a CONFIRMED / CENSORED_DATA outcome.
* DV contains no invalid bars, so the derived stochastic expectations do not depend on the choice. The SYN2-12
  deterministic expectations do.

**Alternatives:**

| Option | Confirmation at an invalid bar b | Counts toward t₁ + C? |
|---|---|---|
| B2-a "insufficient" (SUI-1 and DV practice) | raw_b = insufficient_data; normal persistence rule | Yes (a clock-time window) |
| B2-b "skip" | b is skipped: no raw_b. Persistence compares the next valid raw with the last valid raw. confirmed_b is undefined (reported as insufficient_data) | No. The window extends over valid evaluations, capped by b = 12 |
| B2-c "hybrid" | No raw_b. confirmed_b = confirmed_{b−1} (carried). The next valid raw compares with the last valid raw | Yes (clock time) |

**Each option also needs a rule for a decision evaluation t₁ + C that falls on an invalid bar.** For example: decide
from the carried confirmed value, or end CENSORED_DATA.

## B3 — N→E post-confirmation return to neutral

**Exact open item (audit):** "N→E post-confirmation return to neutral: one record, two categories. Needs: an owner
decision on the categorisation."

**Frozen text at issue (P §4.3, lines 160–175):**
* REVERTED_AFTER_CONFIRMATION fires when "the confirmed value returns to the source value … N→E: neutral".
* NORMALISED_AFTER_CONFIRMATION fires when "C→E / N→E: cv becomes neutral".
* The category table lists Normalisation and Reversion after confirmation as distinct categories, "never combined".
* DV emits both for N→E (lines 185–190).

**Implications.**
* Today one state change produces two records in categories declared disjoint.
* M6 (post-terminal shares) would double-count N→E. An engine copying DV would pass the agreement gates while
  reproducing the contradiction.

**Alternatives:**

| Option | Rule |
|---|---|
| B3-a | N→E return to neutral is **REVERTED_AFTER_CONFIRMATION only** (the source-return rule takes precedence) |
| B3-b | It is **NORMALISED_AFTER_CONFIRMATION only** |
| B3-c | Both are kept, the "never combined" clause is amended for this case, and metrics count it once with a declared precedence |
| B3-d | A new distinct event (for example RETURNED_TO_NEUTRAL_SOURCE) for N→E only |

**Any option requires a DV update and a re-check of SYN2-14.**

## B4 — n_gate for per-session null rates

**Exact open item (audit):** "n_gate for per-session null rates (sessions vs replicates). Needs: an owner decision."

**Frozen text at issue:**
* SS §1: "n_gate is the realised gate denominator; n_deriv is the derivation denominator".
* SS SYN2-9: per-session confirmed rates; derivation 1,000 × 40 = 40,000 sessions; gate 200 × 40 = 8,000 sessions.

**Implications (pass thresholds, audit §4):**

| Type | n = sessions | n = replicates |
|---|---|---|
| C→E | 0.0029 | 0.0167 |
| N→E | 0.0308 | 0.0613 |
| E→N | 0.0328 | 0.0645 |
| B→D | 0.0135 | 0.0328 |
| D→B | 0.0124 | 0.0308 |

**Alternatives:**

| Option | Rule |
|---|---|
| B4-a | n = sessions (8,000 / 40,000). The stricter thresholds above |
| B4-b | n = replicates (200 / 1,000). The looser thresholds |
| B4-c | Replace the binomial-form SE for these gates with an empirical replicate-level SE: the SD of per-replicate rates ÷ √n, for both gate and derivation, keeping the 3-SE rule. **This changes the frozen rule**, so it needs v1.1 |

## Dependencies and isolation from ACI / OIMSI / EID-01

| Item | Affects | ACI / OIMSI / EID work meanwhile |
|---|---|---|
| B1, B2, B3 | Any SUI-2 implementation; intraday MSE state | **Independent.** ACI, OIMSI and EID use **session-level states** (`mr1/conditions.py`) or no state where a state is needed. No ACI code imports SUI-2. The ACI fact store has its own validity and quality semantics |
| B4 | The SUI-2 synthetic gate run only | Independent |

No ACI, OIMSI or EID artefact embeds any B1–B4 reading.
