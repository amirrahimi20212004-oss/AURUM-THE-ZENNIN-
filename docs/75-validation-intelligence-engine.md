# 75 — Validation Intelligence Engine

**Milestone 57.** Decision record:
[ADR-0059](adr/adr-0059-validation-intelligence-engine.md).
Module: `aurum_core.validation_intelligence`.

## 1. Purpose

Determines whether a hypothesis produced by the Hypothesis Generation
Engine (Milestone 56) represents a genuine statistical edge, through
rigorous, deterministic statistical validation — then publishes evidence
keyed for the Edge Intelligence Engine (Milestone 55).

## 2. Architecture and boundaries

```
hypothesis_generation → validation_intelligence → published evidence (keyed for edge_intelligence)
```

| May | May not |
| --- | --- |
| Consume hypotheses and their observations | Execute trades |
| Reuse `research.validation_science`/`research.robustness`/`research.walkforward` | Mutate portfolio state |
| Produce validation evidence and a report | **Automatically approve a hypothesis** |
| Publish evidence keyed for Edge Intelligence | Perform presentation |
| — | Bypass statistical evidence or guess |

## 3. Reuse map

Nearly every statistical computation is reused, not reimplemented:

| This milestone's component | Source |
| --- | --- |
| Statistical validation | `research.validation_science.metrics` (14 metrics) + `.bias` (7 detectors) |
| Confidence intervals | `research.robustness.bootstrap_confidence_interval` (seeded) |
| Walk-forward / rolling / cross-validation | `research.validation_science.scientific_tests` |
| Robustness (7 dimensions) | `research.validation_science.robustness` |
| Sensitivity / overfitting | `research.validation_science.overfitting` + `research.robustness.perturb_parameter` |
| Decision (validated/conditionally_validated/rejected) | `research.validation_science.decision`/`.scoring` |
| Explainability | `hypothesis_generation.scoring` |
| Six named validator components | `validation_evidence_engine.interfaces` (Milestone 29, fulfilled here) |

## 4. The Validation Engine

`validate_hypothesis(inputs: ValidationInputs) -> ValidationResult` is
**pure**: every input is caller-supplied (hypothesis, observations,
thresholds, seed), no clock is read, no database is touched, nothing is
written. It composes every stage in the fixed order
`lifecycle.VALIDATION_STAGE_ORDER` names: evidence, statistical
validation, walk-forward validation, robustness testing, sensitivity
analysis, decision, explanation, report, publication — all retained in
the result.

`validate_hypotheses` runs a batch, sorted by `validation_id` for
stable ordering regardless of input order.

## 5. Statistical Validation

`build_validation_evidence` converts a `CandidateHypothesis` plus its
`MarketObservation`s into `research.validation_science`'s own
`ValidationEvidenceInput` (which already names `"hypothesis"` as a
target kind). `run_statistical_validation` then produces:

- **Sample size check** — the one genuinely new piece: a named,
  explainable floor (`DEFAULT_MINIMUM_SAMPLE_SIZE = 30`).
- **Fourteen metrics** — Sharpe, Sortino, Calmar, profit factor,
  expectancy, max drawdown, recovery factor, win rate, average R, tail
  risk, exposure, holding time, turnover, capacity estimate.
- **Seven bias findings** — look-ahead, survivorship, selection, data
  leakage, multiple testing, optimisation, publication bias.
- **Confidence interval** — seeded bootstrap, `None` when there is no
  evidence to resample.

## 6. Walk-Forward Validation

`run_walk_forward_validation` combines:

- Walk-forward window generation (`research.walkforward`, structurally
  leak-proof: `train_end == test_start`).
- Rolling-window and cross-validation consistency scores.
- Out-of-sample performance versus a target Sharpe ratio.

Window bounds are a **single source of truth**: the same `(start, end)`
resolved once in `engine.py` reaches both the evidence (so
`detect_data_leakage` sees it) and the walk-forward runner — a real bug
found during verification, where an omitted evidence field caused a
false critical bias on every run (see §12).

## 7. Robustness Testing

`run_robustness_testing` combines the seven-dimension
`RobustnessAssessment` (market, time, instrument, volatility, liquidity,
regime, execution) with Monte Carlo trade-order reshuffling (stress
testing), regime segmentation (different market phases), structural
break detection, and edge decay estimation. Monte Carlo is `None` on
empty evidence rather than raising — the honest outcome, not a caught
exception.

## 8. Sensitivity Analysis

`run_sensitivity_analysis` reuses the five overfitting metrics
(Probability of Backtest Overfitting, deflated Sharpe, White's Reality
Check, edge stability index, parameter stability score) and one seeded
perturbation per parameter value. The one new piece,
`classify_sensitivity`, is an **ordered rule cascade** — never a
weighted score — over three classes:

| Rule (first match wins) | Class |
| --- | --- |
| PBO ≥ 0.5 | `overfit_risk` |
| parameter stability < 0.5 | `sensitive` |
| no overfitting evidence at all | `sensitive` |
| otherwise | `stable` |

## 9. The Decision

`decide` reuses `research.validation_science.scoring
.compute_base_assessment_scores`/`compute_overall_validation_score` and
`.decision.determine_validation_outcome` unmodified — the exact
three-branch `validated`/`conditionally_validated`/`rejected` logic,
with deterministic reasoning already generated as a string.

