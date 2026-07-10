"""FastAPI application factory (docs/03 §3: api — REST/WS for frontend).

No trading logic lives here or anywhere in `api`. Auth (B-13) and the wider
REST/WS surface (docs/00 FR-UI) arrive in later phases; this module only
proves the process boots and exposes liveness/readiness endpoints.
"""

import logging

from fastapi import FastAPI

from aurum_core.api.routes.health import router as health_router
from aurum_core.common.config import get_settings
from aurum_core.common.logging import configure_logging

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Build and return a configured FastAPI application instance."""
    settings = get_settings()
    configure_logging(
        level=settings.log_level, json_format=settings.log_format == "json"
    )

    app = FastAPI(
        title="Aurum Core",
        summary="Project Aurum backend — deterministic core (Phase 1 skeleton).",
        version="0.1.0",
    )
    app.include_router(health_router)

    logger.info(
        "aurum_core application configured",
        extra={"environment": settings.environment},
    )
    return app
