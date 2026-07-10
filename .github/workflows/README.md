CI arrives in Phase 1: lint, mypy --strict, import-linter (docs/03 §4 matrix), unit, integration, look-ahead audit, schema-grant audit. A pipeline that fakes green is worse than none — do not add placeholder workflows.

## Status (Sprint 1 Milestone 1)

`ci.yml` implemented: two jobs, `contracts` (black/ruff/mypy/pytest for `packages/contracts` — fully self-contained, no external services) and `core` (black/ruff/mypy/import-linter/alembic migrate/pytest for `apps/core`, against real `postgres`/`redis` GitHub Actions service containers — not mocked). Look-ahead audit is not included: T-LOOKAHEAD has no subject yet (MarketView is a Phase 3 deliverable; nothing in this milestone constructs multi-candle lookback access for a look-ahead test to exercise).
