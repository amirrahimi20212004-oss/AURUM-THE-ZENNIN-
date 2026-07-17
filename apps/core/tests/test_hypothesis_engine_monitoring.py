"""`hypothesis_engine.monitoring` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.hypothesis_engine.hypotheses import create_hypothesis
from aurum_core.hypothesis_engine.lifecycle import LifecycleError
from aurum_core.hypothesis_engine.monitoring import (
    accept_hypothesis,
    archive_hypothesis,
    confirm_hypothesis,
    reject_hypothesis,
    revalidate_hypothesis,
    start_validation,
    summarize_monitoring,
)
from aurum_core.hypothesis_engine.repository import Hypothesis

_NOW = datetime.now(UTC)


def _hypothesis_id() -> str:
    return f"he-mon-test-{uuid4().hex[:12]}"


def _create() -> Hypothesis:
    return create_hypothesis(
        title="t",
        description="d",
        research_domain="cross_asset_relationships",
        origin="manual_research",
        created_at=_NOW,
        hypothesis_id=_hypothesis_id(),
    )


def _create_and_confirm() -> Hypothesis:
    hypothesis = _create()
    accept_hypothesis(
        hypothesis_id=hypothesis.hypothesis_id, at=_NOW, accepted_by="tester"
    )
    start_validation(hypothesis_id=hypothesis.hypothesis_id, at=_NOW)
    return confirm_hypothesis(hypothesis_id=hypothesis.hypothesis_id, at=_NOW)


def test_accept_requires_proposed_status() -> None:
    hypothesis = _create_and_confirm()  # already "confirmed"
    with pytest.raises(LifecycleError):
        accept_hypothesis(
            hypothesis_id=hypothesis.hypothesis_id, at=_NOW, accepted_by="tester"
        )


def test_accept_requires_non_empty_accepted_by() -> None:
    hypothesis = _create()
    with pytest.raises(ValueError, match="accepted_by"):
        accept_hypothesis(
            hypothesis_id=hypothesis.hypothesis_id, at=_NOW, accepted_by="   "
        )


def test_accept_success() -> None:
    hypothesis = _create()
    updated = accept_hypothesis(
        hypothesis_id=hypothesis.hypothesis_id, at=_NOW, accepted_by="tester"
    )
    assert updated.status == "accepted"


def test_start_validation_requires_accepted_status() -> None:
    hypothesis = _create()  # still "proposed"
    with pytest.raises(LifecycleError):
        start_validation(hypothesis_id=hypothesis.hypothesis_id, at=_NOW)


def test_start_validation_success() -> None:
    hypothesis = _create()
    accept_hypothesis(
        hypothesis_id=hypothesis.hypothesis_id, at=_NOW, accepted_by="tester"
    )
    updated = start_validation(hypothesis_id=hypothesis.hypothesis_id, at=_NOW)
    assert updated.status == "under_validation"
    assert updated.validation_count == 1


def test_confirm_requires_under_validation_status() -> None:
    hypothesis = _create()  # still "proposed"
    with pytest.raises(LifecycleError):
        confirm_hypothesis(hypothesis_id=hypothesis.hypothesis_id, at=_NOW)


def test_confirm_success_with_confidence_score() -> None:
    hypothesis = _create()
    accept_hypothesis(
        hypothesis_id=hypothesis.hypothesis_id, at=_NOW, accepted_by="tester"
    )
    start_validation(hypothesis_id=hypothesis.hypothesis_id, at=_NOW)
    updated = confirm_hypothesis(
        hypothesis_id=hypothesis.hypothesis_id, at=_NOW, confidence_score=Decimal("0.9")
    )
    assert updated.status == "confirmed"
    assert updated.confidence_score == Decimal("0.9")


def test_reject_legal_from_proposed() -> None:
    hypothesis = _create()
    updated = reject_hypothesis(
        hypothesis_id=hypothesis.hypothesis_id, reason="not sound", at=_NOW
    )
    assert updated.status == "rejected"
    assert updated.failure_count == 1


def test_reject_legal_from_accepted() -> None:
    hypothesis = _create()
    accept_hypothesis(
        hypothesis_id=hypothesis.hypothesis_id, at=_NOW, accepted_by="tester"
    )
    updated = reject_hypothesis(
        hypothesis_id=hypothesis.hypothesis_id, reason="not sound", at=_NOW
    )
    assert updated.status == "rejected"


def test_reject_legal_from_under_validation() -> None:
    hypothesis = _create()
    accept_hypothesis(
        hypothesis_id=hypothesis.hypothesis_id, at=_NOW, accepted_by="tester"
    )
    start_validation(hypothesis_id=hypothesis.hypothesis_id, at=_NOW)
    updated = reject_hypothesis(
        hypothesis_id=hypothesis.hypothesis_id, reason="validation failed", at=_NOW
    )
    assert updated.status == "rejected"


def test_reject_illegal_from_confirmed() -> None:
    hypothesis = _create_and_confirm()
    with pytest.raises(LifecycleError):
        reject_hypothesis(
            hypothesis_id=hypothesis.hypothesis_id, reason="too late", at=_NOW
        )


def test_archive_legal_from_every_non_terminal_status() -> None:
    proposed = _create()
    updated = archive_hypothesis(
        hypothesis_id=proposed.hypothesis_id, reason="shelved", at=_NOW
    )
    assert updated.status == "archived"

    confirmed = _create_and_confirm()
    updated = archive_hypothesis(
        hypothesis_id=confirmed.hypothesis_id, reason="done", at=_NOW
    )
    assert updated.status == "archived"


def test_archive_raises_when_already_archived() -> None:
    hypothesis = _create()
    archive_hypothesis(hypothesis_id=hypothesis.hypothesis_id, reason="first", at=_NOW)
    with pytest.raises(LifecycleError):
        archive_hypothesis(
            hypothesis_id=hypothesis.hypothesis_id, reason="second", at=_NOW
        )


def test_revalidate_requires_confirmed_status() -> None:
    hypothesis = _create()  # still "proposed"
    with pytest.raises(LifecycleError):
        revalidate_hypothesis(
            hypothesis_id=hypothesis.hypothesis_id, passed=True, at=_NOW
        )


def test_revalidate_success_increments_validation_count() -> None:
    hypothesis = _create_and_confirm()
    updated = revalidate_hypothesis(
        hypothesis_id=hypothesis.hypothesis_id,
        passed=True,
        at=_NOW,
        confidence_score=Decimal("0.95"),
    )
    assert updated.status == "confirmed"
    assert updated.validation_count == 2  # 1 from start_validation + 1 revalidate
    assert updated.confidence_score == Decimal("0.95")


def test_revalidate_failure_increments_failure_count_without_demotion() -> None:
    hypothesis = _create_and_confirm()
    updated = revalidate_hypothesis(
        hypothesis_id=hypothesis.hypothesis_id, passed=False, at=_NOW
    )
    assert updated.status == "confirmed"  # never auto-demoted
    assert updated.failure_count == 1


def test_summarize_monitoring_reflects_current_state() -> None:
    hypothesis = _create_and_confirm()
    revalidate_hypothesis(
        hypothesis_id=hypothesis.hypothesis_id,
        passed=True,
        at=_NOW,
        confidence_score=Decimal("0.85"),
    )
    snapshot = summarize_monitoring(hypothesis.hypothesis_id)
    assert snapshot.status == "confirmed"
    assert snapshot.confidence_score == Decimal("0.85")
    assert snapshot.validation_count == 2
    assert snapshot.last_review_at is not None
