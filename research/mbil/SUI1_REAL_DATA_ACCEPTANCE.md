# SUI-1 A4: Real-Data Acceptance Criteria (FINAL v1.1; applies to D2 only, not authorised)

| Field | Value |
|---|---|
| Date | 2026-11-19 |
| Replaces | v1.0 prereg §5 |
| Nature | **Feasibility, not efficacy.** No criterion concerns returns, prediction or profitability |

## 1. Units of assessment

Each criterion is assessed per **cell** = (transition type ∈ {C→E, B→D}) × (segment ∈ {A 2010–2016, B 2017–2021}),
over the evaluation set:
* included sessions;
* with a baseline;
* records of post-hoc-excluded sessions retained but not counted.

## 2. Criteria

| ID | Criterion | Kind |
|---|---|---|
| **F1** | Causal truncation on 200 seeded real sessions: **0 mismatches** | Integrity (required) |
| **F2** | **Evidence sufficiency:** ≥ **100 CONFIRMED** transitions in the cell. **Fewer than 100 = INSUFFICIENT_EVIDENCE** for that cell (not a failure of the design; the cell cannot be characterised) | Sufficiency |
| **F3** | Mean confirmed-value changes per session per dimension (the v1.0 threshold of 3 is kept **only as a reference line**) | **DIAGNOSTIC ONLY.** Never decides a verdict |
| **F4** | In each sufficient cell (F2 met): median t₁ − t₀ ≤ 2 bars **and** ≥ 50% of confirmed candidates with t₁ − t₀ ≤ 2 (RETROSPECTIVE) | Detection quality |
| **F5** | Rebuild reproduces the identical content hash | Integrity (required) |
| **F6** | All leakage tests pass on the real run (SYN-9 / SYN-10 equivalents, the AST allow-list, `as_of` retrospective invisibility) | Integrity (required) |

## 3. Verdicts

The first matching row applies.

| Verdict | Condition |
|---|---|
| **NOT_FEASIBLE** | Any of F1, F5, F6 fails, or any D1 gate failed |
| **INSUFFICIENT_EVIDENCE** | F1, F5, F6 pass, and **F2 fails in at least one cell**. Every cell is reported as SUFFICIENT or INSUFFICIENT_EVIDENCE; F4 is reported for sufficient cells only |
| **PARTIAL** | F1, F5, F6 pass; F2 passes in all 4 cells; F4 fails in at least one cell |
| **FEASIBLE** | F1, F2, F4, F5, F6 pass in all cells |

**F3, M1–M10, the projection-agreement cross-tab (M8), year, time-of-day and failure subtypes are always reported as
diagnostics.** None changes a definition or a verdict.

## 4. Preservation

Every signal event, CANDIDATE, CONFIRMED, FAILED_REVERTED, FAILED_OTHER, CENSORED and REVERTED_AFTER_CONFIRMATION record
is written, write-once. Reports derive counts from these records; no record is filtered out of storage.

## 5. Stop rule

D2 runs **once**. STOP after the report. No follow-on study without separate authorisation.
