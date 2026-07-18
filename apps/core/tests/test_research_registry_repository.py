"""`research_registry.repository` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.research_registry.events import record_event
from aurum_core.research_registry.repository import (
    DuplicateExperimentError,
    DuplicateResultError,
    assemble_experiment,
    assemble_result,
    insert_experiment,
    insert_result,
    list_approved,
    list_archived,
    list_by_hypothesis,
    list_by_module,
    list_by_relationship,
    list_by_status,
    list_experiments,
    list_recently_completed,
    list_rejected,
    list_results_by_experiment,
)

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"rr-repo-test-{uuid4().hex[:12]}"


def test_insert_experiment_creates_row_with_no_events_yet() -> None:
    experiment_id = _id()
    insert_experiment(
        experiment_id=experiment_id,
        experiment_name="test experiment",
        experiment_type="x",
        source_module="hypothesis_engine",
        created_at=_NOW,
        related_hypothesis="hyp-1",
        notes="test note",
    )
    experiment = assemble_experiment(experiment_id)
    assert experiment.status == "created"
    assert experiment.experiment_name == "test experiment"
    assert experiment.related_hypothesis == "hyp-1"
    assert experiment.notes == "test note"
    assert experiment.started_at is None
    assert experiment.completed_at is None
    assert experiment.evidence_references == ()


def test_insert_experiment_rejects_duplicate_id() -> None:
    experiment_id = _id()
    insert_experiment(
        experiment_id=experiment_id,
        experiment_name="a",
        experiment_type="x",
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    with pytest.raises(DuplicateExperimentError):
        insert_experiment(
            experiment_id=experiment_id,
            experiment_name="b",
            experiment_type="y",
            source_module="market_universe",
            created_at=_NOW,
        )


def test_insert_experiment_rejects_blank_experiment_name() -> None:
    with pytest.raises(ValueError, match="experiment_name"):
        insert_experiment(
            experiment_id=_id(),
            experiment_name="  ",
            experiment_type="x",
            source_module="hypothesis_engine",
            created_at=_NOW,
        )


def test_insert_experiment_rejects_blank_source_module() -> None:
    with pytest.raises(ValueError, match="source_module"):
        insert_experiment(
            experiment_id=_id(),
            experiment_name="a",
            experiment_type="x",
            source_module=" ",
            created_at=_NOW,
        )


def test_insert_experiment_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="created_at"):
        insert_experiment(
            experiment_id=_id(),
            experiment_name="a",
            experiment_type="x",
            source_module="hypothesis_engine",
            created_at=datetime(2024, 1, 1),
        )


def test_assemble_experiment_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_experiment(_id())


def test_status_and_timestamps_resolve_from_latest_event() -> None:
    experiment_id = _id()
    insert_experiment(
        experiment_id=experiment_id,
        experiment_name="a",
        experiment_type="x",
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    record_event(
        experiment_id=experiment_id, kind="CREATED", payload={}, recorded_at=_NOW
    )
    assert assemble_experiment(experiment_id).status == "created"

    record_event(
        experiment_id=experiment_id, kind="STARTED", payload={}, recorded_at=_NOW
    )
    experiment = assemble_experiment(experiment_id)
    assert experiment.status == "running"
    assert experiment.started_at == _NOW

    record_event(
        experiment_id=experiment_id, kind="COMPLETED", payload={}, recorded_at=_NOW
    )
    experiment = assemble_experiment(experiment_id)
    assert experiment.status == "completed"
    assert experiment.completed_at == _NOW

    record_event(
        experiment_id=experiment_id, kind="REVIEWED", payload={}, recorded_at=_NOW
    )
    assert assemble_experiment(experiment_id).status == "reviewed"

    record_event(
        experiment_id=experiment_id,
        kind="APPROVED",
        payload={"approved_by": "tester"},
        recorded_at=_NOW,
    )
    assert assemble_experiment(experiment_id).status == "approved"

    record_event(
        experiment_id=experiment_id,
        kind="ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_experiment(experiment_id).status == "archived"


def test_evidence_attached_event_never_changes_status() -> None:
    experiment_id = _id()
    insert_experiment(
        experiment_id=experiment_id,
        experiment_name="a",
        experiment_type="x",
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    record_event(
        experiment_id=experiment_id,
        kind="EVIDENCE_ATTACHED",
        payload={
            "references": [
                {"kind": "market_universe", "reference_id": "mu-1", "description": None}
            ]
        },
        recorded_at=_NOW,
    )
    experiment = assemble_experiment(experiment_id)
    assert experiment.status == "created"
    assert len(experiment.evidence_references) == 1


def test_result_recorded_event_never_changes_status() -> None:
    experiment_id = _id()
    insert_experiment(
        experiment_id=experiment_id,
        experiment_name="a",
        experiment_type="x",
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    record_event(
        experiment_id=experiment_id, kind="STARTED", payload={}, recorded_at=_NOW
    )
    record_event(
        experiment_id=experiment_id, kind="COMPLETED", payload={}, recorded_at=_NOW
    )
    record_event(
        experiment_id=experiment_id,
        kind="RESULT_RECORDED",
        payload={"result_id": "r-1", "outcome": "x"},
        recorded_at=_NOW,
    )
    assert assemble_experiment(experiment_id).status == "completed"  # unchanged


def test_list_by_status_filters() -> None:
    marker = f"status-marker-{uuid4().hex[:8]}"
    created_id = _id()
    insert_experiment(
        experiment_id=created_id,
        experiment_name="a",
        experiment_type=marker,
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    running_id = _id()
    insert_experiment(
        experiment_id=running_id,
        experiment_name="a",
        experiment_type=marker,
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    record_event(experiment_id=running_id, kind="STARTED", payload={}, recorded_at=_NOW)

    created_only = [e for e in list_by_status("created") if e.experiment_type == marker]
    assert [e.experiment_id for e in created_only] == [created_id]

    running_only = [e for e in list_by_status("running") if e.experiment_type == marker]
    assert [e.experiment_id for e in running_only] == [running_id]


def test_list_by_module_filters() -> None:
    marker = f"module-{uuid4().hex[:8]}"
    experiment_id = _id()
    insert_experiment(
        experiment_id=experiment_id,
        experiment_name="a",
        experiment_type="x",
        source_module=marker,
        created_at=_NOW,
    )
    found = list_by_module(marker)
    assert [e.experiment_id for e in found] == [experiment_id]


def test_list_by_hypothesis_filters() -> None:
    marker = f"hyp-{uuid4().hex[:8]}"
    experiment_id = _id()
    insert_experiment(
        experiment_id=experiment_id,
        experiment_name="a",
        experiment_type="x",
        source_module="hypothesis_engine",
        created_at=_NOW,
        related_hypothesis=marker,
    )
    found = list_by_hypothesis(marker)
    assert [e.experiment_id for e in found] == [experiment_id]


def test_list_by_relationship_filters() -> None:
    marker = f"rel-{uuid4().hex[:8]}"
    experiment_id = _id()
    insert_experiment(
        experiment_id=experiment_id,
        experiment_name="a",
        experiment_type="x",
        source_module="hypothesis_engine",
        created_at=_NOW,
        related_relationship=marker,
    )
    found = list_by_relationship(marker)
    assert [e.experiment_id for e in found] == [experiment_id]


def test_list_recently_completed_filters_by_cutoff() -> None:
    experiment_id = _id()
    insert_experiment(
        experiment_id=experiment_id,
        experiment_name="a",
        experiment_type="x",
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    record_event(
        experiment_id=experiment_id, kind="STARTED", payload={}, recorded_at=_NOW
    )
    record_event(
        experiment_id=experiment_id, kind="COMPLETED", payload={}, recorded_at=_NOW
    )
    assert experiment_id in {e.experiment_id for e in list_recently_completed(_NOW)}
    future_cutoff = datetime(2999, 1, 1, tzinfo=UTC)
    assert experiment_id not in {
        e.experiment_id for e in list_recently_completed(future_cutoff)
    }


def test_list_approved_filters() -> None:
    experiment_id = _id()
    insert_experiment(
        experiment_id=experiment_id,
        experiment_name="a",
        experiment_type="x",
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    record_event(
        experiment_id=experiment_id, kind="STARTED", payload={}, recorded_at=_NOW
    )
    record_event(
        experiment_id=experiment_id, kind="COMPLETED", payload={}, recorded_at=_NOW
    )
    record_event(
        experiment_id=experiment_id, kind="REVIEWED", payload={}, recorded_at=_NOW
    )
    record_event(
        experiment_id=experiment_id,
        kind="APPROVED",
        payload={"approved_by": "tester"},
        recorded_at=_NOW,
    )
    assert experiment_id in {e.experiment_id for e in list_approved()}


def test_list_rejected_filters() -> None:
    experiment_id = _id()
    insert_experiment(
        experiment_id=experiment_id,
        experiment_name="a",
        experiment_type="x",
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    record_event(
        experiment_id=experiment_id, kind="STARTED", payload={}, recorded_at=_NOW
    )
    record_event(
        experiment_id=experiment_id, kind="COMPLETED", payload={}, recorded_at=_NOW
    )
    record_event(
        experiment_id=experiment_id, kind="REVIEWED", payload={}, recorded_at=_NOW
    )
    record_event(
        experiment_id=experiment_id,
        kind="REJECTED",
        payload={"reason": "insufficient"},
        recorded_at=_NOW,
    )
    assert experiment_id in {e.experiment_id for e in list_rejected()}


def test_list_archived_filters() -> None:
    experiment_id = _id()
    insert_experiment(
        experiment_id=experiment_id,
        experiment_name="a",
        experiment_type="x",
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    record_event(
        experiment_id=experiment_id,
        kind="ARCHIVED",
        payload={"reason": "shelved"},
        recorded_at=_NOW,
    )
    assert experiment_id in {e.experiment_id for e in list_archived()}


def test_list_experiments_with_no_filters_includes_created_experiment() -> None:
    experiment_id = _id()
    insert_experiment(
        experiment_id=experiment_id,
        experiment_name="a",
        experiment_type="x",
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    assert experiment_id in {e.experiment_id for e in list_experiments()}


def test_insert_result_creates_row() -> None:
    experiment_id = _id()
    insert_experiment(
        experiment_id=experiment_id,
        experiment_name="a",
        experiment_type="x",
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    result_id = _id()
    insert_result(
        result_id=result_id,
        experiment_id=experiment_id,
        outcome="supports_hypothesis",
        confidence=Decimal("0.65"),
        validation_status="grade_b",
        summary="test summary",
        evidence_references=(),
        created_at=_NOW,
    )
    result = assemble_result(result_id)
    assert result.experiment_id == experiment_id
    assert result.outcome == "supports_hypothesis"
    assert result.confidence == Decimal("0.65")
    assert result.validation_status == "grade_b"
    assert result.summary == "test summary"
    assert result.evidence_references == ()


def test_insert_result_rejects_duplicate_id() -> None:
    experiment_id = _id()
    insert_experiment(
        experiment_id=experiment_id,
        experiment_name="a",
        experiment_type="x",
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    result_id = _id()
    insert_result(
        result_id=result_id,
        experiment_id=experiment_id,
        outcome="a",
        confidence=Decimal("0.5"),
        validation_status="x",
        summary="d",
        evidence_references=(),
        created_at=_NOW,
    )
    with pytest.raises(DuplicateResultError):
        insert_result(
            result_id=result_id,
            experiment_id=experiment_id,
            outcome="b",
            confidence=Decimal("0.6"),
            validation_status="y",
            summary="d2",
            evidence_references=(),
            created_at=_NOW,
        )


def test_insert_result_rejects_blank_outcome() -> None:
    experiment_id = _id()
    insert_experiment(
        experiment_id=experiment_id,
        experiment_name="a",
        experiment_type="x",
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    with pytest.raises(ValueError, match="outcome"):
        insert_result(
            result_id=_id(),
            experiment_id=experiment_id,
            outcome=" ",
            confidence=Decimal("0.5"),
            validation_status="x",
            summary="d",
            evidence_references=(),
            created_at=_NOW,
        )


def test_assemble_result_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_result(_id())


def test_list_results_by_experiment_filters() -> None:
    experiment_id = _id()
    insert_experiment(
        experiment_id=experiment_id,
        experiment_name="a",
        experiment_type="x",
        source_module="hypothesis_engine",
        created_at=_NOW,
    )
    result_id = _id()
    insert_result(
        result_id=result_id,
        experiment_id=experiment_id,
        outcome="a",
        confidence=Decimal("0.5"),
        validation_status="x",
        summary="d",
        evidence_references=(),
        created_at=_NOW,
    )
    found = list_results_by_experiment(experiment_id)
    assert [r.result_id for r in found] == [result_id]
