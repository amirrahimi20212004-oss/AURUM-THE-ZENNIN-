common — event bus abstraction, Clock interface (RealClock/SimulatedClock), typed time, config loading. Stateless; stdlib-only imports. docs/03 §5.

Implemented so far:

- Ticket 1: `config.py` (env-var-driven `Settings` + `get_settings()`, stdlib-only per the import rule above — deliberately not pydantic-settings) and `logging.py` (JSON structured logging, `configure_logging()`).
- Ticket 2 (corrected): `time.py` (`require_utc` — UTC/timezone-aware validation, docs/04 §5) and `clock.py` (`Clock` protocol + `RealClock`; `SimulatedClock` intentionally deferred — see its docstring). Clock/UTC validation only, per the corrected ticket scope below.

**Event contracts are deliberately not implemented here.** A first pass added the five Sprint 1 event dataclasses directly to this module; that was reverted. `packages/contracts` (docs/00 §7, `packages/contracts/README.md`, DOC-03 AC-03-3) is the documented authoritative, generated owner of every event schema — writing permanent production contracts in `aurum_core.common` ahead of that package would create ownership debt this correction removes instead of papering over. Event contracts move to a dedicated contracts-scaffold ticket. Two open questions must be resolved by documentation (ADR or DOC-02/DOC-03 amendment), not by implementation judgment, before that ticket proceeds:

1. Whether P-13's correlation-ID requirement ("every event and record") applies to system-wide events (`SystemHalted`/`SystemResumed`) or only to events within one pipeline run's own journey — DOC-02 P-13's Rule and Enforcement clauses read differently on this.
2. Whether `occurred_at`/`evaluation_time` belong as fields directly on event contracts, or only on the referenced fingerprint/decision record — current docs (DOC-03 §5.2, DOC-04 §9) don't decide this.

Still unimplemented: the event *bus* (pub/sub dispatch) itself — out of scope for this ticket regardless of the above; arrives with the `pipeline` module.
