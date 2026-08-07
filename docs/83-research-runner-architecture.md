# 83 — ResearchRunner: Continuous Research Operating Infrastructure

**Not a numbered ROADMAP.md milestone.** A freeform infrastructure
initiative requested directly, thematically closest to ROADMAP.md's
"Parallel Tracks -> Track 3 — Research Substrate Completion" and
`docs/41`'s standing mission, but not literally specified in either.
Documented here as its own initiative rather than mislabeled as an
existing numbered milestone. Extends: `aurum_core.marketdata`,
`aurum_core.intelligence`, `aurum_core.research` (Milestones 65-68),
`aurum_core.registry`.

## 1. Purpose

Milestones 65-68 built the individual pieces of Aurum's research
pipeline (real data ingestion, integrity/certification, feature
generation, regime classification, regime validation reporting) as
separate, manually-invoked scripts. `research_runner` turns this into a
real, unattended, reproducible system: one command runs the full
pipeline stage-by-stage with fail-closed semantics, every execution is
durably recorded as evidence (never overwritten), a run is automatically
compared against its predecessor, one dashboard shows the state of
everything, and a campaign can run daily, automatically becoming
eligible once its own data-depth prerequisite is met — **with no change
to any strategy, feature-calculation, regime-classification, or
threshold logic anywhere in the platform.** This document covers
architecture, execution flow, failure modes, and design decisions;
`apps/core/src/aurum_core/research_runner/README.md` covers the
file-by-file summary.

## 2. Architecture

### 2.1 Module placement

`aurum_core.research_runner` is a new top-level module (mirroring
`research_scheduler`'s own precedent: a new top-level module for a
genuinely cross-cutting concern, rather than forcing it under an
existing package with an incompatible import contract).

Two existing packages were considered and ruled out by their own
import-linter contracts before this placement was chosen:

- **`aurum_core.operator`** (where `daily_planning`/`daily_briefing`
  live, the closest *structural* precedent for the manifest/evidence/
  comparison/dashboard shapes below) is forbidden from importing
  `marketdata`/`intelligence`/`registry`/`pipeline` at all, even
  indirectly. `research_runner` structurally needs all of those.
- **`aurum_core.research_scheduler`** is forbidden from `research`
  itself, on top of everything `operator` is forbidden from.

The only existing module with sanctioned reach across `marketdata` +
`intelligence` + `research` + `registry` together is `pipeline` — but
`pipeline` owns the *live* decision coordinator (`UltronCoordinator`),
and stuffing a batch/offline research orchestrator into it would blur
that boundary. `research_runner`'s own import-linter contract instead
grants it the same broad *read* reach `pipeline` has, while being
**directly** forbidden from `strategies`/`risk`/`signals`/`ai_gateway`/
`pipeline`/`api` — the entire live decision/execution/advisory surface
— so it can never become a second way to reach a live trading decision.
(`allow_indirect_imports = "True"` is set on that contract because
`research.regime_validation` — a real, reused Milestone 68 primitive —
transitively touches `risk`/`strategies` through `research.execution.
TradeResult`'s own unrelated type-shape needs; the contract still fully
blocks `research_runner`'s own code from importing either directly.)

### 2.2 Two independent "manifest" systems, both reused, neither
duplicated

`marketdata.dataset_certification`'s `DatasetManifest` (identity of one
imported/certified vendor pull) and `registry.DatasetSnapshotManifest`
(identity of the verified candle range features/regime were evaluated
over, produced via `intelligence.snapshots.create_feature_regime_
snapshot`) are genuinely separate systems that happen to share the word
"manifest" — neither wraps the other anywhere in the codebase.
`research_runner`'s own `ResearchEvidenceRow` references both, by id
string, matching this codebase's established insert-only,
reference-by-id-string convention (never a cross-schema DB foreign
key).

### 2.3 The LSE import bridge — a genuine architectural finding

