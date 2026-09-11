# EDC-02 PRE-REGISTRATION

Written before any EDC-02 statistic was computed. Nothing below may change
once results are known. Where a later phase contradicts a rule here, the rule
stands and the contradiction is reported.

## The central methodological rule

EDC-01 compared every IC against ONE permutation ceiling (0.0071) computed at
n = 243,690. Conditioning splits the corpus into smaller cells, and the
sampling dispersion of a correlation grows as 1/sqrt(n). A cell of n = 6,253
will produce |IC| ~ 6.2x larger than a cell of n = 243,690 **from noise alone**.

Therefore: **every conditional IC is compared against a permutation null
computed at that cell's own sample size**, never against EDC-01's global
ceiling. A conditional result counts as "stronger" only if it exceeds its own
size-matched null by a larger multiple than the unconditional result exceeds
its null (4.5x).

Any report of "conditioning helped" that does not clear this bar is a
sample-size illusion, and will be labelled as such.

## Hypotheses

- **H-02-1** Session conditioning raises IC above unconditional, size-adjusted.
  H0: max(|IC| / null(n_cell)) over sessions <= 4.5. H1: > 4.5.
- **H-02-2** Regime conditioning raises IC above unconditional, size-adjusted.
  Same form.
- **H-02-3** Session x Regime cells show baseline-adjusted expectancy larger in
  |effect| than either margin alone, at p < corrected alpha.
- **H-02-4** Feature signal concentrates in specific sessions (IC dispersion
  across sessions exceeds permutation dispersion).
- **H-02-5** Feature signal is regime-specific rather than global (same form).
- **H-02-6** Feature x Feature interactions exceed the larger main effect.
- **H-02-7 (NEGATIVE CONTROL, expected to fail)** A shuffled-label feature
  shows conditional structure. If this passes, EDC-02 is void.

## Grouping rules

- Sessions: exactly the `session_id` feature's own values (asia, london,
  new_york, london_ny_overlap, none). No custom time windows.
- Regimes: exactly the `RegimeEngine` taxonomy. No merging, no re-binning.
- Feature bucketing for interactions: quartiles computed WITHIN the cell being
  analysed, never globally, and never chosen to maximise an effect.
- Minimum cell size: **n >= 500** to be scored; 100 <= n < 500 reported but
  never ranked; n < 100 reported as UNTESTABLE.

## Scoring

```
strength = |IC_cell| / null_ceiling(n_cell)
```
where null_ceiling(n) is the 95th percentile of max|IC| over 200 label
permutations drawn at that n. A cell "beats unconditional" iff strength > 4.5.

For expectancy cells:
```
delta   = mean(cell) - unconditional_mean(same horizon)
effect  = |delta| / sd(baseline, same horizon)      # Cohen's d
```

## Significance and correction

- Two-sided. Fisher-z for correlations, Welch for means.
- Bonferroni across the number of cells actually tested in each phase; the
  count is reported with the alpha in every report.
- A result is CONFIRMED only if it clears the corrected alpha AND its
  size-matched permutation null.

## Adversarial validation (Phase 6) — applied to every surviving finding

A) label permutation, B) feature permutation, C) time randomisation,
D) year-block shuffle, E) bootstrap resampling, F) leave-one-year-out.

Kill rule: a finding is REMOVED if it fails any of A, B, E, or F. C and D are
reported but, per EDC-01's Controls C/D, are known to have no discriminating
power on sign-consistency and may not be used to CONFIRM anything — only to
flag contamination.

## Economic gate (Phase 7)

M77 measured, on two independent samples, that ~46% of stops overshoot their
intended level and that overshoot consumed 41-96% of net loss. A relationship
is "economically insufficient" if its expected return contribution per state is
smaller than that measured friction, regardless of its statistical strength.

## Stop conditions

If the Phase 7 negative control (H-02-7) shows structure, or if any surviving
finding fails A/B/E/F, EDC-02 stops and emits a contamination report instead of
findings.
