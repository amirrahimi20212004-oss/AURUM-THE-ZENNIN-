"""The assembled `CorrelationAnalysis`/`CorrelationResult`/
`CorrelationHistory` read models (`docs/58` §4/§7). `CorrelationAnalysis`
mirrors every prior primary aggregate's "immutable row + fields resolved
fresh from the event log" assembly, including the sticky `superseded`
derivation (ADR-0042 Context). `CorrelationResult`/`CorrelationHistory`
are both plain immutable rows -- neither has a lifecycle diagram this
milestone.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import or_, select

from aurum_core.analytics.correlation.events import list_events_for_correlation_analysis
from aurum_core.analytics.correlation.lifecycle import CorrelationAnalysisStatus
from aurum_core.analytics.correlation.models import (
    CorrelationAnalysisRow,
    CorrelationHistoryRow,
    CorrelationResultRow,
)
from aurum_core.analytics.db import session_scope
from aurum_core.common.time import require_utc


class DuplicateCorrelationAnalysisError(ValueError):
    """Raised when `insert_correlation_analysis` is asked to create a
    `correlation_analysis_id` that already exists -- a fact, never
    silently overwritten (docs/02 P-06)."""


class DuplicateCorrelationResultError(ValueError):
    """Raised when `insert_correlation_result` is asked to create a
    `correlation_result_id` that already exists."""


class DuplicateCorrelationHistoryError(ValueError):
    """Raised when `insert_correlation_history` is asked to create a
    `history_id` that already exists."""


_STATUS_BY_INDEX: dict[int, CorrelationAnalysisStatus] = {
    0: "pending",
    1: "running",
    2: "completed",
    3: "superseded",
    4: "archived",
}


@dataclass(frozen=True, slots=True, kw_only=True)
class CorrelationAnalysis:
    correlation_analysis_id: str
    analysis_id: str
    correlation_method: str
    dataset_reference_a: str
    dataset_reference_b: str
    status: CorrelationAnalysisStatus
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class CorrelationResult:
    correlation_result_id: str
    correlation_analysis_id: str
    correlation_method: str
    correlation_coefficient: Decimal
    p_value: Decimal
    sample_size: int
    confidence_interval_lower: Decimal
    confidence_interval_upper: Decimal
    confidence_level: Decimal
    analysis_version: str
    execution_reference: str
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class CorrelationHistory:
    history_id: str
    correlation_analysis_id: str
    previous_result_id: str
    new_result_id: str
    previous_coefficient: Decimal
    new_coefficient: Decimal
    superseded_at: datetime


def insert_correlation_analysis(
    *,
    correlation_analysis_id: str,
    analysis_id: str,
    correlation_method: str,
    dataset_reference_a: str,
    dataset_reference_b: str,
    created_at: datetime,
) -> None:
    if not correlation_analysis_id.strip():
        raise ValueError("correlation_analysis_id must be a non-empty string")
    if not dataset_reference_a.strip():
        raise ValueError("dataset_reference_a must be a non-empty string")
    if not dataset_reference_b.strip():
        raise ValueError("dataset_reference_b must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(CorrelationAnalysisRow, correlation_analysis_id) is not None:
            raise DuplicateCorrelationAnalysisError(
                f"correlation_analysis_id {correlation_analysis_id!r} already exists"
            )
        session.add(
            CorrelationAnalysisRow(
                correlation_analysis_id=correlation_analysis_id,
                analysis_id=analysis_id,
                correlation_method=correlation_method,
                dataset_reference_a=dataset_reference_a,
                dataset_reference_b=dataset_reference_b,
                created_at=created_at,
            )
        )


def get_correlation_analysis_row(
    correlation_analysis_id: str,
) -> CorrelationAnalysisRow | None:
    with session_scope() as session:
        return session.get(CorrelationAnalysisRow, correlation_analysis_id)


def assemble_correlation_analysis(correlation_analysis_id: str) -> CorrelationAnalysis:
    row = get_correlation_analysis_row(correlation_analysis_id)
    if row is None:
        raise LookupError(f"no correlation analysis {correlation_analysis_id!r}")
    events = list_events_for_correlation_analysis(correlation_analysis_id)

    # `CorrelationAnalysis` is the first lifecycle in this arc with no
    # branch at all -- every status has exactly one, strictly-ordered
    # successor. This lets status be derived as the *highest* status
    # index any recorded event reaches, rather than a branching if/elif
    # chain: a re-run legitimately fires `CORRELATION_RUN_STARTED`/
    # `CORRELATION_RUN_COMPLETED` again on an already-`completed` or
    # `superseded` analysis, and a naive overwrite would wrongly regress
    # the derived status backward (ADR-0042 Decision).
    status_index = 0
    for event in events:
        if event.kind == "CORRELATION_RUN_STARTED":
            status_index = max(status_index, 1)
        elif event.kind == "CORRELATION_RUN_COMPLETED":
            status_index = max(status_index, 2)
        elif event.kind == "CORRELATION_SUPERSEDED":
            status_index = max(status_index, 3)
        elif event.kind == "CORRELATION_ANALYSIS_ARCHIVED":
            status_index = max(status_index, 4)
    status: CorrelationAnalysisStatus = _STATUS_BY_INDEX[status_index]

    return CorrelationAnalysis(
        correlation_analysis_id=row.correlation_analysis_id,
        analysis_id=row.analysis_id,
        correlation_method=row.correlation_method,
        dataset_reference_a=row.dataset_reference_a,
        dataset_reference_b=row.dataset_reference_b,
        status=status,
        created_at=row.created_at,
    )


def list_correlation_analyses_by_method(
    correlation_method: str,
) -> tuple[CorrelationAnalysis, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(CorrelationAnalysisRow)
                .where(CorrelationAnalysisRow.correlation_method == correlation_method)
                .order_by(CorrelationAnalysisRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.correlation_analysis_id for row in rows)
    return tuple(assemble_correlation_analysis(cid) for cid in ids)


def list_correlation_analyses_by_dataset(
    dataset_reference: str,
) -> tuple[CorrelationAnalysis, ...]:
    """`docs/58` §8: matches either `dataset_reference_a` or
    `dataset_reference_b`."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(CorrelationAnalysisRow)
                .where(
                    or_(
                        CorrelationAnalysisRow.dataset_reference_a == dataset_reference,
                        CorrelationAnalysisRow.dataset_reference_b == dataset_reference,
                    )
                )
                .order_by(CorrelationAnalysisRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.correlation_analysis_id for row in rows)
    return tuple(assemble_correlation_analysis(cid) for cid in ids)


