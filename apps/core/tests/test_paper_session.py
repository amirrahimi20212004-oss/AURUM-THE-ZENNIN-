"""`paper.session` tests (docs/29 §6; ADR-0014 Part E): fingerprint
determinism, immutable session metadata, and the event-sourced lifecycle
status derivation (mirrors `shadow.session`'s exact discipline, ADR-0013).
Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from aurum_contracts import DecimalValue

from aurum_core.paper.session import (
    PaperSession,
    complete_paper_session,
    compute_paper_session_fingerprint,
    get_paper_session,
    get_session_status,
    halt_paper_session,
    record_session_status_change,
    start_paper_session,
)

_START = datetime(2026, 1, 8, 0, 0, tzinfo=UTC)


def _base_kwargs(**overrides: object) -> dict[str, object]:
    kwargs: dict[str, object] = {
        "provider": "fixture",
        "instrument": f"XAU/USD-PAPER-SESSION-{uuid4().hex[:8]}",
        "strategy_versions": {"fixture-strategy": "v1"},
        "feature_engine_version": "fe-v1",
        "feature_vector_schema_version": "fv-v3",
        "risk_profile_version": f"test-{uuid4().hex[:8]}",
        "system_version": "aurum-core-v1",
        "application_commit_hash": "deadbeef",
        "starting_balance": DecimalValue.from_str("100000.00"),
        "account_currency": "USD",
        "instrument_metadata_ref": f"instr-ref-{uuid4().hex[:8]}",
        "cost_assumptions_ref": f"cost-ref-{uuid4().hex[:8]}",
        "max_staleness_seconds": 600,
        "start_time": _START,
    }
    kwargs.update(overrides)
    return kwargs


def _start_session(**overrides: object) -> PaperSession:
    return start_paper_session(**_base_kwargs(**overrides))  # type: ignore[arg-type]


def test_start_paper_session_persists_immutable_metadata() -> None:
    session = _start_session()
    fetched = get_paper_session(session.session_id)
    assert fetched.session_id == session.session_id
    assert fetched.provider == "fixture"
    assert (
        fetched.starting_balance.to_decimal()
        == DecimalValue.from_str("100000.00").to_decimal()
    )
    assert fetched.account_currency == "USD"
    assert fetched.fingerprint == session.fingerprint
    assert fetched.predecessor_session_id is None


def test_get_paper_session_raises_lookup_error_for_unknown_session() -> None:
    with pytest.raises(LookupError):
        get_paper_session(f"unknown-session-{uuid4().hex[:8]}")


def test_fingerprint_is_deterministic_for_identical_inputs() -> None:
    kwargs = {
        "provider": "fixture",
        "instrument": "XAU/USD-FP",
        "strategy_versions": {"a": "v1", "b": "v2"},
        "feature_engine_version": "fe-v1",
        "feature_vector_schema_version": "fv-v3",
        "risk_profile_version": "rp-v1",
        "system_version": "aurum-core-v1",
        "application_commit_hash": "deadbeef",
        "starting_balance": DecimalValue.from_str("100000.00"),
        "account_currency": "USD",
        "instrument_metadata_ref": "instr-ref-1",
        "cost_assumptions_ref": "cost-ref-1",
        "max_staleness_seconds": 600,
        "start_time": _START,
    }
    first = compute_paper_session_fingerprint(**kwargs)  # type: ignore[arg-type]
    second = compute_paper_session_fingerprint(**kwargs)  # type: ignore[arg-type]
    assert first == second


def test_fingerprint_changes_when_starting_balance_changes() -> None:
    base = {
        "provider": "fixture",
        "instrument": "XAU/USD-FP-DIFF",
        "strategy_versions": {"a": "v1"},
        "feature_engine_version": "fe-v1",
        "feature_vector_schema_version": "fv-v3",
        "risk_profile_version": "rp-v1",
        "system_version": "aurum-core-v1",
        "application_commit_hash": "deadbeef",
        "starting_balance": DecimalValue.from_str("100000.00"),
        "account_currency": "USD",
        "instrument_metadata_ref": "instr-ref-1",
        "cost_assumptions_ref": "cost-ref-1",
        "max_staleness_seconds": 600,
        "start_time": _START,
    }
    baseline = compute_paper_session_fingerprint(**base)  # type: ignore[arg-type]
    changed = dict(base)
    changed["starting_balance"] = DecimalValue.from_str("50000.00")
    assert compute_paper_session_fingerprint(**changed) != baseline  # type: ignore[arg-type]


def test_start_paper_session_rejects_empty_strategy_versions() -> None:
    with pytest.raises(ValueError, match="strategy_versions"):
        _start_session(strategy_versions={})


def test_start_paper_session_rejects_non_positive_starting_balance() -> None:
    with pytest.raises(ValueError, match="starting_balance"):
        _start_session(starting_balance=DecimalValue.from_str("0"))


def test_start_paper_session_rejects_non_positive_max_staleness() -> None:
    with pytest.raises(ValueError, match="max_staleness_seconds"):
        _start_session(max_staleness_seconds=0)


def test_start_paper_session_rejects_naive_start_time() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        _start_session(start_time=datetime(2026, 1, 8, 0, 0))


def test_freshly_started_session_status_is_running_with_no_event_written() -> None:
    session = _start_session()
    assert get_session_status(session.session_id) == "running"


def test_halt_paper_session_derives_status_from_latest_event() -> None:
    session = _start_session()
    halt_paper_session(session_id=session.session_id, reason="manual halt", at=_START)
    assert get_session_status(session.session_id) == "halted"


def test_complete_paper_session_derives_status_from_latest_event() -> None:
    session = _start_session()
    complete_paper_session(
        session_id=session.session_id, reason="session window done", at=_START
    )
    assert get_session_status(session.session_id) == "completed"


def test_get_session_status_reflects_only_the_latest_status_event() -> None:
    session = _start_session()
    halt_paper_session(session_id=session.session_id, reason="temporary", at=_START)
    assert get_session_status(session.session_id) == "halted"
    complete_paper_session(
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
