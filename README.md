# Project Aurum

AI-assisted XAU/USD trading-signal platform. **Current phase: Phase 2 — Data Foundation (docs/05),
Milestone 6 (Real Data Provider Activation, Failed Breakout Strategy, and Expanded Opportunity
Selection) implemented.** Strategy/AI/risk logic remains gated by the Documentation Completion
Checklist (docs/05 §8) and the blocker register B-01…B-14 (docs/01 §7); Trend Pullback (`docs/14`) and
Failed Breakout (`docs/24`, new this milestone) both now have real implementations run through the
Milestone 4 research pipeline, but both are **research-only hypotheses**, never an approval of either
spec's own §16 — no real trading strategy is live-eligible, the London Strategic Edge market-data
adapter remains boundary-only (real vendor, but no credentials and no published wire format), and there
is still no live account sizing, live signals, AI agents, broker execution, frontend, automatic
strategy promotion, or profitability claim anywhere in this repository.

**Verified end-to-end:** like Milestones 2–5, Milestone 6 was verified against a real, running
PostgreSQL+TimescaleDB and Redis (`make up`), with all Alembic migrations applied (no new migration
was needed this milestone) and the full test suite executed for real, twice, to confirm idempotency —
see `apps/core/README.md` "Status" and the Milestone 6 completion report for the full breakdown,
including what remains genuinely blocked or infrastructure-only rather than implemented (real vendor
data B-01, regime thresholds B-06, strategy-spec approval B-07).

## What this repository contains right now

- `docs/` — the approved documentation set, now including `docs/24` (Failed Breakout strategy spec, new this milestone, `PROPOSED`/unapproved) alongside `docs/14` (Milestone 5), `docs/06`/`docs/07` (Milestone 3), and `docs/11` (Milestone 4) — see `docs/README.md` for index, status, and reading order
- `docs/adr/` — Architecture Decision Records ADR-0001–0004, 0006, 0007, 0009–0012 approved; ADR-0005 superseded by ADR-0012; ADR-0008 candidate — see `docs/adr/README.md`
- `packages/contracts/` — the authoritative event-contracts package (`aurum-contracts`): canonical JSON Schema + explicitly-declared Python binding (unchanged this milestone — no new wire events were needed)
- `apps/core/` — the `aurum_core` modular monolith. Implemented: `common`, `registry` (Strategy Registry now carries two implemented strategy families), `audit`, `pipeline` (Opportunity Engine unchanged in code — `eligibility.py`/`.candidates`/`.validation`/`.ranking` needed no modification to support a second strategy; `strategy_bootstrap.py` now registers both), `api`, `marketdata` (now including `reconciliation.py` — cross-source `HistoricalBar` comparison, new this milestone), `intelligence` (unchanged this milestone), `research` (unchanged in code; both real strategies run through its unchanged validation pipeline), `strategies.framework` (unchanged), `strategies.trend_pullback` (unchanged, Milestone 5), `strategies.failed_breakout` (**new**: a real, research-only DOC-24 implementation — `parameters.py`/`rules.py`/`strategy.py`), and `risk` (unchanged; still vetoes everything, B-04/B-05/DOC-09 open). `ai_gateway`/`signals`/`learning` remain empty, docstring-only packages — see `apps/core/README.md`
- `migrations/`, `infra/docker/`, `infra/compose/`, `.github/workflows/ci.yml`, root `Makefile`, `apps/core/pyproject.toml`'s `[tool.importlinter]` — all implemented, not placeholders; no new migration or import-linter contract was needed this milestone (see each directory's README "Status" section)
- MLflow/Prometheus/Grafana and `apps/web` are deliberately not stood up yet — no experiments, metrics, or frontend exist for them to serve (later-phase concerns)

## Known blockers carried forward

- **B-01 (confirmed data vendor):** partially resolved (Milestone 3), re-verified for real this milestone with the same result — London Strategic Edge is confirmed real (live web research: `londonstrategicedge.com`, `lse-data` on PyPI/GitHub), but base URL, response JSON schema, wire-level numeric precision, and XAU/USD-specific symbol/coverage all remain unpublished; no API key exists in this environment.
- **B-03 (spread/bid-ask availability):** open. `docs/11`'s cost model has no built-in default spread/slippage — a run must supply real values explicitly or is tagged `frictionless_diagnostic_only` and refused past feasibility by the validation pipeline. `marketdata.reconciliation` (new) does not reconcile spread either — `HistoricalBar` has no bid/ask field yet.
- **B-04/B-05 (account/sizing model):** open. `risk.AlwaysVetoRiskEvaluator` vetoes every candidate unconditionally — there is no approved arithmetic to size a position with.
- **B-06 (regime thresholds):** open. `intelligence.RegimeEngine.classify` always returns `"uncertain"` — independently keeping *both* Trend Pullback and Failed Breakout ineligible in any real coordinator run, verified end-to-end this milestone (not just asserted): a real `UltronCoordinator` run for either strategy resolves every cycle to `NoTradeRecorded`, confirmed `ineligible` at the regime check.
- **B-07 (strategy specs):** partially addressed at the implementation layer — Trend Pullback (`docs/14`, Milestone 5) and Failed Breakout (`docs/24`, this milestone) are both fully implemented per their own §5–§9 as **research-only** hypotheses (`activation_state="research_only"`, permanent for these versions) — but the blocker itself (§16 approval sign-off, for either spec) remains open, and `opening_drive`/`range_reversion` remain unimplemented, honestly registered as `implementation_status="not_implemented"`.
- **B-09 (backtest fill model):** partially resolved. `docs/11-backtest-execution-model.md` exists — fill mechanism, ambiguity policy, and cost-model structure are decided; concrete spread/slippage magnitudes and parity tolerance remain open (need B-03 and a live/shadow run).
- **B-10 (news blackout rules):** open. `intelligence.news`'s deterministic blackout/severity interfaces are implemented (Milestone 5), but the production default is `EMPTY_CALENDAR` — an honest absence, not a fabricated "no news" signal, since no calendar vendor is confirmed. Neither strategy registers a `required_news_context`.
- **B-11 (validation/promotion numeric gates):** open. `docs/27` does not exist — `research.validation`'s pipeline structurally cannot emit a `"proceed"` verdict until it does; verified this milestone by actually running both strategies through it (see the Milestone 6 completion report).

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
`import-lint`, `check`), `.github/workflows/ci.yml`, `apps/core/pyproject.toml`'s
`[tool.importlinter]` (14 contracts mirroring docs/03 §4 — unchanged this milestone; `strategies`'s
existing contracts already permit reaching `intelligence` — used this milestone for
`strategies.failed_breakout`'s session-window computation — so no new contract was required),
`infra/docker/core.Dockerfile`, `infra/compose/docker-compose.dev.yml`, and `apps/core/migrations/`
(13 Alembic migrations, unchanged from Milestone 5 — Failed Breakout's registry/parameter rows reuse
the existing `strategy_registrations`/`strategy_state_events`/`parameters` tables; no schema change was
needed). `make up && make check` has been run against a real Postgres+Timescale/Redis stack for this
milestone, twice, to confirm idempotency: 583 `apps/core` tests + 208 `packages/contracts` tests, both
runs identical — see the Milestone 6 completion report for the full breakdown. docs/05 Phase 1 and
Phase 2 exit-criteria checkboxes remain unchecked in docs/05 itself pending a documentation-owner
sign-off pass, not because verification is outstanding.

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