def insert_correlation_result(
    *,
    correlation_result_id: str,
    correlation_analysis_id: str,
    correlation_method: str,
    correlation_coefficient: Decimal,
    p_value: Decimal,
    sample_size: int,
    confidence_interval_lower: Decimal,
    confidence_interval_upper: Decimal,
    confidence_level: Decimal,
    analysis_version: str,
    execution_reference: str,
    created_at: datetime,
) -> None:
    if not correlation_result_id.strip():
        raise ValueError("correlation_result_id must be a non-empty string")
    if sample_size < 2:
        raise ValueError(f"sample_size must be at least 2, got {sample_size}")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(CorrelationResultRow, correlation_result_id) is not None:
            raise DuplicateCorrelationResultError(
                f"correlation_result_id {correlation_result_id!r} already exists"
            )
        session.add(
            CorrelationResultRow(
                correlation_result_id=correlation_result_id,
                correlation_analysis_id=correlation_analysis_id,
                correlation_method=correlation_method,
                correlation_coefficient=correlation_coefficient,
                p_value=p_value,
                sample_size=sample_size,
                confidence_interval_lower=confidence_interval_lower,
                confidence_interval_upper=confidence_interval_upper,
                confidence_level=confidence_level,
                analysis_version=analysis_version,
                execution_reference=execution_reference,
                created_at=created_at,
            )
        )


def get_correlation_result_row(
    correlation_result_id: str,
) -> CorrelationResultRow | None:
    with session_scope() as session:
        return session.get(CorrelationResultRow, correlation_result_id)


def assemble_correlation_result(correlation_result_id: str) -> CorrelationResult:
    row = get_correlation_result_row(correlation_result_id)
    if row is None:
        raise LookupError(f"no correlation result {correlation_result_id!r}")
    return CorrelationResult(
        correlation_result_id=row.correlation_result_id,
        correlation_analysis_id=row.correlation_analysis_id,
        correlation_method=row.correlation_method,
        correlation_coefficient=row.correlation_coefficient,
        p_value=row.p_value,
        sample_size=row.sample_size,
        confidence_interval_lower=row.confidence_interval_lower,
        confidence_interval_upper=row.confidence_interval_upper,
        confidence_level=row.confidence_level,
        analysis_version=row.analysis_version,
        execution_reference=row.execution_reference,
        created_at=row.created_at,
    )


