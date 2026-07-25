"""The assembled `ValidationStudy`/`ValidationResult`/`ValidationScore`/
`ValidationEvidence`/`ValidationSnapshot`/`ValidationHistory`/
`ValidationReport` read models (`docs/69` §4/§14). `ValidationStudy`
mirrors `decision_authorization.Decision`'s own "immutable row + status
resolved fresh from the event log" assembly, using `lifecycle
.resolve_validation_status`'s own priority-ordered resolution. The
other six entities are plain immutable rows -- none has a lifecycle
diagram of its own.

Supersession key is `(target_type, target_id)` -- a `ValidationStudy`
targets one specific, individually-addressable research object of an
arbitrary kind, mirroring `decision_authorization.Decision`'s own
per-target key precedent but composite, since `target_id` alone is not
guaranteed unique across different `target_type`s. `rejected` and
`expired` are both deliberately excluded from the "current,
supersedable" status set -- rejection is a deliberate governance
judgement (`decision_authorization`'s own precedent) and expiry is
already a formal, dedicated retirement (`lifecycle_ops
.expire_validation_study`), neither is a stale draft to be quietly
swept aside by a routine re-registration.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select

from aurum_core.common.time import require_utc
from aurum_core.research.db import session_scope
from aurum_core.research.validation_science.events import list_events_for_study
from aurum_core.research.validation_science.lifecycle import (
    ValidationStatus,
    resolve_validation_status,
)
from aurum_core.research.validation_science.models import (
    ValidationEvidenceRow,
    ValidationHistoryRow,
    ValidationReportRow,
    ValidationResultRow,
    ValidationScoreRow,
    ValidationSnapshotRow,
    ValidationStudyRow,
)

_SUPERSEDABLE_STATUSES: frozenset[str] = frozenset(
    {"draft", "evaluated", "validated", "conditionally_validated"}
)
"""Never `"rejected"` or `"expired"` -- module docstring."""


class DuplicateValidationStudyError(ValueError):
    """Raised when `insert_validation_study` is asked to create a
    `validation_study_id` that already exists -- a fact, never silently
    overwritten (docs/02 P-06)."""


class DuplicateValidationResultError(ValueError):
    """Raised when `insert_validation_result` is asked to create a
    `validation_result_id` that already exists."""


class DuplicateValidationScoreError(ValueError):
    """Raised when `insert_validation_score` is asked to create a
    `validation_score_id` that already exists."""


class DuplicateValidationEvidenceError(ValueError):
    """Raised when `insert_validation_evidence` is asked to create a
    `validation_evidence_id` that already exists."""


class DuplicateValidationSnapshotError(ValueError):
    """Raised when `insert_validation_snapshot` is asked to create a
    `validation_snapshot_id` that already exists."""


class DuplicateValidationHistoryError(ValueError):
    """Raised when `insert_validation_history` is asked to create a
    `validation_history_id` that already exists."""


class DuplicateValidationReportError(ValueError):
    """Raised when `insert_validation_report` is asked to create a
    `validation_report_id` that already exists."""


def _assessments_to_decimal(raw: dict[str, Any]) -> dict[str, Decimal]:
    return {key: Decimal(value) for key, value in raw.items()}


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationStudy:
    validation_study_id: str
    target_type: str
    target_id: str
    version: int
    status: ValidationStatus
    parameters_version: str
    overall_validation_score: Decimal
    assessments: dict[str, Decimal]
    outcome: str
    reasoning: str
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationResult:
    validation_result_id: str
    validation_study_id: str
    metric_type: str
    value: Decimal | None
    narrative: str
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationScore:
    validation_score_id: str
    validation_study_id: str
    dimension_type: str
    value: Decimal
    narrative: str
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationEvidence:
    validation_evidence_id: str
    validation_study_id: str
    category: str
    evidence_type: str
    value: Decimal | None
    detected: bool | None
    narrative: str
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationSnapshot:
    validation_snapshot_id: str
    validation_study_id: str
    summary: str
    statistical_findings: str
    bias_findings: str
    robustness_findings: str
    failure_conditions: str
    confidence_assessment: str
    recommendation: str
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationHistory:
    validation_history_id: str
    target_type: str
    target_id: str
    previous_validation_study_id: str
    new_validation_study_id: str
    previous_score: Decimal
    new_score: Decimal
    previous_outcome: str
    new_outcome: str
    new_version: int
    recorded_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationReport:
    validation_report_id: str
    validation_study_id: str
    report_text: str
    metrics_summary: dict[str, Decimal | None]
    scores_summary: dict[str, Decimal]
    evidence_summary: dict[str, Decimal]
    created_at: datetime


# --- ValidationStudy -------------------------------------------------


def insert_validation_study(
    *,
    validation_study_id: str,
    target_type: str,
    target_id: str,
    version: int,
    parameters_version: str,
    overall_validation_score: Decimal,
    assessments: dict[str, Decimal],
    outcome: str,
    reasoning: str,
    created_at: datetime,
) -> None:
    if not validation_study_id.strip():
        raise ValueError("validation_study_id must be a non-empty string")
    if not target_type.strip():
        raise ValueError("target_type must be a non-empty string")
    if not target_id.strip():
        raise ValueError("target_id must be a non-empty string")
    if version < 1:
        raise ValueError(f"version must be at least 1, got {version}")
    if not parameters_version.strip():
        raise ValueError("parameters_version must be a non-empty string")
    if not (Decimal(0) <= overall_validation_score <= Decimal(1)):
        raise ValueError("overall_validation_score must be in [0, 1]")
    if not outcome.strip():
        raise ValueError("outcome must be a non-empty string")
    if not reasoning.strip():
        raise ValueError("reasoning must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(ValidationStudyRow, validation_study_id) is not None:
            raise DuplicateValidationStudyError(
                f"validation_study_id {validation_study_id!r} already exists"
            )
        session.add(
            ValidationStudyRow(
                validation_study_id=validation_study_id,
                target_type=target_type,
                target_id=target_id,
                version=version,
                parameters_version=parameters_version,
                overall_validation_score=overall_validation_score,
                assessments={k: str(v) for k, v in assessments.items()},
                outcome=outcome,
                reasoning=reasoning,
                created_at=created_at,
            )
        )


def get_validation_study_row(validation_study_id: str) -> ValidationStudyRow | None:
    with session_scope() as session:
        return session.get(ValidationStudyRow, validation_study_id)


def assemble_validation_study(validation_study_id: str) -> ValidationStudy:
    row = get_validation_study_row(validation_study_id)
    if row is None:
        raise LookupError(f"no validation study {validation_study_id!r}")
    events = list_events_for_study(validation_study_id)
    fired_kinds = frozenset(event.kind for event in events)
    status = resolve_validation_status(fired_kinds)

    return ValidationStudy(
        validation_study_id=row.validation_study_id,
        target_type=row.target_type,
        target_id=row.target_id,
        version=row.version,
        status=status,
        parameters_version=row.parameters_version,
        overall_validation_score=row.overall_validation_score,
        assessments=_assessments_to_decimal(row.assessments),
        outcome=row.outcome,
        reasoning=row.reasoning,
        created_at=row.created_at,
    )


def _list_all_validation_study_ids() -> tuple[str, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(ValidationStudyRow).order_by(ValidationStudyRow.created_at)
            )
            .scalars()
            .all()
        )
        return tuple(row.validation_study_id for row in rows)


def list_all_validation_studies() -> tuple[ValidationStudy, ...]:
    """Every validation study ever created, oldest first -- the shared
    base every other status/monitoring query filters or sorts from."""
    return tuple(
        assemble_validation_study(vid) for vid in _list_all_validation_study_ids()
    )


def list_validation_studies_by_status(
    status: ValidationStatus,
) -> tuple[ValidationStudy, ...]:
    return tuple(s for s in list_all_validation_studies() if s.status == status)


def list_validation_studies_for_target(
    *, target_type: str, target_id: str
) -> tuple[ValidationStudy, ...]:
    """`docs/69` §14: "Retrieve Validation History" precursor -- every
    version ever generated for this target, oldest first."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(ValidationStudyRow)
                .where(
                    ValidationStudyRow.target_type == target_type,
                    ValidationStudyRow.target_id == target_id,
                )
                .order_by(ValidationStudyRow.version)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.validation_study_id for row in rows)
    return tuple(assemble_validation_study(vid) for vid in ids)


