# /docs/43-knowledge-graph.md

# Project Aurum — Knowledge Graph Foundation (Milestone 25)

| Field | Value |
|---|---|
| Document ID | DOC-43 |
| Status | APPROVED-DRAFT (new, Milestone 25; ADR-0027; implements the Knowledge Graph slice of `docs/41` §4, refined by a disclosed pull-based sync design — see ADR-0027 Context) |
| Module home | `aurum_core.knowledge_graph`; owns schema `knowledge_graph`, role `aurum_knowledge_graph` |
| Amends | `docs/03` §2/§3/§4 (`knowledge_graph` moves PLANNED → implemented); `docs/41` §4 (sync mechanism refined), §11 (roadmap reorder) |

Conventions: P-xx (DOC-02), KG-NODE-xx/KG-EDGE-xx (`docs/41` §4.2/§4.3, extended below).

---

## 1. Purpose and Honesty Statement

The Knowledge Graph is a deterministic, read-only intelligence projection over facts already owned and persisted by other modules. **It is not a database that replaces any existing module. It is not a second source of truth. It never owns business logic, never computes a market feature, never modifies research, and never modifies a portfolio decision.** Its only job is to organise, connect, and expose relationships between knowledge already recorded elsewhere — every node and every edge in this graph is a copy of, or a reference to, a fact an authoritative module already computed and persisted. If a module hasn't persisted a fact, the graph does not have it, and does not invent one to fill the gap (§8).

## 2. Scope and Non-Goals

**In scope**: relationships between hypotheses, research units, engineered feature definitions, declared feature requirements, validation results, evidence reports, strategies, strategy versions, portfolio decisions, execution results, edge observations, regime classifications (as denormalised references), instruments, datasets, and experiments — sourced exclusively from `research`, `discovery`, `feature_mining`, `challenger`, `edge`, `execution_analysis`, `portfolio`, and `marketdata`.

**Explicitly out of scope**: AI, ML, the Meta-Research Engine, the Research AI Governor, a continuous worker/scheduler, portfolio decision-making (the graph reads decisions `portfolio` already made; it never makes or influences one), live execution. No subsystem beyond `knowledge_graph` itself is introduced.

## 3. Data Model

### 3.1 `kg_nodes` (append-only)

`id` (bigint, autoincrement, PK), `node_type`, `node_key` (the natural/business key — e.g. a `hypothesis_id`), `payload` (JSONB, the projected fields, values serialised as strings where they originated as `Decimal`), `source_module`, `source_ref` (which exact source row/function produced this — the "explainable" requirement), `sync_run_id`, `synced_at`. Current state for a `(node_type, node_key)` pair is always its latest row by `id` — the same "current = latest event" discipline `discovery`/`challenger`/`portfolio` already use.

### 3.2 `kg_edges` (append-only)

`id`, `edge_type`, `from_node_type`, `from_node_key`, `to_node_type`, `to_node_key`, `payload` (JSONB), `source_module`, `source_ref`, `sync_run_id`, `synced_at`.

### 3.3 `kg_sync_runs` (append-only)

`sync_run_id` (PK), `triggered_by`, `started_at`, `completed_at`, `sources_synced` (JSONB), `node_count`, `edge_count`. A sync run is always an explicit, caller-invoked function call — never scheduled, never automatic (no continuous worker exists this milestone).

## 4. Modules

| File | Responsibility |
|---|---|
| `vocabulary.py` | Closed `NodeType`/`EdgeType` vocabularies (13 node types, 13 edge types — §5/§6) |
| `models.py`, `db.py` | ORM (`KgNodeRow`, `KgEdgeRow`, `KgSyncRunRow`) + engine/session, mirrors every other module's shape |
| `nodes.py` | `record_node`, `get_latest_node`, `list_latest_nodes_by_type` — the node read/write primitives |
| `edges.py` | `record_edge`, `list_edges_from`, `list_edges_to`, `list_edges_by_type` — the edge read/write primitives |
| `sync_hypotheses.py` | Hypothesis nodes (`research`+`discovery`) and `informed_by` edges to Feature |
| `sync_reference.py` | Feature, Dataset, Instrument, Strategy, StrategyVersion nodes — the foundational, mostly-independent node types |
| `sync_experiments.py` | Experiment nodes; `tested_by`, `sourced_from` edges |
| `sync_validation.py` | ValidationResult, EvidenceReport nodes; `validated_by`, `failed_because_of`, `promoted_from` edges |
| `sync_execution.py` | ExecutionResult, EdgeObservation nodes; `executed_as`, `observed_as`, `classified_as` edges (+ optional `execution_analysis` cost-attribution enrichment) |
| `sync_portfolio.py` | PortfolioDecision nodes; `allocated_to`, `correlated_with` edges |
| `sync.py` | `run_sync(scope, *, triggered_by)` — orchestrates every `sync_*` module in dependency order, records one `kg_sync_runs` row |
| `queries.py` | Read-only traversal/aggregation functions answering §7's example questions |

