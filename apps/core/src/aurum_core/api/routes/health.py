"""Liveness and readiness endpoints. No trading logic (docs/03 §3 api boundary)."""

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["health"])


class HealthStatus(BaseModel):
    status: str


@router.get("/health", response_model=HealthStatus)
def get_health() -> HealthStatus:
    """Liveness probe: the process is running and able to answer HTTP requests.

    Intentionally checks nothing beyond process liveness — no dependency
    (database, cache, vendor feed) exists yet for this Phase 1 skeleton.
    """
    return HealthStatus(status="ok")


@router.get("/ready", response_model=HealthStatus)
def get_readiness() -> HealthStatus:
    """Readiness probe.

    Phase 1 has no external dependencies (DB, Redis, vendor feed) wired in
    yet, so readiness is currently equivalent to liveness. This endpoint is
    the extension point for later phases: real dependency checks (DB
    connectivity, registry/audit availability per docs/03 §9) get added
    here rather than introducing a second, parallel readiness mechanism.
    """
    return HealthStatus(status="ok")
