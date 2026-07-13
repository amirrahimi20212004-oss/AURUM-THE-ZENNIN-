"""`shadow.events` tests (`docs/19` §3; ADR-0013 Part C): the Shadow
Decision Log's "nothing disappears" guarantee — every decision kind is
persisted regardless of outcome, append-only, in recorded order.
Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.shadow.events import (
    DECISION_KINDS,
    list_shadow_events,
    list_shadow_events_by_correlation,
    record_candidate,
    record_no_trade,
    record_promotion_recommendation,
    record_rejected_candidate,
    record_research_approval,
    record_risk_veto,
    record_shadow_event,
    record_validation_result,
)
from aurum_core.shadow.session import start_shadow_session

_AT = datetime(2026, 1, 8, 0, 0, tzinfo=UTC)


def _new_session_id() -> str:
    session = start_shadow_session(
        provider="fixture",
        instrument=f"XAU/USD-EVENTS-{uuid4().hex[:8]}",
        strategy_versions={"fixture-strategy": "v1"},
        feature_engine_version="fe-v1",
        feature_vector_schema_version="fv-v3",
        risk_profile_version=f"test-{uuid4().hex[:8]}",
        validation_gates_version="gates-v1-research-defaults",
        promotion_logic_version="v1",
        system_version="aurum-core-v1",
        application_commit_hash="deadbeef",
        start_time=_AT,
    )
    return session.session_id


def test_decision_kinds_are_exactly_the_seven_named_in_docs_19() -> None:
    assert {
        "no_trade",
        "candidate",
        "rejected_candidate",
        "risk_veto",
        "research_approval",
        "validation_result",
        "promotion_recommendation",
    } == DECISION_KINDS


def test_record_shadow_event_rejects_empty_session_id() -> None:
    with pytest.raises(ValueError, match="session_id"):
        record_shadow_event(
            session_id="",
            correlation_id=None,
            kind="alert",
            payload={},
            recorded_at=_AT,
        )


def test_record_shadow_event_rejects_empty_kind() -> None:
    session_id = _new_session_id()
    with pytest.raises(ValueError, match="kind"):
        record_shadow_event(
            session_id=session_id,
            correlation_id=None,
            kind="",
            payload={},
            recorded_at=_AT,
        )


def test_record_shadow_event_rejects_naive_datetime() -> None:
    session_id = _new_session_id()
    with pytest.raises(ValueError, match="timezone-aware"):
        record_shadow_event(
            session_id=session_id,
            correlation_id=None,
            kind="alert",
            payload={},
            recorded_at=datetime(2026, 1, 8, 0, 0),
        )


def test_list_shadow_events_returns_events_in_recorded_order() -> None:
    session_id = _new_session_id()
    correlation_id = f"corr-{uuid4().hex[:8]}"
    record_no_trade(
        session_id=session_id,
        correlation_id=correlation_id,
        reason_codes=("NO_SETUP",),
        evaluation_time=_AT,
    )
    record_candidate(
        session_id=session_id,
        correlation_id=correlation_id,
        setup_id="setup-1",
        strategy_id="strat-a",
        strategy_version="v1",
        direction="long",
        entry_price="1900.00",
        stop_price="1895.00",
        target_price="1910.00",
        regime_reference=None,
        feature_vector_reference=None,
        evaluation_time=_AT,
    )
    events = list_shadow_events(session_id)
    assert [e.kind for e in events] == ["no_trade", "candidate"]


def test_list_shadow_events_kind_filter_never_hides_other_kinds_from_the_full_list() -> (
    None
):
    """ "Nothing disappears": filtering by `kind` is a caller convenience,
    never a deletion — the unfiltered list must still show everything."""
    session_id = _new_session_id()
    correlation_id = f"corr-{uuid4().hex[:8]}"
    record_no_trade(
        session_id=session_id,
        correlation_id=correlation_id,
        reason_codes=("NO_SETUP",),
        evaluation_time=_AT,
    )
    record_risk_veto(
        session_id=session_id,
        correlation_id=correlation_id,
        candidate_params_hash="hash-1",
        risk_profile_version="rp-v1",
        reason_codes=("MAX_OPEN_RISK",),
        evaluation_time=_AT,
    )
    only_vetoes = list_shadow_events(session_id, kind="risk_veto")
    assert [e.kind for e in only_vetoes] == ["risk_veto"]
    everything = list_shadow_events(session_id)
    assert {e.kind for e in everything} == {"no_trade", "risk_veto"}


def test_every_decision_kind_constructor_persists_its_named_kind() -> None:
    session_id = _new_session_id()
    correlation_id = f"corr-{uuid4().hex[:8]}"
    record_no_trade(
        session_id=session_id,
        correlation_id=correlation_id,
        reason_codes=("NO_SETUP",),
        evaluation_time=_AT,
    )
    record_candidate(
        session_id=session_id,
        correlation_id=correlation_id,
        setup_id="setup-1",
        strategy_id="strat-a",
        strategy_version="v1",
        direction="long",
        entry_price="1900.00",
        stop_price="1895.00",
        target_price="1910.00",
        regime_reference="regime-ref-1",
        feature_vector_reference=None,
        evaluation_time=_AT,
    )
    record_rejected_candidate(
        session_id=session_id,
        correlation_id=correlation_id,
        setup_id="setup-2",
        strategy_id="strat-b",
        reason_codes=("DUPLICATE_LEG",),
        stage="validation",
        evaluation_time=_AT,
    )
    record_risk_veto(
        session_id=session_id,
        correlation_id=correlation_id,
        candidate_params_hash="hash-1",
        risk_profile_version="rp-v1",
        reason_codes=("MAX_OPEN_RISK",),
        evaluation_time=_AT,
    )
    record_research_approval(
        session_id=session_id,
        correlation_id=correlation_id,
        candidate_params_hash="hash-2",
        risk_profile_version="rp-v1",
        approved_size="1.0000",
        approved_r_multiple="2.0000",
        calculation_fingerprint="fp-1",
        evaluation_time=_AT,
    )
    record_validation_result(
        session_id=session_id,
        correlation_id=correlation_id,
        stage="VG-01",
        verdict="pass",
        reasons=(),
        evaluation_time=_AT,
    )
    record_promotion_recommendation(
        session_id=session_id,
        correlation_id=correlation_id,
        recommendation="continue_research",
        reasons=("INSUFFICIENT_SAMPLE_SIZE",),
        evaluation_time=_AT,
    )
    events = list_shadow_events(session_id)
    assert [e.kind for e in events] == [
        "no_trade",
        "candidate",
        "rejected_candidate",
        "risk_veto",
        "research_approval",
        "validation_result",
        "promotion_recommendation",
    ]
    candidate_event = next(e for e in events if e.kind == "candidate")
    assert candidate_event.payload["setup_id"] == "setup-1"
    assert candidate_event.payload["entry_price"] == "1900.00"
    rejected_event = next(e for e in events if e.kind == "rejected_candidate")
    assert rejected_event.payload["stage"] == "validation"
    approval_event = next(e for e in events if e.kind == "research_approval")
    assert approval_event.payload["approved_size"] == "1.0000"
    promotion_event = next(e for e in events if e.kind == "promotion_recommendation")
    assert promotion_event.payload["recommendation"] == "continue_research"


def test_list_shadow_events_by_correlation_spans_a_single_cycle_regardless_of_session() -> (
    None
):
    correlation_id = f"corr-{uuid4().hex[:8]}"
    session_a = _new_session_id()
    session_b = _new_session_id()
    record_no_trade(
        session_id=session_a,
        correlation_id=correlation_id,
        reason_codes=("NO_SETUP",),
        evaluation_time=_AT,
    )
    record_risk_veto(
        session_id=session_b,
        correlation_id=correlation_id,
        candidate_params_hash="hash-1",
        risk_profile_version="rp-v1",
        reason_codes=("MAX_OPEN_RISK",),
        evaluation_time=_AT,
    )
    events = list_shadow_events_by_correlation(correlation_id)
    assert {e.kind for e in events} == {"no_trade", "risk_veto"}
    assert {e.session_id for e in events} == {session_a, session_b}


def test_nothing_disappears_across_many_events_of_mixed_kinds() -> None:
    """Property-style: recording N events of arbitrary kinds always
    yields exactly N events back, in the order recorded, never
    deduplicated, filtered, or dropped."""
    session_id = _new_session_id()
    for i in range(25):
        record_shadow_event(
            session_id=session_id,
            correlation_id=f"corr-{i}",
            kind="alert" if i % 2 == 0 else "operational_metric",
            payload={"i": i},
            recorded_at=_AT,
        )
    events = list_shadow_events(session_id)
    assert len(events) == 25
    assert [e.payload["i"] for e in events] == list(range(25))
