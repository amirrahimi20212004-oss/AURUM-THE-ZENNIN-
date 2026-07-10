audit — append-only decision/event log, correlation IDs. No role has UPDATE/DELETE. Owns schema: audit.

## Status (Sprint 1 Milestone 1)

Implemented: one generic append-only log table, `audit.log_entries` (correlation_id, event_type, JSONB payload, recorded_at) — matching docs/03 §9's "the ordered, append-only record of everything with correlation IDs," not one table per step type. `models.py` (SQLAlchemy), `db.py` (own engine, `aurum_audit` role — INSERT/SELECT only, no UPDATE/DELETE grant anywhere, ever), `repository.py` (`record_event`). Public interface: `aurum_core.audit.record_event`, never `.models`/`.db` directly. DB-level append-only enforcement is tested (`tests/test_schema_grants.py`) by actually attempting UPDATE/DELETE as the `aurum_audit` role and asserting `permission denied`, not just trusting the migration file.
