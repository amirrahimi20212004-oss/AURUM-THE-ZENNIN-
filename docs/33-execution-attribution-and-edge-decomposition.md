# /docs/33-execution-attribution-and-edge-decomposition.md

# Project Aurum — Execution Attribution and Realised Edge Decomposition

| Field | Value |
|---|---|
| Document ID | DOC-33 |
| Status | APPROVED-DRAFT |
| Version | 0.1.0 |
| Resolves | No blocker (mirrors `docs/29`/`docs/30`/`docs/31`/`docs/32`'s own precedent: a genuinely new analytical capability the roadmap did not previously name — see §1) |
| Written | Milestone 19, per direct instruction: "This is an analytical layer only. It must never alter execution behaviour." |
| Numbering note | The task brief that requested this document named it `docs/32-execution-attribution-and-edge-decomposition.md`; that slot was already taken by `docs/32-probability-engine.md` (Milestone 18, written and approved in an earlier session). This document is filed as `docs/33` instead — the next genuinely free slot — mirroring the disclosed renumbering precedent ADR-0001 and `docs/23`'s own filename correction already established in this repository, rather than overwriting or displacing an already-approved document. |
| Scope discipline | This document owns `aurum_core.execution_analysis`'s data model, cost-attribution formulae, the waterfall decomposition, quality metrics, conditioning dimensions, and report shapes. It does not own `edge`'s observation schema (`docs/31`) or `probability`'s Bayesian model (`docs/32`) — it consumes neither directly; it is a sibling analytical module, not a downstream consumer of either. |

Conventions: P-xx (DOC-02), B-xx (DOC-01 §7), T-xx (DOC-02 §4), ADR-0003/ADR-0010 (numeric determinism), `docs/11` (the deterministic backtest execution/cost model this document attributes costs against, unchanged by this milestone).

---

## 1. Purpose and Honesty Statement

`aurum_core.execution_analysis` exists to answer, deterministically, per completed trade and in aggregate: **exactly where did realised performance come from, and exactly where was it lost?** It is not a trade generator, not an optimiser, not a broker/execution-behaviour change, and not a machine-learning model of any kind. Every number in this module is either exact, closed-form `Decimal` arithmetic or a direct pass-through of a value the caller already supplied — no fitting, no simulation, no randomness, no AI.

`docs/05` §8's Documentation Completion Checklist names no "execution attribution" or "edge decomposition" deliverable, and AC-05-1's 21 mandated capability items have no such entry either — this is a genuinely new analytical capability this milestone introduces, exactly the same honest disclosure `docs/29`/`docs/30`/`docs/31`/`docs/32` (Milestones 13/14/16/18) already made for their own new modules.

**Two genuine platform facts shape this module's entire design, discovered by reading `research.execution`/`paper.ledger`/`research.experiments` in full before writing any code:**

1. **No `CostModel`/`CostAssumptions` value is persisted anywhere queryable in this platform.** `research.execution.CostModel` (spread, slippage, commission) is constructed in memory by whatever script drives a backtest (`ExecutionSimulator(cost_model=..., bus=...)`) and is never written to any table. `research.experiments.ExperimentRecord.execution_model_version` records only a version *string* (e.g. `"doc-11-v1"`) — the DOC-11 *mechanism* version, not the concrete numeric values a run actually used. `paper.session.PaperSession.cost_assumptions_ref` is a content-addressed *reference*, the same kind of opaque hash `paper.session.compute_paper_session_fingerprint` already produces for other fields — not the raw spread/slippage/commission figures themselves.
2. **No confirmed overnight-financing/swap rate exists for any broker this platform has evaluated.** `paper.ledger.record_swap_charge`'s own docstring states this explicitly: "no confirmed overnight-rollover rate exists for any broker Aurum has evaluated." `swap`/`fee` are structural ledger-event kinds `paper.broker` never calls autonomously with a non-zero, self-computed amount.

Because of both facts, this module cannot and does not autonomously reconstruct a trade's cost breakdown from `research`/`paper`'s own already-persisted records — there is nothing there to read that would answer "how much was lost to spread" with a real number. `execution_analysis` therefore has no import path to `research`, `paper`, or `risk` at all (§9); its one input shape, `TradeExecutionRecord` (§3), is an explicitly caller-assembled bundle of facts a caller who actually ran the backtest or paper session already knows — the identical "explicit input, never autonomously fetched" discipline `docs/08`'s `AccountState`/`PortfolioState` and `edge.observations`'s own Smart-Money-Concept/ORB fields already established (P-11: never fabricated by this module).

## 2. Scope

**In scope**: the `TradeExecutionRecord` input model (§3); per-trade cost attribution (§4); the six-step decomposition waterfall (§5); execution-quality metrics (§6); eight conditioning dimensions and their reports (§7); evidence rules (§8); ranking reports (§7.2).

**Explicitly out of scope** (task brief's own list, restated here for traceability): no AI, no LLM, no neural networks, no machine learning, no optimisation, no probabilistic randomness. This module does not modify `research.execution`, `paper.broker`, `risk`, or any strategy's own logic in any way, and has no import path to any of them. Nothing about entries, exits, fills, risk decisions, or regime classification is read, recomputed, or altered anywhere in this module.

## 3. The `TradeExecutionRecord` Input Model

One completed trade's execution facts, exactly as a caller already knows them (`execution_analysis.models.TradeExecutionRecord`). Only `trade_reference`, `strategy_id`, `direction`, `entry_time`, `actual_entry`, and `net_r` are mandatory — the one price and the one outcome every completed trade, from any source, always has.

| Field | Type | Meaning |
|---|---|---|
| `trade_reference` | `str` | Opaque, caller-supplied pointer back to whatever produced this trade. |
| `strategy_id` | `str` | |
| `direction` | `"long"` \| `"short"` | |
| `entry_time` | `datetime` (UTC) | |
| `exit_time` | `datetime` (UTC) \| `None` | |
| `net_r` | `Decimal` | The ground-truth realised R-multiple — reused verbatim from `TradeResult.r_multiple` / `PaperClosedPosition.r_multiple` / `EdgeObservation.r_multiple`, never recomputed. |
| `risk_per_unit` | `Decimal` \| `None` | `abs(entry_price - stop_price)` in price units — needed to convert price gaps into R. |
| `expected_entry` / `expected_exit` | `Decimal` \| `None` | The strategy's own originally-planned levels (e.g. `SetupCandidate.entry_price`, and whichever of stop/target actually triggered) — *before* any cost adjustment. |
| `actual_entry` / `actual_exit` | `Decimal` (entry mandatory) / `Decimal` \| `None` | What was actually filled. |
| `spread_cost_r` / `slippage_cost_r` / `commission_cost_r` / `financing_cost_r` | `Decimal` \| `None` (R-units) | Individually optional and individually gradeable — see §8. |
| `requested_size` / `filled_size` | `Decimal` \| `None` | Partial fills are **not modelled anywhere in this platform** (`docs/11` §6) — these exist purely for forward-compatibility with a future partial-fill-capable venue; no cost computation currently depends on them. |
| `market_regime`, `session`, `expected_probability`, `instrument` | optional | Conditioning dimensions (§7); `instrument` is `None` by default since this platform is single-instrument (XAU/USD) in v1, `docs/01` §3.1. |

`day_of_week`/`time_of_day_seconds` are deliberately **not** stored fields — they are derived from `entry_time` on demand (`execution_analysis.filters.day_of_week`/`.time_of_day_seconds`), the identical "derived, never caller-supplied" discipline `edge.observations` already applies to its own equivalent fields, so they can never contradict their own timestamp.

## 4. Per-Trade Cost Attribution (`execution_analysis.execution_costs`)

### 4.1 Gross vs. net R, precisely

`net_r` is already net of every cost the source execution engine actually applied (`research.execution.ExecutionSimulator._finish`: `r_multiple = (raw_pnl - commission) / risk_per_unit` — spread/slippage are already baked into `raw_pnl` via the fill price itself, since `docs/11` §5 charges spread "once per round-trip trade, applied as a worse entry fill," not as a separate ledger line). `gross_r` is therefore:

```
gross_r = net_r + (commission_cost_r or 0) + (financing_cost_r or 0)
```

— adding back only commission and financing, never spread/slippage, which this platform's own execution model has no separate ledger line for; they are inseparable from the realised fill price itself.

### 4.2 Expected edge

```
expected_edge_r = (expected_exit - expected_entry) / risk_per_unit         (long)
expected_edge_r = (expected_entry - expected_exit) / risk_per_unit         (short)
```

`None` unless `expected_entry`, `expected_exit`, and `risk_per_unit` are all supplied — never a partial guess from two of the three. This is the R-multiple the trade would have achieved at exactly its planned prices, with zero cost.

### 4.3 Total execution cost

Sum of every *known* cost component (`spread_cost_r`, `slippage_cost_r`, `commission_cost_r`, `financing_cost_r`). `None` only when none at all is known (nothing to sum) — never a fabricated zero standing in for total ignorance. A missing individual component contributes zero to this sum and to `gross_r` (§4.1) — a disclosed, deliberate treatment (an unrecorded cost is treated as a known, honestly-absent fact, e.g. a `docs/11` §5 frictionless diagnostic run), never a guess at its true magnitude; the field itself always remains `None` in the output, so a reader can always distinguish "zero cost" from "unknown cost."

### 4.4 Execution efficiency % and edge retained %, two distinct lenses

```
execution_efficiency_pct = (net_r / expected_edge_r) * 100   [None if expected_edge_r is None or 0]
edge_retained_pct        = (net_r / gross_r) * 100            [None if gross_r == 0]
```

`execution_efficiency_pct` is the full picture — "what fraction of the theoretically perfect, zero-cost trade did we actually capture," including price-side (timing/gap) effects as well as cost drag. `edge_retained_pct` is deliberately narrower — "what fraction of the *actually achieved* (gross) edge survived commission/financing specifically," excluding price-side effects `gross_r` already absorbed. The two are never conflated into one number.

## 5. The Decomposition Waterfall (`execution_analysis.attribution`)

Every completed trade with a known `expected_edge_r` is explainable as one telescoping waterfall:

```
Expected Edge
  - Spread
  - Slippage
  - Commission
  - Financing
  - Timing            <- disclosed residual
= Net Realised Edge
```

`spread_r`/`slippage_r`/`commission_r`/`financing_r` always carry a real `Decimal` (missing = zero contribution, §4.3's policy — never hidden). `timing_r` is the one honestly-nullable step, defined as *whatever value makes the waterfall telescope exactly*:

```
timing_r = expected_edge_r - spread_r - slippage_r - commission_r - financing_r - net_realised_edge_r
```

— capturing every effect the four named costs do not (gap risk between planned and actual prices beyond the named components, ordering effects, anything this module has no separate line item for) rather than silently omitting it or mis-attributing it to a named cost. `timing_r` is `None` only when `expected_edge_r` itself is unknown — there is nothing to reconcile against, and this module says so honestly instead of guessing. "Nothing may be hidden": by construction, whenever `timing_r` is not `None`, the six terms above sum to `net_realised_edge_r` *exactly*, in exact `Decimal` arithmetic (proven directly, `test_execution_analysis_attribution.py`).

### 5.1 Worked example

A long trade: `expected_entry=2000`, `expected_exit=2020` (planned +20, `risk_per_unit=10` ⇒ `expected_edge_r=2`), `spread_cost_r=0.03`, `slippage_cost_r=0.01`, `commission_cost_r=0.02`, `financing_cost_r=None` (⇒ `financing_r=0`), realised `net_r=-1` (the trade lost money despite a positive plan — a large adverse gap occurred). Waterfall: `2 - 0.03 - 0.01 - 0.02 - 0 - timing_r = -1` ⇒ `timing_r = 2.94` — nearly the entire divergence between plan and outcome is attributed to timing/gap risk, not the three small, explicitly-known costs, and the report says so honestly rather than implying spread/slippage/commission explain a loss they demonstrably do not.

## 6. Execution Quality Metrics (`execution_analysis.quality`)

| Metric | Definition | Notes |
|---|---|---|
| Average / Median / Worst / Best slippage | Mean / median / `max` / `min` of known `slippage_cost_r` | `worst` = largest cost incurred; `best` = smallest (may be negative if a caller ever supplies favourable slippage — `docs/11`'s own fill model never grants it, but this module does not assume that of every possible caller). |
| Average / Median spread | Mean / median of known `spread_cost_r` | |
| Cost distribution | Equal-width histogram of `total_execution_cost_r` over its own observed range, label = bucket lower bound; unknown-cost records counted under `"unknown"` | Mirrors `edge.calibration.compute_confidence_distribution`'s "stable, sortable text label" convention. |
| Fill consistency | Fraction of size-tracked records where `filled_size == requested_size` | Expected to be `1` for every real trade this platform's own engines produce (`docs/11` §6: partial fills not modelled). |
| Execution stability | `clamp(1 - stdev(cost) / mean(abs(cost)), 0, 1)` over `total_execution_cost_r` | This module's own definition (mirrors `edge.metrics`'s disclosed "arbitrary but fixed, documented" composite-score convention) — a coefficient-of-variation-derived consistency index, `None` below two known-cost records or when mean absolute cost is zero. |
| Average total execution cost | Mean of `total_execution_cost_r` across known-cost records | Powers "highest/lowest cost strategies" (§7.2). |
| Average edge retained % | Mean of `edge_retained_pct` across records where it is computable | Powers "best/worst edge retention" (§7.2). |

"Execution quality" (§7.2's "highest/lowest execution quality" ranking) is defined as **execution stability** — consistency, not magnitude — deliberately distinct from edge retention (magnitude of cost survival): a strategy can have highly *consistent* costs (high quality) while still retaining a *low* fraction of its edge (poor retention), and vice versa; the two questions are answered by two different metrics, never conflated.

## 7. Conditioning Dimensions and Reports (`execution_analysis.filters`/`.reports`)

### 7.1 Eight dimensions

Strategy, Regime, Session, Weekday (derived from `entry_time`), Instrument (`"unknown"` fallback — single-instrument platform, §3), Confidence Bucket (equal-width `expected_probability` bucket, mirrors `probability.filters`), Risk Profile (**no field exists anywhere for this** — a caller-supplied resolver function, defaulting every record to `"unknown"`, the identical honesty disclosure `docs/32` §6.7 already made for `probability`), Time Window (equal-width `time_of_day_seconds` bucket, integer arithmetic only).

### 7.2 Ranking reports

| Question | Function | Ranked by |
|---|---|---|
| Highest / lowest execution quality | `find_highest_execution_quality` / `find_lowest_execution_quality` | `execution_stability`, per strategy |
| Highest / lowest cost strategies | `find_highest_cost_strategies` / `find_lowest_cost_strategies` | `average_total_execution_cost_r`, per strategy |
| Best / worst edge retention | `find_best_edge_retention` / `find_worst_edge_retention` | `average_edge_retained_pct`, per strategy |
| Largest slippage / commission / spread events | `find_largest_slippage_events` / `find_largest_commission_impact` / `find_largest_spread_impact` | `abs(...)` of the named per-trade cost — **individual trades**, not group aggregates (an "event" is one trade) |

`None` rank values (an ungraded or unknown group/trade) are always excluded from a ranking, never sorted as if they were an extreme value. `generate_execution_attribution_report` assembles every report above, plus the whole-population `ExecutionQualityStats`, into one `ExecutionAttributionReport`.

## 8. Evidence Rules

`MIN_SAMPLE_SIZE_FOR_EXECUTION_ANALYSIS = 30` (`execution_analysis.validation`, matching `edge`/`probability`'s own identical convention). `evaluate_execution_evidence_grade` delegates to `edge.evidence.evaluate_evidence_status` — the identical SUPPORTED / UNSUPPORTED / INSUFFICIENT_SAMPLE three-way decision already established there, never reimplemented a second way: `INSUFFICIENT_SAMPLE` below the threshold, `UNSUPPORTED` when the sample is large enough but a value is structurally `None`, `SUPPORTED` otherwise. Never fabricate values: every individual cost field remains `None` when unknown rather than being silently coerced to a number (§4.3).

## 9. Schema-less Design

`aurum_core.execution_analysis` owns no Postgres schema, role, table, or migration. Every function is a pure reduction over a `TradeExecutionRecord` list a caller already has — identical in shape to `probability`'s own precedent (Milestone 18), which is itself identical in shape to `edge.calibration`/`.metrics`/`.reports` (Milestone 16). See ADR-0020 for the full rationale.

## 10. Assumptions and Limitations

- **No `CostModel`/financing values are read autonomously** — a caller supplies them (§1). This module cannot detect or flag a caller who supplies an *incorrect* cost figure; it trusts its input exactly as every other deterministic module in this platform trusts its own caller-supplied facts (P-11's converse: honesty about what is *not* fabricated does not extend to validating the truth of an externally-supplied fact).
- **Partial fills are not modelled** (`docs/11` §6) — `requested_size`/`filled_size` exist for forward-compatibility only.
- **`timing_r` is a residual, not a decomposed cause** — a large `timing_r` says "the four named costs do not explain this trade's outcome," never *why* (gap risk, latency, adverse selection are all folded together); attributing timing precisely would require order-book/tick data this platform's OHLC-only data model does not have (the identical limitation `docs/11` §6 already discloses for partial fills).
- **Execution stability/quality are this module's own definitions** — no external institutional-TCA standard is claimed; the formulae are stated precisely in §6 specifically so they are checkable and falsifiable, not asserted as authoritative.

## 11. Testing

`test_execution_analysis_models.py` (validation), `test_execution_analysis_execution_costs.py` (every formula, zero-cost, high-cost, missing components), `test_execution_analysis_attribution.py` (waterfall telescoping identity, missing-anchor case), `test_execution_analysis_quality.py` (every statistic, empty/degenerate input), `test_execution_analysis_filters.py` (all eight dimensions), `test_execution_analysis_reports.py` (every conditional and ranking report), `test_execution_analysis_import_boundary.py` (adversarial `allow_indirect_imports` proof, mirroring `probability`'s own). No test is skipped; no assertion is weakened to pass.

## 12. Non-Goals

No AI, no LLM, no neural networks, no machine learning, no optimisation, no probabilistic randomness. No change to `research`/`paper`/`risk`/any strategy's own logic — no import path to any of them. No autonomous cost-model discovery (§1). No partial-fill cost modelling (§10). No Risk Profile conditioning without a caller-supplied resolver (§7.1).

## 13. Acceptance Criteria

- [x] AC-33-1: Every formula this module uses (gross/net R, expected edge, execution efficiency/edge retained %, the waterfall's telescoping identity, execution stability) is stated in full, once, in this document and in the implementing module's own docstring (§4, §5, §6).
- [x] AC-33-2: Every conditioning dimension states its grouping key and fallback label, including the one with no real data source (§7.1).
- [x] AC-33-3: The waterfall telescopes to the ground-truth `net_r` exactly whenever `timing_r` is not `None` — proven by a dedicated test (§5).
- [x] AC-33-4: Every report is recommendation-free structured data (§7.2).
- [x] AC-33-5: `execution_analysis`'s import boundary (`common`/`edge` only, read-only, no module imports it back) is stated and adversarially tested (§9, ADR-0020).
- [x] AC-33-6: No AI/ML/randomness anywhere in this module (§1, §12).

---
*End of DOC-33.*
