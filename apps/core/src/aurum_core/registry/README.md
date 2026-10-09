registry — immutable strategy/config/risk-profile/feature versions, snapshot manifests, promotion states. Insert-only (P-06). Owns schemas: registry.

## Status (Sprint 1 Milestone 1)

Implemented: `configuration_versions` and `dataset_snapshot_manifests` tables only — the two categories with anything real to version before strategies/risk/features exist (all excluded from this milestone). `models.py` (SQLAlchemy), `db.py` (own engine, `aurum_registry` role — INSERT/SELECT only, no other schema), `repository.py` (idempotent seeding: `ensure_phase1_empty_configuration_version`, `ensure_dataset_snapshot_manifest`). Public interface: import from `aurum_core.registry`, never `.models`/`.db`/`.repository` directly (enforced by import-linter, `apps/core/pyproject.toml` `[tool.importlinter]`).

## Status (Milestone 5 — Multi-Strategy Opportunity Engine and First Strategy Candidate)

Added the **Strategy Registry**: `strategy_registrations` (immutable catalogue entry — `strategy_id`/`version`/`implementation_status`/`supported_regimes`/`prohibited_regimes`/`supported_sessions`/`required_features`/`required_market_context`/`required_news_context`) and `strategy_state_events` (append-only operational-status log — `validation_status`/`research_status`/`health_state`/`activation_state`, the same "state changes are new event rows, never a mutation" convention `HypothesisStatusEvent` established in Milestone 4). `register_strategy`/`record_strategy_state_event`/`get_strategy`/`get_latest_strategy_state`/`list_strategies` — all idempotent/insert-only, all validated against a fixed enum set (invalid values raise, never silently coerced). `pipeline.strategy_bootstrap` is what actually populates these for the four Milestone 5 strategy families.

## Parameter-version conflict detection (Replayability P0, F6)

`ensure_parameter` and `register_parameter_version` stay idempotent for an *identical* re-registration and now raise `ParameterVersionConflictError` when the same key is presented with a **different** value. Nothing is ever updated and nothing is silently reconciled — the remedy is always **register a new version** (or, for a catalogue entry, a new `parameter_id`).

Compared: `display_alias`, `owner_module`, `unit`, `allowed_min`, `allowed_max` (catalogue entry); `value` (versioned value). **Not compared: `description`** — prose for a human reader, not part of the parameter's identity. Value comparison is **structural**: a scale change is a value change, so `0.10` and `0.100` conflict.

**Operator remedy.** If a bootstrap now fails with `ParameterVersionConflictError`, the code and the registry genuinely disagree about what a version means. Bump the owning module's version constant (e.g. `strategies.trend_pullback.parameters.PARAMETER_VERSION`) so the new value gets its own row. Never edit or delete the existing row: `parameter_versions` is insert-only at the Postgres role level, and a recorded decision's fingerprint must keep resolving to the exact value it read (docs/04 §8).

Why this matters for replay: `pipeline.strategy_bootstrap` re-registers every DOC-14/24/25 §11 default on each run under a fixed version constant. Before this change, editing a default without bumping the constant left the registry holding the old value while the code carried the new one — silently, with the divergence invisible to every fingerprint and every conformance run.