def get_latest_validation_study() -> ValidationStudy | None:
    """`docs/69` §14: "Retrieve Latest Validation" -- the most recently
    created study platform-wide, regardless of target or status. A
    direct, single-row query (`ORDER BY created_at DESC LIMIT 1`) --
    proactively applying the disclosed, found-and-fixed Milestone 47
    performance lesson (`[[aurum-test-isolation-pattern]]`) from the
    start."""
    with session_scope() as session:
        row = session.execute(
            select(ValidationStudyRow)
            .order_by(ValidationStudyRow.created_at.desc())
            .limit(1)
        ).scalar_one_or_none()
        if row is None:
            return None
        validation_study_id = row.validation_study_id
    return assemble_validation_study(validation_study_id)


def get_latest_validation_study_for_target(
    *, target_type: str, target_id: str
) -> ValidationStudy | None:
    """The highest-`version` study for one target, regardless of
    status. A direct, single-row query for the identical reason
    `get_latest_validation_study` documents."""
    with session_scope() as session:
        row = session.execute(
            select(ValidationStudyRow)
            .where(
                ValidationStudyRow.target_type == target_type,
                ValidationStudyRow.target_id == target_id,
            )
            .order_by(ValidationStudyRow.version.desc())
            .limit(1)
        ).scalar_one_or_none()
        if row is None:
            return None
        validation_study_id = row.validation_study_id
    return assemble_validation_study(validation_study_id)


