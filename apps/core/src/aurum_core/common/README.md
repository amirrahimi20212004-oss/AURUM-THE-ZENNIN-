common — event bus abstraction, Clock interface (RealClock/SimulatedClock), typed time, config loading. Stateless; stdlib-only imports. docs/03 §5.

Implemented so far:

- Ticket 1: `config.py` (env-var-driven `Settings` + `get_settings()`, stdlib-only per the import rule above — deliberately not pydantic-settings) and `logging.py` (JSON structured logging, `configure_logging()`).
- Ticket 2 (corrected): `time.py` (`require_utc` — UTC/timezone-aware validation, docs/04 §5) and `clock.py` (`Clock` protocol + `RealClock`; `SimulatedClock` intentionally deferred — see its docstring). Clock/UTC validation only, per the corrected ticket scope below.

**Event contracts do not live here.** A first pass (Sprint 1 Ticket 2) added the five event dataclasses directly to this module; that was reverted once `packages/contracts` was confirmed as the documented authoritative owner (docs/00 §7, `packages/contracts/README.md`, DOC-03 AC-03-3). The two open questions that blocked that attempt — P-13's correlation-ID scope, and `occurred_at`/`evaluation_time` field placement — were resolved by ADR-0006 and ADR-0007 (docs/03 §5.4). The five Phase 1 event contracts (`CandleClosed`, `RunCompleted`, `NoTradeRecorded`, `SystemHalted`, `SystemResumed`) are now implemented in `packages/contracts` (Sprint 1 Ticket 3) and consumed here as the `aurum-contracts` dependency — never hand-duplicated in this module.

## Status (Sprint 1 Milestone 1)

`eventbus.py` (`EventBus` — in-process, synchronous, exact-type dispatch; docs/03 §5.2's Redis fan-out half is not implemented, no WS surface exists to fan out to yet), `identifiers.py` (`new_id()` — stdlib `uuid4`; ADR-0008 candidate, format not finally decided), `build_info.py` (`get_application_commit_hash()` — env var or `git rev-parse HEAD`, raises rather than faking a value if neither is available), and `clock.py` gained a `mode` property (`"real"`/`"simulated"` — docs/02 P-03's "logged, read-only flag", recorded on the reproducibility fingerprint). `config.py` gained per-module database URLs (`registry_database_url`, `audit_database_url`, `decisions_database_url` — distinct Postgres roles, docs/02 P-10). All still stdlib-only.
