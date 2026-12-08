# SUI-2 Leakage and Lifecycle Audit (DESIGN ONLY)

| Field | Value |
|---|---|
| Scope | Every SUI-2 rule that is new or changed relative to SUI-1 v1.2, plus the findings from re-reading the frozen loader |
| Method | Design review of the documents and the frozen code (read-only). No execution |

## 1. Causality of new and changed rules

| # | Rule | Inputs at evaluation k | Causal? | Test |
|---|---|---|---|---|
| L-1 | VOL-UP precedence (C→E vs N→E vs IN_TARGET_STATE) | Confirmed values at positions < k | Yes | SYN-S2-1, -4, -12 |
| L-2 | E→N trigger (confirmed_{k−1} = expanding, raw_k non-expanding) | Raw at k, confirmed at k−1 | Yes | SYN-S2-3, -12 |
| L-3 | D→B trigger (s·Fₖ ≤ 0) | F at k (bars k−1, k), confirmed at k−1 | Yes | SYN-S2-5, -12 |
| L-4 | Outcome classes at t₁ + C | Confirmed value at t₁ + C | Yes (decided at its own evaluation; versioned) | SYN-S2-11 |
| L-5 | LATE flag | t₁ and the constant C | Yes (structural, known at t₁) | SYN-S2-7 |
| L-6 | Bar invalid if > 15 imputed minutes | Imputation flags of the bar's minutes. A minute is known to be missing once its time has passed, so it is known at the bar close | Yes | SYN-S2-8 |
| L-7 | Chain continuity across short sessions | Contract of sᵢ's first RTH minute and sᵢ₋₁'s contract; calendar gap | Yes (known at sᵢ's open). Short-session **exclusion** stays post-hoc and affects only baselines and metrics (ADR G10) | SYN-S2-8, -12 |
| L-8 | Onset window crossing into previous sessions | Retrospective only. Written to the separate SideStore with `available_time` = computation time | Never an input (allow-list) | SYN-S2-12 |
| L-9 | M8 v2 contiguous history | Bars with event time ≤ k | Yes; diagnostic only | SYN-S2-13 |
| L-10 | Window-variant evaluation (w = 3, 5) | Synthetic only | No real-data path | Prohibition §7 of the prereg draft |

## 2. Leak paths and barriers (carried over and extended)

| Path | Barrier |
|---|---|
| t₀ (retrospective) → state / transitions | Separate SideStore; AST allow-list (state, transitions, engine modules may not import retro / gates / synth / availability); mutation test |
| Future outcomes → inputs | No outcome store exists in SUI-2. Mutation test with injected outcomes |
| Full-sample statistics | None. All thresholds are a-priori constants. Baselines are trailing (20 included sessions); `vol_stratum` is trailing (250) |
| **Design leakage from explored data** | SUI-2's motivation uses D2 / GMI-1.5 observations of CME NQ 2010–2021. **Barrier:** no threshold is set from those observations. All SUI-1 thresholds are reused; new constants (> 15 imputed minutes, s·F ≤ 0, estimator interval, G4 0.50 / 0.25) are justified a priori. Any NQ 2010–2021 run is labelled EXPLORATORY |
| Evidence-planning use of D2 rates | Allowed **only** for sample-size planning (data requirements §2). Disclosed. Never for a threshold |

## 3. Findings from re-reading the frozen loader and the SUI-1 records

| ID | Finding | Effect on SUI-1 / D2 | SUI-2 treatment |
|---|---|---|---|
| A-1 | `build_sessions` flat-fills **every missing minute after the first present minute**, including trailing minutes after an early close. Short sessions in the TPI audit have a median of 208.5 RTH bars and up to 180 imputed minutes; some have 0 RTH bars (holidays / calendar-front expiry Fridays) | SUI-1 records of short sessions contain flat bars (ρ = 0, so `contracting`). Those sessions were **excluded** from metrics and baselines, and each **broke the chain**, so no D2 metric was affected. Recorded as a disclosure, not a defect of the D2 verdict | Bars with > 15 imputed minutes are invalid (L-6) |
| A-2 | Calendar-front segment A contains expiry-Friday sessions without RTH bars for the expiring contract (noted in the MMF audit) | Excluded as short sessions in SUI-1 | Same exclusion. The chain continues if the contract is unchanged; otherwise it breaks at the contract change |
| A-3 | SUI-1 stability `transitioning` applies per family type, not per dimension across types | n/a | Stability per dimension = `transitioning` if **any** candidate of a family on that dimension is open |

## 4. Lifecycle completeness and disjointness (design invariants; tested in SYN-S2-11)

1. Every trigger produces exactly one SIGNAL record. Disposition is one of: OPENED_<type>,
   SUPPRESSED_CANDIDATE_OPEN, NO_SOURCE, IN_TARGET_STATE.
2. Every OPENED signal has exactly one CANDIDATE version and exactly one terminal version.
3. Terminal outcome classes are disjoint and exhaustive per type (architecture §4.3).
4. At most one open candidate per family. A new candidate opens only strictly after the previous terminal.
5. CENSORED_SESSION_END occurs only at b = 12. CENSORED_DATA only when the decision value is `insufficient_data`.
6. Post-terminal events (REVERTED_AFTER_CONFIRMATION, NORMALISED_AFTER_CONFIRMATION) occur only after a CONFIRMED
   terminal, at most once each per candidate, within the same session.
7. No record is updated or deleted. All records carry independent event / available / recorded times.

## 5. Residual risks

| Risk | Rating | Mitigation |
|---|---|---|
| Hindsight in the design choices (five types, normalisation) chosen after seeing D2 | **High for any NQ 2010–2021 claim** | EXPLORATORY label; confirmation only on new data |
| The onset estimator is still a statistical model | Medium | Synthetic validation with known onsets (SYN-S2-9); interval-based AMBIGUOUS class |
| Five types × two segments split the evidence | Medium | Sufficiency per cell (G3); INSUFFICIENT_EVIDENCE allowed |
| Chain continuity increases cross-session dependence of windows | Low–medium | Overnight-gap context is unchanged for state (windows count positions). Reported; may be revisited synthetically |