## 10. The Six Validator Protocols

`protocols.py` fulfils `validation_evidence_engine.interfaces`'s six
`Protocol`s, each a thin adapter over the functions above:
`StatisticalValidatorImpl`, `RobustnessValidatorImpl`,
`WalkForwardValidatorImpl`, `CrossValidatorImpl`,
`OutOfSampleValidatorImpl`, `StabilityValidatorImpl`.

`StabilityValidatorImpl` requires `rng: SeededRng` at construction,
since the Protocol's own `validate(self, history)` signature carries no
seed parameter — never a hardcoded internal seed (a real issue found
and fixed during verification).

## 11. Explainability

The milestone's own worked example:

```
Rejected
Reason: Insufficient statistical significance
Confidence: Low
Supporting Evidence:
  - Sample size too small
  - Performance unstable
  - Failed robustness testing
```

`explain_validation` builds exactly this shape, reusing
`hypothesis_generation.scoring`'s `ScoreComponent`/`ScoreBreakdown`
primitive for the nine assessment dimensions — a component cannot be
constructed without an explanation. Nothing is recomputed; every value
is copied from an earlier stage.

## 12. Publishing to Edge Intelligence

`edge_intelligence` is schema-less with no mutator — there is nothing
to write into, and it must not import this later milestone. Instead,
`publish_validation_evidence` derives the same canonical edge
identifier `edge_intelligence.registry.build_edge_definition` would
independently compute for the same edge, via the shared
`edge_intelligence.identifiers.derive_edge_id`. `edge_type` comes from
the hypothesis's own direction/holding-period; `regime_context` is the
most frequent regime label in the evidence, falling back to the shared
`"unspecified"` sentinel. A test proves the two derivations agree with
neither module importing the other.

## 13. Verification

- Black, Ruff, MyPy `--strict` — clean.
- `lint-imports` — **42 contracts kept, 0 broken** (one new contract; no cycle).
- Full `make check` — **11506 passed, 1 skipped**, 5h08m22s, exit 0 (up from 10901: exactly 10901 + 604 + 1, the +1 being the extra positive-proof test added alongside the M29 boundary fix in §14 item 3 — confirming zero regressions elsewhere). MyPy `--strict` clean across 1195 source files, up from 1165.

## 14. Three bugs found and fixed during verification

1. **False critical `data_leakage` bias**: the evidence adapter never populated `ValidationEvidenceInput.walk_forward_start`/`walk_forward_end`, which `detect_data_leakage` reads directly — a second, always-empty representation of a fact computed elsewhere. Fixed by resolving the window bounds once and threading them into both the evidence and the walk-forward runner.
2. **Near-hardcoded seed** in `StabilityValidatorImpl`: the M29 Protocol signature has no seed parameter, so an early draft baked in `SeededRng(seed=0)`. Fixed by making `rng` a required constructor field.
3. **A stale Milestone 29 test broke on the first full `make check` run**: `test_validation_evidence_engine_no_circular_import.py` asserted "no module anywhere imports `validation_evidence_engine`", true when written (a zero-consumer foundation) but never updated for the day a real consumer arrived — exactly the day M29's own docstring anticipated ("Implement interfaces only where calculations belong to future milestones"). Fixed by naming `validation_intelligence` as the one sanctioned consumer, mirroring the identical precedent `probability` set as `edge`'s first real consumer (Milestone 18, ADR-0019), and adding a positive-proof test that the sanctioned consumer genuinely does import it.

## 15. Test suite

| File | Tests | Covers |
| --- | --- | --- |
| `test_validation_intelligence_boundaries.py` | 60 | Boundaries, reuse proofs, no-cycle proofs |
| `test_validation_intelligence_regression.py` | 47 | AST determinism guards, reproducibility |
| `test_validation_intelligence_engine.py` | 40 | Pipeline wiring, window resolution, batch |
| `test_validation_intelligence_protocols.py` | 37 | The six fulfilled M29 protocols |
| `test_validation_intelligence_lifecycle.py` | 37 | The fixed eight-stage pipeline order |
| `test_validation_intelligence_evidence.py` | 30 | The hypothesis-to-evidence adapter |
| `test_validation_intelligence_explanation.py` | 31 | The worked-example explanation shape |
| `test_validation_intelligence_statistical.py` | 27 | Sample size, reuse proofs |
| `test_validation_intelligence_sensitivity.py` | 24 | The classification cross-product |
| `test_validation_intelligence_publishing.py` | 23 | The canonical-id cross-module proof |
| `test_validation_intelligence_decision.py` | 21 | Reuse proof, assessment dimensions |
| `test_validation_intelligence_reports.py` | 20 | Report sections, failure reasons |
| `test_validation_intelligence_walkforward.py` | 21 | Reuse proofs, structural guarantees |
| `test_validation_intelligence_robustness.py` | 18 | Reuse proofs, the empty-evidence guard |
| `test_validation_intelligence_identifiers.py` | 17 | Determinism, fingerprint order-independence |
| **Total** | **604** | (minimum required: 500) |

All pure — no database required. One additional test was added to the
pre-existing `test_validation_evidence_engine_no_circular_import.py`
(Milestone 29) as part of fixing the stale assertion in §14 item 3,
bringing the platform-wide total from 10901 to 11506.
