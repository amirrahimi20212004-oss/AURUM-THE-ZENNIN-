# SUI-1 A3: Synthetic-Only Revision and Calibration Governance (FINAL v1.1)

| Field | Value |
|---|---|
| Date | 2026-11-19 |
| Replaces | v1.0 prereg §4 "Synthetic calibration rule" |
| Applies to | Every definition, threshold, window and gate in `SUI1_PREREGISTRATION_v1_1.md` |

## 1. Principle

Synthetic gates test whether the definitions behave as their logic says they should. **They are not tuning targets.**
A failed gate is information about the design. Passing it by adjusting numbers until it passes is forbidden.

## 2. When a revision is permitted

A revision is permitted **only if all of the following hold**:

| # | Condition |
|---|---|
| G-1 | A gate failed in a frozen gate run (or an implementation defect was found), and the run stopped with DESIGN_INVALID |
| G-2 | A **documented logical defect** is identified: a statement of why the definition or gate, as written, cannot do what its stated purpose requires. Examples: an internal contradiction, an unreachable condition, a quantity defined on the wrong timescale, or a gate whose expected result is mathematically inconsistent with the generator. "The gate failed" alone is not a defect |
| G-3 | **Revised expected results** are written down **before** the revised run, with their derivation (analytic where possible) |
| G-4 | The revision is a **new frozen version**: a new versioned file and a freeze record (code hash, document hash). Earlier versions, their freeze records and all failed-run outputs and logs are preserved unchanged |
| G-5 | The owner approves the revision before the revised run |
| G-6 | **No real data has been loaded** in any SUI-1 run. After the first D2 load, every definition is frozen permanently. A later change is a new study with a new ID |

## 3. What a revision record must contain

1. The failed gate(s) and the exact statistics observed.
2. The logical-defect statement (G-2), with the definition text quoted.
3. The proposed change, as a minimal diff.
4. The revised expected results and their derivation (G-3).
5. The impact on other gates, which are re-run in full and never selectively.
6. The new version number and freeze-record hash.
7. The owner approval reference.

## 4. Implementation defects versus design defects

| Kind | Example | Handling |
|---|---|---|
| **Implementation defect** (code disagrees with the frozen text) | An index off by one; a wrong comparison operator | STOP; document; owner-approved minimal fix (C2 precedent); re-run **all** gates on the corrected code under a new code hash. Definitions are unchanged |
| **Design defect** (the text itself is wrong) | A gate inconsistent with its scenario | Sections 2–3 above |

## 5. Limits

* **No more than two design revisions** before the owner reconsiders the study's scope.
* **Random seeds are part of the frozen version.** Changing a seed is a revision (G-1…G-5).
* **No disclosed or undisclosed exploratory runs** of the gate scenarios on the frozen seed before the recorded gate
  run. Unit tests use hand-constructed inputs; generator smoke tests check shapes and determinism only, never gate
  statistics.
