"""The assembled `Analysis`/`AnalysisExecution`/`AnalysisResult` read
models (`docs/57` §4/§7). `Analysis` mirrors every prior primary
aggregate's "immutable row + fields resolved fresh from the event log"
assembly -- needing no cross-entity dual-role derivation, unlike
`portfolio_intelligence`/`decision_engine` (ADR-0041 Context).
`AnalysisExecution` extends `research_orchestrator.WorkflowStep`/
`portfolio_intelligence`/`decision_engine`'s "secondary entity derives
status from the parent's shared event log" pattern, additionally
reading the parent's own `ARCHIVED` event as an unconditional sweep,
regardless of the execution's own prior status (ADR-0041 Context/
Consequences item 3). `AnalysisResult` has a fixed, single-value status
(`"recorded"`, never transitioning this milestone -- mirrors
`decision_engine.DecisionEvidence`'s precedent).
"""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select

from aurum_core.analytics.db import session_scope
from aurum_core.analytics.events import list_events_for_analysis
from aurum_core.analytics.lifecycle import AnalysisStatus, ExecutionStatus, ResultStatus
from aurum_core.analytics.models import (
    AnalysisExecutionRow,
    AnalysisResultRow,
    AnalysisRow,
)
from aurum_core.common.time import require_utc


class DuplicateAnalysisError(ValueError):
    """Raised when `insert_analysis` is asked to create an
    `analysis_id` that already exists -- an analysis is a fact, never
    silently overwritten (docs/02 P-06)."""


class DuplicateExecutionError(ValueError):
    """Raised when `insert_execution` is asked to create an
    `execution_id` that already exists."""