## 5. Node Vocabulary (KG-NODE register)

| ID | Node type | Source | Notes |
|---|---|---|---|
| KG-NODE-01 | Hypothesis | `research.get_hypothesis` (+ `discovery.get_research_unit` enrichment) | One identity — `discovery`'s `unit_id` **is** the `hypothesis_id` (ADR-0021) |
| KG-NODE-02 | Feature | `feature_mining.list_features()` | Definitional catalogue only, never a live value |
| KG-NODE-03 | Dataset | `marketdata.dataset_certification.get_dataset_manifest`/`get_dataset_certification_report` | Direct submodule import — see ADR-0027 Consequences item 5 |
| KG-NODE-04 | Instrument | `marketdata.instrument_registry.get_instrument_metadata` | Same note |
| KG-NODE-05 | Strategy | `challenger.get_current_champion`/`list_champions_for_strategy` | Keyed by `strategy_id` |
| KG-NODE-06 | StrategyVersion | Same source | Keyed by `(strategy_id, strategy_version)` |
| KG-NODE-07 | Experiment | `research.get_experiment` | — |
| KG-NODE-08 | ValidationResult | `research.get_report` | — |
| KG-NODE-09 | EvidenceReport | `discovery.get_status`/`list_status_history` | `evidence_grade_recorded`/`approval_recorded` events |
| KG-NODE-10 | EdgeObservation | `edge.list_edge_observations()` | The one source with genuine unfiltered full-listing |
| KG-NODE-11 | ExecutionResult | `research.list_trades_for_experiment` | Never `execution_analysis` (stateless) or `paper` (not a named integration point) |
| KG-NODE-12 | PortfolioDecision | `portfolio.get_portfolio_snapshot()` | Latest allocation/health only — `portfolio` exposes no history query |
| KG-NODE-13 | RegimeClassification | `market_regime`/`regime_record_ref` fields already on `EdgeObservation`/trade records | Denormalised reference, not an `intelligence` import |

