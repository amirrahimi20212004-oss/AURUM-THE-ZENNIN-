# Project Aurum

> **Latest work — P836 Real-Market Activation** (`docs/85`, ADR-0068): execution model fixed
> (`doc-11-v2`: stop/target resolved on the fill candle), stale feature-view test fixed, and the
> conditional-edge, recency and P836-ORB workstreams built on the P835 lab (`docs/84`, ADR-0067).
> **No experiment has run on real market data**: the four-year gold history is on the owner's
> MacBook and unreachable from the build session — see the P836 completion report below.

AI-assisted XAU/USD trading-signal platform. **Current phase: Phase 2 — Data Foundation (docs/05),
Milestone 23 (Historical Market Data Import and Certification) implemented, not yet committed, and
extended same-milestone with a real London Strategic Edge vendor adapter (ADR-0024) — see the two
Milestone 23 completion reports below.** Milestone 21 (Deterministic Feature Mining Engine) is the most
recent *committed* milestone.
Strategy/AI/risk logic remains gated by the Documentation Completion Checklist (docs/05 §8) and the
blocker register B-01…B-14 (docs/01 §7); Trend Pullback (`docs/14`), Failed Breakout (`docs/24`, Milestone
6), and Opening Drive (`docs/25`, Milestone 8) all have real implementations run through the Milestone 4
research pipeline, `intelligence.RegimeEngine` (Milestone 9) genuinely classifies market state,
`risk.DeterministicRiskEvaluator` (Milestone 10) genuinely sizes and vetoes candidates, `research.validation`
(Milestone 11) can genuinely determine whether a strategy family's evidence clears a real (if
research-default, unvalidated) bar, `shadow` (Milestone 12, ADR-0013) can run the entire deterministic
pipeline against live-representative data in a pure observation-only mode, `paper` (Milestone 13, ADR-0014)
can actually accept, fill, cancel, and expire simulated orders against an append-only portfolio ledger, and
`challenger` (ADR-0015) is the deterministic scientific-experimentation framework every future
strategy-*parameter* improvement must pass through: exactly one variable may differ between a champion and
its challenger, every challenger is driven automatically through backtest/walk-forward/
robustness/validation-gates/promotion-gates, and the framework produces only a **PROMOTION_RECOMMENDED** or
**DO_NOT_PROMOTE** recommendation — it never promotes anything itself. Milestone 15 remediated the
post-Milestone-14 repository audit (DB-dependent test discovery, a general API import-boundary contract,
cross-module metric consistency, structured risk-veto sub-reasons, `docs/23` broker-integration governance,
real-data activation readiness, and deterministic holdout-unlock governance, ADR-0016) — see that
milestone's own completion report (delivered in-session; not separately filed in this document). Milestone
16 built `edge` (ADR-0017), a deterministic Edge Intelligence and Probability Calibration Engine: every
completed trade becomes a permanent, immutable research observation, and this module computes exact
calibration/edge/robustness statistics over those observations — no AI, no machine learning, no
probabilistic randomness anywhere in it, and it never generates a trade, executes anything, modifies
strategy logic, or promotes anything. New this milestone, `edge` gains the deterministic evidence pipeline
(ADR-0018) that automatically converts completed `research`/`paper` trades into observations: a **pull**,
not a push — `research.execution.ExecutionSimulator` and `paper.broker.PaperBroker` are entirely untouched,
`edge` only reads their already-persisted, already-terminal records. Idempotent (reprocessing the same
trade returns the identical observation, never a duplicate), validated (fails loudly on non-terminal
outcomes, blank lineage, inconsistent timestamps, duplicate fingerprints — never silently repairs), and
`shadow`-excluded by design (shadow never simulates a fill, so there is nothing terminal to observe). Every
metric now also exposes a SUPPORTED/UNSUPPORTED/INSUFFICIENT_SAMPLE evidence status (`edge.evidence`), and
`edge.reports` gains Strategy/Setup/ORB-Type/Confidence-Bucket/Sample-Size dependency reports. New this
milestone, `probability` (ADR-0019) is a deterministic statistical engine — **not an AI** — that estimates
the probability a completed setup wins, purely from `edge`'s already-persisted observations: a closed-form
Beta-Binomial Bayesian model (`Beta(1, 1)` prior, posterior mean/variance in closed form, no numerical
Beta-quantile inversion) and a normal-approximation confidence interval that narrows with sample size and
widens with poor calibration. It owns no schema, table, or migration — a pure computation layer, the first
module in this platform to import `edge` (read-only). Below its own minimum sample threshold, every
probability-shaped output is `None`, never fabricated. New this milestone, `execution_analysis` (ADR-0020)
is a deterministic analytical layer — **not an AI, never alters execution behaviour** — explaining exactly
where a completed trade's realised R came from and where it was lost: a six-step waterfall (Expected Edge →
Spread → Slippage → Commission → Financing → Timing → Net Realised Edge) that telescopes to the ground-truth
realised R *exactly*, in exact `Decimal` arithmetic, with "Timing" as a disclosed residual rather than a
fabricated precise attribution for the unexplained remainder. It owns no schema of its own either, and has
no import path to `research`/`paper`/`risk` at all — its one input, `TradeExecutionRecord`, is an explicitly
caller-assembled shape, since no `CostModel` value or confirmed financing rate is persisted anywhere
queryable in this platform. New this milestone, `discovery` (ADR-0021) is the Research Discovery Framework —
**the laboratory, not the strategy**: every new hypothesis or feature idea is registered as a `ResearchUnit`
(reusing `research.hypotheses.register_hypothesis` directly, never duplicating it), evaluated through eight
deterministic (never machine-learning) feature-importance statistics, run through a nine-method Validation
Framework — including seeded permutation testing, a genuinely new statistical primitive this platform did not
previously have — and assembled into a fifteen-field Evidence Report whose promotion recommendation is a pure
function of that report alone. Its eight-stage promotion lifecycle (`draft → backtested → validated → shadow
→ candidate → approved → archived`, `rejected` a branch from any pre-`approved` stage) never reaches
`"approved"` without a stored `ADVANCE_RECOMMENDED` recommendation **and** a non-empty human identity — the
identical human-gated precedent `challenger.promotion.promote_challenger` already established in Milestone 14.
Version 1's instrument scope is closed by explicit design to Forex/Metals/Indices only. `discovery` owns its
own new schema — the first new schema since Milestone 17's `edge` — with two tables (`research_units`,
`discovery_events`), and has no import path to `shadow`/`paper`/`risk`/`challenger`/`probability`/
`execution_analysis`: its own `"shadow"` promotion status is a recorded label only, never a session start.
New this milestone, `feature_mining` (ADR-0022) computes reproducible quantitative features from
caller-supplied market bars for `discovery` to evaluate — **not a strategy engine**: no trade signal, no
strategy ranking, no execution, no parameter optimisation, no AI, no machine learning. It reconciles with
`docs/18` §1's claim that the live Feature Engine is "the only authoritative source of engineered market
features" by being exactly the "quarantined `research`-namespace" extension `docs/18` §14 itself names as a
valid future addition: structurally unreachable from `MarketView`, `pipeline`, or any strategy, and every
formula is independently reimplemented (never imported), even where a name overlaps with `intelligence.
features`'s own catalogue (True Range, ATR). Thirty v1 features across nine of twelve named categories
(Volatility, Momentum, Statistical, Volume, Liquidity, Market Structure, Temporal, Entropy, Information
Theory — Trend/Cross Instrument/Regime Dependent reserved, zero features, mirroring `docs/18` §14's own
precedent), a version-pinned in-memory registry, centralised preflight validation that never silently repairs
data, uniform quality scoring, and a dataset-fingerprint-keyed cache that is structurally never stale. Owns no
schema of its own, and imports only `common` — the strictest leaf contract in the platform, needing no
`allow_indirect_imports` exception at all. All three strategies remain **research-only hypotheses**, never an
approval of any spec's own §16 — no real trading strategy is live-eligible, every market-data provider
(London Strategic Edge plus six Milestone 7 research candidates) remains adapter-boundary-only (no
credentials, and for most, no published wire format either), the risk evaluator remains research-scoped
only, the research promotion recommendation has **no path to a live-approval-equivalent state** (NG-06),
the Champion-Challenger framework has **no path to autonomous promotion** (every promotion requires a
human-supplied identity, NG-06), the Paper Trading mode has **no path to a real broker order, live account,
or notification delivery** (B-12 open), and there is still no live account sizing decision, live signals, AI
agents, broker execution, frontend, automatic strategy promotion, or profitability claim anywhere in this
repository.

**Verified end-to-end:** like every prior milestone, Milestone 21 was verified against a real, running
PostgreSQL+TimescaleDB and Redis (`make up`), with Alembic unchanged at Milestone 20's `0023`
(`feature_mining` needs no migration of its own — it owns no schema; `alembic current == heads == 0023`) and
the full test suite executed for real, twice, to confirm idempotency — see `apps/core/README.md` "Status" and
the Milestone 21 completion report for the full breakdown, including what remains genuinely blocked or
infrastructure-only rather than implemented (real trade data B-01, live alert delivery B-12, real
broker/account B-04/B-05).

## What this repository contains right now

- `docs/` — the approved documentation set, now including `docs/36`-`docs/40` (Historical Market Data Import Architecture, Certification Specification, Operator Guide, Real-Data Readiness Blockers, First Real-Data Validation Plan — new this milestone, Milestone 23 — **not** `docs/05` §8 checklist items, see each document's own §1/header), `docs/35` (Deterministic Feature Mining Engine, Milestone 21 — **not** a `docs/05` §8 checklist item, see its own §2), `docs/34` (Research Discovery Framework / Alpha Laboratory, Milestone 20), `docs/33` (Execution Attribution and Realised Edge Decomposition, Milestone 19, filed as `docs/33` since the task brief's own requested `docs/32` slot was already taken by `docs/32-probability-engine.md`), `docs/31` (Edge Intelligence and Probability Calibration Engine, Milestone 16, amended Milestone 17 with the evidence pipeline §8–§9) and `docs/23` (Broker Integration and Live Execution Governance, Milestone 15) alongside `docs/30` (Milestone 14), `docs/29` (Milestone 13), `docs/19` (Milestone 12), `docs/27` (Milestone 11), `docs/08`/`docs/09` (Milestone 10), `docs/10` (Milestone 9), `docs/25` (Milestone 8), `docs/28` (Milestone 7), `docs/24` (Milestone 6), `docs/14` (Milestone 5), `docs/06`/`docs/07` (Milestone 3), and `docs/11` (Milestone 4) — see `docs/README.md` for index, status, and reading order
- `docs/adr/` — Architecture Decision Records ADR-0001–0004, 0006, 0007, 0009–0024 approved (ADR-0023/0024 new this milestone, Milestone 23); ADR-0005 superseded by ADR-0012; ADR-0008 candidate — see `docs/adr/README.md`
- `packages/contracts/` — the authoritative event-contracts package (`aurum-contracts`): canonical JSON Schema + explicitly-declared Python binding (unchanged this milestone — no new wire events were needed)
- `apps/core/` — the `aurum_core` modular monolith. Implemented: `common` (unchanged), `registry` (unchanged), `audit` (unchanged), `pipeline` (unchanged), `api` (unchanged), **`marketdata`** (extended this milestone, Milestone 23 — six new files inside the existing module: `dataset_contract.py`/`.instrument_registry.py`/`.dataset_import.py`/`.dataset_certification.py`/`.dataset_resampling.py`/`.instrument_templates.py`, plus `scripts/import_market_data.py`; the historical dataset import/certification capability, ADR-0023 — no change to the existing live/vendor-adapter path), `intelligence` (unchanged — `feature_mining` has no import path to it, by design), `research` (unchanged), `strategies.framework`/`.trend_pullback`/`.failed_breakout`/`.opening_drive` (unchanged), `risk` (unchanged), `shadow` (unchanged), `paper` (unchanged), `challenger` (unchanged), `edge` (unchanged), `probability` (unchanged), `execution_analysis` (unchanged), `discovery` (unchanged — no import path exists between it and `feature_mining` either way; a caller connects the two externally), and `feature_mining` (unchanged, Milestone 21): `categories.py`/`.feature.py`/`.metadata.py`/`.registry.py`/`.validation.py`/`.quality.py`/`.cache.py`/`.statistics.py`/`.volatility.py`/`.momentum.py`/`.volume.py`/`.liquidity.py`/`.structure.py`/`.temporal.py`/`.entropy.py`/`.information.py`/`.engine.py` — the Deterministic Feature Mining Engine, owning no schema, importing only `common`. `ai_gateway`/`signals`/`learning` remain empty, docstring-only packages — see `apps/core/README.md`
- `migrations/`, `infra/docker/`, `infra/compose/`, `.github/workflows/ci.yml`, root `Makefile`, `apps/core/pyproject.toml`'s `[tool.importlinter]` — all implemented, not placeholders; **no new migration this milestone** (`feature_mining` owns no schema) and one new import-linter contract (`feature_mining may not directly import anything beyond common`, 22 total, all kept) — see each directory's README "Status" section
- MLflow/Prometheus/Grafana and `apps/web` are deliberately not stood up yet — no experiments, metrics, or frontend exist for them to serve (later-phase concerns)

## Known blockers carried forward

