registry — immutable strategy/config/risk-profile/feature versions, snapshot manifests, promotion states. Insert-only (P-06). Owns schemas: registry.

## Status (Sprint 1 Milestone 1)

Implemented: `configuration_versions` and `dataset_snapshot_manifests` tables only — the two categories with anything real to version before strategies/risk/features exist (all excluded from this milestone). `models.py` (SQLAlchemy), `db.py` (own engine, `aurum_registry` role — INSERT/SELECT only, no other schema), `repository.py` (idempotent seeding: `ensure_phase1_empty_configuration_version`, `ensure_dataset_snapshot_manifest`). Public interface: import from `aurum_core.registry`, never `.models`/`.db`/`.repository` directly (enforced by import-linter, `apps/core/pyproject.toml` `[tool.importlinter]`).
