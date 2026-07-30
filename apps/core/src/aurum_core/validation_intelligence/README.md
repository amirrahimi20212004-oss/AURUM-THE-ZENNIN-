# `aurum_core.validation_intelligence`

**Milestone 57 — Validation Intelligence Engine.** Specification:
`docs/75`. Decision record:
`docs/adr/adr-0059-validation-intelligence-engine.md`.

## What this module is

Determines whether a hypothesis produced by `hypothesis_generation`
(Milestone 56) represents a genuine statistical edge, through
deterministic statistical validation, walk-forward testing, robustness
testing, and sensitivity analysis — then publishes evidence keyed to the
canonical edge identifier `edge_intelligence` (Milestone 55) would
independently derive for the same edge.

```
hypothesis_generation → validation_intelligence → (published evidence, keyed for edge_intelligence)
```

## What this module is not

It **never executes trades, mutates portfolio state, automatically
approves a hypothesis, or performs presentation.** It writes nothing and
persists nothing.

## Reuse, not duplication

This is the load-bearing architectural fact about this milestone.
Nearly every statistical computation already existed:

| Component | Source |
| --- | --- |
| Statistical validation (metrics, bias detection) | `research.validation_science.metrics`/`.bias` (Milestone 51) |
| Confidence intervals | `research.robustness.bootstrap_confidence_interval` |
| Walk-forward / rolling / cross-validation | `research.validation_science.scientific_tests` (reusing `research.walkforward`) |
| Robustness (7 dimensions + Monte Carlo, regime, structural break, decay) | `research.validation_science.robustness`/`.scientific_tests` |
| Sensitivity / overfitting | `research.validation_science.overfitting` + `research.robustness.perturb_parameter` |
| The validated/conditionally_validated/rejected decision | `research.validation_science.decision`/`.scoring` |
| Explainability | `hypothesis_generation.scoring` (Milestone 56's own hypothesis-agnostic primitive) |
| The six named validator components | `aurum_core.validation_evidence_engine.interfaces` (Milestone 29 — Protocols with zero concrete implementations, fulfilled here) |

`research.validation_science`'s own `ValidationEvidenceInput` already
names `"hypothesis"` as a target kind, built years before this
milestone's hypotheses existed — deliberately generic. This module's
real job is the adapter (`evidence.py`) that converts a
`CandidateHypothesis` and its observations into that shape, plus the
handful of genuinely new pieces: the sample-size gate, the sensitivity
classification cascade, and the publishing seam.

## "Publish to Edge Intelligence" without a write

`edge_intelligence` is schema-less and has no mutator — there is
nothing to write into, and it must not import this later milestone
back. Instead, `publish_validation_evidence` derives the **same
canonical edge identifier** `edge_intelligence.registry
.build_edge_definition` would independently compute for the same edge,
using the identical `derive_edge_id` function. A test proves the two
agree.

## Determinism

No randomness, no UUID4, no clock reads, no hidden mutable state, no
nondeterministic ordering — enforced by AST-level regression tests. Every
seeded procedure (`SeededRng`) requires the caller to supply the seed;
none is ever hardcoded, including in the `StabilityValidatorImpl` M29
protocol adapter, whose Protocol signature carries no seed parameter and
therefore requires it at construction time instead.

## Persistence

**None.** No schema, table, migration, or role. "Track validation
lifecycle" is a fixed, eight-stage pipeline order (`lifecycle.py`), not
a persisted event log.

## Layout

| File | Role |
| --- | --- |
| `identifiers.py` | Deterministic content-address ids, reused from `edge_intelligence` |
| `evidence.py` | The hypothesis-to-`ValidationEvidenceInput` adapter |
| `statistical.py` | Sample size, metrics, bias findings, confidence interval |
| `walkforward.py` | Walk-forward windows, rolling window, cross-validation, OOS performance |
| `robustness.py` | Seven-dimension assessment, Monte Carlo, regime segmentation, structural break, edge decay |
| `sensitivity.py` | Overfitting metrics, parameter perturbation, `classify_sensitivity` |
| `decision.py` | The validated/conditionally_validated/rejected outcome |
| `protocols.py` | Concrete fulfilment of the six M29 `Protocol`s |
| `explanation.py` | The milestone's worked-example explanation shape |
| `reports.py` | The structured, machine-readable `ValidationReport` |
| `lifecycle.py` | The fixed pipeline-stage order |
| `publishing.py` | The keyed, immutable publication artefact |
| `engine.py` | `validate_hypothesis` — one pure pass composing every stage |