- **B-01 (confirmed data vendor):** materially, though not fully, resolved for one vendor this milestone (ADR-0024, `docs/06` §12, `docs/39`) — a live London Strategic Edge API key, supplied directly by the user and never persisted anywhere in this repository, enabled a real, tested `aurum_core.marketdata.dataset_vendor_lse` integration (confirmed base URL/response schema, confirmed genuine `XAU/USD` spot coverage, a characterized and corrected gold-specific IEEE-754 float-precision defect). OANDA/Twelve Data/every other candidate remain exactly as uncredentialed as before this milestone.
- **B-03 (spread/bid-ask availability):** unchanged for the live pipeline; Milestone 23's `PriceQuad` bid/ask fields exist end to end for historical-file certification only, exercised against sample data only.
- **B-04/B-05 (account/sizing model):** unchanged this milestone (Milestone 10's status stands: further resolved, not closed).
- **B-06 (regime thresholds):** unchanged this milestone (Milestone 9's status stands: activated, not validated).
- **B-07 (strategy specs):** unchanged this milestone.
- **B-08 (Opening Drive session definition):** unchanged for the live pipeline; Milestone 23 adds a disclosed, provisional, mechanical weekend-closure detection rule scoped only to historical dataset certification — not a session calendar, not a resolution.
- **B-09 (backtest fill model):** unchanged this milestone — DOC-11's fill rules are reused unmodified by `challenger`'s own validation-pipeline backtests, never re-derived. Milestone 23 adds a second, independent, disclosed provisional UTC-midnight daily-boundary convention scoped only to historical dataset resampling — does not touch `SUPPORTED_TIMEFRAMES` or resolve this blocker for the live pipeline.
- **B-10 (news blackout rules):** open. Unchanged.
- **B-11 (validation/promotion numeric gates):** unchanged this milestone (Milestone 11's status stands: further resolved, not closed). `challenger` is a new *consumer* of `docs/27`'s gates, not a new source of validated thresholds.
- **B-12 (live alert delivery channel):** unchanged this milestone (Milestone 12's status stands: further informed by `docs/19`, not resolved — no notification channel exists anywhere in this repository).
- **B-14 (broker integration choice):** further informed, not resolved (Milestone 15, `docs/23`: selection criteria, unverified-facts disclosure, deployment stages, prohibitions, go/no-go checklist — no broker selected). `edge`, like `challenger`, has no import path to a broker adapter, `api`, `signals`, or `shadow` — a structural, not merely documented, guarantee; its Milestone 17 widening to `research`/`paper` is read-only (a pull), never a call in the other direction. `probability` (Milestone 18) has no import path to `risk` either — "Risk Profile" conditioning is honestly unavailable from `EdgeObservation` today (see the Milestone 18 completion report), not silently worked around. `execution_analysis` (Milestone 19) has no import path to `research`/`paper`/`risk` at all — no `CostModel` value or confirmed financing rate is persisted anywhere in this platform to read autonomously (see the Milestone 19 completion report). `discovery` (Milestone 20) has no import path to `shadow`/`paper`/`risk`/`challenger` at all — its own `"shadow"` promotion status is a recorded label only, never a session start (see the Milestone 20 completion report). `feature_mining` (Milestone 21) has no import path to anything but `common` at all — the strictest such guarantee in the platform (see the Milestone 21 completion report).

## Governing constraints (read before contributing anything)

- Deterministic code owns all numbers; AI agents own only language (docs/02 P-04).
- The Risk Engine veto is structural and cannot be overridden (P-05).
- No look-ahead; dual clocks; one strategy code path for backtest and live (P-02/P-03).
- Strategy, config, and risk-profile versions are immutable once referenced (P-06).
- No strategy implementation until docs/05 §8 items 1–9 and 13 are approved.
- No profitability claims anywhere (P-14).

## Layout (per docs/03 §7; import rules in docs/03 §4 are normative)

    apps/core/   Python modular monolith (aurum_core)
    apps/web/    Next.js frontend
    packages/contracts/  shared event/API schemas
    infra/       docker, compose, observability, deploy
    scripts/     backfill, snapshot, restore drills
    docs/        all project documentation

Build tooling is implemented: root `Makefile` (`up`, `down`, `migrate`, `test`, `lint`, `typecheck`,
`import-lint`, `check`, plus **`import-market-data`, new this milestone**), `.github/workflows/ci.yml`,
`apps/core/pyproject.toml`'s `[tool.importlinter]` (22 contracts mirroring docs/03 §4, unchanged this
milestone — every new file lives inside the already-governed `marketdata` module, so no new contract was
needed), `infra/docker/core.Dockerfile`, `infra/compose/docker-compose.dev.yml`, and `apps/core/migrations/`
(24 Alembic migrations — one new this milestone, `0024`, additive only to the existing `marketdata`
schema/role). `make up && make check` has been run against a real Postgres+Timescale/Redis stack for this
milestone, twice, to confirm idempotency: 1986 `apps/core` tests (73 new this milestone) + 220
`packages/contracts` tests (12 new this milestone, the four dataset events) — see the Milestone 23
completion report for the full breakdown. docs/05 Phase 1 and Phase 2 exit-criteria checkboxes remain
unchecked in docs/05 itself pending a documentation-owner sign-off pass, not because verification is
outstanding.

## P836 Real-Market Activation completion report

Full account: [`docs/85-p836-real-market-activation.md`](docs/85-p836-real-market-activation.md).

### What was asked, and what happened

| Priority | Outcome |
|---|---|
| 1 Execution integrity | **F3 confirmed and fixed** as execution model `doc-11-v2` (DOC-11 §4.5, ADR-0068): the fill candle is now checked, ambiguity resolved against the trader, in both `research` and `paper`. v1 kept for replay only; no stored row rewritten; families mixing versions refuse to pool. **F4**: the test was stale (fv-v1) and passed only on old rows in a shared database; now pinned to the exact fv-v4 entry set. |
| 2 Gold data | Located (MacBook Postgres, commit `67d497b`); **not reachable** from this session (container holds 15 fixture candles; network allows only GitHub/PyPI/LSE, LSE `/vault` retired). Audit, inventory and export paths built and tested. |
| 3 Real strategy tests | **0 real-market experiments.** 32 families are eligible on the gold export (P836 priorities 1-6, 8-9); VWAP/volume families BLOCKED (no volume in the export). |
| 4 Conditional edges | Built: walk-forward condition rules, ridge/regime models, NO TRADE, per-fold random-filter controls, BH, cost scaling, one frozen validation look. |
| 5 Recency | Built: long vs rolling 3/6/12/24m vs regime-conditioned, nested window selection, Holm; abstaining never counts as winning. |
| 6 NASDAQ ORB | P836-ORB built (5/15/30m; four entry modes; 1/1.5/2/3R and fixed holds; gap, range, ES-alignment conditions). **Execution BLOCKED**: no NQ data. Refuses gold. |
| 7 Continuation | The research loop runs every workstream concurrently under budgets; `python -m aurum_core.strategy_lab p836 --config …` writes the twelve-section report. |

### Engineering findings (the most useful part)

Running the whole programme on synthetic random walks — where no strategy
can have an edge — produced numbers that were too good, and each was traced
to a defect: a **look-ahead in the P835 lab engine** (the one-position slot
was freed only for resting orders that later filled, so future prices chose
which signals were taken: RECON-FVG-CE showed +0.10R on a random walk),
two flaws in the synthetic bars that handed limit orders and small stops a
free edge, a recency comparison that let abstaining "win", controls that
crashed signal-exit strategies, and two catalogue entries that could never
be scheduled. All fixed, each with a regression test shown to fail on the
old code. None raised an exception. Details: docs/85 §7.

### Verification results

- Lab: **184 tests pass** (P835 143 + 41).
- Targeted Aurum suites for the F3/F4 changes: 98 pass.
- `make lint` clean; `mypy --strict` clean (818 source files); `lint-imports` 51 kept.
- Full suite on the final code (`0d69a0e`, fresh test database): **17,106 passed, 2 skipped (opt-in live-LSE smoke tests), 0 failed** in 40m46s. P835 ended at 17,050 passed + 1 failed (F4); 17,051 + 41 lab + 14 Aurum tests = 17,106, and F4 now passes.

### Remaining limitations

- Every real-market deliverable is BLOCKED on the gold export; nothing was substituted.
- The export carries no volume and no bid/ask; VWAP and volume conditions stay unavailable on it.
- Engineering numbers in docs/85 describe the procedure, never a market.
- Existing Aurum strategies (Trend Pullback, Failed Breakout) run through `research.backtest`, not the lab; their only real campaign emitted zero candidates (docs/14).

### Next step (on the MacBook)

```bash
cd apps/core
.venv/bin/python scripts/strategy_lab_inventory.py                    # what is in the store
.venv/bin/python scripts/strategy_lab_export.py --instrument "XAU/USD" --timeframe 5m \
    --start 2022-01-01T00:00:00Z --end 2026-08-09T00:00:00Z --provider london_strategic_edge \
    --source-origin real_market --contract-type spot --licence "LSE account terms (owner)" \
    --out ~/Aurum-Research/data/xauusd_5m.csv
.venv/bin/python -m aurum_core.strategy_lab audit-data ~/Aurum-Research/data/xauusd_5m.csv
.venv/bin/python -m aurum_core.strategy_lab p836 --config ~/Aurum-Research/lab_config.json
```

## P835 Strategy Research Laboratory completion report

**Research outcome first: no experiment has run on real market data, so no strategy has a research result.** The laboratory is built and verified; the research itself is blocked on data access (details below and in `docs/84` §5). Nothing here claims or implies profitability.

### Architecture decisions

- **ADR-0067**: `aurum_core.strategy_lab` is a new top-level module quarantined in both directions — it imports nothing else in `aurum_core`, and nothing in `aurum_core` may import it (two new forbidden contracts; 51 kept). Research there can never become a live signal, order or permission by import. The only bridge from governed market data is `scripts/strategy_lab_export.py`, which reads through `marketdata.MarketView`.
- Float64/numpy computation (Decimal parsing at the file boundary, precision recorded on manifests), file-backed state (SQLite queue; append-only hash-chained JSONL evidence ledger, research memory and holdout ledger), explicitly seeded PCG64 — so the lab runs unattended on a laptop with no database server. Lab numbers are research evidence only; anything promoted must be re-implemented through the Decimal pipeline.
- Inherits DOC-11's conservative fills and ADR-0016's one-human-unlock holdout rule; adds research-only time/session/trailing/partial/signal exits, conservative *and* optimistic bounds per trade, and fill-bar resolution.
- Owner-declared costs only (DOC-11 §5: no defaults); every experiment re-runs at 0x-3x costs and reports its break-even multiplier.

### Files added

- `apps/core/src/aurum_core/strategy_lab/` — 58 modules: registry (119-entry catalogue, TSG crawler), data (loaders, manifests, quality audit, DST sessions, splits/holdout ledger, LSE diagnosis), indicators, 34 strategy generators, engine (bar simulator, pairs), regime features, validation (metrics, bootstrap, Holm/BH, deflated Sharpe, verdict rules), ML (purged CV, models, meta-labelling, adaptive selector), portfolio and prop-firm analysis, orchestration (specs, store, scheduler, ledgers, MLflow mirror, plans, priorities, research loop, config), reporting, CLI.
- `apps/core/scripts/strategy_lab_export.py` — governed export of verified candles to a lab dataset.
- `apps/core/tests/test_strategy_lab_*.py` — 143 tests across 7 files.
- `docs/84-strategy-research-laboratory.md`, `docs/adr/adr-0067-strategy-research-laboratory.md`, `docs/examples/strategy_lab_config.example.json`.

### Files modified

- `apps/core/pyproject.toml` — optional extras `lab`, `lab-ml`, `lab-tracking`; two import contracts; mypy overrides for optional third-party packages. `apps/core/uv.lock` — additive only (no existing pin moved).
- `Makefile`, `.github/workflows/ci.yml` — install the lab extras so the lab's tests always run.
- `.gitignore` — local lab state and crawl caches.
- `docs/README.md`, `docs/adr/README.md` — index entries.
- Separate commit: `tests/test_research_runner_readiness.py`, `tests/test_research_runner_runner.py` — import order only (pre-existing ruff 0.17 I001 failures).

### Migrations

None. The lab owns no Postgres schema.

### Tests added

143: 20 hand-computed engine cases (fills, gaps, strict limits, same-bar and fill-bar ambiguity bounds, session close across DST, trailing stops from completed bars only, OCO, costs, weekend expiry, partial and signal exits); 58 look-ahead checks over every indicator, the regime engine and all 34 generators, plus a mutation check proving a one-bar peek is caught; data/provenance/holdout governance; statistics and pre-registered verdict rules; registry/crawler/LSE redaction; store, ledger tamper detection, crash recovery, dedup, budgets, cancellation, parallel = serial, MLflow; ML, pairs, portfolio, prop-firm, reporting; an engineering power test of the whole research loop.

### Documentation updated

`docs/84` (architecture, governance, findings, parameter register, operator guide, acceptance status, limitations, continuation checkpoint); ADR-0067; module README; indexes.

### Verification results

- Run against a real PostgreSQL+TimescaleDB and Redis stack (`docker compose ... up db redis`, `make migrate`).
- `make lint` (black + ruff, whole repository): clean. `mypy --strict`: no issues in 1,528 source files. `lint-imports`: **51 contracts kept, 0 broken** (49 existing + 2 new).
- Strategy Lab: **143 tests pass** (`pytest tests/test_strategy_lab_*.py`), including parallel-vs-serial bit-identity and the engineering null/power test of the full research loop.
- Baseline before any change (commit `a4cb5b1`): 16,907 passed, 2 skipped (opt-in live-LSE smoke tests), **1 failed** — the pre-existing `fv-v1`/`fv-v4` test (docs/84 §9 F4).
- Full suite, run 1 (working tree just before the final commit; 59m58s): **17,050 passed, 2 skipped, 1 failed** — the same pre-existing F4 test, nothing else.
- Full suite, run 2 (committed `e1ff3f4`, clean tree; 1h22m57s): **17,050 passed, 2 skipped, 1 failed** — identical counts, same single failure (F4). The 143 added tests account for the difference from the baseline. Only run 2 is on exactly the committed code; run 1 preceded the last lint/doc touch-ups.

### Remaining limitations / honest assessment

- **Every data-dependent acceptance criterion is BLOCKED, not complete.** The build session's network allowed only GitHub, PyPI and the LSE API host. LSE's `/vault`, `/iso` and `/v1` paths — the ones Aurum's adapters and `lse-data` 0.14.0 call — now return **HTTP 410 Gone** (successor documentation at `londonstrategicedge.com/docs/api`, unreachable from here), and the credential the session proxy injects was rejected (401) on every live path. No substitute data was used.
- **The Trading Strategy Guides audit did not happen**: zero pages read. Its 42 candidates are registered as inaccessible and unclassified; only clearly labelled reconstructions are implemented.
- The real XAU/USD history (commit `67d497b`) is on the owner's MacBook; `strategy_lab_export.py` is the path in, and the export carries no volume, so volume-based families are blocked on it.
- Cost assumptions in the example config are placeholders until replaced with measured numbers.
- L2-L5 research (order flow, depth, options/gamma, realistic scalping) is blocked by data level; event studies (NFP) need a calendar dataset.
- **Found, not fixed (outside scope):** `research.execution.ExecutionSimulator` never checks stop/target on the fill candle — optimistic in a module documented as conservative (docs/84 §9 F3); `tests/test_intelligence_feature_view.py::test_feature_view_feature_vector_reassembles_all_entries` is a pre-existing failure (queries `fv-v1`, engine writes `fv-v4` since `c6bb8f0`; entry count also differs) — the expected feature list is the owner's decision (F4).
- **BARAR-ZENIN B-14**: its `barar_zenin/data/` package was never committed (its `.gitignore` swallowed it); fixed the ignore rule there, the files must be added from the owner's machine.
- Five defects in the lab itself were caught by its own tests before commit (docs/84 §9 F7-F11), including a look-ahead test that could not see a one-bar peek. None raised an exception.

## Milestone 23 (LSE Adapter) completion report

**Scope**: same milestone as the base Milestone 23 report below, extended after the user supplied a live London Strategic Edge (LSE) API key directly in conversation. Explicit stop condition, verbatim: do not commit; produce a completion report for review. Before touching any code, the key's legitimacy was treated as a genuine open question, not assumed safe: a security pause was taken (the key is now in conversation history/logs; a PyPI package matching a vendor name is not proof the vendor is safe), the vendor was independently verified via live web search (found `londonstrategicedge.com`'s own site, API docs, GitHub org, and PyPI listing — independent of this project's own prior, self-referential documentation, which could not itself have verified this), and the installed `lse-data` SDK's source was read end to end before any execution (no `exec`/`eval`/obfuscation, every network call goes to the vendor's own documented hosts). Only after that review, and only with the user's explicit direction at each subsequent step (a "cautious probe" first, then deeper characterization, then the build instruction), did the investigation proceed. The user then gave a fully-specified build instruction: LSE as the Version-1 provider, an adapter inside the existing `marketdata` module, all deterministic-architecture principles preserved, Decimal-at-the-boundary conversion, a narrowly-scoped `XAU/USD`-only 3-decimal normalization recorded as auditable metadata, every other instrument passed through unchanged, pagination/retry/rate-limit/fingerprinting/manifests/provenance/streaming-scaffolding, full reuse of Milestone 23's own certification/import components, comprehensive mocked-HTTP tests plus an opt-in-only live smoke test, documentation/ADR updates, full verification, no commit.

### Architecture decisions

- **A new file (`dataset_vendor_lse.py`) inside the existing `marketdata` module, deliberately separate from `adapters/london_strategic_edge.py`** (the Milestone 2/6 boundary-only stub for the *live* L0/L1/L2 path). That stub, and the live pipeline's own B-08/B-09 blockers, are untouched — this work resolves nothing about that path, only about Milestone 23's own certification pipeline.
- **No third-party dependency added.** The vendor's own `lse-data` SDK parses numeric fields into Python `float` internally — this adapter never imports it, making its own minimal HTTP calls via stdlib `urllib.request` and parsing every numeric wire value directly with `json.loads(..., parse_float=Decimal)`, so a `float` is never constructed for a price at any point, even transiently.
- **Normalization scoped as narrowly as the evidence supports**: `XAU/USD` candle values only, `ROUND_HALF_UP` to 3 decimal places — empirically confirmed via a live raw-tick Parquet export (the underlying tick tape is clean; the noise is introduced by the vendor's own server-side candle-aggregation step) and via boundary-ambiguity analysis (every noisy value across ~1,750 samples rounds unambiguously, within ~1e-12, to one specific 3-decimal value, zero ambiguous cases). Every other instrument passes through unchanged, exactly as instructed.
- **The normalization is recorded as new, generic, auditable metadata** (`vendor_normalization`, additive migration `0025` on `dataset_manifests`/`dataset_certification_reports`, folded into `compute_dataset_fingerprint`) — not an LSE-specific column; any future vendor-specific correction would reuse the same field.
- **Reuse over duplication, applied to Milestone 23's own code**: `dataset_import.py` was refactored to extract a shared `accumulate_bars` function (duplicate/out-of-order/anomaly/precision/zero-volume detection) and two now-public helper functions (`is_weekend_anomaly`, `is_session_boundary_misaligned`), so the new vendor-adapter path reuses the exact same detection the CSV path already had, rather than reimplementing any of it. This refactor was verified behavior-preserving (all pre-existing tests passed unchanged) before any new code was built on top of it.
- **Streaming is scaffolding only**, and reuses the existing Milestone 7 `providers.streaming.StreamingProviderInterface` Protocol rather than inventing a second one — `open_stream` raises unconditionally, documenting the confirmed-reachable WebSocket host for a future implementation.
- **Instrument templates versioned forward, not overwritten**: a new `v2-lse-verified` metadata version adds each instrument's confirmed LSE provider symbol and (gold only) confirmed precision; the original `v1-unverified` rows are untouched, per this platform's insert-only discipline.
- **A real, undocumented data-quality ceiling discovered and left honestly disclosed, not worked around**: because LSE's volume semantics are undocumented, every dataset this adapter produces carries `volume_type="unknown"`, which structurally caps certification at `CERTIFIED_WITH_WARNINGS` — never plain `CERTIFIED`. This is a genuine property of the vendor's API, surfaced by the certification cascade doing exactly what it was built to do, not a bug to suppress.

### Files added

- `apps/core/src/aurum_core/marketdata/dataset_vendor_lse.py` (new).
- `apps/core/migrations/versions/0025_dataset_vendor_normalization.py`.
- `apps/core/tests/test_marketdata_dataset_vendor_lse.py` (23 tests: config validation, single-page fetch, pagination cursor-advancement, 429/5xx retry with backoff, exhausted-retry `LSERateLimitError`, non-retryable-4xx fail-fast, transport-error retry, XAU/USD normalization applied, non-gold pass-through proof, float-exactness proof, malformed/mismatched vendor rows, unregistered-instrument/unsupported-timeframe pre-checks, full `certify_dataset` integration including `assert_dataset_promotable_for_research`, dry-run no-write proof, streaming-scaffolding proof, and one opt-in-only live smoke test skipped by default).
- `docs/adr/adr-0024-london-strategic-edge-vendor-adapter.md`.

### Files modified

- `apps/core/src/aurum_core/marketdata/dataset_import.py` (extracted `accumulate_bars`, made `is_weekend_anomaly`/`is_session_boundary_misaligned` public — behavior-preserving refactor, verified by the pre-existing 20-test suite passing unchanged before new code was added).
- `apps/core/src/aurum_core/marketdata/dataset_certification.py` (new `vendor_normalization` parameter threaded through `compute_dataset_fingerprint`, `certify_dataset`, `DatasetCertificationReport`, `_persist_manifest_idempotent` — additive, defaults to `None`, every pre-existing call site unaffected).
- `apps/core/src/aurum_core/marketdata/models.py` (new nullable `vendor_normalization` column on `DatasetManifest`/`DatasetCertificationRecord`).
- `apps/core/src/aurum_core/marketdata/instrument_templates.py` (new `v2-lse-verified` version for all three Version-1 instruments; `V1_INSTRUMENT_TEMPLATES`/`register_v1_instrument_templates` extended, `v1-unverified` rows untouched).
- `apps/core/tests/test_marketdata_instrument_templates.py` (updated "latest version" expectation to v2; added v2-specific assertions — a genuine, correct behavior change, not a weakened test).
- `apps/core/tests/conftest.py` (new test file added to the DB-dependent allowlist).
- `docs/06-market-data-vendor-decision.md` (new §12 addendum), `docs/28-market-data-provider-comparison.md` (new §14 addendum), `docs/36-historical-market-data-architecture.md` (new §11, §9 updated), `docs/39-real-data-readiness-blockers.md` (§1/§2/§4/§5 revised in place — same, still-uncommitted milestone, not a dated addendum), `docs/adr/README.md`, `apps/core/src/aurum_core/marketdata/README.md`, root `README.md` (this document).

### Migrations

**One new migration, `0025`, additive only**: a nullable `vendor_normalization` column on `dataset_manifests` and `dataset_certification_reports`. No schema, table, or role change. `alembic current == alembic heads == 0025` after `upgrade head`.

### Tests added

23 new tests (1986 → 2011 `apps/core` tests, one pre-existing test's expectation corrected for the new "latest version" behavior). Every test uses mocked HTTP responses — `urllib.request.urlopen` is patched throughout; the real vendor was never deliberately rate-limited or stress-tested. The one live smoke test is gated behind `LSE_LIVE_SMOKE_TEST` + `LSE_API_KEY` and is skipped by default (confirmed: it shows as `SKIPPED` in every run this report's own verification performed, including the full-suite run). No test is skipped to make the suite pass; no assertion is weakened.

### Documentation updated

`docs/adr/adr-0024-...md` (new), `docs/06` §12 (new), `docs/28` §14 (new), `docs/36` §9/§11, `docs/39` (substantially revised), `docs/adr/README.md`, `apps/core/src/aurum_core/marketdata/README.md`, root `README.md` (this document, including the B-01 blocker line and this report).

### Verification results

- `make up`: clean (same running Postgres/Timescale/Redis stack).
- `alembic current` == `alembic heads` == `0025` (was `0024` before this work).
- Full `apps/core` suite: **2011 passed, 1 skipped** (the opt-in live smoke test), zero failures — run after every source change, not only at the end.
- `black`/`ruff`/`mypy --strict` clean on every new and modified file, individually and as part of the whole-repository pass.
- `lint-imports`: **22 contracts kept, 0 broken** — unchanged; the new file lives inside the already-governed `marketdata` module, no new contract needed.
- `git status` reviewed: the diff touches only `marketdata`'s dataset-pipeline files, the new migration, new/modified tests, and documentation — no other module's production code changed.
- **Secret handling verified directly**: `grep` across every new/modified file for API-key/secret/credential patterns found only prose *discussing* credentials (e.g. "no credential exists"), never a literal key value. The real LSE key used throughout this work was passed only as an inline environment variable to individual, ephemeral `Bash` invocations during the investigation phase (scratchpad scripts, outside the repository) and was never written into any file inside this repository, tracked or untracked, at any point.

### Remaining limitations / honest assessment

- **No real, persisted `source_origin="real_market"` dataset exists in this environment as of this report.** The framework and adapter are real and tested; the ephemeral key used for investigation and testing was not saved anywhere, so no operator can currently run `import_from_london_strategic_edge` against a real date range without supplying their own credential.
- **Every LSE-sourced dataset is permanently capped at `CERTIFIED_WITH_WARNINGS`**, never `CERTIFIED`, because this vendor's volume semantics are undocumented — a structural, disclosed consequence of the vendor's own API, not a limitation of this adapter's implementation.
- **The float-noise investigation's own scope is limited**: ~2,000 `XAU/USD` bars over one ~3-month window. A materially different date range, or a long-run production import, has not been checked and should be spot-checked again before being trusted unconditionally (ADR-0024 §Context).
- **Session/timezone/DST facts remain entirely unconfirmed for LSE**, exactly as for every other vendor — UTC is this adapter's own documented assumption, not vendor-published fact. B-08 is not resolved by this work.
- **No bid/ask data exists on this vendor's `/candles` endpoint** — every LSE-sourced bar's bid/ask are `None`. B-03 is not resolved by this work.
- **Streaming remains entirely unimplemented** — scaffolding only, as instructed.
- **Not committed**, per this milestone's own explicit stop condition — everything above is present in the working tree only.

## Milestone 23 completion report

**Scope**: act as Chief Architect and build the first production-grade real historical market-data ingestion and dataset-certification capability, Version-1 markets only (Forex, Metals, Indices — no stocks/options/crypto/live broker execution), initial instruments XAU/USD, EUR/USD, and one index (NAS100 chosen — see Architecture decisions). Explicit constraint: the system must support multi-year history, but must never fabricate data or claim successful real ingestion unless genuine external data files or credentials are available. Explicit operating rule: inspect the repository, blockers, provider evaluations, schemas, and documentation before writing code; never silently select a vendor, invent credentials, download unofficial data, or weaken existing data-quality rules; if no authenticated provider exists, still build the complete provider-neutral framework and prove it against clearly-labelled local sample files; report the real-data connection as blocked rather than pretending it is complete. Explicit stop condition: do not commit; stop after implementation and full verification; provide a brutally honest completion report. Every mandatory source was inspected before any code was written: `docs/03`, `docs/04`, `docs/06`, `docs/28`, the full existing `marketdata` module (`models.py`, `identity.py`, `ingestion.py`, `integrity.py`, `normalisation.py`, `candles.py`, `adapters/base.py`, `adapters/fixture.py`, `providers/*.py`), `packages/contracts/src/aurum_contracts/events.py`, migration `0005`/`0006`, and a direct environment check (`env | grep -i API_KEY`, repository-wide `.env` search) confirming zero vendor credentials exist anywhere in this environment.

### Architecture decisions

- **A new, separate capability inside the existing `marketdata` module, not a new module and not a resurrection of the live/vendor-adapter path** (ADR-0023). `HistoricalMarketDataAdapter`/`ingest_historical_bars`/L0-L1-L2 remain completely untouched — this milestone reads a whole local file in one pass and certifies it; it never contacts a vendor and writes no L0/L1/L2 row.
- **A new provider-neutral contract (`ImportedBar`), not a reuse of `HistoricalBar`**: the live pipeline's bar shape is built around a streaming vendor-adapter contract and lacks several fields this milestone needs (bid/ask, declared volume type, declared timezone label, source revision, per-bar quality status). Building a second, purpose-built contract kept both paths individually simple and honest.
- **`registry.dataset_snapshot_manifests` (docs/04 §6) was considered and rejected** as a host for the new manifest table — that table is `research`'s own reproducibility-snapshot concept for an already-built candle dataset, a different concern from "was this externally-sourced file internally consistent". Reusing it would have conflated two independently-versioned things behind one `content_hash` column.
- **Only `timestamp_timezone == "UTC"` is accepted.** Resolving an arbitrary IANA zone's DST behaviour correctly requires session/timezone knowledge B-08 already flags as unresolved; a file declaring any other zone is rejected outright (`AMBIGUOUS_TIMESTAMP`), never guessed at.
- **A second, independent, explicitly disclosed UTC-midnight daily-boundary convention** (`dataset_contract.DATASET_TIMEFRAME_SECONDS["1d"] == 86400`), scoped only to this new historical-import surface. `marketdata.adapters.base.SUPPORTED_TIMEFRAMES` (the live pipeline's own constant, which excludes `"D"` pending B-01/B-09) was deliberately left untouched — this milestone does not resolve that blocker, and disclosed provisional conventions must never be silently read back onto it.
- **Weekend-anomaly detection is a disclosed, mechanical, provisional rule** (Saturday 00:00-Sunday 21:00 UTC), not a confirmed session calendar — exists only to catch grossly anomalous weekend data, never to authoritatively define trading hours (B-08 remains open).
- **No raw imported bar is persisted** — only the dataset manifest and certification report are durable (deliverable 8's "do not duplicate existing candle storage" instruction, taken to mean: the source file itself remains the operator's own durable copy).
- **`SourceOrigin` (`real_market`/`sample`/`synthetic`) is orthogonal to certification status from the start** — `assert_dataset_promotable_for_research` requires both a favourable status *and* `real_market` origin; a perfectly clean `CERTIFIED` sample/synthetic dataset is still, and will always be, rejected. Existing synthetic fixtures (`FixtureFileAdapter`) were explicitly reclassified under this vocabulary, not deleted.
- **NAS100 chosen as the index instrument** (over US500): matches OANDA's own documented instrument catalog naming (`NAS100_USD`) from `docs/28`'s existing research, giving the seeded template a genuine, if still vendor-unverified, provider-symbol precedent to record.
- **Dataset identity vs. content are deliberately separate concepts**: `dataset_id` is identity-only (declared instrument/timeframe/provider/source-dataset-id/revision); `dataset_fingerprint` is content-inclusive. Re-presenting a *different* fingerprint under an *unchanged* identity raises `DatasetIdentityConflictError` rather than silently updating anything — proven directly against the running database during manual script verification (§ Verification results), not only by unit test.

### Files added

- `apps/core/src/aurum_core/marketdata/dataset_contract.py`, `.instrument_registry.py`, `.dataset_import.py`, `.dataset_certification.py`, `.dataset_resampling.py`, `.instrument_templates.py` (6 new files inside the existing module).
- `apps/core/scripts/import_market_data.py` (new operator CLI).
- `apps/core/migrations/versions/0024_dataset_certification_schema.py`.
- `apps/core/tests/test_marketdata_dataset_contract.py` (9), `test_marketdata_instrument_registry.py` (7), `test_marketdata_dataset_import.py` (20), `test_marketdata_dataset_certification.py` (14), `test_marketdata_dataset_resampling.py` (7), `test_marketdata_dataset_schema_grants.py` (4), `test_marketdata_dataset_migration.py` (4), `test_import_market_data_script.py` (4), `test_marketdata_instrument_templates.py` (4) — 73 new tests.
- `apps/core/tests/support/sample_datasets/` (new): `xauusd_5m_sample.csv`, `eurusd_5m_sample.csv`, `nas100_5m_sample.csv` (288 deterministically-generated 5-minute bars each, one full UTC day, `source_origin="sample"`), `README.md`.
- `apps/core/tests/support/fixtures/marketdata/README.md` (new — the synthetic-fixture reclassification disclosure).
- `packages/contracts/schemas/dataset_imported.v1.schema.json`, `.dataset_certification_completed.v1.schema.json`, `.dataset_rejected.v1.schema.json`, `.dataset_superseded.v1.schema.json`.
- `docs/36-historical-market-data-architecture.md`, `docs/37-dataset-certification-specification.md`, `docs/38-market-data-import-operator-guide.md`, `docs/39-real-data-readiness-blockers.md`, `docs/40-first-real-data-validation-plan.md`, `docs/adr/adr-0023-historical-dataset-import-and-certification.md`.

### Files modified

- `packages/contracts/src/aurum_contracts/identifiers.py` (`DatasetId`), `.events.py` (`DatasetImported`/`DatasetCertificationCompleted`/`DatasetRejected`/`DatasetSuperseded`, `_CertificationStatus`, `AurumEvent` union), `.__init__.py` (exports), `tests/test_schema_parity.py` (4 new parity cases).
- `apps/core/src/aurum_core/marketdata/models.py` (4 new SQLAlchemy models: `InstrumentMetadataRecord`, `DatasetManifest`, `DatasetSupersession`, `DatasetCertificationRecord`), `.adapters/fixture.py` (reclassification docstring), `.README.md` (Milestone 23 status section).
- `apps/core/tests/conftest.py` (7 new filenames added to `_DB_DEPENDENT_FILES`).
- `Makefile` (`import-market-data` target).
- `docs/03-system-architecture.md` (§3 `marketdata` row extended — schema ownership unchanged), `docs/README.md` (index rows for `docs/36`-`40`, blockers paragraph), `docs/adr/README.md` (ADR-0023 row), `apps/core/README.md` (Milestone 23 status section, contract-count note), root `README.md` (this document).

**No other module's production code was touched** — confirmed by `git status` review: the diff touches only `packages/contracts`, the new/modified `marketdata` files, the new migration, tests, documentation, and the `Makefile`.

### Migrations

**One new migration, `0024`, additive only**: four new tables in the existing `marketdata` schema under the existing `aurum_marketdata` role — `instrument_metadata_versions`, `dataset_manifests`, `dataset_supersessions`, `dataset_certification_reports`. No schema drop, no column alteration, no new role. `alembic current` == `alembic heads` == `0024` after `upgrade head`, confirmed against the running database.

### Tests added

73 new `apps/core` tests (1913 -> 1986) and 12 new `packages/contracts` tests (208 -> 220, the four new events' schema-parity parametrizations). Covers every category the brief enumerated: valid import, malformed rows, ambiguous timestamps, non-UTC timezone/DST-transition rejection, duplicate and conflicting-duplicate bars, missing bars, out-of-order bars, invalid OHLC, NaN/Infinity, zero/negative prices, weekend anomalies, incorrect provider-symbol mapping, unknown volume semantics, deterministic fingerprinting, fingerprint-change-after-mutation (identity conflict), all five certification-status boundaries, dry-run behaviour (no DB write), rejected-dataset non-zero exit status, synthetic/sample promotion-guard rejection, deterministic resampling, incomplete-window skipping, cross-fingerprint provenance, and DB role/grant isolation (cannot `UPDATE`/`DELETE` any of the four new tables). Import-boundary protection is proven by the existing, unmodified `lint-imports` run (every new file lives inside the already-governed `marketdata` module; no new contract was needed) rather than a dedicated new test — disclosed here as a deliberate simplification, not an oversight. Full field-by-field test traceability: `docs/37` §7. No test is skipped; no assertion is weakened to pass.

### Documentation updated

`docs/36` (architecture), `docs/37` (certification specification), `docs/38` (operator guide), `docs/39` (blocker disclosure), `docs/40` (next-milestone validation plan) — all new; `docs/adr/adr-0023-...md` (new); `docs/03` (§3 module table), `docs/README.md`, `docs/adr/README.md`, `apps/core/README.md`, `apps/core/src/aurum_core/marketdata/README.md`, root `README.md` (this document).

### Verification results

- `make up`: clean (Postgres+Timescale/Redis containers healthy, 44+ hours uptime, reused not recreated).
- `alembic current` == `alembic heads` == `0024` (was `0023` before this milestone).
- `make check`, run twice from the repository root: **identical results both runs — 1986 `apps/core` tests + 220 `packages/contracts` tests passed, exit code 0 both times.** `black`/`ruff` clean across the whole repository (443 `apps/core` files); `mypy --strict` clean (442 source files — its own module-resolution count differs by one from black's raw file count, a pre-existing discrepancy unrelated to this milestone); `lint-imports`: **22 contracts kept, 0 broken** (unchanged from Milestone 21 — no new contract was needed).
- `git status` reviewed before and after — the diff touches only `packages/contracts`, `marketdata`'s new/modified files, the new migration, new/modified tests, documentation, and the `Makefile`; no other module's production code changed.
- **End-to-end manual verification against the real running database, beyond the automated test suite**: `scripts/import_market_data.py` run directly (not just under pytest) against all three sample CSVs, in both dry-run and real modes, via both direct invocation and `make import-market-data`. This surfaced and fixed one genuine ordering bug (instrument-template registration was happening *after* the CSV parse that needed it, causing every row to reject with an unmapped-provider-symbol error even on a real, non-dry-run invocation) before it could reach the automated test suite. After the fix: a clean 288/288-bar import certifies `CERTIFIED` with 100.00% completeness; re-running the identical command is idempotent (same `dataset_id`/`dataset_fingerprint`, no duplicate row); re-presenting different content under an unchanged identity correctly raises `DatasetIdentityConflictError` with exit code 1; `--dry-run` performs no database write, confirmed by direct query.
- Secret scan (`grep` for API-key/secret/password/private-key/AWS-key patterns) across every new/modified file: clean.

### Remaining limitations / honest assessment

- **Zero genuine market data has been processed.** No vendor credential exists in this environment (re-verified this milestone: `env | grep -i API_KEY` and a repository-wide `.env` search both empty). Every certified dataset as of this milestone is `source_origin="sample"`, deterministically generated, and structurally forbidden from ever being treated as research evidence (`assert_dataset_promotable_for_research`). This is the single most important honest disclosure of this report: **the framework is complete and proven; the data behind it is not real.**
- **Every Version-1 instrument template's vendor-dependent fact is unconfirmed** — price precision, tick size, trading timezone, session calendar, weekend rule, DST behaviour, volume semantics, bid/ask availability are all `None`, flagged `requires_provider_verification=True`. The OANDA `provider_symbol_map` entries follow that vendor's publicly documented naming convention but have not been checked against a live connection.
- **Only CSV is supported.** Parquet was explicitly out of scope — no Parquet library exists in this project's dependency policy (`apps/core/pyproject.toml`), and adding one was outside this milestone's authority.
- **Only UTC timestamps are accepted.** A genuinely useful real-world dataset declaring, say, `America/New_York` would be rejected outright today, not converted — a deliberate, disclosed scope limitation, not a defect (§ Architecture decisions).
- **No raw imported bar is persisted** — only the manifest and certification report. A genuine correction/reproducibility audit of a specific historical dataset would need to re-read the original source file; this platform does not warehouse it.
- **Resampling is in-memory only** — `dataset_resampling.py` has no persistence path of its own; a caller must hold the certified `ImportResult` and resample it directly. No CLI surface for resampling exists yet.
- **`docs/40`'s entire validation plan is unexecuted by design** — it is a plan for the next milestone, conditioned on a real vendor connection actually existing, and this report makes no claim about feature computation, regime classification, or backtest results against real data, because none has happened.
- **Not committed**, per this milestone's own explicit stop condition — everything above is present in the working tree only.


**Scope**: the task explicitly named this milestone — build the Deterministic Feature Mining Engine
(**not a strategy engine**): a module that computes reproducible quantitative features from market data that
the Research Discovery Framework can evaluate, and that must never generate a trade signal, rank a strategy,
execute anything, or optimise a parameter. Explicit stop conditions: read every named doc and ADR before
writing code; verify everything twice (`make check`, black, ruff, `mypy --strict`, import-linter,
reproducibility tests, deterministic outputs, no architectural violations, no forbidden imports, documentation
complete); do not commit. Every mandatory source was read before any code was written: `docs/02`, `docs/03`,
`docs/04`, `docs/05`, `docs/18` (the live Feature Engine this module had to be reconciled with, not duplicate),
`docs/34` (the Research Discovery Framework this module's output feeds), and every ADR (0001–0021);
`intelligence.features`/`.feature_registry` were read in full to confirm exactly what this module must never
duplicate or import.

### Architecture decisions

- **Reconciling with `docs/18` §1's "only authoritative source" claim**: that governs the live/strategy-facing
  surface only. `docs/18` §14 itself names the precise extension this milestone builds — a "quarantined
  `research`-namespace" feature-computation surface, "never resolvable by MarketView/live." `feature_mining`
  is that quarantine: no import path exists from it to `intelligence`, `marketdata`, `pipeline`, or any
  strategy, and nothing it computes is ever written to or resolvable through `intelligence.features`'s own
  registry.
- **No schema, no migration** — a pure, in-memory computation and registry layer (no `db.py`/`models.py`),
  the same schema-less precedent `probability`/`execution_analysis`/`discovery`'s metrics-and-report layers
  already established, taken further here since even the registry itself is in-memory.
- **Plain `Decimal`, never `aurum_contracts.DecimalValue`/`FEATURE_DECIMAL_CONTEXT`** — mirrors
  `edge`/`probability`/`execution_analysis`/`discovery`'s own precedent exactly: that pinned mantissa+scale
  shape exists specifically for `intelligence`'s own persisted L3 rows (ADR-0010), a concern that does not
  apply to a module that persists nothing.
- **Every feature formula independently reimplemented, never imported** — even where a name overlaps with
  `intelligence.features`'s own catalogue (True Range, ATR), mirroring `paper.metrics`/`shadow.metrics`/
  `edge.metrics`/`discovery.metrics`'s own established precedent.
- **`feature_mining` imports only `common`** — the strictest leaf contract in the platform; unlike every other
  analytical module, it needs no `allow_indirect_imports` exception at all, since `common` is stdlib-only and
  reaches nothing transitively.
- **Session boundaries and volume/spread are explicitly caller-supplied, never derived or fabricated** (P-11):
  no import path to `intelligence.sessions` exists, and `docs/03` §5.2's own `CandleClosed` event carries no
  `volume` field — every affected feature reports `UNAVAILABLE` honestly rather than guessing.
- **Three genuinely distinct volatility estimators, never conflated**: Rolling Volatility (sample stdev of
  simple returns), Historical Volatility (sample stdev of log returns, annualised), Realized Volatility
  (root-mean-square of log returns, unannualised) — three different formula shapes, each disclosed precisely.
- **Trend, Cross Instrument, and Regime Dependent are registered, reserved, zero-feature categories** —
  mirrors `docs/18` §14's own "reserved, no v1 entries" precedent for Intermarket/Risk Context/Execution
  Context exactly. Entropy and Information Theory each gained one baseline feature beyond the task brief's
  own literal "Initial Feature Library" enumeration, since leaving either an empty shell would not fulfil the
  brief's separate "Feature Categories" requirement to support them.

### Files added

- `apps/core/src/aurum_core/feature_mining/` (new module, 17 files): `__init__.py`, `README.md`,
  `categories.py`, `feature.py`, `metadata.py`, `registry.py`, `validation.py`, `quality.py`, `cache.py`,
  `statistics.py`, `volatility.py`, `momentum.py`, `volume.py`, `liquidity.py`, `structure.py`, `temporal.py`,
  `entropy.py`, `information.py`, `engine.py`, `exceptions.py`.
- `apps/core/tests/test_feature_mining_feature.py` (11 tests), `test_feature_mining_categories.py` (3),
  `test_feature_mining_metadata.py` (6), `test_feature_mining_registry.py` (13),
  `test_feature_mining_validation.py` (12), `test_feature_mining_quality.py` (9),
  `test_feature_mining_cache.py` (6), `test_feature_mining_statistics.py` (21),
  `test_feature_mining_volatility.py` (7), `test_feature_mining_momentum.py` (5),
  `test_feature_mining_volume.py` (6), `test_feature_mining_liquidity.py` (5),
  `test_feature_mining_structure.py` (2), `test_feature_mining_temporal.py` (10),
  `test_feature_mining_entropy.py` (3), `test_feature_mining_information.py` (3),
  `test_feature_mining_engine.py` (9), `test_feature_mining_import_boundary.py` (14).
- `docs/35-feature-mining-engine.md`, `docs/adr/adr-0022-feature-mining-engine.md`.

### Files modified

- `apps/core/pyproject.toml` — one new import-linter contract (`feature_mining may not directly import
  anything beyond common`).
- `docs/03-system-architecture.md` — §2 Mermaid diagram gains a `FEATURE_MINING` node with **no** arrow into
  or out of any other node; §3 module table; §4 import matrix.
- `docs/README.md`, `docs/adr/README.md`, `apps/core/README.md`, root `README.md` (this document).

**No other module's production code was touched** — confirmed by `git status`: the diff touches only the new
`feature_mining` module, its tests, the import-linter config, and documentation. `intelligence.features`,
`discovery`, and every other existing module remain byte-for-byte unchanged.

### Migrations

**None.** `feature_mining` owns no schema, role, or table — `alembic heads` remains `0023` (Milestone 20's
own migration), confirmed unchanged by this milestone.

### Tests added

145 new tests this milestone (1768 → 1913 `apps/core` tests): every one of the thirty registered v1 features
proven correct against a hand-computed expected value (True Range/ATR/the three distinct volatility
estimators/Parkinson, Rate of Change/Log Returns/Momentum, all seven Statistical features, Relative
Volume/Volume Ratio/Volume Percentile, Spread/VWAP Distance, Range Percentile, all six Temporal features,
Return Distribution Entropy proven exactly zero for a constant series and exactly one bit for a perfectly
balanced two-outcome distribution, Return Autocorrelation proven exactly for a strict alternating series);
every registry discipline (duplicate prevention, version-format validation, version-pinned lookup, category
filtering, the real singleton's full thirty-feature catalogue); every preflight validation path (warmup,
missing data, look-ahead, timestamp misalignment, and a defense-in-depth non-finite-value proof via a
deliberate frozen-dataclass bypass); quality scoring across every `quality_state` transition; cache
staleness-never behaviour; engine-level reproducibility (identical context twice → identical value and
fingerprint, and a fingerprint that changes when the data does); and an adversarial import-boundary proof
(twelve forbidden modules each individually caught, including `edge` — a module none of this milestone's
sibling analytical layers would forbid, but `feature_mining` does, since it reuses nothing from any of them).
A genuine bug was found and fixed *during this verification pass, not after it*: the initial
`pyproject.toml` contract and its accompanying test both omitted `aurum_core.edge` from the forbidden list —
caught by the adversarial import-boundary test itself failing, not by inspection, and fixed in both places
before this report was written. No test is skipped; no assertion is weakened to pass.

### Documentation updated

`docs/35` (new — full architecture, every category/metadata field, the `docs/18` §1/§14 reconciliation,
validation pipeline, quality scoring, versioning, determinism guarantees), `docs/03` (§2 diagram, §3 module
table, §4 import matrix), `docs/README.md`, `docs/adr/README.md`, `docs/adr/adr-0022-...md` (new),
`apps/core/README.md`, `apps/core/src/aurum_core/feature_mining/README.md` (new), root `README.md` (this
document). **`docs/05` was deliberately left untouched** — same disclosed precedent Milestones
13/14/16/17/18/19/20 already set: it names no bonus-capability deliverable, so it is not retrofitted after
the fact.

### Verification results

- `make up`: clean (Postgres+Timescale/Redis containers healthy).
- `alembic current` == `alembic heads` == `0023` (unchanged from Milestone 20).
- `make check`, run twice: **identical results both runs — 1913 `apps/core` tests + 208 `packages/contracts`
  tests passed.** `black`/`ruff`/`mypy --strict` clean across the whole repository (426 source files);
  `lint-imports`: **22 contracts kept, 0 broken.**
- `git status` reviewed before and after — the diff touches only the new `feature_mining` module, its tests,
  the import-linter config, and documentation; no other module's production code changed.
- Reproducibility spot-checked directly: identical `(feature_id, version, context)` always produces an
  identical `value` and `reproducibility_fingerprint`, proven by dedicated tests at both the per-feature
  (`verify_reproducibility`) and engine (`compute_feature`) levels.
- Secret scan (`grep` for API-key/secret/password/private-key/AWS-key patterns) across every new/modified
  file: clean.

### Remaining limitations / honest assessment

- **No feature computation happens anywhere near live/strategy code.** This module has no import path to
  `marketdata`/`intelligence`/`pipeline`/`strategies` at all; connecting its output to anything live would
  require a separate, deliberate act outside this module's own scope (and outside this milestone's).
- **Market Structure is deliberately minimal** — only Range Percentile is implemented; no swing-point
  detection exists here (`intelligence.structure`'s own, materially more involved concern), disclosed
  explicitly in `structure.py`'s own module docstring.
- **Feature parameters are plain, disclosed keyword defaults, not an FP-xx registry entries** — unlike
  `intelligence`'s own Feature Engine (`docs/18` FE-P4/AC-18-2, which requires zero literals via the FP-xx
  parameter registry), this module has no import path to `registry` at all; every default is named and
  overridable directly, never hidden, but also never centrally versioned the way `docs/18`'s own parameters
  are.
- **Entropy/Information Theory's single feature each are intentionally minimal** — genuinely working,
  correctly tested baselines, not a comprehensive treatment of either field.

## Milestone 20 completion report

**Scope**: the task explicitly named this milestone — build the Research Discovery Framework / Alpha
Laboratory (**not an AI, not a strategy, not an optimisation engine**): the laboratory where every new
hypothesis, feature, or trading idea is scientifically evaluated before it can ever become part of a live
strategy, using deterministic, reproducible, walk-forward-compatible, versioned, evidence-graded,
audit-friendly methods only. Explicit stop conditions: read every named doc and ADR before writing code; do
not commit; produce a completion report; verify everything twice; no AI/ML/strategy changes/broker-execution
changes/automatic optimisation; stay completely deterministic. Every mandatory source was read before any code
was written: `docs/02`, `docs/03`, `docs/04`, `docs/05`, `docs/15`, `docs/17`, `docs/18`, `docs/23`, `docs/27`,
`docs/30`, `docs/31`, and every ADR (0001–0020); `research.hypotheses`, `research.walkforward`, `research.
robustness`, `common.rng`, `challenger.lifecycle`, `challenger.champions`, `challenger.eligibility`, `research.
metrics`, `edge.metrics`, `edge.evidence`, and `research.validation`/`research.promotion`'s complete
implementations were also read in full, since they define exactly what this milestone could reuse directly
versus what genuinely needed independent, disclosed reimplementation.

### Architecture decisions

- **A genuine new schema, unlike Milestones 18/19's schema-less precedent.** `discovery` must persist
  genuinely new entities — hypothesis-level `ResearchUnit` records with their own promotion lifecycle — that
  exist independently of any trade ever being executed. Architecturally closer to `challenger`'s own two-tier
  persistence (structured immutable records + a generic append-only event log) than to `probability`/
  `execution_analysis`'s schema-less precedent. New migration `0023` — the first new schema since Milestone
  17's `edge`.
- **Reuse, don't duplicate**: `register_research_unit` calls `research.hypotheses.register_hypothesis`
  directly, using `unit_id` itself as the `hypothesis_id` — one identity, never two ids that could drift
  apart. `title`/`description` become the reused hypothesis's `statement`/`mechanism_reasoning`, structurally
  enforcing DOC-15 §4.2's "a stated causal mechanism" for every research unit this framework ever creates, for
  free. The Validation Framework's Walk-forward and Bootstrap Analysis methods reuse `research.walkforward.
  generate_walk_forward_windows`/`research.robustness.bootstrap_confidence_interval` directly, and Permutation
  Testing is seeded via the existing `common.rng.SeededRng`, never a new randomness primitive.
- **Vocabulary, not detector** (the same discipline `edge.orb`'s SMC/ORB fields already established): Feature
  Experiments accept caller-supplied `(feature_values, outcome_r)` sample pairs. Entropy, Hawkes volatility,
  market profile, swing geometry, permutation entropy, Fibonacci, harmonic patterns, ordinal patterns, volume
  spread analysis, and pattern clustering are named only as illustrative examples throughout the task brief —
  this module computes none of them, and never assumes any of them work.
- **Independently reimplemented, never imported** (mirrors `paper.metrics`/`shadow.metrics`/`edge.metrics`'s
  own precedent): `discovery.metrics` reimplements expectancy/win-rate/profit-factor/Sharpe/Sortino/max-
  drawdown/Ulcer-Index/Martin-Ratio over this module's own generic `outcome_r` sample shape, rather than either
  importing `research.metrics` (a different, `TradeResult`-shaped input) or wrapping data into synthetic
  `EdgeObservation`s just to reach `edge.metrics`.
- **"Deterministic" means reproducible-given-a-seed, not random-free** (docs/02 P-01) — the same reading
  `research.robustness`'s own Monte Carlo/bootstrap tooling already established. Permutation Testing (a
  genuinely new statistical primitive this platform did not previously have) and Bootstrap Analysis are both
  seeded via `SeededRng`; every result records its own seed, proven reproducible directly by test.
- **"Shadow" is a status label, never a session**: this package has no import path to `aurum_core.shadow` at
  all — reaching the `"shadow"` promotion status records only a human/process judgement, mirrors `challenger.
  eligibility`'s own "structural readiness check, never starts a session" precedent exactly.
- **Reaching "approved" is human-gated, never autonomous** (NG-06): `approve_research_unit` is the only
  function that may record an `"approved"` transition, structurally refusing without both a stored
  `ADVANCE_RECOMMENDED` promotion recommendation and a non-empty human `approved_by` identity — mirrors
  `challenger.promotion.promote_challenger`'s exact precedent.
- **Instrument Scope (Version 1) is a closed, three-value set** (Forex/Metals/Indices only) — an explicit
  architectural constraint, not an oversight; no Stocks/Equities/ETFs/Options/Crypto-specific logic exists
  anywhere in this module, and every function treats an instrument class as an opaque validated label so a
  fourth class can be added later without a refactor.

### Files added

- `apps/core/src/aurum_core/discovery/` (new module, 11 files): `__init__.py`, `README.md`, `db.py`,
  `models.py`, `vocabulary.py`, `research_unit.py`, `lifecycle.py`, `feature_experiments.py`,
  `feature_importance.py`, `validation.py`, `metrics.py`, `evidence.py`, `reports.py`.
- `apps/core/migrations/versions/0023_discovery_schema.py`.
- `apps/core/tests/test_discovery_vocabulary.py` (6 tests), `test_discovery_feature_experiments.py` (11),
  `test_discovery_feature_importance.py` (18), `test_discovery_validation.py` (23), `test_discovery_metrics.py`
  (18), `test_discovery_evidence.py` (15), `test_discovery_research_unit.py` (14), `test_discovery_lifecycle.py`
  (17), `test_discovery_reports.py` (4), `test_discovery_schema_grants.py` (8), `test_discovery_migration.py`
  (2), `test_discovery_import_boundary.py` (14).
- `docs/34-research-discovery-framework.md`, `docs/adr/adr-0021-research-discovery-framework.md`.

### Files modified

- `apps/core/src/aurum_core/common/config.py` — one new field, `discovery_database_url`
  (`AURUM_DISCOVERY_DATABASE_URL`), following the identical per-module least-privilege pattern every prior
  schema-owning module already established.
- `apps/core/tests/conftest.py` — five new entries in `_DB_DEPENDENT_FILES` (the DB-dependent discovery test
  files).
- `apps/core/pyproject.toml` — one new import-linter contract (`discovery may not directly import anything
  beyond common/research/edge`).
- `docs/03-system-architecture.md` — §2 Mermaid diagram gains a `DISCOVERY` node with two read-only arrows
  (into `RES` and `EDGE`); §3 module table; §4 import matrix.
- `docs/README.md`, `docs/adr/README.md`, `apps/core/README.md`, root `README.md` (this document).

**No other module's production code was touched** — confirmed by `git status`: the diff touches only the new
`discovery` module, its migration and tests, the two small config/conftest additions, the import-linter
config, and documentation. `research.hypotheses`, `research.walkforward`, `research.robustness`, `edge.
evidence`, and every existing module remain byte-for-byte unchanged (reused by direct, unmodified call only).

### Migrations

**One new migration.** `0023_discovery_schema.py` creates schema `discovery`, its own least-privilege
Postgres role (`aurum_discovery`, SELECT/INSERT only, no UPDATE/DELETE), and two tables (`research_units`,
`discovery_events`) — additive only, touches no other module's schema. `alembic current == alembic heads ==
0023`, applied and verified against a real Postgres before any test ran.

### Tests added

150 new tests this milestone (1618 → 1768 `apps/core` tests): the ten hypothesis categories and closed
three-class instrument scope; feature-experiment construction and validation (arity, duplicate ids, missing
sample keys, out-of-scope instrument classes); every feature-importance statistic (Information Coefficient via
perfect-correlation and zero-variance edge cases, Mutual Information proven exactly zero for an independent
joint distribution and exactly one bit for a fully-determined mapping via `Decimal.ln()`, Bin Analysis,
Conditional Expectancy, Feature/Time Stability, Regime/Cross-Instrument Dependence); every one of the nine
Validation Framework methods including a reproducibility proof for both Permutation Testing and Bootstrap
Analysis (identical seed and samples → bit-identical result); every metrics formula including the
Martin-Ratio/Ulcer-Index pairing; the full Evidence Report assembly including out-of-sample degradation,
regime dependence, and parameter sensitivity from caller-supplied perturbation re-runs, and its evidence
grading via direct reuse of `edge.evidence.evaluate_evidence_status`; the full eight-stage lifecycle including
every illegal-transition rejection, the human-gated `approve_research_unit` refusal paths (empty identity, no
recommendation, wrong current status, a `HOLD_RECOMMENDED` recommendation), and archival; research-unit
registration idempotency and its direct reuse of `research.hypotheses.register_hypothesis` (proven by reading
the hypothesis back); the reproducibility fingerprint's stability under identical scope and its sensitivity to
a changed field; DB-level append-only/schema-isolation grants; migration-level primary-key/autoincrement
guarantees; and an adversarial import-boundary proof (direct-vs-transitive `allow_indirect_imports`
distinction, plus proving every other analytical/execution-tier module is caught as forbidden). No test is
skipped; no assertion is weakened to pass.

### Documentation updated

`docs/34` (new — every field, vocabulary, statistic, method, and the full promotion lifecycle), `docs/03` (§2
diagram, §3 module table, §4 import matrix), `docs/README.md`, `docs/adr/README.md`,
`docs/adr/adr-0021-...md` (new), `apps/core/README.md`, `apps/core/src/aurum_core/discovery/README.md` (new),
root `README.md` (this document). **`docs/05` was deliberately left untouched** — same disclosed precedent
Milestones 13/14/16/17/18/19 already set: it names no bonus-capability deliverable, so it is not retrofitted
after the fact.

### Verification results

- `make up`: clean (Postgres+Timescale/Redis containers healthy).
- Migration applied cleanly: `alembic current` == `alembic heads` == `0023`.
- `make check`, run twice: **identical results both runs — 1768 `apps/core` tests + 208 `packages/contracts`
  tests passed.** `black`/`ruff`/`mypy --strict` clean across the whole repository (389 source files);
  `lint-imports`: **21 contracts kept, 0 broken.**
- `git status` reviewed before and after — the diff touches only the new `discovery` module, its migration and
  tests, `common/config.py`, `tests/conftest.py`, the import-linter config, and documentation; no other
  module's production code changed.
- Reproducibility spot-checked directly: identical `SeededRng` seed + identical samples reproduces a
  bit-identical `PermutationTestResult`/`ConfidenceInterval` (both proven by dedicated tests); identical
  research-unit scope fields always fingerprint identically.
- Secret scan (`grep` for API-key/secret/password/private-key/AWS-key patterns) across every new/modified
  file: clean.

### Remaining limitations / honest assessment

- **No feature computation happens anywhere in this module.** Every `FeatureSample.feature_values` entry is
  caller-supplied; this module cannot detect or flag a caller who supplies an incorrectly-computed feature
  value — it trusts its input exactly as every other deterministic module in this platform trusts its own
  caller-supplied facts.
- **Timeframe and required-market-regime fields are free text, not closed vocabularies** — no numeric
  timeframe taxonomy or regime-label taxonomy is fixed elsewhere in this platform for this module to reuse or
  validate against; this is an honestly disclosed limitation, not an oversight (`docs/34` §3).
- **Parameter sensitivity requires a caller-supplied set of perturbation re-runs** — this module never runs a
  backtest itself (mirrors `challenger`'s own "strategy specifics are always caller-supplied" discipline), so
  the Evidence Report's Parameter Sensitivity field is `None` whenever a caller does not separately perform and
  supply those re-runs.
- **Holdout is a fully manual discipline** — `check_holdout` requires an explicitly, separately supplied
  `holdout_samples` argument; this module has no `research.holdout_unlock`-style DB-backed unlock governance of
  its own, since that mechanism is tied to `research`'s own `family_id`/`dataset_manifest_id` experiment-
  tracking shape, which does not naturally map to discovery's generic sample shape.
- **Version 1's instrument scope is closed by design, not yet extended** — Stocks/Equities/ETFs/Options/Crypto
  support is deliberately absent; the vocabulary is structured for future extension without a refactor, but no
  such extension is implemented this milestone.

## Milestone 19 completion report

**Scope**: the task explicitly named this milestone — build an institutional-grade execution attribution
engine (**not an AI**) that explains exactly where realised performance came from and where it was lost:
spread, slippage, commission, financing, and execution timing, per completed trade and in aggregate. Explicit
stop conditions: read every named doc and ADR before writing code; do not commit; produce a completion
report; verify everything twice; no AI/ML/strategy changes/broker-execution changes/automatic optimisation;
stay completely deterministic. Every mandatory source was read before any code was written: `docs/02`,
`docs/03`, `docs/04`, `docs/05`, `docs/15`, `docs/17`, `docs/18`, `docs/23`, `docs/27`, `docs/28`, `docs/30`,
`docs/31`, and every ADR (0001–0019); `docs/11` (the deterministic backtest execution/cost model this module
attributes costs against) and `research.execution`/`paper.ledger`/`research.experiments`'s complete
implementations were also read in full, since they define exactly what data this milestone could and could
not autonomously access.

### Architecture decisions

- **Schema-less design**, identical precedent to `probability` (Milestone 18): `execution_analysis` owns no
  Postgres schema, role, table, or migration — every function is a pure reduction over an already-supplied
  `TradeExecutionRecord` list. `alembic heads` is unchanged from Milestone 17's `0022`.
- **Two genuine platform facts, discovered by reading source before any design work, drove the entire input
  model**: (1) no `CostModel`/`CostAssumptions` value (spread, slippage, commission) is persisted anywhere
  queryable in this platform — `research.experiments.ExperimentRecord.execution_model_version` records only
  a version *string*, never the concrete numbers a run actually used, and `paper.session.PaperSession.
  cost_assumptions_ref` is a content-addressed reference, not the raw figures; (2) no confirmed overnight-
  financing/swap rate exists for any broker this platform has evaluated — `paper.ledger.record_swap_charge`'s
  own docstring states this directly. Because of both facts, `TradeExecutionRecord` is an explicitly
  caller-assembled input, never autonomously read from `research`/`paper` — this module has no import path to
  either, or to `risk`.
- **`execution_analysis` imports only `common`/`edge`**, for exactly one reason: reusing `edge.evidence.
  evaluate_evidence_status` rather than reimplementing the identical SUPPORTED/UNSUPPORTED/INSUFFICIENT_SAMPLE
  grading a third time. It does not consume `EdgeObservation` fields directly, and is deliberately forbidden
  from importing `probability` too — the two analytical modules over `edge` are independent siblings, not a
  chain.
- **Gross vs. net R, precisely**: `net_r` (caller-supplied, ground truth) is already net of every cost the
  source execution engine actually applied, since spread/slippage are baked into the realised fill price
  itself (`docs/11` §5: spread "charged once per round-trip trade, applied as a worse entry fill") — `gross_r`
  therefore adds back only commission and financing, never spread/slippage, which have no separate ledger
  line in this platform's own execution model.
- **The six-step waterfall telescopes to `net_r` exactly, by construction**: `timing_r` is defined as the
  precise residual that makes `Expected Edge - Spread - Slippage - Commission - Financing - Timing ==
  Net Realised Edge` hold in exact `Decimal` arithmetic — proven directly by test, never a fabricated precise
  attribution for effects (gap risk, ordering effects) this platform's OHLC-only data model cannot separate
  further.
- **Missing-cost handling ("never fabricate values")**: a `None` cost component contributes zero to any
  aggregate (a disclosed, deliberate treatment — an unrecorded cost is treated as a known, honestly-absent
  fact, never a guessed magnitude), but the field itself always remains `None` in the output, so a reader can
  always distinguish "zero cost" from "unknown cost."
- **"Execution quality" and "edge retention" are two distinct, never-conflated lenses**: quality
  (`execution_stability`) measures cost *consistency*; edge retention (`average_edge_retained_pct`) measures
  cost *magnitude* survival — a strategy can score well on one and poorly on the other, and the two ranking
  questions the task brief names separately are answered by two different metrics accordingly.

### Files added

- `apps/core/src/aurum_core/execution_analysis/` (new module, 9 files): `__init__.py`, `README.md`,
  `models.py`, `execution_costs.py`, `attribution.py`, `quality.py`, `filters.py`, `reports.py`,
  `validation.py`.
- `apps/core/tests/test_execution_analysis_models.py` (16 tests), `test_execution_analysis_execution_costs.py`
  (23), `test_execution_analysis_attribution.py` (7), `test_execution_analysis_quality.py` (23),
  `test_execution_analysis_filters.py` (14), `test_execution_analysis_reports.py` (19),
  `test_execution_analysis_import_boundary.py` (13).
- `docs/33-execution-attribution-and-edge-decomposition.md`,
  `docs/adr/adr-0020-execution-attribution-and-edge-decomposition.md`.

### Files modified

- `apps/core/pyproject.toml` — one new import-linter contract (`execution_analysis may not directly import
  anything beyond common/edge`).
- `docs/03-system-architecture.md` — §2 Mermaid diagram gains an `EXECUTION_ANALYSIS` node with one read-only
  arrow into `EDGE`; §3 module table; §4 import matrix.
- `docs/README.md`, `docs/adr/README.md`, `apps/core/README.md`, root `README.md` (this document).

**No other module's production code was touched** — confirmed by `git status`: the diff touches only the new
`execution_analysis` module, its tests, the import-linter config, and documentation. `research.execution`,
`paper.ledger`, `paper.broker`, `risk`, and every strategy remain byte-for-byte unchanged.

### Migrations

**None.** `execution_analysis` owns no schema, role, or table — `alembic heads` remains `0022` (Milestone
17's own migration), confirmed unchanged by this milestone.

### Tests added

115 new tests this milestone (1503 → 1618 `apps/core` tests): every cost formula (gross/net R, expected edge,
execution efficiency/edge retained %, zero-cost and high-cost trades, missing commission, missing financing),
the waterfall's telescoping identity (proven directly, including the missing-expected-price-anchor case where
`timing_r` is honestly `None`), every quality statistic (including a partial-fill scenario proving this
module's own graceful, non-crashing handling of a concept `docs/11` §6 confirms this platform never actually
models), all eight conditioning dimensions, every conditional and ranking report (including the two
subtly-distinct "no known cost" vs. "zero net R" scenarios that separately null out different rankings),
model validation, and an adversarial import-boundary proof (direct-vs-transitive `allow_indirect_imports`
distinction, plus proving `probability` itself is caught as a forbidden import). No test is skipped; no
assertion is weakened to pass.

### Documentation updated

`docs/33` (new — every formula, the waterfall, evidence rules, honesty disclosures, a worked example),
`docs/03` (§2 diagram, §3 module table, §4 import matrix), `docs/README.md`, `docs/adr/README.md`,
`docs/adr/adr-0020-...md` (new), `apps/core/README.md`, `apps/core/src/aurum_core/execution_analysis/
README.md` (new), root `README.md` (this document). **`docs/05` was deliberately left untouched** — same
disclosed precedent Milestones 13/14/16/17/18 already set: it names no bonus-capability deliverable, so it is
not retrofitted after the fact.

### Verification results

- `make up`: clean (Postgres+Timescale/Redis containers healthy, migrations applied, unchanged at `0022`).
- `alembic current` == `alembic heads` == `0022` (unchanged from Milestone 18).
- `make check`, run twice: **identical results both runs — 1618 `apps/core` tests + 208 `packages/contracts`
  tests passed.** `black`/`ruff`/`mypy --strict` clean; `lint-imports`: **20 contracts kept, 0 broken.**
- `git status` reviewed before and after — the diff touches only the new `execution_analysis` module, its
  tests, the import-linter config, and documentation; no other module's production code changed.
- Secret scan (`grep` for API-key/secret/password/private-key/AWS-key patterns) across every new/modified
  file: clean.

### Remaining limitations / honest assessment

- **No `CostModel`/financing values are ever autonomously discovered by this module.** Every cost field on
  `TradeExecutionRecord` is optional and individually gradeable; this module cannot detect or flag a caller
  who supplies an *incorrect* cost figure — it trusts its input exactly as every other deterministic module in
  this platform trusts its own caller-supplied facts.
- **Partial fills remain undecomposed** — `docs/11` §6 already discloses that this platform's own execution
  model does not simulate them; `TradeExecutionRecord.requested_size`/`.filled_size` exist for forward
  compatibility only, and no cost computation depends on them.
- **`timing_r` is a residual, not a decomposed cause** — a large `timing_r` says "the four named costs do not
  explain this trade's outcome," never *why*; attributing timing precisely would require order-book/tick data
  this platform's OHLC-only data model does not have.
- **Execution stability/quality are this module's own definitions** — no external institutional-TCA standard
  is claimed; the formulae are stated precisely (`docs/33` §6) specifically so they are checkable and
  falsifiable, not asserted as authoritative.
- **`docs/05` intentionally not touched** — consistent with, not a deviation from, five prior milestones' own
  precedent.
- **Filed as `docs/33`, not the task brief's own requested `docs/32`** — that slot was already taken by
  `docs/32-probability-engine.md` (Milestone 18, approved in an earlier session); disclosed in the document's
  own header note rather than silently renumbering or overwriting an already-approved document.

## Milestone 18 completion report

**Scope**: the task explicitly named this milestone — build the Probability Decision Engine, a deterministic
statistical engine (**not an AI**) estimating the probability a completed setup wins before its stop, purely
from historical `EdgeObservation`s already stored in `edge`. Explicitly required: no fabricated probability
below a statistically sufficient sample; deterministic Bayesian updating with every equation documented; a
confidence engine that widens with weak evidence and narrows with strong evidence; conditional probabilities
across eight named dimensions; deterministic ranking reports; comprehensive adversarial tests; pure
statistical inference only — no AI, no LLM, no neural networks, no machine learning, no optimisation, no
prediction models, no probabilistic randomness anywhere. Every mandatory source was read before any code was
written: `docs/02`, `docs/03`, `docs/04`, `docs/05`, `docs/15`, `docs/17`, `docs/18`, `docs/23`, `docs/27`,
`docs/30`, `docs/31`, and every ADR (0001–0018).

### Architecture decisions

- **Schema-less design.** `probability` owns no Postgres schema, role, table, or migration — every function
  is a pure reduction over an `EdgeObservation` list a caller already has, identical in shape to `edge.
  calibration`/`edge.metrics`/`edge.reports` themselves (none of which have their own table either, they
  read `edge.edge_observations` on demand). `alembic heads` is unchanged from Milestone 17's `0022`; no
  migration `0023` was created.
- **`probability` imports `edge`, read-only.** The first module in this platform to import `edge` — a
  one-directional dependency (`edge` is not modified to call into `probability`, and `probability` opens no
  database connection of its own at all). The import-linter contract needs `allow_indirect_imports = "True"`
  for the identical structural reason `edge`'s own contract already needs it: `edge` itself transitively
  reaches `research`/`paper` and, through those, `pipeline`/`intelligence`/`strategies`/`risk`/`registry`/
  `audit`.
- **Beta-Binomial conjugate Bayesian model**, not a fitted or searched-for relationship — the Beta
  distribution is the textbook conjugate prior for a Bernoulli/Binomial likelihood. `Beta(1, 1)` (uniform,
  Laplace's rule of succession) is the disclosed, standard, non-informative prior. Posterior mean and
  variance are both closed-form (no numerical Beta-quantile inversion anywhere), and incremental updating is
  proven associative (batch update == sequential updates, tested directly).
- **Confidence interval as a normal approximation to the Beta posterior**, not an exact Beta quantile (which
  would require an iterative root-find this platform's closed-form-only numeric discipline, ADR-0003/
  ADR-0010, does not admit). Narrows automatically with sample size (the posterior variance's own
  `1/(alpha+beta+1)` term); widens with poor calibration via a disclosed, documented inflation factor
  (`variance * (1 + calibration_error)`, reusing `edge.calibration`'s own already-computed calibration error).
- **Never-fabricate rule, stricter than `edge`'s own convention.** Below `MIN_SAMPLE_SIZE_FOR_PROBABILITY`
  (30, matching `edge`'s own threshold), `win_probability`/`loss_probability`/`confidence_interval` are
  `None` — not merely flagged, genuinely absent — satisfying "Only combinations with statistically
  sufficient evidence may produce probabilities... Never fabricate values" literally. `edge_metrics`/
  `calibration` (embedded, reused unchanged) keep `edge`'s own looser "computed but flagged" convention,
  since those are `edge`'s own objects.
- **Two honest, disclosed gaps, not fabricated workarounds**: "Risk Profile" (one of the eight named
  conditioning dimensions) has no underlying `EdgeObservation` field anywhere — `edge` never recorded a
  reference to `risk.profile.RiskProfile`, and neither `edge` nor `probability` has an import path to `risk`.
  `probability.filters.group_by_risk_profile` accepts an optional caller-supplied resolver; without one,
  every observation groups under `"unknown"`. "Expected Drawdown" is the historical maximum drawdown
  actually observed (`edge_metrics.max_drawdown`), not a simulated forward-looking distribution — a genuine
  Monte Carlo drawdown distribution exists elsewhere in this platform (`research.robustness.
  monte_carlo_trade_order_drawdown`) but requires seeded randomness this milestone's own task brief
  explicitly forbids.

### Files added

- `apps/core/src/aurum_core/probability/` (new module, 10 files): `__init__.py`, `README.md`, `models.py`,
  `bayesian.py`, `confidence.py`, `calibration.py`, `statistics.py`, `filters.py`, `validation.py`,
  `engine.py`, `reports.py`.
- `apps/core/tests/test_probability_bayesian.py` (14 tests), `test_probability_confidence.py` (9),
  `test_probability_calibration.py` (3), `test_probability_statistics.py` (5), `test_probability_filters.py`
  (18), `test_probability_validation.py` (8), `test_probability_engine.py` (18), `test_probability_reports.py`
  (17), `test_probability_import_boundary.py` (12), `test_probability_models.py` (11).
- `docs/32-probability-engine.md`, `docs/adr/adr-0019-probability-decision-engine.md`.

### Files modified

- `apps/core/src/aurum_core/edge/__init__.py` — **a genuine interface-completeness gap found and fixed**:
  the module's own declared public interface ("import from here, not the submodules directly") never
  re-exported `edge.evidence` (`grade_edge_metrics`, `grade_calibration_report`, `EvidenceStatus`,
  `GradedMetrics`, `ALL_EVIDENCE_STATUSES`, `evaluate_evidence_status`), `edge.ingestion`, or the Milestone 17
  additions to `edge.reports` (`compute_strategy_dependency_report`, `compute_setup_dependency_report`,
  `compute_orb_type_dependency_report`, `compute_confidence_bucket_dependency_report`,
  `compute_sample_size_report`, `SampleSizeReport`) — an oversight left over from Milestone 17's own
  verification, not a behaviour change. Fixed so `probability` reads `edge` exclusively through its public
  interface. No computation inside `edge` changed; verified by re-running the full pre-existing `edge` test
  suite (182 tests, unchanged, all passing) after the fix.
- `apps/core/pyproject.toml` — one new import-linter contract (`probability may not directly import anything
  beyond common/edge`), plus an updated comment on `edge`'s own contract recording that `probability` now
  legitimately imports it (documentation only).
- `docs/03-system-architecture.md` — §2 Mermaid diagram gains a `PROBABILITY` node with one read-only arrow
  into `EDGE`; §3 module table; §4 import matrix.
- `docs/README.md`, `docs/adr/README.md`, `apps/core/README.md`, root `README.md` (this document).

### Migrations

**None.** `probability` owns no schema, role, or table — `alembic heads` remains `0022` (Milestone 17's own
migration), confirmed unchanged by this milestone.

### Tests added

115 new tests this milestone (1388 → 1503 `apps/core` tests — see "Verification results" for the exact
observed count): every Bayesian equation (posterior arithmetic, batch-vs-sequential-update equivalence and
order-independence, prior-only edge case), every confidence-interval property (narrows with sample size,
widens with calibration error, clamped to `[0, 1]`, zero-calibration-error is a true no-op), calibration
delegation (proven by function-identity assertions, not merely equal output), every one of the eight
conditioning dimensions and their fallback labels (including the float-leak regression guard for Time
Window's integer-only bucket arithmetic), the never-fabricate rule at and below the sample threshold, every
conditional and ranking report (including "largest confidence changes" and "most/least stable strategies",
which needed real chronologically-varying and fold-varying synthetic data to exercise meaningfully), model
validation (`BetaPosterior`/`ConfidenceInterval` reject invalid construction), and an adversarial
import-boundary proof (direct-vs-transitive `allow_indirect_imports` distinction, mirroring `edge`'s own
test). No test is skipped; no assertion is weakened to pass.

### Documentation updated

`docs/32` (new — every equation, every conditioning dimension, evidence rules, honesty disclosures),
`docs/03` (§2 diagram, §3 module table, §4 import matrix), `docs/README.md`, `docs/adr/README.md`,
`docs/adr/adr-0019-...md` (new), `apps/core/README.md`, `apps/core/src/aurum_core/probability/README.md`
(new), root `README.md` (this document). **`docs/05` was deliberately left untouched** — same disclosed
precedent Milestones 13/14/16/17 already set: it names no bonus-capability deliverable, so it is not
retrofitted after the fact.

### Verification results

- `make up`: clean (Postgres+Timescale/Redis containers healthy, migrations applied, unchanged at `0022`).
- `alembic current` == `alembic heads` == `0022` (unchanged from Milestone 17).
- `make check`, run twice: **identical results both runs.** `black`/`ruff`/`mypy --strict` clean;
  `lint-imports`: **19 contracts kept, 0 broken.**
- Replay determinism: `estimate_probability` proven deterministic across repeated calls on the identical
  observation list (pure-function equality test); Bayesian incremental updating proven order-independent and
  batch-equivalent directly.
- `git status` reviewed before and after — the diff touches only the new `probability` module, its tests,
  `edge/__init__.py`'s export list, the import-linter config, and documentation; no other module's
  production code changed (confirmed by `git status` showing no changes to `research.execution`,
  `paper.broker`, or any other module's own logic).
- Secret scan (`grep` for API-key/secret/password/private-key/AWS-key patterns) across every new/modified
  file: clean.

### Remaining limitations / honest assessment

- **"Risk Profile" conditioning has no real data source.** Documented honestly in `docs/32` §6.7, ADR-0019,
  and `probability/README.md` — not silently worked around by inventing a field on `EdgeObservation` or by
  reaching into `risk` (no import path exists, and adding one was out of scope for a read-only statistics
  module).
- **"Expected Drawdown" is historical, not a projected distribution** — the task brief's own "No
  probabilistic randomness" rule forbids the Monte Carlo resampling a genuine forward-looking drawdown
  distribution would require.
- **Confidence-interval width is a disclosed approximation**, not an exact Beta-quantile interval — chosen
  specifically because an exact quantile requires numerical inversion of the incomplete Beta function, which
  this platform's closed-form-only numeric arithmetic discipline (ADR-0003/ADR-0010) does not admit.
- **A genuine, disclosed pre-existing gap found and fixed**: `edge/__init__.py`'s incomplete export list
  (Milestone 17's own oversight) — fixed as a necessary precondition for `probability` to consume `edge`
  through its declared public interface, not a scope-creeping change to `edge`'s own behaviour.
- **`docs/05` intentionally not touched** — consistent with, not a deviation from, four prior milestones'
  own precedent.

## Milestone 17 completion report

**Scope**: the task explicitly named this milestone — build the deterministic evidence pipeline that
automatically feeds the Edge Engine from completed trade outcomes. Explicitly prohibited: adding AI/ML,
changing any trading strategy, risk decision, execution behaviour, fill, probability, entry/exit
optimisation, or regime classification — `edge`'s only responsibility is collecting high-quality
deterministic evidence. Every mandatory source was read before any code was written: `docs/02`, `docs/03`,
`docs/04`, `docs/05`, `docs/15`, `docs/17`, `docs/18`, `docs/23`, `docs/27`, `docs/28`, `docs/30`, `docs/31`,
and every ADR (0001–0017); the complete implementations of `pipeline`, `research`, `paper`, `shadow`,
`challenger`, `edge`, `intelligence`, `risk`, and `common` were inspected in full before any design decision
was made.

### Architecture decisions

- **Pull, never push.** The task brief's "automatically feed the Edge Engine" and "must not change execution
  behaviour" pull in opposite directions if read naively — the resolution is that `edge.ingestion` reaches
  *into* `research`/`paper`'s already-persisted, already-terminal records rather than either engine calling
  *out* to `edge`. `research.execution.ExecutionSimulator` and `paper.broker.PaperBroker` gain zero new
  lines of code; a caller (out of this milestone's scope — a future scheduled job, CLI command, or research
  script) invokes `ingest_completed_research_trade`/`ingest_completed_paper_position` after a trade closes.
- **Shadow excluded, confirmed by reading, not assumed.** `shadow.events`/`shadow.runner` were read in full.
  Shadow never simulates a fill (ADR-0013's own core guarantee); its only R-multiple-shaped field,
  `approved_r_multiple`, is a *planned* value at decision time, never a *realised* outcome. There is no
  terminal trade state in `shadow` to observe — this is a disclosed scope exclusion, not an oversight, and no
  partial/synthetic observation type was invented to force a fit.
- **Idempotency as a dual mechanism.** `source_reference` is deterministically derived from the source
  trade's own identity (`f"research:{experiment_id}:{correlation_id}"` / `f"paper:{session_id}:{position_id}"`)
  and uniquely constrained at the database level (structural); every `ingest_*` function checks for an
  existing observation under that exact reference first and returns it unchanged if found
  (application-level) — "byte-identical results on reprocessing" is satisfied by literally returning the
  same row, never by raising on a retry.
- **Import boundary widened, not opened.** `edge` may now import `research`/`paper` directly — read-only —
  in addition to `common`; `allow_indirect_imports = "True"` was added because both transitively reach
  `pipeline`/`intelligence`/`strategies`/`risk`/`registry`/`audit`, mirroring the pre-existing "research may
  not directly import marketdata" contract's identical use of that flag for the identical structural reason.
  `shadow`/`challenger`/every other module remain forbidden; no module imports `edge` back.
- **Evidence grading is a thin, generic wrapper, not a new statistic.** `edge.evidence` never recomputes or
  changes a metric's value — it only classifies each already-computed scalar field on `EdgeMetrics`/
  `CalibrationReport` as SUPPORTED/UNSUPPORTED/INSUFFICIENT_SAMPLE via `dataclasses.fields()` introspection,
  so a future field can never be silently left ungraded.

### Files added

- `apps/core/src/aurum_core/edge/ingestion.py` (477 lines) — `ingest_completed_research_trade`,
  `ingest_completed_paper_position`, `compute_replay_fingerprint`, `EdgeIngestionError`.
- `apps/core/src/aurum_core/edge/evidence.py` (147 lines) — `evaluate_evidence_status`,
  `grade_edge_metrics`, `grade_calibration_report`, `GradedMetrics`.
- `apps/core/migrations/versions/0022_edge_observations_lineage_fields.py` (109 lines).
- `apps/core/tests/test_edge_ingestion.py` (26 tests), `apps/core/tests/test_edge_evidence.py` (13 tests).
- `docs/adr/adr-0018-deterministic-edge-evidence-pipeline.md`.

### Files modified

- `apps/core/src/aurum_core/edge/models.py` — `source_reference` now `unique=True`; 16 new nullable lineage
  columns; `execution_fingerprint` (nullable-unique).
- `apps/core/src/aurum_core/edge/observations.py` — `EdgeObservation`/`record_edge_observation` extended
  with the 16 new fields plus their validation; new `get_edge_observation_by_source_reference`.
- `apps/core/src/aurum_core/edge/reports.py` — new `compute_strategy_dependency_report`,
  `compute_setup_dependency_report`, `compute_orb_type_dependency_report`,
  `compute_confidence_bucket_dependency_report`, `compute_sample_size_report`; `EdgeReport`/
  `generate_edge_report` extended to assemble all five.
- `apps/core/pyproject.toml` — the `edge` import-linter contract renamed, widened (`research`/`paper`
  removed from its forbidden list), and given `allow_indirect_imports = "True"`.
- `apps/core/tests/test_edge_schema_grants.py`/`test_edge_migration.py` — switched from a hardcoded literal
  `source_reference='src'` to uuid-suffixed unique values (see "a genuine bug" below);
  `test_edge_migration.py` gained `test_edge_observations_rejects_duplicate_source_reference`.
- `apps/core/tests/test_edge_import_boundary.py` — rewritten for the widened contract: `research`/`paper`
  now proven allowed (direct and transitive), `shadow`/`challenger`/etc. still proven caught, plus a new
  test proving `allow_indirect_imports` does *not* excuse a direct `edge -> pipeline` import.
- `apps/core/tests/test_edge_reports.py` — 7 new tests for the 5 new report functions plus the extended
  `EdgeReport` assembly.
- `docs/03-system-architecture.md`, `docs/31-edge-intelligence-and-probability-calibration.md` (new §8
  Evidence Pipeline, §9 Evidence Status Grading, §3.6 lineage fields; version 0.1.0 → 0.2.0), `docs/README.md`,
  `docs/adr/README.md`, `apps/core/README.md`, `apps/core/src/aurum_core/edge/README.md`, root `README.md`.

### Migrations

- **`0022`** (additive-only, no schema/role change): 15 new nullable `String`/`Integer` columns, 1 new
  nullable-unique column (`execution_fingerprint`), 3 new indexes (`experiment_id`/`family_id`/
  `challenger_id`), `source_reference`'s existing plain index dropped and replaced with a unique constraint.
  `alembic current == heads == 0022`, confirmed. No historical observation is modified by this migration —
  every new column is nullable, so every pre-existing row is valid unchanged.

### Tests added

51 new tests this milestone (1337 → 1388 `apps/core` tests): 26 in `test_edge_ingestion.py` (both sources'
happy paths, lineage-field population, idempotency on repeat processing and on a freshly-reconstructed
replay object, every validation failure mode, duplicate-fingerprint rejection, `compute_replay_fingerprint`
determinism), 13 in `test_edge_evidence.py` (status transitions, structural-absence-vs-insufficient-sample
distinction, non-graded-field exclusion, caller-supplied minimums), 7 new in `test_edge_reports.py`, 4 new
in `test_edge_import_boundary.py`, 1 new in `test_edge_migration.py`. No test was skipped; no assertion was
weakened to pass.

### Documentation updated

`docs/31` (new §8 evidence pipeline, §9 evidence grading, §3.6 lineage fields, extended §7 report table,
version 0.2.0), `docs/03` (§2 Mermaid diagram gains two read-only `EDGE -.-> RES`/`EDGE -.-> PAPER` arrows,
§3 module table, §4 import matrix), `docs/README.md`, `docs/adr/README.md`, `docs/adr/adr-0018-...md` (new),
`apps/core/README.md`, `apps/core/src/aurum_core/edge/README.md`, root `README.md` (this document).
**`docs/05` was deliberately left untouched** — it names no "edge intelligence"/"evidence pipeline"
deliverable anywhere in its 21-item capability list or its Documentation Completion Checklist, and Milestones
13/14/16 (paper trading, challenger, edge itself) all made the identical disclosed choice not to force a
bonus research capability into a roadmap document that never named it, rather than retrofitting the
checklist to fit new work after the fact.

### Verification results

- `make up`: clean (Postgres+Timescale/Redis containers healthy, migrations applied).
- `alembic current` == `alembic heads` == `0022`.
- `make check`, run twice: **1388 `apps/core` tests + 208 `packages/contracts` tests passed, both runs
  identical.** `black`/`ruff`/`mypy --strict` clean; `lint-imports`: **18 contracts kept, 0 broken.**
- Replay determinism: `compute_replay_fingerprint` proven deterministic across repeated calls with
  independently-constructed payloads (pure-function test); idempotency proven at the ingestion-function
  level (repeat processing of the identical trade, and of a freshly-reconstructed "replay" object sharing
  only the identity fields, both return the identical `observation_id`).
- `git status` reviewed before and after — no unexpected files; the diff touches only `edge`'s own files,
  its own migration, and documentation (`research.execution`, `paper.broker`, and every other module's
  production code are untouched, confirmed by `git status` showing no changes to those paths).
- Secret scan (`grep` for API-key/secret/password/private-key/AWS-key patterns) across every new/modified
  file: clean.

### Remaining limitations / honest assessment

- **Still no automatic invocation.** No code path in `research.execution`/`paper.broker` calls either
  `ingest_*` function on trade completion — a caller must invoke them explicitly, after the fact. Wiring
  that invocation into the live trade-completion path itself (a scheduled job, an event-bus subscriber, or
  similar) is a deliberate, disclosed follow-up decision for a future milestone/ADR, exactly as Milestone
  16's own module docstring already flagged it would be.
- **`validation_report_id`/`promotion_state`/`challenger_id` are caller-supplied, not auto-resolved.**
  `research.reports` has no "look up report by experiment_id" accessor (only by `report_id`), and
  `promotion_state`/`challenger_id` live in modules `edge` cannot look inside (`research.promotion`/
  `challenger.lifecycle`) — a caller with that context supplies it explicitly; `edge.ingestion` does not
  invent a resolution path that does not exist.
- **A genuine, disclosed pre-existing bug found and fixed**: Milestone 16's own `test_edge_schema_grants.py`/
  `test_edge_migration.py` had hardcoded a literal `source_reference='src'`. Because the test Postgres
  database persists across runs, repeated `make check` invocations across Milestones 16–17 had silently
  accumulated 20 duplicate rows by the time this milestone's own `source_reference` unique constraint was
  added — `alembic upgrade head` failed on first attempt with a real `IntegrityError`. Fixed by truncating
  the entirely-test-fixture table and switching both files to uuid-suffixed unique values, the same
  discipline `observation_id` already used in those files. Disclosed here rather than silently absorbed into
  the migration's own history.
- **`docs/05` intentionally not touched** (see "Documentation updated" above) — consistent with, not a
  deviation from, three prior milestones' own precedent.
- **Confidence Bucket vs. Probability Bucket**, both named separately in the task brief's REPORTING list, are
  resolved as two distinct things rather than one duplicated: "Probability Bucket" is `edge.calibration`'s
  existing predicted-vs-observed reliability diagram (`CalibrationReport.buckets`, unchanged, not
  recomputed a second way), and "Confidence Bucket" is a new, richer report — full `EdgeMetrics` (not just
  win rate) per stated-probability bucket. This is a judgement call, disclosed here and in `docs/31` §7,
  not an ambiguity silently resolved one way without a trace.

## Milestone 16 completion report

**Scope**: the task explicitly named this milestone — build a deterministic Edge Intelligence and
Probability Calibration Engine: not a trade generator, not an optimiser, not a promotion mechanism.
"Every trade should become a research observation." Every mandatory source was read before any code was
written: `docs/02`, `docs/03`, `docs/04`, `docs/05`, `docs/15`, `docs/17`, `docs/18`, `docs/23`, `docs/27`,
`docs/28`, `docs/30`, and every ADR then in the repository (0001–0016), plus `pipeline`, `intelligence`
(`regime.py`/`sessions.py`/`features.py`), `research.execution` (`TradeResult`), `strategies.opening_drive`
(`rules.py`), and `challenger` (as the most recent architectural template) — checked specifically to confirm
what already existed before writing a single new function.

**Part 0 (honesty check, before any design)**: `docs/17`/`docs/18`'s feature and regime catalogues do not
define order blocks, fair value gaps, SMT divergence, liquidity sweeps, premium/discount zones, or equal
highs/lows, and `strategies.opening_drive` (`docs/25`, Milestone 8) is a different, single-window
session-anchored drive/trigger detector, not a multi-timeframe classical Opening-Range-Breakout classifier
with breakout/retest/false-breakout/confirmation/rejection vocabulary. Building new detectors for any of
these would have been exactly the "invent behaviour"/"silently change existing architecture" the task
brief's own instructions prohibited. Resolution: every such field on `EdgeObservation` is explicitly
caller-supplied and optional — this module records what it is told, never what it infers, mirroring
`docs/08`'s own precedent for `AccountState`/`PortfolioState`.

**New module `aurum_core.edge` (ADR-0017, new schema `edge`)**: the same architectural decision made five
times before at similar inflection points (`risk`/`research`, Milestone 4; `shadow`, Milestone 12; `paper`,
Milestone 13; `challenger`, Milestone 14) — a new schema-owning module because no existing execution-model
module (`research`/`paper`/`shadow`) is a natural home for a cross-cutting, execution-model-agnostic
observation ledger. Deliberately the most restrictive import list of any module in this platform: `edge`
imports only `common` (mirroring `registry`/`audit`'s own "stdlib+common-only" precedent, not
`research`/`shadow`/`paper`/`challenger`'s broader lists), and no module currently imports `edge` back.

**`observations.py` (new)**: `EdgeObservation`/`record_edge_observation` — append-only, immutable.
`day_of_week`/`time_of_day_seconds` are always derived from `entry_time` (UTC); `outcome` is always derived
from `r_multiple`'s sign — neither is ever separately caller-supplied, so a stored observation can never
contradict its own timestamp or R value (the same "never trust redundant caller-supplied bookkeeping"
discipline `research.experiments.create_experiment` already applies to `trial_number`). Every
Smart-Money-Concept-style field and every ORB-specific field is optional, per Part 0 above.

**`orb.py` (new)**: the closed ORB research vocabulary the task brief asked to be registered as "a
first-class research setup" (5/15/30-minute variants; rejection types) — a named vocabulary, not an
executable detector.

**`calibration.py` (new)**: base rate, estimated probability, calibration ratio/error, Brier score, a
bucketed reliability diagram (Expected/Maximum Calibration Error), a confidence distribution, and two-period
probability/confidence drift — every function a pure, deterministic reduction over already-recorded
observations, no fitting, no chart rendering. Population standard deviation (confidence drift) is computed
in pure `Decimal` arithmetic rather than `statistics.pstdev`, which converts through `float` internally and
would have silently broken this platform's bit-exact numeric determinism policy (ADR-0003/ADR-0010).

**`metrics.py` (new)**: Expected Value/Expected R/Expectancy (one quantity, three task-brief names, computed
once), win/loss rate, profit factor, payoff ratio, a research-only Kelly fraction (never wired into
`risk.sizing`), Sharpe, Sortino, Ulcer Index, max drawdown, recovery factor, a closed-form risk-of-ruin
approximation (Ralph Vince's symmetric-payoff formula, its asymmetric-payoff limitation explicitly
documented), and three composite scores this module precisely defines itself (Sample Adequacy, Consistency,
Confidence Score) — independently reimplemented from `research.metrics`'s own formulas (not imported —
`edge` has no import path to `research`), the identical disclosed "different data shape, independent but
parallel implementation" choice `paper.metrics`/`shadow.metrics` already made in Milestones 12/13.

**`reports.py` (new)**: regime/session/weekday dependency breakdowns, a chronological-fold decay report, a
two-period calibration-trend report, and two further composite scores that need those breakdowns to mean
anything (Robustness Score, Edge Stability Score). Every report is structured data only — no recommendation,
no verdict anywhere (task brief: "No recommendations. Only observations.").

**Test coverage (108 new tests)**: `test_edge_observations.py` (23: recording, round-trip, derivation
determinism, adversarial validation, listing/filtering/ordering), `test_edge_schema_grants.py` (6,
append-only enforcement both directions), `test_edge_migration.py` (2, unique-constraint/autoincrement),
`test_edge_import_boundary.py` (7, adversarial proof of the `edge is common-only` contract against synthetic
packages, mirroring Milestone 15 Part B's approach), `test_edge_calibration.py` (24), `test_edge_metrics.py`
(31), `test_edge_reports.py` (14), plus one new `test_config.py` case for `edge_database_url`.

**File-by-file**: 2 new docs (`docs/31`, `docs/adr/adr-0017-edge-intelligence-and-probability-calibration-engine.md`),
3 docs amended (`docs/03-system-architecture.md`, `docs/README.md`, `docs/adr/README.md`), 1 new production
module (`edge/` — `db.py`, `models.py`, `observations.py`, `orb.py`, `calibration.py`, `metrics.py`,
`reports.py`, `__init__.py`, `README.md`), 1 config file extended (`common/config.py` —
`edge_database_url`), 1 new migration (`0021`), 1 new import-linter contract, 8 new test files (108 tests),
and README updates (`edge/README.md` new, `apps/core/README.md`, this file, `docs/README.md`) — see `git
status`/`git diff --stat` for the exact list. `research`, `risk`, `registry`, `intelligence`, `strategies`,
`shadow`, `paper`, `challenger`, and `pipeline` are all **unchanged** by this milestone.

**Remaining limitations, stated plainly**: no code path in `research.execution`/`paper.broker` calls
`record_edge_observation` automatically on trade completion — every call in this milestone's own test suite
is direct and explicit, proving the capability works, not that it is wired in anywhere yet; wiring it into
the live trade-completion path is a deliberate, disclosed follow-up decision for a future milestone/ADR.
Composite scores (Confidence/Edge/Consistency/Robustness/Edge Stability) are this module's own precisely
documented definitions, not external or empirically validated standards. Kelly fraction and risk-of-ruin are
textbook research figures, never sizing recommendations.

**Every remaining blocker before live activation** (any strategy): B-01 (real vendor data), B-03 (spread),
B-04/B-05 (real broker/account decision), B-06 (validation campaign against real data), B-07 (§16 approval
sign-off), B-08 (Opening Drive's research half), B-09 (fill-model magnitudes), B-10 (news calendar), B-11
(gates checked against real evidence), B-12 (live alert delivery channel), B-14 (broker integration choice —
`edge` has no import path toward one). None resolved this milestone; none fabricated either.

## Milestone 14 completion report

**Scope**: the task explicitly named this milestone — build a complete deterministic Champion-Challenger
Research Laboratory: not an AI strategy generator, not an auto-optimiser, not allowed to modify any live
strategy. "AI proposes. Deterministic research validates. Human approves." Every mandatory source was read
before any code was written: `docs/15`, `docs/17`, `docs/24`, `docs/25`, `docs/27`, `docs/29`, ADR-0012/0013/
0014, and every file in `research/hypotheses.py`, `.experiments.py`, `.backtest.py`, `.walkforward.py`,
`.robustness.py`, `.gates.py`, `.validation.py`, `.promotion.py`, `.metrics.py`, `.reports.py`,
`.execution.py`, plus `registry/repository.py`, `registry/models.py`, `strategies/trend_pullback/parameters.py`,
`pipeline/eligibility.py`, `risk/profile.py`, and `shadow`/`paper`'s own `session.py`/`db.py`/`models.py` —
checked specifically to confirm what already existed (a great deal did: hypothesis registration, the
experiment tracker, the full validation battery, and the four-outcome research-progression promotion
recommendation were all already real and unmodified by Milestone 11) before writing a single new function.

**Part 0 (honesty check, before any design):** `docs/15` §8.1's promotion state machine (`registered →
validated → shadow → challenger → champion`) has named `challenger` and `champion` as legal states since
Milestone 3, and `registry.record_strategy_state_event`'s `validation_status` enum has carried both exact
string values as legal since Milestone 5's Strategy Registry — **no prior milestone ever built the mechanism
that decides when a strategy earns either label.** This milestone activates that mechanism for the first
time; it does not invent new roadmap vocabulary the way "shadow"/"paper" partially did (see ADR-0015's own
Context section for the precise comparison).

**New module `aurum_core.challenger` (ADR-0015, new schema `challenger`):** the same architectural decision
made four times before at similar inflection points (`risk`/`research`, Milestone 4; `shadow`, Milestone 12;
`paper`, Milestone 13) — a new schema-owning module because neither `research` ("no concept of a strategy's
accepted configuration") nor `registry` ("stdlib+common-only, cannot import `research`") is the right home.

**Part A (`champions.py`/`challengers.py`, new):** `Champion` — immutable, never edited or overwritten;
"replacing" one is always a new row (`champion_number` + 1), never an update (the `aurum_challenger` role has
no UPDATE grant). `Challenger` — exactly one named parameter differs from its parent champion, enforced
**structurally**: `create_challenger`'s own signature accepts only a single `varied_parameter_id`/`new_value`
pair, never a full replacement map a caller could diverge in more than one place — a multi-variable challenger
is not a validation failure this API can even attempt, it is unrepresentable. `validate_single_variable_diff`
remains an independent, directly-tested defense-in-depth check, exercised by a dedicated adversarial test
reproducing the task brief's own example ("never allow ATR + Stop + Session in the same challenger").
`create_challenger` refuses to run for an unregistered hypothesis, reusing `research.hypotheses.latest_status`
directly — "nothing may exist without a hypothesis," DOC-15 §4.3's own rule, applied here unmodified.

**Part B (`lifecycle.py`, new):** `draft → queued → running → {completed, failed} → validated →
{rejected, promotion_candidate} → {promoted, rejected} → archived`, enforced via an explicit legal-transition
table (`LifecycleError` on any skipped/illegal jump). A genuine, disclosed reading decision: the task brief's
own ASCII diagram lists every reachable status as one downward chain with `rejected` appearing before
`promotion_candidate` — read literally as a single mandatory path this is impossible (a rejected challenger
does not also become a promotion candidate afterwards). Read together with the brief's own binary
`PROMOTION_RECOMMENDED`/`DO_NOT_PROMOTE` branch and its Audit Trail disposition vocabulary, `rejected` is
implemented as a terminal branch *from* `validated`, never a mandatory waypoint — recorded explicitly in this
module's own docstring and in `docs/30` §5, not silently reinterpreted. A fourth, non-terminal case the
diagram does not separately name: `research.promotion`'s `needs_more_evidence`/`continue_research` outcomes
leave a challenger honestly at `validated` — neither promoted-toward nor rejected — exactly `docs/15` §7's
"insufficient evidence is a legitimate majority outcome" discipline, applied one level up.

**A genuine bug caught by my own test-writing, fixed before any test was finalized**: my first
"favourable-outcome" validation-pipeline test used a single `dataset_manifest_id` for every partition,
including the holdout backtest. `research.validation.check_contamination` correctly flagged this as
contaminated — it already treats "the holdout partition's own manifest id also appears on a non-holdout
partition" as contamination, the same manifest-scoped boundary `research.snapshots.assert_not_holdout`
enforces one level down (and exactly the pattern `test_research_validation.py`'s own contamination fixtures
already use). Fixed by adding a required `holdout_dataset_manifest_id` parameter to
`run_challenger_validation`, distinct from the family's main manifest — a genuine, small, disclosed fix to
this module's own new calling convention, not a change to `research.validation`/`research.snapshots`
themselves.

**Part C (`validation_pipeline.py`, new):** `run_challenger_validation` drives a challenger automatically
through Backtest → Walk Forward → Robustness → Validation Gates → Promotion Gates → Shadow Eligibility →
Paper Eligibility — every stage reused by direct call into `research.backtest.run_backtest`,
`research.walkforward.WalkForwardWindow` (caller-supplied, never generated here), `research.robustness`
(perturbation applied specifically to the challenger's own one varied parameter — the literal intersection
of "one independent variable" and "plateau, not peak," `docs/15` §5.3), `research.gates`/`.validation`, and
`research.promotion`. A genuine exception (never a normal reject/insufficient-evidence outcome) halts the
challenger (`failed`) and re-raises, mirroring `shadow`/`paper`'s own halt-on-exception discipline exactly.
A challenger reaching `promotion_candidate` triggers `registry.record_strategy_state_event(validation_status=
"challenger", ...)` — the first real caller of that enum value.

**Part D (`eligibility.py`, new — no existing implementation to reuse):** `evaluate_shadow_eligibility`/
`evaluate_paper_eligibility` are pure, reason-coded structural readiness checks, mirroring
`pipeline.eligibility.EligibilityResult`'s own shape. This module has **no import path to `aurum_core.shadow`/
`aurum_core.paper` at all** — an import-linter contract, not a convention — so "eligible" can only ever mean
"no structural reason a human could not decide to start one of these campaigns," never a session actually
starting. Paper eligibility is deliberately gated on shadow eligibility already holding (paper evolves a real
ledger; shadow only observes) — this module's own policy choice, not a number any existing doc already fixed.

**Part E (`comparison.py`, new):** champion-vs-challenger comparison reports — structured data only, no
AI-written conclusions, per the task brief's explicit instruction. Headline metric deltas, regime/session
breakdowns for both sides (a new `compute_session_breakdown`, the one grouping `research.metrics` did not
already have — `metrics.py`), a calibration ratio and a stability summary (both precisely, honestly defined
in this module's own docstring since no `docs/15`/`docs/27`/`docs/29` figure already covers them — see
`docs/30` §8.1), and parameter sensitivity read back from already-persisted perturbation trials, never
recomputed a second time.

**Part F (`promotion.py`, new):** `evaluate_promotion_decision` produces exactly `PROMOTION_RECOMMENDED` or
`DO_NOT_PROMOTE` from the research-progression ceiling (`candidate_for_validation`) plus both eligibility
checks. `promote_challenger` is the **only** function anywhere in this package able to insert a new champion
after the initial seed — grep-verifiable that it is never called by any other function here — and
structurally refuses without both a stored `PROMOTION_RECOMMENDED` decision and a non-empty human
`approved_by` identity plus `approval_note`, mirroring DOC-15 §8.2's "human approval recorded with identity"
and AC-15-4's "promotion without them must be impossible." On success it reuses
`registry.record_strategy_state_event` (already-existing mechanism) to set `validation_status="champion"` —
never a second, parallel state store.

**Future AI compatibility, verified structurally, not just documented**: a future AI agent may call exactly
`research.hypotheses.register_hypothesis` and `challenger.create_challenger` without any human identity
already in hand. Nothing else in this package is reachable without one — `promote_challenger` requires
`approved_by`; nothing autonomously calls it.

**Test coverage (Part G, 76 new tests):** `test_challenger_champions.py` (8: immutability, lineage,
fingerprint determinism), `test_challenger_challengers.py` (11: single-variable enforcement including the
task brief's own adversarial example, unregistered-hypothesis refusal, out-of-range refusal), `test_challenger_
lifecycle.py` (11: full legal chain, the `rejected`-as-terminal-branch reading, illegal-transition rejection,
disposition rules), `test_challenger_eligibility.py` (10, pure functions, no database), `test_challenger_
validation_pipeline.py` (6: a favourable run reaching `promotion_candidate`, an incomplete run honestly
staying at `validated`, full lifecycle transition sequence, halt-on-exception, T-REPLAY-style determinism
across two independently-created challengers, parameter-sensitivity persistence), `test_challenger_comparison.py`
(5), `test_challenger_promotion.py` (11: the binary decision function, every `promote_challenger` refusal
path, a real promotion end to end including the registry-state integration), `test_challenger_schema_grants.py`
(11, insert-only enforcement in every direction — `challenger` cannot read `shadow`/`paper`/`risk`, none of
them can read `challenger`), `test_challenger_migration.py` (3, PK uniqueness, event-ID monotonicity).

**File-by-file**: 2 new docs (`docs/30`, `docs/adr/adr-0015-champion-challenger-research-laboratory.md`), 3
docs amended (`docs/03-system-architecture.md`, `docs/README.md`, `docs/adr/README.md`), 1 new production
module (`challenger/` — `db.py`, `models.py`, `champions.py`, `challengers.py`, `lifecycle.py`,
`validation_pipeline.py`, `eligibility.py`, `comparison.py`, `promotion.py`, `metrics.py`, `__init__.py`,
`README.md`), 1 new migration (`0018`), 1 new import-linter contract, 9 new test files (76 tests), and README
updates (`challenger/README.md` new, `apps/core/README.md`, this file, `docs/README.md`) — see `git status`/
`git diff --stat` for the exact list. `research`, `registry`, `risk`, `intelligence`, `strategies`, `shadow`,
and `paper` are all **unchanged** by this milestone.

**Methodology, in one paragraph**: `challenger.champions.seed_initial_champion`/`.challengers.create_challenger`
establish a champion and one single-variable challenger against it; `validation_pipeline.run_challenger_
validation` drives that exact challenger's parameters through `research.backtest.run_backtest` for in-sample
and out-of-sample partitions (mandatory), any caller-supplied walk-forward windows and an optional holdout
window (each a further `run_backtest` call against its own manifest), and a robustness campaign perturbing
the challenger's own one varied parameter; `research.validation.run_validation_pipeline`/`research.promotion.
recommend_promotion` produce the research-progression verdict from already-persisted evidence only;
`eligibility.evaluate_shadow_eligibility`/`.evaluate_paper_eligibility` and `promotion.evaluate_promotion_decision`
synthesise a final `PROMOTION_RECOMMENDED`/`DO_NOT_PROMOTE` recommendation; `promotion.promote_challenger`
remains the one human-gated, never-autonomous act that could ever act on it.

**Remaining limitations, stated plainly**: no live strategy is ever modified (no import path to
`pipeline`/`api`/`signals`); no shadow or paper session is ever started by this module (no import path to
either); a champion's parameter values are not registered into the global `registry.parameters` catalogue
(deliberately scoped to this module's own content-addressed storage, `docs/30` §3); the calibration/stability
comparison-report fields are this module's own precisely-stated definitions, not numbers any existing
document already validated.

**Every remaining blocker before live activation** (any strategy): B-01 (real vendor data), B-03 (spread),
B-04/B-05 (real broker/account decision), B-06 (validation campaign against real data), B-07 (§16 approval
sign-off), B-08 (Opening Drive's research half), B-09 (fill-model magnitudes), B-10 (news calendar), B-11
(gates checked against real evidence), B-12 (live alert delivery channel), B-14 (broker integration choice —
`challenger` has no import path toward one). None resolved this milestone; none fabricated either.

## Milestone 13 completion report

**Scope**: the task explicitly named this milestone — build a paper trading engine: a fully simulated
brokerage that actually executes approved trades (accept/reject/fill/cancel/expire orders) inside an
append-only portfolio ledger, still with no live broker, no real money, and no order routing outside Aurum.
Every mandatory source was read before any code was written: `marketdata`, `providers`, `pipeline`,
`shadow`, `risk`, `research`, `research.execution`, `pipeline.trade_sink`, `pipeline.validation`,
`research.promotion`, and `risk.account.PortfolioState` (the platform's own "portfolio state" concept) —
plus `docs/03`, `docs/08`, `docs/09`, `docs/11`, `docs/15` §7/§8, and `docs/05`'s Documentation Completion
Checklist, checked specifically to confirm "paper trading" is not a pre-existing roadmap item (it is not —
see Part 0 below).

**Part 0 (honesty check, before any design):** `docs/05` §8's checklist names no "paper trading" document
anywhere in its 18-item table, and its 21-item mandated-capability list has no such entry either — the
roadmap only names "shadow trading" (Phase 6/8) and "broker integration" (Phase 9, B-14). `docs/15` §8.1's
promotion state machine (`registered → validated → shadow → challenger → champion`) has no `paper` state.
This milestone therefore introduces a genuinely new capability, not one the roadmap already anticipated —
recorded plainly in ADR-0014's Context section rather than silently treated as roadmap-blessed.

**New module `aurum_core.paper` (ADR-0014, new schema `paper`):** the same architectural decision made three
times before at similar inflection points (`risk`/`research`, Milestone 4; `shadow`, Milestone 12) — a new
schema-owning module because neither `research` ("never touches live tables") nor `shadow` ("never simulates
a fill", ADR-0013's own core guarantee) nor `signals` (reserved for real, eventually-live publication) is the
right home for a live-representative, order-filling, ledger-evolving execution model.

**Part A (`paper.broker`, new):** `PaperBroker` — a stateful `TradeSink`/`CandleClosed` subscriber, the same
shape as `research.execution.ExecutionSimulator`. Order acceptance runs two deterministic checks before an
order ever reaches DOC-11's fill state machine: `MARKET_CLOSED` (`intelligence.sessions.is_weekend_closure`,
reused directly) and `STALE_PRICE` (the broker's own last-observed candle age against a caller-supplied
threshold, never a code default) — the two rejection conditions a bounded backtest replay can never hit
(DOC-11 §7 only names risk veto and structural candidate invalidity, both handled upstream). Entry-fill and
exit resolution reuse DOC-11's exact mechanism — `try_fill_entry`, `resolve_open_position`, `apply_entry_cost`,
`apply_exit_cost`, `price_decimal` — made **public** in `research.execution` this milestone specifically for
this reuse (previously private, safe additive rename, verified by the full pre-existing `research.execution`/
`research.backtest` test suite passing unchanged). `cancel_order`/`cancel_all_pending_orders` and
`resolve_unresolved_at_end_of_data` complete the order lifecycle (`SUBMITTED → ACCEPTED → FILLED`, or
`REJECTED`/`CANCELLED`/`EXPIRED`). `build_paper_coordinator`/`run_paper_cycle` wire a `PaperBroker` to a real
`pipeline.UltronCoordinator` exactly as `shadow.runner.build_shadow_coordinator`/`run_shadow_cycle` do,
including the identical halt-on-exception discipline: a genuine pipeline exception cancels every pending
order, halts the session, and re-raises — proven by a dedicated test.

**A genuine bug caught by my own smoke testing, fixed before any formal test was written**: an early version
left the session's last `equity_snapshot` stale after `resolve_unresolved_at_end_of_data` force-closed a
still-open position — `floating_pnl`/`equity` kept reporting the pre-close state. Root-caused and fixed two
ways: (1) `resolve_unresolved_at_end_of_data` now marks-to-market one final time after closing everything, so
the session's last snapshot is always consistent; (2) the force-close itself now exits at the broker's own
last **observed** close price (never a fabricated zero-move exit at the entry price), and — mirroring
`research.execution.ExecutionSimulator._finish`'s exact rule — `r_multiple` is `None` for `UNRESOLVED_DATA_ENDED`
positions, never a synthetic R computed against risk that was never actually realised. Both fixes are
covered by dedicated assertions in `test_paper_broker.py` (`equity == balance`, `floating_pnl == 0`,
`used_margin == 0`, and `r_multiple is None`, all verified true once every position is closed).

**Part B (`paper.ledger`, new):** one generic, append-only, `kind`-discriminated event table (mirrors
`shadow_events`' exact shape, ADR-0013) backs every ledger fact: `cash_movement`, `margin_reserved`/
`.released`, `realized_pnl`, `commission`, `fee`, `swap` (structure only — the kind and recorder exist and are
tested, but `paper.broker` never calls either autonomously with a fabricated non-zero amount; no confirmed
overnight-rollover rate or non-commission fee schedule exists for any broker Aurum has evaluated), and
`equity_snapshot`/`drawdown_snapshot`/`daily_pnl_snapshot`. `balance`/`equity`/`used_margin`/`drawdown` are
always a pure reduction over that log — nothing is ever a mutable running total. Margin is recomputed at the
*actual* fill price (not the requested one) using `risk.sizing.margin_requirement` directly; realised P&L is
new arithmetic (`notional_units = size × contract_size`, the same convention `risk.sizing` already
established) because backtest's `TradeResult` has no currency concept to reuse — commission is deducted using
the identical `CostModel.commission_in_price_units` formula DOC-11 already defines.

**Part C (`paper.positions`, new):** `position_opened`/`position_closed` event pairs — an open position is
one with no matching close event, same discipline as Part B's ledger. `average_price` (not `entry_price`) is
the field name, deliberately, since partial fills are not modelled (§ below) and a future partial-fill
extension would need only a computation change, not a schema rename.

**Part D (execution simulator expansion):** market/stop/limit orders, stop-loss/take-profit exits, and gap
handling are DOC-11 §3/§4's existing rules, reused unmodified (not re-derived — Part A). Market-closed and
stale-price handling are new (Part A). **Partial fills remain not modelled**, for the identical reason DOC-11
§6 already states: OHLC bar data carries no volume/order-book depth from which a realistic partial-fill curve
could be derived, and inventing one would fabricate liquidity data P-11 forbids presenting as real — this
milestone's task explicitly permitted skipping this ("if architecture supports them"/"if feasible"); it
genuinely does not, for the same reason backtest never modelled it either.

**Part E (`paper.session`, new):** structurally identical to `shadow.session.ShadowSession` (event-sourced
lifecycle status, session-scoped SHA-256 fingerprint), extended with paper-specific fields: starting balance/
currency, content-addressed `instrument_metadata_ref`/`cost_assumptions_ref` (reusing `risk.identity`'s
existing content-addressing functions directly, not a new hashing scheme), and the `STALE_PRICE` threshold.
"Session metrics"/"session summary"/"daily summary"/"weekly summary" are `paper.metrics.compute_metrics`
scoped to one session and `paper.reports.generate_daily_report`/`.generate_weekly_report` respectively — no
separate session-level bookkeeping.

**Part F (`paper.metrics`, new):** equity curve, balance curve, max drawdown, win rate, profit factor,
expectancy, average R, largest win/loss, max consecutive wins/losses, average trade duration,
strategy/regime breakdown — independently computed from `paper`'s own closed positions and equity/drawdown
snapshots, not a re-import of `research.metrics` (which has no currency/equity concept to compute against —
the identical "different data shape, independent but parallel implementation" choice `shadow.metrics` already
made relative to `research.metrics` in Milestone 12). Formula conventions (win rate, profit factor,
expectancy, consecutive-streak counting) mirror `research.metrics` exactly for cross-module vocabulary
consistency. `empty_metrics()` returns an honestly-`None` result for a group with zero trades — never a
fabricated zero ratio.

**Part G (`paper.reports`, new):** daily/weekly/monthly/strategy/portfolio/paper-trading-summary reports,
every one generated on demand from already-persisted `paper_events` rows — never hand-assembled, never a
second bookkeeping path. Weekly reports reuse `intelligence.sessions.week_open_utc` directly for the
`docs/07`-boundaried week definition, rather than re-deriving a week-start convention.

**A genuine structural unlock, not a `risk` change, disclosed precisely (ADR-0014's own "Consequences"
section):** `docs/08` §5 spends a full section explaining why `risk.account.PortfolioState` had to remain a
caller-supplied snapshot rather than an auto-tracked ledger — "this platform also has no persisted
position-lifecycle ledger anywhere... inventing one now would fabricate a capability this milestone was not
asked to build." This milestone *is* asked to build exactly that capability, scoped to `paper`. `risk` itself
gains no new import, no new capability, and no new autonomous behaviour — `paper` simply becomes the first
caller able to construct a realistic, session-evolving `AccountState`/`PortfolioState` by reducing over its
own ledger instead of a static `docs/08` §3.1 fixture, and pass it into the same, unmodified
`RiskEvaluator.evaluate(...)` interface every other caller already uses.

**On `docs/01`'s NG-01** ("No order execution or broker order routing... execution exists only inside the
backtest simulator"): this phrase predates `shadow`/`paper` and names only the backtest simulator. ADR-0014
records the reading this milestone relies on: NG-01's *substantive* prohibition (no real broker order
routing, no real execution) is unchanged and unviolated by `paper`; only its *descriptive* clause is now
incomplete, since execution now exists in two internal-only simulators, not one. `docs/01` itself is not
amended — the ADR states the reading, it does not silently rewrite the source document.

**Test coverage (Part H, 86 new tests):** `test_paper_session.py` (16), `test_paper_events.py` (9),
`test_paper_ledger.py` (17), `test_paper_positions.py` (9), `test_paper_execution.py` (8, pure-function, no
database — order-acceptance rule priority and boundary conditions), `test_paper_broker.py` (8: four
unit-level tests against a bare `PaperBroker` + hand-built `SetupCandidate`/`RiskApproval` for the
order-rejection and cancellation paths that a full pipeline replay cannot reliably trigger, and four
full-pipeline integration tests — fills/ledger/margin end-to-end, the not-running guard, the
exception→cancel→halt→re-raise path, and a replay-determinism test proving two independent sessions driven
by identical inputs record the identical sequence of event kinds), `test_paper_metrics.py` (13),
`test_paper_reports.py` (8), `test_paper_schema_grants.py` (7, insert-only enforcement in both directions —
`paper` cannot read `shadow`'s or `risk`'s tables, `risk` cannot read `paper`'s), `test_paper_migration.py`
(2, PK uniqueness, event-ID monotonicity).

**File-by-file**: 2 new docs (`docs/29`, `docs/adr/adr-0014-paper-trading-module.md`), 3 docs amended
(`docs/03-system-architecture.md`, `docs/README.md`, `docs/adr/README.md`), 1 new production module
(`paper/` — `db.py`, `models.py`, `session.py`, `events.py`, `execution.py`, `broker.py`, `ledger.py`,
`positions.py`, `metrics.py`, `reports.py`, `__init__.py`, `README.md`), 1 extended production file
(`research/execution.py` — five functions made public, zero behaviour change), 1 config file extended
(`common/config.py` — `paper_database_url`), 1 new migration (`0017`), 1 new import-linter contract, 9 new
test files (86 tests), and README updates (`paper/README.md` new, `apps/core/README.md`, this file,
`docs/README.md`) — see `git status`/`git diff --stat` for the exact list.

**Methodology, in one paragraph**: `paper.broker.build_paper_coordinator` wires the real
`pipeline.UltronCoordinator` with a `PaperBroker` as its `TradeSink`, subscribed to `CandleClosed` *before*
the coordinator's own dispatch (mirroring `research.backtest.run_backtest`'s exact ordering, so a
just-approved candidate is never resolved against its own trigger candle); `run_paper_cycle` drives one
candle through the coordinator and then marks the session's ledger to market; on acceptance, the broker
tracks the order through DOC-11's unmodified fill state machine, and on fill/close records position and
ledger events via `paper.positions`/`.ledger`'s typed constructors — nothing is re-derived from those events
except by `paper.metrics`/`.reports`, which are pure reductions over the same append-only log every other
part writes to, so a report can never drift from what was actually persisted.

**Remaining limitations, stated plainly**: no broker connection exists anywhere in this platform, so "never
routes an order outside this process" is currently proven by `PaperBroker`'s own structural isolation
(import-linter forbids any path to a broker adapter) rather than a real broker's own rejection; partial fills
are not modelled, for the same OHLC-depth-data reason backtest never modelled them; swap/fee are structure
only, with no real rate to apply; a paper session's `InstrumentMetadata`/starting balance are still the same
`docs/08` synthetic, labelled research-default figures `risk` has used since Milestone 10 — `paper` is a new
consumer of that data, not a new source of real broker facts.

**Every remaining blocker before live activation** (any strategy): B-01 (real vendor data), B-03 (spread),
B-04/B-05 (real broker/account decision), B-06 (validation campaign against real data), B-07 (§16 approval
sign-off), B-08 (Opening Drive's research half), B-09 (fill-model magnitudes), B-10 (news calendar), B-11
(gates checked against real evidence), B-12 (live alert delivery channel), B-14 (broker integration choice —
`paper` has no import path toward one). None resolved this milestone; none fabricated either.

## Milestone 12 completion report

**Scope**: the task explicitly named this milestone — prove the entire deterministic pipeline (Market Data
→ Features → Regime → Strategies → Ranking → Risk → Research Approval → Shadow Decision Log) behaves
correctly against live market data, in observation-only mode, without placing trades. Every mandatory
source was read before any code was written: `docs/03`/`docs/15` §7 in full, `pipeline.coordinator`/
`.repository`/`.trade_sink`, `research.validation`/`.promotion`, `marketdata.providers` (health/latency),
`intelligence` (regime record lookups), `risk` (evaluator Protocol, decision types), the Strategy Registry
(`registry`), `marketdata.HistoricalReplayer`, and every existing `docs/09`/`docs/15` reference to a future
"shadow" concept — to make sure this milestone's meaning did not collide with `docs/15` §7's own pre-existing
use of the word.

**Part A (`shadow.runner`, new):** `ShadowTradeSink` — a structural no-op `TradeSink` implementation; its
`handle_approved_candidate` does nothing and cannot resemble an order, proven directly by a dedicated test
rather than by convention. `ShadowRunObserver` subscribes to the coordinator's own `RunCompleted`/
`NoTradeRecorded` events (`EventBus`, synchronous, in-process) and, for each cycle, reconstructs the full
decision trail — regime snapshot, every candidate, every rejection (validation or ranking stage), the risk
outcome (veto or research approval) — by reading back records `pipeline`/`risk`/`intelligence` had already
persisted. This guarantees "identical deterministic pipeline" literally: zero lines inside `pipeline`
itself changed. `build_shadow_coordinator` requires an explicit, caller-supplied `risk_evaluator` (no
default, mirroring `research.backtest.run_backtest`'s own pattern) — its docstring extensively documents
why using `risk.DeterministicRiskEvaluator` for observation does not upgrade its `docs/09` §8
"research-ready, not shadow-ready [in the `docs/15` §7 sense], not live-ready" verdict; this milestone's
"shadow" is a distinct, weaker, observation-only concept, disambiguated in `docs/19` §1, ADR-0013, and every
relevant docstring. `run_shadow_cycle` wraps `coordinator.handle_candle_closed` in a try/except: a genuine
pipeline-stage exception (never a normal veto/no-trade outcome) is recorded as a Sev-1
`UnexpectedPipelineException` alert, the session is halted, and the original exception is re-raised —
proven by a dedicated test that a strategy raising `RuntimeError` produces exactly this sequence.

**Part B (`shadow.session`, new):** `ShadowSession` — immutable, insert-once metadata: session ID,
start/end time, provider, instrument, every strategy version, feature engine/vector-schema version, risk
profile version, validation gates version, promotion logic version, system version, application commit
hash, and a session-scoped SHA-256 reproducibility fingerprint (`compute_shadow_session_fingerprint`,
order-independent over `strategy_versions`, proven by a dedicated determinism test). A genuine design
decision made *before* any dependent code existed: `shadow_sessions` initially had mutable-looking
`status`/`end_time`/`halted_reason` columns, but the `aurum_shadow` role — like every role in this platform
— has no UPDATE grant (docs/02 P-06). Those columns were removed; lifecycle status
(`running`/`halted`/`completed`) is derived from the latest `"session_status_changed"` row in
`shadow_events`, exactly mirroring `registry.strategy_state_events`'s own "current state is always the
latest event, never a mutation" pattern — proven by a same-timestamp tiebreak test (the `id` column, not
just `recorded_at`, decides which event is "latest").

**Part C (`shadow.events`, new — the Shadow Decision Log):** one generic, append-only, `kind`-discriminated
event table (`shadow_events`) per session. Seven typed constructors —
`record_no_trade`/`.candidate`/`.rejected_candidate`/`.risk_veto`/`.research_approval`/`.validation_result`/
`.promotion_recommendation` — cover every decision kind the task named. "Nothing disappears" is proven, not
asserted: a dedicated test records 25 events of mixed kinds and confirms all 25 come back, in recorded
order, un-deduplicated; another confirms a `kind`-filtered query never hides events from the unfiltered
list. `record_candidate` needed one small, additive upstream fix: `pipeline.repository.list_setup_candidates`
did not previously return entry/stop/target prices even though `SetupCandidateRow` already stores them —
extended to include them as decimal strings (verified via grep that no existing caller depended on the
narrower shape) rather than passing misleading empty-string placeholders into the decision log.

**Part D (`shadow.monitoring`, new):** reuses `marketdata.providers.health.evaluate_heartbeat`/
`.latency.summarize_latency` directly (Milestone 7, completely unchanged) rather than reimplementing
provider uptime/latency — persists their already-computed results as `shadow_events` rows. Adds the
genuinely new pieces this milestone needs: `record_candle_arrival` (a candle is "late" when it arrives more
than one `expected_cadence` after its own `close_time` — a deterministic comparison of two already-observed
timestamps, never a guess at cause) and `record_stage_failure` (one call site per tracked stage:
feature/regime/strategy/ranking/risk/validation). `compute_operational_counts` tallies every `docs/19` §3
metric straight from the session's own event log — never a second counter that could drift from the log
itself, including shadow approvals/vetoes read directly from the Part C decision log.

**Part E (`shadow.health`, new):** nine pure, `@dataclass(frozen=True)` reductions over a session's
already-persisted state — `CurrentRegimeStatus`, `ProviderStatus`, `StrategiesEnabledStatus`,
`CurrentCandidateStatus`, `CurrentWinnerStatus`, `RiskStatus`, `ValidationStatus`, `PromotionStatus`, and
the top-level `SystemHealthSnapshot`/`compute_system_health`. `is_healthy` has one exact, deterministic
definition — `session_status == "running"` and zero recorded Sev-1 alerts — never an inferred judgement,
proven by dedicated tests for both halted-session and Sev-1-alert paths independently. **No frontend was
built** — explicitly out of scope; every structure here is JSON-serialisable data, ready for a future
consumer.

**Part F (`shadow.comparison`, new):** `record_historical_comparison` calls
`research.similarity.find_similar_samples` directly (Milestone 5 infrastructure, completely unchanged —
already structurally forbidden from producing a probability by its own `SimilarityResult` shape) and
persists exactly `sample_id`/`feature_distance`/`dataset_reference`/`snapshot_reference` per match, plus
regime/strategy/session/volatility-class and dataset/snapshot references at the query level. A dedicated
test asserts the persisted payload's keys are disjoint from `{probability, win_rate, expected_value, edge,
confidence}` — "never calculate probabilities, only references" enforced by the test suite, not just the
docstring.

**Part G (`shadow.alerts`, new):** deterministic alert **events** only. `docs/19` §4 defines the exact nine
alert types this task named (`ProviderOffline`, `ProviderSlow`, `FeatureFailure`, `RiskEngineFailure`,
`ValidationFailure`, `UnexpectedPipelineException`, `MarketClosed`, `NoData`, `EmergencyHalt`) and their
Sev-1/2/3 mapping; `Alert.__post_init__` validates both fields against this exact closed set before any
event is persisted (proven: an invalid `alert_type` passed to `record_alert` raises before touching the
database). Four pure evaluator functions — `evaluate_provider_offline` (Sev-1 if no other provider is
healthy, Sev-2 otherwise), `.provider_slow`, `.no_data`, `.market_closed` — each return `Alert | None` from
already-observed facts only. **No notification channel exists** (B-12 remains open, unchanged) — an alert
is a queryable row, never a delivered message.

**Part H (`shadow.metrics`, new):** `compute_daily_shadow_metrics`/`compute_provider_usage` — daily
opportunity/approval/veto counts, approval rate (`Decimal`, `None` when there is nothing to divide, never a
fabricated 0%/100%, proven by a dedicated test), strategy/regime/validation-stage/veto-reason usage — every
figure a pure aggregation over the session's own event log for one calendar day, mirroring
`research.metrics`'s own "computed from records, not a second bookkeeping path" discipline.

**New governance (ADR-0013, `docs/19`, `docs/03` amendments):** `shadow` is a new schema-owning module
(mirrors `risk`/`research`'s own precedent from earlier milestones) because `research`'s own documented
invariant ("never touches live tables") structurally excludes it, and `signals`' scope (live publishing) is
premature and wrong-shaped for observation-only recording. `docs/19-observability-and-runbooks.md` is the
roadmap-reserved, previously-unwritten observability document — it defines the Sev-1/2/3 severity scale
(derived from `docs/03` §10's pre-existing but previously unscaled response categories), the full metrics
and alert catalogues, the health-dashboard data-structure catalogue, and a halt/recovery runbook framework
(detection → automatic response → operator recovery) — and states plainly, in its own §1, exactly how this
milestone's "shadow" differs from `docs/15` §7's Shadow validation stage (a live-ready risk evaluator and
real broker/account, neither of which exists).

**Test coverage (Part I, 82 new tests):** `test_shadow_session.py` (17, fingerprint determinism/order-
independence, event-sourced status derivation including same-timestamp tiebreak, validation),
`test_shadow_events.py` (10, every decision-kind constructor, "nothing disappears" property test over 25
mixed events, cross-session correlation lookup), `test_shadow_runner.py` (5, full pipeline run via
`HistoricalReplayer`+`SimulatedClock` producing genuine regime/candidate/approval events, the trade-sink
no-op, the not-running guard, the exception→Sev-1-alert→halt→re-raise path, and a replay-determinism test
proving two independent sessions driven by identical inputs record the identical sequence of decision-event
kinds), `test_shadow_monitoring.py` (11), `test_shadow_health.py` (12), `test_shadow_alerts.py` (16),
`test_shadow_metrics.py` (8), `test_shadow_comparison.py` (2), `test_shadow_schema_grants.py` (7,
insert-only enforcement both directions — `shadow` cannot read `risk`'s tables, `risk` cannot read
`shadow`'s), `test_shadow_migration.py` (2, PK uniqueness, event-ID monotonicity the status/ordering logic
depends on).

**A genuine test-writing bug caught and fixed, not a production defect**: an early version of the
exception-handling test constructed a fixture strategy whose `strategy_id` attribute didn't match the
uuid-suffixed ID it had been registered under in the Strategy Registry — eligibility correctly rejected it
as `NOT_REGISTERED` before `evaluate()` was ever called, so the test's "DID NOT RAISE" failure was the
Eligibility Engine working exactly as designed, not a bug in `shadow.runner`. Fixed by making the fixture
strategy's `strategy_id` a constructor parameter, matching `NullEffectStrategy`'s own established pattern.

**A genuine pre-existing data-hygiene issue found via smoke testing, not a bug in code written this
milestone**: `ShadowRunObserver` reading back a risk decision produced by a shared test fixture with default
parameters hit an `AssertionError` in `risk.repository._row_to_decision` — a handful of `risk.risk_decisions`
rows from before Milestone 10's migration (`account_state_ref IS NULL`) are permanently returned by
`persist_risk_decision`'s idempotent-insert logic whenever a test reuses the exact same
`(candidate_params_hash, risk_profile_version)` pair a pre-migration row used, and no prior test had ever
called `get_risk_decision` on one of those specific rows. Fixed in the smoke test itself (uuid-suffixed
identifiers, never colliding with historical rows) — not a production code change. Recorded as a durable
lesson: any future test round-tripping through `get_risk_decision` on an approval must use fresh,
uuid-suffixed keys, even though the underlying insert logic is genuinely idempotent.

**File-by-file**: 2 new docs (`docs/19`, `docs/adr/adr-0013-shadow-trading-module.md`), 3 docs amended
(`docs/03-system-architecture.md`, `docs/README.md`, `docs/adr/README.md`), 1 new production module
(`shadow/` — `db.py`, `models.py`, `session.py`, `events.py`, `runner.py`, `monitoring.py`, `alerts.py`,
`health.py`, `comparison.py`, `metrics.py`, `__init__.py`, `README.md`), 1 extended production file
(`pipeline/repository.py` — `list_setup_candidates` additive extension), 1 new migration (`0016`), 1 new
import-linter contract, 10 new test files (82 tests), and README updates (`shadow/README.md` new,
`apps/core/README.md`, this file, `docs/README.md`) — see `git status`/`git diff --stat` for the exact list.

**Methodology, in one paragraph**: `shadow.runner.build_shadow_coordinator` wires the real
`pipeline.UltronCoordinator` with a `ShadowTradeSink` (structural no-op) and attaches a
`ShadowRunObserver` to the same `EventBus` the coordinator publishes to; `run_shadow_cycle` drives one
`CandleClosed` through the coordinator exactly as a live/backtest run would, catching only genuine pipeline
exceptions (never normal outcomes); on `RunCompleted`/`NoTradeRecorded`, the observer reads back every
already-persisted candidate, rejection, and risk decision and writes it into the Shadow Decision Log
(`shadow.events`) via one of seven typed constructors — nothing is re-derived, only recorded;
`shadow.monitoring`/`.alerts`/`.health`/`.metrics` are all pure reductions over that same append-only event
log, so a future dashboard, alert consumer, or research-metrics report never needs a second source of
truth.

**Remaining limitations, stated plainly**: no broker connection exists anywhere in this platform, so
"never submits an order" is currently proven by the sink's own no-op structure rather than by a real
broker's own rejection; no notification channel exists (B-12), so an `Alert` row is the entire observable
surface of "provider offline" or "emergency halt" today; the health-dashboard data structures have no
consumer yet (no frontend, by instruction); `shadow.comparison` depends on a caller-supplied historical
sample pool (mirrors `research.similarity`'s own existing limitation, not a new one); a shadow session using
`risk.DeterministicRiskEvaluator` still only observes synthetic-account sizing (`docs/08`'s own labelled
research-default values, unchanged) — nothing about running it in "shadow" mode makes those values real.

**Every remaining blocker before live activation** (any strategy): B-01 (real vendor data), B-03 (spread),
B-04/B-05 (real broker/account decision), B-06 (validation campaign against real data), B-07 (§16 approval
sign-off), B-08 (Opening Drive's research half), B-09 (fill-model magnitudes), B-10 (news calendar), B-11
(gates checked against real evidence), B-12 (live alert delivery channel — this milestone defines every
alert *type* and persists real alert *events*, but no delivery mechanism exists). None resolved this
milestone; none fabricated either.

## Milestone 11 completion report

**Scope**: the task explicitly named this milestone — build a deterministic validation framework that can
determine whether a research strategy is robust enough to progress, without optimisation, AI/ML, live
execution, or automatic promotion. Every mandatory source was read before any code was written:
`docs/05`/`docs/11`/`docs/15`/`docs/16`/`docs/17`/`docs/24`/`docs/25`/`docs/08`/`docs/09` in full, the
determinism/replay ADRs (0003, 0004, 0007, 0010, 0011), and every file in `research/validation.py`,
`.robustness.py`, `.metrics.py`, `.walkforward.py`, `.reports.py`, `.experiments.py` (the last three not
previously read in full this conversation).

**Part A (`docs/27`, new):** the `docs/15` §11-reserved, never-written promotion-gates document. Every
`[PROPOSED]` figure `docs/15` itself stated (minimum IS/OOS trade counts, complexity-budget ratio, holdout
length, shadow duration) reproduced exactly and cited; every genuinely open number (walk-forward efficiency
floor, robustness drawdown bound, trial budget, holdout minimum trades) registered as an explicit,
reasoned `[RESEARCH DEFAULT — UNVALIDATED]` parameter (`registry.parameters`, ADR-0012, FP-0016–FP-0025,
display aliases VG-01…VG-10); the multiplicity-adjustment method `docs/15` §5.2 left unresolved is fixed to
a standard Bonferroni correction (`adjusted_confidence = 1 − (1 − base)/N`) — conservative and honest about
what it does and doesn't prove, not fabricated statistical confidence. VG-11–VG-14 (holdout length, shadow
duration/trade minimum, rollback drawdown multiple) are documented with a value but deliberately **not**
wired to code — no shadow-trading or rollback-monitoring system exists yet, and building unused plumbing
for one would be scope creep, not activation.

**Part B (`research.walkforward`, extended):** a second window-generation scheme, `"expanding"`
(`train_start` pinned to the overall range start, only `train_end` grows each step), alongside the
unchanged `"rolling"` scheme (Milestone 4) — both named in `docs/15`'s own vocabulary, neither empirically
preferred over the other absent real data. Both remain pure timestamp arithmetic; no randomness anywhere.

**Part C (`research.metrics`, extended):** `sharpe_ratio` (mean/sample-stdev of R-multiples, via
`Decimal.sqrt()` — no `float` anywhere, ADR-0003/ADR-0010; `None` below two observations or zero variance,
never a fabricated ratio against zero), `recovery_factor` (net R ÷ max drawdown), `compute_strategy_breakdown`
(pure grouping on `TradeResult.strategy_id`, already available — no new input), `compute_regime_breakdown`
(groups on `TradeResult.regime_record_ref`, resolved to a label through a caller-supplied mapping —
kept out of `metrics.py` deliberately, so it stays pure/no-I/O), `compute_r_multiple_distribution`
(deterministic histogram, `Decimal` floor-division bucketing, no binning library). `average_holding_bars`
and `max_consecutive_losses` already existed since Milestone 4 and needed no change.

**A genuinely new field, not a metric**: `TradeResult` gained `regime_record_ref` (copied verbatim from the
originating candidate — zero new plumbing) and `intelligence.get_regime_record_by_ref` (one new lookup
function) so the regime breakdown has something real to group on; without it, every classification's own
`classification_ref` is near-unique per candle and grouping by the raw ref would be useless.

**Part D (`research.reports`, extended):** `FamilyValidationReport`/`generate_family_validation_report` —
in-sample and out-of-sample results side by side, regime/strategy breakdowns, parameter/risk-profile/data
versions, candidate counts, veto-reason counts (via Milestone 10's `RiskRunMetrics`, when the caller
supplies one — honestly empty otherwise, never fabricated), an R-multiple distribution, and the promotion
recommendation — built entirely from already-persisted `research.experiments`/`research.trades` records,
never hand-assembled (DOC-15 §7's own rule, applied one level up from the existing per-experiment
`ResearchReport`). Not persisted as its own table row this milestone, matching `ValidationReport`'s own
existing precedent (it isn't persisted either).

**Part E (`research.promotion`, new):** `recommend_promotion` — a four-outcome
(`continue_research | needs_more_evidence | candidate_for_validation | reject`) deterministic synthesis of
an entire `ValidationReport`. `candidate_for_validation` is the ceiling this automation may ever recommend
— `docs/15` §8.2's written Devil's Advocate review and human sign-off still gate actual promotion, neither
of which this milestone builds. **No `"live_approved"`-equivalent outcome exists anywhere** — proven by a
dedicated test asserting none of the four outcome strings contains "live"/"champion"/"challenger"/"approved".

**Real gates, wired without breaking anything (`research.validation`, extended):** `check_in_sample`,
`.out_of_sample`, `.walk_forward`, `.robustness`, `.multiplicity`, `.holdout` each gained an optional
`gates: ValidationGates` parameter. Omitted (`gates=None`, every pre-existing call site), they reproduce
the exact Milestone-4-through-10 behaviour byte-for-byte — proven by a dedicated regression test, and by
all 6 pre-existing call sites across `test_research_validation.py`/`test_research_validation_two_strategies.py`/
`test_research_reports.py` continuing to pass unchanged. Supplied, they compare real evidence (trade
counts, walk-forward efficiency ratio, Monte Carlo drawdown multiple, bootstrap CI positivity, trial count
against budget, holdout trade count/sign) against `docs/27`'s real (if unvalidated) thresholds and can
genuinely reach `proceed`/`revise` — never fabricating that the threshold itself is empirically correct,
only honestly applying a documented, stated rule.

**Test coverage (Part F, 61 new tests):** `test_research_walkforward.py` (+5, expanding scheme),
`test_research_metrics.py` (+12, Sharpe/recovery/breakdowns/distribution), `test_research_gates.py` (10,
validation + registry round-trip), `test_research_validation.py` (+18, every gated stage's real
proceed/revise/reject path plus the legacy-preservation regression), `test_research_promotion.py` (11,
every outcome reachable, contamination/reject precedence, the structural no-live-state property test),
`test_research_reports.py` (+3, family aggregation, injected regime resolution, honest-empty candidate
counts without risk metrics), `test_intelligence_regime_persistence.py` (+2, `get_regime_record_by_ref`).

**File-by-file**: 1 new doc (`docs/27`), 2 new production modules (`research/gates.py`,
`research/promotion.py`), 7 extended production files (`research/walkforward.py`, `.metrics.py`,
`.validation.py`, `.reports.py`, `.execution.py`, `.experiments.py`, `.models.py`,
`intelligence/regime.py`/`.__init__.py`), 1 new migration (`0015`), 2 new test files (21 tests), 5 test
files extended (40 tests), and README updates (`research/README.md`, `intelligence/README.md`,
`apps/core/README.md`, this file, `docs/README.md`) — see `git status`/`git diff --stat` for the exact
list.

**Methodology, in one paragraph**: a hypothesis family accumulates experiments across four partitions
(in-sample, out-of-sample, walk-forward, holdout, `docs/15` §5.1); each partition's trades produce a
`ResearchMetrics` document; `run_validation_pipeline` runs `docs/15` §7's nine-stage battery in order,
stopping at the first hard rejection, comparing evidence against `docs/27`'s gates when supplied;
`recommend_promotion` synthesises the resulting `ValidationReport` into one of four honest outcomes; and
`generate_family_validation_report` assembles the whole family's evidence — trades, breakdowns,
distributions, versions — into one document, entirely from records already durable in `research`'s own
schema.

**Remaining limitations, stated plainly**: every `docs/27` threshold is a reasoned but empirically
unchecked round number (B-01 open — no real trade has ever run through this framework); the Bonferroni
multiplicity correction is the simplest conservative choice, not validated against this project's actual
trial patterns; regime breakdown depends on a caller-supplied resolver, so a report generated without one
groups every trade under `"unknown"` (a caller omission, not a framework defect); shadow-trading and
rollback infrastructure (VG-11–VG-14) do not exist yet; `FamilyValidationReport` is not persisted.

**Every remaining blocker before live activation** (any strategy): B-01 (real vendor data — also what full
B-11 resolution needs), B-03 (spread), B-04/B-05 (real broker/account decision), B-06 (validation campaign
against real data), B-07 (§16 approval sign-off), B-08 (Opening Drive's research half), B-09 (fill-model
magnitudes), B-10 (news calendar), B-11 (this milestone's gates checked against real evidence). None
resolved this milestone; none fabricated either.

## Milestone 10 completion report

**Scope**: the task explicitly named this milestone — replace `risk.AlwaysVetoRiskEvaluator` (the only
production risk evaluator; vetoes every candidate unconditionally because B-04/B-05/docs/09 were open)
with a real, deterministic sizing/veto evaluator, **without making it live-eligible**. Every mandatory
source was read before any code was written: `docs/02`/`docs/03`/`docs/04`/`docs/05`/`docs/11`/`docs/14`/
`docs/15`/`docs/17`/`docs/24`/`docs/25` in full, ADR-0003/0005/0008/0009/0012, all of `aurum_core.risk`
(9 files) and `aurum_core.pipeline` (coordinator, candidates, validation, ranking, trade_sink,
repository), all of `aurum_core.research` (execution, backtest, metrics, robustness, validation), every
existing risk test, and `docs/01` §4/§7 (PD-12's provisional risk defaults; the B-04/B-05 exact wording).

**Part A/B (`docs/08`/`docs/09`, new):** `docs/08` defines a provider-neutral `AccountState`/
`InstrumentMetadata`/`PortfolioState`/`CostAssumptions` data model (`risk.account`) — every concrete value
labelled `[RESEARCH DEFAULT — SYNTHETIC, NOT A CONFIRMED BROKER FACT]`, never presented as real (B-04/B-05
remain genuinely open). `docs/09` defines the deterministic rule set: every PD-12 figure (`docs/01` §4)
reproduced exactly and cited (per-trade risk 0.25%, daily/weekly loss limits 0.75%/2%, ≤2 full-risk
losses/day, 1 open position, ≥1.5R planned), every other threshold (min/max stop distance, max entry cost
fraction, staleness windows) registered via `registry.parameters`/`parameter_versions` (ADR-0012, FP-0004
through FP-0015, display aliases RSK-01…RSK-12) as an explicit, labelled, checkably-reasoned research
default — none a silent code literal.

**Part C/D (`risk.sizing`/`risk.evaluator`, new):** exact formula — `cash_risk = min(balance, equity) ×
risk_fraction`; cost-aware effective loss per unit (`stop_distance + spread + 2×slippage`, scaled by
commission-rate or with flat commission reserved from the budget up front); `raw_size = usable_cash_risk /
(effective_loss_per_unit × contract_size)`; broker normalization floors to `size_increment` (never rounds
up), then enforces `min_size`/`max_size`/margin availability as hard vetoes rather than silent capping.
`DeterministicRiskEvaluator` satisfies the existing `RiskEvaluator` Protocol exactly (constructor-injected
immutable snapshot of risk profile/instrument metadata/account state/portfolio state/cost assumptions;
`evaluate()` never mutates any of them, never fetches anything itself — same snapshot + same candidate +
same `evaluation_time` always produces the byte-identical decision, proven by a dedicated test).
`AlwaysVetoRiskEvaluator` is completely unchanged and remains the only evaluator any live/default code
path uses (`pipeline.coordinator`'s own construction was not touched).

**Part E/F (`risk.decisions`/`risk.reasons`, extended):** `RiskApproval` gains 12 new fields (account/
instrument/cost content-addressed references, entry/stop/target, stop distance, risk fraction, cash risk,
estimated execution cost, margin requirement, resulting total open risk, calculation fingerprint) — every
one either genuinely new information or already-existing (`approved_size`/`approved_r_multiple`
untouched); none added where the existing hash already served the purpose. `RiskVeto` gains two optional
audit fields, populated only when computable. All 22 veto reason codes from the task's own closed list are
implemented in `risk.reasons`, with two disclosed, documented code-reuses (`DAILY_LOSS_LIMIT` covers the
daily/weekly/loss-streak sub-rules; `TOTAL_OPEN_RISK_LIMIT` covers instrument-level exposure — both because
v1's single-instrument, single-position design makes those figures numerically identical, and the given
code list has no separate slot for them) — no code invented beyond the given 22.

**Part G (pipeline integration):** `research.backtest.run_backtest` already accepted `risk_evaluator` as a
caller-injected parameter — `DeterministicRiskEvaluator` satisfies that Protocol directly, so **no
coordinator or backtest signature changed**. A real integration test drives `run_backtest` with a real
`DeterministicRiskEvaluator` (research profile + `docs/08` synthetic snapshot) and gets genuine approvals
with genuine sizing. The v1 backtest integration uses one static account/portfolio snapshot for the whole
run rather than live-updating it between candles — a disclosed simplification (`docs/09` §7); the sizing/
limit arithmetic itself is proven live-updating-correct by unit tests constructing varying `PortfolioState`
snapshots directly.

**Part H (`risk.account.PortfolioState`):** current open/strategy/direction/instrument cash risk as
derived properties over a caller-supplied `OpenExposure` tuple — not autonomously tracked by `risk`, since
no position-lifecycle ledger exists anywhere in this platform yet (no broker connection, no persisted
fills table even in backtest) and inventing one would fabricate a capability outside this milestone's
scope (documented explicitly, `docs/08` §5). Correlated-group exposure is not a separate figure — XAU/USD
is the only instrument, so "instrument-level" and "correlated-group" are definitionally identical; no
correlation matrix was invented.

**Part I (`research.risk_reporting`, new):** `RiskDecisionRecorder` (a transparent `RiskEvaluator`
wrapper recording every `(candidate, decision)` pair) and `compute_risk_run_metrics` (approval/veto
counts, veto counts by reason, total approved cash risk/size/margin, per-strategy cash risk allocation,
risk utilization). No broker fills or spread were fabricated — every input is the same `CostAssumptions`/
`AccountState` the caller explicitly constructed.

**Test coverage (Part J, 78 new tests):** `test_risk_account.py` (14, data-model validation/derived
properties), `test_risk_sizing.py` (17, arithmetic), `test_risk_evaluator.py` (34 — an approval with
hand-verified exact numbers, every one of the 22 veto reason codes independently reachable, and 3
property-based invariants: never approves with any precondition missing, worst-case stop-out loss never
exceeds approved cash risk across a sweep of prices/spreads/balances, reason codes always drawn from the
closed set), `test_risk_identity_refs.py` (5, hash/ref/fingerprint determinism and sensitivity),
`test_risk_profile.py` (6, derived-fraction arithmetic and the real `registry` round-trip), and
`test_research_risk_integration.py` (2, a real backtest run through the real evaluator, plus T-REPLAY
determinism). Three pre-existing test files (`test_risk_decisions.py`, `test_risk_persistence.py`,
`test_research_execution.py`) were updated to construct the now-larger `RiskApproval` — no behavioural
change to what they verify, only the extended constructor shape.

**File-by-file**: 2 new docs (`docs/08`, `docs/09`), 5 new production modules (`risk/account.py`,
`risk/profile.py`, `risk/sizing.py`, `risk/evaluator.py`, `risk/reasons.py`, `research/risk_reporting.py`
— 6 total), 5 extended production files (`risk/decisions.py`, `risk/identity.py`, `risk/models.py`,
`risk/repository.py`, `risk/__init__.py`, `research/__init__.py` — 6 total), 1 new migration (`0014`), 6
new test files (78 tests), 3 test files repaired for the extended `RiskApproval` shape, and README updates
(`risk/README.md`, `apps/core/README.md`, this file) — see `git status`/`git diff --stat` for the exact
list.

**Readiness**: research-ready (genuinely usable for backtest sizing/veto-rate research today). **Not
shadow-ready, not live-ready** — every account/instrument fact is synthetic, B-04/B-05 remain open, no
code path wires this evaluator into anything live, and `docs/09` §7 explicitly does not change the
coordinator's fail-closed default.

**Every remaining blocker before live activation** (any strategy): B-01 (real vendor data), B-03 (spread),
B-04 (real broker contract specs — this milestone gives them a home, not real values), B-05 (real account
decision — this milestone gives it a real engine, not a real account), B-06 (validation campaign), B-07
(§16 approval sign-off), B-08 (Opening Drive's research half), B-09 (fill-model magnitudes), B-10 (news
calendar), B-11 (validation/promotion numeric gates). None resolved this milestone; none fabricated
either.

## Milestone 9 completion report

**Scope**: the task explicitly named this milestone (unlike Milestone 8) — activate `intelligence.
RegimeEngine`, which had returned `"uncertain"` unconditionally since Milestone 3 pending B-06. Every
relevant source was read before any code was written: `docs/17` in full (§4 input catalogue, §6 decision
pipeline, §7 hysteresis design, §8 output schema, §10 failure conditions, §11 testing requirements),
`docs/07`/`docs/16` (session mechanics and the gold-behaviour knowledge base regime thresholds would
need to respect), ADR-0002 (the ten-regime taxonomy) and ADR-0003 (numeric determinism — every threshold
below is `Decimal`, never `float`), the actual `intelligence.features`/`.engine` implementation (to know
precisely which `docs/17` §4.1 inputs already exist vs. would need inventing), and every strategy's own
declared `supported_regimes`.

**Part A (`docs/10`, new):** the taxonomy-configuration document `docs/17` §4.3 explicitly deferred to
("no default values are stated in this document deliberately") — every Tier-A/Tier-B regime, a full v1
hysteresis design (dwell, hard-exit bypass, transition), a priority order, and a threshold register where
**every single value is labelled `[RESEARCH DEFAULT — UNVALIDATED]`** with a stated, checkable rationale
(e.g. the compression threshold is derived from a symmetric random walk's expected range, not picked
arbitrarily) rather than fabricated certainty. Critically, `docs/17` §4.1's full 14-input catalogue
(daily/4h/1h/15m swing structure, session-anchored VWAP, swing efficiency, directional persistence,
range efficiency, relative volume, distance from key levels, macro-event proximity) is **explicitly not
implemented** — `docs/10` §3.4 lists each one and states plainly why (no shared structure-detection
feature exists outside strategy-private `rules.py` modules; no rolling-series feature type exists yet;
volume/macro-calendar are blocked on B-01/B-03/B-10 regardless). Building all of it would have meant
inventing market-structure features this milestone has no basis to invent — activating a real, reduced,
honestly-scoped v1 was chosen over fabricating a fuller one.

**Part B (feature engine, minimal addition):** exactly one new feature, `close_price` (verbatim current
close, no warm-up — the smallest possible addition, needed only because nothing exposed a comparable
current-price reading against the existing `ema_close_1h`). `FEATURE_VECTOR_SCHEMA_VERSION` bumps
`fv-v2` -> `fv-v3`, the identical convention Milestone 5 established. Every other classification input
(`atr`, `true_range`, `rolling_range`, `rolling_data_availability`, `ema_close_1h`) already existed.

**Part C (`intelligence.regime`, rewritten):** `classify()` now evaluates DOC-10 §5's condition table in
RP-16 priority order (expansion before trend before compression before the residual `balanced_range`),
implements DOC-10 §7's hysteresis state machine in full (cold start, unchanged-regime dwell increment,
suppressed changes below minimum dwell, hard-exit bypass for `bull_expansion`/`bear_expansion`,
`transition` emission and resolution), and structurally still can never emit Tier B. Data insufficiency
(any required feature not `OK`, or `rolling_data_availability` below 90%) always resolves to `uncertain`
immediately, bypassing hysteresis entirely — a system-data fact overriding a market-state judgement,
matching `docs/17` §10's own priority even though this repository's schema has no separate
`REGIME_UNAVAILABLE` status to represent it in (disclosed honestly in `docs/10` §6, not silently
conflated).

**A genuine bug found and fixed**: the T-PROP test sweeping every possible previous-regime value
(including, defensively, an impossible Tier-B "previous" record — never producible by this engine, but
not something the original suppression logic checked for) caught that the hysteresis suppression branch
would echo back `previous_regime_record.regime` verbatim when dwell wasn't yet satisfied, without
verifying that value was actually one of the six legitimate stable regimes. Fixed by routing any previous
regime outside that set through the same "nothing stable to protect" path `uncertain`/`transition`
already used — Tier B now provably cannot leak through even a corrupted previous record, not merely
"the engine itself never writes it."

**Part D (strategy compatibility, verified against the real engine, not a fake):** every existing
strategy test file's own `_regime_record()` helper constructs a `RegimeRecord` by hand — proving a
strategy trusts whatever regime it's handed, never that the engine could produce it. `tests/
test_intelligence_regime_strategy_integration.py` (new) closes that gap: it runs the real
`RegimeEngine.classify()` against a real `FeatureVector`, then feeds that genuine output into
`TrendPullbackStrategy`, `FailedBreakoutStrategy`, and `OpeningDriveStrategy`, confirming each proceeds
past R-01 exactly when it should (a real `SetupCandidate` results) and rejects exactly when it shouldn't
— including confirming Trend Pullback and Opening Drive, which deliberately share `bull_trend`/
`bear_trend` (`docs/25` §3), both genuinely accept the identical real classification.

**Test coverage**: `tests/test_intelligence_regime.py` rewritten in full (34 tests: every Tier-A regime's
condition, threshold boundary cases, both `uncertain` causes, the complete hysteresis state machine,
confidence/margin flagging, and DOC-17 §11's T-PROP invariants — totality, single-valuedness,
determinism, Tier B unreachability across a wide sweep of inputs and histories). `tests/
test_intelligence_regime_persistence.py` rewritten (6 tests: idempotency, round-tripping real regimes
through storage — the opposite of what the pre-activation stub's own tests proved — and confirming Tier B
still never reaches the database). `tests/test_intelligence_regime_strategy_integration.py` new (7
tests). `tests/test_intelligence_features.py`/`.test_intelligence_engine.py` extended for `close_price`.
758 `apps/core` tests pass (67 new/changed this milestone), full suite run twice against real Postgres
with identical results — zero regressions elsewhere, because every existing pipeline/coordinator
integration test's own fixture data is too small a candle window to leave `WARMUP`, so they continue
correctly landing on `"uncertain"` exactly as before, now via real (not stub) logic.

**File-by-file**: 1 new doc (`docs/10-regime-definitions.md`), 1 new production module rewrite
(`intelligence/regime.py`), 2 modified production files (`intelligence/features.py`, `intelligence/
engine.py`), 3 modified doc-accuracy fixes (`intelligence/__init__.py`, `pipeline/strategy_bootstrap.py`,
`risk/reference.py` — stale references to a removed constant), 5 test files (2 rewritten, 1 new, 2
extended), and README updates (`intelligence/README.md`, `apps/core/README.md`, this file,
`docs/README.md`) — see `git status`/`git diff --stat` for the exact list.

**Every remaining blocker before live activation** (any strategy): B-01 (real vendor data — also what
B-06's own full validation campaign needs), B-03 (spread), B-04/B-05 (account sizing), B-06 (validation
campaign against real data, not activation — that part is now done), B-07 (§16 approval sign-off, any
spec), B-08 (Opening Drive's research half), B-09 (fill-model magnitudes), B-10 (news calendar), B-11
(validation/promotion numeric gates). None resolved this milestone; none fabricated either.

## Milestone 8 completion report

**Recovery/scoping context**: unlike Milestones 1–7, this milestone had no pre-written scope — the task
handed the "what should Milestone 8 be" decision to this session rather than naming it. Several
genuinely-remaining, non-credential-blocked options existed (regime-engine activation, risk/sizing
model, news-blackout wiring, a third strategy); the user chose **Opening Drive**, continuing the
one-new-strategy-per-milestone cadence Milestones 5/6 established. Every relevant source was read before
any code was written: `docs/07` (session mechanics, §11's explicit B-08 research question), `docs/16`
(GM-13's hypothesis), `docs/24` (the structural template), `docs/17` §3.2/§13 (the regime engine's own
*already-proposed* Opening Drive compatibility — `bull_trend`/`bear_trend`, prohibited in
`balanced_range` — adopted directly rather than invented independently), the full `strategies.framework`
surface, both existing strategy implementations, and the registry/bootstrap wiring.

**Part A (`docs/25`, new):** a full strategy spec mirroring DOC-24's rigor — session-selection (the
concrete B-08 proposal: both London and New York opens, whichever most recently opened), opening-range,
drive-direction/size, and continuation-trigger definitions, entry/invalidation/expiry rules, an 8-
parameter set (`FP-13xx`), and an explicit open-decisions register (§15) — no undefined terms, nothing
tuned to make implementation easier. **PROPOSED/UNAPPROVED**, §16 unsigned, exactly like DOC-14/DOC-24.

**Part B (`strategies.opening_drive`, new, real, research-only):** `parameters.py`, `rules.py`
(session-selection + opening-range + drive + trigger primitives — the simplest of the three strategies'
rule modules, since Opening Drive needs no swing/level price-structure primitive at all, only
`intelligence.sessions`'s existing mechanical session-open computation), and `strategy.py`
(`OpeningDriveStrategy`, DOC-25 §6–§9 implemented exactly as written). `STRATEGY_VERSION =
"0.1.0-research"`, `activation_state="research_only"` permanently — not an approval. **Deliberately not
regime-disjoint from Trend Pullback** (DOC-25 §3): both occupy `bull_trend`/`bear_trend`, adopting
`docs/17`'s own proposed compatibility table rather than inventing a competing pairing — `pipeline.
ranking`'s existing tie-break chain resolves any case where both fire, with no new pipeline code.

**Part C (bootstrap/registry wiring):** `pipeline.strategy_bootstrap` now registers all three real
strategy families and wires all three into `build_strategy_registry()`; `range_reversion` is the only
remaining `implementation_status="not_implemented"` entry. No change was needed to `eligibility.py`/
`validation.py`/`ranking.py`/`candidates.py` — re-verified, not re-assumed, by extending `tests/
test_pipeline_opportunity_engine_two_strategies.py` with a genuine three-real-candidate ranking case
(all three strategies' actual `SetupCandidate`s fed through the unchanged engine, exactly one winner).

**Test coverage**: 2 new test files (`test_strategies_opening_drive_rules.py`,
`test_strategies_opening_drive_strategy.py`, 24 tests total) plus updates to the existing strategy-
bootstrap and two/three-strategy opportunity-engine test files. Two genuine bugs were found and fixed —
both in this milestone's own new test fixtures, not in production code: a `trigger_window` boundary test
that used only one post-window candle (one candle short of the timeout with `trigger_window=1`), and a
`_evaluate()` test-local closure missing a return-type annotation mypy strict flagged. 719 `apps/core`
tests pass (28 new this milestone), full suite run twice against real Postgres with identical results.

**File-by-file**: 6 new files (`docs/25-strategy-opening-drive.md`; `strategies/opening_drive/
{parameters,rules,strategy}.py`; 2 new test files) and 8 modified (module `README.md`s for
`strategies`/`pipeline`/`strategies/opening_drive`; `strategies/opening_drive/__init__.py`,
`pipeline/strategy_bootstrap.py`, `pipeline/__init__.py`; `tests/test_pipeline_strategy_bootstrap.py`,
`tests/test_pipeline_opportunity_engine_two_strategies.py`; `docs/README.md` addenda) — see `git
status`/`git diff --stat` for the exact list.

**Every remaining blocker before live activation** (any strategy): B-01 (real vendor data), B-03
(spread), B-04/B-05 (account sizing), B-06 (regime thresholds), B-07 (§16 approval sign-off, any spec),
B-08 (Opening Drive's research half — further informed by this milestone, not resolved), B-09 (fill-
model magnitudes), B-10 (news calendar), B-11 (validation/promotion numeric gates). None resolved this
milestone; none fabricated either.

## Milestone 7 completion report

**Recovery context**: this milestone's implementation was interrupted mid-session (usage limit) after
the `marketdata.providers` package (Part B/C/D/E/F/G infrastructure — health, latency, outages,
quality, selection, synchronization, streaming, snapshots, benchmarks) had already been written, real
and complete (no `TODO`/`NotImplementedError`/placeholder bodies), but before Part A's research
document (`docs/28`, referenced by `streaming.py`'s own docstring but never authored) and any concrete
provider adapters existed to register into that infrastructure. Recovery did not restart or rewrite any
of the inherited Part B-G code — only two mechanical formatting fixes (`black`) and two import-order
fixes (`ruff`) were needed there, plus one genuine, previously-latent bug (below). Everything else
below is new work completing the milestone's remaining scope.

**Part A (provider research, `docs/28`):** live web research (not training-data recall — every claim
sourced, re-verified the same way Milestones 3/6 verified London Strategic Edge) on seven new
candidates: **OANDA** (base URL, candles endpoint, and string-encoded `DecimalNumber`/`PriceValue` wire
precision all confirmed from OANDA's own v20 API reference — the only candidate, across this milestone
or `docs/06`, whose documentation directly answers the ADR-0003 precision question), **Twelve Data**
(confirmed `XAU/USD` listing, confirmed string-encoded `/time_series` prices), **Massive.com**
(previously unrecorded finding: Polygon.io renamed to Massive.com 2025-10-30; confirmed endpoint and
ticker convention, but confirmed JSON-**number** prices — ADR-0003-unfavorable), **Finnhub** (confirmed
endpoint, but a redistributor proxying OANDA/IC Markets with unconfirmed precision and a pattern-
inferred gold symbol), **dxFeed** (real, but enterprise-sales-gated — no self-serve pricing or symbol
data published at all), **Databento** (real, transparent pricing, but confirmed gold coverage is CME
`GC`/`MGC` **futures**, not spot XAU/USD — a product-type mismatch, not a credentials gap), and
**MetaTrader 5** (real, official MetaQuotes package, but PyPI's own wheel listing confirms Windows-only
builds — an architectural mismatch with this service's containerized Linux deployment, not a
credentials gap). **Recommendation: OANDA primary, Twelve Data failover** — both resolve the wire-
precision blocker that has kept London Strategic Edge open since Milestone 3; B-01 is further informed,
not resolved (no credential exists in this environment for any of the seven).

**Boundary-only adapters** (`marketdata/adapters/oanda.py`, `.twelve_data.py`, `.massive.py`,
`.finnhub.py`) — the same "structurally present, real declared capabilities, fails closed on every
data-fetching call" pattern `london_strategic_edge.py` established, applied to the four candidates with
enough confirmed capability data to populate `AdapterCapabilities` honestly. dxFeed, Databento, and
MetaTrader 5 deliberately did **not** receive adapter modules — fabricating a `supported_resolutions`
tuple or symbol convention for dxFeed (nothing published), or an adapter that silently implied CME
futures and spot XAU/USD are interchangeable (Databento), or one that papered over an architecture-level
platform mismatch (MT5), would each have been exactly the kind of fabrication this project's
conventions prohibit — see `docs/28` §7-9 for the full reasoning per candidate.

**`marketdata/providers/bootstrap.py`** (new) assembles the default `ProviderRegistry` from all six
adapters that do exist (fixture + London Strategic Edge + the four new ones), with every
`ProviderMetadata`/`ProviderCapabilities` field sourced from `docs/06`/`docs/28` and every unconfirmed
field left `None`, and `default_provider_priorities()` encoding `docs/28` §11's OANDA-primary/Twelve-
Data-failover ranking for `providers.selection` to consume.

**A genuine bug found and fixed**: `providers.base.fetch_historical_bars_safely` is documented to
"never raise," but its `try`/`except` originally wrapped only the *call* to `adapter.
fetch_historical_bars(...)` — since every boundary-only adapter raises from inside a generator function
(a `yield` after the `raise` keeps it a generator, `docs/04` §2's `Iterator[HistoricalBar]` return
type), calling it never executes the function body at all; the exception only fires once a caller
actually iterates the result. The function's own contract was false for every boundary-only adapter
until fixed (now eagerly materializes to a `list` inside the `try`). Found by this milestone's own new
test suite, not by inspection — see `apps/core/src/aurum_core/marketdata/providers/base.py` and
`tests/test_marketdata_providers_base.py`.

**Test coverage completed**: 9 provider-package modules had no tests at all when recovery began
(`quality`, `outages`, `latency`, `benchmarks`, `snapshots`, `streaming`, `base`, `registry`, and the
new `bootstrap`) alongside the 3 modules (`health`, `selection`, `synchronization`) that already did;
all are now covered, plus a dedicated contract-test file for the four new adapters. Two more genuine
bugs surfaced while writing these tests (both in the new test code itself, not production code): a
`QuotedBar` helper that set every OHLC field to the same value, making a single-field precision-mismatch
assertion count four mismatches instead of one; and a `zip()`/`dict()` lint fix. All fixed; 691
`apps/core` tests pass (208 new this milestone), full suite run twice against real Postgres with
identical results.

**File-by-file**: 4 new adapter modules, 1 new `docs/28`, 1 new `providers/bootstrap.py`, 9 new provider
test files, 1 new adapter-contract test file, and README updates (`marketdata/README.md`,
`docs/README.md`, this file) — no migration, no import-linter contract change. See `git status`/`git
diff --stat` for the exact list.

**Every remaining blocker before live activation** (any strategy or any real market data): B-01 (real
vendor data — credentials + wire-format confirmation for whichever of OANDA/Twelve Data/London
Strategic Edge is pursued first), B-03 (spread), B-04/B-05 (account sizing), B-06 (regime thresholds),
B-07 (§16 approval sign-off), B-09 (fill-model magnitudes), B-10 (news calendar), B-11
(validation/promotion numeric gates). None resolved this milestone; none fabricated either.

## Milestone 6 completion report

**Scope delivered:**

- **Part A (real data provider activation attempt):** re-verified London Strategic Edge with actual
  live web research (not assumed stale) — confirmed real (`londonstrategicedge.com`, `lse-data` on
  PyPI and GitHub), with concrete method signatures now on record
  (`candles(symbol, timeframe, start=None, end=None, limit=None, order=None)`, `history()`, `stream()`,
  `catalog()`, a CLI). The vendor's own documentation still discloses no base URL, no response JSON
  schema, and no wire-level numeric-precision guarantee (the ADR-0003-critical unknown) — exactly as
  `docs/06` (Milestone 3) already found. **New finding this milestone**: the only confirmed commodities
  symbol example is `"GC"` (Commitment-of-Traders data), never `"XAU/USD"` — the adapter's own
  `symbol_format_example` assumption is now flagged as specifically unconfirmed, not merely "gold
  coverage in general is unconfirmed." No API key exists in this environment; creating one was not
  attempted (a real third-party account is outside what this milestone authorizes unprompted).
  `LondonStrategicEdgeAdapter.fetch_historical_bars` remains adapter-boundary-only — implementing real
  HTTP calls now would mean guessing a base URL and payload schema, which this project's own
  conventions and this milestone's instructions prohibit. **Data reconciliation** (`marketdata.
  reconciliation`, new, real, tested infrastructure) compares any two `HistoricalBar` sequences for
  duplicate timestamps, price/precision mismatches, and missing bars, and never merges a conflict —
  usable today, no live vendor access required. No real historical XAU/USD snapshot was imported
  (vendor access unavailable); none was fabricated either.
- **Part B (Failed Breakout strategy):** `docs/24-strategy-failed-breakout.md` — a full spec mirroring
  DOC-14's rigor (reference levels from previous-day/session/prior-swing highs-lows, sweep
  qualification bounded by ATR multiples, rejection, retest, a structural-close trigger, invalidation
  via re-break, duplicate/attempt-limit suppression) with no undefined terms ("liquidity grab," "strong
  rejection," etc. appear nowhere without an attached exact definition). Implemented as
  `strategies.failed_breakout` (`parameters.py` — 14 `FP-12xx` parameters; `rules.py`; `strategy.py`),
  research-only (`STRATEGY_VERSION="0.1.0-research"`, `activation_state="research_only"` permanent),
  deliberately regime-disjoint from Trend Pullback (`balanced_range`/`compression` vs.
  `bull_trend`/`bear_trend`). `pipeline.strategy_bootstrap` now registers it as `implemented`;
  `opening_drive`/`range_reversion` remain `not_implemented`, unchanged.
- **Part C (Opportunity Engine expansion):** verified, not assumed — **no code change was needed** in
  `pipeline.eligibility`/`.candidates`/`.validation`/`.ranking` to support a second strategy, because
  Milestone 5 built that engine strategy-count-agnostic from the start. `tests/test_pipeline_
  opportunity_engine_two_strategies.py` proves it by feeding real `SetupCandidate`s from both
  strategies through the unchanged engine: either strategy can win (on reward:risk, or on
  validation/health standing), same-direction and opposite-direction conflicts both resolve to exactly
  one published winner (the engine never special-cases direction), `AlwaysVetoRiskEvaluator` vetoes
  either strategy's winner identically, both-rejected correctly yields No Trade, and
  `opening_drive`/`range_reversion` remain `unavailable`. Structured evidence (`EvaluatedSetupCandidate.
  evidence_references`/`.leg_key`) and per-strategy historical similarity (`research.similarity`,
  already `strategy_id`-scoped) both already worked generically — no new fields were fabricated.
- **Part D (validation):** both strategies were run through the real, unchanged Milestone-4 validation
  machinery — pre-registered hypotheses, a real `UltronCoordinator` (`RealClock`, real `RegimeEngine`,
  real registry lookups) driven over closed candles, and `research.experiments`/`.validation` fed from
  the *observed* outcome. Both resolve identically: every cycle is `NoTradeRecorded`, confirmed
  `ineligible` at the regime check (B-06). Feasibility passes (real activity was observed); every
  trade-dependent stage reports `insufficient_evidence`; robustness reports `reject` — not a bug, but
  the mathematically correct response to zero closed trades (Monte Carlo/bootstrap over trade
  R-multiples has no defined input). Read in plain language: **insufficient evidence to draw any
  conclusion**, for both strategies, for the identical, root-cause reason (B-06).

**File-by-file**: 11 new files (`docs/24-strategy-failed-breakout.md`; `strategies/failed_breakout/
{parameters,rules,strategy}.py`; `marketdata/reconciliation.py`; 6 new test files) and 11 modified
(module `README.md`s for `marketdata`/`pipeline`/`research`/`strategies`/`strategies/failed_breakout`;
`marketdata/__init__.py`, `marketdata/adapters/london_strategic_edge.py`, `pipeline/__init__.py`,
`pipeline/strategy_bootstrap.py`, `strategies/failed_breakout/__init__.py`; `docs/06`, `docs/README.md`
addenda) — see `git status`/`git diff --stat` for the exact list.

**London Strategic Edge status**: adapter-ready, not fully active — real vendor confirmed, boundary
implemented and re-verified, blocked on undisclosed wire format/base URL and absent credentials (not on
effort or fabrication).

**Comparative behavior, Trend Pullback vs. Failed Breakout**: deliberately regime-disjoint by design
(trend-continuation vs. range-reversion) so they are not competing hypotheses about the same market
condition; both are structurally identical in every blocker that matters today — both permanently
`research_only`, both rejected by the same `RegimeEngine.classify() == "uncertain"` mechanism, both
verified end-to-end to produce zero live trades, both landing at the identical validation outcome.

**Verdict, both strategies**: **INSUFFICIENT EVIDENCE** — not REJECT (neither hypothesis was tested and
found wanting) and not CANDIDATE FOR SHADOW RESEARCH (B-06/B-01 must resolve before either strategy can
generate a single real trade to evaluate). This is the honest, current answer, not a placeholder for a
better one.

**Every remaining blocker before live activation** (any strategy): B-01 (real vendor data — credentials
+ wire-format confirmation), B-03 (spread), B-04/B-05 (account sizing), B-06 (regime thresholds), B-07
(§16 approval sign-off, either spec), B-09 (fill-model magnitudes), B-10 (news calendar), B-11
(validation/promotion numeric gates). None resolved this milestone; none fabricated either.

## Milestone 5 completion report

**Scope delivered:** a genuine multi-strategy Opportunity Engine (`pipeline.eligibility` /
`.candidates` / `.validation` / `.ranking`), a Strategy Registry (`registry.strategy_registrations` /
`.strategy_state_events`), a deterministic News Context module (`intelligence.news`), Historical
Similarity research infrastructure (`research.similarity`, deliberately not wired into live ranking),
and the first real strategy implementation — Trend Pullback (`strategies.trend_pullback`), built 1:1
from `docs/14` §5–§9 including its still-open items, and run through the Milestone 4 research pipeline
as an explicitly **research-only** hypothesis (`STRATEGY_VERSION="0.1.0-research"`,
`activation_state="research_only"` permanently for this version — never an approval of `docs/14` §16).

**Two independent fail-closed mechanisms keep Trend Pullback off live trading**, deliberately not one
relying on the other: `pipeline.eligibility` structurally refuses any strategy whose
`activation_state != "live_eligible"` whenever `clock.mode == "real"` (`NOT_LIVE_ELIGIBLE`), and —
independently — `intelligence.RegimeEngine.classify()` always returns `"uncertain"` (B-06 open), which
is outside Trend Pullback's `supported_regimes`, so a real coordinator run would reject it at the
eligibility stage even if the first gate were somehow bypassed.

**Verification, not just implementation:** the working tree inherited from the interrupted session had
real, complete logic (no `TODO`/`NotImplementedError`/stub bodies anywhere) but had never been run
through the project's own gates. Bringing it to a genuinely green `make check` surfaced and fixed:

- Formatting only (`black`) across all 25 new/changed files — no logic touched.
- Two real `mypy` bugs confined to test code: a bare `tuple` return annotation, and three `dict[str,
  object]` repository rows used with the `in` operator without a narrowing `cast`.
- A **real correctness bug**: `TrendPullbackStrategy`'s dataclass uses `slots=True`, so
  `TrendPullbackStrategy.strategy_id` accessed on the *class* (not an instance) returns the slot
  descriptor object, not `"trend_pullback"` — `test_pipeline_coordinator_multistrategy.py` was
  registering the strategy under that wrong value. Fixed by importing the module-level `STRATEGY_ID`/
  `STRATEGY_VERSION` constants instead (the pattern production code already used correctly).
- A **real test-fixture bug**: `ATR_PERIOD_FOR_LEG_QUALIFICATION` (parameters.py) is 14 — L-02's
  historical ATR-at-B check needs 14 closed candles strictly before B — but the strategy-level test
  fixtures supplied only ~9 candles total, so `identify_impulse_leg` could never evaluate L-02 for any
  candidate B and every scenario fell through to `NO_QUALIFIED_IMPULSE_LEG` regardless of its intended
  assertion. Fixed with a 14-candle flat lead-in (`_ATR_LEAD_IN` in the test file, identical to each
  scenario's own first candle so it can never itself register as a swing point) prepended ahead of
  every scenario, plus a per-test `leg_lookback` override for the one scenario whose own trailing
  filler candles independently pushed B stale beyond the default `leg_lookback` window.
- A **provable dead-code finding**, not a bug in behavior: L-03 ("no confirmed swing low between A and
  B breaks below A.low") is structurally unreachable given L-01's own definition of A ("most recent
  confirmed swing low strictly preceding B") — `start` is always the *nearest* preceding swing low, so
  no other member of the same set can ever have an index between it and B. The original test asserted
  an impossible outcome (`leg is None` for a scenario constructed to trigger it); the code was left
  exactly as DOC-14 specifies (matching this project's established precedent for `strategy.py`'s
  analogous I-02 check), documented in place, and the test rewritten to assert the real, provable
  consequence instead (a superseded earlier swing low is simply never chosen as A).
- One test's own docstring claimed a rejection reason (`REGIME_PROHIBITED`/`REGIME_NOT_SUPPORTED`)
  that the activation-state gate's earlier short-circuit (`NOT_LIVE_ELIGIBLE`) actually preempts under
  `clock.mode == "real"` — corrected to assert and document the mechanism that genuinely fires first.

No scope was added or removed to make tests pass — every fix corrected a test's own construction or
assertion against the already-correct production logic, except the one dead-code finding, where the
correct action (per established project precedent) was to document and re-target the test, not alter
already-spec-faithful code.
