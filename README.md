# Project Aurum

AI-assisted XAU/USD trading-signal platform. **Current phase: Phase 1 — Repository and Tooling
Setup (docs/05), Sprint 1 Ticket 1 complete.** Strategy/market/AI/risk logic remains gated by the
Documentation Completion Checklist (docs/05 §8) and the blocker register B-01…B-14 (docs/01 §7);
Phase 1 is scaffold-only by design (DOC-05 Phase 1 rule: no placeholder logic that pretends to work).

## What this repository contains right now

- `docs/` — the approved documentation set (see `docs/README.md` for index, status, and reading order)
- `docs/adr/` — Architecture Decision Records (ADR-0001, 0002, 0004 approved; ADR-0003 open; ADR-0005 candidate — see `docs/adr/README.md`)
- `apps/core/` — a working Python package (`aurum_core`): `pyproject.toml`, env-driven config, structured JSON logging, and a FastAPI app exposing `/health` and `/ready`. Every submodule beyond `common`/`api` is still an empty, docstring-only package — see `apps/core/README.md`
- Remaining module skeleton directories with README ownership notes — **structure only, no implementations,
  no placeholders that pretend to work** (DOC-05 Phase 1 rule)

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

`apps/core/pyproject.toml` now exists (Sprint 1 Ticket 1). Remaining build tooling — Makefile, CI
workflows, import-linter config, Docker/Compose, Alembic migrations, `packages/contracts` schemas —
arrives in later Sprint 1 tickets and must satisfy docs/05 Phase 1 exit criteria before Phase 1 is
declared complete.
