"""Structured (JSON) logging configuration (docs/00 §12, NFR-08).

Correlation-ID propagation is a pipeline-run concept (docs/03 §5.2) and
gets wired in once the pipeline module exists (docs/03 §13). This module
only establishes the process-wide structured-logging baseline every
component builds on — stdlib-only, per `common`'s import rule (docs/03 §4).
"""

import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any

# Attributes every stdlib LogRecord carries. Anything else on a record was
# added via `extra=`, and is treated as structured payload, not noise.
_RESERVED_LOG_RECORD_ATTRS = frozenset(
    {
        "name",
        "msg",
        "args",
        "levelname",
        "levelno",
        "pathname",
        "filename",
        "module",
        "exc_info",
        "exc_text",
        "stack_info",
        "lineno",
        "funcName",
        "created",
        "msecs",
        "relativeCreated",
        "thread",
        "threadName",
        "processName",
        "process",
        "message",
        "asctime",
        "taskName",
    }
)


class JSONFormatter(logging.Formatter):
    """Renders each log record as one line of JSON."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        for key, value in record.__dict__.items():
            if key not in _RESERVED_LOG_RECORD_ATTRS:
                payload[key] = value
        return json.dumps(payload, default=str)


def configure_logging(*, level: str = "INFO", json_format: bool = True) -> None:
    """Configure the root logger once at process startup.

    Idempotent: safe to call more than once (e.g. across tests) — clears
    any handlers this function previously installed before reinstalling.
    """
    root = logging.getLogger()
    root.setLevel(level)
    for handler in list(root.handlers):
        root.removeHandler(handler)

    handler = logging.StreamHandler(stream=sys.stdout)
    if json_format:
        handler.setFormatter(JSONFormatter())
    else:
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
        )
    root.addHandler(handler)
