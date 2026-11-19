# SUI-1 Preregistration v1.2: Controlled Synthetic Revision (gate specification and expected results only)

| Field | Value |
|---|---|
| Status | **FINAL v1.2**, frozen before any v1.2 gate run |
| Date | 2026-11-19 |
| Authority | Owner message "GMI-1 / SUI-1 — AUTHORISATION FOR CONTROLLED SYNTHETIC REVISION V1.2" |
| Relation to v1.1 | **Amends only §4.2 (gates SYN-3, SYN-4(a), SYN-6, SYN-7).** Every definition in v1.1 §2 (S = 4-bar median, thresholds 0.70 / 1.50 / ±2.0 / 0.5, F trigger 2.0, 2-evaluation confirmation, windows 13 / 3 / 6, lifecycle), the generator (§4.1), the seeds (20261119, child / grandchild scheme), the replicate counts and gates SYN-1, -2, -5, -8, -9, -10 are **unchanged**. v1.1 (`SUI1_PREREGISTRATION_v1_1.md`) and its results (`sui1/out_d1/`) are preserved unchanged |
| Revision count | **1 of 2** (A3 §5) |
| Derivations | `sui1/derive_v12.py` → `sui1/out_v12_derivations/derivations.json` (seed 20261120, never a gate seed; synthetic only; isolation violations 0) |
| Disclosure | The v1.1 observed gate values were known when this revision was written. The revised expectations come from an independent generator-level calculation, not from the v1.1 observations |

## 1. Documented defect in each original gate (A3 G-2)

| Gate | v1.1 gate text | Defect |
|---|---|---|
| SYN-3(b) | "FAILED_REVERTED \| candidate ≥ 0.90" | The frozen S is the median of an **even** window (4). With one spike in the window, S = mean of the 2nd and 3rd order statistics, which are the two larger of the three low bars. So the confirmed state after a spike can legitimately be `neutral` rather than `contracting`. The gate required a specific post-spike label that the frozen definition does not imply, and 0.90 was never derived. The property the gate was meant to protect is that **a spike must not create a confirmed expansion**. That property was not tested directly |
| SYN-4(a) | "t₁ ∈ [6, 8] in ≥ 0.80" | The threshold was not derived from the generator. The derived capability of the frozen rules under the frozen scenario is ≈ 0.734 (§2.2), so 0.80 sat above what the design can deliver |
| SYN-6 | "confirmed changes ≤ max(1, 0.5 × raw changes) in every replicate" | The bound is **not implied** by the frozen 2-evaluation persistence rule: a raw run of length ≥ 2 is confirmed by design. The scenario also places S ≈ 1.45, at the 1.50 threshold. And within-session raw counts start at b = 1, while a confirmation at b = 1 can follow a raw change at b = 0. The gate tested a property the rule never promised |
| SYN-7 | "every replicate: t₁ = 11, CENSORED, none confirmed" | It required a stochastic single-bar threshold crossing (ρ₁₁ ≥ 1.5 with v = 3) in 100% of replicates. Derived P(ρ < 1.5 \| v = 3) = 0.0090 (§2.3). The requirement is unreachable in principle, and it conflated the trigger with the censoring logic it was meant to test |

## 2. Derived expected results

### 2.1 Low-bar exceedance probability (used by SYN-3, SYN-7)

**Definition.** q = P(ρ ≥ 1.5 for a v = 0.5 bar), where ρ = ln(H/L) ÷ the median of 20 v = 1 bars of the same slot.

**Calculation.** Frozen generator; 100,000 v = 0.5 sessions × 13 slots, against 200 baseline medians per slot (each the
median of 20 v = 1 bars from 40,000 independent sessions).

**Result.** q = 1.330 × 10⁻⁴; one-sided 95% upper bound **q⁺ = 1.510 × 10⁻⁴** (Clopper–Pearson, effective n = 1.3 M bars).

### 2.2 SYN-4 directional detection rate

**Calculation.** The exact bar-level law of the frozen generator:
* r_b ~ N(μ_b, s_b²), s_b = σ·m_b·√30, μ_b = 1.5·s_b on bars 6–12;
* baseline σ̂ = sample s.d. of 20 null bar returns per slot.

The frozen B→D rules are re-implemented independently (D, F, raw labels, 2-evaluation confirmation, source loss before
the trigger), with 2,000,000 simulations.

| Quantity | Value |
|---|---|
| **p = P(t₁ ∈ [6, 8] \| conditional set)** | **0.7342** (SE 0.0003) |
| t₁ share at 6 / 7 / 8 | 0.185 / 0.394 / 0.156 |
| Source lost before trigger | 0.018 |
| Known-σ reference without source loss | 0.739 |

**Direction of approximation.** The calculation ignores conditioning on a recent confirmed balanced state, which lowers
early |D|. Source loss is therefore over-estimated and p slightly under-estimated (conservative).

**Frozen threshold rule.**
* threshold₄ = p − 3·√(p(1−p) / n_cond), where n_cond is the realised conditional-set size in the gate run.
* (Illustration: n_cond = 660 gives threshold ≈ 0.683.)
* SYN-4 (b) ≥ 0.80 and (c) ≥ 0.99 are **unchanged**.

