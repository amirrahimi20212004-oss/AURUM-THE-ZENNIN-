# Project Aurum

AI-assisted XAU/USD trading-signal platform. **Current phase: Phase 2 — Data Foundation (docs/05),
Milestone 3 (Deterministic Analytics, Feature Engine Foundation, and Market Regime Research
Infrastructure) implemented.** Strategy/AI/risk logic remains gated by the Documentation Completion
Checklist (docs/05 §8) and the blocker register B-01…B-14 (docs/01 §7); this milestone is
feature-engine/regime-infrastructure-only by design — no trading strategies, entry/exit rules, risk
sizing, live signals, AI agents, broker execution, frontend, profitability scoring, or operational
regime classification.

**Verified end-to-end:** like Milestone 2, Milestone 3 was verified against a real, running
PostgreSQL+TimescaleDB and Redis (`make up`), with all Alembic migrations applied and the full test
suite executed for real — see `apps/core/README.md` "Status" and the Milestone 3 completion report for
the full breakdown, including what remains genuinely blocked or infrastructure-only rather than
implemented (regime thresholds, B-06).

## What this repository contains right now

- `docs/` — the approved documentation set, now including `docs/06` (market-data vendor decision) and `docs/07` (sessions/time) — see `docs/README.md` for index, status, and reading order
- `docs/adr/` — Architecture Decision Records ADR-0001–0004, 0006, 0007, 0009–0012 approved; ADR-0005 superseded by ADR-0012; ADR-0008 candidate — see `docs/adr/README.md`
- `packages/contracts/` — the authoritative event-contracts package (`aurum-contracts`): canonical JSON Schema + explicitly-declared Python binding, now including `DecimalValue` (ADR-0010), `FeatureVector`, `RegimeRecord`, and `RegimeUpdated` (Milestone 3)
- `apps/core/` — the `aurum_core` modular monolith. Implemented: `common`, `registry` (now including the unified `FP-xx` parameter registry, ADR-0012), `audit`, `pipeline` (Ultron Coordinator walking skeleton), `api`, `marketdata` (Milestone 2), and now `intelligence` (versioned feature engine — DOC-18 — and regime research infrastructure — DOC-17, non-operational — see `apps/core/src/aurum_core/intelligence/README.md`) and `research` (hypothesis registration + dataset snapshots, see `apps/core/src/aurum_core/research/README.md`). `strategies`/`risk`/`ai_gateway`/`signals`/`learning` remain empty, docstring-only packages — see `apps/core/README.md`
- `migrations/`, `infra/docker/`, `infra/compose/`, `.github/workflows/ci.yml`, root `Makefile`, `apps/core/pyproject.toml`'s `[tool.importlinter]` — all implemented, not placeholders (see each directory's README "Status" section)
- MLflow/Prometheus/Grafana and `apps/web` are deliberately not stood up yet — no experiments, metrics, or frontend exist for them to serve (later-phase concerns)

## Known blockers carried forward

- **B-01 (confirmed data vendor):** partially resolved. `docs/06-market-data-vendor-decision.md` now exists, evaluating the real "London Strategic Edge" vendor against public documentation only — credential-gated facts (exact endpoints, numeric precision, rate limits) remain unverified; see its §8 for the explicit acceptance steps still required. PD-08 (the unrelated trading-bias concept) remains untouched — nothing depends on it.
- **B-06 (regime thresholds):** open. `intelligence.RegimeEngine.classify` always returns `"uncertain"` — there is no condition-evaluation logic in the engine at all, not merely a disabled one, so Tier A/Tier B regimes are structurally unreachable until this resolves.
- **B-08 (sessions/DST):** partially resolved. `docs/07-sessions-and-time.md` now exists and `intelligence.sessions` implements it mechanically (London/NY/Asian windows, overlap, weekend closure, daily-candle boundary). The Opening Drive research question (part of B-08's original scope) remains explicitly unresolved — docs/07 §11.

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
`[tool.importlinter]` (14 contracts mirroring docs/03 §4, up from 13 — one existing contract's
`forbidden_modules` list was extended so `marketdata` explicitly may not reach `intelligence`, and one
new direct-imports-only contract was added so `research` may not bypass `intelligence` to reach
`marketdata` directly, while still legitimately reaching it transitively through `intelligence` —
gaps discovered while building `intelligence`/`research`), `infra/docker/core.Dockerfile`,
`infra/compose/docker-compose.dev.yml`, and
`apps/core/migrations/` (8 Alembic migrations: registry, audit, decisions, registry-transformation-
versions, marketdata, registry-parameters-and-manifest-extension, intelligence, and research schemas +
their least-privilege roles and grants). `make up && make check` has been run against a real
Postgres+Timescale/Redis stack for this milestone, twice, to confirm idempotency — see the Milestone 3
completion report for exact pass counts. docs/05 Phase 1 and Phase 2 exit-criteria checkboxes remain
unchecked in docs/05 itself pending a documentation-owner sign-off pass, not because verification is
outstanding.