def list_historical_correlation_results(
    correlation_analysis_id: str,
) -> tuple[CorrelationResult, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(CorrelationResultRow)
                .where(
                    CorrelationResultRow.correlation_analysis_id
                    == correlation_analysis_id
                )
                .order_by(CorrelationResultRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.correlation_result_id for row in rows)
    return tuple(assemble_correlation_result(rid) for rid in ids)


def get_latest_correlation_result(
    correlation_analysis_id: str,
) -> CorrelationResult | None:
    results = list_historical_correlation_results(correlation_analysis_id)
    if not results:
        return None
    return results[-1]


def list_strongest_correlations(limit: int) -> tuple[CorrelationResult, ...]:
    """`docs/58` §8: highest |coefficient| first, explicitly capped at a
    caller-supplied `limit` -- no autonomous "top N" default (mirrors
    `analytics.list_latest_executions`'s identical precedent)."""
    if limit < 1:
        raise ValueError(f"limit must be a positive integer, got {limit}")
    with session_scope() as session:
        rows = session.execute(select(CorrelationResultRow)).scalars().all()
        ids = tuple(row.correlation_result_id for row in rows)
    results = tuple(assemble_correlation_result(rid) for rid in ids)
    ordered = sorted(
        results, key=lambda r: abs(r.correlation_coefficient), reverse=True
    )
    return tuple(ordered[:limit])


def list_weakest_correlations(limit: int) -> tuple[CorrelationResult, ...]:
    """`docs/58` §8: lowest |coefficient| first, explicitly capped at a
    caller-supplied `limit`."""
    if limit < 1:
        raise ValueError(f"limit must be a positive integer, got {limit}")
    with session_scope() as session:
        rows = session.execute(select(CorrelationResultRow)).scalars().all()
        ids = tuple(row.correlation_result_id for row in rows)
    results = tuple(assemble_correlation_result(rid) for rid in ids)
    ordered = sorted(results, key=lambda r: abs(r.correlation_coefficient))
    return tuple(ordered[:limit])


def insert_correlation_history(
    *,
    history_id: str,
    correlation_analysis_id: str,
    previous_result_id: str,
    new_result_id: str,
    previous_coefficient: Decimal,
    new_coefficient: Decimal,
    superseded_at: datetime,
) -> None:
    if not history_id.strip():
        raise ValueError("history_id must be a non-empty string")
    require_utc(superseded_at, field_name="superseded_at")
    with session_scope() as session:
        if session.get(CorrelationHistoryRow, history_id) is not None:
            raise DuplicateCorrelationHistoryError(
                f"history_id {history_id!r} already exists"
            )
        session.add(
            CorrelationHistoryRow(
                history_id=history_id,
                correlation_analysis_id=correlation_analysis_id,
                previous_result_id=previous_result_id,
                new_result_id=new_result_id,
                previous_coefficient=previous_coefficient,
                new_coefficient=new_coefficient,
                superseded_at=superseded_at,
            )
        )


def get_correlation_history_row(history_id: str) -> CorrelationHistoryRow | None:
    with session_scope() as session:
        return session.get(CorrelationHistoryRow, history_id)


def assemble_correlation_history(history_id: str) -> CorrelationHistory:
    row = get_correlation_history_row(history_id)
    if row is None:
        raise LookupError(f"no correlation history {history_id!r}")
    return CorrelationHistory(
        history_id=row.history_id,
        correlation_analysis_id=row.correlation_analysis_id,
        previous_result_id=row.previous_result_id,
        new_result_id=row.new_result_id,
        previous_coefficient=row.previous_coefficient,
        new_coefficient=row.new_coefficient,
        superseded_at=row.superseded_at,
    )


def list_correlation_history(
    correlation_analysis_id: str,
) -> tuple[CorrelationHistory, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(CorrelationHistoryRow)
                .where(
                    CorrelationHistoryRow.correlation_analysis_id
                    == correlation_analysis_id
                )
                .order_by(CorrelationHistoryRow.superseded_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.history_id for row in rows)
    return tuple(assemble_correlation_history(hid) for hid in ids)


__all__ = [
    "CorrelationAnalysis",
    "CorrelationHistory",
    "CorrelationResult",
    "DuplicateCorrelationAnalysisError",
    "DuplicateCorrelationHistoryError",
    "DuplicateCorrelationResultError",
    "assemble_correlation_analysis",
    "assemble_correlation_history",
    "assemble_correlation_result",
    "get_correlation_analysis_row",
    "get_correlation_history_row",
    "get_correlation_result_row",
    "get_latest_correlation_result",
    "insert_correlation_analysis",
    "insert_correlation_history",
    "insert_correlation_result",
    "list_correlation_analyses_by_dataset",
    "list_correlation_analyses_by_method",
    "list_correlation_history",
    "list_historical_correlation_results",
    "list_strongest_correlations",
    "list_weakest_correlations",
]