def get_current_validation_study_for_target(
    *, target_type: str, target_id: str, exclude_validation_study_id: str | None = None
) -> ValidationStudy | None:
    """The single supersedable (`draft`/`evaluated`/`validated`/
    `conditionally_validated` -- deliberately never `rejected`/`expired`)
    study for one target, if any. Scans candidate ids newest-first and
    stops at the first supersedable one found -- the same proactive
    bounded-scan technique `decision_authorization
    .get_current_decision_for_allocation_set` already established."""
    with session_scope() as session:
        candidate_ids = tuple(
            session.execute(
                select(ValidationStudyRow.validation_study_id)
                .where(
                    ValidationStudyRow.target_type == target_type,
                    ValidationStudyRow.target_id == target_id,
                )
                .order_by(ValidationStudyRow.version.desc())
            )
            .scalars()
            .all()
        )
    for validation_study_id in candidate_ids:
        if validation_study_id == exclude_validation_study_id:
            continue
        candidate = assemble_validation_study(validation_study_id)
        if candidate.status in _SUPERSEDABLE_STATUSES:
            return candidate
    return None


def get_validation_study_by_version(
    *, target_type: str, target_id: str, version: int
) -> ValidationStudy | None:
    for study in list_validation_studies_for_target(
        target_type=target_type, target_id=target_id
    ):
        if study.version == version:
            return study
    return None