### 2.3 Trigger rates (reported, not gated)

* P(ρ < 1.5 \| v = 3) = 0.0090, so the expected SYN-7 trigger rate at bar 11 is ≤ 0.991.
* P(ρ < 1.5 \| v = 5) = 3.2 × 10⁻⁶.

## 3. Revised gates (replace v1.1 §4.2 rows for SYN-3, SYN-4(a), SYN-6, SYN-7)

### SYN-3: a single-bar spike must not independently produce a confirmed expansion

**Scenario, seed and replicates** are unchanged (v = 0.5 except bar 7 with v = 5; 1,000).

| Check | Statistic | Expected (derived) |
|---|---|---|
| (a) | Unchanged from v1.1: share with a C→E candidate at t₁ = 7 | ≥ 0.90 |
| **(b′)** | Number of replicates with **any C→E CONFIRMED** in the scenario session | **≤ 7** |
| (descriptive) | Terminal subtypes of the t₁ = 7 candidates (FAILED_REVERTED / FAILED_OTHER; the final state may be contracting or neutral) | Reported, not gated |

**Derivation of (b′).**
* Any C→E confirmation in the scenario session needs a v = 0.5 bar with ρ ≥ 1.5. Either a low bar is the trigger,
  or, with one spike in the 4-bar window, S ≥ 1.5 implies the second-largest value ≥ 1.5.
* By the union bound over the 12 low bars, P ≤ 12·q⁺ = 0.00181 per replicate.
* The allowance 7 is the smallest c with P(Binomial(1000, 0.00181) > c) ≤ 0.001.

### SYN-4: directional onset

**Scenario, seed, replicates and conditional set** are unchanged.

| Check | Statistic | Expected |
|---|---|---|
| **(a′)** | t₁ ∈ [6, 8] \| conditional set | **≥ threshold₄** (§2.2 rule) |
| (b) | Unchanged | ≥ 0.80 |
| (c) | Unchanged | ≥ 0.99 |

### SYN-6: a single-evaluation label flip never produces a confirmation

**Scenario, seed and replicates** are unchanged (v alternating 0.4 / 2.5; 1,000).

| Check | Statistic | Expected (follows from the frozen rule §2.3) |
|---|---|---|
| **(a′)** | Over **every** evaluation of every replicate, both dimensions: whenever the confirmed value changes at chain position k ≥ 1, raw_k = raw_{k−1} = the new confirmed value | **100%** (0 violations) |
| **(b′)** | Every CONFIRMED transition at k: its confirmed target value was established by two consecutive qualifying raw evaluations. At the most recent chain position j ≤ k where the confirmed value changed to that value, raw_j = raw_{j−1} = the target. (The value may have been established before k, e.g. at t₁) | **100%** |
| **(c′)** | Constructed sequences through the frozen `state.confirm` (consecutive and interrupted; table below) | Exact match, **6 / 6** |
| (descriptive) | v1.1 statistic (confirmed vs raw changes) | Reported, not gated |

**Constructed sequences** (N neutral, E expanding, C contracting, I insufficient_data; output = confirmed per position,
starting at chain position 0):

| Case | Raw input | Expected confirmed |
|---|---|---|
| 1. isolated flips | N N E N E N E N | I N N N N N N N |
| 2. consecutive | N N E E | I N N E |
| 3. interrupted, then consecutive | N N E N E E | I N N N N E |
| 4. interrupted by insufficient | N N E I E E | I N N N N E |
| 5. two insufficient | N N I I | I N N I |
| 6. three-label alternation | N N C E C E | I N N N N N |

### SYN-7: session-end censoring, conditioned on a trigger

**Scenario, seed and replicates** are unchanged (v = 0.5 on bars 0–10, v = 3 on bars 11–12; 1,000).

| Check | Statistic | Expected (derived) |
|---|---|---|
| (trigger rate) | Share of replicates with a C→E candidate OPENED at t₁ = 11 | Reported (expected ≤ 0.991) |
| **(a′)** | Among triggered replicates (n_trig): the t₁ = 11 candidate's terminal is CENSORED, and no C→E is CONFIRMED in the session | Violations ≤ c₇ = the smallest c with P(Binomial(n_trig, 14·q⁺) > c) ≤ 0.001. Derivation: a terminal other than CENSORED can only be CONFIRMED at 12 (FAILED needs t₁+3 = 14 > 12). That needs S₁₁ ≥ 1.5, hence a low bar among 8–10 with ρ ≥ 1.5 (≤ 3q⁺). Any other confirmation needs a low-bar trigger (≤ 11q⁺) |
| **(b′)** | **A transition confirmed before session end is not censored:** across all SYN-1 and SYN-7 replicates, every candidate has exactly one terminal version; no CONFIRMED candidate has a CENSORED version; CENSORED occurs only at b = 12 | **100%** (deterministic; rule §2.4) |

## 4. Run rule

* Run all ten gates **once** on code frozen under `FREEZE_RECORD_SUI1_V1_2.json`.
* Any failure means **DESIGN_INVALID**: preserve it; no further correction or rerun without separate approval.
* Outputs go to `sui1/out_d1_v12/` (write-once).
