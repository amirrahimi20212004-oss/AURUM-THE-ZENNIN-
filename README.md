# Project Aurum

AI-assisted XAU/USD trading-signal platform. **Current phase: Phase 2 — Data Foundation (docs/05),
Milestone 2 (XAU/USD Market Data Foundation and Deterministic Replay) implemented.** Strategy/AI/risk
logic remains gated by the Documentation Completion Checklist (docs/05 §8) and the blocker register
B-01…B-14 (docs/01 §7); this milestone is market-data/replay-only by design — no strategies, feature
engine, regime engine, risk engine, signal scoring, AI agents, frontend, or broker execution.

**Verified end-to-end:** unlike Milestone 1 (implemented in a sandbox with no Docker), Milestone 2
was verified against a real, running PostgreSQL+TimescaleDB and Redis (`make up`), with all Alembic
migrations applied and the full test suite (unit, integration, replay, look-ahead, lineage,
schema-grant) executed for real — see `apps/core/README.md` "Status" and the Milestone 2 completion
report for the full breakdown, including what remains genuinely blocked (vendor access, session
definitions) rather than implemented.

## What this repository contains right now

- `docs/` — the approved documentation set (see `docs/README.md` for index, status, and reading order)
- `docs/adr/` — Architecture Decision Records (ADR-0001–0004, 0006, 0007 approved; ADR-0005, 0008 candidate; ADR-0009 proposed — see `docs/adr/README.md`)
- `packages/contracts/` — the authoritative event-contracts package (`aurum-contracts`): canonical JSON Schema + explicitly-declared Python binding for six events (the five Phase 1 events plus `DataQualityChanged`, added Milestone 2)
- `apps/core/` — the `aurum_core` modular monolith. Implemented: `common` (config, structured logging, Clock incl. `SimulatedClock`, event bus, identifiers, build info), `registry` (versions + Milestone 2's `transformation_versions`), `audit`, `pipeline` (Ultron Coordinator walking skeleton), `api` (health/readiness), and now `marketdata` (vendor adapters, idempotent historical ingestion, L0/L1/L2 layers, integrity checks, `MarketView`, deterministic replay — see `apps/core/src/aurum_core/marketdata/README.md`). `strategies`/`risk`/`intelligence`/`ai_gateway`/`signals`/`learning`/`research` remain empty, docstring-only packages — see `apps/core/README.md`
- `migrations/`, `infra/docker/`, `infra/compose/`, `.github/workflows/ci.yml`, root `Makefile`, `apps/core/pyproject.toml`'s `[tool.importlinter]` — all implemented, not placeholders (see each directory's README "Status" section)
- MLflow/Prometheus/Grafana and `apps/web` are deliberately not stood up yet — no experiments, metrics, or frontend exist for them to serve (later-phase concerns)

## Known blockers carried forward

- **B-01 (confirmed data vendor):** unresolved. `docs/06-vendor-decision-record.md` does not exist. PD-08 (docs/01) explicitly states nothing may depend on "London Strategic Edge." `marketdata`'s `LondonStrategicEdgeAdapter` is an adapter-boundary stub only — see its module docstring for the exact technical blocker (undocumented endpoints, unverified numeric precision).
- **B-08 (sessions/DST):** unresolved. `docs/07-sessions-and-time.md` does not exist. No session/calendar/DST logic exists anywhere in `marketdata`.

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
`[tool.importlinter]` (13 contracts mirroring docs/03 §4, all currently kept), `infra/docker/core.Dockerfile`,
`infra/compose/docker-compose.dev.yml`, and `apps/core/migrations/` (5 Alembic migrations: registry,
audit, decisions, registry-transformation-versions, and marketdata schemas + their least-privilege
roles and grants). `make up && make test` has been run against a real Postgres+Timescale/Redis stack
for this milestone — see the Milestone 2 completion report for exact pass counts. docs/05 Phase 1 and
Phase 2 exit-criteria checkboxes remain unchecked in docs/05 itself pending a documentation-owner
sign-off pass, not because verification is outstanding.
