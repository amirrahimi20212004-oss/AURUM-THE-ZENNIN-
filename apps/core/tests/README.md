tests — mirrors src structure; test taxonomy T-UNIT…T-FAIL per docs/02 §4. Introduced per phase per docs/05.

Implemented so far (Sprint 1 Ticket 1, T-UNIT only): `test_package_imports.py` (every `aurum_core` submodule imports cleanly), `test_api_health.py` (FastAPI app boots, `/health` and `/ready` respond), `test_config.py` (`Settings` validation and caching). No T-INT/T-REPLAY yet — those need `registry`/`audit`/`pipeline`, which don't exist yet.
