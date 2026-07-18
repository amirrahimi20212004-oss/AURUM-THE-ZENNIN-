"""`behavioural_finance.monitoring` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.behavioural_finance.lifecycle import LifecycleError
from aurum_core.behavioural_finance.monitoring import (
    accept_observation,
    archive_observation,
    reject_observation,
    review_observation,
    summarize_monitoring,
)
from aurum_core.behavioural_finance.observations import register_observation
from aurum_core.behavioural_finance.repository import Observation

_NOW = datetime.now(UTC)


def _observation_id() -> str:
    return f"bfe-mon-test-{uuid4().hex[:12]}"


def _create() -> Observation:
    return register_observation(
        observation_type="herd_behaviour",
        description="d",
        observed_at=_NOW,
        observation_id=_observation_id(),
    )


def test_review_requires_observed_status() -> None:
    observation = _create()
    review_observation(observation_id=observation.observation_id, at=_NOW)
    with pytest.raises(LifecycleError):
        review_observation(observation_id=observation.observation_id, at=_NOW)


def test_review_success_may_revise_confidence_score() -> None:
    observation = _create()
    updated = review_observation(
        observation_id=observation.observation_id,
        at=_NOW,
        confidence_score=Decimal("0.7"),
    )
    assert updated.status == "reviewed"
    assert updated.confidence_score == Decimal("0.7")


def test_review_rejects_out_of_range_confidence_score() -> None:
    observation = _create()
    with pytest.raises(ValueError, match="confidence_score"):
        review_observation(
            observation_id=observation.observation_id,
            at=_NOW,
            confidence_score=Decimal("-0.1"),
        )


def test_accept_requires_reviewed_status() -> None:
    observation = _create()  # still "observed"
    with pytest.raises(LifecycleError):
        accept_observation(
            observation_id=observation.observation_id, at=_NOW, accepted_by="tester"
        )


def test_accept_requires_non_empty_accepted_by() -> None:
    observation = _create()
    review_observation(observation_id=observation.observation_id, at=_NOW)
    with pytest.raises(ValueError, match="accepted_by"):
        accept_observation(
            observation_id=observation.observation_id, at=_NOW, accepted_by="  "
        )


def test_accept_success() -> None:
    observation = _create()
    review_observation(observation_id=observation.observation_id, at=_NOW)
    updated = accept_observation(
        observation_id=observation.observation_id,
        at=_NOW,
        accepted_by="tester",
        confidence_score=Decimal("0.9"),
    )
    assert updated.status == "accepted"
    assert updated.confidence_score == Decimal("0.9")


def test_reject_requires_reviewed_status() -> None:
    observation = _create()  # still "observed"
    with pytest.raises(LifecycleError):
        reject_observation(
            observation_id=observation.observation_id, at=_NOW, reason="insufficient"
        )


def test_reject_success() -> None:
    observation = _create()
    review_observation(observation_id=observation.observation_id, at=_NOW)
    updated = reject_observation(
        observation_id=observation.observation_id,
        at=_NOW,
        reason="insufficient evidence",
    )
    assert updated.status == "rejected"


def test_archive_legal_from_every_non_terminal_status() -> None:
    observed = _create()
    updated = archive_observation(
        observation_id=observed.observation_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    reviewed = _create()
    review_observation(observation_id=reviewed.observation_id, at=_NOW)
    updated = archive_observation(
        observation_id=reviewed.observation_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    accepted = _create()
    review_observation(observation_id=accepted.observation_id, at=_NOW)
    accept_observation(
        observation_id=accepted.observation_id, at=_NOW, accepted_by="tester"
    )
    updated = archive_observation(
        observation_id=accepted.observation_id, at=_NOW, reason="done"
    )
    assert updated.status == "archived"

    rejected = _create()
    review_observation(observation_id=rejected.observation_id, at=_NOW)
    reject_observation(
        observation_id=rejected.observation_id, at=_NOW, reason="insufficient"
    )
    updated = archive_observation(
        observation_id=rejected.observation_id, at=_NOW, reason="done"
    )
    assert updated.status == "archived"


def test_archive_raises_when_already_archived() -> None:
    observation = _create()
    archive_observation(
        observation_id=observation.observation_id, at=_NOW, reason="first"
    )
    with pytest.raises(LifecycleError):
        archive_observation(
            observation_id=observation.observation_id, at=_NOW, reason="second"
        )


def test_summarize_monitoring_reflects_current_state() -> None:
    observation = _create()
    review_observation(
        observation_id=observation.observation_id,
        at=_NOW,
        confidence_score=Decimal("0.65"),
    )
    snapshot = summarize_monitoring(observation.observation_id)
    assert snapshot.status == "reviewed"
    assert snapshot.confidence_score == Decimal("0.65")
    assert snapshot.evidence_count == 0
    assert snapshot.last_review_at is not None
