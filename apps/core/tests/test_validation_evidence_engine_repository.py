"""`validation_evidence_engine.repository` tests. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.validation_evidence_engine.events import record_event
from aurum_core.validation_evidence_engine.repository import (
    DuplicateValidationError,
    assemble_validation,
    insert_validation,
    list_by_evidence_grade,
    list_by_hypothesis,
    list_by_status,
    list_by_validation_type,
)

_NOW = datetime.now(UTC)


def _validation_id() -> str:
    return f"vee-repo-test-{uuid4().hex[:12]}"


def test_insert_validation_creates_row_with_no_events_yet() -> None:
    validation_id = _validation_id()
    insert_validation(
        validation_id=validation_id,
        related_hypothesis_id="hyp-1",
        validation_type="statistical",
        created_at=_NOW,
        notes="test note",
    )
    validation = assemble_validation(validation_id)
    assert validation.status == "pending"
    assert validation.evidence_grade is None
    assert validation.statistical_score is None
    assert validation.reviewer is None
    assert validation.related_hypothesis_id == "hyp-1"
    assert validation.notes == "test note"
    assert validation.validation_timestamp == validation.created_at


def test_insert_validation_rejects_duplicate_id() -> None:
    validation_id = _validation_id()
    insert_validation(
        validation_id=validation_id,
        related_hypothesis_id="hyp-1",
        validation_type="statistical",
        created_at=_NOW,
    )
    with pytest.raises(DuplicateValidationError):
        insert_validation(
            validation_id=validation_id,
            related_hypothesis_id="hyp-2",
            validation_type="robustness",
            created_at=_NOW,
        )


def test_insert_validation_rejects_unknown_validation_type() -> None:
    with pytest.raises(ValueError, match="validation_type"):
        insert_validation(
            validation_id=_validation_id(),
            related_hypothesis_id="hyp-1",
            validation_type="not_a_real_type",  # type: ignore[arg-type]
            created_at=_NOW,
        )


def test_insert_validation_rejects_empty_related_hypothesis_id() -> None:
    with pytest.raises(ValueError, match="related_hypothesis_id"):
        insert_validation(
            validation_id=_validation_id(),
            related_hypothesis_id="",
            validation_type="statistical",
            created_at=_NOW,
        )


def test_assemble_validation_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_validation(_validation_id())


def test_status_resolves_from_latest_event() -> None:
    validation_id = _validation_id()
    insert_validation(
        validation_id=validation_id,
        related_hypothesis_id="hyp-1",
        validation_type="statistical",
        created_at=_NOW,
    )
    record_event(
        validation_id=validation_id,
        kind="CREATED",
        payload={},
        recorded_at=_NOW,
    )
    assert assemble_validation(validation_id).status == "pending"

    record_event(
        validation_id=validation_id,
        kind="STARTED",
        payload={"reviewer": "tester"},
        recorded_at=_NOW,
    )
    validation = assemble_validation(validation_id)
    assert validation.status == "running"
    assert validation.reviewer == "tester"

    record_event(
        validation_id=validation_id,
        kind="PASSED",
        payload={
            "statistical_score": "0.9",
            "robustness_score": "0.85",
            "confidence_score": "0.95",
            "sample_size": 200,
        },
        recorded_at=_NOW,
    )
    validation = assemble_validation(validation_id)
    assert validation.status == "passed"
    assert validation.statistical_score == Decimal("0.9")
    assert validation.robustness_score == Decimal("0.85")
    assert validation.confidence_score == Decimal("0.95")
    assert validation.sample_size == 200

    record_event(
        validation_id=validation_id,
        kind="EVIDENCE_GRADE_ASSIGNED",
        payload={"evidence_grade": "grade_a"},
        recorded_at=_NOW,
    )
    validation = assemble_validation(validation_id)
    assert validation.status == "passed"  # unchanged
    assert validation.evidence_grade == "grade_a"

    record_event(
        validation_id=validation_id,
        kind="REJECTED",
        payload={"reason": "too old"},
        recorded_at=_NOW,
    )
    validation = assemble_validation(validation_id)
    assert validation.status == "rejected"
    assert validation.evidence_grade == "grade_a"  # unchanged by rejection

    record_event(
        validation_id=validation_id,
        kind="ARCHIVED",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_validation(validation_id).status == "archived"


def test_failed_records_optional_scores() -> None:
    validation_id = _validation_id()
    insert_validation(
        validation_id=validation_id,
        related_hypothesis_id="hyp-1",
        validation_type="statistical",
        created_at=_NOW,
    )
    record_event(
        validation_id=validation_id,
        kind="FAILED",
        payload={
            "reason": "crashed",
            "statistical_score": None,
            "robustness_score": None,
            "confidence_score": None,
            "sample_size": None,
        },
        recorded_at=_NOW,
    )
    validation = assemble_validation(validation_id)
    assert validation.status == "failed"
    assert validation.statistical_score is None
    assert validation.sample_size is None


def test_list_by_hypothesis_filters() -> None:
    marker = f"HYP-MARKER-{uuid4().hex[:8]}"
    validation_id = _validation_id()
    insert_validation(
        validation_id=validation_id,
        related_hypothesis_id=marker,
        validation_type="statistical",
        created_at=_NOW,
    )
    found = list_by_hypothesis(marker)
    assert [v.validation_id for v in found] == [validation_id]


def test_list_by_validation_type_filters() -> None:
    marker = f"TYPE-MARKER-{uuid4().hex[:8]}"
    validation_id = _validation_id()
    insert_validation(
        validation_id=validation_id,
        related_hypothesis_id=marker,
        validation_type="walk_forward",
        created_at=_NOW,
    )
    mine = [
        v
        for v in list_by_validation_type("walk_forward")
        if v.related_hypothesis_id == marker
    ]
    assert [v.validation_id for v in mine] == [validation_id]


def test_list_by_status_filters() -> None:
    marker = f"STATUS-MARKER-{uuid4().hex[:8]}"
    pending_id = _validation_id()
    insert_validation(
        validation_id=pending_id,
        related_hypothesis_id=marker,
        validation_type="statistical",
        created_at=_NOW,
    )
    running_id = _validation_id()
    insert_validation(
        validation_id=running_id,
        related_hypothesis_id=marker,
        validation_type="statistical",
        created_at=_NOW,
    )
    record_event(
        validation_id=running_id,
        kind="STARTED",
        payload={"reviewer": "tester"},
        recorded_at=_NOW,
    )

    pending_only = [
        v for v in list_by_status("pending") if v.related_hypothesis_id == marker
    ]
    assert [v.validation_id for v in pending_only] == [pending_id]

    running_only = [
        v for v in list_by_status("running") if v.related_hypothesis_id == marker
    ]
    assert [v.validation_id for v in running_only] == [running_id]


def test_list_by_evidence_grade_filters() -> None:
    marker = f"GRADE-MARKER-{uuid4().hex[:8]}"
    graded_id = _validation_id()
    insert_validation(
        validation_id=graded_id,
        related_hypothesis_id=marker,
        validation_type="statistical",
        created_at=_NOW,
    )
    record_event(
        validation_id=graded_id,
        kind="EVIDENCE_GRADE_ASSIGNED",
        payload={"evidence_grade": "grade_c"},
        recorded_at=_NOW,
    )
    ungraded_id = _validation_id()
    insert_validation(
        validation_id=ungraded_id,
        related_hypothesis_id=marker,
        validation_type="statistical",
        created_at=_NOW,
    )

    mine = [
        v
        for v in list_by_evidence_grade("grade_c")
        if v.related_hypothesis_id == marker
    ]
    assert [v.validation_id for v in mine] == [graded_id]
