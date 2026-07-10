tests — mirrors src structure; test taxonomy T-UNIT…T-FAIL per docs/02 §4. Introduced per phase per docs/05.

Implemented so far (T-UNIT only):
- Ticket 1: `test_package_imports.py` (every `aurum_core` submodule imports cleanly), `test_api_health.py` (FastAPI app boots, `/health` and `/ready` respond), `test_config.py` (`Settings` validation and caching).
- Ticket 2 (corrected — Clock/UTC validation only): `test_time.py` (UTC/aware validation), `test_clock.py` (`RealClock` correctness, `Clock` protocol satisfaction, interface documented for a future `SimulatedClock` without implementing it), `test_common_import_boundary.py` (AST-based check that `common/` stays stdlib-only, approximating import-linter until it's wired in).

`test_events.py` was added and removed in Ticket 2: it validated event-contract dataclasses that were reverted once `packages/contracts` was confirmed as the authoritative owner (see `common/README.md`). Ticket 3 built the real event contracts there instead; `test_contracts_import.py` here proves `aurum_core` can consume them through the one documented public path (`from aurum_contracts import ...`) — the full contract test suite lives in `packages/contracts/tests/`, not here.

No T-INT/T-REPLAY yet — those need `registry`/`audit`/`pipeline`, which don't exist yet.