def list_validation_studies_by_outcome(outcome: str) -> tuple[ValidationStudy, ...]:
    """`docs/69` §14: "Retrieve Validation Reports"' own outcome-filter
    precursor."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(ValidationStudyRow)
                .where(ValidationStudyRow.outcome == outcome)
                .order_by(ValidationStudyRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.validation_study_id for row in rows)
    return tuple(assemble_validation_study(vid) for vid in ids)


def list_validated_studies() -> tuple[ValidationStudy, ...]:
    return list_validation_studies_by_outcome("validated")


def list_rejected_studies() -> tuple[ValidationStudy, ...]:
    return list_validation_studies_by_outcome("rejected")


def list_expired_studies() -> tuple[ValidationStudy, ...]:
    """Status, not outcome (`lifecycle` module docstring: expiry is
    never an outcome)."""
    return list_validation_studies_by_status("expired")


# --- ValidationResult -------------------------------------------------


def insert_validation_result(
    *,
    validation_result_id: str,
    validation_study_id: str,
    metric_type: str,
    value: Decimal | None,
    narrative: str,
    created_at: datetime,
) -> None:
    if not validation_result_id.strip():
        raise ValueError("validation_result_id must be a non-empty string")
    if not metric_type.strip():
        raise ValueError("metric_type must be a non-empty string")
    if not narrative.strip():
        raise ValueError("narrative must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(ValidationResultRow, validation_result_id) is not None:
            raise DuplicateValidationResultError(
                f"validation_result_id {validation_result_id!r} already exists"
            )
        session.add(
            ValidationResultRow(
                validation_result_id=validation_result_id,
                validation_study_id=validation_study_id,
                metric_type=metric_type,
                value=value,
                narrative=narrative,
                created_at=created_at,
            )
        )


def get_validation_result_row(validation_result_id: str) -> ValidationResultRow | None:
    with session_scope() as session:
        return session.get(ValidationResultRow, validation_result_id)


def assemble_validation_result(validation_result_id: str) -> ValidationResult:
    row = get_validation_result_row(validation_result_id)
    if row is None:
        raise LookupError(f"no validation result {validation_result_id!r}")
    return ValidationResult(
        validation_result_id=row.validation_result_id,
        validation_study_id=row.validation_study_id,
        metric_type=row.metric_type,
        value=row.value,
        narrative=row.narrative,
        created_at=row.created_at,
    )


def list_results_for_study(validation_study_id: str) -> tuple[ValidationResult, ...]:
    """`docs/69` §14: "Retrieve Validation Metrics"."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(ValidationResultRow)
                .where(ValidationResultRow.validation_study_id == validation_study_id)
                .order_by(ValidationResultRow.validation_result_id)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.validation_result_id for row in rows)
    return tuple(assemble_validation_result(rid) for rid in ids)


def get_result_by_metric_type(
    validation_study_id: str, metric_type: str
) -> ValidationResult | None:
    for result in list_results_for_study(validation_study_id):
        if result.metric_type == metric_type:
            return result
    return None


# --- ValidationScore -------------------------------------------------


