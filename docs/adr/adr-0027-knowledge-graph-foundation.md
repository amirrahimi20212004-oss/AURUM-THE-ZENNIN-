# ADR-0027 — Knowledge Graph Foundation (Milestone 25)

| Field | Value |
|---|---|
| ADR ID | ADR-0027 |
| Status | **Approved** — with two disclosed refinements to ADR-0025/`docs/41` §4 (Consequences items 1–2, both forced by this milestone's own constraints, neither a re-architecture) |
| Date | 2026-07-25 |
| Amends | `docs/03-system-architecture.md` §2/§3/§4 (`knowledge_graph` moves from PLANNED to implemented); `docs/41-self-improving-research-operating-system.md` §4 (sync mechanism refined) and §11 (roadmap reorder disclosed) |
| Creates | `docs/43-knowledge-graph.md`; `aurum_core.knowledge_graph` (new schema `knowledge_graph`, new role `aurum_knowledge_graph`) |
| Concerns | Milestone 25 (project sequence), exactly the scope the user's own instruction approved — no AI, no ML, no Meta-Research, no Governor, no continuous worker, no portfolio decisions, no live execution |

## Context

The user asked for the Knowledge Graph next, calling it "Milestone 25." Two things needed reconciling before writing code, per this engagement's own standing discipline of surfacing tension rather than silently absorbing it.

**Roadmap ordering.** `docs/41` §11's own internal M24–M31 labels proposed Portfolio (M24, done) → real multi-year dataset acquisition (M25) → continuous worker/scheduler (M26) → Knowledge Graph (M27). The user has chosen to build the Knowledge Graph next instead. This is not a contradiction to block on — the project's own sequential Milestone-N numbering (the one used in every ADR's own header field, currently at 24 after Portfolio) simply continues to whatever is built next, and the user is the one who decides what that is. `docs/41` §11 is amended to record the actual build order; dataset acquisition and the continuous worker are deferred, not abandoned.

**Push (event-bus) vs. pull (direct read) projection.** `docs/41` §4 specified the Knowledge Graph as importing only `common`, populated by subscribing to lifecycle events that `discovery`/`edge`/`challenger`/`portfolio` would be *extended* to publish. That extension never happened — and this milestone's own instruction says "do not modify unrelated modules." Those two facts together make the originally-specified push design impossible to build right now without contradicting the instruction that authorizes it. The alternative already used by every analytical module in this platform (`probability`, `execution_analysis`, `discovery`, `portfolio` itself) is a **pull-based, read-only projection**: import each source module's own already-existing public read interface directly, call only functions that already exist, write nothing back. This satisfies every constraint simultaneously — genuine integration with the eight named modules, zero modification to any of them, no circular imports (none of the eight import `knowledge_graph`), and "event-sourced *where appropriate*" (the Knowledge Graph's own storage remains append-only and sync-run-versioned, satisfying that principle for the graph's own persistence, even though the *source* mechanism is pull rather than push). This is recorded here as a deliberate, disclosed refinement of `docs/41` §4 — the destination architecture (event-sourced from real lifecycle event producers) remains the long-term target for a future milestone once `discovery`/`edge`/`challenger`/`portfolio` are actually extended to publish; this milestone builds the honest version of what exists today.

## Decision

### Module and schema

Add `aurum_core.knowledge_graph` — new schema `knowledge_graph`, new least-privilege role `aurum_knowledge_graph` (`SELECT, INSERT` only). Three tables, all append-only:

- `kg_nodes` — one row per node observation. `node_type`, `node_key` (the natural/business key, e.g. a `hypothesis_id`), `payload` (JSONB, the projected fields), `source_module`, `source_ref` (which exact source row/function produced this), `sync_run_id`, `synced_at`. Current state for a `(node_type, node_key)` pair is always its latest row — the same "current = latest event" discipline every append-only schema in this platform already uses.
- `kg_edges` — one row per edge observation. `edge_type`, `from_node_type`/`from_node_key`, `to_node_type`/`to_node_key`, `payload` (JSONB, e.g. a correlation coefficient), `source_module`, `source_ref`, `sync_run_id`, `synced_at`.
- `kg_sync_runs` — one row per deterministic sync pass. `sync_run_id` (primary key), `triggered_by`, `started_at`, `completed_at`, `sources_synced` (JSONB), `node_count`, `edge_count`. Never scheduled, never automatic — there is no continuous worker this milestone (explicitly excluded). A sync run is always an explicit, caller-invoked function call.

### Node vocabulary (KG-NODE register, extends `docs/41` §4.2)

Every entry below is sourced from an already-persisted row or an already-existing read function in one of the eight named modules — nothing is computed by the Knowledge Graph itself.

| ID | Node type | Source (module.function or table) |
|---|---|---|
| KG-NODE-01 | Hypothesis | `research.get_hypothesis`/`research.latest_status` (+ `discovery.get_research_unit` enrichment when a matching `unit_id` exists — one identity, per ADR-0021's own "unit_id **is** the hypothesis_id" design) |
| KG-NODE-02 | Feature | `feature_mining.list_features()` — the definitional catalogue (feature id/category/version), never a live per-candle value |
| KG-NODE-03 | Dataset | `marketdata.dataset_certification.get_dataset_manifest`/`get_dataset_certification_report` (direct submodule import — `marketdata/__init__.py` does not yet re-export Milestone 23's surface; a pre-existing gap in `marketdata`, not fixed here, since fixing it would modify an unrelated module) |
| KG-NODE-04 | Instrument | `marketdata.instrument_registry.get_instrument_metadata` (same direct-import note) |
| KG-NODE-05 | Strategy | `challenger.list_champions_for_strategy`/`get_current_champion`, keyed by `strategy_id` |
| KG-NODE-06 | StrategyVersion | Same source, keyed by `(strategy_id, strategy_version)` |
| KG-NODE-07 | Experiment | `research.get_experiment` (via `research.experiments.ExperimentRecord`) |
| KG-NODE-08 | ValidationResult | `research.get_report` |
| KG-NODE-09 | EvidenceReport | `discovery.get_status`/`discovery.list_status_history` (`evidence_grade_recorded`/`approval_recorded` events) |
| KG-NODE-10 | EdgeObservation | `edge.list_edge_observations()` (no filter — the one source module with genuine full-listing) |
| KG-NODE-11 | ExecutionResult | `research.list_trades_for_experiment` (never `paper` or `execution_analysis` — see Consequences item 3) |
| KG-NODE-12 | PortfolioDecision | `portfolio.get_portfolio_snapshot()` (`latest_allocation`/`latest_health_report`) |
| KG-NODE-13 | RegimeClassification | Denormalised `market_regime`/`regime_record_ref` string fields already present on `EdgeObservation`/`research.trades` rows — **not** a direct `intelligence` import (`intelligence` is not one of the eight named modules; regime information the platform already denormalises into `edge`/`research` records is sufficient and keeps the import list exactly as specified) |

`Research Agent` (`docs/41`'s eighth original type) is deliberately absent — it has no source until the Governor/Meta-Research milestones exist (explicitly excluded here).

### Edge vocabulary (KG-EDGE register, extends `docs/41` §4.3)

| ID | Edge type | From → To | Source |
|---|---|---|---|
| KG-EDGE-01 | `tested_by` | Hypothesis → Experiment | `ExperimentRecord.hypothesis_id` |
| KG-EDGE-02 | `informed_by` | Hypothesis → Feature | `discovery.ResearchUnit.required_features` |
| KG-EDGE-03 | `validated_by` | Experiment → ValidationResult; Hypothesis → EvidenceReport | `ReportRow.experiment_id`; `evidence_grade_recorded` event |
| KG-EDGE-04 | `superseded_by` | Dataset → Dataset | **Declared, not populated** — `marketdata` exposes no public read accessor for `dataset_supersessions`, only a write function (`supersede_dataset`) |
| KG-EDGE-05 | `correlated_with` | Strategy ↔ Strategy | **Reuses** `portfolio.compute_strategy_correlation` directly (never a second Pearson-correlation implementation); keyed by bare `strategy_id`, `portfolio`'s own granularity |
| KG-EDGE-06 | `failed_because_of` | Experiment → ValidationResult (verdict=reject) | `ReportRow.verdict`/`.failed_checks` |
| KG-EDGE-07 | `promoted_from` | StrategyVersion → Hypothesis | `champion.source_challenger_id` → `challenger.get_challenger(...).hypothesis_id` + `get_latest_promotion_decision` |
| KG-EDGE-08 | `allocated_to` | PortfolioDecision → Strategy | `ALLOCATION_COMPUTED` event payload (`eligible_strategy_ids`, `budgets`) — same bare-`strategy_id` granularity note as KG-EDGE-05 |
| KG-EDGE-09 | `sourced_from` | Experiment → Dataset | `ExperimentRecord.dataset_manifest_id` |
| KG-EDGE-10 | `executed_as` | Experiment → ExecutionResult | `TradeRow.experiment_id` |
| KG-EDGE-11 | `observed_as` | ExecutionResult → EdgeObservation | matched on `experiment_id`/`hypothesis_id` present on both |
| KG-EDGE-12 | `classified_as` | ExecutionResult/EdgeObservation → RegimeClassification | `regime_record_ref`/`market_regime` fields |
| KG-EDGE-13 | `references_instrument` | Dataset → Instrument | `canonical_instrument` == `canonical_symbol` match |

Every edge's `payload` records exactly which source field produced it — "explainable" (a stated principle of this milestone) means a reviewer can always answer "why does this edge exist" by reading one JSONB field, never by trusting an inference.

### Sync mechanism — explicit, caller-driven, never autonomous discovery beyond what a source module already lists

`research` (hypotheses/experiments/trades/reports) and `marketdata` (datasets/instruments) expose only single-key lookups in their public interfaces (`get_hypothesis`, `get_experiment`, `list_trades_for_experiment`, `get_dataset_manifest`, ...) — **no** "list every hypothesis" function exists anywhere in this platform. `discovery.list_research_units()`, `edge.list_edge_observations()` (unfiltered), `feature_mining.list_features()`, and `portfolio.list_registered_strategies()` do support full listing. The sync orchestrator (`knowledge_graph.sync.run_sync`) therefore takes an explicit `SyncScope` (caller-supplied hypothesis/experiment/dataset ids) for the modules that require one, and self-discovers from the four that support full listing — the identical "explicit input, never autonomously fetched" discipline `risk.AccountState`/`execution_analysis.TradeExecutionRecord`/`portfolio.performance`'s optional `execution_records` parameter already established. This is not a workaround; it is this platform's own most consistent architectural pattern, applied at the graph's ingestion boundary too.

### Import contract (real, added to `pyproject.toml`)

| Module | May import (direct) | Forbidden |
|---|---|---|
| `knowledge_graph` | `common`, `research`, `discovery`, `feature_mining`, `challenger`, `edge`, `execution_analysis`, `portfolio`, `marketdata` (all read-only; `allow_indirect_imports=True`, same precedent `discovery`/`portfolio` already need) | everything else, directly — `api`, `ai_gateway`, `risk`, `strategies`, `pipeline`, `signals`, `learning`, `shadow`, `paper`, `probability`, `intelligence`, `registry`, `audit`, `feature_mining`'s own further reach (n/a), `meta_research` |

No module imports `knowledge_graph` back — it is a pure leaf consumer, symmetric to how `portfolio` is one hop further out from `risk`.

### Explicitly out of scope (restated from the user's instruction, binding)

AI, ML, Meta-Research, Research AI Governor, a continuous worker/scheduler, portfolio decision-making (the graph only *reads and records* portfolio decisions already made by `portfolio`, it never makes or influences one), live execution. The graph never computes a market feature, never re-derives a validation verdict, never re-scores an edge — every numeric field it stores is a copy of a value an authoritative module already computed and persisted.

## Consequences

1. **`docs/41` §4 is refined, not overridden**: the destination push/event-sourced architecture remains the documented long-term target (a future milestone, once `discovery`/`edge`/`challenger`/`portfolio` are extended to publish lifecycle events); this milestone builds the pull-based version that is actually buildable today without modifying those four modules.
2. **`docs/41` §11's roadmap is reordered**: Knowledge Graph is Milestone 25 (built now); real multi-year dataset acquisition and the continuous worker/scheduler (previously labelled M25/M26) are deferred, renumbered in the amended table, not abandoned.
3. **"Execution results" and "edge reports" are sourced narrower than their plain-English names suggest, disclosed explicitly**: `execution_analysis` persists nothing (`docs/20`/ADR-0020's own "no database of its own" design) — `ExecutionResult` nodes source from `research.trades` instead, and `execution_analysis`'s own cost-attribution functions are called, never bypassed, only when a caller optionally supplies `TradeExecutionRecord`s for enrichment (mirrors `portfolio.performance`'s identical optional-enrichment pattern from Milestone 24). Likewise `edge.reports`' computed statistics (Sharpe, robustness score, ...) are never persisted anywhere in `edge` — `EdgeObservation` (the one real table `edge` owns) is the node source instead.
4. **"Feature importance" is a documented gap, not a silently-dropped requirement**: `discovery.feature_importance` computes Information Coefficient/Mutual Information/etc. over caller-supplied, non-persisted samples — no row anywhere records a computed importance score. The graph therefore projects the *declared* relationship ("this hypothesis requires this feature," from `research_units.required_features`) but not a *computed* importance score. Persisting importance scores is a `discovery` decision for a future ADR, not something this milestone fabricates a workaround for.
5. **Direct submodule imports into `marketdata.dataset_certification`/`instrument_registry`** are used because `marketdata/__init__.py` does not yet re-export Milestone 23's surface — a pre-existing gap, not introduced or fixed here (fixing it would modify `marketdata`, an unrelated module by this milestone's own instruction).
6. Zero changes to any of the eight integration-point modules. Zero new third-party dependencies. Zero AI/ML anywhere in `knowledge_graph`.
7. **`superseded_by` (KG-EDGE-04) is declared but not populated**: `marketdata.dataset_certification` exposes `supersede_dataset` (a write function) but no corresponding read accessor for `dataset_supersessions` — reaching into that table's ORM model directly would mean coupling to an undeclared internal, a materially different (and more invasive) choice than calling `get_dataset_manifest`/`get_instrument_metadata`, which *are* the module's own intentional, if not `__init__`-re-exported, functions. Left unpopulated and disclosed rather than worked around.
8. **`correlated_with`/`allocated_to` (KG-EDGE-05/08) target `strategy`, not `strategy_version`**: `portfolio`'s own allocation and correlation records are keyed by bare `strategy_id` only (RSK-06's single-position-at-a-time scope means `portfolio` has never needed version-level granularity) — the graph mirrors that precision exactly rather than fabricating a version qualifier the source data does not carry.
9. **A pre-existing fragility in `discovery.list_research_units()` was discovered, not introduced, by this milestone**: that function resolves each row's `promotion_status` via `discovery.get_status`, which raises `LookupError` for any research unit lacking lifecycle history. `test_discovery_migration.py`'s own raw-SQL fixture (predating this milestone) inserts exactly such a row directly into `discovery.research_units`, permanently present in the shared test database. `sync_hypotheses` therefore treats `list_research_units()` failure as "self-discovery unavailable this run" and falls back to caller-supplied `hypothesis_ids` only, rather than letting one malformed row anywhere crash the whole sync — a defensive read, not a fix to `discovery` (an unrelated module by this milestone's own instruction). Flagged here for `discovery`'s own future attention, not silently worked around without disclosure.

## Verification

Full suite (lint, typecheck, import-linter, tests) is run and reported in the Milestone 25 completion report. No commit is made per instruction.