class DuplicateResultError(ValueError):
    """Raised when `insert_result` is asked to create a `result_id`
    that already exists."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Analysis:
    analysis_id: str
    analysis_name: str
    analysis_type: str
    version: str
    status: AnalysisStatus
    notes: str | None
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class AnalysisExecution:
    execution_id: str
    analysis_id: str
    execution_identifier: str
    dataset_reference: str
    status: ExecutionStatus
    started_at: datetime
    completed_at: datetime | None


@dataclass(frozen=True, slots=True, kw_only=True)
class AnalysisResult:
    result_id: str
    execution_id: str
    result_type: str
    result_reference: str
    status: ResultStatus
    created_at: datetime


def insert_analysis(
    *,
    analysis_id: str,
    analysis_name: str,
    analysis_type: str,
    version: str,
    created_at: datetime,
    notes: str | None = None,
) -> None:
    if not analysis_id.strip():
        raise ValueError("analysis_id must be a non-empty string")
    if not analysis_name.strip():
        raise ValueError("analysis_name must be a non-empty string")
    if not analysis_type.strip():
        raise ValueError("analysis_type must be a non-empty string")
    if not version.strip():
        raise ValueError("version must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(AnalysisRow, analysis_id) is not None:
            raise DuplicateAnalysisError(f"analysis_id {analysis_id!r} already exists")
        session.add(
            AnalysisRow(
                analysis_id=analysis_id,
                analysis_name=analysis_name,
                analysis_type=analysis_type,
                version=version,
                notes=notes,
                created_at=created_at,
            )
        )


def get_analysis_row(analysis_id: str) -> AnalysisRow | None:
    with session_scope() as session:
        return session.get(AnalysisRow, analysis_id)


def assemble_analysis(analysis_id: str) -> Analysis:
    row = get_analysis_row(analysis_id)
    if row is None:
        raise LookupError(f"no analysis {analysis_id!r}")
    events = list_events_for_analysis(analysis_id)

    status: AnalysisStatus = "created"
    for event in events:
        if event.kind == "REGISTERED":
            status = "registered"
        elif event.kind == "ACTIVATED":
            status = "active"
        elif event.kind == "DEPRECATED":
            status = "deprecated"
        elif event.kind == "ARCHIVED":
            status = "archived"

    return Analysis(
        analysis_id=row.analysis_id,
        analysis_name=row.analysis_name,
        analysis_type=row.analysis_type,
        version=row.version,
        status=status,
        notes=row.notes,
        created_at=row.created_at,
    )


def list_analyses(
    *,
    status: AnalysisStatus | None = None,
    analysis_type: str | None = None,
) -> tuple[Analysis, ...]:
    """Generic filter query the named monitoring queries (`docs/57` §7)
    are built from. `status` is filtered in Python after assembly,
    since it is derived from the event log, never a queryable column
    directly."""
    with session_scope() as session:
        query = select(AnalysisRow)
        if analysis_type is not None:
            query = query.where(AnalysisRow.analysis_type == analysis_type)
        query = query.order_by(AnalysisRow.created_at)
        rows = session.execute(query).scalars().all()
        analysis_ids = tuple(row.analysis_id for row in rows)

    analyses = tuple(assemble_analysis(analysis_id) for analysis_id in analysis_ids)
    if status is not None:
        analyses = tuple(a for a in analyses if a.status == status)
    return analyses


def list_active_analyses() -> tuple[Analysis, ...]:
    return list_analyses(status="active")


def list_deprecated_analyses() -> tuple[Analysis, ...]:
    return list_analyses(status="deprecated")


def list_archived_analyses() -> tuple[Analysis, ...]:
    return list_analyses(status="archived")


def insert_execution(
    *,
    execution_id: str,
    analysis_id: str,
    execution_identifier: str,
    dataset_reference: str,
    started_at: datetime,
) -> None:
    if not execution_id.strip():
        raise ValueError("execution_id must be a non-empty string")
    if not execution_identifier.strip():
        raise ValueError("execution_identifier must be a non-empty string")
    if not dataset_reference.strip():
        raise ValueError("dataset_reference must be a non-empty string")
    require_utc(started_at, field_name="started_at")
    with session_scope() as session:
        if session.get(AnalysisExecutionRow, execution_id) is not None:
            raise DuplicateExecutionError(
                f"execution_id {execution_id!r} already exists"
            )
        session.add(
            AnalysisExecutionRow(
                execution_id=execution_id,
                analysis_id=analysis_id,
                execution_identifier=execution_identifier,
                dataset_reference=dataset_reference,
                started_at=started_at,
            )
        )


def get_execution_row(execution_id: str) -> AnalysisExecutionRow | None:
    with session_scope() as session:
        return session.get(AnalysisExecutionRow, execution_id)


def assemble_execution(execution_id: str) -> AnalysisExecution:
    row = get_execution_row(execution_id)
    if row is None:
        raise LookupError(f"no execution {execution_id!r}")
    events = list_events_for_analysis(row.analysis_id)

    status: ExecutionStatus = "created"
    completed_at: datetime | None = None
    for event in events:
        if (
            event.kind == "EXECUTION_STARTED"
            and event.payload.get("execution_id") == execution_id
        ):
            status = "running"
        if (
            event.kind == "EXECUTION_COMPLETED"
            and event.payload.get("execution_id") == execution_id
        ):
            status = "completed"
            completed_at = event.recorded_at
        if (
            event.kind == "EXECUTION_FAILED"
            and event.payload.get("execution_id") == execution_id
        ):
            status = "failed"
            completed_at = event.recorded_at
        if event.kind == "ARCHIVED":
            status = "archived"

    return AnalysisExecution(
        execution_id=row.execution_id,
        analysis_id=row.analysis_id,
        execution_identifier=row.execution_identifier,
        dataset_reference=row.dataset_reference,
        status=status,
        started_at=row.started_at,
        completed_at=completed_at,
    )


def list_executions_by_analysis(analysis_id: str) -> tuple[AnalysisExecution, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(AnalysisExecutionRow)
                .where(AnalysisExecutionRow.analysis_id == analysis_id)
                .order_by(AnalysisExecutionRow.started_at)
            )
            .scalars()
            .all()
        )
        execution_ids = tuple(row.execution_id for row in rows)
    return tuple(assemble_execution(execution_id) for execution_id in execution_ids)


def list_executions_by_status(status: ExecutionStatus) -> tuple[AnalysisExecution, ...]:
    with session_scope() as session:
        rows = session.execute(select(AnalysisExecutionRow)).scalars().all()
        execution_ids = tuple(row.execution_id for row in rows)
    executions = tuple(
        assemble_execution(execution_id) for execution_id in execution_ids
    )
    return tuple(e for e in executions if e.status == status)


def list_failed_executions() -> tuple[AnalysisExecution, ...]:
    return list_executions_by_status("failed")


def list_latest_executions(limit: int) -> tuple[AnalysisExecution, ...]:
    """`docs/57` §7: the most recently started executions, explicitly
    capped at a caller-supplied `limit` -- no autonomous "recent" time
    window is computed here (mirrors `research_orchestrator
    .list_long_running`'s "explicit input, never autonomous"
    precedent)."""
    if limit < 1:
        raise ValueError(f"limit must be a positive integer, got {limit}")
    with session_scope() as session:
        rows = (
            session.execute(
                select(AnalysisExecutionRow)
                .order_by(AnalysisExecutionRow.started_at.desc())
                .limit(limit)
            )
            .scalars()
            .all()
        )
        execution_ids = tuple(row.execution_id for row in rows)
    return tuple(assemble_execution(execution_id) for execution_id in execution_ids)


def insert_result(
    *,
    result_id: str,
    execution_id: str,
    result_type: str,
    result_reference: str,
    created_at: datetime,
) -> None:
    if not result_id.strip():
        raise ValueError("result_id must be a non-empty string")
    if not result_type.strip():
        raise ValueError("result_type must be a non-empty string")
    if not result_reference.strip():
        raise ValueError("result_reference must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(AnalysisResultRow, result_id) is not None:
            raise DuplicateResultError(f"result_id {result_id!r} already exists")
        session.add(
            AnalysisResultRow(
                result_id=result_id,
                execution_id=execution_id,
                result_type=result_type,
                result_reference=result_reference,
                created_at=created_at,
            )
        )


def get_result_row(result_id: str) -> AnalysisResultRow | None:
    with session_scope() as session:
        return session.get(AnalysisResultRow, result_id)


def assemble_result(result_id: str) -> AnalysisResult:
    row = get_result_row(result_id)
    if row is None:
        raise LookupError(f"no result {result_id!r}")
    return AnalysisResult(
        result_id=row.result_id,
        execution_id=row.execution_id,
        result_type=row.result_type,
        result_reference=row.result_reference,
        status="recorded",
        created_at=row.created_at,
    )


def list_results_by_execution(execution_id: str) -> tuple[AnalysisResult, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(AnalysisResultRow)
                .where(AnalysisResultRow.execution_id == execution_id)
                .order_by(AnalysisResultRow.created_at)
            )
            .scalars()
            .all()
        )
        result_ids = tuple(row.result_id for row in rows)
    return tuple(assemble_result(result_id) for result_id in result_ids)


def list_results_by_analysis(analysis_id: str) -> tuple[AnalysisResult, ...]:
    executions = list_executions_by_analysis(analysis_id)
    execution_ids = tuple(e.execution_id for e in executions)
    if not execution_ids:
        return ()
    with session_scope() as session:
        rows = (
            session.execute(
                select(AnalysisResultRow)
                .where(AnalysisResultRow.execution_id.in_(execution_ids))
                .order_by(AnalysisResultRow.created_at)
            )
            .scalars()
            .all()
        )
        result_ids = tuple(row.result_id for row in rows)
    return tuple(assemble_result(result_id) for result_id in result_ids)


__all__ = [
    "Analysis",
    "AnalysisExecution",
    "AnalysisResult",
    "DuplicateAnalysisError",
    "DuplicateExecutionError",
    "DuplicateResultError",
    "assemble_analysis",
    "assemble_execution",
    "assemble_result",
    "get_analysis_row",
    "get_execution_row",
    "get_result_row",
    "insert_analysis",
    "insert_execution",
    "insert_result",
    "list_active_analyses",
    "list_analyses",
    "list_archived_analyses",
    "list_deprecated_analyses",
    "list_executions_by_analysis",
    "list_executions_by_status",
    "list_failed_executions",
    "list_latest_executions",
    "list_results_by_analysis",
    "list_results_by_execution",
]
