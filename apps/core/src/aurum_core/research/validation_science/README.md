# `research.validation_science` -- Validation Science Framework (Milestone 51)

Status: APPROVED-DRAFT (new, Milestone 51; ADR-0053; `docs/69`).

Extends `aurum_core.research` -- a fifth new subpackage alongside
`edge_lifecycle` (Milestone 44), `opportunity_ranking` (Milestone 45),
`autonomous_orchestrator` (Milestone 46), and `explainability`
(Milestone 47). Same schema `research`, same role `aurum_research`, same
import contract. No new bounded context.

## What this is

Deterministic statistical validation for every research hypothesis,
trading edge, and portfolio recommendation the platform produces --
determines whether an edge is scientifically credible before any
downstream lifecycle management relies on it. "It validates evidence."

It never generates strategies, never performs allocation, never
performs execution, and never performs risk calculations -- it consumes
a caller-supplied `ValidationEvidenceInput` and produces a deterministic
`validated`/`conditionally_validated`/`rejected` verdict.

## Naming disambiguation

**`research.validation` (Milestone 4/11)** is a small, tightly-coupled
module wired directly into the live research pipeline's own
`experiments`/`gates`/`holdout_unlock` state machine over real
`TradeResult`/`ExperimentRecord` objects -- a genuine shape overlap, not
merely a name collision. **`aurum_core.validation_evidence_engine`
(Milestone 29)** is a wholly separate, top-level, `common`-only bounded
context governing the *evidentiary process itself* (citations,
corroboration, provenance) -- not statistical validation at all. This
subpackage is named `validation_science`, never the bare `validation`,
specifically to avoid both collisions. See ADR-0053 Context for the
full disclosure.

## Module split

- `lifecycle.py` -- `ValidationStatus` (eight states, the first
  genuinely three-way branching lifecycle in this arc), `ValidationEventKind`,
  `ValidationOutcome` (deliberately three-valued -- `expired` is a
  status, never an outcome), priority-ordered status resolution.
- `models.py` -- SQLAlchemy models, reuses `research.models.Base`.
- `events.py` -- append-only event log primitives + typed event shapes.
- `facts.py` -- `ValidationEvidenceInput`, reads `edge_lifecycle`/
  `opportunity_ranking` through their own public interfaces for
  governed target kinds.
- `metrics.py` -- fourteen named deterministic metrics (four disclosed
  direct reuses of `research.metrics`/`research.walkforward`).
- `scientific_tests.py` -- nine named scientific tests (four disclosed
  direct reuses of `research.walkforward`/`research.robustness`).
- `bias.py` -- seven named bias detectors (one disclosed direct reuse of
  `research.validation.bonferroni_adjusted_confidence_level`).
- `overfitting.py` -- five named overfitting metrics (two disclosed
  closed-form simplifications of their literature namesakes).
- `robustness.py` -- seven named robustness dimensions plus Overall.
- `scoring.py` -- nine assessment dimensions + Overall Validation Score.
- `decision.py` -- the four-branch deterministic outcome logic.
- `generation.py` -- `register_validation_study`, the sole creation
  entry point.
- `lifecycle_ops.py` -- `expire_validation_study`/
  `archive_validation_study`.
- `repository.py` -- assembled read models + CRUD/retrieval.
- `monitoring.py` -- platform-wide monitoring aggregates.
