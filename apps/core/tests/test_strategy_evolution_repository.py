"""`strategy_evolution.repository` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.strategy_evolution.events import record_event
from aurum_core.strategy_evolution.repository import (
    DuplicateEvaluationError,
    DuplicateRevisionError,
    DuplicateStrategyError,
    assemble_evaluation,
    assemble_revision,
    assemble_strategy,
    insert_evaluation,
    insert_revision,
    insert_strategy,
    list_archived,
    list_awaiting_review,
    list_by_experiment,
    list_by_hypothesis,
    list_by_relationship,
    list_by_status,
    list_evaluations_by_strategy,
    list_latest_revisions,
    list_promoted,
    list_rejected,
    list_revisions_by_strategy,
    list_strategies,
)

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"se-repo-test-{uuid4().hex[:12]}"


def test_insert_strategy_creates_row_with_no_events_yet() -> None:
    strategy_id = _id()
    insert_strategy(
        strategy_id=strategy_id,
        name="test strategy",
        version="1.0",
        created_at=_NOW,
        source_hypothesis="hyp-1",
        notes="test note",
    )
    strategy = assemble_strategy(strategy_id)
    assert strategy.status == "candidate"
    assert strategy.name == "test strategy"
    assert strategy.source_hypothesis == "hyp-1"
    assert strategy.notes == "test note"
    assert strategy.evidence_references == ()


def test_insert_strategy_rejects_duplicate_id() -> None:
    strategy_id = _id()
    insert_strategy(strategy_id=strategy_id, name="a", version="1.0", created_at=_NOW)
    with pytest.raises(DuplicateStrategyError):
        insert_strategy(
            strategy_id=strategy_id, name="b", version="2.0", created_at=_NOW
        )


def test_insert_strategy_rejects_blank_name() -> None:
    with pytest.raises(ValueError, match="name"):
        insert_strategy(strategy_id=_id(), name="  ", version="1.0", created_at=_NOW)


def test_insert_strategy_rejects_blank_version() -> None:
    with pytest.raises(ValueError, match="version"):
        insert_strategy(strategy_id=_id(), name="a", version=" ", created_at=_NOW)


def test_insert_strategy_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="created_at"):
        insert_strategy(
            strategy_id=_id(),
            name="a",
            version="1.0",
            created_at=datetime(2024, 1, 1),
        )


def test_assemble_strategy_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_strategy(_id())


def test_status_resolves_from_latest_event() -> None:
    strategy_id = _id()
    insert_strategy(strategy_id=strategy_id, name="a", version="1.0", created_at=_NOW)
    record_event(strategy_id=strategy_id, kind="CREATED", payload={}, recorded_at=_NOW)
    assert assemble_strategy(strategy_id).status == "candidate"

    record_event(
        strategy_id=strategy_id,
        kind="REVISED",
        payload={"revision_id": "r-1", "revision_number": 1},
        recorded_at=_NOW,
    )
    assert assemble_strategy(strategy_id).status == "draft"

    record_event(
        strategy_id=strategy_id,
        kind="REVISED",
        payload={"revision_id": "r-2", "revision_number": 2},
        recorded_at=_NOW,
    )
    assert assemble_strategy(strategy_id).status == "draft"  # unchanged by 2nd revision

    record_event(
        strategy_id=strategy_id, kind="SUBMITTED", payload={}, recorded_at=_NOW
    )
    assert assemble_strategy(strategy_id).status == "under_review"

    record_event(
        strategy_id=strategy_id, kind="VALIDATED", payload={}, recorded_at=_NOW
    )
    assert assemble_strategy(strategy_id).status == "validated"

    record_event(
        strategy_id=strategy_id,
        kind="PROMOTED",
        payload={"promoted_by": "tester"},
        recorded_at=_NOW,
    )
    assert assemble_strategy(strategy_id).status == "promoted"

    record_event(
        strategy_id=strategy_id,
        kind="ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_strategy(strategy_id).status == "archived"


def test_evidence_attached_event_never_changes_status() -> None:
    strategy_id = _id()
    insert_strategy(strategy_id=strategy_id, name="a", version="1.0", created_at=_NOW)
    record_event(
        strategy_id=strategy_id,
        kind="EVIDENCE_ATTACHED",
        payload={
            "references": [
                {"kind": "market_universe", "reference_id": "mu-1", "description": None}
            ]
        },
        recorded_at=_NOW,
    )
    strategy = assemble_strategy(strategy_id)
    assert strategy.status == "candidate"
    assert len(strategy.evidence_references) == 1


def test_evaluation_recorded_event_never_changes_status() -> None:
    strategy_id = _id()
    insert_strategy(strategy_id=strategy_id, name="a", version="1.0", created_at=_NOW)
    record_event(
        strategy_id=strategy_id,
        kind="REVISED",
        payload={"revision_id": "r-1", "revision_number": 1},
        recorded_at=_NOW,
    )
    record_event(
        strategy_id=strategy_id, kind="SUBMITTED", payload={}, recorded_at=_NOW
    )
    record_event(
        strategy_id=strategy_id,
        kind="EVALUATION_RECORDED",
        payload={"evaluation_id": "e-1", "result": "x"},
        recorded_at=_NOW,
    )
    assert assemble_strategy(strategy_id).status == "under_review"  # unchanged


def test_list_by_status_filters() -> None:
    marker = f"status-marker-{uuid4().hex[:8]}"
    candidate_id = _id()
    insert_strategy(
        strategy_id=candidate_id, name=marker, version="1.0", created_at=_NOW
    )
    draft_id = _id()
    insert_strategy(strategy_id=draft_id, name=marker, version="1.0", created_at=_NOW)
    record_event(
        strategy_id=draft_id,
        kind="REVISED",
        payload={"revision_id": "r-1", "revision_number": 1},
        recorded_at=_NOW,
    )

    candidate_only = [s for s in list_by_status("candidate") if s.name == marker]
    assert [s.strategy_id for s in candidate_only] == [candidate_id]

    draft_only = [s for s in list_by_status("draft") if s.name == marker]
    assert [s.strategy_id for s in draft_only] == [draft_id]


def test_list_by_hypothesis_filters() -> None:
    marker = f"hyp-{uuid4().hex[:8]}"
    strategy_id = _id()
    insert_strategy(
        strategy_id=strategy_id,
        name="a",
        version="1.0",
        created_at=_NOW,
        source_hypothesis=marker,
    )
    found = list_by_hypothesis(marker)
    assert [s.strategy_id for s in found] == [strategy_id]


def test_list_by_relationship_filters() -> None:
    marker = f"rel-{uuid4().hex[:8]}"
    strategy_id = _id()
    insert_strategy(
        strategy_id=strategy_id,
        name="a",
        version="1.0",
        created_at=_NOW,
        source_relationship=marker,
    )
    found = list_by_relationship(marker)
    assert [s.strategy_id for s in found] == [strategy_id]


def test_list_by_experiment_filters() -> None:
    marker = f"exp-{uuid4().hex[:8]}"
    strategy_id = _id()
    insert_strategy(
        strategy_id=strategy_id,
        name="a",
        version="1.0",
        created_at=_NOW,
        experiment_id=marker,
    )
    found = list_by_experiment(marker)
    assert [s.strategy_id for s in found] == [strategy_id]


def test_list_promoted_filters() -> None:
    strategy_id = _id()
    insert_strategy(strategy_id=strategy_id, name="a", version="1.0", created_at=_NOW)
    record_event(
        strategy_id=strategy_id,
        kind="REVISED",
        payload={"revision_id": "r-1", "revision_number": 1},
        recorded_at=_NOW,
    )
    record_event(
        strategy_id=strategy_id, kind="SUBMITTED", payload={}, recorded_at=_NOW
    )
    record_event(
        strategy_id=strategy_id, kind="VALIDATED", payload={}, recorded_at=_NOW
    )
    record_event(
        strategy_id=strategy_id,
        kind="PROMOTED",
        payload={"promoted_by": "tester"},
        recorded_at=_NOW,
    )
    assert strategy_id in {s.strategy_id for s in list_promoted()}


def test_list_rejected_filters() -> None:
    strategy_id = _id()
    insert_strategy(strategy_id=strategy_id, name="a", version="1.0", created_at=_NOW)
    record_event(
        strategy_id=strategy_id,
        kind="REVISED",
        payload={"revision_id": "r-1", "revision_number": 1},
        recorded_at=_NOW,
    )
    record_event(
        strategy_id=strategy_id, kind="SUBMITTED", payload={}, recorded_at=_NOW
    )
    record_event(
        strategy_id=strategy_id, kind="VALIDATED", payload={}, recorded_at=_NOW
    )
    record_event(
        strategy_id=strategy_id,
        kind="REJECTED",
        payload={"reason": "insufficient"},
        recorded_at=_NOW,
    )
    assert strategy_id in {s.strategy_id for s in list_rejected()}


def test_list_archived_filters() -> None:
    strategy_id = _id()
    insert_strategy(strategy_id=strategy_id, name="a", version="1.0", created_at=_NOW)
    record_event(
        strategy_id=strategy_id,
        kind="ARCHIVED",
        payload={"reason": "shelved"},
        recorded_at=_NOW,
    )
    assert strategy_id in {s.strategy_id for s in list_archived()}


def test_list_awaiting_review_filters() -> None:
    strategy_id = _id()
    insert_strategy(strategy_id=strategy_id, name="a", version="1.0", created_at=_NOW)
    record_event(
        strategy_id=strategy_id,
        kind="REVISED",
        payload={"revision_id": "r-1", "revision_number": 1},
        recorded_at=_NOW,
    )
    record_event(
        strategy_id=strategy_id, kind="SUBMITTED", payload={}, recorded_at=_NOW
    )
    assert strategy_id in {s.strategy_id for s in list_awaiting_review()}


def test_list_strategies_with_no_filters_includes_created_strategy() -> None:
    strategy_id = _id()
    insert_strategy(strategy_id=strategy_id, name="a", version="1.0", created_at=_NOW)
    assert strategy_id in {s.strategy_id for s in list_strategies()}


def test_insert_revision_creates_row() -> None:
    strategy_id = _id()
    insert_strategy(strategy_id=strategy_id, name="a", version="1.0", created_at=_NOW)
    revision_id = _id()
    insert_revision(
        revision_id=revision_id,
        strategy_id=strategy_id,
        revision_number=1,
        reason="test reason",
        parameter_reference="param-1",
        dataset_reference="ds-1",
        created_at=_NOW,
    )
    revision = assemble_revision(revision_id)
    assert revision.strategy_id == strategy_id
    assert revision.revision_number == 1
    assert revision.reason == "test reason"
    assert revision.parameter_reference == "param-1"
    assert revision.dataset_reference == "ds-1"


def test_insert_revision_rejects_duplicate_id() -> None:
    strategy_id = _id()
    insert_strategy(strategy_id=strategy_id, name="a", version="1.0", created_at=_NOW)
    revision_id = _id()
    insert_revision(
        revision_id=revision_id,
        strategy_id=strategy_id,
        revision_number=1,
        reason="a",
        created_at=_NOW,
    )
    with pytest.raises(DuplicateRevisionError):
        insert_revision(
            revision_id=revision_id,
            strategy_id=strategy_id,
            revision_number=2,
            reason="b",
            created_at=_NOW,
        )


def test_insert_revision_rejects_blank_reason() -> None:
    strategy_id = _id()
    insert_strategy(strategy_id=strategy_id, name="a", version="1.0", created_at=_NOW)
    with pytest.raises(ValueError, match="reason"):
        insert_revision(
            revision_id=_id(),
            strategy_id=strategy_id,
            revision_number=1,
            reason=" ",
            created_at=_NOW,
        )


def test_assemble_revision_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_revision(_id())


def test_list_revisions_by_strategy_orders_by_revision_number() -> None:
    strategy_id = _id()
    insert_strategy(strategy_id=strategy_id, name="a", version="1.0", created_at=_NOW)
    first_id = _id()
    second_id = _id()
    insert_revision(
        revision_id=second_id,
        strategy_id=strategy_id,
        revision_number=2,
        reason="second",
        created_at=_NOW,
    )
    insert_revision(
        revision_id=first_id,
        strategy_id=strategy_id,
        revision_number=1,
        reason="first",
        created_at=_NOW,
    )
    found = list_revisions_by_strategy(strategy_id)
    assert [r.revision_id for r in found] == [first_id, second_id]


def test_list_latest_revisions_returns_highest_per_strategy() -> None:
    strategy_id = _id()
    insert_strategy(strategy_id=strategy_id, name="a", version="1.0", created_at=_NOW)
    first_id = _id()
    latest_id = _id()
    insert_revision(
        revision_id=first_id,
        strategy_id=strategy_id,
        revision_number=1,
        reason="first",
        created_at=_NOW,
    )
    insert_revision(
        revision_id=latest_id,
        strategy_id=strategy_id,
        revision_number=2,
        reason="latest",
        created_at=_NOW,
    )
    latest_by_strategy = {r.strategy_id: r for r in list_latest_revisions()}
    assert latest_by_strategy[strategy_id].revision_id == latest_id


def test_insert_evaluation_creates_row() -> None:
    strategy_id = _id()
    insert_strategy(strategy_id=strategy_id, name="a", version="1.0", created_at=_NOW)
    evaluation_id = _id()
    insert_evaluation(
        evaluation_id=evaluation_id,
        strategy_id=strategy_id,
        result="supports_promotion",
        confidence=Decimal("0.7"),
        summary="test summary",
        validation_reference="val-1",
        monte_carlo_reference="mc-1",
        behavioural_reference="bf-1",
        created_at=_NOW,
    )
    evaluation = assemble_evaluation(evaluation_id)
    assert evaluation.strategy_id == strategy_id
    assert evaluation.result == "supports_promotion"
    assert evaluation.confidence == Decimal("0.7")
    assert evaluation.summary == "test summary"
    assert evaluation.validation_reference == "val-1"


def test_insert_evaluation_rejects_duplicate_id() -> None:
    strategy_id = _id()
    insert_strategy(strategy_id=strategy_id, name="a", version="1.0", created_at=_NOW)
    evaluation_id = _id()
    insert_evaluation(
        evaluation_id=evaluation_id,
        strategy_id=strategy_id,
        result="a",
        confidence=Decimal("0.5"),
        summary="d",
        created_at=_NOW,
    )
    with pytest.raises(DuplicateEvaluationError):
        insert_evaluation(
            evaluation_id=evaluation_id,
            strategy_id=strategy_id,
            result="b",
            confidence=Decimal("0.6"),
            summary="d2",
            created_at=_NOW,
        )


def test_insert_evaluation_rejects_blank_result() -> None:
    strategy_id = _id()
    insert_strategy(strategy_id=strategy_id, name="a", version="1.0", created_at=_NOW)
    with pytest.raises(ValueError, match="result"):
        insert_evaluation(
            evaluation_id=_id(),
            strategy_id=strategy_id,
            result=" ",
            confidence=Decimal("0.5"),
            summary="d",
            created_at=_NOW,
        )


def test_assemble_evaluation_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_evaluation(_id())


def test_list_evaluations_by_strategy_filters() -> None:
    strategy_id = _id()
    insert_strategy(strategy_id=strategy_id, name="a", version="1.0", created_at=_NOW)
    evaluation_id = _id()
    insert_evaluation(
        evaluation_id=evaluation_id,
        strategy_id=strategy_id,
        result="a",
        confidence=Decimal("0.5"),
        summary="d",
        created_at=_NOW,
    )
    found = list_evaluations_by_strategy(strategy_id)
    assert [e.evaluation_id for e in found] == [evaluation_id]
