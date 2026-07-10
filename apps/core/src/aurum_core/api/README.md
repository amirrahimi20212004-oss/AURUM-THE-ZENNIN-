api — FastAPI routers (REST + WS), authN/Z (model: B-13). May import module public interfaces only. Owns schema: platform.

Implemented so far (Sprint 1 Ticket 1): `app.py` (`create_app()` factory) and `routes/health.py` (`GET /health`, `GET /ready`) — no trading logic, no auth (B-13 still open), no DB dependency checks (none exist yet; `/ready` is currently equivalent to `/health` by design, see the docstring in `routes/health.py`).
