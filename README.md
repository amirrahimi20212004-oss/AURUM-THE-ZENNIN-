# Project Aurum

AI-assisted XAU/USD trading-signal platform. **Current phase: Phase 1 — Repository and Tooling
Setup (docs/05), Sprint 1 Milestone 1 implemented.** Strategy/market/AI/risk logic remains gated by
the Documentation Completion Checklist (docs/05 §8) and the blocker register B-01…B-14 (docs/01 §7);
Phase 1 is walking-skeleton-only by design (DOC-05 Phase 1 rule: no placeholder logic that pretends
to work).

**Verification limitation, stated plainly:** Milestone 1 was implemented in a sandbox with no
Docker, no system package manager, and no installable PostgreSQL binary. Every check not requiring
a live database was run for real and passes; the database-dependent tests (integration, replay,
schema-grant enforcement) skip cleanly with an explicit reason rather than being falsely reported as
passing. See `apps/core/README.md` "Status" for the exact breakdown, and run `make up && make test`
(or push to CI) to execute them for real before treating Phase 1 as exit-criteria-complete.

## What this repository contains right now

- `docs/` — the approved documentation set (see `docs/README.md` for index, status, and reading order)
- `docs/adr/` — Architecture Decision Records (ADR-0001, 0002, 0004, 0006, 0007 approved; ADR-0003 open; ADR-0005, 0008 candidate — see `docs/adr/README.md`)
- `packages/contracts/` — the authoritative event-contracts package (`aurum-contracts`): canonical JSON Schema + explicitly-declared Python binding for the five Phase 1 events (`CandleClosed`, `RunCompleted`, `NoTradeRecorded`, `SystemHalted`, `SystemResumed`)
- `apps/core/` — the `aurum_core` modular monolith. Implemented: `common` (config, structured logging, Clock, event bus, identifiers, build info), `registry`, `audit`, `pipeline` (Ultron Coordinator walking skeleton: fixture `CandleClosed` -> persisted, fingerprinted `NoTradeRecorded`, full audit trail), `api` (health/readiness). `strategies`/`risk`/`intelligence`/`marketdata`/`ai_gateway`/`signals`/`learning`/`research` remain empty, docstring-only packages — see `apps/core/README.md`
- `migrations/`, `infra/docker/`, `infra/compose/`, `.github/workflows/ci.yml`, root `Makefile`, `apps/core/pyproject.toml`'s `[tool.importlinter]` — all implemented, not placeholders (see each directory's README "Status" section)
- MLflow/Prometheus/Grafana and `apps/web` are deliberately not stood up yet — no experiments, metrics, or frontend exist for them to serve (later-phase concerns)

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
`infra/compose/docker-compose.dev.yml`, and `apps/core/migrations/` (3 Alembic migrations: registry,
audit, decisions schemas + their least-privilege roles and grants). docs/05 Phase 1 exit criteria are
**not** marked complete in docs/05 itself — `make up && make test` green from a clean clone has not
been observed end-to-end in this implementation environment (see the verification-limitation note
above); that box stays unchecked until it has.
