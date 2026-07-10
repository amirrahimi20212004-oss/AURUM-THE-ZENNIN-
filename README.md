# Project Aurum

AI-assisted XAU/USD trading-signal platform. **Current phase: Phase 0 — Documentation (DOC-05).**
No production code exists yet, deliberately: implementation is gated by the Documentation
Completion Checklist (docs/05 §8) and the blocker register B-01…B-14 (docs/01 §7).

## What this repository contains right now

- `docs/` — the approved documentation set (see `docs/README.md` for index, status, and reading order)
- `docs/adr/` — pending Architecture Decision Records (none approved yet)
- Module skeleton directories with README ownership notes — **structure only, no implementations,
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

Build tooling (Makefile, CI workflows, pyproject) arrives in Phase 1 — Repository and tooling
setup — and must satisfy docs/05 Phase 1 exit criteria from its first commit.
