# Architecture Decision Records

| ADR | Title | Status | Date |
|---|---|---|---|
| [ADR-0001](adr-0001-documentation-renumbering.md) | Documentation renumbering (docs 15–18 reassignment) | **Approved** | 2026-07-10 |
| [ADR-0002](adr-0002-regime-taxonomy.md) | Market regime taxonomy: ten-regime, two-tier scheme | **Approved** | 2026-07-10 |
| [ADR-0003](adr-0003-numeric-determinism-representation.md) | Numeric determinism representation: exact prices (mantissa + scale, never float) | **Approved** | 2026-07-10 |
| [ADR-0004](adr-0004-fingerprint-feature-tuple.md) | Reproducibility fingerprint: feature version tuple | **Approved** | 2026-07-10 |
| [ADR-0005](adr-0005-unified-parameter-registry.md) | Unified parameter registry governance (DOC-14/17/18) | **Candidate** — requirement recorded, implementation approach not yet decided | opened 2026-07-10 |
| [ADR-0006](adr-0006-correlation-id-and-event-identifier-semantics.md) | Correlation-ID and event-identifier semantics (12 named v1 events) | **Approved** | 2026-07-10 |
| [ADR-0007](adr-0007-event-timestamp-semantics.md) | Event timestamp semantics (`close_time`/`evaluation_time`/`effective_at`/`occurred_at`) | **Approved** | 2026-07-10 |
| [ADR-0008](adr-0008-identifier-formats.md) | Identifier formats (`correlation_id`, `halt_id`, `candle_id`, `record_id`, `fingerprint_ref`) | **Candidate** — requirement recorded, no format chosen; does not block Sprint 1 Ticket 3 | opened 2026-07-10 |
| [ADR-0009](adr-0009-marketdata-identifier-construction.md) | Marketdata identifier construction (`candle_id`, `DataRegionRef`) — resolves ADR-0008's producer-owned follow-up for these two | **Approved** — `docs/06` now exists (2026-07-11) and confirms nothing about the vendor changes this construction | opened 2026-07-10, ratified 2026-07-11 |
| [ADR-0010](adr-0010-computed-feature-numeric-determinism.md) | Numeric determinism for computed feature values (`DecimalValue`, mantissa + scale, never float) — resolves the DOC-18 §8.3 open item ADR-0003 deliberately left open | **Approved** | 2026-07-11 |
| [ADR-0011](adr-0011-regime-record-identifier-amendment.md) | Regime Record identifier amendment (`correlation_id` → `classification_ref`) — resolves the ADR-0006/docs/17 conflict | **Approved** | 2026-07-11 |
| [ADR-0012](adr-0012-parameter-registry-unification.md) | Parameter registry unification (FP-xx absorbs; `registry.parameters`/`parameter_versions`) — implements ADR-0005's recorded requirement | **Approved** | 2026-07-11 |
| [ADR-0013](adr-0013-shadow-trading-module.md) | Shadow Trading module (`aurum_core.shadow`, new schema `shadow`) — observation-only pipeline orchestration against live data, no orders/publication | **Approved** | 2026-07-13 |
| [ADR-0014](adr-0014-paper-trading-module.md) | Paper Trading module (`aurum_core.paper`, new schema `paper`) — simulated brokerage (accept/reject/fill/cancel/expire orders) and append-only portfolio ledger, no real broker/money | **Approved** | 2026-07-13 |
| [ADR-0015](adr-0015-champion-challenger-research-laboratory.md) | Champion-Challenger Research Laboratory (`aurum_core.challenger`, new schema `challenger`) — single-variable challenger enforcement, validation-pipeline orchestration, human-gated promotion recommendation, no autonomous promotion | **Approved** | 2026-07-14 |
| [ADR-0016](adr-0016-holdout-unlock-governance.md) | Holdout-unlock governance (`research.holdout_unlocks`) — deterministic, human-authorised, exactly-once-per-family holdout unlock record; strengthens `check_holdout`, does not gate `create_experiment` | **Approved** | 2026-07-14 |
| [ADR-0017](adr-0017-edge-intelligence-and-probability-calibration-engine.md) | Edge Intelligence and Probability Calibration Engine (`aurum_core.edge`, new schema `edge`) — append-only trade observations, deterministic calibration/edge/robustness metrics, recommendation-free reports; common-only imports, no module imports `edge` | **Approved** | 2026-07-15 |
| [ADR-0018](adr-0018-deterministic-edge-evidence-pipeline.md) | Deterministic Edge Evidence Pipeline (`edge.ingestion`/`edge.evidence`) — pull-based, idempotent conversion of completed `research`/`paper` trades into `EdgeObservation`s; widens `edge`'s import boundary to `research`/`paper` (read-only), no change to execution/fills/probabilities/regime classification | **Approved** | 2026-07-16 |
| [ADR-0019](adr-0019-probability-decision-engine.md) | Probability Decision Engine (`aurum_core.probability`, no new schema) — deterministic Beta-Binomial Bayesian win-probability estimation and confidence intervals over `edge`'s already-persisted observations; first module to import `edge` (read-only); no AI/ML/randomness | **Approved** | 2026-07-17 |
| [ADR-0020](adr-0020-execution-attribution-and-edge-decomposition.md) | Execution Attribution and Realised Edge Decomposition (`aurum_core.execution_analysis`, no new schema) — deterministic per-trade cost attribution, six-step waterfall decomposition, execution-quality metrics, over an explicitly caller-assembled `TradeExecutionRecord` (no `CostModel`/financing value is persisted anywhere in this platform to read autonomously); analytical layer only, never alters execution behaviour | **Approved** | 2026-07-18 |
| [ADR-0021](adr-0021-research-discovery-framework.md) | Research Discovery Framework / Alpha Laboratory (`aurum_core.discovery`, new schema `discovery`) — research-unit registration reusing `research.hypotheses`, closed Version-1 instrument scope, generic feature experiments, deterministic (non-ML) feature-importance statistics, nine-method validation framework including seeded permutation testing, evidence-driven and human-gated eight-stage promotion lifecycle | **Approved** | 2026-07-16 |

Format: one file per ADR, `adr-NNNN-title.md`. An ADR becomes immutable once its status is **Approved** (DOC-02 P-06 spirit); ADRs in **OPEN** or **Candidate** status are still subject to revision.

## Notes

- ADR-0003 is scoped to exact, vendor-sourced decimal prices only (`aurum_contracts.price.Price`, implemented Sprint 1 Ticket 3). ADR-0010 (2026-07-11) resolves the sibling question for derived/computed feature values (`aurum_contracts.decimal_value.DecimalValue`).
- ADR-0005 recorded a requirement, not a design; ADR-0012 (2026-07-11) supersedes it with the actual mechanism (FP-xx absorbs DOC-14/17's parameters).
- ADR-0006's regime-record conflict is resolved by ADR-0011 (2026-07-11): `docs/17` §8's field is renamed `classification_ref`.
- Every ADR above is cross-referenced from the document(s) it amends. See each ADR's "Amends" / "Concerns" field for the exact sections touched.