def insert_validation_score(
    *,
    validation_score_id: str,
    validation_study_id: str,
    dimension_type: str,
    value: Decimal,
    narrative: str,
    created_at: datetime,
) -> None:
    if not validation_score_id.strip():
        raise ValueError("validation_score_id must be a non-empty string")
    if not dimension_type.strip():
        raise ValueError("dimension_type must be a non-empty string")
    if not narrative.strip():
        raise ValueError("narrative must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(ValidationScoreRow, validation_score_id) is not None:
            raise DuplicateValidationScoreError(
                f"validation_score_id {validation_score_id!r} already exists"
            )
        session.add(
            ValidationScoreRow(
                validation_score_id=validation_score_id,
                validation_study_id=validation_study_id,
                dimension_type=dimension_type,
                value=value,
                narrative=narrative,
                created_at=created_at,
            )
        )


def get_validation_score_row(validation_score_id: str) -> ValidationScoreRow | None:
    with session_scope() as session:
        return session.get(ValidationScoreRow, validation_score_id)


def assemble_validation_score(validation_score_id: str) -> ValidationScore:
    row = get_validation_score_row(validation_score_id)
    if row is None:
        raise LookupError(f"no validation score {validation_score_id!r}")
    return ValidationScore(
        validation_score_id=row.validation_score_id,
        validation_study_id=row.validation_study_id,
        dimension_type=row.dimension_type,
        value=row.value,
        narrative=row.narrative,
        created_at=row.created_at,
    )


def list_scores_for_study(validation_study_id: str) -> tuple[ValidationScore, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(ValidationScoreRow)
                .where(ValidationScoreRow.validation_study_id == validation_study_id)
                .order_by(ValidationScoreRow.validation_score_id)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.validation_score_id for row in rows)
    return tuple(assemble_validation_score(sid) for sid in ids)


def get_score_by_dimension_type(
    validation_study_id: str, dimension_type: str
) -> ValidationScore | None:
    for score in list_scores_for_study(validation_study_id):
        if score.dimension_type == dimension_type:
            return score
    return None


# --- ValidationEvidence -------------------------------------------------


def insert_validation_evidence(
    *,
    validation_evidence_id: str,
    validation_study_id: str,
    category: str,
    evidence_type: str,
    value: Decimal | None,
    detected: bool | None,
    narrative: str,
    created_at: datetime,
) -> None:
    if not validation_evidence_id.strip():
        raise ValueError("validation_evidence_id must be a non-empty string")
    if not category.strip():
        raise ValueError("category must be a non-empty string")
    if not evidence_type.strip():
        raise ValueError("evidence_type must be a non-empty string")
    if not narrative.strip():
        raise ValueError("narrative must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(ValidationEvidenceRow, validation_evidence_id) is not None:
            raise DuplicateValidationEvidenceError(
                f"validation_evidence_id {validation_evidence_id!r} already exists"
            )
        session.add(
            ValidationEvidenceRow(
                validation_evidence_id=validation_evidence_id,
                validation_study_id=validation_study_id,
                category=category,
                evidence_type=evidence_type,
                value=value,
                detected=detected,
                narrative=narrative,
                created_at=created_at,
            )
        )


def get_validation_evidence_row(
    validation_evidence_id: str,
) -> ValidationEvidenceRow | None:
    with session_scope() as session:
        return session.get(ValidationEvidenceRow, validation_evidence_id)


def assemble_validation_evidence(validation_evidence_id: str) -> ValidationEvidence:
    row = get_validation_evidence_row(validation_evidence_id)
    if row is None:
        raise LookupError(f"no validation evidence {validation_evidence_id!r}")
    return ValidationEvidence(
        validation_evidence_id=row.validation_evidence_id,
        validation_study_id=row.validation_study_id,
        category=row.category,
        evidence_type=row.evidence_type,
        value=row.value,
        detected=row.detected,
        narrative=row.narrative,
        created_at=row.created_at,
    )


def list_evidence_for_study(validation_study_id: str) -> tuple[ValidationEvidence, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(ValidationEvidenceRow)
                .where(ValidationEvidenceRow.validation_study_id == validation_study_id)
                .order_by(ValidationEvidenceRow.validation_evidence_id)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.validation_evidence_id for row in rows)
    return tuple(assemble_validation_evidence(eid) for eid in ids)


def list_evidence_by_category(
    validation_study_id: str, category: str
) -> tuple[ValidationEvidence, ...]:
    return tuple(
        e
        for e in list_evidence_for_study(validation_study_id)
        if e.category == category
    )


# --- ValidationSnapshot -------------------------------------------------


def insert_validation_snapshot(
    *,
    validation_snapshot_id: str,
    validation_study_id: str,
    summary: str,
    statistical_findings: str,
    bias_findings: str,
    robustness_findings: str,
    failure_conditions: str,
    confidence_assessment: str,
    recommendation: str,
    created_at: datetime,
) -> None:
    if not validation_snapshot_id.strip():
        raise ValueError("validation_snapshot_id must be a non-empty string")
    if not summary.strip():
        raise ValueError("summary must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(ValidationSnapshotRow, validation_snapshot_id) is not None:
            raise DuplicateValidationSnapshotError(
                f"validation_snapshot_id {validation_snapshot_id!r} already exists"
            )
        session.add(
            ValidationSnapshotRow(
                validation_snapshot_id=validation_snapshot_id,
                validation_study_id=validation_study_id,
                summary=summary,
                statistical_findings=statistical_findings,
                bias_findings=bias_findings,
                robustness_findings=robustness_findings,
                failure_conditions=failure_conditions,
                confidence_assessment=confidence_assessment,
                recommendation=recommendation,
                created_at=created_at,
            )
        )


def get_validation_snapshot_row(
    validation_snapshot_id: str,
) -> ValidationSnapshotRow | None:
    with session_scope() as session:
        return session.get(ValidationSnapshotRow, validation_snapshot_id)


def assemble_validation_snapshot(validation_snapshot_id: str) -> ValidationSnapshot:
    row = get_validation_snapshot_row(validation_snapshot_id)
    if row is None:
        raise LookupError(f"no validation snapshot {validation_snapshot_id!r}")
    return ValidationSnapshot(
        validation_snapshot_id=row.validation_snapshot_id,
        validation_study_id=row.validation_study_id,
        summary=row.summary,
        statistical_findings=row.statistical_findings,
        bias_findings=row.bias_findings,
        robustness_findings=row.robustness_findings,
        failure_conditions=row.failure_conditions,
        confidence_assessment=row.confidence_assessment,
        recommendation=row.recommendation,
        created_at=row.created_at,
    )


def get_snapshot_for_study(validation_study_id: str) -> ValidationSnapshot | None:
    with session_scope() as session:
        row = session.execute(
            select(ValidationSnapshotRow).where(
                ValidationSnapshotRow.validation_study_id == validation_study_id
            )
        ).scalar_one_or_none()
        if row is None:
            return None
        validation_snapshot_id = row.validation_snapshot_id
    return assemble_validation_snapshot(validation_snapshot_id)


# --- ValidationHistory -------------------------------------------------


def insert_validation_history(
    *,
    validation_history_id: str,
    target_type: str,
    target_id: str,
    previous_validation_study_id: str,
    new_validation_study_id: str,
    previous_score: Decimal,
    new_score: Decimal,
    previous_outcome: str,
    new_outcome: str,
    new_version: int,
    recorded_at: datetime,
) -> None:
    if not validation_history_id.strip():
        raise ValueError("validation_history_id must be a non-empty string")
    require_utc(recorded_at, field_name="recorded_at")
    with session_scope() as session:
        if session.get(ValidationHistoryRow, validation_history_id) is not None:
            raise DuplicateValidationHistoryError(
                f"validation_history_id {validation_history_id!r} already exists"
            )
        session.add(
            ValidationHistoryRow(
                validation_history_id=validation_history_id,
                target_type=target_type,
                target_id=target_id,
                previous_validation_study_id=previous_validation_study_id,
                new_validation_study_id=new_validation_study_id,
                previous_score=previous_score,
                new_score=new_score,
                previous_outcome=previous_outcome,
                new_outcome=new_outcome,
                new_version=new_version,
                recorded_at=recorded_at,
            )
        )


def get_validation_history_row(
    validation_history_id: str,
) -> ValidationHistoryRow | None:
    with session_scope() as session:
        return session.get(ValidationHistoryRow, validation_history_id)


def assemble_validation_history(validation_history_id: str) -> ValidationHistory:
    row = get_validation_history_row(validation_history_id)
    if row is None:
        raise LookupError(f"no validation history {validation_history_id!r}")
    return ValidationHistory(
        validation_history_id=row.validation_history_id,
        target_type=row.target_type,
        target_id=row.target_id,
        previous_validation_study_id=row.previous_validation_study_id,
        new_validation_study_id=row.new_validation_study_id,
        previous_score=row.previous_score,
        new_score=row.new_score,
        previous_outcome=row.previous_outcome,
        new_outcome=row.new_outcome,
        new_version=row.new_version,
        recorded_at=row.recorded_at,
    )


def list_history_for_target(
    *, target_type: str, target_id: str
) -> tuple[ValidationHistory, ...]:
    """`docs/69` §14: "Retrieve Validation History" -- the denormalized
    score/outcome delta log for one target, chronological."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(ValidationHistoryRow)
                .where(
                    ValidationHistoryRow.target_type == target_type,
                    ValidationHistoryRow.target_id == target_id,
                )
                .order_by(ValidationHistoryRow.new_version)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.validation_history_id for row in rows)
    return tuple(assemble_validation_history(hid) for hid in ids)


# --- ValidationReport -------------------------------------------------


def insert_validation_report(
    *,
    validation_report_id: str,
    validation_study_id: str,
    report_text: str,
    metrics_summary: dict[str, Decimal | None],
    scores_summary: dict[str, Decimal],
    evidence_summary: dict[str, Decimal],
    created_at: datetime,
) -> None:
    if not validation_report_id.strip():
        raise ValueError("validation_report_id must be a non-empty string")
    if not report_text.strip():
        raise ValueError("report_text must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(ValidationReportRow, validation_report_id) is not None:
            raise DuplicateValidationReportError(
                f"validation_report_id {validation_report_id!r} already exists"
            )
        session.add(
            ValidationReportRow(
                validation_report_id=validation_report_id,
                validation_study_id=validation_study_id,
                report_text=report_text,
                metrics_summary={
                    k: (str(v) if v is not None else None)
                    for k, v in metrics_summary.items()
                },
                scores_summary={k: str(v) for k, v in scores_summary.items()},
                evidence_summary={k: str(v) for k, v in evidence_summary.items()},
                created_at=created_at,
            )
        )


def get_validation_report_row(validation_report_id: str) -> ValidationReportRow | None:
    with session_scope() as session:
        return session.get(ValidationReportRow, validation_report_id)


def assemble_validation_report(validation_report_id: str) -> ValidationReport:
    row = get_validation_report_row(validation_report_id)
    if row is None:
        raise LookupError(f"no validation report {validation_report_id!r}")
    return ValidationReport(
        validation_report_id=row.validation_report_id,
        validation_study_id=row.validation_study_id,
        report_text=row.report_text,
        metrics_summary={
            k: (Decimal(v) if v is not None else None)
            for k, v in row.metrics_summary.items()
        },
        scores_summary=_assessments_to_decimal(row.scores_summary),
        evidence_summary=_assessments_to_decimal(row.evidence_summary),
        created_at=row.created_at,
    )


def get_report_for_study(validation_study_id: str) -> ValidationReport | None:
    """`docs/69` §14: "Retrieve Validation Reports"."""
    with session_scope() as session:
        row = session.execute(
            select(ValidationReportRow).where(
                ValidationReportRow.validation_study_id == validation_study_id
            )
        ).scalar_one_or_none()
        if row is None:
            return None
        validation_report_id = row.validation_report_id
    return assemble_validation_report(validation_report_id)


__all__ = [
    "DuplicateValidationEvidenceError",
    "DuplicateValidationHistoryError",
    "DuplicateValidationReportError",
    "DuplicateValidationResultError",
    "DuplicateValidationScoreError",
    "DuplicateValidationSnapshotError",
    "DuplicateValidationStudyError",
    "ValidationEvidence",
    "ValidationHistory",
    "ValidationReport",
    "ValidationResult",
    "ValidationScore",
    "ValidationSnapshot",
    "ValidationStudy",
    "assemble_validation_evidence",
    "assemble_validation_history",
    "assemble_validation_report",
    "assemble_validation_result",
    "assemble_validation_score",
    "assemble_validation_snapshot",
    "assemble_validation_study",
    "get_current_validation_study_for_target",
    "get_latest_validation_study",
    "get_latest_validation_study_for_target",
    "get_report_for_study",
    "get_result_by_metric_type",
    "get_score_by_dimension_type",
    "get_snapshot_for_study",
    "get_validation_evidence_row",
    "get_validation_history_row",
    "get_validation_report_row",
    "get_validation_result_row",
    "get_validation_score_row",
    "get_validation_snapshot_row",
    "get_validation_study_by_version",
    "get_validation_study_row",
    "insert_validation_evidence",
    "insert_validation_history",
    "insert_validation_report",
    "insert_validation_result",
    "insert_validation_score",
    "insert_validation_snapshot",
    "insert_validation_study",
    "list_all_validation_studies",
    "list_evidence_by_category",
    "list_evidence_for_study",
    "list_expired_studies",
    "list_history_for_target",
    "list_rejected_studies",
    "list_results_for_study",
    "list_scores_for_study",
    "list_validated_studies",
    "list_validation_studies_by_outcome",
    "list_validation_studies_by_status",
    "list_validation_studies_for_target",
]
