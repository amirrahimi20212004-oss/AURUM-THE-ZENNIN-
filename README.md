# Project Aurum

AI-assisted XAU/USD trading-signal platform. **Current phase: Phase 2 — Data Foundation (docs/05),
Milestone 5 (Multi-Strategy Opportunity Engine and First Strategy Candidate) implemented.**
Strategy/AI/risk logic remains gated by the Documentation Completion Checklist (docs/05 §8) and the
blocker register B-01…B-14 (docs/01 §7); Trend Pullback (`docs/14`) now has a real implementation run
through the Milestone 4 research pipeline, but it is a **research-only hypothesis**, never an approval
of `docs/14` §16 — no real trading strategy is live-eligible, and there is still no live account
sizing, live signals, AI agents, broker execution, frontend, automatic strategy promotion, or
profitability claim anywhere in this repository.

**Verified end-to-end:** like Milestones 2–4, Milestone 5 was verified against a real, running
PostgreSQL+TimescaleDB and Redis (`make up`), with all Alembic migrations applied and the full test
suite executed for real, twice, to confirm idempotency — see `apps/core/README.md` "Status" and the
Milestone 5 completion report for the full breakdown, including what remains genuinely blocked or
infrastructure-only rather than implemented (regime thresholds B-06, strategy-spec approval B-07,
news-calendar vendor B-10).

## What this repository contains right now

- `docs/` — the approved documentation set, now including `docs/14` (Trend Pullback strategy spec, still `PROPOSED`/unapproved) alongside `docs/06`/`docs/07` (Milestone 3) and `docs/11` (Milestone 4) — see `docs/README.md` for index, status, and reading order
- `docs/adr/` — Architecture Decision Records ADR-0001–0004, 0006, 0007, 0009–0012 approved; ADR-0005 superseded by ADR-0012; ADR-0008 candidate — see `docs/adr/README.md`
- `packages/contracts/` — the authoritative event-contracts package (`aurum-contracts`): canonical JSON Schema + explicitly-declared Python binding (unchanged this milestone — no new wire events were needed)
- `apps/core/` — the `aurum_core` modular monolith. Implemented: `common`, `registry` (now including a **Strategy Registry** — `strategy_registrations`/`strategy_state_events`), `audit`, `pipeline` (Ultron Coordinator is now a genuine multi-strategy Opportunity Engine — `eligibility.py`, `candidates.py`, `validation.py`, `ranking.py`, `strategy_bootstrap.py`), `api`, `marketdata`, `intelligence` (now including `news.py` — deterministic blackout/severity interfaces — and two new real-time features, `atr`/`ema_close_1h`), `research` (now including `similarity.py` — historical-similarity infrastructure, not wired into live ranking), `strategies.framework` (unchanged), `strategies.trend_pullback` (**new**: a real, research-only DOC-14 implementation — `parameters.py`/`rules.py`/`strategy.py`), and `risk` (unchanged; still vetoes everything, B-04/B-05/DOC-09 open). `ai_gateway`/`signals`/`learning` remain empty, docstring-only packages — see `apps/core/README.md`
- `migrations/`, `infra/docker/`, `infra/compose/`, `.github/workflows/ci.yml`, root `Makefile`, `apps/core/pyproject.toml`'s `[tool.importlinter]` — all implemented, not placeholders (see each directory's README "Status" section)
- MLflow/Prometheus/Grafana and `apps/web` are deliberately not stood up yet — no experiments, metrics, or frontend exist for them to serve (later-phase concerns)

## Known blockers carried forward

- **B-01 (confirmed data vendor):** partially resolved (Milestone 3). Credential-gated facts remain unverified.
- **B-03 (spread/bid-ask availability):** open. `docs/11`'s cost model has no built-in default spread/slippage — a run must supply real values explicitly or is tagged `frictionless_diagnostic_only` and refused past feasibility by the validation pipeline.
- **B-04/B-05 (account/sizing model):** open. `risk.AlwaysVetoRiskEvaluator` vetoes every candidate unconditionally — there is no approved arithmetic to size a position with.
- **B-06 (regime thresholds):** open. `intelligence.RegimeEngine.classify` always returns `"uncertain"` — which independently keeps Trend Pullback ineligible in any real coordinator run, since `"uncertain"` is outside its `supported_regimes`.
- **B-07 (strategy specs):** partially addressed at the implementation layer this milestone — Trend Pullback (`docs/14`) is fully implemented per §5–§9 as a **research-only** hypothesis (`activation_state="research_only"`, permanent for this version) — but the blocker itself (§16 approval sign-off) remains open, and the other three strategy families (`failed_breakout`/`opening_drive`/`range_reversion`) remain unimplemented, honestly registered as `implementation_status="not_implemented"`.
- **B-09 (backtest fill model):** partially resolved. `docs/11-backtest-execution-model.md` exists — fill mechanism, ambiguity policy, and cost-model structure are decided; concrete spread/slippage magnitudes and parity tolerance remain open (need B-03 and a live/shadow run).
- **B-10 (news blackout rules):** open. `intelligence.news`'s deterministic blackout/severity interfaces are implemented, but the production default is `EMPTY_CALENDAR` — an honest absence, not a fabricated "no news" signal, since no calendar vendor is confirmed.
- **B-11 (validation/promotion numeric gates):** open. `docs/27` does not exist — `research.validation`'s pipeline structurally cannot emit a `"proceed"` verdict until it does.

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
`[tool.importlinter]` (14 contracts mirroring docs/03 §4 — unchanged this milestone; the existing
`strategies`-may-not-reach-`risk`/`ai_gateway`/`api`/`marketdata`-internals and `research`-may-not-
reach-`marketdata`/`api`/`ai_gateway` contracts already anticipated this milestone's shape, so no new
contract was required), `infra/docker/core.Dockerfile`, `infra/compose/docker-compose.dev.yml`, and
`apps/core/migrations/` (13 Alembic migrations: the 11 from Milestones 1–4, plus two this milestone —
`registry.strategy_registrations`/`strategy_state_events` and three new `decisions` tables
(`eligibility_results`/`validation_results`/`ranking_results`) — with their least-privilege roles and
grants). `make up && make check` has been run against a real Postgres+Timescale/Redis stack for this
milestone, twice, to confirm idempotency: 534 `apps/core` tests + 208 `packages/contracts` tests, both
runs identical — see the Milestone 5 completion report for the full breakdown. docs/05 Phase 1 and
Phase 2 exit-criteria checkboxes remain unchecked in docs/05 itself pending a documentation-owner
sign-off pass, not because verification is outstanding.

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
