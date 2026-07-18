"""The assembled `ResearchExperiment`/`ExperimentResult` read models
(`docs/51` §4.3/§4.4) -- mirrors `market_universe.repository`'s
"immutable row + fields resolved fresh from the event log" assembly for
`ResearchExperiment`. `ExperimentResult` is a plain, immutable row read
-- no event log to walk (ADR-0035 Context).
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import select

from aurum_core.common.time import require_utc
from aurum_core.research_registry.db import session_scope
from aurum_core.research_registry.events import list_events_for_experiment
from aurum_core.research_registry.lifecycle import ExperimentStatus
from aurum_core.research_registry.models import (
    ExperimentResultRow,
    ExperimentRow,
)

if TYPE_CHECKING:
    # Avoids a real circular import: `evidence.py` imports this module for
    # `ResearchExperiment`/`assemble_experiment`; this module only needs
    # `EvidenceReference` for static typing, never at runtime.
    from aurum_core.research_registry.evidence import EvidenceReference

_STATUS_BY_KIND: dict[str, ExperimentStatus] = {
    "CREATED": "created",
    "STARTED": "running",
    "COMPLETED": "completed",
    "REVIEWED": "reviewed",
    "APPROVED": "approved",
    "REJECTED": "rejected",
    "ARCHIVED": "archived",
}
"""`RESULT_RECORDED`/`EVIDENCE_ATTACHED` are deliberately absent --
neither changes status (ADR-0035 Decision)."""

_TIMESTAMP_KINDS = frozenset({"STARTED", "COMPLETED"})


class DuplicateExperimentError(ValueError):
    """Raised when `insert_experiment` is asked to create an
    `experiment_id` that already exists -- an experiment is a fact,
    never silently overwritten (docs/02 P-06)."""


class DuplicateResultError(ValueError):
    """Raised when `insert_result` is asked to create a `result_id`
    that already exists."""


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchExperiment:
    experiment_id: str
    experiment_name: str
    experiment_type: str
    source_module: str
    related_hypothesis: str | None
    related_relationship: str | None
    related_strategy: str | None
    dataset_reference: str | None
    parameter_reference: str | None
    status: ExperimentStatus
    started_at: datetime | None
    completed_at: datetime | None
    notes: str | None
    evidence_references: "tuple[EvidenceReference, ...]"
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ExperimentResult:
    result_id: str
    experiment_id: str
    outcome: str
    confidence: Decimal
    validation_status: str
    summary: str
    evidence_references: "tuple[EvidenceReference, ...]"
    created_at: datetime


def insert_experiment(
    *,
    experiment_id: str,
    experiment_name: str,
    experiment_type: str,
    source_module: str,
    created_at: datetime,
    related_hypothesis: str | None = None,
    related_relationship: str | None = None,
    related_strategy: str | None = None,
    dataset_reference: str | None = None,
    parameter_reference: str | None = None,
    notes: str | None = None,
) -> None:
    if not experiment_id.strip():
        raise ValueError("experiment_id must be a non-empty string")
    if not experiment_name.strip():
        raise ValueError("experiment_name must be a non-empty string")
    if not experiment_type.strip():
        raise ValueError("experiment_type must be a non-empty string")
    if not source_module.strip():
        raise ValueError("source_module must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(ExperimentRow, experiment_id) is not None:
            raise DuplicateExperimentError(
                f"experiment_id {experiment_id!r} already exists"
            )
        session.add(
            ExperimentRow(
                experiment_id=experiment_id,
                experiment_name=experiment_name,
                experiment_type=experiment_type,
                source_module=source_module,
                related_hypothesis=related_hypothesis,
                related_relationship=related_relationship,
                related_strategy=related_strategy,
                dataset_reference=dataset_reference,
                parameter_reference=parameter_reference,
                notes=notes,
                created_at=created_at,
            )
        )


def get_experiment_row(experiment_id: str) -> ExperimentRow | None:
    with session_scope() as session:
        return session.get(ExperimentRow, experiment_id)


def assemble_experiment(experiment_id: str) -> ResearchExperiment:
    from aurum_core.research_registry.evidence import EvidenceReference

    row = get_experiment_row(experiment_id)
    if row is None:
        raise LookupError(f"no experiment {experiment_id!r}")
    events = list_events_for_experiment(experiment_id)

    status: ExperimentStatus = "created"
    started_at: datetime | None = None
    completed_at: datetime | None = None
    evidence_references: list[EvidenceReference] = []

    for event in events:
        if event.kind in _STATUS_BY_KIND:
            status = _STATUS_BY_KIND[event.kind]
        if event.kind == "STARTED":
            started_at = event.recorded_at
        if event.kind == "COMPLETED":
            completed_at = event.recorded_at
        if event.kind == "EVIDENCE_ATTACHED":
            for raw in event.payload["references"]:
                evidence_references.append(
                    EvidenceReference(
                        kind=raw["kind"],
                        reference_id=raw["reference_id"],
                        description=raw.get("description"),
                    )
                )

    return ResearchExperiment(
        experiment_id=row.experiment_id,
        experiment_name=row.experiment_name,
        experiment_type=row.experiment_type,
        source_module=row.source_module,
        related_hypothesis=row.related_hypothesis,
        related_relationship=row.related_relationship,
        related_strategy=row.related_strategy,
        dataset_reference=row.dataset_reference,
        parameter_reference=row.parameter_reference,
        status=status,
        started_at=started_at,
        completed_at=completed_at,
        notes=row.notes,
        evidence_references=tuple(evidence_references),
        created_at=row.created_at,
    )


def list_experiments(
    *,
    status: ExperimentStatus | None = None,
    source_module: str | None = None,
    related_hypothesis: str | None = None,
    related_relationship: str | None = None,
) -> tuple[ResearchExperiment, ...]:
    """Generic filter query the named monitoring queries (`docs/51` §7)
    are built from. `status` is filtered in Python after assembly,
    since it is derived from the event log, never a queryable column
    directly."""
    with session_scope() as session:
        query = select(ExperimentRow)
        if source_module is not None:
            query = query.where(ExperimentRow.source_module == source_module)
        if related_hypothesis is not None:
            query = query.where(ExperimentRow.related_hypothesis == related_hypothesis)
        if related_relationship is not None:
            query = query.where(
                ExperimentRow.related_relationship == related_relationship
            )
        query = query.order_by(ExperimentRow.created_at)
        rows = session.execute(query).scalars().all()
        experiment_ids = tuple(row.experiment_id for row in rows)

    experiments = tuple(
        assemble_experiment(experiment_id) for experiment_id in experiment_ids
    )
    if status is not None:
        experiments = tuple(e for e in experiments if e.status == status)
    return experiments


def list_by_status(status: ExperimentStatus) -> tuple[ResearchExperiment, ...]:
    return list_experiments(status=status)


def list_by_module(source_module: str) -> tuple[ResearchExperiment, ...]:
    return list_experiments(source_module=source_module)


def list_by_hypothesis(related_hypothesis: str) -> tuple[ResearchExperiment, ...]:
    return list_experiments(related_hypothesis=related_hypothesis)


def list_by_relationship(related_relationship: str) -> tuple[ResearchExperiment, ...]:
    return list_experiments(related_relationship=related_relationship)


def list_recently_completed(since: datetime) -> tuple[ResearchExperiment, ...]:
    """Caller supplies the cutoff explicitly -- no autonomous "recent"
    definition exists in this module (mirrors `market_universe.
    list_recently_validated`'s identical precedent)."""
    require_utc(since, field_name="since")
    return tuple(
        e
        for e in list_experiments()
        if e.completed_at is not None and e.completed_at >= since
    )


def list_approved() -> tuple[ResearchExperiment, ...]:
    return list_by_status("approved")


def list_rejected() -> tuple[ResearchExperiment, ...]:
    return list_by_status("rejected")


def list_archived() -> tuple[ResearchExperiment, ...]:
    return list_by_status("archived")


def insert_result(
    *,
    result_id: str,
    experiment_id: str,
    outcome: str,
    confidence: Decimal,
    validation_status: str,
    summary: str,
    evidence_references: "tuple[EvidenceReference, ...]",
    created_at: datetime,
) -> None:
    if not result_id.strip():
        raise ValueError("result_id must be a non-empty string")
    if not outcome.strip():
        raise ValueError("outcome must be a non-empty string")
    if not validation_status.strip():
        raise ValueError("validation_status must be a non-empty string")
    if not summary.strip():
        raise ValueError("summary must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(ExperimentResultRow, result_id) is not None:
            raise DuplicateResultError(f"result_id {result_id!r} already exists")
        session.add(
            ExperimentResultRow(
                result_id=result_id,
                experiment_id=experiment_id,
                outcome=outcome,
                confidence=confidence,
                validation_status=validation_status,
                summary=summary,
                evidence_references=[
                    {
                        "kind": reference.kind,
                        "reference_id": reference.reference_id,
                        "description": reference.description,
                    }
                    for reference in evidence_references
                ],
                created_at=created_at,
            )
        )


def get_result_row(result_id: str) -> ExperimentResultRow | None:
    with session_scope() as session:
        return session.get(ExperimentResultRow, result_id)


def assemble_result(result_id: str) -> ExperimentResult:
    from aurum_core.research_registry.evidence import EvidenceReference

    row = get_result_row(result_id)
    if row is None:
        raise LookupError(f"no result {result_id!r}")
    return ExperimentResult(
        result_id=row.result_id,
        experiment_id=row.experiment_id,
        outcome=row.outcome,
        confidence=Decimal(row.confidence),
        validation_status=row.validation_status,
        summary=row.summary,
        evidence_references=tuple(
            EvidenceReference(
                kind=raw["kind"],
                reference_id=raw["reference_id"],
                description=raw.get("description"),
            )
            for raw in row.evidence_references
        ),
        created_at=row.created_at,
    )


def list_results_by_experiment(experiment_id: str) -> tuple[ExperimentResult, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(ExperimentResultRow)
                .where(ExperimentResultRow.experiment_id == experiment_id)
                .order_by(ExperimentResultRow.created_at)
            )
            .scalars()
            .all()
        )
        result_ids = tuple(row.result_id for row in rows)
    return tuple(assemble_result(result_id) for result_id in result_ids)


__all__ = [
    "DuplicateExperimentError",
    "DuplicateResultError",
    "ExperimentResult",
    "ResearchExperiment",
    "assemble_experiment",
    "assemble_result",
    "get_experiment_row",
    "get_result_row",
    "insert_experiment",
    "insert_result",
    "list_approved",
    "list_archived",
    "list_by_hypothesis",
    "list_by_module",
    "list_by_relationship",
    "list_by_status",
    "list_experiments",
    "list_recently_completed",
    "list_rejected",
    "list_results_by_experiment",
]