`Research Agent` (`docs/41`'s eighth type) has no source until Meta-Research/Governor exist — reserved, not implemented.

## 6. Edge Vocabulary (KG-EDGE register)

| ID | Edge type | From → To | Source |
|---|---|---|---|
| KG-EDGE-01 | `tested_by` | Hypothesis → Experiment | `ExperimentRecord.hypothesis_id` |
| KG-EDGE-02 | `informed_by` | Hypothesis → Feature | `ResearchUnit.required_features` |
| KG-EDGE-03 | `validated_by` | Experiment → ValidationResult; Hypothesis → EvidenceReport | `ReportRow.experiment_id`; evidence-grade event |
| KG-EDGE-04 | `superseded_by` | Dataset → Dataset | **Declared, not populated** — `marketdata` exposes no public read accessor for `dataset_supersessions` (ADR-0027) |
| KG-EDGE-05 | `correlated_with` | Strategy ↔ Strategy | `portfolio.compute_strategy_correlation` (reused directly, not reimplemented) — keyed by bare `strategy_id`, since that is `portfolio`'s own granularity |
| KG-EDGE-06 | `failed_because_of` | Experiment → ValidationResult (verdict=reject) | `ReportRow.verdict`/`.failed_checks` |
| KG-EDGE-07 | `promoted_from` | StrategyVersion → Hypothesis | `challenger.get_challenger(champion.source_challenger_id).hypothesis_id` + `get_latest_promotion_decision` |
| KG-EDGE-08 | `allocated_to` | PortfolioDecision → Strategy | `ALLOCATION_COMPUTED` payload — keyed by bare `strategy_id`, same granularity note as KG-EDGE-05 |
| KG-EDGE-09 | `sourced_from` | Experiment → Dataset | `ExperimentRecord.dataset_manifest_id` |
| KG-EDGE-10 | `executed_as` | Experiment → ExecutionResult | `TradeRow.experiment_id` |
| KG-EDGE-11 | `observed_as` | ExecutionResult → EdgeObservation | matched `experiment_id`/`hypothesis_id` |
| KG-EDGE-12 | `classified_as` | ExecutionResult/EdgeObservation → RegimeClassification | `regime_record_ref`/`market_regime` |
| KG-EDGE-13 | `references_instrument` | Dataset → Instrument | `canonical_instrument` == `canonical_symbol` |

Every edge's `payload` names the exact source field it was built from — a reviewer never has to trust an inference (P-11, "explainable").

## 7. Query Layer and Example Questions

`queries.py` never recomputes a metric — it traverses already-synced `kg_nodes`/`kg_edges` rows and, where aggregation is needed, performs a plain sum/average/group-by over fields the source module already computed (e.g. `EdgeObservation.r_multiple`), never a re-derivation of Sharpe/Kelly/robustness scores those source modules already own.

| Question | Answered by |
|---|---|
| Which features contributed to this strategy? | Traverse StrategyVersion → (`promoted_from`) → Experiment → (`tested_by` reverse) → Hypothesis → (`informed_by`) → Feature |
| Which hypotheses produced this edge? | `EdgeObservation.hypothesis_id` direct field lookup |
| Which evidence caused promotion? | StrategyVersion → (`promoted_from`) → Experiment/Challenger event payload → EvidenceReport/ValidationResult |
| Which strategies share similar features? | Fan-in query: two Hypotheses (and therefore two Strategies) both `informed_by` the same Feature node |
| Which regimes benefit each strategy? | Group `EdgeObservation`/`ExecutionResult` nodes by `classified_as` RegimeClassification, aggregate `r_multiple` per strategy |
| Which datasets were used? | Experiment → (`sourced_from`) → Dataset |
| Which experiments failed? | Experiment → (`failed_because_of`) → ValidationResult where `verdict == "reject"` |
| Which research produced the highest long-term value? | Rank Hypotheses by the sum/average of `r_multiple` across every `EdgeObservation` reachable via `tested_by`/`observed_as` — a plain aggregation over already-recorded numbers, never a new scoring formula |

## 8. What the Graph Honestly Cannot Show (disclosed gaps, not silent omissions)

- **Computed feature-importance scores** (Information Coefficient, Mutual Information, ...): `discovery.feature_importance` computes these over caller-supplied, non-persisted samples — no row anywhere records a result. The graph shows the *declared* Hypothesis→Feature relationship (`required_features`) only, never a computed importance number.
- **`execution_analysis` attribution**: persisted nowhere (ADR-0020's "no database of its own" design). Shown only when a caller supplies already-computed `TradeExecutionRecord`s to `sync_execution.py` for enrichment — never fetched autonomously.
- **`edge.reports`' computed statistics** (Sharpe, robustness score, edge-stability score, ...): never persisted by `edge` itself — only raw `EdgeObservation` rows are.
- **Full history from `portfolio`**: `portfolio.get_portfolio_snapshot()` exposes only the latest allocation/health event — the graph's `PortfolioDecision` nodes reflect current state, not a full timeline, until `portfolio` itself grows a history query (a `portfolio` decision, not this milestone's to make).
- **Dataset supersession** (`superseded_by`, KG-EDGE-04): declared in the vocabulary for schema completeness but never populated — `marketdata` exposes no public read accessor for `dataset_supersessions` (only `supersede_dataset`, a write function).
- **StrategyVersion-level correlation/allocation precision**: `correlated_with` and `allocated_to` (KG-EDGE-05/08) target the `strategy` node type, not `strategy_version` — `portfolio`'s own records are keyed by bare `strategy_id` only, and this graph never invents a version-level precision the source data does not carry.
- **`discovery.list_research_units()` self-discovery can degrade to empty**: that function raises if any research-unit row in the shared database lacks lifecycle history (a pre-existing condition, not introduced here — see ADR-0027 Consequences item 9). `sync_hypotheses` catches this and falls back to caller-supplied `hypothesis_ids` only rather than crashing the whole sync; a reviewer should not read a zero self-discovered count as "no hypotheses exist."

## 9. Import Contract

`knowledge_graph` may import (direct): `common`, `research`, `discovery`, `feature_mining`, `challenger`, `edge`, `execution_analysis`, `portfolio`, `marketdata` (all read-only; `allow_indirect_imports=True`, same precedent as `discovery`/`portfolio`'s own contracts). Forbidden, directly: everything else. No module imports `knowledge_graph` back.

## 10. Testing and Verification

Unit tests cover each `sync_*` module against real, seeded upstream rows (registering a hypothesis, an experiment, a champion, etc., then syncing and asserting the resulting node/edge rows). Query tests cover every row in §7's table. Schema/role grant audit (`test_knowledge_graph_schema_grants.py`); migration idempotency (`test_knowledge_graph_migration.py`); a structural test proves none of the eight source modules import `knowledge_graph` back (mirrors Milestone 24's `test_portfolio_risk_integration.py::test_risk_module_does_not_import_portfolio`).

## 11. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §3 Data model | Migration `0027` | T-SCHEMA (grants), migration idempotency |
| §5/§6 Vocabulary | `docs/41` §4.2/§4.3 (extended) | Per-`sync_*` unit tests |
| §7 Queries | — | `test_knowledge_graph_queries.py` |
| §8 Disclosed gaps | ADR-0027 Consequences 3–4 | Tests assert `None`/absence, never a fabricated value |

---
*End of DOC-43.*
