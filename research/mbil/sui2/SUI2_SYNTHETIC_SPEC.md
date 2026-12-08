# SUI-2 Synthetic Specification v1.0 (FROZEN with the specification package)

| Field | Value |
|---|---|
| Governs | The future single SUI-2 synthetic gate run (**not authorised**) |
| Definitions | `SUI2_PREREGISTRATION.md` v1.0 |
| Derived expectations | `out_derivations_v2/sui2_derivations.json`, produced by `derive_sui2.py` (seed 20261121; 4,000 replicates per scenario; null 1,000 × 40 sessions; estimator 2,000 per offset). Engine-independent derivation model of the frozen rules on the frozen SUI-1 generator. Isolation violations: 0 |
| Superseded derivation | `out_derivations/sui2_derivations.json` (run 1, directional C = 6). Preserved. It motivated owner decisions S-1 and S-2 |
| Gate seed | 20261122. Gate replicates n_gate = 1,000 per scenario; null 200 × 40 sessions |
| Generator | Frozen SUI-1 generator, unchanged. Each scenario session is preceded by ≥ 20 null baseline sessions (the SUI-1 25 warm-up sessions satisfy this) |

## 1. Threshold rule (frozen)

| Gate kind | Rule |
|---|---|
| "≥" gates | Pass iff observed ≥ p − 3·√(p̃(1 − p̃)·(1/n_gate + 1/n_deriv)) |
| "≤" gates | Pass iff observed ≤ p + 3·√(p̃(1 − p̃)·(1/n_gate + 1/n_deriv)) |
| Deterministic gates | Must hold in 100% of cases |

**Notation:**
* p is the derived value.
* n_gate is the realised gate denominator; n_deriv is the derivation denominator.
* p̃ = min(max(p, 0.005), 0.995), so values near 0 or 1 keep a non-zero tolerance.

The gates therefore test agreement between the future engine and this independent derivation, within combined sampling
error.

## 2. Gates and derived expectations

| ID | Scenario (per-bar v; drift in σ_bar per bar) | Statistic | Derived p (n_deriv) | Kind |
|---|---|---|---|---|
| **SYN2-1** C→E onset | v = 0.5 on b0–5, v = 3 on b6–12 | (a) cv₅ = contracting | 0.9648 (4,000) | ≥ |
| | | (b) first VOL-UP candidate is C→E at t₁ = 6 | 0.9570 (4,000) | ≥ |
| | | (c) that candidate CONFIRMED | 0.9953 (4,000) | ≥ |
| **SYN2-2** N→E onset | v = 1 on b0–5, v = 3 on b6–12 | (a) first VOL-UP candidate with t₁ ≥ 6 is N→E at t₁ = 6 | 0.8668 (4,000) | ≥ |
| | | (b) CONFIRMED \| (a) | 0.9994 (3,467) | ≥ |
| | | (c) every C→E candidate has its source (§4.2) | 100% | deterministic |
| **SYN2-3** Compression → normalisation | v = 0.5 on b0–5, 5 on b6, 1 on b7–12 | (a) C→E candidate at t₁ = 6 | 0.9628 (4,000) | ≥ |
| | | (b) NORMALISED \| (a) | 0.9089 (3,851) | ≥ |
| | | (c) CONFIRMED \| (a) | 0.0452 (3,851) | ≤ |
| | | (FAILED_REVERTED \| (a): 0.0460, reported) | — | — |
| **SYN2-4** Expansion → normalisation | v = 3 on b0–6, 1 on b7–12 | (a) E→N candidate with t₁ ∈ [7, 10] (conditional on cv₆ = expanding: rate 1.000) | 0.9880 (4,000) | ≥ |
| | | (b) CONFIRMED_NEUTRAL or CONFIRMED_CONTRACTED | 0.9903 (4,000) | ≥ |
| **SYN2-5** Clustered expansion | v = 3 on b0–12 | Every VOL-UP trigger with cv_{b−1} = expanding and no open VOL-UP candidate has disposition IN_TARGET_STATE | 100% | deterministic |
| **SYN2-6** Directional → balance | Drift +1.5 on b0–6, 0 on b7–12 | Conditional set: cd₆ = directional_up (rate 0.904) | — | — |
| | | (a) D→B candidate with t₁ ∈ [7, 9] (resolvable) | 0.6801 (3,617) | ≥ |
| | | (b) CONFIRMED (balanced) + NORMALISED \| (a) | 0.7605 (2,460) | ≥ |
| | | (c) REVERSED \| (a) | 0.0004 (2,460) | ≤ |
| | | (Reported: NORMALISED 0.583, CONFIRMED 0.178, FAILED_RESUMED 0.239; trigger class OPPOSITE_MOVE 0.021) | — | — |
| **SYN2-7** Directional reversal | Drift +1.5 on b0–6, −1.5 on b7–12 | Conditional set: cd₆ = directional_up (rate 0.918) | — | — |
| | | (a) D→B candidate with t₁ ∈ [7, 9] | 0.9978 (3,670) | ≥ |
| | | (b) REVERSED \| (a) | 0.0797 (3,662) | ≥ |
| | | (c) trigger class OPPOSITE_MOVE \| (a) | 0.2354 (3,662) | ≥ |
| | | (d) REVERSED and OPPOSITE_MOVE are recorded as separate fields, never as NORMALISED | 100% | deterministic |
| **SYN2-8** B→D onset | Drift 0 on b0–7, +1.5 on b8–12 | Conditional set: B→D source holds at b = 8 and no DIR-ON candidate open at 8 (rate 0.2915) | — | — |
| | | (a) first B→D candidate with t₁ ∈ [8, 9] | 0.5806 (1,166) | ≥ |
| | | (b) CONFIRMED | 0.6672 (1,166) | ≥ |
| | | (c) sign +1 \| CONFIRMED | 1.000 (778) | ≥ |
| **SYN2-9** Null | v = 1, μ = 0; 40 sessions | Confirmed per session, each type: C→E 0.00030; N→E 0.02503; E→N 0.02688; B→D 0.00985; D→B 0.00895 (40,000 sessions) | — | ≤ (each) |
| **SYN2-10** Window variants (synthetic only) | The SYN2-1, SYN2-9 and spike (v = 0.5, b7 = 5) scenarios at w = 3 / 4 / 5 | Derived values in the table below | — | — |
| | | Engine values must agree: latency medians exactly; rates by the "≤" / "≥" rule with the derived value | — | ≥ / ≤ / exact |
| **SYN2-11** Late session | Onsets at b10 (VOL) and b10 (DIR) | Every candidate with t₁ + 3 > 12 is flagged LATE; every unresolved LATE candidate ends CENSORED_SESSION_END at b12; resolvable metrics exclude LATE | 100% | deterministic |
| **SYN2-12** Data quality and early close | Session 25 with an early close after b6 (minutes ≥ 210 missing), and one bar with exactly 15 and one with exactly 16 imputed minutes | (i) post-close bars invalid; (ii) the 16-minute bar invalid, the 15-minute bar valid with LOW_QUALITY; (iii) no window containing an imputed minute yields contracting / neutral / balanced / intermediate; (iv) no D→B trigger on imputed bars; (v) baselines use zero-imputed bars only; (vi) no state window crosses a session boundary; (vii) leading-gap bar invalid | 100% | deterministic |
| **SYN2-13** Onset estimator (prereg §6) | Known onset at bar 3 of the 2nd session (vol: v 1 → 3; dir: drift 0 → 1.5); signal at t₁ = onset + δ | Volatility: ACCURATE share at δ = 0 / 1 / 2 | 0.941 / 0.972 / 0.939 (2,000 each) | ≥ |
| | | Volatility: EARLY at δ = −2 / −1 | 0.956 / 0.924 | ≥ |
| | | Volatility: ACCURATE at δ = −2 / −1 | 0.015 / 0.060 | ≤ |
| | | Volatility: LATE at δ = 3 / 4 / 5 | 0.933 / 0.976 / 0.974 | ≥ |
| | | Volatility: interval coverage | 0.969–0.983 | ≥ (each δ) |
| | | Mapping d < 0 → EARLY, never ACCURATE | 100% | deterministic |
| | | Direction: all class shares | Reported (diagnostic, owner decision S-2) | — |
| **SYN2-14** Lifecycle completeness | All scenarios | prereg §4 invariants: one SIGNAL per trigger per family; exactly one terminal per candidate; disjoint classes; ≤ 1 open per family; censoring only at b12; post-terminal events only after CONFIRMED, once each | 100% | deterministic |
| **SYN2-15** Causality and leakage | SYN2-1 / -6 / -8 scenarios | Truncation at every evaluation: 0 mismatches. Mutation with retro rows (including cross-session estimator windows) and injected outcomes: identical content hash. AST allow-list clean | 100% | deterministic |
| **SYN2-16** M8 v2 computability | 80 sessions, every 13th an early close (7 valid bars) | Governed label computable for 405 of 750 evaluation-set evaluations (≥ 600 contiguous zero-imputed valid bars) | Exact | deterministic |
| **SYN2-R** Regression of SUI-1 invariants | Constructed sequences (v1.2 SYN-6 c′) | Exact confirmed outputs (6 / 6) | 100% | deterministic |

