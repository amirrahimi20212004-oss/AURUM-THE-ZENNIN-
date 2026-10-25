.PHONY: setup up down migrate test test-contracts test-core lint typecheck import-lint check backtest import-market-data video-setup video-check video-build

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

# Milestone 23 deliverable 9: the "real-data readiness command". Every
# argument that could be silently guessed (asset class, source origin)
# is required, not defaulted — see scripts/import_market_data.py's own
# module docstring for the full argument list and dry-run semantics.
# Example:
#   make import-market-data FILE=apps/core/tests/support/sample_datasets/xauusd_5m_sample.csv \
#     PROVIDER=sample INSTRUMENT="XAU/USD" ASSET_CLASS=metal TIMEFRAME=5m \
#     SOURCE_ORIGIN=sample SOURCE_DATASET_ID=demo-xauusd-5m SOURCE_REVISION=rev-1
SOURCE_DATASET_ID ?= $(notdir $(FILE))
SOURCE_REVISION ?= rev-1
import-market-data: setup
	@if [ -z "$(FILE)" ] || [ -z "$(PROVIDER)" ] || [ -z "$(INSTRUMENT)" ] || [ -z "$(TIMEFRAME)" ] || [ -z "$(ASSET_CLASS)" ] || [ -z "$(SOURCE_ORIGIN)" ]; then \
		echo "Usage: make import-market-data FILE=... PROVIDER=... INSTRUMENT=... TIMEFRAME=... ASSET_CLASS=... SOURCE_ORIGIN=... [SOURCE_DATASET_ID=...] [SOURCE_REVISION=...] [DRY_RUN=1]" >&2; \
		exit 2; \
	fi
	cd apps/core && .venv/bin/python scripts/import_market_data.py \
		--file "$(abspath $(FILE))" \
		--provider "$(PROVIDER)" \
		--instrument "$(INSTRUMENT)" \
		--timeframe "$(TIMEFRAME)" \
		--asset-class "$(ASSET_CLASS)" \
		--source-origin "$(SOURCE_ORIGIN)" \
		--source-dataset-id "$(SOURCE_DATASET_ID)" \
		--source-revision "$(SOURCE_REVISION)" \
		$(if $(DRY_RUN),--dry-run,)

# docs/00 §14 documents this as a standard entry point. Not implemented:
# the event-driven backtester is a Phase 3/4 deliverable (docs/05) that
# does not exist yet. Fails loudly rather than silently doing nothing or
# pretending to run a backtest that isn't built.
backtest:
	@echo "make backtest is not implemented yet: the event-driven backtester" >&2
	@echo "arrives docs/05 Phase 3/4, which is out of Milestone 1's scope." >&2
	@exit 1

# The research-to-video engine (apps/video). Separate venv, separate gates:
# it imports nothing from apps/core and reads evidence only at pinned commits.
video-setup:
	[ -d apps/video/.venv ] || uv venv --python 3.12 apps/video/.venv
	cd apps/video && uv pip install --python .venv/bin/python -e ".[dev]"

video-check: video-setup
	cd apps/video && .venv/bin/black --check src tests && .venv/bin/ruff check src tests && .venv/bin/mypy && .venv/bin/pytest

# Usage: make video-build EXP=P812 [VARIANT=standard] [NARRATION=auto]
video-build: video-setup
	cd apps/video && .venv/bin/python -m aurum_video build $(EXP) --variant $(or $(VARIANT),standard) --narration $(or $(NARRATION),auto) --qa
