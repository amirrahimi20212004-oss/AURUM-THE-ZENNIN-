aurum_core — the modular monolith (FastAPI app + workers). Import rules: docs/03 §4, enforced by import-linter (`apps/core/pyproject.toml` `[tool.importlinter]` — 22 contracts, all currently kept; Milestone 16 added one new contract, `edge is common-only`, widened by Milestone 17 to `edge may not directly import anything beyond common/research/paper`; Milestone 18 added `probability may not directly import anything beyond common/edge`; Milestone 19 added `execution_analysis may not directly import anything beyond common/edge`; Milestone 20 added `discovery may not directly import anything beyond common/research/edge`; Milestone 21 added `feature_mining may not directly import anything beyond common`, the strictest contract in the platform — no `allow_indirect_imports` exception needed at all; Milestone 23 added no new contract — its new files live inside the already-governed `marketdata` module). Schema ownership: docs/03 §3.

## Status (Milestone 23 — Historical Market Data Import and Certification)

`marketdata` gains a historical dataset import/certification capability (ADR-0023) — six new files inside the existing module, no new schema, no new role. Separate from, and does not modify, the existing live/vendor-adapter path (docs/04 §1-§3). Summary (see `marketdata/README.md`'s own Status section for full detail, `docs/36`-`docs/40` for architecture/spec/operator-guide/blockers/validation-plan):

- **`dataset_contract.py`** (new): the provider-neutral `ImportedBar` contract, `PriceQuad`, `AssetClass`/`VolumeType`/`SourceOrigin` vocabularies.
- **`instrument_registry.py`** (new): versioned, insert-only instrument metadata registry.
- **`dataset_import.py`** (new): deterministic single-pass CSV parsing — rejects ambiguous timestamps/invalid OHLC/invalid numeric content/conflicting duplicates/out-of-order rows; flags weekend/session-boundary anomalies, precision inconsistency, suspicious zero-volume runs. Never fills, interpolates, or repairs.
- **`dataset_certification.py`** (new): the five-status deterministic certification cascade, content+identity fingerprinting, `assert_dataset_promotable_for_research` structural guard, `supersede_dataset`.
- **`dataset_resampling.py`** (new): UTC-epoch-aligned, closed-window-only resampling with explicit source-fingerprint provenance.
- **`instrument_templates.py`** (new): three seeded Version-1 templates (`XAU/USD`, `EUR/USD`, `NAS100`), every vendor-dependent fact disclosed as unconfirmed.
- **One new migration (`0024`)**: four new tables in the existing `marketdata` schema/`aurum_marketdata` role — `instrument_metadata_versions`, `dataset_manifests`, `dataset_supersessions`, `dataset_certification_reports`. No raw imported bar is persisted.
- **`scripts/import_market_data.py` + `make import-market-data`** (new): the operator entry point — human-readable summary, machine-readable JSON certification report, non-zero exit on rejection, no database write in `--dry-run`.
- **Existing synthetic fixtures reclassified, not deleted**: `FixtureFileAdapter`'s data is now explicitly `SourceOrigin="synthetic"` — structurally forbidden from ever passing the promotion guard.
- **Import boundary**: unchanged — every new file lives inside the already-governed `marketdata` module; no new import-linter contract was needed.
- **Zero genuine market data processed by CSV import**: proven end to end only against clearly-labelled `source_origin="sample"` fixtures. **A real vendor path now exists**, see below.

## Status (Milestone 23 — London Strategic Edge Vendor Adapter, ADR-0024)

Same milestone, extended after the user supplied a live LSE API key directly. `aurum_core.marketdata.dataset_vendor_lse` (new file, same module, no new schema) is the first genuinely functional historical-candle vendor integration in this platform — see `marketdata/README.md`'s own entry for full detail. Highlights: stdlib-only HTTP (no `lse-data` dependency), `Decimal`-at-the-boundary parsing (never `float` internally), a disclosed and versioned `XAU/USD`-only 3-decimal float-noise correction recorded as auditable `vendor_normalization` metadata (migration `0025`, additive), pagination/retry/rate-limit handling, streaming scaffolding (reuses the existing `providers.streaming.StreamingProviderInterface`, no new Protocol). Reuses `dataset_import`/`dataset_certification` entirely via a small, behavior-preserving refactor (`accumulate_bars` extracted for shared reuse). Every LSE-sourced dataset is capped at `CERTIFIED_WITH_WARNINGS` (undocumented volume semantics). 23 new tests, all mocked HTTP; one opt-in-only live smoke test, skipped by default. Materially informs, does not fully close, B-01 (`docs/39`).

## Status (Milestone 21 — Deterministic Feature Mining Engine)

A new module, `feature_mining` (ADR-0022), exists for the first time — computes reproducible quantitative features from caller-supplied market bars for `discovery` (Milestone 20) to evaluate. **Not a strategy engine**: no trade signal, no strategy ranking, no execution, no parameter optimisation, no AI, no machine learning. Owns no schema, no table, no migration — a pure, in-memory computation and registry layer, importing only `common`. Summary (see `feature_mining/README.md`'s own Status section for full detail):

- **`docs/35-feature-mining-engine.md`** (new): the full architecture, every category/metadata field, the validation pipeline, quality scoring, versioning, and the reconciliation with `docs/18` §1's "only authoritative source" claim (this module is the "quarantined research-namespace" extension `docs/18` §14 itself anticipates).
- **`feature_mining.feature`/`.metadata`/`.categories`** (new): `MarketBar` (self-contained OHLCV + optional volume/spread — no import from `marketdata`/`aurum_contracts`), `FeatureComputationContext`, `FeatureResult` (immutable), `FeatureStatus` (mirrors, never imports, `docs/18` §7/§12's own vocabulary), `FeatureMetadata` (twelve mandatory fields), twelve named categories (only nine carry a v1 feature; Trend/Cross Instrument/Regime Dependent reserved, mirroring `docs/18` §14's own precedent).
- **`feature_mining.registry`** (new): duplicate-`(feature_id, version)` prevention, structural version pinning (`get` requires an explicit version, mirroring `docs/18` §6's "never 'latest'"), category-filtered discovery.
- **`feature_mining.validation`/`.quality`/`.cache`** (new): centralised preflight (missing data, warmup, NaN/Infinity, look-ahead, timestamp alignment — never silently repairs data), uniform quality scoring (availability/stability/coverage/drift/variance/`quality_state`), a dataset-fingerprint-keyed cache that is structurally never stale.
- **`feature_mining.statistics`/`.volatility`/`.momentum`/`.volume`/`.liquidity`/`.structure`/`.temporal`/`.entropy`/`.information`** (new): thirty registered v1 features across nine categories — every formula independently reimplemented (never imported), even where a name overlaps with `intelligence.features`'s own catalogue (True Range, ATR).
- **`feature_mining.engine`** (new): `compute_feature`/`compute_feature_set` — the one orchestration path every feature computation goes through.
- **No new schema, table, or migration** — `alembic heads` is unchanged from Milestone 20's `0023`.
- **Import boundary**: `feature_mining` imports only `common` — the strictest leaf contract in the platform (no `allow_indirect_imports` exception needed at all, since `common` itself is stdlib-only). No module imports `feature_mining` back; `discovery` connects to its output externally, without either module importing the other.

See the Milestone 21 completion report (root `README.md`) for the full file-by-file summary.

## Status (Milestone 20 — Research Discovery Framework / Alpha Laboratory)

A new module, `discovery` (ADR-0021), exists for the first time — the laboratory where every new hypothesis, feature, or trading idea is scientifically evaluated before it can ever become part of a live strategy. **Not a strategy module, not an optimisation engine**: no AI, no LLM, no machine-learning feature-importance method, no unseeded randomness — every statistic is closed-form `Decimal` arithmetic or a direct, unmodified reuse of an existing primitive. Summary (see `discovery/README.md`'s own Status section for full detail):

- **`docs/34-research-discovery-framework.md`** (new): every field of the fifteen-field `ResearchUnit` and Evidence Report, all three vocabularies, all eight feature-importance statistics, all nine validation methods, and the full eight-stage promotion lifecycle, documented in full.
- **`discovery.vocabulary`** (new): ten hypothesis categories, a closed three-class Version-1 instrument scope (Forex/Metals/Indices only — Stocks/Equities/ETFs/Options/Crypto deliberately absent), and the eight promotion statuses.
- **`discovery.research_unit`** (new): `ResearchUnit` — `register_research_unit` reuses `research.hypotheses.register_hypothesis` directly (`unit_id` **is** the `hypothesis_id`), never duplicating hypothesis identity; a sha256 reproducibility fingerprint over the unit's own defining scope fields (mirrors `challenger.champions.compute_champion_fingerprint`'s exact pattern).
- **`discovery.lifecycle`** (new): `draft → backtested → validated → shadow → candidate → approved → archived`, `rejected` a terminal branch from any pre-`approved` stage, enforced via an explicit legal-transition table (mirrors `challenger.lifecycle` exactly); `approve_research_unit` is the only function that may reach `"approved"`, structurally refusing without a stored `ADVANCE_RECOMMENDED` recommendation and a non-empty human identity (mirrors `challenger.promotion.promote_challenger`).
- **`discovery.feature_experiments`** (new): `FeatureExperiment`/`FeatureSample` — single feature, feature pairs, feature interactions, feature transformations, over explicit caller-supplied `(feature_values, outcome_r)` samples; vocabulary, not detector (entropy/Hawkes/market-profile named only as illustrative examples, never computed here).
- **`discovery.feature_importance`** (new): Information Coefficient (Spearman rank correlation), Mutual Information (empirical, bucketed, computed via `Decimal.ln()` — never `float`, never machine learning), Conditional Expectancy, Bin Analysis, Feature/Time Stability, Regime/Cross-Instrument Dependence.
- **`discovery.validation`** (new): all nine named methods (Training, Validation, Walk-forward, Holdout, Permutation testing, Bootstrap analysis, Cross-regime, Cross-instrument, Cross-timeframe) — every method reports `insufficient_evidence` with an explicit reason when it cannot be run. Walk-forward/Bootstrap reuse `research.walkforward`/`research.robustness` directly; Permutation testing is a genuinely new, seeded (`common.rng.SeededRng`) statistical primitive this platform did not previously have.
- **`discovery.metrics`** (new): expectancy, win rate, profit factor, Sharpe, Sortino, max drawdown, Ulcer Index, Martin Ratio, stability score — independently reimplemented, not imported, over this module's own generic `outcome_r` sample shape (mirrors `paper.metrics`/`shadow.metrics`/`edge.metrics`'s own precedent).
- **`discovery.evidence`/`.reports`** (new): the fifteen-field Evidence Report, graded via direct reuse of `edge.evidence.evaluate_evidence_status`; `recommend_promotion` is a pure function of the report alone — promotion is driven entirely by deterministic evidence, never a manual shortcut.
- **A genuine new schema**, unlike Milestones 18/19's schema-less precedent — `discovery` persists genuinely new entities (research-unit definitions and their promotion lifecycle) independently of any trade ever being executed. New migration `0023` creates schema `discovery`, role `aurum_discovery`, and two tables (`research_units`, `discovery_events`).
- **Import boundary**: `discovery` imports only `common`/`research`/`edge` (`research` for hypothesis registration/walk-forward/bootstrap reuse; `edge` for evidence-grading reuse only) — no import path to `shadow`/`paper`/`risk`/`challenger`/`probability`/`execution_analysis` exists. No module imports `discovery` back.

See the Milestone 20 completion report (root `README.md`) for the full file-by-file summary.

## Status (Milestone 19 — Execution Attribution and Realised Edge Decomposition)

A new module, `execution_analysis` (ADR-0020), exists for the first time — a deterministic analytical layer explaining exactly where a completed trade's realised R came from and where it was lost (spread, slippage, commission, financing, execution timing). **An analytical layer only**: no AI, no LLM, no machine learning, no optimisation, no probabilistic randomness, and it never alters execution/broker/research/strategy behaviour anywhere — it has no import path to `research`, `paper`, or `risk` at all. Summary (see `execution_analysis/README.md`'s own Status section for full detail):

- **`docs/33-execution-attribution-and-edge-decomposition.md`** (new): every formula (gross/net R, expected edge, execution efficiency/edge retained %, the waterfall's telescoping identity, execution stability), every conditioning dimension, evidence rules, honesty disclosures, documented in full. Filed as `docs/33`, not the task brief's own requested `docs/32` — that slot was already taken by `docs/32-probability-engine.md` (Milestone 18); see the document's own header note.
- **`execution_analysis.models`** (new): `TradeExecutionRecord` — an explicitly caller-assembled input, never autonomously read from `research`/`paper` (two genuine platform facts make this the only honest design: no `CostModel` value is persisted anywhere queryable in this platform, and no confirmed overnight-financing rate exists for any broker Aurum has evaluated — `paper.ledger.record_swap_charge`'s own docstring).
- **`execution_analysis.execution_costs`** (new): per-trade attribution — expected/actual entry and exit, gross R, net R, spread/slippage/commission/financing cost, total execution cost, execution efficiency %, edge retained % (two deliberately distinct lenses, never conflated).
- **`execution_analysis.attribution`** (new): the six-step decomposition waterfall (Expected Edge → Spread → Slippage → Commission → Financing → Timing → Net Realised Edge), with `timing_r` as a disclosed residual proven to telescope to the ground-truth `net_r` *exactly*, in exact `Decimal` arithmetic.
- **`execution_analysis.quality`** (new): average/median/worst/best slippage, spread statistics, a cost-distribution histogram, fill consistency, a coefficient-of-variation-based execution-stability index (this module's own definition), and the group-level averages `reports.py`'s rankings are built on.
- **`execution_analysis.filters`/`.reports`** (new): eight conditioning dimensions (Strategy, Regime, Session, Weekday, Instrument, Confidence Bucket, Risk Profile, Time Window) plus nine ranking reports (highest/lowest execution quality, highest/lowest cost strategies, best/worst edge retention, largest slippage/commission/spread events).
- **No new schema, table, or migration** — `execution_analysis` is a pure computation layer over an already-supplied `TradeExecutionRecord` list, identical in shape to `probability`'s own precedent (Milestone 18). `alembic heads` is unchanged from Milestone 18's `0022`.
- **Import boundary**: `execution_analysis` imports only `common`/`edge` (for evidence-grading reuse only — `edge.evidence.evaluate_evidence_status`) — it does not consume `EdgeObservation` fields directly, and is deliberately forbidden from importing `probability` too (the two analytical modules over `edge` are independent siblings). No module imports `execution_analysis` back.

See the Milestone 19 completion report (root `README.md`) for the full file-by-file summary.

## Status (Milestone 18 — Probability Decision Engine)

A new module, `probability` (ADR-0019), exists for the first time — a deterministic statistical engine that estimates the probability a completed setup wins, purely from `edge`'s already-persisted observations. **Not an AI**: no LLM, no neural network, no machine learning, no optimisation, no prediction model, no probabilistic randomness — every number is closed-form `Decimal` arithmetic or a direct reuse of `edge`'s own already-computed statistics. Summary (see `probability/README.md`'s own Status section for full detail):

- **`docs/32-probability-engine.md`** (new): every equation (Beta-Binomial posterior mean/variance, confidence-interval normal approximation, calibration-error inflation), every conditioning dimension, evidence rules, documented in full.
- **`probability.bayesian`** (new): a closed-form Beta-Binomial conjugate model — `Beta(1, 1)` uniform prior (Laplace's rule of succession, disclosed, standard), posterior mean/variance in closed form, incremental updating proven associative (batch update == sequential updates).
- **`probability.confidence`** (new): a normal approximation to the Beta posterior (`mean +/- z*sqrt(variance)`, disclosed as an approximation) — narrows with sample size (the posterior variance's own `1/(alpha+beta+1)` term), widens with poor calibration (`variance * (1 + calibration_error)`, this module's own disclosed inflation factor).
- **`probability.calibration`** (new): a thin, zero-logic re-export of `edge.calibration` — reliability curves, ECE/MCE, drift, Brier score, all reused unchanged (proven by function-identity tests, not merely "same result").
- **`probability.filters`** (new): eight conditioning dimensions (Strategy, Regime, Session, Weekday, ORB Type, Confidence Bucket, Risk Profile, Time Window) — six mirror `edge.reports`' own grouping keys; Time Window is new (from `time_of_day_seconds`); Risk Profile is a caller-supplied resolver (no `EdgeObservation` field exists for it — an honest, disclosed gap, not a fabricated split).
- **`probability.engine`/`.reports`** (new): `estimate_probability` assembles win/loss probability, expected R/drawdown/profit-factor/payoff-ratio (reused from `edge.metrics`), confidence interval, sample size, calibration error, and evidence grade into one `ProbabilityEstimate` — below the minimum sample threshold (30, matching `edge`'s own convention), the probability-shaped fields are `None`, not merely flagged, never fabricated. `probability.reports` adds eight conditional reports and eight ranking reports (highest/lowest probability, strongest/weakest edge, largest calibration errors, largest confidence changes, most/least stable strategies).
- **No new schema, table, or migration** — `probability` is a pure computation layer over already-persisted `EdgeObservation`s, identical in shape to `edge.calibration`/`edge.metrics`/`edge.reports` themselves (none of which have their own table either). `alembic heads` is unchanged from Milestone 17's `0022`.
- **Import boundary**: `probability` imports only `common`/`edge` (read-only) — the first module in this platform to import `edge`; `edge` itself is not modified to call into `probability`, and no module imports `probability` back.
- **A genuine interface-completeness gap found and fixed**: `edge/__init__.py` never re-exported `edge.evidence` or the Milestone 17 additions to `edge.reports` — an oversight left over from Milestone 17's own verification, not a behaviour change. Fixed so `probability` reads `edge` exclusively through its declared public interface, per that module's own documented convention.

See the Milestone 18 completion report (root `README.md`) for the full file-by-file summary.

## Status (Milestone 17 — Deterministic Edge Observation Integration and Evidence Pipeline)

`edge` (ADR-0017, Milestone 16) gains the deterministic evidence pipeline (ADR-0018) that automatically converts completed `research`/`paper` trades into `EdgeObservation`s — nothing about entries, exits, fills, risk decisions, or regime classification is read, recomputed, or altered anywhere in it. Summary (see `edge/README.md`'s own Status section for full detail):

- **`edge.ingestion`** (new): `ingest_completed_research_trade`/`ingest_completed_paper_position` — a **pull**, not a push: reads already-persisted, already-terminal `research.execution.TradeResult`/`research.experiments.ExperimentRecord` and `paper.positions.PaperClosedPosition`/`paper.session.PaperSession` objects a caller supplies. Neither `research.execution.ExecutionSimulator` nor `paper.broker.PaperBroker` is modified. Idempotent: `source_reference` is deterministically derived from the source trade's own identity and uniquely constrained at the database level; reprocessing the same trade returns the existing row unchanged, never a duplicate, never an error. Validates loudly (`EdgeIngestionError`), never silently repairs: non-terminal outcomes, never-filled trades, mismatched strategy identity, inconsistent timestamps, blank lineage fields, duplicate execution fingerprints. `shadow` is deliberately excluded — confirmed by reading `shadow.events`/`shadow.runner` in full, it never simulates a fill (ADR-0013), so there is no terminal trade state to observe.
- **`edge.evidence`** (new): `grade_edge_metrics`/`grade_calibration_report` — every scalar metric on `EdgeMetrics`/`CalibrationReport` graded SUPPORTED / UNSUPPORTED / INSUFFICIENT_SAMPLE via `dataclasses.fields()` introspection. Grading never changes a value, only attaches the honest status a reader needs.
- **`edge.reports`** extended: `compute_strategy_dependency_report`/`compute_setup_dependency_report`/`compute_orb_type_dependency_report`/`compute_confidence_bucket_dependency_report`/`compute_sample_size_report` (new), joining the existing regime/session/weekday dependency, decay, and calibration-trend reports in `EdgeReport`.
- **`edge.observations`/`edge.models`** extended: 16 new optional lineage/reference columns (`strategy_version`, `hypothesis_id`, `experiment_id`, `family_id`, `validation_report_id`, `promotion_state`, `challenger_id`, both feature-artifact versions, both regime-artifact versions, `regime_record_ref`, `dataset_manifest_id`, `random_seed`, `replay_fingerprint`, `execution_fingerprint`); `source_reference` is now uniquely constrained (was merely indexed); `execution_fingerprint` is nullable-unique. New `get_edge_observation_by_source_reference`.
- **Migration `0022`** (new, additive-only): the 16 new columns plus the `source_reference` unique constraint and `execution_fingerprint` unique column, on top of Milestone 16's `0021`.
- **Import boundary widened**: `edge` may now import `research`/`paper` directly (read-only, pull) in addition to `common`; `allow_indirect_imports = "True"` added since both transitively reach `pipeline`/`intelligence`/`strategies`/`risk`/`registry`/`audit` — the same structural exception already granted to "research may not directly import marketdata". `shadow`/`challenger`/every other module remain forbidden; no module imports `edge` back.
- **A genuine pre-existing test-data-quality gap found and fixed**: Milestone 16's own `test_edge_schema_grants.py`/`test_edge_migration.py` had hardcoded a literal `source_reference='src'` in their raw-SQL inserts; because the test Postgres database persists across runs, this had silently accumulated 20 duplicate rows by the time this milestone added the unique constraint (migration `0022` failed on first attempt with a real `IntegrityError`). Fixed by truncating the entirely-test-fixture-only table and switching both files to uuid-suffixed unique values, matching the discipline `observation_id` already used.

**Still deliberately not built, disclosed, not an oversight:** no code path in `research.execution`/`paper.broker` calls `ingest_completed_research_trade`/`ingest_completed_paper_position` automatically on trade completion — a caller invokes them explicitly, after the fact; wiring automatic invocation into the live trade-completion path itself remains a deferred follow-up decision for a future milestone/ADR.

See the Milestone 17 completion report (root `README.md`) for the full file-by-file summary.

## Status (Milestone 16 — Edge Intelligence and Probability Calibration Engine)

A new module, `edge` (ADR-0017), exists for the first time — a deterministic research engine that turns every completed trade into a permanent, immutable observation and computes exact statistics over those observations (probability calibration, edge/robustness metrics, recommendation-free reports). No AI, no LLM, no machine learning, no probabilistic randomness anywhere in this package. Summary (see `edge/README.md`'s own Status section for full detail):

- **`docs/31-edge-intelligence-and-probability-calibration.md`** (new): every field, formula, limitation, and minimum-sample requirement this module implements, documented in full.
- **`edge.observations`** (new): `EdgeObservation`/`record_edge_observation` — `day_of_week`/`time_of_day_seconds` always derived from `entry_time`, `outcome` always derived from `r_multiple`'s sign, never separately caller-supplied. Every Smart-Money-Concept-style field (order block, FVG, SMT, liquidity sweep, premium/discount, VWAP relationship, market structure state) and every ORB-specific field is optional and caller-supplied — **no detector for any of these exists anywhere in this codebase** (confirmed by reading `docs/17`/`docs/18` in full before writing any code); recording these fields does not imply this platform can compute them.
- **`edge.orb`** (new): the closed ORB research vocabulary (5/15/30-minute variants, rejection types) the task brief asked to be registered as a first-class research setup — a vocabulary, not an executable detector.
- **`edge.calibration`** (new): base rate, estimated probability, calibration ratio/error, Brier score, a bucketed reliability diagram (Expected/Maximum Calibration Error), a confidence distribution, and two-period probability/confidence drift.
- **`edge.metrics`** (new): expectancy (one quantity under three task-brief names), win/loss rate, profit factor, payoff ratio, a research-only Kelly fraction (never wired into `risk.sizing`), Sharpe, Sortino, Ulcer Index, max drawdown, recovery factor, a closed-form risk-of-ruin approximation, and three composite scores this module precisely defines itself.
- **`edge.reports`** (new): regime/session/weekday dependency breakdowns, a chronological decay report, a calibration-trend report, and two further composite scores (Robustness Score, Edge Stability Score) needing those breakdowns to mean anything. Every report is structured data only — no recommendation, no verdict.
- **Migration `0021`** (new): schema `edge`, role `aurum_edge` (SELECT/INSERT only), one table `edge_observations`.
- **Import boundary**: `edge` imports only `common` — the most restrictive import list of any module in this platform — and no module imports `edge` back (adversarially tested, `test_edge_import_boundary.py`).

**Deliberately not built this milestone, disclosed, not an oversight:** no code path in `research.execution`/`paper.broker` calls `record_edge_observation` automatically on trade completion — that live-path wiring is a deferred follow-up decision for a future milestone, not something this one does quietly (modifying those two foundational, already-shipped execution engines without being separately asked to would be exactly the "silently change existing architecture" the task brief prohibited).

## Status (Milestone 14 — Champion-Challenger Research Laboratory)

A new module, `challenger` (ADR-0015), exists for the first time — the deterministic scientific-experimentation framework every future strategy-parameter improvement must pass through before it can ever be considered for promotion. "AI proposes. Deterministic research validates. Human approves." — enforced structurally, not merely documented. Summary (see `challenger/README.md`'s own Status section for full detail):

- **`docs/30-champion-challenger-research.md`** (new): the single-variable Scientific Method rule, the experiment lifecycle (with an honest reading of the task's own ASCII diagram — `rejected` is a terminal branch from `validated`, not a mandatory waypoint before promotion), the validation-pipeline orchestration, two new precisely-defined comparison-report fields (calibration, stability), and the binary promotion recommendation.
- **`challenger.champions`/`.challengers`** (new): `Champion` — immutable, never edited, "replaced" only by a new row (`champion_number` + 1). `Challenger` — exactly one named parameter differs from its parent champion, enforced structurally: `create_challenger`'s own signature makes a multi-variable challenger unrepresentable, not merely rejected after construction. `validate_single_variable_diff` is kept as an independent defense-in-depth check, exercised by a dedicated adversarial test reproducing the task brief's own "never allow ATR + Stop + Session in the same challenger" example.
- **`challenger.lifecycle`** (new): `draft → queued → running → {completed, failed} → validated → {rejected, promotion_candidate} → {promoted, rejected} → archived`, enforced via an explicit legal-transition table (`LifecycleError` on any skipped/illegal jump) — status is never a mutable column, always the latest `challenger_events` row, mirroring `shadow`/`paper`'s own event-sourced pattern exactly.
- **`challenger.validation_pipeline`** (new): `run_challenger_validation` drives one challenger through backtest, walk-forward, robustness, validation gates, and research-progression promotion gates by direct call into `research.backtest`/`.walkforward`/`.robustness`/`.gates`/`.validation`/`.promotion` — no statistic, gate, or fill rule is re-derived. A challenger reaching `promotion_candidate` triggers `registry.record_strategy_state_event(validation_status="challenger", ...)` — activating, for the first time, an enum value that has been valid since Milestone 5's Strategy Registry.
- **`challenger.eligibility`** (new — no existing implementation to reuse): `evaluate_shadow_eligibility`/`evaluate_paper_eligibility` are pure, reason-coded structural readiness checks. This module has no import path to `aurum_core.shadow`/`aurum_core.paper` at all (import-linter contract) — eligibility never launches a session, only assesses whether one could structurally be considered.
- **`challenger.comparison`** (new): champion-vs-challenger comparison reports — structured data only, no AI-written conclusions. Includes a new `compute_session_breakdown` (the one grouping `research.metrics` did not already have) and reads parameter-sensitivity trials back from already-persisted events rather than recomputing them.
- **`challenger.promotion`** (new): `evaluate_promotion_decision` produces exactly `PROMOTION_RECOMMENDED` or `DO_NOT_PROMOTE`. `promote_challenger` — the only function in this package able to insert a new champion after the seed, never called by any other function here — structurally refuses without both a stored `PROMOTION_RECOMMENDED` decision and a non-empty human `approved_by` identity.
- **A genuine, small fix to `research.validation`'s calling convention this milestone required**: a holdout backtest needs its own `dataset_manifest_id`, distinct from the family's main one, because `research.validation.check_contamination` already flags a family as contaminated whenever a non-holdout partition shares the holdout partition's own manifest id — the exact pattern `test_research_validation.py`'s own contamination fixtures already use. `research.validation`/`research.snapshots` themselves are unchanged.
- **Migration `0018`** (new): schema `challenger`, role `aurum_challenger` (SELECT/INSERT only), tables `champions`/`challengers`/`challenger_events`.

**Blocked/partial, by design, not oversight:** no live strategy is ever modified (no import path to `pipeline`/`api`/`signals`); no shadow/paper session is ever started by this module; promotion still requires a human identity and a pre-cleared recommendation. B-01/B-03/B-04/B-05/B-06/B-07/B-09/B-10/B-11/B-12/B-14 all unchanged; no new `docs/15` §8.1 promotion-state *mechanism* existed before this milestone, though the `challenger`/`champion` state *values* were already reserved since Milestone 3/5.

See the Milestone 14 completion report (root `README.md`) for the full file-by-file summary.

## Status (Milestone 13 — Paper Trading Engine, Simulated Brokerage, and Portfolio Ledger)

A new module, `paper` (ADR-0014), exists for the first time — the fourth execution model (P-03), alongside backtest (`research.execution.ExecutionSimulator`) and shadow (`shadow.runner.ShadowTradeSink`, a no-op): it drives the identical `pipeline.UltronCoordinator` and actually accepts/fills/cancels/expires simulated orders against an append-only portfolio ledger. Summary (see `paper/README.md`'s own Status section for full detail):

- **`docs/29-paper-trading-and-simulated-brokerage.md`** (new): order acceptance/rejection rules (including the two new rejection reasons DOC-11's backtest replay never had to model — `MARKET_CLOSED`, `STALE_PRICE`), margin/realised-P&L formulas built on `risk.sizing`'s established conventions, and an explicit statement that this milestone resolves no blocker and adds no new `docs/15` §8.1 promotion state.
- **`paper.broker`/`.execution`** (new): `PaperBroker` reuses DOC-11's fill-rule functions directly from `research.execution` (made public this milestone specifically for this reuse) rather than re-deriving them; `build_paper_coordinator`/`run_paper_cycle` mirror `shadow.runner`'s exact wiring and halt-on-exception discipline.
- **`paper.ledger`/`.positions`** (new): one generic append-only event table backs every ledger fact and position lifecycle event — `balance`/`equity`/`used_margin`/`drawdown` are always a pure reduction, never a mutable running total. `r_multiple` is `None` for `UNRESOLVED_DATA_ENDED`, never a synthetic value.
- **`paper.metrics`/`.reports`** (new): equity/balance curves, drawdown, win rate, profit factor, expectancy, streaks, strategy/regime breakdown; daily/weekly/monthly/strategy/portfolio/summary reports — all generated on demand from already-persisted events.
- **`research.execution`** extended: five previously-private DOC-11 fill-rule functions (`try_fill_entry`, `resolve_open_position`, `apply_entry_cost`, `apply_exit_cost`, `price_decimal`) made public — a safe, additive rename (verified: no prior caller depended on the underscore names), so `paper` reuses the exact mechanism instead of duplicating it.
- **Migration `0017`** (new): schema `paper`, role `aurum_paper` (SELECT/INSERT only), tables `paper_sessions`/`paper_events`.

**A genuine structural unlock, not a `risk` change**: this is the first persisted position-lifecycle ledger anywhere in this platform (`docs/08` §5 explains why `risk.account.PortfolioState` was, until now, necessarily a static caller-supplied snapshot). `risk` itself is unchanged — `paper` can now construct a realistic, session-evolving `AccountState`/`PortfolioState` from its own ledger and feed it into the same, unmodified `RiskEvaluator` interface.

**Blocked/partial, by design, not oversight:** no broker connection, no real order, no real money, no notification delivery, no frontend, no AI decision. B-04/B-05/B-03/B-12/B-14 all unchanged; no new `docs/15` §8.1 promotion state exists.

See the Milestone 13 completion report (root `README.md`) for the full file-by-file summary.

## Status (Milestone 12 — Shadow Trading Framework, Live Observation, and Operational Monitoring)

A new module, `shadow` (ADR-0013), exists for the first time — it drives the identical, unmodified `pipeline.UltronCoordinator` over live-representative market data and records every candidate/veto/approval/regime decision, without ever submitting an order. Summary (see `shadow/README.md`'s own Status section for full detail):

- **`docs/19-observability-and-runbooks.md`** (new): the roadmap-reserved, previously-unwritten observability document — Sev-1/2/3 severity scale, metrics catalogue, 9-type alert catalogue, health-dashboard data-structure catalogue, halt/recovery runbook shape, and an explicit honesty statement distinguishing this milestone's observation-only "shadow" from `docs/15` §7's pre-promotion Shadow validation stage.
- **`shadow.session`/`.events`** (new): `ShadowSession` (immutable, insert-once metadata, session-scoped fingerprint) with lifecycle status derived from the latest `shadow_events` row — never a mutable column (`aurum_shadow` has no UPDATE grant, mirroring `registry.strategy_state_events`'s pattern exactly). Seven typed Shadow Decision Log constructors persist every no-trade/candidate/rejection/veto/approval/validation-result/promotion-recommendation, unconditionally — nothing disappears.
- **`shadow.runner`** (new): `ShadowTradeSink` — a structural no-op `TradeSink`, proving "never submits an order" directly. `ShadowRunObserver` reconstructs the full decision trail by reading back already-persisted `pipeline`/`risk`/`intelligence` records after each cycle — zero modification to pipeline internals. `run_shadow_cycle` catches any genuine pipeline exception, records a Sev-1 `UnexpectedPipelineException` alert, halts the session, and re-raises.
- **`shadow.monitoring`/`.alerts`/`.health`/`.comparison`/`.metrics`** (new): operational counts (provider health/latency reused directly from Milestone 7, plus new missing/late-candle and per-stage failure tracking); nine deterministic alert **types** with no delivery channel (B-12 unchanged); nine pure health-dashboard data structures (no frontend built, by instruction); historical comparison via `research.similarity` (Milestone 5, unchanged) with only references ever persisted, never a probability; daily research metrics computed purely from the session's own event log.
- **Migration `0016`** (new): schema `shadow`, role `aurum_shadow` (SELECT/INSERT only), tables `shadow_sessions`/`shadow_events`.

**Blocked/partial, by design, not oversight:** no broker connection, no live order, no paper account, no notification delivery (B-12 open, unchanged), no frontend, no AI decision, no automatic optimisation. Using `risk.DeterministicRiskEvaluator` in a shadow session observes realistic sizing against live data but does not change its `docs/09` §8 live-readiness status anywhere in this platform.

See the Milestone 12 completion report (root `README.md`) for the full file-by-file summary.

## Status (Milestone 11 — Research Validation Framework, Walk-Forward Analysis, and Robustness Testing)

`research.validation` can now produce genuine `proceed`/`revise`/`reject` verdicts instead of a permanent `insufficient_evidence` placeholder — B-11 further resolved, not closed. Summary (see `research/README.md`'s own Status section for full detail):

- **`docs/27-validation-and-promotion-gates.md`** (new): every numeric gate `docs/15` deferred here, now fixed — minimum trade counts (`docs/15`-sourced), walk-forward efficiency floor, robustness bounds, complexity/trial budgets, Bonferroni multiplicity-adjustment formula, holdout minimum trades — labelled sourced or `[RESEARCH DEFAULT — UNVALIDATED]` throughout.
- **`research.gates`/`.walkforward`/`.metrics`/`.validation`/`.promotion`/`.reports`** extended or new: `ValidationGates` (registered via `registry.parameters`, mirroring `risk.profile.RiskProfile`); a second walk-forward window scheme (`"expanding"`, alongside unchanged `"rolling"`); Sharpe ratio/recovery factor/strategy+regime breakdowns/R-multiple distribution; every gated validation stage function now optionally consults real thresholds (`gates=None` reproduces prior behaviour byte-for-byte); a four-outcome promotion recommendation (`continue_research | needs_more_evidence | candidate_for_validation | reject`) with no live-approval-equivalent state (NG-06); an aggregate `FamilyValidationReport`.
- **`intelligence.get_regime_record_by_ref`** (new, one function): resolves a `classification_ref` to its `RegimeRecord` — the read `research`'s new regime-breakdown reporting needs.
- **`risk`** untouched this milestone.

**Blocked/partial, by design, not oversight:** every `docs/27` threshold remains unvalidated against real trade data (B-01 open); shadow-duration/rollback gates are documented but not wired to code (no shadow-trading system exists); no path to a live-approval-equivalent recommendation exists anywhere.

See the Milestone 11 completion report (root `README.md`) for the full file-by-file summary.

## Status (Milestone 10 — Deterministic Risk Engine, Position Sizing, and Account Protection)

`risk.DeterministicRiskEvaluator` is real and operational for the first time. Summary (see `risk/README.md`'s own Status section for full detail):

- **`docs/08-broker-and-account-model.md`**/**`docs/09-risk-rules.md`** (new): a provider-neutral account/instrument/portfolio/cost data model and the full deterministic rule set/sizing formula — every PD-12 figure (`docs/01` §4) reproduced exactly and cited, every other threshold a registered, labelled `[RESEARCH DEFAULT — UNVALIDATED]` parameter (ADR-0012), never a silent literal.
- **`risk.account`/`.profile`/`.sizing`/`.evaluator`** (new): exact fixed-fractional, cost-aware, broker-normalized sizing arithmetic (`docs/09` §5) and a real `DeterministicRiskEvaluator` satisfying the existing `RiskEvaluator` Protocol — replay-safe, idempotent, never mutates its inputs. All 22 veto reason codes from the task's closed list are reachable and tested. `AlwaysVetoRiskEvaluator` is completely unchanged and remains the only evaluator any live/default code path uses.
- **`risk.decisions`** extended: `RiskApproval` gains 12 new self-contained audit fields (account/instrument/cost content-addressed references, entry/stop/target, stop distance, risk fraction, cash risk, cost, margin, resulting total open risk, calculation fingerprint) — one additive migration (`0014`).
- **`research.risk_reporting`** (new): `RiskDecisionRecorder`/`compute_risk_run_metrics` — real backtest parity reporting (approval/veto counts by reason, cash risk utilization, per-strategy allocation) proven against a real `run_backtest` call using the real evaluator, not a fixture.
- **A genuine design constraint resolved, not a bug**: `PortfolioState` is deliberately a caller-supplied snapshot, not an autonomously-tracked ledger — no position-lifecycle table exists anywhere in this platform yet, and inventing one would have fabricated a capability outside this milestone's scope (`docs/08` §5).

**Blocked/partial, by design, not oversight:** every account/instrument fact is synthetic (`docs/08` §3.1/§4.1) — B-04/B-05 are further resolved (a real engine and a real data-model home now exist), not closed (no real broker or account decision exists). This evaluator is **research-ready, not shadow-ready, not live-ready** — `docs/09` §7 explicitly does not change `pipeline.coordinator`'s fail-closed default.

See the Milestone 10 completion report (root `README.md`) for the full file-by-file summary.

## Status (Milestone 9 — Regime Engine Activation)

`intelligence.RegimeEngine` is real and operational for the first time. Summary (see `intelligence/README.md`'s own Status section for full detail):

- **`docs/10-regime-definitions.md`** (new): the taxonomy-configuration document `docs/17` always deferred to — every Tier-A/Tier-B regime, transition rules, priority order, classification inputs, thresholds (all `[RESEARCH DEFAULT — UNVALIDATED]`), a confidence model, and an honest list of which `docs/17` §4.1 inputs remain genuinely unimplemented (deferred, not fabricated).
- **`intelligence.regime`** rewritten: `classify()` evaluates a real, deterministic, priority-ordered condition set (6 Tier-A regimes with genuine rules, `balanced_range` a disclosed residual) plus a full DOC-17 §7 hysteresis state machine (dwell suppression, hard-exit bypass, `transition` emission/resolution) — no longer structurally confined to `"uncertain"`. Tier B remains structurally unreachable, now proven by a dedicated defensive test.
- **One new feature**: `close_price` (`intelligence.features`/`.engine`, `FEATURE_VECTOR_SCHEMA_VERSION` `fv-v2` -> `fv-v3`) — the only new input needed; every other classification input already existed (`atr`, `true_range`, `rolling_range`, `rolling_data_availability`, `ema_close_1h`). No external API, no credential, no invented market data.
- **All three real strategies verified against the real engine**, not a fake: `tests/test_intelligence_regime_strategy_integration.py` feeds `RegimeEngine.classify()`'s genuine output into `TrendPullbackStrategy`/`FailedBreakoutStrategy`/`OpeningDriveStrategy` and confirms correct accept/reject behavior — including that Trend Pullback and Opening Drive, which deliberately share `bull_trend`/`bear_trend` (`docs/25` §3), both genuinely accept the identical real record.
- **A genuine bug found and fixed**: the hysteresis suppression path originally could echo back a structurally-impossible previous regime (e.g. Tier B) verbatim rather than defensively routing it through the same "nothing stable to protect" path already used for `uncertain`/`transition` — caught by a T-PROP test sweeping previous-regime values, not by inspection.

**Blocked/partial, by design, not oversight:** every threshold is a research default (B-06 further resolved, not closed — full resolution needs the `docs/17` §12 validation campaign against real data, blocked on B-01). `activation_state="research_only"` is unchanged for all three strategies (`pipeline.strategy_bootstrap`) — nothing here is live-eligible; B-07 remains open independently. `docs/17` §4.1's full multi-timeframe structure/persistence/efficiency/volume/macro-proximity catalogue remains genuinely unimplemented (`docs/10` §3.4).

See the Milestone 9 completion report (root `README.md`) for the full file-by-file summary.

## Status (Milestone 8 — Opening Drive Strategy)

`strategies` gains its third real strategy family. Summary (see `strategies/README.md` and `pipeline/README.md`'s own Status sections for full detail):

- **`docs/25`** (new): Opening Drive strategy spec (`0.1.0-PROPOSED`), formalizing DOC-16 GM-13's session-open-drift hypothesis. Proposes the concrete answer to `docs/07` §11's "London open, New York open, or both" question left open since Milestone 3 — both, whichever most recently opened at any evaluation instant — further informing B-08's research half without resolving it (resolution still needs the DOC-15 validation campaign against real data). Adopts `docs/17` §3.2's own [PROPOSED] regime-compatibility entry for Opening Drive directly (`bull_trend`/`bear_trend`, the same slice Trend Pullback occupies, via a structurally different session-open-breakout mechanism).
- **`strategies.opening_drive`** (new, real, research-only): `parameters.py` (8 `FP-13xx` parameters), `rules.py` (session-selection, opening-range, drive-direction, trigger primitives — needs no swing/level primitive at all, purely session-open-time anchored), `strategy.py` (`OpeningDriveStrategy`, DOC-25 §6-§9 implemented exactly as written including its still-open items). `STRATEGY_VERSION = "0.1.0-research"`, `activation_state="research_only"` permanently — not an approval.
- **`pipeline.strategy_bootstrap`** now registers all three real strategy families; `build_strategy_registry()` wires all three instances. No change was needed in `eligibility.py`/`validation.py`/`ranking.py`/`candidates.py` — re-verified, not re-assumed, by a new genuine three-candidate ranking test.
- **A genuine bug found and fixed while writing tests**: none in production code this milestone — two test-construction bugs were caught and fixed in the new opening_drive test fixtures themselves (a `trigger_window` boundary off-by-one and an initial single-candle expiry fixture that didn't actually reach the deadline), both corrected before being trusted.

**Blocked/partial, by design, not oversight:** B-06 (regime thresholds) keeps `RegimeEngine.classify()` returning `"uncertain"` always, outside Opening Drive's `supported_regimes` — the strategy is structurally unreachable in any real pipeline run, identical to Trend Pullback/Failed Breakout. B-08's research half remains open pending real data. B-07 remains open (§16 unsigned; 3 of 4 strategy specs now exist, `range_reversion`/`docs/26` still doesn't).

See the Milestone 8 completion report (root `README.md`) for the full file-by-file summary.

## Status (Milestone 7 — Provider Redundancy, Health, Selection, and Failover)

`marketdata` gains a provider-management layer, independent of (never a replacement for) the Milestone 2 vendor-adapter architecture. Summary (see `marketdata/README.md`'s own Status section for full detail):

- **`marketdata.providers`** (new package): `ProviderRegistry` (in-memory, deliberately not database-backed), heartbeat-derived health classification, priority-based selection with failover/recovery events, clock-alignment synchronization, cross-provider precision/gap/drift quality checks (extends, not duplicates, `marketdata.reconciliation`), partial-outage/late-bar detection, a streaming connection-manager state machine (no concrete streaming adapter exists — no candidate has a verified credential-free streaming endpoint), pre-ingestion snapshot manifests, and real (non-fabricated) performance benchmarking. Every health/failover/stream-state transition and every snapshot creation enters the existing `audit` event log — no new migration.
- **`docs/28`** (new): live web research on seven candidate providers beyond `docs/06`'s London Strategic Edge. **OANDA recommended primary, Twelve Data recommended failover** — the only two whose own documentation confirms string-encoded (never-float) wire prices, resolving the ADR-0003 unknown that has blocked London Strategic Edge since Milestone 3. B-01 further informed, not resolved.
- **Four new boundary-only adapters** (`marketdata.adapters.oanda`/`.twelve_data`/`.massive`/`.finnhub`), mirroring `london_strategic_edge.py`'s pattern exactly — structurally present, real declared capabilities, fail closed on every data-fetching call. dxFeed, Databento, and MetaTrader 5 deliberately did not get adapters (enterprise sales gate / futures-vs-spot product mismatch / Windows-only architecture mismatch respectively — `docs/28` §7-9).
- **`providers/bootstrap.py`** assembles the default registry from all six existing adapters (fixture + London Strategic Edge + the four new ones) with real capability data sourced from `docs/06`/`docs/28`.
- **A genuine bug found and fixed**: `providers.base.fetch_historical_bars_safely`'s "never raises" contract was false for every boundary-only adapter (its `try` wrapped a generator-function *call*, which never executes the function body — only iteration does) until this milestone's own new tests caught it.

**Blocked/partial, by design, not oversight:** B-01 remains open for every provider researched — no credential exists in this environment for any of the seven. No live streaming adapter exists (no verified credential-free endpoint). No spread/bid-ask quality check reports a guessed value where a source has no such field (B-03 open).

See the Milestone 7 completion report (root `README.md`) for the full file-by-file summary.

## Status (Milestone 5 — Multi-Strategy Opportunity Engine and First Strategy Candidate)

Project Aurum is now a multi-strategy platform, not a single-strategy pipeline. Summary (see each module's own README for full detail):

- **Strategy Registry** (`registry`): `strategy_registrations`/`strategy_state_events` — four families registered (`trend_pullback` implemented; `failed_breakout`/`opening_drive`/`range_reversion` honestly `not_implemented`, no fake logic).
- **Strategy Eligibility Engine** (`pipeline.eligibility`): deterministic `eligible`/`unavailable`/`suspended`/`ineligible`, always with reason codes, checked *before* any strategy's `evaluate()` runs.
- **Candidate Validation** (`pipeline.validation`): feature completeness, data quality, regime/session compatibility, news restrictions, staleness, duplicate/leg suppression (DOC-14 C-08/OD-6, enforced here since the strategy itself is stateless), execution viability, geometry, account restrictions, risk preconditions — every outcome persisted, nothing silently dropped.
- **Opportunity Ranking Engine** (`pipeline.ranking`), "the heart of Project Aurum": a deterministic tie-break chain (never a fabricated weighted score) resolving same-direction/opposite-direction conflicts, duplicate suppression, leg supersession, and staleness down to at most one published winner, or No Trade.
- **News Context** (`intelligence.news`): deterministic blackout/severity/minutes-until-since interfaces; `EMPTY_CALENDAR` is the honest default (no vendor exists, B-10 open).
- **Historical Similarity** (`research.similarity`): infrastructure only, matching on strategy/regime/session/volatility-class/feature-distance; never a probability or edge claim; not wired into live ranking (`pipeline` cannot import `research`).
- **Trend Pullback** (`strategies.trend_pullback`): DOC-14 implemented exactly as written, including its still-open items, as an explicitly **research-only** hypothesis (`STRATEGY_VERSION="0.1.0-research"`, `activation_state="research_only"` permanently) — never an approval of docs/14 §16. Two new real-time Feature Engine features (`atr`, `ema_close_1h`) were added to `intelligence.engine` to serve it; swing/leg/pullback-depth logic is computed directly over `MarketView`-served candles (not a Feature Engine feature — see `rules.py`'s docstring for why).
- **Regime status, honestly reported:** B-06 remains open, so `RegimeEngine.classify()` always returns `"uncertain"`, which is outside Trend Pullback's `supported_regimes` — the Eligibility Engine rejects it structurally in every real pipeline run, independent of `activation_state`. Two independent fail-closed mechanisms, not one relying on the other.

**Blocked/partial, by design, not oversight:** B-06 (regime thresholds), B-07 (docs/14 §16 unsigned), B-10 (no calendar vendor) all remain open — this milestone builds every mechanism each blocks without fabricating the missing threshold, calendar, or approval.

See the Milestone 5 completion report for the full file-by-file summary and honest research outcome.

## Status (Milestone 4 — Deterministic Backtesting, Research Validation, and Experiment Infrastructure)

`strategies.framework`, `risk`, and `research`'s backtest/validation infrastructure are now implemented (see each module's own README). Summary:

- **Backtest engine, operational:** `research.run_backtest` drives the *exact* live decision code path (`pipeline.UltronCoordinator` — strategy invocation, feature/regime consultation, risk evaluation are all real now) over historical data via `SimulatedClock`, with `research.execution.ExecutionSimulator` standing in for a live Signal Publisher (the one documented live/backtest divergence point, P-03). No separate research-only strategy path exists.
- **Strategy framework, operational; no strategy content:** `strategies.framework.StrategyInterface`/`StrategyContext`/`SetupCandidate`/`NoTrade` are real. `MarketViewLike`/`FeatureViewLike`/`CandidateLike` structural `Protocol`s let `strategies`/`risk` accept the real `marketdata`/`intelligence`/`strategies` objects without importing those modules (docs/03 §4). No strategy is implemented anywhere in production code (B-07 open) — only test fixtures.
- **Execution model (DOC-11), newly written:** `docs/11-backtest-execution-model.md` defines market/stop/limit fill rules, the stop-priority ambiguity policy, gap handling, and a three-component cost model — every ambiguous case resolved conservatively (never in the simulated trader's favour). Concrete spread/slippage magnitudes remain unset (B-03 unresolved).
- **Risk engine, infrastructure only, not operational:** `risk.AlwaysVetoRiskEvaluator` vetoes every candidate unconditionally — B-04/B-05/DOC-09 are open, so there is no approved sizing model. Hash-bound approval/veto persistence (P-05) is real and tested.
- **Research validation pipeline (DOC-15 §7):** every currently-specified stage is implemented, but since B-11 (numeric promotion gates) is open, the realistic terminal verdict is always `insufficient_evidence` or `reject` — never `proceed`. Demonstrated against a null-effect fixture (AC-15-6) and a deliberately overfit fixture (rejected by the holdout gate).
- **Experiment registry, metrics, walk-forward, robustness, reports:** all real, deterministic, and seeded where randomness is involved (`common.rng.SeededRng`). All trial variants are persisted, not just winners.

**Blocked/partial, by design, not oversight:**
- B-03 (spread data), B-04/B-05 (account/sizing model), B-09 (execution-model numeric magnitudes and parity tolerance), B-11 (validation/promotion numeric gates): all remain open — this milestone builds the *mechanism* each blocks, never fabricates the missing number.
- B-07 (strategy specs): open — no strategy exists anywhere in production code.

See the Milestone 4 completion report for the full file-by-file summary and acceptance-criterion checklist.

## Status (Milestone 3 — Deterministic Analytics, Feature Engine Foundation, and Market Regime Research Infrastructure)

`intelligence` and `research` are now implemented (see each module's own README for full status). Summary:

- **Feature engine (DOC-18), operational:** the authoritative `(feature_id, version)` registry, ten mechanical foundational features (candle return, true range, rolling range, candle body/wicks, distance from previous extrema, session context, rolling data availability), `FeatureEngine` orchestration producing immutable, content-hashed, lineage-bearing `FeatureVector`s (idempotent on `feature_vector_ref`, T-REPLAY-safe), and `FeatureView` for read-only time-bounded access to already-persisted values.
- **Regime engine (DOC-17), infrastructure only, not operational:** `RegimeEngine.classify` implements the exact documented pure-function interface but always returns `"uncertain"` — B-06 (every RP-xx threshold) is open, so there is no condition set to evaluate. Tier B (`accumulation`/`distribution`) is structurally unreachable, not merely disabled.
- **Numeric determinism:** ADR-0010 introduces `DecimalValue` (mantissa+scale, exact decimal arithmetic under a pinned `Context`) for computed feature/regime values, extending ADR-0003's determinism discipline from raw vendor prices to derived analytics without touching `Price` itself.
- **Parameter registry:** ADR-0012 unifies DOC-14/17/18's FP-xx/RP-xx/bare-name parameter references into one `registry.parameters`/`parameter_versions` mechanism (supersedes ADR-0005). Only mechanical computation parameters (rolling-window length) are actually valued this milestone — no trading threshold is set.
- **Research substrate:** `research` implements DOC-15 §4's hypothesis registration and an immutable, content-hashed dataset-snapshot mechanism (`intelligence.snapshots`, re-exported from `research` — building a snapshot needs `marketdata` access, which the import matrix does not grant `research` directly) plus a holdout-region read gate (DOC-15 §5.4). No experiment tracker, trial accounting, or promotion governance — nothing exists yet for those to attach to.
- **Sessions/time (docs/07):** full mechanical `zoneinfo`-based session/DST implementation in `intelligence.sessions` — London/NY/Asian windows, overlap, weekend closure, daily-candle boundary (Aurum's own convention, pending vendor reconciliation). Zero trading-edge claims.

**Blocked/partial, by design, not oversight:**
- B-01 (vendor): partially resolved by `docs/06` — public-documentation facts only; credential-gated details remain unverified.
- B-06 (regime thresholds): open — this is *why* the regime engine has no condition logic at all.
- B-08 (sessions/DST): partially resolved by `docs/07`; the Opening Drive research question is explicitly left open (docs/07 §11).
- Import matrix gap discovered and fixed: `apps/core/pyproject.toml`'s import-linter contracts did not previously forbid `marketdata` from reaching `intelligence` (now added to an existing contract), nor `research` from directly importing `marketdata` (now a new, direct-imports-only contract — `research` legitimately reaches `marketdata` *transitively* through `intelligence`, which the matrix does allow it to import; docs/03 §4 itself is otherwise unchanged).

See the Milestone 3 completion report for the full file-by-file summary, documentation decisions, and acceptance-criterion checklist.

## Status (Milestone 2 — XAU/USD Market Data Foundation and Deterministic Replay)

`marketdata` is now implemented (see `src/aurum_core/marketdata/README.md` for the full module-level status). Summary: vendor-neutral adapter interface + a fully functional synthetic `FixtureFileAdapter` + a `LondonStrategicEdgeAdapter` adapter-boundary-only stub (blocked — see below); idempotent L0→L1→L2 historical ingestion with exact `Price` precision (ADR-0003, never float) and full lineage; deterministic candle identity (ADR-0009); data integrity checks including structural exclusion of synthetic data from `verified` status (docs/02 P-11); `MarketView` with physically-enforced look-ahead prevention; `HistoricalReplayer` driving a new `SimulatedClock` (`common/clock.py`) over the same `EventBus`/contract types live processing would use. `registry` gained `transformation_versions` (docs/04 §7). `intelligence`, `strategies`, `risk`, `signals`, `learning`, `research`, `ai_gateway` remain untouched, empty, docstring-only packages — none of their subject matter exists yet (all explicitly excluded from this milestone).

**Blocked, by design, not oversight:**
- Live/real vendor data: B-01 unresolved (`docs/06` doesn't exist); PD-08 explicitly forbids depending on "London Strategic Edge"; that adapter's data-fetching methods always raise `VendorAdapterUnavailableError`. Every ingestion test in this repo runs through `FixtureFileAdapter` (synthetic, P-11-tagged) instead.
- Sessions/calendar boundaries, DST handling, market-closure-vs-unexplained-gap classification: `docs/07-sessions-and-time.md` (B-08) doesn't exist. Zero session logic was written — implementing any would mean inventing an unapproved convention.
- Daily (`"D"`) candles: the daily-boundary convention is an open sub-decision (docs/04 §5) tied to the same unresolved vendor decision. Only `1m, 5m, 15m, 1h, 4h` are built.
- `TickReceived`: not implemented — every adapter this milestone supplies is bar-shaped, not tick-shaped.

See the Milestone 2 completion report (delivered alongside this change) for the full file-by-file summary, documentation deviations, and acceptance-criterion checklist.

## Status (Sprint 1 Milestone 1 — walking skeleton)

`registry`, `audit`, and `pipeline` are implemented (see each module's own README). `CandleClosed` (fixture) -> `UltronCoordinator` -> `NoTradeRecorded` + `ReproducibilityFingerprint`, persisted, full audit trail, published on the event bus — end to end, against real PostgreSQL/TimescaleDB, no mocks. `strategies`, `risk`, `intelligence`, `marketdata`, `ai_gateway`, `signals`, `learning`, `research` remain empty, docstring-only packages — none of their subject matter exists yet (all explicitly excluded from this milestone).

**Verification limitation, stated plainly:** the sandbox this milestone was implemented in has no Docker, no system package manager, and no installable PostgreSQL binary. Every check *not* requiring a live database was run for real and passes (Black, Ruff, MyPy strict, import-linter, and 63 of 81 `apps/core` tests). The 18 tests requiring Postgres (integration, replay, schema-grant, registry, audit) were **not executed** — they skip cleanly with an explicit reason (`tests/conftest.py`) rather than failing on a raw connection error. They are designed to run in CI (`.github/workflows/ci.yml`, real `postgres`/`redis` service containers) and locally via `make up && make test`, but have not been observed passing by the implementer. Treat them as reviewed-but-unexecuted until either runs.

## Status (Sprint 1, Ticket 1 — Repository Foundation and Python Project Scaffold)

`pyproject.toml`, the `aurum_core` package tree (all module `__init__.py` files), and a minimal FastAPI app with `/health` and `/ready` endpoints exist. No trading logic, no database models, no market data, no strategies, no AI agents, no risk, no regime/feature engine, no broker connectivity — every `aurum_core` submodule beyond `common` and `api` is an empty, docstring-only package. `registry`, `audit`, and `pipeline` remain unimplemented pending later Sprint 1 tickets; `migrations/` remains empty (no database models exist yet).

### Status update (Sprint 1, Ticket 3 — Authoritative Core Event Contracts Package)

`aurum-contracts` (`../../packages/contracts`) is now a declared local dependency — the authoritative event-contract binding, consumed via `from aurum_contracts import ...`. Nothing in `aurum_core` uses it for actual decision logic yet (pipeline/event bus are later tickets); `tests/test_contracts_import.py` proves the import path works.

### Local setup

From the repository root — `make up` handles venv creation (both packages), brings up Postgres+Timescale and Redis, and applies migrations in one step:

```
make up
```

Equivalent by hand:

```
cd packages/contracts && uv venv && uv pip install -e ".[dev]"
cd ../../apps/core && uv venv && uv pip install -e ".[dev]"
cp .env.template .env   # optional; defaults work without it
docker compose -f ../../infra/compose/docker-compose.dev.yml up -d --wait db redis
alembic -c migrations/alembic.ini upgrade head
```

### Running

```
source .venv/bin/activate
aurum-core                # or: python -m aurum_core
curl http://localhost:8000/health
curl http://localhost:8000/ready
```

### Checks

From the repository root: `make check` (lint + typecheck + import-lint + test for both packages). By hand, from `apps/core/`:

```
black --check src tests migrations
ruff check src tests migrations
mypy
lint-imports
pytest
```
