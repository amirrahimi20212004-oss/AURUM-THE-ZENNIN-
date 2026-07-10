aurum_core — the modular monolith (FastAPI app + workers). Import rules: docs/03 §4, enforced by import-linter (`apps/core/pyproject.toml` `[tool.importlinter]` — 13 contracts, all currently kept). Schema ownership: docs/03 §3.

## Status (Sprint 1 Milestone 1 — walking skeleton)

`registry`, `audit`, and `pipeline` are implemented (see each module's own README). `CandleClosed` (fixture) -> `UltronCoordinator` -> `NoTradeRecorded` + `ReproducibilityFingerprint`, persisted, full audit trail, published on the event bus — end to end, against real PostgreSQL/TimescaleDB, no mocks. `strategies`, `risk`, `intelligence`, `marketdata`, `ai_gateway`, `signals`, `learning`, `research` remain empty, docstring-only packages — none of their subject matter exists yet (all explicitly excluded from this milestone).

**Verification limitation, stated plainly:** the sandbox this milestone was implemented in has no Docker, no system package manager, and no installable PostgreSQL binary. Every check *not* requiring a live database was run for real and passes (Black, Ruff, MyPy strict, import-linter, and 63 of 81 `apps/core` tests). The 18 tests requiring Postgres (integration, replay, schema-grant, registry, audit) were **not executed** — they skip cleanly with an explicit reason (`tests/conftest.py`) rather than failing on a raw connection error. They are designed to run in CI (`.github/workflows/ci.yml`, real `postgres`/`redis` service containers) and locally via `make up && make test`, but have not been observed passing by the implementer. Treat them as reviewed-but-unexecuted until either runs.

## Status (Sprint 1, Ticket 1 — Repository Foundation and Python Project Scaffold)

`pyproject.toml`, the `aurum_core` package tree (all module `__init__.py` files), and a minimal FastAPI app with `/health` and `/ready` endpoints exist. No trading logic, no database models, no market data, no strategies, no AI agents, no risk, no regime/feature engine, no broker connectivity — every `aurum_core` submodule beyond `common` and `api` is an empty, docstring-only package. `registry`, `audit`, and `pipeline` remain unimplemented pending later Sprint 1 tickets; `migrations/` remains empty (no database models exist yet).

### Status update (Sprint 1, Ticket 3 — Authoritative Core Event Contracts Package)

`aurum-contracts` (`../../packages/contracts`) is now a declared local dependency — the authoritative event-contract binding, consumed via `from aurum_contracts import ...`. Nothing in `aurum_core` uses it for actual decision logic yet (pipeline/event bus are later tickets); `tests/test_contracts_import.py` proves the import path works.

### Local setup

From the repository root — `make up` handles venv creation (both packages), brings up Postgres+Timescale and Redis, and applies migrations in one step:

```
make up
```

Equivalent by hand:

```
cd packages/contracts && uv venv && uv pip install -e ".[dev]"
cd ../../apps/core && uv venv && uv pip install -e ".[dev]"
cp .env.template .env   # optional; defaults work without it
docker compose -f ../../infra/compose/docker-compose.dev.yml up -d --wait db redis
alembic -c migrations/alembic.ini upgrade head
```

### Running

```
source .venv/bin/activate
aurum-core                # or: python -m aurum_core
curl http://localhost:8000/health
curl http://localhost:8000/ready
```

### Checks

From the repository root: `make check` (lint + typecheck + import-lint + test for both packages). By hand, from `apps/core/`:

```
black --check src tests migrations
ruff check src tests migrations
mypy
lint-imports
pytest
```
