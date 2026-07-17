"""Every lifecycle-driving operation from `running` onward (`docs/47`
§5.2/§5.3): starting a run, passing, failing, rejecting, archiving, and
evidence grading. Mirrors `relationship_discovery.monitoring`/
`hypothesis_engine.monitoring`'s exact split
(`validation.create_validation` reaches only `pending`; everything else
lives here).
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.validation_evidence_engine import events, repository
from aurum_core.validation_evidence_engine.grading import (
    GradingThresholds,
    compute_evidence_grade,
)
from aurum_core.validation_evidence_engine.lifecycle import (
    LifecycleError,
    assert_legal_transition,
)

_DEFAULT_THRESHOLDS = GradingThresholds()


@dataclass(frozen=True, slots=True, kw_only=True)
class MonitoringSnapshot:
    validation_id: str
    status: str
    evidence_grade: str | None
    confidence_score: Decimal | None
    statistical_score: Decimal | None
    robustness_score: Decimal | None
    sample_size: int | None
    validation_timestamp: datetime


def start_validation(
    *, validation_id: str, at: datetime, reviewer: str
) -> repository.Validation:
    """`docs/47` §5.1: `pending` -> `running`."""
    if not reviewer.strip():
        raise ValueError("reviewer must be a non-empty string")
    current = repository.assemble_validation(validation_id)
    assert_legal_transition(current.status, "running")
    events.record_event(
        validation_id=validation_id,
        kind="STARTED",
        payload={"reviewer": reviewer},
        recorded_at=at,
    )
    return repository.assemble_validation(validation_id)


def pass_validation(
    *,
    validation_id: str,
    at: datetime,
    statistical_score: Decimal,
    robustness_score: Decimal,
    confidence_score: Decimal,
    sample_size: int,
) -> repository.Validation:
    """`docs/47` §5.1: `running` -> `passed`. Records the four scores a
    future validator's `ValidationOutcome` would have produced."""
    current = repository.assemble_validation(validation_id)
    assert_legal_transition(current.status, "passed")
    events.record_event(
        validation_id=validation_id,
        kind="PASSED",
        payload={
            "statistical_score": str(statistical_score),
            "robustness_score": str(robustness_score),
            "confidence_score": str(confidence_score),
            "sample_size": sample_size,
        },
        recorded_at=at,
    )
    return repository.assemble_validation(validation_id)


def fail_validation(
    *,
    validation_id: str,
    at: datetime,
    reason: str,
    statistical_score: Decimal | None = None,
    robustness_score: Decimal | None = None,
    confidence_score: Decimal | None = None,
    sample_size: int | None = None,
) -> repository.Validation:
    """`docs/47` §5.1: `running` -> `failed`. Scores are optional -- a
    failed run may not have produced all four (e.g. it crashed
    partway)."""
    current = repository.assemble_validation(validation_id)
    assert_legal_transition(current.status, "failed")
    events.record_event(
        validation_id=validation_id,
        kind="FAILED",
        payload={
            "reason": reason,
            "statistical_score": (
                str(statistical_score) if statistical_score is not None else None
            ),
            "robustness_score": (
                str(robustness_score) if robustness_score is not None else None
            ),
            "confidence_score": (
                str(confidence_score) if confidence_score is not None else None
            ),
            "sample_size": sample_size,
        },
        recorded_at=at,
    )
    return repository.assemble_validation(validation_id)


def reject_validation(
    *, validation_id: str, at: datetime, reason: str
) -> repository.Validation:
    """`docs/47` §5.1: `passed`/`failed` -> `rejected`. Legal from both
    via this one operation -- mirrors `research_scheduler.cancel()`/
    `relationship_discovery.retire_relationship()`/`hypothesis_engine.
    archive_hypothesis()`'s identical precedent (never an ambiguous
    multi-function shared target). Independent of `evidence_grade` --
    a `"rejected"` grade never auto-triggers this (ADR-0031
    Decision)."""
    current = repository.assemble_validation(validation_id)
    assert_legal_transition(current.status, "rejected")
    events.record_event(
        validation_id=validation_id,
        kind="REJECTED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_validation(validation_id)


def archive_validation(
    *, validation_id: str, at: datetime, reason: str
) -> repository.Validation:
    """`docs/47` §5.1: any non-terminal status -> `archived`. Legal
    from every non-terminal status via this one operation."""
    current = repository.assemble_validation(validation_id)
    assert_legal_transition(current.status, "archived")
    events.record_event(
        validation_id=validation_id,
        kind="ARCHIVED",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_validation(validation_id)


def assign_evidence_grade(
    *,
    validation_id: str,
    at: datetime,
    thresholds: GradingThresholds = _DEFAULT_THRESHOLDS,
) -> repository.Validation:
    """`docs/47` §5.1/§7: bookkeeping only, never changes `status`.
    Only legal once a run has produced scores (`passed`/`failed`)."""
    current = repository.assemble_validation(validation_id)
    if current.status not in ("passed", "failed"):
        raise LifecycleError(
            f"assign_evidence_grade requires status 'passed' or 'failed', got "
            f"{current.status!r}"
        )
    if (
        current.statistical_score is None
        or current.robustness_score is None
        or current.confidence_score is None
        or current.sample_size is None
    ):
        raise ValueError(
            "cannot assign an evidence grade without all four scores recorded"
        )
    grade = compute_evidence_grade(
        statistical_score=current.statistical_score,
        robustness_score=current.robustness_score,
        confidence_score=current.confidence_score,
        sample_size=current.sample_size,
        thresholds=thresholds,
    )
    events.record_event(
        validation_id=validation_id,
        kind="EVIDENCE_GRADE_ASSIGNED",
        payload={"evidence_grade": grade},
        recorded_at=at,
    )
    return repository.assemble_validation(validation_id)


def summarize_monitoring(validation_id: str) -> MonitoringSnapshot:
    """`docs/47` §5.1: a read-only snapshot assembled from the event
    log, no separate monitoring table."""
    validation = repository.assemble_validation(validation_id)
    return MonitoringSnapshot(
        validation_id=validation.validation_id,
        status=validation.status,
        evidence_grade=validation.evidence_grade,
        confidence_score=validation.confidence_score,
        statistical_score=validation.statistical_score,
        robustness_score=validation.robustness_score,
        sample_size=validation.sample_size,
        validation_timestamp=validation.validation_timestamp,
    )
