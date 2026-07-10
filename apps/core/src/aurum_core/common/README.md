common — event bus abstraction, Clock interface (RealClock/SimulatedClock), typed time, config loading. Stateless; stdlib-only imports. docs/03 §5.

Implemented so far:

- Ticket 1: `config.py` (env-var-driven `Settings` + `get_settings()`, stdlib-only per the import rule above — deliberately not pydantic-settings) and `logging.py` (JSON structured logging, `configure_logging()`).
- Ticket 2 (corrected): `time.py` (`require_utc` — UTC/timezone-aware validation, docs/04 §5) and `clock.py` (`Clock` protocol + `RealClock`; `SimulatedClock` intentionally deferred — see its docstring). Clock/UTC validation only, per the corrected ticket scope below.

**Event contracts do not live here.** A first pass (Sprint 1 Ticket 2) added the five event dataclasses directly to this module; that was reverted once `packages/contracts` was confirmed as the documented authoritative owner (docs/00 §7, `packages/contracts/README.md`, DOC-03 AC-03-3). The two open questions that blocked that attempt — P-13's correlation-ID scope, and `occurred_at`/`evaluation_time` field placement — were resolved by ADR-0006 and ADR-0007 (docs/03 §5.4). The five Phase 1 event contracts (`CandleClosed`, `RunCompleted`, `NoTradeRecorded`, `SystemHalted`, `SystemResumed`) are now implemented in `packages/contracts` (Sprint 1 Ticket 3) and consumed here as the `aurum-contracts` dependency — never hand-duplicated in this module.

Still unimplemented: the event *bus* (pub/sub dispatch) itself — arrives with the `pipeline` module.
