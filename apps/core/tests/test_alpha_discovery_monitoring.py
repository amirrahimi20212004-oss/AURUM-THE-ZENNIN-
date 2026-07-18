"""`alpha_discovery.monitoring` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.alpha_discovery.candidates import register_alpha_candidate
from aurum_core.alpha_discovery.lifecycle import LifecycleError
from aurum_core.alpha_discovery.monitoring import (
    approve_alpha,
    archive_alpha,
    reject_alpha,
    review_alpha,
    submit_for_review,
    summarize_monitoring,
    validate_alpha,
)
from aurum_core.alpha_discovery.repository import AlphaCandidate

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"ad-mon-test-{uuid4().hex[:12]}"


def _create() -> AlphaCandidate:
    return register_alpha_candidate(
        name="test", signal_type="momentum", created_at=_NOW, alpha_candidate_id=_id()
    )


def _create_candidate_status() -> AlphaCandidate:
    candidate = _create()
    return review_alpha(alpha_candidate_id=candidate.alpha_candidate_id, at=_NOW)


def _create_under_review() -> AlphaCandidate:
    candidate = _create_candidate_status()
    return submit_for_review(alpha_candidate_id=candidate.alpha_candidate_id, at=_NOW)


def _create_validated() -> AlphaCandidate:
    candidate = _create_under_review()
    return validate_alpha(alpha_candidate_id=candidate.alpha_candidate_id, at=_NOW)


def test_review_requires_discovered_status() -> None:
    candidate = _create_candidate_status()  # already "candidate"
    with pytest.raises(LifecycleError):
        review_alpha(alpha_candidate_id=candidate.alpha_candidate_id, at=_NOW)


def test_review_success_may_set_confidence_score() -> None:
    candidate = _create()
    updated = review_alpha(
        alpha_candidate_id=candidate.alpha_candidate_id,
        at=_NOW,
        confidence_score=Decimal("0.7"),
    )
    assert updated.status == "candidate"
    assert updated.confidence_score == Decimal("0.7")


def test_review_rejects_out_of_range_confidence_score() -> None:
    candidate = _create()
    with pytest.raises(ValueError, match="confidence"):
        review_alpha(
            alpha_candidate_id=candidate.alpha_candidate_id,
            at=_NOW,
            confidence_score=Decimal("-0.1"),
        )


def test_submit_for_review_requires_candidate_status() -> None:
    candidate = _create()  # still "discovered"
    with pytest.raises(LifecycleError):
        submit_for_review(alpha_candidate_id=candidate.alpha_candidate_id, at=_NOW)


def test_submit_for_review_success() -> None:
    candidate = _create_candidate_status()
    updated = submit_for_review(
        alpha_candidate_id=candidate.alpha_candidate_id, at=_NOW
    )
    assert updated.status == "under_review"


def test_validate_requires_under_review_status() -> None:
    candidate = _create_candidate_status()  # still "candidate"
    with pytest.raises(LifecycleError):
        validate_alpha(alpha_candidate_id=candidate.alpha_candidate_id, at=_NOW)


def test_validate_success_sets_validated_at_and_may_set_confidence() -> None:
    candidate = _create_under_review()
    updated = validate_alpha(
        alpha_candidate_id=candidate.alpha_candidate_id,
        at=_NOW,
        confidence_score=Decimal("0.9"),
    )
    assert updated.status == "validated"
    assert updated.confidence_score == Decimal("0.9")
    assert updated.validated_at is not None


def test_approve_requires_validated_status() -> None:
    candidate = _create_under_review()  # still "under_review"
    with pytest.raises(LifecycleError):
        approve_alpha(
            alpha_candidate_id=candidate.alpha_candidate_id,
            at=_NOW,
            approved_by="tester",
        )


def test_approve_requires_non_empty_approved_by() -> None:
    candidate = _create_validated()
    with pytest.raises(ValueError, match="approved_by"):
        approve_alpha(
            alpha_candidate_id=candidate.alpha_candidate_id, at=_NOW, approved_by="  "
        )


def test_approve_success() -> None:
    candidate = _create_validated()
    updated = approve_alpha(
        alpha_candidate_id=candidate.alpha_candidate_id, at=_NOW, approved_by="tester"
    )
    assert updated.status == "approved"


def test_reject_requires_validated_status() -> None:
    candidate = _create_under_review()  # still "under_review"
    with pytest.raises(LifecycleError):
        reject_alpha(
            alpha_candidate_id=candidate.alpha_candidate_id,
            at=_NOW,
            reason="insufficient",
        )


def test_reject_success() -> None:
    candidate = _create_validated()
    updated = reject_alpha(
        alpha_candidate_id=candidate.alpha_candidate_id,
        at=_NOW,
        reason="insufficient evidence",
    )
    assert updated.status == "rejected"


def test_archive_legal_from_every_non_terminal_status() -> None:
    discovered = _create()
    updated = archive_alpha(
        alpha_candidate_id=discovered.alpha_candidate_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    candidate_status = _create_candidate_status()
    updated = archive_alpha(
        alpha_candidate_id=candidate_status.alpha_candidate_id,
        at=_NOW,
        reason="shelved",
    )
    assert updated.status == "archived"

    under_review = _create_under_review()
    updated = archive_alpha(
        alpha_candidate_id=under_review.alpha_candidate_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    validated = _create_validated()
    updated = archive_alpha(
        alpha_candidate_id=validated.alpha_candidate_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    approved = approve_alpha(
        alpha_candidate_id=_create_validated().alpha_candidate_id,
        at=_NOW,
        approved_by="tester",
    )
    updated = archive_alpha(
        alpha_candidate_id=approved.alpha_candidate_id, at=_NOW, reason="done"
    )
    assert updated.status == "archived"

    rejected = reject_alpha(
        alpha_candidate_id=_create_validated().alpha_candidate_id,
        at=_NOW,
        reason="insufficient",
    )
    updated = archive_alpha(
        alpha_candidate_id=rejected.alpha_candidate_id, at=_NOW, reason="done"
    )
    assert updated.status == "archived"


def test_archive_raises_when_already_archived() -> None:
    candidate = _create()
    archive_alpha(
        alpha_candidate_id=candidate.alpha_candidate_id, at=_NOW, reason="first"
    )
    with pytest.raises(LifecycleError):
        archive_alpha(
            alpha_candidate_id=candidate.alpha_candidate_id, at=_NOW, reason="second"
        )


def test_summarize_monitoring_reflects_current_state() -> None:
    candidate = _create_under_review()
    snapshot = summarize_monitoring(candidate.alpha_candidate_id)
    assert snapshot.status == "under_review"
    assert snapshot.evidence_count == 0
    assert snapshot.assessment_count == 0
