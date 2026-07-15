execution_analysis — the Execution Attribution and Realised Edge Decomposition engine: a deterministic analytical layer that explains exactly where a completed trade's realised R came from and where it was lost (spread, slippage, commission, financing, execution timing) — Milestone 19, ADR-0020. Owns no schema, no table, no migration (see "Schema-less design" below). No AI, no LLM, no machine learning, no optimisation, no probabilistic randomness anywhere in this package — every calculation is exact `Decimal` arithmetic over an already-supplied `TradeExecutionRecord`. **It never alters execution behaviour** — it has no import path to `research`, `paper`, `risk`, or any live-adjacent module, and writes nothing anywhere.

## Status (Milestone 19 — Execution Attribution and Realised Edge Decomposition)

`execution_analysis` is new this milestone. It imports only `common`/`edge` (for evidence-grading reuse — `edge.evidence.evaluate_evidence_status`), mirroring `probability`'s own exact import-boundary precedent (Milestone 18); no other module imports it back.

- **`models.py`**: `TradeExecutionRecord` (the one input shape this whole module consumes — see "Honesty notes" below), `ExecutionAttribution`, `AttributionWaterfall`, `ExecutionQualityStats`, `GroupedExecutionAttribution`, `RankedExecutionGroup`, `RankedTrade`.
- **`execution_costs.py`**: per-trade attribution — expected/actual entry and exit, gross R, net R, spread/slippage/commission/financing cost, total execution cost, execution efficiency %, edge retained %.
- **`attribution.py`**: the full six-step waterfall (Expected Edge → Spread → Slippage → Commission → Financing → Timing → Net Realised Edge), with `timing_r` as a disclosed residual that makes the waterfall telescope to the ground-truth `net_r` *exactly*, in exact `Decimal` arithmetic — proven directly by test.
- **`quality.py`**: average/median/worst/best slippage, spread statistics, a cost-distribution histogram, fill consistency, an execution-stability index (this module's own coefficient-of-variation-based definition), and the three group-level averages (`average_total_execution_cost_r`, `average_edge_retained_pct`, `average_commission_r`) `reports.py`'s rankings are built on.
- **`filters.py`**: eight conditioning dimensions (Strategy, Regime, Session, Weekday, Instrument, Confidence Bucket, Risk Profile, Time Window) — mirrors `probability.filters`' own grouping-key conventions (same `"unknown"` fallback, same equal-width bucket boundaries, same resolver-based Risk Profile) applied to `TradeExecutionRecord`.
- **`validation.py`**: `MIN_SAMPLE_SIZE_FOR_EXECUTION_ANALYSIS` (30, matching `edge`/`probability`'s own convention) and evidence-grade delegation to `edge.evidence`.
- **`reports.py`**: eight conditional reports plus nine ranking reports (highest/lowest execution quality, highest/lowest cost strategies, best/worst edge retention, largest slippage/commission/spread events) and `generate_execution_attribution_report`, assembling everything into one `ExecutionAttributionReport`.

### Honesty notes: two genuine platform facts shaped this module's design

1. **No `CostModel`/`CostAssumptions` values are persisted anywhere queryable in this platform.** `research.experiments.ExperimentRecord.execution_model_version` records only a version *string* (`"doc-11-v1"`), never the concrete spread/slippage/commission `DecimalValue`s a `CostModel` instance held at runtime. `paper.session.PaperSession.cost_assumptions_ref` is a content-addressed *reference*, not the raw figures either.
2. **No confirmed overnight-financing/swap rate exists for any broker this platform has evaluated** — `paper.ledger.record_swap_charge`'s own docstring states this explicitly.

Because of both facts, `TradeExecutionRecord` is an explicitly caller-assembled input — this module never reaches into `research`/`paper` to "discover" a trade's cost breakdown (it has no import path to either). A caller who actually ran the backtest or paper session, and therefore knows these figures, supplies them; missing components (`commission_cost_r`, `financing_cost_r`, etc.) are treated as an honestly-unknown zero contribution, never fabricated as a guessed non-zero value (see `execution_costs.py`'s own module docstring for the precise rule).

### Disclosed limitation: partial fills are not modelled

`docs/11` §6: "Not modelled... every order is simulated as filling completely... or not at all." `TradeExecutionRecord.requested_size`/`.filled_size` exist for forward-compatibility with a future partial-fill-capable venue, but no cost computation in this module currently depends on them.

See the Milestone 19 completion report (root `README.md`) for the full file-by-file summary.

### Local setup

Needs no database URL of its own — `execution_analysis` never opens a connection; a caller supplies the `TradeExecutionRecord` list.
