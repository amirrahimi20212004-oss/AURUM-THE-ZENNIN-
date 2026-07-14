"""Challenger lifecycle state machine (task brief "Experiment
Lifecycle": "Nothing may skip stages"). Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.challenger import (
    LifecycleError,
    archive_challenger,
    get_disposition,
    get_status,
    list_status_history,
    record_initial_draft,
    record_status_change,
)


def _challenger_id() -> str:
    return f"lifecycle-test-{uuid4().hex[:12]}"


def test_record_initial_draft_sets_status_to_draft() -> None:
    challenger_id = _challenger_id()
    record_initial_draft(challenger_id=challenger_id, at=datetime.now(UTC))
    assert get_status(challenger_id) == "draft"


def test_record_initial_draft_refuses_a_second_call() -> None:
    challenger_id = _challenger_id()
    record_initial_draft(challenger_id=challenger_id, at=datetime.now(UTC))
    with pytest.raises(LifecycleError, match="already has a lifecycle history"):
        record_initial_draft(challenger_id=challenger_id, at=datetime.now(UTC))


def test_get_status_raises_for_a_challenger_with_no_history() -> None:
    with pytest.raises(LookupError):
        get_status(_challenger_id())


def test_full_legal_chain_draft_through_promoted_to_archived() -> None:
    challenger_id = _challenger_id()
    now = datetime.now(UTC)
    record_initial_draft(challenger_id=challenger_id, at=now)
    for status in (
        "queued",
        "running",
        "completed",
        "validated",
        "promotion_candidate",
        "promoted",
    ):
        record_status_change(
            challenger_id=challenger_id, status=status, reason="progressing", at=now
        )
    assert get_status(challenger_id) == "promoted"
    archive_challenger(
        challenger_id=challenger_id, disposition="accepted", reason="promoted", at=now
    )
    assert get_status(challenger_id) == "archived"
    assert get_disposition(challenger_id) == "accepted"


def test_rejected_is_a_terminal_branch_from_validated_not_a_waypoint() -> None:
    challenger_id = _challenger_id()
    now = datetime.now(UTC)
    record_initial_draft(challenger_id=challenger_id, at=now)
    for status in ("queued", "running", "completed", "validated", "rejected"):
        record_status_change(
            challenger_id=challenger_id, status=status, reason="progressing", at=now
        )
    assert get_status(challenger_id) == "rejected"
    # Rejected must not be able to continue on to promotion_candidate.
    with pytest.raises(LifecycleError, match="illegal lifecycle transition"):
        record_status_change(
            challenger_id=challenger_id,
            status="promotion_candidate",
            reason="should not be reachable",
            at=now,
        )


def test_illegal_transition_skipping_stages_is_rejected() -> None:
    challenger_id = _challenger_id()
    now = datetime.now(UTC)
    record_initial_draft(challenger_id=challenger_id, at=now)
    with pytest.raises(LifecycleError, match="illegal lifecycle transition"):
        record_status_change(
            challenger_id=challenger_id, status="running", reason="skip queued", at=now
        )


def test_failed_is_reachable_from_running_and_archivable() -> None:
    challenger_id = _challenger_id()
    now = datetime.now(UTC)
    record_initial_draft(challenger_id=challenger_id, at=now)
    for status in ("queued", "running", "failed"):
        record_status_change(
            challenger_id=challenger_id, status=status, reason="progressing", at=now
        )
    archive_challenger(
        challenger_id=challenger_id,
        disposition="failed",
        reason="validation pipeline crashed",
        at=now,
    )
    assert get_disposition(challenger_id) == "failed"


def test_archive_challenger_refuses_accepted_disposition_unless_promoted() -> None:
    challenger_id = _challenger_id()
    now = datetime.now(UTC)
    record_initial_draft(challenger_id=challenger_id, at=now)
    for status in ("queued", "running", "completed", "validated", "rejected"):
        record_status_change(
            challenger_id=challenger_id, status=status, reason="progressing", at=now
        )
    with pytest.raises(LifecycleError, match="requires the challenger to already be"):
        archive_challenger(
            challenger_id=challenger_id,
            disposition="accepted",
            reason="wrong disposition",
            at=now,
        )


def test_get_disposition_is_none_before_archiving() -> None:
    challenger_id = _challenger_id()
    record_initial_draft(challenger_id=challenger_id, at=datetime.now(UTC))
    assert get_disposition(challenger_id) is None


def test_list_status_history_returns_every_transition_in_order() -> None:
    challenger_id = _challenger_id()
    now = datetime.now(UTC)
    record_initial_draft(challenger_id=challenger_id, at=now)
    record_status_change(
        challenger_id=challenger_id, status="queued", reason="r1", at=now
    )
    record_status_change(
        challenger_id=challenger_id, status="running", reason="r2", at=now
    )
    history = list_status_history(challenger_id)
    assert [event["status"] for event in history] == ["draft", "queued", "running"]


def test_record_status_change_refuses_an_unknown_status() -> None:
    challenger_id = _challenger_id()
    record_initial_draft(challenger_id=challenger_id, at=datetime.now(UTC))
    with pytest.raises(LifecycleError, match="status must be one of"):
        record_status_change(
            challenger_id=challenger_id,
            status="not_a_real_status",  # type: ignore[arg-type]
            reason="bad",
            at=datetime.now(UTC),
        )
