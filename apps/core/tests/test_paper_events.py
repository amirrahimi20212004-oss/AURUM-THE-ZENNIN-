"""`paper.events` tests (docs/29 §6.2; ADR-0014): the generic append-only
event primitives every `paper` sub-module builds on. "Nothing
disappears" — mirrors `shadow.events`'s exact discipline (ADR-0013).
Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from aurum_contracts import DecimalValue

from aurum_core.paper.events import (
    list_paper_events,
    list_paper_events_by_correlation,
    record_paper_event,
)
from aurum_core.paper.session import start_paper_session

_AT = datetime(2026, 1, 8, 0, 0, tzinfo=UTC)


def _new_session_id() -> str:
    session = start_paper_session(
        provider="fixture",
        instrument=f"XAU/USD-EVENTS-{uuid4().hex[:8]}",
        strategy_versions={"fixture-strategy": "v1"},
        feature_engine_version="fe-v1",
        feature_vector_schema_version="fv-v3",
        risk_profile_version=f"test-{uuid4().hex[:8]}",
        system_version="aurum-core-v1",
        application_commit_hash="deadbeef",
        starting_balance=DecimalValue.from_str("100000.00"),
        account_currency="USD",
        instrument_metadata_ref=f"instr-ref-{uuid4().hex[:8]}",
        cost_assumptions_ref=f"cost-ref-{uuid4().hex[:8]}",
        max_staleness_seconds=600,
        start_time=_AT,
    )
    return session.session_id


def test_record_paper_event_rejects_empty_session_id() -> None:
    with pytest.raises(ValueError, match="session_id"):
        record_paper_event(
            session_id="", correlation_id=None, kind="fee", payload={}, recorded_at=_AT
        )


def test_record_paper_event_rejects_empty_kind() -> None:
    session_id = _new_session_id()
    with pytest.raises(ValueError, match="kind"):
        record_paper_event(
            session_id=session_id,
            correlation_id=None,
            kind="",
            payload={},
            recorded_at=_AT,
        )


def test_record_paper_event_rejects_naive_datetime() -> None:
    session_id = _new_session_id()
    with pytest.raises(ValueError, match="timezone-aware"):
        record_paper_event(
            session_id=session_id,
            correlation_id=None,
            kind="fee",
            payload={},
            recorded_at=datetime(2026, 1, 8, 0, 0),
        )


def test_list_paper_events_returns_events_in_recorded_order() -> None:
    session_id = _new_session_id()
    correlation_id = f"corr-{uuid4().hex[:8]}"
    record_paper_event(
        session_id=session_id,
        correlation_id=correlation_id,
        kind="order_submitted",
        payload={"i": 1},
        recorded_at=_AT,
    )
    record_paper_event(
        session_id=session_id,
        correlation_id=correlation_id,
        kind="order_accepted",
        payload={"i": 2},
        recorded_at=_AT,
    )
    events = list_paper_events(session_id)
    assert [e.kind for e in events] == ["order_submitted", "order_accepted"]


def test_list_paper_events_kind_filter_never_hides_other_kinds_from_the_full_list() -> (
    None
):
    session_id = _new_session_id()
    record_paper_event(
        session_id=session_id,
        correlation_id=None,
        kind="cash_movement",
        payload={},
        recorded_at=_AT,
    )
    record_paper_event(
        session_id=session_id,
        correlation_id=None,
        kind="commission",
        payload={},
        recorded_at=_AT,
    )
    only_commission = list_paper_events(session_id, kind="commission")
    assert [e.kind for e in only_commission] == ["commission"]
    everything = list_paper_events(session_id)
    assert {e.kind for e in everything} == {"cash_movement", "commission"}


def test_list_paper_events_by_correlation_spans_a_single_cycle_regardless_of_session() -> (
    None
):
    correlation_id = f"corr-{uuid4().hex[:8]}"
    session_a = _new_session_id()
    session_b = _new_session_id()
    record_paper_event(
        session_id=session_a,
        correlation_id=correlation_id,
        kind="order_submitted",
        payload={},
        recorded_at=_AT,
    )
    record_paper_event(
        session_id=session_b,
        correlation_id=correlation_id,
        kind="order_rejected",
        payload={},
        recorded_at=_AT,
    )
    events = list_paper_events_by_correlation(correlation_id)
    assert {e.kind for e in events} == {"order_submitted", "order_rejected"}
    assert {e.session_id for e in events} == {session_a, session_b}


def test_nothing_disappears_across_many_events_of_mixed_kinds() -> None:
    session_id = _new_session_id()
    for i in range(25):
        record_paper_event(
            session_id=session_id,
            correlation_id=f"corr-{i}",
            kind="fee" if i % 2 == 0 else "swap",
            payload={"i": i},
            recorded_at=_AT,
        )
    events = list_paper_events(session_id)
    assert len(events) == 25
    assert [e.payload["i"] for e in events] == list(range(25))
