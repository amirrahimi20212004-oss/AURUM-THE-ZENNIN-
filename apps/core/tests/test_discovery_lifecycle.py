"""`discovery.lifecycle` tests. Requires a real Postgres with migrations
applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.discovery.lifecycle import (
    LifecycleError,
    approve_research_unit,
    archive_research_unit,
    get_latest_promotion_recommendation,
    get_status,
    list_status_history,
    record_initial_draft,
    record_promotion_recommendation,
    record_status_change,
)

_NOW = datetime.now(UTC)


def _unit_id() -> str:
    return f"discovery-lifecycle-test-{uuid4().hex[:12]}"


def _new_unit() -> str:
    unit_id = _unit_id()
    record_initial_draft(unit_id=unit_id, at=_NOW)
    return unit_id


def test_record_initial_draft_sets_status_to_draft() -> None:
    unit_id = _new_unit()
    assert get_status(unit_id) == "draft"


def test_record_initial_draft_refuses_a_second_call() -> None:
    unit_id = _new_unit()
    with pytest.raises(LifecycleError, match="already has a lifecycle history"):
        record_initial_draft(unit_id=unit_id, at=_NOW)


def test_get_status_raises_lookup_error_for_unknown_unit() -> None:
    with pytest.raises(LookupError):
        get_status(_unit_id())


def test_legal_transition_sequence_succeeds() -> None:
    unit_id = _new_unit()
    for status in ("backtested", "validated", "shadow", "candidate"):
        record_status_change(unit_id=unit_id, status=status, reason="test", at=_NOW)
    assert get_status(unit_id) == "candidate"


def test_illegal_transition_is_rejected() -> None:
    unit_id = _new_unit()
    with pytest.raises(LifecycleError, match="is not permitted"):
        record_status_change(
            unit_id=unit_id, status="validated", reason="skip", at=_NOW
        )


def test_rejected_is_reachable_from_draft() -> None:
    unit_id = _new_unit()
    record_status_change(unit_id=unit_id, status="rejected", reason="no edge", at=_NOW)
    assert get_status(unit_id) == "rejected"


def test_archived_is_terminal() -> None:
    unit_id = _new_unit()
    record_status_change(unit_id=unit_id, status="rejected", reason="no edge", at=_NOW)
    archive_research_unit(unit_id=unit_id, reason="cleanup", at=_NOW)
    assert get_status(unit_id) == "archived"
    with pytest.raises(LifecycleError, match="is not permitted"):
        record_status_change(unit_id=unit_id, status="draft", reason="reopen", at=_NOW)


def test_record_status_change_never_records_approved_directly() -> None:
    unit_id = _new_unit()
    for status in ("backtested", "validated", "shadow", "candidate"):
        record_status_change(unit_id=unit_id, status=status, reason="test", at=_NOW)
    with pytest.raises(LifecycleError, match="approve_research_unit"):
        record_status_change(unit_id=unit_id, status="approved", reason="test", at=_NOW)


def test_list_status_history_returns_every_transition_in_order() -> None:
    unit_id = _new_unit()
    record_status_change(unit_id=unit_id, status="backtested", reason="t1", at=_NOW)
    record_status_change(unit_id=unit_id, status="validated", reason="t2", at=_NOW)
    history = list_status_history(unit_id)
    assert [h["status"] for h in history] == ["draft", "backtested", "validated"]


# --- Promotion recommendation ------------------------------------------------------


def test_get_latest_promotion_recommendation_is_none_when_unrecorded() -> None:
    assert get_latest_promotion_recommendation(_unit_id()) is None


def test_record_and_get_latest_promotion_recommendation_round_trips() -> None:
    unit_id = _new_unit()
    record_promotion_recommendation(
        unit_id=unit_id,
        recommendation="ADVANCE_RECOMMENDED",
        reasons=("positive expectancy",),
        at=_NOW,
    )
    latest = get_latest_promotion_recommendation(unit_id)
    assert latest is not None
    recommendation, reasons = latest
    assert recommendation == "ADVANCE_RECOMMENDED"
    assert reasons == ("positive expectancy",)


# --- Human-gated approval -----------------------------------------------------------


def _advance_to_candidate(unit_id: str) -> None:
    for status in ("backtested", "validated", "shadow", "candidate"):
        record_status_change(unit_id=unit_id, status=status, reason="test", at=_NOW)


def test_approve_research_unit_refuses_empty_approved_by() -> None:
    unit_id = _new_unit()
    _advance_to_candidate(unit_id)
    record_promotion_recommendation(
        unit_id=unit_id, recommendation="ADVANCE_RECOMMENDED", reasons=("ok",), at=_NOW
    )
    with pytest.raises(LifecycleError, match="approved_by"):
        approve_research_unit(unit_id=unit_id, approved_by="  ", approval_note="ok")


def test_approve_research_unit_refuses_without_a_recorded_recommendation() -> None:
    unit_id = _new_unit()
    _advance_to_candidate(unit_id)
    with pytest.raises(LifecycleError, match="no recorded ADVANCE_RECOMMENDED"):
        approve_research_unit(
            unit_id=unit_id, approved_by="a-human", approval_note="looks good"
        )


def test_approve_research_unit_refuses_a_do_not_advance_recommendation() -> None:
    unit_id = _new_unit()
    _advance_to_candidate(unit_id)
    record_promotion_recommendation(
        unit_id=unit_id,
        recommendation="HOLD_RECOMMENDED",
        reasons=("needs more evidence",),
        at=_NOW,
    )
    with pytest.raises(LifecycleError, match="no recorded ADVANCE_RECOMMENDED"):
        approve_research_unit(
            unit_id=unit_id, approved_by="a-human", approval_note="looks good"
        )


def test_approve_research_unit_refuses_when_not_at_candidate() -> None:
    unit_id = _new_unit()
    record_promotion_recommendation(
        unit_id=unit_id, recommendation="ADVANCE_RECOMMENDED", reasons=("ok",), at=_NOW
    )
    with pytest.raises(LifecycleError, match="not at 'candidate'"):
        approve_research_unit(
            unit_id=unit_id, approved_by="a-human", approval_note="looks good"
        )


def test_approve_research_unit_succeeds_with_every_gate_cleared() -> None:
    unit_id = _new_unit()
    _advance_to_candidate(unit_id)
    record_promotion_recommendation(
        unit_id=unit_id, recommendation="ADVANCE_RECOMMENDED", reasons=("ok",), at=_NOW
    )
    approve_research_unit(
        unit_id=unit_id, approved_by="a-human", approval_note="evidence is strong"
    )
    assert get_status(unit_id) == "approved"


def test_approved_can_be_archived() -> None:
    unit_id = _new_unit()
    _advance_to_candidate(unit_id)
    record_promotion_recommendation(
        unit_id=unit_id, recommendation="ADVANCE_RECOMMENDED", reasons=("ok",), at=_NOW
    )
    approve_research_unit(
        unit_id=unit_id, approved_by="a-human", approval_note="evidence is strong"
    )
    archive_research_unit(unit_id=unit_id, reason="strategy retired")
    assert get_status(unit_id) == "archived"
