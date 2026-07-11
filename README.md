# Project Aurum

AI-assisted XAU/USD trading-signal platform. **Current phase: Phase 2 — Data Foundation (docs/05),
Milestone 4 (Deterministic Backtesting, Research Validation, and Experiment Infrastructure)
implemented.** Strategy/AI/risk logic remains gated by the Documentation Completion Checklist
(docs/05 §8) and the blocker register B-01…B-14 (docs/01 §7); this milestone is
backtest-engine/research-infrastructure-only by design — no real trading strategy, live account
sizing, live signals, AI agents, broker execution, frontend, automatic strategy promotion, or
profitability claims.

**Verified end-to-end:** like Milestones 2–3, Milestone 4 was verified against a real, running
PostgreSQL+TimescaleDB and Redis (`make up`), with all Alembic migrations applied and the full test
suite executed for real, twice, to confirm idempotency — see `apps/core/README.md` "Status" and the
Milestone 4 completion report for the full breakdown, including what remains genuinely blocked or
infrastructure-only rather than implemented (regime thresholds B-06, sizing B-04/B-05, validation
gates B-11).

## What this repository contains right now

- `docs/` — the approved documentation set, now including `docs/11` (deterministic backtest execution model, Milestone 4) alongside `docs/06`/`docs/07` (Milestone 3) — see `docs/README.md` for index, status, and reading order
- `docs/adr/` — Architecture Decision Records ADR-0001–0004, 0006, 0007, 0009–0012 approved; ADR-0005 superseded by ADR-0012; ADR-0008 candidate — see `docs/adr/README.md`
- `packages/contracts/` — the authoritative event-contracts package (`aurum-contracts`): canonical JSON Schema + explicitly-declared Python binding (unchanged this milestone — no new wire events were needed; `SetupCandidate`/`TradeResult`/experiment records are module-internal types, not cross-service contracts)
- `apps/core/` — the `aurum_core` modular monolith. Implemented: `common` (now including `rng.SeededRng`), `registry`, `audit`, `pipeline` (Ultron Coordinator — strategy invocation, feature/regime consultation, and risk evaluation are now real), `api`, `marketdata`, `intelligence`, `research` (now the full backtest engine, execution simulator, metrics, walk-forward, robustness tooling, experiment registry, validation pipeline, and reports), `strategies.framework` (real; no strategy content), and `risk` (real protocol + hash-bound persistence; the one shipped evaluator vetoes everything, B-04/B-05/DOC-09 open). `ai_gateway`/`signals`/`learning` remain empty, docstring-only packages — see `apps/core/README.md`
- `migrations/`, `infra/docker/`, `infra/compose/`, `.github/workflows/ci.yml`, root `Makefile`, `apps/core/pyproject.toml`'s `[tool.importlinter]` — all implemented, not placeholders (see each directory's README "Status" section)
- MLflow/Prometheus/Grafana and `apps/web` are deliberately not stood up yet — no experiments, metrics, or frontend exist for them to serve (later-phase concerns)

## Known blockers carried forward

- **B-01 (confirmed data vendor):** partially resolved (Milestone 3). Credential-gated facts remain unverified.
- **B-03 (spread/bid-ask availability):** open. `docs/11`'s cost model has no built-in default spread/slippage — a run must supply real values explicitly or is tagged `frictionless_diagnostic_only` and refused past feasibility by the validation pipeline.
- **B-04/B-05 (account/sizing model):** open. `risk.AlwaysVetoRiskEvaluator` vetoes every candidate unconditionally — there is no approved arithmetic to size a position with.
- **B-06 (regime thresholds):** open. `intelligence.RegimeEngine.classify` always returns `"uncertain"`.
- **B-07 (strategy specs):** open. No strategy is implemented anywhere in production code.
- **B-09 (backtest fill model):** partially resolved. `docs/11-backtest-execution-model.md` now exists — fill mechanism, ambiguity policy, and cost-model structure are decided; concrete spread/slippage magnitudes and parity tolerance remain open (need B-03 and a live/shadow run).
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
`strategies`-may-not-reach-`risk` and `risk`-may-not-reach-`strategies` contracts already anticipated
the Protocol-based decoupling Milestone 4's `strategies.framework`/`risk.types` needed, so no new
contract was required), `infra/docker/core.Dockerfile`, `infra/compose/docker-compose.dev.yml`, and
`apps/core/migrations/` (11 Alembic migrations: registry, audit, decisions, registry-transformation-
versions, marketdata, registry-parameters-and-manifest-extension, intelligence, research, risk schemas,
plus two Milestone-4 extensions — `decisions.setup_candidates`/`risk_decision_refs` and
`research.experiments`/`trades`/`reports` — with their least-privilege roles and grants). `make up &&
make check` has been run against a real Postgres+Timescale/Redis stack for this milestone, twice, to
confirm idempotency — see the Milestone 4 completion report for exact pass counts. docs/05 Phase 1 and
Phase 2 exit-criteria checkboxes remain unchecked in docs/05 itself pending a documentation-owner
sign-off pass, not because verification is outstanding.
