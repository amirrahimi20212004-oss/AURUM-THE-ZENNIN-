# ATTACK 6 — GOVERNANCE AUDIT

| check | result |
|---|---|
| Holdout contamination | **PASS** - boundary applied to the furthest LABELLED instant; states whose h=72 window crossed 2024-07-01 were dropped, not truncated. Verified by test. |
| Post-hoc threshold selection | **PASS** - the 4.5x bar and null(n) rule were written at 22:10:49Z before any EDC-02 statistic existed. |
| Score changed after results | **PASS** - EDC-01's Phase 6 formula was left intact even after Controls C/D invalidated its stability term. The invalidation was reported, not patched out. |
| Hidden exclusions | **PASS** - the 1.6% of candles not sampled are itemised (warm-up, forward-window, unverified holiday regions). |
| Silent regrouping | **PASS** - sessions and regimes are the engine's own values; no merging or re-binning. |
| Coordinator / strategy conditioning | **PASS** - structurally enforced by import-linter, not convention. |

## VIOLATIONS FOUND

**1. Reported conclusions without producing the artefact.** EDC-02's findings were
stated in conversation while `edc02_findings.md` and `effect_size_audit.md` were
never written, and `interaction_validation_report.md` did not yet exist. Three of
the seven documents this review was asked to audit did not exist when it began.
Severity: process, not result - no number was affected - but a conclusion that
exists only in chat is unauditable, which is itself a governance failure.


**2. An incorrect claim in my own first attack.** `causality_attack.md` asserted
that the effective sample size is ~N/h, implying a ceiling of 0.0192 that would
have killed the h=12 finding. That back-of-envelope was wrong: the empirical block
permutation puts the ceiling at ~0.006, not 0.019. The claim is retracted below and
the file corrected. It was an attack that failed, reported as such.


Neither violation changes a reported statistic. Both are recorded rather than
silently fixed.
