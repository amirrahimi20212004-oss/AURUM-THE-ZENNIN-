registry — immutable strategy/config/risk-profile/feature versions, snapshot manifests, promotion states. Insert-only (P-06). Owns schemas: registry.

## Status (Sprint 1 Milestone 1)

Implemented: `configuration_versions` and `dataset_snapshot_manifests` tables only — the two categories with anything real to version before strategies/risk/features exist (all excluded from this milestone). `models.py` (SQLAlchemy), `db.py` (own engine, `aurum_registry` role — INSERT/SELECT only, no other schema), `repository.py` (idempotent seeding: `ensure_phase1_empty_configuration_version`, `ensure_dataset_snapshot_manifest`). Public interface: import from `aurum_core.registry`, never `.models`/`.db`/`.repository` directly (enforced by import-linter, `apps/core/pyproject.toml` `[tool.importlinter]`).

## Status (Milestone 5 — Multi-Strategy Opportunity Engine and First Strategy Candidate)

Added the **Strategy Registry**: `strategy_registrations` (immutable catalogue entry — `strategy_id`/`version`/`implementation_status`/`supported_regimes`/`prohibited_regimes`/`supported_sessions`/`required_features`/`required_market_context`/`required_news_context`) and `strategy_state_events` (append-only operational-status log — `validation_status`/`research_status`/`health_state`/`activation_state`, the same "state changes are new event rows, never a mutation" convention `HypothesisStatusEvent` established in Milestone 4). `register_strategy`/`record_strategy_state_event`/`get_strategy`/`get_latest_strategy_state`/`list_strategies` — all idempotent/insert-only, all validated against a fixed enum set (invalid values raise, never silently coerced). `pipeline.strategy_bootstrap` is what actually populates these for the four Milestone 5 strategy families.
