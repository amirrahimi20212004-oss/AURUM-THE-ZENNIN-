"""The assembled `Strategy`/`StrategyRevision`/`StrategyEvaluation` read
models (`docs/52` §4.3/§4.4/§4.5) -- mirrors `research_registry.
repository`'s "immutable row + fields resolved fresh from the event
log" assembly for `Strategy`. `StrategyRevision`/`StrategyEvaluation`
are plain, immutable row reads -- no event log to walk (ADR-0036
Context).
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import select

from aurum_core.common.time import require_utc
from aurum_core.strategy_evolution.db import session_scope
from aurum_core.strategy_evolution.events import list_events_for_strategy
from aurum_core.strategy_evolution.lifecycle import StrategyStatus
from aurum_core.strategy_evolution.models import (
    StrategyEvaluationRow,
    StrategyRevisionRow,
    StrategyRow,
)

if TYPE_CHECKING:
    # Avoids a real circular import: `evidence.py` imports this module for
    # `Strategy`/`assemble_strategy`; this module only needs
    # `EvidenceReference` for static typing, never at runtime.
    from aurum_core.strategy_evolution.evidence import EvidenceReference

_STATUS_BY_KIND: dict[str, StrategyStatus] = {
    "CREATED": "candidate",
    "SUBMITTED": "under_review",
    "VALIDATED": "validated",
    "PROMOTED": "promoted",
    "REJECTED": "rejected",
    "ARCHIVED": "archived",
}
"""`REVISED` is deliberately absent -- its effect on status is
conditional (candidate -> draft on the first occurrence only) and is
handled specially in `assemble_strategy` below, not via this static
table (ADR-0036 Context). `EVALUATION_RECORDED`/`EVIDENCE_ATTACHED`
never change status."""


class DuplicateStrategyError(ValueError):
    """Raised when `insert_strategy` is asked to create a `strategy_id`
    that already exists -- a strategy is a fact, never silently
    overwritten (docs/02 P-06)."""


class DuplicateRevisionError(ValueError):
    """Raised when `insert_revision` is asked to create a
    `revision_id` that already exists."""


class DuplicateEvaluationError(ValueError):
    """Raised when `insert_evaluation` is asked to create an
    `evaluation_id` that already exists."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Strategy:
    strategy_id: str
    name: str
    version: str
    parent_strategy_id: str | None
    source_hypothesis: str | None
    source_relationship: str | None
    experiment_id: str | None
    status: StrategyStatus
    notes: str | None
    evidence_references: "tuple[EvidenceReference, ...]"
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class StrategyRevision:
    revision_id: str
    strategy_id: str
    revision_number: int
    reason: str
    parameter_reference: str | None
    dataset_reference: str | None
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class StrategyEvaluation:
    evaluation_id: str
    strategy_id: str
    validation_reference: str | None
    monte_carlo_reference: str | None
    behavioural_reference: str | None
    result: str
    confidence: Decimal
    summary: str
    created_at: datetime