`marketdata.dataset_vendor_lse.import_from_london_strategic_edge`'s own
docstring calls it "the single official ingestion path for London
Strategic Edge." The first implementation of `research_runner`'s
`import_certify` stage called it directly on that basis. A full
happy-path test (mocking only the LSE HTTP layer, exactly like that
module's own test suite does) proved this wrong: the call certifies a
dataset — computing and persisting a real `DatasetCertificationReport`
— **without ever persisting a single `raw_bars`/`normalised_bars`/
`Candle` row for it**. Every downstream stage was therefore structurally
guaranteed to fail (`build_candles` finds nothing to build from,
`run_integrity_checks` reports the whole region missing).

Root cause: `marketdata.adapters.london_strategic_edge` (Milestone 65,
the real live-pipeline adapter feeding `marketdata.ingestion.
ingest_historical_bars`) and `marketdata.dataset_vendor_lse` (Milestone
23/ADR-0024, a *separate* vendor integration built for the
certification pipeline only) are explicitly, deliberately two
non-composable ingestion paths — confirmed by `adapters.london_
strategic_edge`'s own module docstring ("remain separate, purpose-built
ingestion paths feeding separate downstream pipelines") and by their
genuinely incompatible return types (`ImportBatchSummary`, plain
counts, vs `ImportResult`, bars-in-hand). Neither Milestone 65 nor
Milestone 68's own prior work in this codebase ever composed them —
both used the real adapter path for ingestion and registered a
`registry.DatasetSnapshotManifest` directly, without ever calling
`certify_dataset`.

**Fix**: `research_runner.import_bridge.import_and_certify_via_live_
adapter` fetches through the real adapter exactly once, then feeds the
identical, already-fetched bars into *both* pipelines — persistence via
a minimal `_PrefetchedAdapter` satisfying the same `HistoricalMarketDataAdapter`
Protocol `ingest_historical_bars` already depends on (no behavioural
change: that function only ever calls `.capabilities`/`.fetch_
historical_bars()`, both satisfied identically by real, already-fetched
data), and certification via the same `HistoricalBar` → `ImportedBar`
conversion `dataset_vendor_lse._build_bar` already performs from raw
JSON, applied one layer later. One vendor call; both "Import market
data" and "Dataset certification" are genuinely real, over genuinely
the same data, with no duplicated vendor call and no duplicated
certification logic.

### 2.4 No parallel feature/regime computation path

`research.backtest.run_backtest`/`pipeline.UltronCoordinator` only
reach `FeatureEngine`/`RegimeEngine` if at least one strategy is
enabled, and the only way to enable one in this codebase today is
monkeypatching `pipeline.coordinator`'s private module attributes — a
technique every existing test that needs this uses, but never something
production code should do. `research_runner.runner._generate_features_
and_regimes` instead drives the same three real, unmodified primitives
directly, once per verified candle in the campaign's window — exactly
the sequence `UltronCoordinator.handle_candle_closed` uses internally,
minus the strategy/risk/trade layer this module does not need. No
feature is computed, and no regime is classified, by any code this
initiative added.

## 3. Execution flow

`run_campaign(campaign_id, as_of, clock)` runs eight stages in
sequence, each recorded as `StageStarted`/`StageCompleted` (or
`StageFailed`/`StageSkipped`) in `ResearchRunEventRow`:

1. **`manifest_validation`** — the registered campaign's `inputs`
   declares `instrument`/`asset_class`/`timeframe`/`source_dataset_id`/
   `source_revision`; `required_datasets` declares `window_days`. Both
   are validated before anything else runs.
2. **`readiness_check`** — `readiness.check_warmup_readiness` counts
   real, non-synthetic candles before the campaign's window start
   against `ema_close_1h`'s real, currently-registered warm-up
   requirement (`intelligence.engine`'s own `EMA_PERIOD *
   EMA_BURN_IN_MULTIPLE`, `FP-0003` — read from the registry, never
   re-derived). Not ready → the run ends here with
   `outcome="skipped_not_ready"`, not a failure (task requirement 6).
3. **`import_certify`** — `research_runner.import_bridge.
   import_and_certify_via_live_adapter` (§2.3): one real fetch through
   `marketdata.adapters.london_strategic_edge`, feeding both real
   ingestion and a real `certify_dataset` call, gated by `marketdata.
   dataset_certification.assert_dataset_promotable_for_research`.
4. **`build_candles`** — `marketdata.candles.build_candles` (L1 → L2).
5. **`integrity_verification`** — `marketdata.integrity.
   run_integrity_checks`, fail-closed on anything but `"verified"` —
   reusing Milestone 68's own docs/07 §12 fix, the reason real
   multi-day windows can pass this at all.
6. **`feature_regime_generation`** — §2.4 above, plus `research.
   regime_validation.build_regime_validation_report` immediately after
   (**`validation_report`**, folded into the same stage boundary as
   generation since both read the same just-produced regime history).
7. **`research_metrics`** — `research.metrics.compute_metrics(trades=
   ())`. `research_runner` never runs a strategy, so this is a genuine,
   honest zero-trade-activity result every time, not a fabricated one.
8. **`persist_evidence`** — `evidence.persist_run_evidence`: both
   report documents (JSONB, verbatim from Milestone 68's own
   serialisers) and one compact `ResearchEvidenceRow`.

**Technical stage-order note, disclosed rather than silently
reordered**: dataset certification operates on raw/normalised bars
(L0/L1) and necessarily runs *before* candles exist to check integrity
over; the task's own listed order (Import → Integrity → Certification
→ …) is preserved as the vocabulary this document and the dashboard
use, but the actual call sequence is Import+Certify → Build candles →
Integrity, the order the data has to flow in.

## 4. Failure modes (fail-closed, task requirement 1)

Every stage either succeeds or raises. `run_campaign`'s one top-level
`try/except Exception` exists only to record *which* stage failed and
*why* (`ResearchRunRow.outcome="failed"`, `failed_stage`,
`failure_reason`) before **re-raising the original, unmodified
exception** — mirrors `research_scheduler.executor.run_job`'s "record
FAILED, then don't swallow" pattern. No stage catches and continues.

| Stage | Fails when | Exception |
|---|---|---|
| `manifest_validation` | campaign inputs missing a required key, or `window_days` isn't a positive int | `ResearchRunnerStageError` |
| `readiness_check` | (never raises — insufficiency is a skip, not a failure) | — |
| `import_certify` | no `AURUM_MARKETDATA_LSE_API_KEY` set; identity conflict against a prior manifest; dataset not `CERTIFIED`/`CERTIFIED_WITH_WARNINGS` from `source_origin="real_market"` | `ResearchRunnerStageError` |
| `build_candles` | any underlying DB/computation exception | propagates unmodified |
| `integrity_verification` | `IntegrityReport.new_state != "verified"` | `ResearchRunnerStageError` |
| `feature_regime_generation` | any underlying `FeatureEngine`/`RegimeEngine`/DB exception | propagates unmodified |
| `research_metrics` | any underlying exception | propagates unmodified |
| `persist_evidence` | any underlying DB exception | propagates unmodified |

A campaign that has never been registered raises `CampaignNotFoundError`
before any run/event row is ever created (there is no
`campaign_definition_id` to attribute it to).

## 5. Design decisions

- **Evidence and reports are append-only, never overwritten** (task
  requirement 3): every id in `research_runner`'s five tables is freshly
  minted per call; the `aurum_research_runner` Postgres role has
  SELECT/INSERT only, no UPDATE/DELETE — a DB-enforced fact, not a
  convention a bug could violate.
- **Historical comparison reads the immediately preceding persisted row,
  never live recomputation** (task requirement 4) — mirrors `operator.
  daily_planning.comparison.compare_daily_plans` exactly, including its
  "no prior evidence → report everything as new/absent" shape for a
  campaign's first-ever run.
- **The evidence dashboard is a pure projection, writes nothing, and
  contains no optimisation recommendations** (task requirement 5) — it
  states facts already present in the evidence it read (a count, a
  status, a fraction), never a "should"/"consider"/threshold-tuning
  suggestion. Its eight sections are all different fields of the same
  latest-evidence-per-campaign snapshot, so — unlike `daily_briefing`'s
  own generic document intermediate representation, needed there for
  ten runtime-varying sections — one plain dataclass plays that role
  here, walked directly by both renderers.
- **Scheduling is an idempotent, data-readiness-gated CLI, not a
  daemon or a forced fit into `research_scheduler`'s job queue** (task
  requirement 6) — `research_scheduler`'s `ResearchJobExecutor`
  Protocol has zero concrete implementations anywhere in this codebase,
  its five domains don't fit "run the data pipeline," and its
  readiness model (a fixed timestamp plus job-dependency completion)
  has no concept of *data-state* readiness at all. "No human
  intervention required" is delivered by (daily cadence, e.g. cron) +
  (a readiness check that skips, not fails, until its threshold is
  met) — the honest mechanism given this platform has no live
  daemon/deployment infrastructure yet (Phase C is still future); not a
  live-triggered mechanism this initiative does not actually build.

## 6. What this initiative explicitly does not do

No strategy logic, feature calculation, regime classification logic, or
threshold (`RP-xx`/`FP-xx`) value changed anywhere. No machine learning,
no optimisation, no new statistical method — every number this module
produces was already computed by an existing, unmodified primitive; this
module only sequences calls to them and records what happened.
