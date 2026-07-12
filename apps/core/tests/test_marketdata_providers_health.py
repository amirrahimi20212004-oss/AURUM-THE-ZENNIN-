"""`marketdata.providers.health` tests (Milestone 7). Pure functions —
no database required, except `record_health_transition`'s audit write,
which needs a real Postgres (audit schema) — isolated into its own
test function.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from aurum_core.marketdata.providers.health import (
    evaluate_heartbeat,
    record_health_transition,
)

_NOW = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def test_no_heartbeat_yet_is_unknown() -> None:
    health = evaluate_heartbeat(
        provider_id="test-provider",
        last_success_at=None,
        now=_NOW,
        consecutive_failures=0,
        max_staleness=timedelta(minutes=5),
    )
    assert health.state == "unknown"
    assert health.reason_codes == ("NO_HEARTBEAT_YET",)


def test_recent_success_zero_failures_is_connected() -> None:
    health = evaluate_heartbeat(
        provider_id="test-provider",
        last_success_at=_NOW - timedelta(seconds=10),
        now=_NOW,
        consecutive_failures=0,
        max_staleness=timedelta(minutes=5),
    )
    assert health.state == "connected"


def test_stale_heartbeat_is_disconnected_even_with_zero_failures() -> None:
    health = evaluate_heartbeat(
        provider_id="test-provider",
        last_success_at=_NOW - timedelta(minutes=10),
        now=_NOW,
        consecutive_failures=0,
        max_staleness=timedelta(minutes=5),
    )
    assert health.state == "disconnected"
    assert "STALE_HEARTBEAT" in health.reason_codes[0]


def test_one_failure_is_degraded() -> None:
    health = evaluate_heartbeat(
        provider_id="test-provider",
        last_success_at=_NOW - timedelta(seconds=10),
        now=_NOW,
        consecutive_failures=1,
        max_staleness=timedelta(minutes=5),
        degraded_after_failures=1,
        unavailable_after_failures=3,
    )
    assert health.state == "degraded"


def test_enough_consecutive_failures_is_disconnected() -> None:
    health = evaluate_heartbeat(
        provider_id="test-provider",
        last_success_at=_NOW - timedelta(seconds=10),
        now=_NOW,
        consecutive_failures=3,
        max_staleness=timedelta(minutes=5),
        degraded_after_failures=1,
        unavailable_after_failures=3,
    )
    assert health.state == "disconnected"


def test_latency_is_carried_through() -> None:
    health = evaluate_heartbeat(
        provider_id="test-provider",
        last_success_at=_NOW - timedelta(seconds=1),
        now=_NOW,
        consecutive_failures=0,
        max_staleness=timedelta(minutes=5),
        last_latency_ms=Decimal("42.5"),
    )
    assert health.last_latency_ms == Decimal("42.5")


def test_rejects_naive_now() -> None:
    with pytest.raises(ValueError):
        evaluate_heartbeat(
            provider_id="test-provider",
            last_success_at=None,
            now=datetime(2026, 1, 5, 12, 0),  # naive
            consecutive_failures=0,
            max_staleness=timedelta(minutes=5),
        )


def test_rejects_inconsistent_thresholds() -> None:
    with pytest.raises(ValueError):
        evaluate_heartbeat(
            provider_id="test-provider",
            last_success_at=_NOW,
            now=_NOW,
            consecutive_failures=0,
            max_staleness=timedelta(minutes=5),
            degraded_after_failures=5,
            unavailable_after_failures=1,
        )


def test_record_health_transition_writes_audit_event_only_on_change() -> None:
    connected = evaluate_heartbeat(
        provider_id="test-provider-audit",
        last_success_at=_NOW,
        now=_NOW,
        consecutive_failures=0,
        max_staleness=timedelta(minutes=5),
    )
    assert record_health_transition(previous=None, current=connected) is True
    assert record_health_transition(previous=connected, current=connected) is False

    disconnected = evaluate_heartbeat(
        provider_id="test-provider-audit",
        last_success_at=_NOW - timedelta(minutes=10),
        now=_NOW,
        consecutive_failures=0,
        max_staleness=timedelta(minutes=5),
    )
    assert record_health_transition(previous=connected, current=disconnected) is True
