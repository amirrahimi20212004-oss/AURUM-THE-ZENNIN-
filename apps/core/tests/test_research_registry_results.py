"""`research_registry.results` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.research_registry.evidence import EvidenceReference
from aurum_core.research_registry.experiments import create_experiment
from aurum_core.research_registry.lifecycle import LifecycleError
from aurum_core.research_registry.monitoring import (
    complete_experiment,
    start_experiment,
)
from aurum_core.research_registry.repository import ResearchExperiment
from aurum_core.research_registry.results import record_result

_NOW = datetime.now(UTC)


def _id() -> str:
    return f"rr-res-test-{uuid4().hex[:12]}"


def _create() -> ResearchExperiment:
    return create_experiment(
        experiment_name="test",
        experiment_type="x",
        source_module="hypothesis_engine",
        created_at=_NOW,
        experiment_id=_id(),
    )


def _create_completed() -> ResearchExperiment:
    experiment = _create()
    start_experiment(experiment_id=experiment.experiment_id, at=_NOW)
    return complete_experiment(experiment_id=experiment.experiment_id, at=_NOW)


def test_record_result_requires_completed_status() -> None:
    experiment = _create()  # still "created"
    with pytest.raises(LifecycleError):
        record_result(
            experiment_id=experiment.experiment_id,
            outcome="supports_hypothesis",
            confidence=Decimal("0.6"),
            validation_status="grade_b",
            summary="d",
            at=_NOW,
        )


def test_record_result_rejects_running_status() -> None:
    experiment = _create()
    start_experiment(experiment_id=experiment.experiment_id, at=_NOW)
    with pytest.raises(LifecycleError):
        record_result(
            experiment_id=experiment.experiment_id,
            outcome="supports_hypothesis",
            confidence=Decimal("0.6"),
            validation_status="grade_b",
            summary="d",
            at=_NOW,
        )


def test_record_result_success() -> None:
    experiment = _create_completed()
    result = record_result(
        experiment_id=experiment.experiment_id,
        outcome="supports_hypothesis",
        confidence=Decimal("0.8"),
        validation_status="grade_a",
        summary="Strong result",
        at=_NOW,
    )
    assert result.experiment_id == experiment.experiment_id
    assert result.outcome == "supports_hypothesis"
    assert result.confidence == Decimal("0.8")
    assert result.validation_status == "grade_a"
    assert result.summary == "Strong result"
    assert result.evidence_references == ()


def test_record_result_stores_evidence_snapshot() -> None:
    experiment = _create_completed()
    result = record_result(
        experiment_id=experiment.experiment_id,
        outcome="supports_hypothesis",
        confidence=Decimal("0.7"),
        validation_status="grade_b",
        summary="d",
        at=_NOW,
        evidence_references=(
            EvidenceReference(kind="market_universe", reference_id="mu-1"),
            EvidenceReference(
                kind="validation_evidence_engine",
                reference_id="val-1",
                description="grade B",
            ),
        ),
    )
    assert len(result.evidence_references) == 2
    assert result.evidence_references[0].kind == "market_universe"
    assert result.evidence_references[1].description == "grade B"


def test_record_result_rejects_out_of_range_confidence() -> None:
    experiment = _create_completed()
    with pytest.raises(ValueError, match="confidence"):
        record_result(
            experiment_id=experiment.experiment_id,
            outcome="x",
            confidence=Decimal("1.5"),
            validation_status="x",
            summary="d",
            at=_NOW,
        )


def test_record_result_rejects_blank_outcome() -> None:
    experiment = _create_completed()
    with pytest.raises(ValueError, match="outcome"):
        record_result(
            experiment_id=experiment.experiment_id,
            outcome="  ",
            confidence=Decimal("0.5"),
            validation_status="x",
            summary="d",
            at=_NOW,
        )


def test_record_result_rejects_blank_summary() -> None:
    experiment = _create_completed()
    with pytest.raises(ValueError, match="summary"):
        record_result(
            experiment_id=experiment.experiment_id,
            outcome="x",
            confidence=Decimal("0.5"),
            validation_status="x",
            summary=" ",
            at=_NOW,
        )


def test_multiple_results_per_experiment_are_legal() -> None:
    experiment = _create_completed()
    first = record_result(
        experiment_id=experiment.experiment_id,
        outcome="a",
        confidence=Decimal("0.5"),
        validation_status="x",
        summary="first pass",
        at=_NOW,
    )
    second = record_result(
        experiment_id=experiment.experiment_id,
        outcome="b",
        confidence=Decimal("0.9"),
        validation_status="y",
        summary="second pass",
        at=_NOW,
    )
    assert first.result_id != second.result_id
