validation_evidence_engine — the Validation & Evidence Engine foundation: evaluates research hypotheses using objective statistical validation and produces evidence grades (Milestone 29; ADR-0031; `docs/47`). Owns schema `validation_evidence_engine`. **Not a trading signal generator, not execution logic, not AI/ML/optimisation.** It imports nothing beyond `common` — the same strictest-leaf import contract `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine` already have.

## Status (Milestone 29 — Validation & Evidence Engine foundation)

`validation_evidence_engine` is new this milestone.

- **Naming note**: named `validation_evidence_engine`, not the bare `validation`, to avoid collision with the pre-existing `aurum_core.research.validation` (Milestone 4/11, DOC-15 §7) — a different, narrower system (strategy-backtest promotion gates producing `proceed`/`revise`/`reject`/`insufficient_evidence`). See ADR-0031 Context for the full rationale. Neither module imports the other.
- **`lifecycle.py`**: no validation-domain vocabulary exists at all — a validation's implicit domain is already carried by whatever hypothesis its `related_hypothesis_id` points at. `ValidationType` (6 values), `ValidationStatus` (6 values), and `EvidenceGrade` (5 values) are closed `Literal`s, with an explicit `_LEGAL_TRANSITIONS` table and `LifecycleError`, mirroring every prior module's lifecycle discipline.
- **`models.py`, `db.py`**: `ValidationRow` (insert-only) + `ValidationEventRow` (append-only, `kind`-discriminated) + engine/session, mirrors every other module's shape.
- **`events.py`**: the low-level `record_event`/`list_events_for_validation` primitives, plus the six named domain-event dataclasses the brief asked for (`ValidationStarted`/`Passed`/`Failed`/`Rejected`/`EvidenceGradeAssigned`/`Archived`) as real, importable types.
- **`interfaces.py`**: six named validation-type `Protocol`s (`StatisticalValidator`/`RobustnessValidator`/`WalkForwardValidator`/`CrossValidator`/`OutOfSampleValidator`/`StabilityValidator`), each returning a common `ValidationOutcome`. **Zero concrete implementations** — per the instruction's own "Implement interfaces only where calculations belong to future milestones."
- **`grading.py`**: `compute_evidence_grade` — a closed-form, weakest-link cascade (VG-01–08) over `min(statistical_score, robustness_score, confidence_score)` and `sample_size`. No ML, no AI, no randomness — the one real, deterministic logic this module owns itself.
- **`repository.py`**: `Validation` — the assembled read model (immutable row + every derived field resolved fresh from the event log at read time), mirroring `hypothesis_engine.Hypothesis`/`relationship_discovery.Relationship`'s identical assembly pattern. Query functions: `list_by_hypothesis`, `list_by_status`, `list_by_evidence_grade`, `list_by_validation_type`.
- **`validation.py`**: `create_validation` (reaches only `pending` — always registers, no gate).
- **`monitoring.py`**: `start_validation` (assigns a reviewer), `pass_validation`, `fail_validation`, `reject_validation` (legal from `passed`/`failed`, independent of evidence grade), `archive_validation`, `assign_evidence_grade` (bookkeeping only, never changes status), `summarize_monitoring`.

**Future integration** (`docs/47` §9): Hypothesis Engine (M28) supplies `related_hypothesis_id` as a plain caller-supplied value; a future Monte Carlo Engine could implement `RobustnessValidator`/`StabilityValidator`; Portfolio Intelligence (M24) and a future Decision Engine are named future consumers of `grade_a`/`grade_b` validations; Research Scheduler (M26) could implement a `ResearchJobExecutor` for a validation-running research domain — none of this is wired up yet.

See the Milestone 29 completion report (root `README.md`) for the full file-by-file summary.

### Local setup

Requires `AURUM_VALIDATION_EVIDENCE_ENGINE_DATABASE_URL` (defaults to the `aurum_validation_evidence_engine` role). `grading.py` is a pure, in-memory function — no database connection needed to use it directly.
