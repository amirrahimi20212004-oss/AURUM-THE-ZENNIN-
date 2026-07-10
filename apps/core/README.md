aurum_core — the modular monolith (FastAPI app + workers). Import rules: docs/03 §4 (enforced by import-linter, not yet wired — Sprint 1 Ticket 1 covers scaffold only). Schema ownership: docs/03 §3.

## Status (Sprint 1, Ticket 1 — Repository Foundation and Python Project Scaffold)

`pyproject.toml`, the `aurum_core` package tree (all module `__init__.py` files), and a minimal FastAPI app with `/health` and `/ready` endpoints exist. No trading logic, no database models, no market data, no strategies, no AI agents, no risk, no regime/feature engine, no broker connectivity — every `aurum_core` submodule beyond `common` and `api` is an empty, docstring-only package. `registry`, `audit`, and `pipeline` remain unimplemented pending later Sprint 1 tickets; `migrations/` remains empty (no database models exist yet).

### Status update (Sprint 1, Ticket 3 — Authoritative Core Event Contracts Package)

`aurum-contracts` (`../../packages/contracts`) is now a declared local dependency — the authoritative event-contract binding, consumed via `from aurum_contracts import ...`. Nothing in `aurum_core` uses it for actual decision logic yet (pipeline/event bus are later tickets); `tests/test_contracts_import.py` proves the import path works.

### Local setup

```
cd packages/contracts && uv venv && uv pip install -e ".[dev]"   # build aurum-contracts first
cd ../../apps/core
uv venv
uv pip install -e ".[dev]"
cp .env.template .env   # optional; defaults work without it
```

### Running

```
source .venv/bin/activate
aurum-core                # or: python -m aurum_core
curl http://localhost:8000/health
curl http://localhost:8000/ready
```

### Checks

```
black --check src tests
ruff check src tests
mypy
pytest
```