**Window-variant derived values (SYN2-10):**

| w | Median C→E latency | C→E confirmed | Null VOL-UP false-confirm per session | Spike confirm |
|---|---|---|---|---|
| 3 | 2 | 0.998 | 0.0858 | 0 |
| **4** | **2** | **0.995** | **0.0253** | **0** |
| 5 | 3 | 0.984 | 0.0127 | 0 |

**Frozen selection rule result: keep w = 4.**
* w = 3 fails the false-confirm condition.
* w = 5 fails the latency condition.

**The stochastic SUI-1 gates (SYN-1…SYN-5, SYN-7) are superseded** by SYN2-1…SYN2-9, because SUI-2 state is
session-local (Decision 5) and those SUI-1 expectations assumed cross-session windows.

## 3. Assumptions and limitations

1. **Shared authorship.** The derivation model and the future engine implement the same frozen text. A misreading
   shared by both would not be caught by agreement gates. Mitigations: owner review of the frozen text; deterministic
   invariant gates; hand-constructed unit tests at implementation.
2. **Gate scope.** The derivation uses the exact frozen generator (minute level) with fresh baselines per replicate.
   Multi-session null scenarios use rolling baselines. Gate values are expected to match within sampling error only
   for the same scenario definitions.
3. **Prior knowledge.** Some scenarios resemble SUI-1 scenarios whose results were known (compression → expansion,
   spike, directional onset). All values here were derived fresh under SUI-2 semantics. The SUI-1 SYN-4 disclosure
   precedent applies: these are not blind derivations of novel scenarios.
4. **The directional onset estimator is weak by derivation.** At δ = 0 it is 41% ACCURATE and 41% AMBIGUOUS, so G4
   is diagnostic-only for B→D / D→B (owner decision S-2).
5. **Directional types may remain evidence-limited on real data.** They can only trigger at b ≥ 7–8 under
   session-local state, and resolvable candidates need t₁ ≤ 9.
6. **SYN2-6 and SYN2-7 show that, with a 3-bar window, most directional exits are NORMALISED or FAILED_RESUMED rather
   than confirmed balance or reversal.** This is a property of the frozen definitions, recorded before any
   implementation.
