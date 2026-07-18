"""`strategy_evolution.monitoring` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.strategy_evolution.lifecycle import LifecycleError
from aurum_core.strategy_evolution.monitoring import (
    archive_strategy,
    promote_strategy,
    reject_strategy,
    submit_for_review,
    summarize_monitoring,
    validate_strategy,
)
from aurum_core.strategy_evolution.repository import Strategy, assemble_strategy
from aurum_core.strategy_evolution.revisions import create_revision
from aurum_core.strategy_evolution.strategies import create_strategy

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"se-mon-test-{uuid4().hex[:12]}"


def _create() -> Strategy:
    return create_strategy(
        name="test", version="1.0", created_at=_NOW, strategy_id=_id()
    )


def _create_draft() -> Strategy:
    strategy = _create()
    create_revision(strategy_id=strategy.strategy_id, reason="x", at=_NOW)
    return assemble_strategy(strategy.strategy_id)


def _create_under_review() -> Strategy:
    strategy = _create_draft()
    return submit_for_review(strategy_id=strategy.strategy_id, at=_NOW)


def _create_validated() -> Strategy:
    strategy = _create_under_review()
    return validate_strategy(strategy_id=strategy.strategy_id, at=_NOW)


def test_submit_for_review_requires_draft_status() -> None:
    strategy = _create()  # still "candidate", no revision yet
    with pytest.raises(LifecycleError):
        submit_for_review(strategy_id=strategy.strategy_id, at=_NOW)


def test_submit_for_review_success() -> None:
    strategy = _create_draft()
    updated = submit_for_review(strategy_id=strategy.strategy_id, at=_NOW)
    assert updated.status == "under_review"


def test_validate_requires_under_review_status() -> None:
    strategy = _create_draft()  # still "draft"
    with pytest.raises(LifecycleError):
        validate_strategy(strategy_id=strategy.strategy_id, at=_NOW)


def test_validate_success() -> None:
    strategy = _create_under_review()
    updated = validate_strategy(strategy_id=strategy.strategy_id, at=_NOW)
    assert updated.status == "validated"


def test_promote_requires_validated_status() -> None:
    strategy = _create_under_review()  # still "under_review"
    with pytest.raises(LifecycleError):
        promote_strategy(
            strategy_id=strategy.strategy_id, at=_NOW, promoted_by="tester"
        )


def test_promote_requires_non_empty_promoted_by() -> None:
    strategy = _create_validated()
    with pytest.raises(ValueError, match="promoted_by"):
        promote_strategy(strategy_id=strategy.strategy_id, at=_NOW, promoted_by="  ")


def test_promote_success() -> None:
    strategy = _create_validated()
    updated = promote_strategy(
        strategy_id=strategy.strategy_id, at=_NOW, promoted_by="tester"
    )
    assert updated.status == "promoted"


def test_reject_requires_validated_status() -> None:
    strategy = _create_under_review()  # still "under_review"
    with pytest.raises(LifecycleError):
        reject_strategy(
            strategy_id=strategy.strategy_id, at=_NOW, reason="insufficient"
        )


def test_reject_success() -> None:
    strategy = _create_validated()
    updated = reject_strategy(
        strategy_id=strategy.strategy_id, at=_NOW, reason="insufficient evidence"
    )
    assert updated.status == "rejected"


def test_archive_legal_from_every_non_terminal_status() -> None:
    candidate = _create()
    updated = archive_strategy(
        strategy_id=candidate.strategy_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    draft = _create_draft()
    updated = archive_strategy(strategy_id=draft.strategy_id, at=_NOW, reason="shelved")
    assert updated.status == "archived"

    under_review = _create_under_review()
    updated = archive_strategy(
        strategy_id=under_review.strategy_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    validated = _create_validated()
    updated = archive_strategy(
        strategy_id=validated.strategy_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    promoted = promote_strategy(
        strategy_id=_create_validated().strategy_id, at=_NOW, promoted_by="tester"
    )
    updated = archive_strategy(strategy_id=promoted.strategy_id, at=_NOW, reason="done")
    assert updated.status == "archived"

    rejected = reject_strategy(
        strategy_id=_create_validated().strategy_id, at=_NOW, reason="insufficient"
    )
    updated = archive_strategy(strategy_id=rejected.strategy_id, at=_NOW, reason="done")
    assert updated.status == "archived"


def test_archive_raises_when_already_archived() -> None:
    strategy = _create()
    archive_strategy(strategy_id=strategy.strategy_id, at=_NOW, reason="first")
    with pytest.raises(LifecycleError):
        archive_strategy(strategy_id=strategy.strategy_id, at=_NOW, reason="second")


def test_summarize_monitoring_reflects_current_state() -> None:
    strategy = _create_under_review()
    snapshot = summarize_monitoring(strategy.strategy_id)
    assert snapshot.status == "under_review"
    assert snapshot.revision_count == 1
    assert snapshot.evaluation_count == 0
    assert snapshot.evidence_count == 0
