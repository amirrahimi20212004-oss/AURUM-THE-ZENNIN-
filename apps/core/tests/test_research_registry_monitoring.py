"""`research_registry.monitoring` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.research_registry.experiments import create_experiment
from aurum_core.research_registry.lifecycle import LifecycleError
from aurum_core.research_registry.monitoring import (
    approve_experiment,
    archive_experiment,
    complete_experiment,
    reject_experiment,
    review_experiment,
    start_experiment,
    summarize_monitoring,
)
from aurum_core.research_registry.repository import ResearchExperiment

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"rr-mon-test-{uuid4().hex[:12]}"


def _create() -> ResearchExperiment:
    return create_experiment(
        experiment_name="test",
        experiment_type="x",
        source_module="hypothesis_engine",
        created_at=_NOW,
        experiment_id=_id(),
    )


def _create_running() -> ResearchExperiment:
    experiment = _create()
    return start_experiment(experiment_id=experiment.experiment_id, at=_NOW)


def _create_completed() -> ResearchExperiment:
    experiment = _create_running()
    return complete_experiment(experiment_id=experiment.experiment_id, at=_NOW)


def _create_reviewed() -> ResearchExperiment:
    experiment = _create_completed()
    return review_experiment(experiment_id=experiment.experiment_id, at=_NOW)


def test_start_requires_created_status() -> None:
    experiment = _create_running()  # already "running"
    with pytest.raises(LifecycleError):
        start_experiment(experiment_id=experiment.experiment_id, at=_NOW)


def test_start_success() -> None:
    experiment = _create()
    updated = start_experiment(experiment_id=experiment.experiment_id, at=_NOW)
    assert updated.status == "running"
    assert updated.started_at is not None


def test_complete_requires_running_status() -> None:
    experiment = _create()  # still "created"
    with pytest.raises(LifecycleError):
        complete_experiment(experiment_id=experiment.experiment_id, at=_NOW)


def test_complete_success() -> None:
    experiment = _create_running()
    updated = complete_experiment(experiment_id=experiment.experiment_id, at=_NOW)
    assert updated.status == "completed"
    assert updated.completed_at is not None


def test_review_requires_completed_status() -> None:
    experiment = _create_running()  # still "running"
    with pytest.raises(LifecycleError):
        review_experiment(experiment_id=experiment.experiment_id, at=_NOW)


def test_review_success() -> None:
    experiment = _create_completed()
    updated = review_experiment(experiment_id=experiment.experiment_id, at=_NOW)
    assert updated.status == "reviewed"


def test_approve_requires_reviewed_status() -> None:
    experiment = _create_completed()  # still "completed"
    with pytest.raises(LifecycleError):
        approve_experiment(
            experiment_id=experiment.experiment_id, at=_NOW, approved_by="tester"
        )


def test_approve_requires_non_empty_approved_by() -> None:
    experiment = _create_reviewed()
    with pytest.raises(ValueError, match="approved_by"):
        approve_experiment(
            experiment_id=experiment.experiment_id, at=_NOW, approved_by="  "
        )


def test_approve_success() -> None:
    experiment = _create_reviewed()
    updated = approve_experiment(
        experiment_id=experiment.experiment_id, at=_NOW, approved_by="tester"
    )
    assert updated.status == "approved"


def test_reject_requires_reviewed_status() -> None:
    experiment = _create_completed()  # still "completed"
    with pytest.raises(LifecycleError):
        reject_experiment(
            experiment_id=experiment.experiment_id, at=_NOW, reason="insufficient"
        )


def test_reject_success() -> None:
    experiment = _create_reviewed()
    updated = reject_experiment(
        experiment_id=experiment.experiment_id, at=_NOW, reason="insufficient evidence"
    )
    assert updated.status == "rejected"


def test_archive_legal_from_every_non_terminal_status() -> None:
    created = _create()
    updated = archive_experiment(
        experiment_id=created.experiment_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    running = _create_running()
    updated = archive_experiment(
        experiment_id=running.experiment_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    completed = _create_completed()
    updated = archive_experiment(
        experiment_id=completed.experiment_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    reviewed = _create_reviewed()
    updated = archive_experiment(
        experiment_id=reviewed.experiment_id, at=_NOW, reason="shelved"
    )
    assert updated.status == "archived"

    approved = approve_experiment(
        experiment_id=_create_reviewed().experiment_id, at=_NOW, approved_by="tester"
    )
    updated = archive_experiment(
        experiment_id=approved.experiment_id, at=_NOW, reason="done"
    )
    assert updated.status == "archived"

    rejected = reject_experiment(
        experiment_id=_create_reviewed().experiment_id, at=_NOW, reason="insufficient"
    )
    updated = archive_experiment(
        experiment_id=rejected.experiment_id, at=_NOW, reason="done"
    )
    assert updated.status == "archived"


def test_archive_raises_when_already_archived() -> None:
    experiment = _create()
    archive_experiment(experiment_id=experiment.experiment_id, at=_NOW, reason="first")
    with pytest.raises(LifecycleError):
        archive_experiment(
            experiment_id=experiment.experiment_id, at=_NOW, reason="second"
        )


def test_summarize_monitoring_reflects_current_state() -> None:
    experiment = _create_completed()
    snapshot = summarize_monitoring(experiment.experiment_id)
    assert snapshot.status == "completed"
    assert snapshot.started_at is not None
    assert snapshot.completed_at is not None
    assert snapshot.evidence_count == 0
