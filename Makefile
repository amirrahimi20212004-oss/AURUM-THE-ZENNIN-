.PHONY: setup up down migrate test test-contracts test-core lint typecheck import-lint check backtest

COMPOSE = docker compose -f infra/compose/docker-compose.dev.yml

# Idempotent: creates each package's venv only if missing, then syncs
# dependencies (uv pip install is itself a fast no-op when already
# satisfied). Both `up` and `test` depend on this so "make up && make
# test" works from a genuinely clean clone (docs/05 Phase 1 exit
# criterion), not just a machine that already has venvs built.
setup:
	[ -d packages/contracts/.venv ] || uv venv --python 3.12 packages/contracts/.venv
	cd packages/contracts && uv pip install --python .venv/bin/python -e ".[dev]"
	[ -d apps/core/.venv ] || uv venv --python 3.12 apps/core/.venv
	cd apps/core && uv pip install --python .venv/bin/python -e ".[dev]"

# Brings up Postgres+Timescale and Redis (docs/00 §14), applies
# migrations, then leaves the core app to be run locally for hot-reload
# (cd apps/core && aurum-core) — see infra/compose/docker-compose.dev.yml
# for running core containerized instead.
up: setup
	$(COMPOSE) up -d --wait db redis
	$(MAKE) migrate
	@echo "db + redis up. Run the app: cd apps/core && source .venv/bin/activate && aurum-core"

down:
	$(COMPOSE) down

migrate:
	cd apps/core && \
	AURUM_MIGRATOR_DATABASE_URL=$${AURUM_MIGRATOR_DATABASE_URL:-postgresql+psycopg://postgres:postgres@localhost:5432/aurum} \
	.venv/bin/alembic -c migrations/alembic.ini upgrade head

test: setup test-contracts test-core

test-contracts:
	cd packages/contracts && .venv/bin/pytest

test-core:
	cd apps/core && .venv/bin/pytest

lint: setup
	cd packages/contracts && .venv/bin/black --check src tests && .venv/bin/ruff check src tests
	cd apps/core && .venv/bin/black --check src tests && .venv/bin/ruff check src tests

typecheck: setup
	cd packages/contracts && .venv/bin/mypy
	cd apps/core && .venv/bin/mypy

import-lint: setup
	cd apps/core && .venv/bin/lint-imports

check: lint typecheck import-lint test

# docs/00 §14 documents this as a standard entry point. Not implemented:
# the event-driven backtester is a Phase 3/4 deliverable (docs/05) that
# does not exist yet. Fails loudly rather than silently doing nothing or
# pretending to run a backtest that isn't built.
backtest:
	@echo "make backtest is not implemented yet: the event-driven backtester" >&2
	@echo "arrives docs/05 Phase 3/4, which is out of Milestone 1's scope." >&2
	@exit 1
