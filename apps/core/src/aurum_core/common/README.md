common — event bus abstraction, Clock interface (RealClock/SimulatedClock), typed time, config loading. Stateless; stdlib-only imports. docs/03 §5.

Implemented so far (Sprint 1 Ticket 1): `config.py` (env-var-driven `Settings` + `get_settings()`, stdlib-only per the import rule above — deliberately not pydantic-settings) and `logging.py` (JSON structured logging, `configure_logging()`). Event bus, Clock/RealClock/SimulatedClock, and typed time remain unimplemented — they arrive with the `pipeline` module (later Sprint 1 ticket).
