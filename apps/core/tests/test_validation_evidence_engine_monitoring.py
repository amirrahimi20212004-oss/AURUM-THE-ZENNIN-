"""`validation_evidence_engine.monitoring` tests. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.validation_evidence_engine.lifecycle import LifecycleError
from aurum_core.validation_evidence_engine.monitoring import (
    archive_validation,
    assign_evidence_grade,
    fail_validation,
    pass_validation,
    reject_validation,
    start_validation,
    summarize_monitoring,
)
from aurum_core.validation_evidence_engine.repository import Validation
from aurum_core.validation_evidence_engine.validation import create_validation

_NOW = datetime.now(UTC)


def _validation_id() -> str:
    return f"vee-mon-test-{uuid4().hex[:12]}"


def _create() -> Validation:
    return create_validation(
        related_hypothesis_id="hyp-1",
        validation_type="statistical",
        created_at=_NOW,
        validation_id=_validation_id(),
    )


def _create_and_pass() -> Validation:
    validation = _create()
    start_validation(validation_id=validation.validation_id, at=_NOW, reviewer="tester")
    return pass_validation(
        validation_id=validation.validation_id,
        at=_NOW,
        statistical_score=Decimal("0.9"),
        robustness_score=Decimal("0.85"),
        confidence_score=Decimal("0.95"),
        sample_size=200,
    )


def test_start_requires_pending_status() -> None:
    validation = _create_and_pass()  # already "passed"
    with pytest.raises(LifecycleError):
        start_validation(
            validation_id=validation.validation_id, at=_NOW, reviewer="tester"
        )


def test_start_requires_non_empty_reviewer() -> None:
    validation = _create()
    with pytest.raises(ValueError, match="reviewer"):
        start_validation(validation_id=validation.validation_id, at=_NOW, reviewer="  ")


def test_start_success() -> None:
    validation = _create()
    updated = start_validation(
        validation_id=validation.validation_id, at=_NOW, reviewer="tester"
    )
    assert updated.status == "running"
    assert updated.reviewer == "tester"


def test_pass_requires_running_status() -> None:
    validation = _create()  # still "pending"
    with pytest.raises(LifecycleError):
        pass_validation(
            validation_id=validation.validation_id,
            at=_NOW,
            statistical_score=Decimal("0.9"),
            robustness_score=Decimal("0.9"),
            confidence_score=Decimal("0.9"),
            sample_size=100,
        )


def test_pass_success_records_all_four_scores() -> None:
    validation = _create()
    start_validation(validation_id=validation.validation_id, at=_NOW, reviewer="tester")
    updated = pass_validation(
        validation_id=validation.validation_id,
        at=_NOW,
        statistical_score=Decimal("0.9"),
        robustness_score=Decimal("0.85"),
        confidence_score=Decimal("0.95"),
        sample_size=150,
    )
    assert updated.status == "passed"
    assert updated.statistical_score == Decimal("0.9")
    assert updated.robustness_score == Decimal("0.85")
    assert updated.confidence_score == Decimal("0.95")
    assert updated.sample_size == 150


def test_fail_requires_running_status() -> None:
    validation = _create()  # still "pending"
    with pytest.raises(LifecycleError):
        fail_validation(
            validation_id=validation.validation_id, at=_NOW, reason="crashed"
        )


def test_fail_success_with_no_scores() -> None:
    validation = _create()
    start_validation(validation_id=validation.validation_id, at=_NOW, reviewer="tester")
    updated = fail_validation(
        validation_id=validation.validation_id, at=_NOW, reason="crashed"
    )
    assert updated.status == "failed"
    assert updated.statistical_score is None


def test_fail_success_with_partial_scores() -> None:
    validation = _create()
    start_validation(validation_id=validation.validation_id, at=_NOW, reviewer="tester")
    updated = fail_validation(
        validation_id=validation.validation_id,
        at=_NOW,
        reason="insufficient sample",
        statistical_score=Decimal("0.5"),
        sample_size=5,
    )
    assert updated.status == "failed"
    assert updated.statistical_score == Decimal("0.5")
    assert updated.robustness_score is None
    assert updated.sample_size == 5


def test_reject_legal_from_passed() -> None:
    validation = _create_and_pass()
    updated = reject_validation(
        validation_id=validation.validation_id, at=_NOW, reason="too weak overall"
    )
    assert updated.status == "rejected"


def test_reject_legal_from_failed() -> None:
    validation = _create()
    start_validation(validation_id=validation.validation_id, at=_NOW, reviewer="tester")
    fail_validation(validation_id=validation.validation_id, at=_NOW, reason="crashed")
    updated = reject_validation(
        validation_id=validation.validation_id, at=_NOW, reason="give up"
    )
    assert updated.status == "rejected"


def test_reject_illegal_from_pending() -> None:
    validation = _create()
    with pytest.raises(LifecycleError):
        reject_validation(
            validation_id=validation.validation_id, at=_NOW, reason="too early"
        )


def test_archive_legal_from_every_non_terminal_status() -> None:
    pending = _create()
    updated = archive_validation(
        validation_id=pending.validation_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    passed = _create_and_pass()
    updated = archive_validation(
        validation_id=passed.validation_id, at=_NOW, reason="done"
    )
    assert updated.status == "archived"


def test_archive_raises_when_already_archived() -> None:
    validation = _create()
    archive_validation(validation_id=validation.validation_id, at=_NOW, reason="first")
    with pytest.raises(LifecycleError):
        archive_validation(
            validation_id=validation.validation_id, at=_NOW, reason="second"
        )


def test_assign_evidence_grade_requires_passed_or_failed() -> None:
    validation = _create()  # still "pending"
    with pytest.raises(LifecycleError):
        assign_evidence_grade(validation_id=validation.validation_id, at=_NOW)


def test_assign_evidence_grade_requires_all_four_scores() -> None:
    validation = _create()
    start_validation(validation_id=validation.validation_id, at=_NOW, reviewer="tester")
    fail_validation(validation_id=validation.validation_id, at=_NOW, reason="crashed")
    with pytest.raises(ValueError, match="all four scores"):
        assign_evidence_grade(validation_id=validation.validation_id, at=_NOW)


def test_assign_evidence_grade_success() -> None:
    validation = _create_and_pass()
    updated = assign_evidence_grade(validation_id=validation.validation_id, at=_NOW)
    assert updated.evidence_grade == "grade_b"


def test_reject_does_not_change_evidence_grade() -> None:
    """Evidence grade and status are independent axes (ADR-0031
    Decision) -- rejecting a validation never touches its already-
    assigned grade."""
    validation = _create_and_pass()
    graded = assign_evidence_grade(validation_id=validation.validation_id, at=_NOW)
    assert graded.evidence_grade == "grade_b"
    rejected = reject_validation(
        validation_id=validation.validation_id, at=_NOW, reason="operator decision"
    )
    assert rejected.status == "rejected"
    assert rejected.evidence_grade == "grade_b"


def test_summarize_monitoring_reflects_current_state() -> None:
    validation = _create_and_pass()
    assign_evidence_grade(validation_id=validation.validation_id, at=_NOW)
    snapshot = summarize_monitoring(validation.validation_id)
    assert snapshot.status == "passed"
    assert snapshot.evidence_grade == "grade_b"
    assert snapshot.statistical_score == Decimal("0.9")
    assert snapshot.validation_timestamp is not None
