research_registry — the Research Experiment Registry foundation: the permanent institutional memory of Aurum (Milestone 33; ADR-0035; `docs/51`). Owns schema `research_registry`. **Not an experiment executor, not optimisation, not AI, not statistical calculation.** It imports nothing beyond `common` — the same strictest-leaf import contract `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine`/`behavioural_finance`/`market_universe` already have.

## Status (Milestone 33 — Research Experiment Registry foundation)

`research_registry` is new this milestone.

- **The platform's first module-agnostic cross-cutting research ledger**: unlike every prior module, this one is meant to record research performed *by any other module*, via an open `source_module` field. Deliberately separate from `research.experiments` (M4, narrow, hypothesis-gated, wired directly into `research.execution`/`research.hypotheses`/`research.metrics`) and `registry` (M1, strategy/config/risk-profile versioning) — see ADR-0035 Context.
- **`lifecycle.py`**: `ExperimentStatus` (7 values, closed `Literal`) with an explicit `_LEGAL_TRANSITIONS` table and `LifecycleError`. `archived` reachable from every non-terminal status via the same single `archive_experiment()` — read as the instruction's happy-path diagram, not an exhaustive enumeration.
- **`classification.py`**: `KNOWN_SOURCE_MODULES` (documentation only, never a gate) + `validate_confidence` (pure range guard, not a statistical model).
- **`experiment_type`/`outcome`/`validation_status` are all open, unvalidated `str`s with no published `KNOWN_*` set** — the instruction names no illustrative values for any of the three.
- **`models.py`, `db.py`**: `ExperimentRow` (insert-only) + `ExperimentEventRow` (append-only, `kind`-discriminated) + `ExperimentResultRow` (insert-only, **no companion event table — a first for this arc**) + engine/session.
- **`events.py`**: the low-level `record_event`/`list_events_for_experiment` primitives, plus the nine named domain-event dataclasses the instruction asked for — zero additive kinds needed, the third consecutive milestone with this property.
- **`evidence.py`**: `attach_evidence` — appends `EvidenceReference` pointers (open `kind` + `reference_id` + optional description) to an experiment's event log. Six known evidence sources documented (adds `market_universe` to `behavioural_finance`'s five).
- **`repository.py`**: `ResearchExperiment`/`ExperimentResult` — the assembled read models. Query functions: `list_by_status`, `list_by_module`, `list_by_hypothesis`, `list_by_relationship`, `list_recently_completed`, `list_approved`, `list_rejected`, `list_archived`, `list_results_by_experiment`.
- **`experiments.py`**: `create_experiment` (reaches only `created` — always registers, no gate).
- **`results.py`**: `record_result` (requires `completed` status; `ExperimentResult` has no lifecycle of its own — multiple results per experiment are legal).
- **`monitoring.py`**: `start_experiment`, `complete_experiment`, `review_experiment`, `approve_experiment` (identity-gated, mirrors every prior "acceptance"-shaped precedent), `reject_experiment`, `archive_experiment`, `summarize_monitoring`.

**Future integration** (`docs/51` §8): Relationship Discovery Engine, Hypothesis Engine, Validation & Evidence Engine, Monte Carlo & Scenario Engine, Behavioural Finance, Market Universe are each named future `source_module`/evidence-`kind` values — none of this is wired up yet.

See the Milestone 33 completion report (root `README.md`) for the full file-by-file summary.

### Local setup

Requires `AURUM_RESEARCH_REGISTRY_DATABASE_URL` (defaults to the `aurum_research_registry` role). `lifecycle.py`/`classification.py` are pure, in-memory — no database connection needed to use either directly.
