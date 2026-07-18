"""`alpha_discovery.assessments` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.alpha_discovery.assessments import record_assessment
from aurum_core.alpha_discovery.candidates import register_alpha_candidate
from aurum_core.alpha_discovery.lifecycle import LifecycleError
from aurum_core.alpha_discovery.monitoring import archive_alpha, review_alpha

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"ad-assess-test-{uuid4().hex[:12]}"


def _candidate_id() -> str:
    return register_alpha_candidate(
        name="test", signal_type="momentum", created_at=_NOW, alpha_candidate_id=_id()
    ).alpha_candidate_id


def test_record_assessment_legal_while_still_discovered() -> None:
    """Unlike `strategy_evolution.record_evaluation`, this is legal
    before any review/submission -- ADR-0037's disclosed divergence."""
    candidate_id = _candidate_id()
    assessment = record_assessment(
        alpha_candidate_id=candidate_id,
        assessment_result="supports_alpha",
        confidence=Decimal("0.6"),
        summary="early pass",
        at=_NOW,
    )
    assert assessment.assessment_result == "supports_alpha"


def test_record_assessment_legal_after_review() -> None:
    candidate_id = _candidate_id()
    review_alpha(alpha_candidate_id=candidate_id, at=_NOW)
    assessment = record_assessment(
        alpha_candidate_id=candidate_id,
        assessment_result="supports_alpha",
        confidence=Decimal("0.7"),
        summary="d",
        at=_NOW,
    )
    assert assessment.confidence == Decimal("0.7")


def test_record_assessment_rejects_archived_candidate() -> None:
    candidate_id = _candidate_id()
    archive_alpha(alpha_candidate_id=candidate_id, at=_NOW, reason="shelved")
    with pytest.raises(LifecycleError):
        record_assessment(
            alpha_candidate_id=candidate_id,
            assessment_result="x",
            confidence=Decimal("0.5"),
            summary="d",
            at=_NOW,
        )


def test_record_assessment_stores_references_and_summary() -> None:
    candidate_id = _candidate_id()
    assessment = record_assessment(
        alpha_candidate_id=candidate_id,
        assessment_result="supports_alpha",
        confidence=Decimal("0.8"),
        summary="Strong Monte Carlo confirmation",
        at=_NOW,
        validation_reference="val-1",
        monte_carlo_reference="mc-1",
        behavioural_reference="bf-1",
    )
    assert assessment.validation_reference == "val-1"
    assert assessment.monte_carlo_reference == "mc-1"
    assert assessment.behavioural_reference == "bf-1"
    assert assessment.summary == "Strong Monte Carlo confirmation"


def test_record_assessment_rejects_out_of_range_confidence() -> None:
    candidate_id = _candidate_id()
    with pytest.raises(ValueError, match="confidence"):
        record_assessment(
            alpha_candidate_id=candidate_id,
            assessment_result="x",
            confidence=Decimal("1.5"),
            summary="d",
            at=_NOW,
        )


def test_record_assessment_rejects_blank_summary() -> None:
    candidate_id = _candidate_id()
    with pytest.raises(ValueError, match="summary"):
        record_assessment(
            alpha_candidate_id=candidate_id,
            assessment_result="x",
            confidence=Decimal("0.5"),
            summary=" ",
            at=_NOW,
        )


def test_multiple_assessments_per_candidate_are_legal() -> None:
    candidate_id = _candidate_id()
    first = record_assessment(
        alpha_candidate_id=candidate_id,
        assessment_result="a",
        confidence=Decimal("0.5"),
        summary="first pass",
        at=_NOW,
    )
    second = record_assessment(
        alpha_candidate_id=candidate_id,
        assessment_result="b",
        confidence=Decimal("0.9"),
        summary="second pass",
        at=_NOW,
    )
    assert first.assessment_id != second.assessment_id
