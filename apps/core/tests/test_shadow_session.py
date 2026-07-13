"""`shadow.session` tests (`docs/19` §1; ADR-0013 Part B): fingerprint
determinism, immutable session metadata, and the event-sourced lifecycle
status derivation (`registry.strategy_state_events`'s own "latest event
wins, never a mutation" pattern applied to sessions). Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from aurum_core.shadow.session import (
    ShadowSession,
    complete_shadow_session,
    compute_shadow_session_fingerprint,
    get_session_status,
    get_shadow_session,
    halt_shadow_session,
    record_session_status_change,
    start_shadow_session,
)

_START = datetime(2026, 1, 8, 0, 0, tzinfo=UTC)


def _start_session(**overrides: object) -> ShadowSession:
    kwargs: dict[str, object] = {
        "provider": "fixture",
        "instrument": f"XAU/USD-SESSION-{uuid4().hex[:8]}",
        "strategy_versions": {"fixture-strategy": "v1"},
        "feature_engine_version": "fe-v1",
        "feature_vector_schema_version": "fv-v3",
        "risk_profile_version": f"test-{uuid4().hex[:8]}",
        "validation_gates_version": "gates-v1-research-defaults",
        "promotion_logic_version": "v1",
        "system_version": "aurum-core-v1",
        "application_commit_hash": "deadbeef",
        "start_time": _START,
    }
    kwargs.update(overrides)
    return start_shadow_session(**kwargs)  # type: ignore[arg-type]


def test_start_shadow_session_persists_immutable_metadata() -> None:
    session = _start_session()
    fetched = get_shadow_session(session.session_id)
    assert fetched.session_id == session.session_id
    assert fetched.provider == "fixture"
    assert fetched.strategy_versions == {"fixture-strategy": "v1"}
    assert fetched.fingerprint == session.fingerprint
    assert fetched.predecessor_session_id is None


def test_get_shadow_session_raises_lookup_error_for_unknown_session() -> None:
    with pytest.raises(LookupError):
        get_shadow_session(f"unknown-session-{uuid4().hex[:8]}")


def test_fingerprint_is_deterministic_for_identical_inputs() -> None:
    kwargs = {
        "provider": "fixture",
        "instrument": "XAU/USD-FP",
        "strategy_versions": {"a": "v1", "b": "v2"},
        "feature_engine_version": "fe-v1",
        "feature_vector_schema_version": "fv-v3",
        "risk_profile_version": "rp-v1",
        "validation_gates_version": "gates-v1",
        "promotion_logic_version": "v1",
        "system_version": "aurum-core-v1",
        "application_commit_hash": "deadbeef",
        "start_time": _START,
    }
    first = compute_shadow_session_fingerprint(**kwargs)  # type: ignore[arg-type]
    second = compute_shadow_session_fingerprint(**kwargs)  # type: ignore[arg-type]
    assert first == second


def test_fingerprint_is_order_independent_for_strategy_versions() -> None:
    base = {
        "provider": "fixture",
        "instrument": "XAU/USD-FP-ORDER",
        "feature_engine_version": "fe-v1",
        "feature_vector_schema_version": "fv-v3",
        "risk_profile_version": "rp-v1",
        "validation_gates_version": "gates-v1",
        "promotion_logic_version": "v1",
        "system_version": "aurum-core-v1",
        "application_commit_hash": "deadbeef",
        "start_time": _START,
    }
    forward = compute_shadow_session_fingerprint(
        strategy_versions={"a": "v1", "b": "v2"}, **base  # type: ignore[arg-type]
    )
    backward = compute_shadow_session_fingerprint(
        strategy_versions={"b": "v2", "a": "v1"}, **base  # type: ignore[arg-type]
    )
    assert forward == backward


def test_fingerprint_changes_when_any_declared_version_changes() -> None:
    base = {
        "provider": "fixture",
        "instrument": "XAU/USD-FP-DIFF",
        "strategy_versions": {"a": "v1"},
        "feature_engine_version": "fe-v1",
        "feature_vector_schema_version": "fv-v3",
        "risk_profile_version": "rp-v1",
        "validation_gates_version": "gates-v1",
        "promotion_logic_version": "v1",
        "system_version": "aurum-core-v1",
        "application_commit_hash": "deadbeef",
        "start_time": _START,
    }
    baseline = compute_shadow_session_fingerprint(**base)  # type: ignore[arg-type]
    changed = dict(base)
    changed["risk_profile_version"] = "rp-v2"
    assert compute_shadow_session_fingerprint(**changed) != baseline  # type: ignore[arg-type]


def test_start_shadow_session_rejects_empty_strategy_versions() -> None:
    with pytest.raises(ValueError, match="strategy_versions"):
        _start_session(strategy_versions={})


def test_start_shadow_session_rejects_naive_start_time() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        _start_session(start_time=datetime(2026, 1, 8, 0, 0))


def test_freshly_started_session_status_is_running_with_no_event_written() -> None:
    session = _start_session()
    assert get_session_status(session.session_id) == "running"


def test_halt_shadow_session_derives_status_from_latest_event() -> None:
    session = _start_session()
    halt_shadow_session(session_id=session.session_id, reason="manual halt", at=_START)
    assert get_session_status(session.session_id) == "halted"


def test_complete_shadow_session_derives_status_from_latest_event() -> None:
    session = _start_session()
    complete_shadow_session(
        session_id=session.session_id, reason="research window done", at=_START
    )
    assert get_session_status(session.session_id) == "completed"


def test_get_session_status_reflects_only_the_latest_status_event() -> None:
    """Mirrors `registry.strategy_state_events`: status is never a
    mutation, only ever derived from the most recent event row — halting
    then completing must show "completed", not "halted"."""
    session = _start_session()
    halt_shadow_session(session_id=session.session_id, reason="temporary", at=_START)
    assert get_session_status(session.session_id) == "halted"
    complete_shadow_session(
        session_id=session.session_id,
        reason="resumed and finished",
        at=_START + timedelta(minutes=5),
    )
    assert get_session_status(session.session_id) == "completed"


def test_record_session_status_change_rejects_invalid_status() -> None:
    session = _start_session()
    with pytest.raises(ValueError, match="status must be one of"):
        record_session_status_change(
            session_id=session.session_id,
            status="paused",  # type: ignore[arg-type]
            reason="invalid",
            at=_START,
        )


def test_record_session_status_change_rejects_naive_datetime() -> None:
    session = _start_session()
    with pytest.raises(ValueError, match="timezone-aware"):
        record_session_status_change(
            session_id=session.session_id,
            status="halted",
            reason="invalid time",
            at=datetime(2026, 1, 8, 0, 0),
        )


def test_status_ties_break_on_event_id_not_just_recorded_at() -> None:
    """Two status events with the identical `recorded_at` timestamp must
    still resolve deterministically to the one written last (insertion
    order, via the `id` tiebreak in `get_session_status`'s ORDER BY)."""
    session = _start_session()
    record_session_status_change(
        session_id=session.session_id, status="halted", reason="first", at=_START
    )
    record_session_status_change(
        session_id=session.session_id, status="completed", reason="second", at=_START
    )
    assert get_session_status(session.session_id) == "completed"
