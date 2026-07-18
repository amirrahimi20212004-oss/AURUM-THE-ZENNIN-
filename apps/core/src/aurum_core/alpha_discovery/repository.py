"""The assembled `AlphaCandidate`/`AlphaEvidence`/`AlphaAssessment` read
models (`docs/53` §4.3/§4.4/§4.5) -- mirrors `strategy_evolution.
repository`'s "immutable row + fields resolved fresh from the event
log" assembly for `AlphaCandidate`. `AlphaEvidence`/`AlphaAssessment`
are plain, immutable row reads -- no event log to walk. Unlike every
prior repository.py in this arc, this one needs no `TYPE_CHECKING`
circular-import guard for evidence, since `AlphaEvidence` is a genuine,
separately-persisted table, not embedded in an event payload (ADR-0037
Context).
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select

from aurum_core.alpha_discovery.db import session_scope
from aurum_core.alpha_discovery.events import list_events_for_candidate
from aurum_core.alpha_discovery.lifecycle import AlphaStatus
from aurum_core.alpha_discovery.models import (
    AlphaAssessmentRow,
    AlphaCandidateRow,
    AlphaEvidenceRow,
)
from aurum_core.common.time import require_utc

_STATUS_BY_KIND: dict[str, AlphaStatus] = {
    "DISCOVERED": "discovered",
    "REVIEWED": "candidate",
    "SUBMITTED": "under_review",
    "VALIDATED": "validated",
    "APPROVED": "approved",
    "REJECTED": "rejected",
    "ARCHIVED": "archived",
}
"""`ASSESSMENT_RECORDED`/`EVIDENCE_ATTACHED` never change status."""

_CONFIDENCE_KINDS = frozenset({"DISCOVERED", "REVIEWED", "VALIDATED"})


class DuplicateAlphaCandidateError(ValueError):
    """Raised when `insert_candidate` is asked to create an
    `alpha_candidate_id` that already exists -- a candidate is a fact,
    never silently overwritten (docs/02 P-06)."""


class DuplicateEvidenceError(ValueError):
    """Raised when `insert_evidence` is asked to create an
    `evidence_id` that already exists."""


class DuplicateAssessmentError(ValueError):
    """Raised when `insert_assessment` is asked to create an
    `assessment_id` that already exists."""


@dataclass(frozen=True, slots=True, kw_only=True)
class AlphaCandidate:
    alpha_candidate_id: str
    name: str
    source_strategy: str | None
    source_hypothesis: str | None
    source_relationship: str | None
    experiment_id: str | None
    signal_type: str
    confidence_score: Decimal | None
    status: AlphaStatus
    validated_at: datetime | None
    notes: str | None
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class AlphaEvidence:
    evidence_id: str
    alpha_candidate_id: str
    evidence_type: str
    reference: str
    summary: str
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class AlphaAssessment:
    assessment_id: str
    alpha_candidate_id: str
    validation_reference: str | None
    monte_carlo_reference: str | None
    behavioural_reference: str | None
    assessment_result: str
    confidence: Decimal
    summary: str
    created_at: datetime


def insert_candidate(
    *,
    alpha_candidate_id: str,
    name: str,
    signal_type: str,
    created_at: datetime,
    source_strategy: str | None = None,
    source_hypothesis: str | None = None,
    source_relationship: str | None = None,
    experiment_id: str | None = None,
    notes: str | None = None,
) -> None:
    if not alpha_candidate_id.strip():
        raise ValueError("alpha_candidate_id must be a non-empty string")
    if not name.strip():
        raise ValueError("name must be a non-empty string")
    if not signal_type.strip():
        raise ValueError("signal_type must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(AlphaCandidateRow, alpha_candidate_id) is not None:
            raise DuplicateAlphaCandidateError(
                f"alpha_candidate_id {alpha_candidate_id!r} already exists"
            )
        session.add(
            AlphaCandidateRow(
                alpha_candidate_id=alpha_candidate_id,
                name=name,
                source_strategy=source_strategy,
                source_hypothesis=source_hypothesis,
                source_relationship=source_relationship,
                experiment_id=experiment_id,
                signal_type=signal_type,
                notes=notes,
                created_at=created_at,
            )
        )


def get_candidate_row(alpha_candidate_id: str) -> AlphaCandidateRow | None:
    with session_scope() as session:
        return session.get(AlphaCandidateRow, alpha_candidate_id)


def assemble_candidate(alpha_candidate_id: str) -> AlphaCandidate:
    row = get_candidate_row(alpha_candidate_id)
    if row is None:
        raise LookupError(f"no alpha candidate {alpha_candidate_id!r}")
    events = list_events_for_candidate(alpha_candidate_id)

    status: AlphaStatus = "discovered"
    confidence_score: Decimal | None = None
    validated_at: datetime | None = None

    for event in events:
        if event.kind in _STATUS_BY_KIND:
            status = _STATUS_BY_KIND[event.kind]
        if event.kind == "VALIDATED":
            validated_at = event.recorded_at
        if event.kind in _CONFIDENCE_KINDS:
            raw_confidence = event.payload.get("confidence_score")
            if raw_confidence is not None:
                confidence_score = Decimal(raw_confidence)

    return AlphaCandidate(
        alpha_candidate_id=row.alpha_candidate_id,
        name=row.name,
        source_strategy=row.source_strategy,
        source_hypothesis=row.source_hypothesis,
        source_relationship=row.source_relationship,
        experiment_id=row.experiment_id,
        signal_type=row.signal_type,
        confidence_score=confidence_score,
        status=status,
        validated_at=validated_at,
        notes=row.notes,
        created_at=row.created_at,
    )


def list_candidates(
    *,
    status: AlphaStatus | None = None,
    source_strategy: str | None = None,
    source_hypothesis: str | None = None,
    source_relationship: str | None = None,
) -> tuple[AlphaCandidate, ...]:
    """Generic filter query the named monitoring queries (`docs/53` §7)
    are built from. `status` is filtered in Python after assembly,
    since it is derived from the event log, never a queryable column
    directly."""
    with session_scope() as session:
        query = select(AlphaCandidateRow)
        if source_strategy is not None:
            query = query.where(AlphaCandidateRow.source_strategy == source_strategy)
        if source_hypothesis is not None:
            query = query.where(
                AlphaCandidateRow.source_hypothesis == source_hypothesis
            )
        if source_relationship is not None:
            query = query.where(
                AlphaCandidateRow.source_relationship == source_relationship
            )
        query = query.order_by(AlphaCandidateRow.created_at)
        rows = session.execute(query).scalars().all()
        candidate_ids = tuple(row.alpha_candidate_id for row in rows)

    candidates = tuple(
        assemble_candidate(candidate_id) for candidate_id in candidate_ids
    )
    if status is not None:
        candidates = tuple(c for c in candidates if c.status == status)
    return candidates


def list_by_status(status: AlphaStatus) -> tuple[AlphaCandidate, ...]:
    return list_candidates(status=status)


def list_by_strategy(source_strategy: str) -> tuple[AlphaCandidate, ...]:
    return list_candidates(source_strategy=source_strategy)


def list_by_hypothesis(source_hypothesis: str) -> tuple[AlphaCandidate, ...]:
    return list_candidates(source_hypothesis=source_hypothesis)


def list_by_relationship(source_relationship: str) -> tuple[AlphaCandidate, ...]:
    return list_candidates(source_relationship=source_relationship)


def list_recently_validated(since: datetime) -> tuple[AlphaCandidate, ...]:
    """Caller supplies the cutoff explicitly -- no autonomous "recent"
    definition exists in this module (mirrors `market_universe.
    list_recently_validated`/`research_registry.list_recently_
    completed`'s identical precedent)."""
    require_utc(since, field_name="since")
    return tuple(
        c
        for c in list_candidates()
        if c.validated_at is not None and c.validated_at >= since
    )


def list_approved() -> tuple[AlphaCandidate, ...]:
    return list_by_status("approved")


def list_rejected() -> tuple[AlphaCandidate, ...]:
    return list_by_status("rejected")


def list_archived() -> tuple[AlphaCandidate, ...]:
    return list_by_status("archived")


def list_awaiting_review() -> tuple[AlphaCandidate, ...]:
    return list_by_status("under_review")


def insert_evidence(
    *,
    evidence_id: str,
    alpha_candidate_id: str,
    evidence_type: str,
    reference: str,
    summary: str,
    created_at: datetime,
) -> None:
    if not evidence_id.strip():
        raise ValueError("evidence_id must be a non-empty string")
    if not evidence_type.strip():
        raise ValueError("evidence_type must be a non-empty string")
    if not reference.strip():
        raise ValueError("reference must be a non-empty string")
    if not summary.strip():
        raise ValueError("summary must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(AlphaEvidenceRow, evidence_id) is not None:
            raise DuplicateEvidenceError(f"evidence_id {evidence_id!r} already exists")
        session.add(
            AlphaEvidenceRow(
                evidence_id=evidence_id,
                alpha_candidate_id=alpha_candidate_id,
                evidence_type=evidence_type,
                reference=reference,
                summary=summary,
                created_at=created_at,
            )
        )


def get_evidence_row(evidence_id: str) -> AlphaEvidenceRow | None:
    with session_scope() as session:
        return session.get(AlphaEvidenceRow, evidence_id)


def assemble_evidence(evidence_id: str) -> AlphaEvidence:
    row = get_evidence_row(evidence_id)
    if row is None:
        raise LookupError(f"no evidence {evidence_id!r}")
    return AlphaEvidence(
        evidence_id=row.evidence_id,
        alpha_candidate_id=row.alpha_candidate_id,
        evidence_type=row.evidence_type,
        reference=row.reference,
        summary=row.summary,
        created_at=row.created_at,
    )


def list_evidence_by_candidate(alpha_candidate_id: str) -> tuple[AlphaEvidence, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(AlphaEvidenceRow)
                .where(AlphaEvidenceRow.alpha_candidate_id == alpha_candidate_id)
                .order_by(AlphaEvidenceRow.created_at)
            )
            .scalars()
            .all()
        )
        evidence_ids = tuple(row.evidence_id for row in rows)
    return tuple(assemble_evidence(evidence_id) for evidence_id in evidence_ids)


def insert_assessment(
    *,
    assessment_id: str,
    alpha_candidate_id: str,
    assessment_result: str,
    confidence: Decimal,
    summary: str,
    created_at: datetime,
    validation_reference: str | None = None,
    monte_carlo_reference: str | None = None,
    behavioural_reference: str | None = None,
) -> None:
    if not assessment_id.strip():
        raise ValueError("assessment_id must be a non-empty string")
    if not assessment_result.strip():
        raise ValueError("assessment_result must be a non-empty string")
    if not summary.strip():
        raise ValueError("summary must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(AlphaAssessmentRow, assessment_id) is not None:
            raise DuplicateAssessmentError(
                f"assessment_id {assessment_id!r} already exists"
            )
        session.add(
            AlphaAssessmentRow(
                assessment_id=assessment_id,
                alpha_candidate_id=alpha_candidate_id,
                validation_reference=validation_reference,
                monte_carlo_reference=monte_carlo_reference,
                behavioural_reference=behavioural_reference,
                assessment_result=assessment_result,
                confidence=confidence,
                summary=summary,
                created_at=created_at,
            )
        )


def get_assessment_row(assessment_id: str) -> AlphaAssessmentRow | None:
    with session_scope() as session:
        return session.get(AlphaAssessmentRow, assessment_id)


def assemble_assessment(assessment_id: str) -> AlphaAssessment:
    row = get_assessment_row(assessment_id)
    if row is None:
        raise LookupError(f"no assessment {assessment_id!r}")
    return AlphaAssessment(
        assessment_id=row.assessment_id,
        alpha_candidate_id=row.alpha_candidate_id,
        validation_reference=row.validation_reference,
        monte_carlo_reference=row.monte_carlo_reference,
        behavioural_reference=row.behavioural_reference,
        assessment_result=row.assessment_result,
        confidence=Decimal(row.confidence),
        summary=row.summary,
        created_at=row.created_at,
    )


def list_assessments_by_candidate(
    alpha_candidate_id: str,
) -> tuple[AlphaAssessment, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(AlphaAssessmentRow)
                .where(AlphaAssessmentRow.alpha_candidate_id == alpha_candidate_id)
                .order_by(AlphaAssessmentRow.created_at)
            )
            .scalars()
            .all()
        )
        assessment_ids = tuple(row.assessment_id for row in rows)
    return tuple(assemble_assessment(assessment_id) for assessment_id in assessment_ids)


__all__ = [
    "AlphaAssessment",
    "AlphaCandidate",
    "AlphaEvidence",
    "DuplicateAlphaCandidateError",
    "DuplicateAssessmentError",
    "DuplicateEvidenceError",
    "assemble_assessment",
    "assemble_candidate",
    "assemble_evidence",
    "get_assessment_row",
    "get_candidate_row",
    "get_evidence_row",
    "insert_assessment",
    "insert_candidate",
    "insert_evidence",
    "list_approved",
    "list_archived",
    "list_assessments_by_candidate",
    "list_awaiting_review",
    "list_by_hypothesis",
    "list_by_relationship",
    "list_by_status",
    "list_by_strategy",
    "list_candidates",
    "list_evidence_by_candidate",
    "list_recently_validated",
    "list_rejected",
]