def insert_strategy(
    *,
    strategy_id: str,
    name: str,
    version: str,
    created_at: datetime,
    parent_strategy_id: str | None = None,
    source_hypothesis: str | None = None,
    source_relationship: str | None = None,
    experiment_id: str | None = None,
    notes: str | None = None,
) -> None:
    if not strategy_id.strip():
        raise ValueError("strategy_id must be a non-empty string")
    if not name.strip():
        raise ValueError("name must be a non-empty string")
    if not version.strip():
        raise ValueError("version must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(StrategyRow, strategy_id) is not None:
            raise DuplicateStrategyError(f"strategy_id {strategy_id!r} already exists")
        session.add(
            StrategyRow(
                strategy_id=strategy_id,
                name=name,
                version=version,
                parent_strategy_id=parent_strategy_id,
                source_hypothesis=source_hypothesis,
                source_relationship=source_relationship,
                experiment_id=experiment_id,
                notes=notes,
                created_at=created_at,
            )
        )


def get_strategy_row(strategy_id: str) -> StrategyRow | None:
    with session_scope() as session:
        return session.get(StrategyRow, strategy_id)


def assemble_strategy(strategy_id: str) -> Strategy:
    from aurum_core.strategy_evolution.evidence import EvidenceReference

    row = get_strategy_row(strategy_id)
    if row is None:
        raise LookupError(f"no strategy {strategy_id!r}")
    events = list_events_for_strategy(strategy_id)

    status: StrategyStatus = "candidate"
    evidence_references: list[EvidenceReference] = []

    for event in events:
        if event.kind == "REVISED":
            if status == "candidate":
                status = "draft"
        elif event.kind in _STATUS_BY_KIND:
            status = _STATUS_BY_KIND[event.kind]
        if event.kind == "EVIDENCE_ATTACHED":
            for raw in event.payload["references"]:
                evidence_references.append(
                    EvidenceReference(
                        kind=raw["kind"],
                        reference_id=raw["reference_id"],
                        description=raw.get("description"),
                    )
                )

    return Strategy(
        strategy_id=row.strategy_id,
        name=row.name,
        version=row.version,
        parent_strategy_id=row.parent_strategy_id,
        source_hypothesis=row.source_hypothesis,
        source_relationship=row.source_relationship,
        experiment_id=row.experiment_id,
        status=status,
        notes=row.notes,
        evidence_references=tuple(evidence_references),
        created_at=row.created_at,
    )


def list_strategies(
    *,
    status: StrategyStatus | None = None,
    source_hypothesis: str | None = None,
    source_relationship: str | None = None,
    experiment_id: str | None = None,
) -> tuple[Strategy, ...]:
    """Generic filter query the named monitoring queries (`docs/52` §7)
    are built from. `status` is filtered in Python after assembly,
    since it is derived from the event log, never a queryable column
    directly."""
    with session_scope() as session:
        query = select(StrategyRow)
        if source_hypothesis is not None:
            query = query.where(StrategyRow.source_hypothesis == source_hypothesis)
        if source_relationship is not None:
            query = query.where(StrategyRow.source_relationship == source_relationship)
        if experiment_id is not None:
            query = query.where(StrategyRow.experiment_id == experiment_id)
        query = query.order_by(StrategyRow.created_at)
        rows = session.execute(query).scalars().all()
        strategy_ids = tuple(row.strategy_id for row in rows)

    strategies = tuple(assemble_strategy(strategy_id) for strategy_id in strategy_ids)
    if status is not None:
        strategies = tuple(s for s in strategies if s.status == status)
    return strategies


def list_by_status(status: StrategyStatus) -> tuple[Strategy, ...]:
    return list_strategies(status=status)


def list_by_hypothesis(source_hypothesis: str) -> tuple[Strategy, ...]:
    return list_strategies(source_hypothesis=source_hypothesis)


def list_by_relationship(source_relationship: str) -> tuple[Strategy, ...]:
    return list_strategies(source_relationship=source_relationship)


def list_by_experiment(experiment_id: str) -> tuple[Strategy, ...]:
    return list_strategies(experiment_id=experiment_id)


def list_promoted() -> tuple[Strategy, ...]:
    return list_by_status("promoted")


def list_rejected() -> tuple[Strategy, ...]:
    return list_by_status("rejected")


def list_archived() -> tuple[Strategy, ...]:
    return list_by_status("archived")


def list_awaiting_review() -> tuple[Strategy, ...]:
    return list_by_status("under_review")


def insert_revision(
    *,
    revision_id: str,
    strategy_id: str,
    revision_number: int,
    reason: str,
    created_at: datetime,
    parameter_reference: str | None = None,
    dataset_reference: str | None = None,
) -> None:
    if not revision_id.strip():
        raise ValueError("revision_id must be a non-empty string")
    if not reason.strip():
        raise ValueError("reason must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(StrategyRevisionRow, revision_id) is not None:
            raise DuplicateRevisionError(f"revision_id {revision_id!r} already exists")
        session.add(
            StrategyRevisionRow(
                revision_id=revision_id,
                strategy_id=strategy_id,
                revision_number=revision_number,
                reason=reason,
                parameter_reference=parameter_reference,
                dataset_reference=dataset_reference,
                created_at=created_at,
            )
        )


def get_revision_row(revision_id: str) -> StrategyRevisionRow | None:
    with session_scope() as session:
        return session.get(StrategyRevisionRow, revision_id)


def assemble_revision(revision_id: str) -> StrategyRevision:
    row = get_revision_row(revision_id)
    if row is None:
        raise LookupError(f"no revision {revision_id!r}")
    return StrategyRevision(
        revision_id=row.revision_id,
        strategy_id=row.strategy_id,
        revision_number=row.revision_number,
        reason=row.reason,
        parameter_reference=row.parameter_reference,
        dataset_reference=row.dataset_reference,
        created_at=row.created_at,
    )


def list_revisions_by_strategy(strategy_id: str) -> tuple[StrategyRevision, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(StrategyRevisionRow)
                .where(StrategyRevisionRow.strategy_id == strategy_id)
                .order_by(StrategyRevisionRow.revision_number)
            )
            .scalars()
            .all()
        )
        revision_ids = tuple(row.revision_id for row in rows)
    return tuple(assemble_revision(revision_id) for revision_id in revision_ids)


def list_latest_revisions() -> tuple[StrategyRevision, ...]:
    """The most recent revision for every strategy that has at least
    one -- a purely structural "max per group" query, no statistical
    judgment involved (ADR-0036 Context)."""
    with session_scope() as session:
        rows = session.execute(select(StrategyRevisionRow)).scalars().all()
    latest_by_strategy: dict[str, StrategyRevisionRow] = {}
    for row in rows:
        current = latest_by_strategy.get(row.strategy_id)
        if current is None or row.revision_number > current.revision_number:
            latest_by_strategy[row.strategy_id] = row
    return tuple(
        assemble_revision(row.revision_id) for row in latest_by_strategy.values()
    )


def insert_evaluation(
    *,
    evaluation_id: str,
    strategy_id: str,
    result: str,
    confidence: Decimal,
    summary: str,
    created_at: datetime,
    validation_reference: str | None = None,
    monte_carlo_reference: str | None = None,
    behavioural_reference: str | None = None,
) -> None:
    if not evaluation_id.strip():
        raise ValueError("evaluation_id must be a non-empty string")
    if not result.strip():
        raise ValueError("result must be a non-empty string")
    if not summary.strip():
        raise ValueError("summary must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(StrategyEvaluationRow, evaluation_id) is not None:
            raise DuplicateEvaluationError(
                f"evaluation_id {evaluation_id!r} already exists"
            )
        session.add(
            StrategyEvaluationRow(
                evaluation_id=evaluation_id,
                strategy_id=strategy_id,
                validation_reference=validation_reference,
                monte_carlo_reference=monte_carlo_reference,
                behavioural_reference=behavioural_reference,
                result=result,
                confidence=confidence,
                summary=summary,
                created_at=created_at,
            )
        )


def get_evaluation_row(evaluation_id: str) -> StrategyEvaluationRow | None:
    with session_scope() as session:
        return session.get(StrategyEvaluationRow, evaluation_id)


def assemble_evaluation(evaluation_id: str) -> StrategyEvaluation:
    row = get_evaluation_row(evaluation_id)
    if row is None:
        raise LookupError(f"no evaluation {evaluation_id!r}")
    return StrategyEvaluation(
        evaluation_id=row.evaluation_id,
        strategy_id=row.strategy_id,
        validation_reference=row.validation_reference,
        monte_carlo_reference=row.monte_carlo_reference,
        behavioural_reference=row.behavioural_reference,
        result=row.result,
        confidence=Decimal(row.confidence),
        summary=row.summary,
        created_at=row.created_at,
    )


def list_evaluations_by_strategy(strategy_id: str) -> tuple[StrategyEvaluation, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(StrategyEvaluationRow)
                .where(StrategyEvaluationRow.strategy_id == strategy_id)
                .order_by(StrategyEvaluationRow.created_at)
            )
            .scalars()
            .all()
        )
        evaluation_ids = tuple(row.evaluation_id for row in rows)
    return tuple(assemble_evaluation(evaluation_id) for evaluation_id in evaluation_ids)


__all__ = [
    "DuplicateEvaluationError",
    "DuplicateRevisionError",
    "DuplicateStrategyError",
    "Strategy",
    "StrategyEvaluation",
    "StrategyRevision",
    "assemble_evaluation",
    "assemble_revision",
    "assemble_strategy",
    "get_evaluation_row",
    "get_revision_row",
    "get_strategy_row",
    "insert_evaluation",
    "insert_revision",
    "insert_strategy",
    "list_archived",
    "list_awaiting_review",
    "list_by_experiment",
    "list_by_hypothesis",
    "list_by_relationship",
    "list_by_status",
    "list_evaluations_by_strategy",
    "list_latest_revisions",
    "list_promoted",
    "list_rejected",
    "list_revisions_by_strategy",
    "list_strategies",
]
