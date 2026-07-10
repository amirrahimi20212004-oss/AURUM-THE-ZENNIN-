tests — mirrors src structure; test taxonomy T-UNIT…T-FAIL per docs/02 §4. Introduced per phase per docs/05.

Implemented so far (T-UNIT only):
- Ticket 1: `test_package_imports.py` (every `aurum_core` submodule imports cleanly), `test_api_health.py` (FastAPI app boots, `/health` and `/ready` respond), `test_config.py` (`Settings` validation and caching).
- Ticket 2 (corrected — Clock/UTC validation only): `test_time.py` (UTC/aware validation), `test_clock.py` (`RealClock` correctness, `Clock` protocol satisfaction, interface documented for a future `SimulatedClock` without implementing it), `test_common_import_boundary.py` (AST-based check that `common/` stays stdlib-only, approximating import-linter until it's wired in).

`test_events.py` was added and removed in the same ticket: it validated event-contract dataclasses that were reverted (see `common/README.md` — event contracts belong to a dedicated contracts-scaffold ticket, pending an ADR/doc amendment on correlation-ID scope and timestamp-field placement). Re-add equivalent tests once `packages/contracts` and its Python binding exist.

No T-INT/T-REPLAY yet — those need `registry`/`audit`/`pipeline`, which don't exist yet.
