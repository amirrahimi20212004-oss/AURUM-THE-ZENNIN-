"""Process entrypoint: runs the aurum_core FastAPI app under uvicorn.

Invoke via the installed console script (`aurum-core`) or `python -m
aurum_core`. Both resolve here.
"""

import uvicorn

from aurum_core.common.config import get_settings


def run() -> None:
    """Start the ASGI server using settings loaded from the environment."""
    settings = get_settings()
    uvicorn.run(
        "aurum_core.api.app:create_app",
        factory=True,
        host=settings.host,
        port=settings.port,
        log_config=None,  # structured logging is configured by create_app()
    )


if __name__ == "__main__":
    run()
