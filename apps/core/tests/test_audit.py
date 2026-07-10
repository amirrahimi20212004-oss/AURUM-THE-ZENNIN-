"""Proves audit's append-only write path is real (docs/02 P-06, P-13).
Requires a real Postgres with migrations applied."""

from datetime import UTC, datetime

from sqlalchemy import text

from aurum_core.audit import record_event
from aurum_core.audit.db import get_engine


def test_record_event_persists_a_row_readable_back() -> None:
    row_id = record_event(
        correlation_id="test-correlation-id",
        event_type="TestEvent",
        payload={"a": 1, "b": "two"},
    )

    with get_engine().connect() as connection:
        row = connection.execute(
            text(
                "SELECT correlation_id, event_type, payload "
                "FROM audit.log_entries WHERE id = :id"
            ),
            {"id": row_id},
        ).one()
    assert row.correlation_id == "test-correlation-id"
    assert row.event_type == "TestEvent"
    assert row.payload == {"a": 1, "b": "two"}


def test_record_event_serialises_datetime_payload_values_to_iso_strings() -> None:
    when = datetime(2026, 7, 10, 12, 0, tzinfo=UTC)
    row_id = record_event(
        correlation_id=None, event_type="TestEventWithTimestamp", payload={"when": when}
    )

    with get_engine().connect() as connection:
        row = connection.execute(
            text("SELECT payload FROM audit.log_entries WHERE id = :id"),
            {"id": row_id},
        ).one()
    assert row.payload["when"] == when.isoformat()


def test_record_event_allows_null_correlation_id() -> None:
    row_id = record_event(correlation_id=None, event_type="SystemWideEvent", payload={})
    with get_engine().connect() as connection:
        row = connection.execute(
            text("SELECT correlation_id FROM audit.log_entries WHERE id = :id"),
            {"id": row_id},
        ).one()
    assert row.correlation_id is None
