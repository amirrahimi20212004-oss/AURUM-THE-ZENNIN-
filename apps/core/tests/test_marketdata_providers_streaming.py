"""`marketdata.providers.streaming` tests (Milestone 7 Part D). Pure
state-machine evaluation — no socket I/O; `record_stream_state_
transition`'s audit write needs real Postgres (audit schema), isolated
into its own test function.
"""

from datetime import UTC, datetime, timedelta

import pytest

from aurum_core.marketdata.providers.streaming import (
    evaluate_stream_state,
    record_stream_state_transition,
)

_NOW = datetime(2026, 1, 5, 12, 0, tzinfo=UTC)


def test_open_stream_with_recent_message_stays_open() -> None:
    state = evaluate_stream_state(
        provider_id="p1",
        current_state="open",
        last_message_at=_NOW - timedelta(seconds=1),
        now=_NOW,
        reconnect_attempts=0,
        stale_after=timedelta(seconds=30),
    )
    assert state.state == "open"
    assert state.reconnect_attempts == 0


def test_open_stream_with_no_message_within_threshold_becomes_stale() -> None:
    state = evaluate_stream_state(
        provider_id="p1",
        current_state="open",
        last_message_at=_NOW - timedelta(minutes=5),
        now=_NOW,
        reconnect_attempts=0,
        stale_after=timedelta(seconds=30),
    )
    assert state.state == "stale"


def test_open_stream_without_last_message_at_raises() -> None:
    with pytest.raises(ValueError):
        evaluate_stream_state(
            provider_id="p1",
            current_state="open",
            last_message_at=None,
            now=_NOW,
            reconnect_attempts=0,
            stale_after=timedelta(seconds=30),
        )


def test_stale_stream_transitions_to_reconnecting_with_backoff() -> None:
    state = evaluate_stream_state(
        provider_id="p1",
        current_state="stale",
        last_message_at=_NOW - timedelta(minutes=5),
        now=_NOW,
        reconnect_attempts=0,
        stale_after=timedelta(seconds=30),
        backoff_base=timedelta(seconds=1),
        backoff_max=timedelta(minutes=5),
    )
    assert state.state == "reconnecting"
    assert state.reconnect_attempts == 1
    assert state.next_reconnect_at == _NOW + timedelta(seconds=1)


def test_reconnect_backoff_is_capped_at_backoff_max() -> None:
    state = evaluate_stream_state(
        provider_id="p1",
        current_state="reconnecting",
        last_message_at=None,
        now=_NOW,
        reconnect_attempts=20,  # 2**20 * base would vastly exceed backoff_max
        stale_after=timedelta(seconds=30),
        backoff_base=timedelta(seconds=1),
        backoff_max=timedelta(minutes=5),
    )
    assert state.next_reconnect_at == _NOW + timedelta(minutes=5)


def test_closed_stream_stays_closed() -> None:
    state = evaluate_stream_state(
        provider_id="p1",
        current_state="closed",
        last_message_at=None,
        now=_NOW,
        reconnect_attempts=0,
        stale_after=timedelta(seconds=30),
    )
    assert state.state == "closed"
    assert state.next_reconnect_at is None


def test_record_stream_state_transition_writes_audit_event_only_on_change() -> None:
    open_state = evaluate_stream_state(
        provider_id="p1-audit",
        current_state="open",
        last_message_at=_NOW,
        now=_NOW,
        reconnect_attempts=0,
        stale_after=timedelta(seconds=30),
    )
    assert record_stream_state_transition(previous=None, current=open_state) is True
    assert (
        record_stream_state_transition(previous=open_state, current=open_state) is False
    )

    stale_state = evaluate_stream_state(
        provider_id="p1-audit",
        current_state="open",
        last_message_at=_NOW - timedelta(minutes=5),
        now=_NOW,
        reconnect_attempts=0,
        stale_after=timedelta(seconds=30),
    )
    assert (
        record_stream_state_transition(previous=open_state, current=stale_state) is True
    )
