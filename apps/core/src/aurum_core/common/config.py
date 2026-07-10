"""Environment-driven application configuration.

`common` owns config loading (docs/03 §3) and is stdlib-only per the
DOC-03 §4 import matrix — this loader uses no third-party dependency so
that rule holds exactly, not by convention.
"""

import os
from dataclasses import dataclass
from functools import lru_cache

_VALID_ENVIRONMENTS = frozenset({"dev", "staging", "prod"})
_VALID_LOG_LEVELS = frozenset({"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"})
_VALID_LOG_FORMATS = frozenset({"json", "console"})

_ENV_PREFIX = "AURUM_"


@dataclass(frozen=True, slots=True)
class Settings:
    """Process-wide configuration.

    Kept deliberately minimal for the Phase 1 skeleton: no database, cache,
    or vendor credentials exist here because no component in this ticket
    requires them at startup (docs/05 Phase 1 scope).
    """

    environment: str = "dev"
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "INFO"
    log_format: str = "json"

    def __post_init__(self) -> None:
        if self.environment not in _VALID_ENVIRONMENTS:
            raise ValueError(
                f"{_ENV_PREFIX}ENVIRONMENT must be one of "
                f"{sorted(_VALID_ENVIRONMENTS)}, got {self.environment!r}"
            )
        if not 1 <= self.port <= 65535:
            raise ValueError(
                f"{_ENV_PREFIX}PORT must be between 1 and 65535, got {self.port}"
            )
        if self.log_level not in _VALID_LOG_LEVELS:
            raise ValueError(
                f"{_ENV_PREFIX}LOG_LEVEL must be one of "
                f"{sorted(_VALID_LOG_LEVELS)}, got {self.log_level!r}"
            )
        if self.log_format not in _VALID_LOG_FORMATS:
            raise ValueError(
                f"{_ENV_PREFIX}LOG_FORMAT must be one of "
                f"{sorted(_VALID_LOG_FORMATS)}, got {self.log_format!r}"
            )


def _load_env_file(path: str = ".env") -> dict[str, str]:
    """Parse a simple KEY=VALUE .env file if present. No third-party parser."""
    values: dict[str, str] = {}
    if not os.path.isfile(path):
        return values
    with open(path, encoding="utf-8") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def _read(name: str, default: str, env_file_values: dict[str, str]) -> str:
    """Real process environment always wins over the .env file."""
    if name in os.environ:
        return os.environ[name]
    return env_file_values.get(name, default)


def _read_int(name: str, default: int, env_file_values: dict[str, str]) -> int:
    raw = _read(name, str(default), env_file_values)
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer, got {raw!r}") from exc


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide Settings singleton (cached; read once per process)."""
    env_file_values = _load_env_file()
    return Settings(
        environment=_read(f"{_ENV_PREFIX}ENVIRONMENT", "dev", env_file_values),
        host=_read(f"{_ENV_PREFIX}HOST", "0.0.0.0", env_file_values),
        port=_read_int(f"{_ENV_PREFIX}PORT", 8000, env_file_values),
        log_level=_read(f"{_ENV_PREFIX}LOG_LEVEL", "INFO", env_file_values),
        log_format=_read(f"{_ENV_PREFIX}LOG_FORMAT", "json", env_file_values),
    )
