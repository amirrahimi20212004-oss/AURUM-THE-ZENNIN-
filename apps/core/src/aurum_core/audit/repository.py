"""Audit's public write interface: append one ordered log entry per call.

There is no read/query surface beyond what tests need directly against
the table — nothing outside `audit` interprets audit content in
Milestone 1 (no UI, no alerting). Other modules import only
`record_event` from `aurum_core.audit`, never `aurum_core.audit.models`/
`db` directly.
"""

from datetime import UTC, datetime
from typing import Any

from aurum_core.audit.db import session_scope
from aurum_core.audit.models import AuditLogEntry


def _json_safe_value(value: object) -> object:
    """Recursively convert datetimes to ISO-8601 strings so a payload
    stores cleanly as JSONB; everything else passes through unchanged."""
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: _json_safe_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe_value(v) for v in value]
    return value


def _json_safe_payload(payload: dict[str, Any]) -> dict[str, Any]:
    return {key: _json_safe_value(value) for key, value in payload.items()}


def record_event(
    *, correlation_id: str | None, event_type: str, payload: dict[str, Any]
) -> int:
    """Append one entry to the audit log. Never raises for "duplicate"
    reasons — there is no uniqueness constraint to violate; every call
    is a new row (append-only, docs/02 P-06). Returns the new row's id.
    """
    with session_scope() as session:
        row = AuditLogEntry(
            correlation_id=correlation_id,
            event_type=event_type,
            payload=_json_safe_payload(payload),
            recorded_at=datetime.now(UTC),
        )
        session.add(row)
        session.flush()
        return row.id
