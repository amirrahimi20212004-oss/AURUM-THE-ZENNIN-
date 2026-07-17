"""The assembled `Validation` read model (`docs/47` §4.3) -- mirrors
`hypothesis_engine.Hypothesis`/`relationship_discovery.Relationship`'s
"immutable row + fields resolved fresh from the event log" assembly
exactly. Every derived field (`status`, `reviewer`, `evidence_grade`,
`confidence_score`, `statistical_score`, `robustness_score`,
`sample_size`, `validation_timestamp`) is recomputed from
`validation_events` at read time -- never cached, never a mutable
column (P-06).
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select

from aurum_core.common.time import require_utc
from aurum_core.validation_evidence_engine.db import session_scope
from aurum_core.validation_evidence_engine.events import list_events_for_validation
from aurum_core.validation_evidence_engine.lifecycle import (
    EvidenceGrade,
    ValidationStatus,
    ValidationType,
    is_valid_validation_type,
)
from aurum_core.validation_evidence_engine.models import ValidationRow

_STATUS_BY_KIND: dict[str, ValidationStatus] = {
    "CREATED": "pending",
    "STARTED": "running",
    "PASSED": "passed",
    "FAILED": "failed",
    "REJECTED": "rejected",
    "ARCHIVED": "archived",
}
"""`EVIDENCE_GRADE_ASSIGNED` is deliberately absent -- it never changes
status (ADR-0031 Decision)."""


class DuplicateValidationError(ValueError):
    """Raised when `insert_validation` is asked to create a
    `validation_id` that already exists -- a validation is a fact,
    never silently overwritten (docs/02 P-06, mirrors
    `hypothesis_engine.DuplicateHypothesisError`'s identical
    discipline)."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Validation:
    validation_id: str
    related_hypothesis_id: str
    validation_type: ValidationType
    status: ValidationStatus
    evidence_grade: EvidenceGrade | None
    confidence_score: Decimal | None
    statistical_score: Decimal | None
    robustness_score: Decimal | None
    sample_size: int | None
    created_at: datetime
    validation_timestamp: datetime
    reviewer: str | None
    notes: str | None


def insert_validation(
    *,
    validation_id: str,
    related_hypothesis_id: str,
    validation_type: ValidationType,
    created_at: datetime,
    notes: str | None = None,
) -> None:
    if not validation_id.strip():
        raise ValueError("validation_id must be a non-empty string")
    if not related_hypothesis_id.strip():
        raise ValueError("related_hypothesis_id must be a non-empty string")
    if not is_valid_validation_type(validation_type):
        raise ValueError(f"unknown validation_type {validation_type!r}")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(ValidationRow, validation_id) is not None:
            raise DuplicateValidationError(
                f"validation_id {validation_id!r} already exists"
            )
        session.add(
            ValidationRow(
                validation_id=validation_id,
                related_hypothesis_id=related_hypothesis_id,
                validation_type=validation_type,
                created_at=created_at,
                notes=notes,
            )
        )


def get_validation_row(validation_id: str) -> ValidationRow | None:
    with session_scope() as session:
        return session.get(ValidationRow, validation_id)


def assemble_validation(validation_id: str) -> Validation:
    row = get_validation_row(validation_id)
    if row is None:
        raise LookupError(f"no validation {validation_id!r}")
    events = list_events_for_validation(validation_id)

    status: ValidationStatus = "pending"
    evidence_grade: EvidenceGrade | None = None
    confidence_score: Decimal | None = None
    statistical_score: Decimal | None = None
    robustness_score: Decimal | None = None
    sample_size: int | None = None
    validation_timestamp: datetime = row.created_at
    reviewer: str | None = None

    for event in events:
        if event.kind in _STATUS_BY_KIND:
            status = _STATUS_BY_KIND[event.kind]
        validation_timestamp = event.recorded_at
        if event.kind == "STARTED":
            reviewer = event.payload.get("reviewer")
        if event.kind == "PASSED":
            statistical_score = Decimal(event.payload["statistical_score"])
            robustness_score = Decimal(event.payload["robustness_score"])
            confidence_score = Decimal(event.payload["confidence_score"])
            sample_size = event.payload["sample_size"]
        if event.kind == "FAILED":
            raw_statistical = event.payload.get("statistical_score")
            raw_robustness = event.payload.get("robustness_score")
            raw_confidence = event.payload.get("confidence_score")
            raw_sample_size = event.payload.get("sample_size")
            if raw_statistical is not None:
                statistical_score = Decimal(raw_statistical)
            if raw_robustness is not None:
                robustness_score = Decimal(raw_robustness)
            if raw_confidence is not None:
                confidence_score = Decimal(raw_confidence)
            if raw_sample_size is not None:
                sample_size = raw_sample_size
        if event.kind == "EVIDENCE_GRADE_ASSIGNED":
            evidence_grade = event.payload["evidence_grade"]

    return Validation(
        validation_id=row.validation_id,
        related_hypothesis_id=row.related_hypothesis_id,
        validation_type=row.validation_type,  # type: ignore[arg-type]
        status=status,
        evidence_grade=evidence_grade,
        confidence_score=confidence_score,
        statistical_score=statistical_score,
        robustness_score=robustness_score,
        sample_size=sample_size,
        created_at=row.created_at,
        validation_timestamp=validation_timestamp,
        reviewer=reviewer,
        notes=row.notes,
    )


def list_validations(
    *,
    related_hypothesis_id: str | None = None,
    validation_type: ValidationType | None = None,
    status: ValidationStatus | None = None,
    evidence_grade: EvidenceGrade | None = None,
) -> tuple[Validation, ...]:
    """Generic filter query the four named repository queries (`docs/47`
    §8) are built from. `status`/`evidence_grade` are filtered in
    Python after assembly, since both are derived from the event log,
    never queryable columns."""
    with session_scope() as session:
        query = select(ValidationRow)
        if related_hypothesis_id is not None:
            query = query.where(
                ValidationRow.related_hypothesis_id == related_hypothesis_id
            )
        if validation_type is not None:
            query = query.where(ValidationRow.validation_type == validation_type)
        query = query.order_by(ValidationRow.created_at)
        rows = session.execute(query).scalars().all()
        validation_ids = tuple(row.validation_id for row in rows)

    validations = tuple(
        assemble_validation(validation_id) for validation_id in validation_ids
    )
    if status is not None:
        validations = tuple(v for v in validations if v.status == status)
    if evidence_grade is not None:
        validations = tuple(
            v for v in validations if v.evidence_grade == evidence_grade
        )
    return validations


def list_by_hypothesis(related_hypothesis_id: str) -> tuple[Validation, ...]:
    return list_validations(related_hypothesis_id=related_hypothesis_id)


def list_by_status(status: ValidationStatus) -> tuple[Validation, ...]:
    return list_validations(status=status)


def list_by_evidence_grade(evidence_grade: EvidenceGrade) -> tuple[Validation, ...]:
    return list_validations(evidence_grade=evidence_grade)


def list_by_validation_type(validation_type: ValidationType) -> tuple[Validation, ...]:
    return list_validations(validation_type=validation_type)


__all__ = [
    "DuplicateValidationError",
    "Validation",
    "assemble_validation",
    "get_validation_row",
    "insert_validation",
    "list_by_evidence_grade",
    "list_by_hypothesis",
    "list_by_status",
    "list_by_validation_type",
    "list_validations",
]
