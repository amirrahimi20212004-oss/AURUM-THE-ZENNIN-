# Project Aurum

AI-assisted XAU/USD trading-signal platform. **Current phase: Phase 2 — Data Foundation (docs/05),
Milestone 10 (Deterministic Risk Engine, Position Sizing, and Account Protection) implemented.**
Strategy/AI/risk logic remains gated by the Documentation Completion Checklist (docs/05 §8) and the
blocker register B-01…B-14 (docs/01 §7); Trend Pullback (`docs/14`), Failed Breakout (`docs/24`, Milestone
6), and Opening Drive (`docs/25`, Milestone 8) all have real implementations run through the Milestone 4
research pipeline, `intelligence.RegimeEngine` (Milestone 9) genuinely classifies market state, and — new
this milestone — `risk.DeterministicRiskEvaluator` genuinely sizes and vetoes candidates by real,
documented arithmetic instead of `risk.AlwaysVetoRiskEvaluator`'s unconditional veto. All three strategies
remain **research-only hypotheses**, never an approval of any spec's own §16 — no real trading strategy is
live-eligible, every market-data provider (London Strategic Edge plus six Milestone 7 research
candidates) remains adapter-boundary-only (no credentials, and for most, no published wire format
either), the new risk evaluator is **research-scoped only, never wired into any live/default code path**
(every account/instrument fact it consumes is synthetic, `docs/08`), and there is still no live account
sizing decision, live signals, AI agents, broker execution, frontend, automatic strategy promotion, or
profitability claim anywhere in this repository.

**Verified end-to-end:** like Milestones 2–9, Milestone 10 was verified against a real, running
PostgreSQL+TimescaleDB and Redis (`make up`), with all Alembic migrations applied (one new migration,
`0014`, additive-only columns on `risk.risk_decisions`) and the full test suite executed for real, twice,
to confirm idempotency — see `apps/core/README.md` "Status" and the Milestone 10 completion report for the
full breakdown, including what remains genuinely blocked or infrastructure-only rather than implemented
(real broker/account facts B-04/B-05, live wiring, spread data B-03).

## What this repository contains right now

- `docs/` — the approved documentation set, now including `docs/08` (Broker and Account Model, new this milestone) and `docs/09` (Risk Rules and Deterministic Sizing, new this milestone) alongside `docs/10` (Milestone 9), `docs/25` (Milestone 8), `docs/28` (Milestone 7), `docs/24` (Milestone 6), `docs/14` (Milestone 5), `docs/06`/`docs/07` (Milestone 3), and `docs/11` (Milestone 4) — see `docs/README.md` for index, status, and reading order
- `docs/adr/` — Architecture Decision Records ADR-0001–0004, 0006, 0007, 0009–0012 approved; ADR-0005 superseded by ADR-0012; ADR-0008 candidate — see `docs/adr/README.md`
- `packages/contracts/` — the authoritative event-contracts package (`aurum-contracts`): canonical JSON Schema + explicitly-declared Python binding (unchanged this milestone — no new wire events were needed)
- `apps/core/` — the `aurum_core` modular monolith. Implemented: `common`, `registry` (unchanged — reused as-is for RSK-xx parameter registration), `audit`, `pipeline` (unchanged — `risk_evaluator` remains caller-injected, default stays `AlwaysVetoRiskEvaluator`), `api`, `marketdata` (unchanged), `intelligence` (unchanged), `research` (**`risk_reporting.py` new**: `RiskDecisionRecorder`/`compute_risk_run_metrics`, docs/09 Part I parity outputs), `strategies.framework`/`.trend_pullback`/`.failed_breakout`/`.opening_drive` (unchanged), and `risk` (**substantially extended**: `account.py`/`profile.py`/`sizing.py`/`evaluator.py`/`reasons.py` new; `decisions.py`/`identity.py`/`models.py`/`repository.py`/`__init__.py` extended — `AlwaysVetoRiskEvaluator` itself is unchanged and remains the only evaluator any live/default code path uses). `ai_gateway`/`signals`/`learning` remain empty, docstring-only packages — see `apps/core/README.md`
- `migrations/`, `infra/docker/`, `infra/compose/`, `.github/workflows/ci.yml`, root `Makefile`, `apps/core/pyproject.toml`'s `[tool.importlinter]` — all implemented, not placeholders; one new migration this milestone (`0014_risk_decisions_sizing_detail.py`, additive-only columns, same schema/role/grants as `0009`) — see each directory's README "Status" section
- MLflow/Prometheus/Grafana and `apps/web` are deliberately not stood up yet — no experiments, metrics, or frontend exist for them to serve (later-phase concerns)

## Known blockers carried forward

- **B-01 (confirmed data vendor):** unchanged this milestone. OANDA is recommended primary and Twelve Data recommended failover — the only two whose own documentation confirms string-encoded, never-float wire prices — but no credential exists in this environment for any of the seven researched providers (`docs/28`), so none is live-integrated.
- **B-03 (spread/bid-ask availability):** open. `docs/11`'s cost model (and its `docs/09` Part E `risk.account.CostAssumptions` mirror, this milestone) has no built-in default spread/slippage — a run must supply real values explicitly or is tagged `frictionless_diagnostic_only` and refused past feasibility by the validation pipeline.
- **B-04 (broker contract specifications):** further resolved, not closed. `docs/09`'s sizing arithmetic (§5) is real and complete, but every `InstrumentMetadata` fact it consumes (contract size, tick size, size limits, margin rate) is a labelled `[RESEARCH DEFAULT — SYNTHETIC, NOT A CONFIRMED BROKER FACT]` value (`docs/08` §4.1) — no real broker has been contacted.
- **B-05 (account and sizing model):** further resolved, not closed. `risk.DeterministicRiskEvaluator` is a real, deterministic, fully-specified sizing/veto engine (`docs/09`) — no longer merely "blocked, unbuilt" — but it runs only against a synthetic `$100,000` nominal `AccountState` (`docs/08` §3.1); no decision on real account type/currency/size has been made, and `risk.AlwaysVetoRiskEvaluator` remains the only evaluator any live/default code path actually uses.
- **B-06 (regime thresholds):** unchanged this milestone (Milestone 9's status stands: activated, not validated).
- **B-07 (strategy specs):** unchanged this milestone. 3 of 4 strategy specs exist and are implemented as **research-only** hypotheses; the blocker itself (§16 approval sign-off) remains open.
- **B-08 (Opening Drive session definition):** unchanged this milestone.
- **B-09 (backtest fill model):** unchanged this milestone.
- **B-10 (news blackout rules):** open. Unchanged.
- **B-11 (validation/promotion numeric gates):** open. Unchanged.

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
`[tool.importlinter]` (14 contracts mirroring docs/03 §4 — unchanged this milestone; `research`'s new
`risk_reporting.py` imports `risk` directly, already an existing allowance `research.execution`/
`.backtest` use), `infra/docker/core.Dockerfile`, `infra/compose/docker-compose.dev.yml`, and
`apps/core/migrations/` (14 Alembic migrations — one new this milestone, `0014`, additive-only columns on
`risk.risk_decisions`). `make up && make check` has been run against a real Postgres+Timescale/Redis stack
for this milestone, twice, to confirm idempotency: 836 `apps/core` tests (78 new this milestone) + 208
`packages/contracts` tests (unchanged — `packages/contracts` was not touched), both runs identical — see
the Milestone 10 completion report for the full breakdown. docs/05 Phase 1 and Phase 2 exit-criteria
checkboxes remain unchecked in docs/05 itself pending a documentation-owner sign-off pass, not because
verification is outstanding.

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
