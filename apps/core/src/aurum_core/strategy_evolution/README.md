strategy_evolution — the Strategy Evolution Engine foundation: manages the complete deterministic lifecycle of candidate research strategies (Milestone 34; ADR-0036; `docs/52`). Owns schema `strategy_evolution`. **Not a strategy discovery engine, not parameter optimisation, not ML/AI, not backtesting, not alpha generation.** It imports nothing beyond `common` — the same strictest-leaf import contract every module since `research_scheduler` already has.

## Status (Milestone 34 — Strategy Evolution Engine foundation)

`strategy_evolution` is new this milestone.

- **Not a duplicate of four pre-existing systems**: `aurum_core.strategies` (real executable code), `registry.strategies` (deployment version/activation-state catalogue for that real code), `challenger` (champion/challenger promotion via real backtest execution), and `discovery` (an eight-stage research-unit promotion lifecycle fused to a hypothesis). See ADR-0036 Context for the full disclosure. None is imported.
- **Three entities**: `Strategy` (lifecycle-bearing), `StrategyRevision` and `StrategyEvaluation` (both lifecycle-less, one-to-many — doubling `research_registry.ExperimentResult`'s "no event log" pattern).
- **`lifecycle.py`**: `StrategyStatus` (7 values, closed `Literal`) with an explicit `_LEGAL_TRANSITIONS` table and `LifecycleError` (`candidate`→`draft`→`under_review`→`validated`→`promoted`/`rejected`→`archived`). `archived` reachable from every non-terminal status via the same single `archive_strategy()`.
- **`REVISED` is a dual-role event kind** — a first for this arc: on a strategy's first recorded revision, it advances `candidate`→`draft`; every subsequent revision is bookkeeping-only. This is how all nine named events map with zero additive kinds needed, a fourth consecutive milestone with this property.
- **`revision_number` is always module-computed** (`len(existing revisions) + 1`), never caller-supplied — mirrors `research.experiments.create_experiment`'s own disclosed precedent for `trial_number`.
- **`result` is a fully open, unvalidated `str`** with no published `KNOWN_*` set — the instruction names no illustrative values, mirroring `research_registry.outcome`'s identical resolution.
- **`models.py`, `db.py`**: `StrategyRow` (insert-only) + `StrategyEventRow` (append-only, `kind`-discriminated) + `StrategyRevisionRow`/`StrategyEvaluationRow` (insert-only, **no companion event tables**) + engine/session.
- **`events.py`**: the low-level `record_event`/`list_events_for_strategy` primitives, plus the nine named domain-event dataclasses.
- **`evidence.py`**: `attach_evidence` — appends `EvidenceReference` pointers (open `kind` + `reference_id` + optional description) to a strategy's event log. Seven known evidence sources documented (adds `research_registry` to `market_universe`'s six). Scoped to `Strategy` only.
- **`repository.py`**: `Strategy`/`StrategyRevision`/`StrategyEvaluation` — the assembled read models. Query functions: `list_by_status`, `list_by_hypothesis`, `list_by_relationship`, `list_by_experiment`, `list_promoted`, `list_rejected`, `list_archived`, `list_awaiting_review`, `list_revisions_by_strategy`, `list_latest_revisions`, `list_evaluations_by_strategy`.
- **`strategies.py`**: `create_strategy` (reaches only `candidate` — always registers, no gate; validates `parent_strategy_id` exists if supplied — the one same-module reference in this entity).
- **`revisions.py`**: `create_revision` (module-computed `revision_number`; legal any time before `archived`; conditionally advances `candidate`→`draft` on the first call).
- **`evaluations.py`**: `record_evaluation` (requires `under_review` status, mirrors `research_registry.record_result`'s identical gate).
- **`monitoring.py`**: `submit_for_review`, `validate_strategy`, `promote_strategy` (identity-gated), `reject_strategy`, `archive_strategy`, `summarize_monitoring`.

**Future integration** (`docs/52` §8): Alpha Discovery (future, the actual decision-maker), Relationship Discovery Engine, Hypothesis Engine, Validation & Evidence Engine, Monte Carlo & Scenario Engine, Behavioural Finance, Market Universe, Research Registry, `registry.strategies`, `challenger` are each named future consumers — none of this is wired up yet.

See the Milestone 34 completion report (root `README.md`) for the full file-by-file summary.

### Local setup

Requires `AURUM_STRATEGY_EVOLUTION_DATABASE_URL` (defaults to the `aurum_strategy_evolution` role). `lifecycle.py`/`classification.py` are pure, in-memory — no database connection needed to use either directly.
