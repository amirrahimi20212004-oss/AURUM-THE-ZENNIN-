# SUI-2 Synthetic Test Design (DESIGN ONLY)

| Field | Value |
|---|---|
| Status | Design for review. No generator run, no expectation computed, nothing implemented |
| Generator | SUI-1 §4.1 generator, unchanged (σ, slot multipliers, 6 sub-steps, tick 0.25, 25 warm-up sessions). Added only: per-bar v / μ schedules and synthetic early-close sessions |
| Seeds | Gate seed and derivation seed to be fixed at freeze. **They must differ from each other and from all SUI-1 seeds** (20261119, 20261120) |
| Expectations | **Every threshold marked DERIVE is computed before any gate run**, by a generator-level calculation independent of the SUI-2 engine (the v1.2 practice). Deterministic invariants are stated exactly |
| Disclosure rule | Any value already known from SUI-1 runs is declared as known when the expectation is written (the SYN-4 precedent) |

## 1. Regression gates (carried over)

SUI-1 SYN-1…SYN-10 (v1.2 versions), re-run on the SUI-2 engine for **type C→E and B→D only**, with expected results
identical to v1.2 except where SUI-2 rules change the statistic:
* the outcome label NORMALISED replaces part of FAILED_OTHER;
* the VOL-UP family precedence applies.

Each changed expectation is listed and justified at freeze.

## 2. New gates

| ID | Scenario | Checks (expected) | Purpose |
|---|---|---|---|
| **SYN-S2-1** N→E onset | v = 1 on bars 0–5, v = 3 on bars 6–12 (no compression) | (a) the first VOL-UP candidate at t₁ = 6 is **N→E** (not C→E): share ≥ DERIVE; (b) CONFIRMED by t₁ + 3: share ≥ DERIVE; (c) no C→E candidate unless the C→E source holds (**deterministic, 100%**) | New route; precedence |
| **SYN-S2-2** Compression → normalisation | v = 0.5 on 0–5; a single spike v = 5 at 6; v = 1 on 7–12 | Candidate C→E at 6: share ≥ DERIVE; terminal ∈ {NORMALISED, FAILED_REVERTED}: CONFIRMED share ≤ DERIVE (bound from the low-bar exceedance probability, v1.2 method); NORMALISED share reported | Normalisation as a distinct outcome |
| **SYN-S2-3** Expansion → normalisation | v = 3 on 0–6; v = 1 on 7–12 | E→N candidate at the first evaluation after bar 7 with S < 1.5: t₁ ∈ [8, 10] share ≥ DERIVE; CONFIRMED_NEUTRAL share ≥ DERIVE | New type T3 |
| **SYN-S2-4** Clustered expansion | v = 3 throughout the scenario session | Every trigger while confirmed `expanding` has disposition **IN_TARGET_STATE** (**100%**); VOL-UP candidates only before expanding is confirmed | Explains the D2 no-source mass |
| **SYN-S2-5** Directional → balanced | Drift 1.5 σ_bar per bar on 0–6, then μ = 0 on 7–12 | D→B candidate: t₁ ≥ 7 share ≥ DERIVE; CONFIRMED (balanced) or NORMALISED (intermediate) by t₁ + 6; shares DERIVE | New type T5 |
| **SYN-S2-6** Directional reversal | Drift +1.5 σ_bar on 0–6, −1.5 σ_bar on 7–12 | D→B candidate outcome REVERSED share ≥ DERIVE; B→D with the opposite sign only via the DIR-ON source rules (**deterministic check**) | Reversal ≠ balance |
| **SYN-S2-7** Late-session onset | SYN-1-type onset at bar 10 (VOL) / bar 8 (DIR) | LATE flag set on every candidate with t₁ + C > 12 (**100%**); every unresolved LATE candidate ends CENSORED_SESSION_END (**100%**); resolvable-only metrics exclude them (**100%**) | Structural censoring separated |
| **SYN-S2-8** Holiday early close inside a chain | Session 25 ends at bar 6 (minutes ≥ 210 missing, flat-filled by the frozen `build_sessions`); sessions 26–27 normal | Bars 7–12 of session 25: > 15 imputed minutes, so invalid (**100%**); no signal or candidate on invalid bars (**100%**); chain id unchanged across sessions 25 → 26 (**100%**); session 25 excluded from baselines and metrics (**100%**); session 26 windows use session 25's valid bars (**deterministic**) | Chain continuity without spurious states |
| **SYN-S2-9** Onset estimator validation | Known step onsets in x (volatility and directional) at positions spread over bars 0–12, including onsets at t ≤ 2 (pre-window crosses the session) and windows with an invalid bar | (a) With a complete window: \|t̂₀ − t₀\| ≤ 1 share ≥ DERIVE; interval coverage of t₀ ≥ DERIVE (nominal 0.95). (b) Incomplete window, so NA_INCOMPLETE (**100%**). (c) A signal placed 1–2 bars **before** the true onset is classified **EARLY, never ACCURATE** (**100%**) | The estimator must not reward negative delays |
| **SYN-S2-10** Window-length variants (w = 3, 4, 5) | SYN-1, SYN-2, SYN-3, SYN-6 scenarios per w | Latency (median t₂ − t₁), null false-confirm rate and spike-confirm rate per w, each vs DERIVE. **Selection rule, pre-declared:** a variant replaces w = 4 only if its null false-confirm rate is ≤ that of w = 4 **and** its median latency is ≤ that of w = 4, both by derived expectation, plus owner approval | Odd-window assessment without history |
| **SYN-S2-11** Lifecycle completeness | All scenarios | Every trigger → exactly one SIGNAL record; every OPENED → exactly one terminal; outcome classes disjoint; ≤ 1 open candidate per family; CENSORED_SESSION_END only at b = 12; post-terminal events only after a terminal (**100%**) | Preservation guarantee |
| **SYN-S2-12** Causality and leakage | SUI-1 SYN-9 / SYN-10 designs on all five types | 0 truncation mismatches; content hash identical with retro (including cross-session onset windows) and outcome stores populated; AST allow-list clean (**100%**) | — |
| **SYN-S2-13** M8 v2 computability | 80 synthetic sessions with an early close every 13th | Governed label computable for all evaluations after ≥ 600 contiguous valid bars (**deterministic**); computable share ≥ DERIVE | M8 redesign |

## 3. Derivation plan (before any gate run)

| Quantity | Method |
|---|---|
| Trigger / exceedance probabilities (ρ thresholds under v = 0.5, 1, 3, 5) | Frozen generator, bar-level (the v1.2 `derive_v12.py` method) |
| Detection rates (N→E, E→N, D→B, B→D variants) | Independent bar-level re-implementation of the frozen rules under the exact bar law (the v1.2 SYN-4 method); conservative direction stated |
| Onset-estimator accuracy and coverage | Monte Carlo on known-onset series (no engine) |
| Window-variant latency / false-alarm | Analytic order-statistic results where possible; otherwise bar-level Monte Carlo |
| Allowances for "≤ bound" gates | Binomial allowance at α = 0.001 from union bounds (the v1.2 method) |
| Threshold rule for "≥ derived" gates | p − 3·SE at the realised n (the v1.2 method) |

## 4. Run rule

* All gates run once, on frozen code.
* Any failure means DESIGN_INVALID under A3-style governance (maximum 2 revisions).
* No real data before every synthetic gate passes.
