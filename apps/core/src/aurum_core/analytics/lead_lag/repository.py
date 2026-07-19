"""The assembled `LeadLagAnalysis`/`LeadLagResult`/`LeadLagHistory` read
models (`docs/60` §4/§7). `LeadLagAnalysis` mirrors `analytics
.correlation`/`analytics.cointegration`'s "immutable row + fields
resolved fresh from the event log" assembly, including the sticky
`superseded` derivation via the same monotonic-status-index technique
(ADR-0044 Context). `LeadLagResult`/`LeadLagHistory` are both plain
immutable rows -- neither has a lifecycle diagram this milestone.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import or_, select

from aurum_core.analytics.db import session_scope
from aurum_core.analytics.lead_lag.events import list_events_for_lead_lag_analysis
from aurum_core.analytics.lead_lag.lifecycle import LeadLagAnalysisStatus
from aurum_core.analytics.lead_lag.models import (
    LeadLagAnalysisRow,
    LeadLagHistoryRow,
    LeadLagResultRow,
)
from aurum_core.common.time import require_utc


class DuplicateLeadLagAnalysisError(ValueError):
    """Raised when `insert_lead_lag_analysis` is asked to create a
    `lead_lag_analysis_id` that already exists -- a fact, never
    silently overwritten (docs/02 P-06)."""


class DuplicateLeadLagResultError(ValueError):
    """Raised when `insert_lead_lag_result` is asked to create a
    `lead_lag_result_id` that already exists."""


class DuplicateLeadLagHistoryError(ValueError):
    """Raised when `insert_lead_lag_history` is asked to create a
    `history_id` that already exists."""


_STATUS_BY_INDEX: dict[int, LeadLagAnalysisStatus] = {
    0: "pending",
    1: "running",
    2: "completed",
    3: "superseded",
    4: "archived",
}


@dataclass(frozen=True, slots=True, kw_only=True)
class LeadLagAnalysis:
    lead_lag_analysis_id: str
    analysis_id: str
    lead_lag_method: str
    dataset_reference_a: str
    dataset_reference_b: str
    status: LeadLagAnalysisStatus
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class LeadLagResult:
    lead_lag_result_id: str
    lead_lag_analysis_id: str
    analysis_method: str
    lead_asset: str
    lag_asset: str
    best_lag: int
    correlation_at_best_lag: Decimal
    p_value: Decimal
    sample_size: int
    confidence_interval_lower: Decimal
    confidence_interval_upper: Decimal
    confidence_level: Decimal
    analysis_version: str
    execution_reference: str
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class LeadLagHistory:
    history_id: str
    lead_lag_analysis_id: str
    previous_result_id: str
    new_result_id: str
    previous_best_lag: int
    new_best_lag: int
    previous_correlation_at_best_lag: Decimal
    new_correlation_at_best_lag: Decimal
    superseded_at: datetime


def insert_lead_lag_analysis(
    *,
    lead_lag_analysis_id: str,
    analysis_id: str,
    lead_lag_method: str,
    dataset_reference_a: str,
    dataset_reference_b: str,
    created_at: datetime,
) -> None:
    if not lead_lag_analysis_id.strip():
        raise ValueError("lead_lag_analysis_id must be a non-empty string")
    if not dataset_reference_a.strip():
        raise ValueError("dataset_reference_a must be a non-empty string")
    if not dataset_reference_b.strip():
        raise ValueError("dataset_reference_b must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(LeadLagAnalysisRow, lead_lag_analysis_id) is not None:
            raise DuplicateLeadLagAnalysisError(
                f"lead_lag_analysis_id {lead_lag_analysis_id!r} already exists"
            )
        session.add(
            LeadLagAnalysisRow(
                lead_lag_analysis_id=lead_lag_analysis_id,
                analysis_id=analysis_id,
                lead_lag_method=lead_lag_method,
                dataset_reference_a=dataset_reference_a,
                dataset_reference_b=dataset_reference_b,
                created_at=created_at,
            )
        )


def get_lead_lag_analysis_row(
    lead_lag_analysis_id: str,
) -> LeadLagAnalysisRow | None:
    with session_scope() as session:
        return session.get(LeadLagAnalysisRow, lead_lag_analysis_id)


def assemble_lead_lag_analysis(lead_lag_analysis_id: str) -> LeadLagAnalysis:
    row = get_lead_lag_analysis_row(lead_lag_analysis_id)
    if row is None:
        raise LookupError(f"no lead-lag analysis {lead_lag_analysis_id!r}")
    events = list_events_for_lead_lag_analysis(lead_lag_analysis_id)

    # Same monotonic-status-index technique `analytics.correlation`/
    # `analytics.cointegration` introduced: this lifecycle has no
    # branch at all, so status is the *highest* status index any
    # recorded event reaches, not a branching if/elif chain -- a
    # re-run legitimately fires `LEAD_LAG_RUN_STARTED`/
    # `LEAD_LAG_RUN_COMPLETED` again on an already-`completed`/
    # `superseded` analysis (ADR-0044 Decision).
    status_index = 0
    for event in events:
        if event.kind == "LEAD_LAG_RUN_STARTED":
            status_index = max(status_index, 1)
        elif event.kind == "LEAD_LAG_RUN_COMPLETED":
            status_index = max(status_index, 2)
        elif event.kind == "LEAD_LAG_SUPERSEDED":
            status_index = max(status_index, 3)
        elif event.kind == "LEAD_LAG_ANALYSIS_ARCHIVED":
            status_index = max(status_index, 4)
    status: LeadLagAnalysisStatus = _STATUS_BY_INDEX[status_index]

    return LeadLagAnalysis(
        lead_lag_analysis_id=row.lead_lag_analysis_id,
        analysis_id=row.analysis_id,
        lead_lag_method=row.lead_lag_method,
        dataset_reference_a=row.dataset_reference_a,
        dataset_reference_b=row.dataset_reference_b,
        status=status,
        created_at=row.created_at,
    )


def list_lead_lag_analyses_by_method(
    lead_lag_method: str,
) -> tuple[LeadLagAnalysis, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(LeadLagAnalysisRow)
                .where(LeadLagAnalysisRow.lead_lag_method == lead_lag_method)
                .order_by(LeadLagAnalysisRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.lead_lag_analysis_id for row in rows)
    return tuple(assemble_lead_lag_analysis(lid) for lid in ids)


def list_lead_lag_analyses_by_dataset(
    dataset_reference: str,
) -> tuple[LeadLagAnalysis, ...]:
    """`docs/60` §8: matches either `dataset_reference_a` or
    `dataset_reference_b`."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(LeadLagAnalysisRow)
                .where(
                    or_(
                        LeadLagAnalysisRow.dataset_reference_a == dataset_reference,
                        LeadLagAnalysisRow.dataset_reference_b == dataset_reference,
                    )
                )
                .order_by(LeadLagAnalysisRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.lead_lag_analysis_id for row in rows)
    return tuple(assemble_lead_lag_analysis(lid) for lid in ids)


def insert_lead_lag_result(
    *,
    lead_lag_result_id: str,
    lead_lag_analysis_id: str,
    analysis_method: str,
    lead_asset: str,
    lag_asset: str,
    best_lag: int,
    correlation_at_best_lag: Decimal,
    p_value: Decimal,
    sample_size: int,
    confidence_interval_lower: Decimal,
    confidence_interval_upper: Decimal,
    confidence_level: Decimal,
    analysis_version: str,
    execution_reference: str,
    created_at: datetime,
) -> None:
    if not lead_lag_result_id.strip():
        raise ValueError("lead_lag_result_id must be a non-empty string")
    if sample_size < 2:
        raise ValueError(f"sample_size must be at least 2, got {sample_size}")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(LeadLagResultRow, lead_lag_result_id) is not None:
            raise DuplicateLeadLagResultError(
                f"lead_lag_result_id {lead_lag_result_id!r} already exists"
            )
        session.add(
            LeadLagResultRow(
                lead_lag_result_id=lead_lag_result_id,
                lead_lag_analysis_id=lead_lag_analysis_id,
                analysis_method=analysis_method,
                lead_asset=lead_asset,
                lag_asset=lag_asset,
                best_lag=best_lag,
                correlation_at_best_lag=correlation_at_best_lag,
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


def get_lead_lag_result_row(lead_lag_result_id: str) -> LeadLagResultRow | None:
    with session_scope() as session:
        return session.get(LeadLagResultRow, lead_lag_result_id)


def assemble_lead_lag_result(lead_lag_result_id: str) -> LeadLagResult:
    row = get_lead_lag_result_row(lead_lag_result_id)
    if row is None:
        raise LookupError(f"no lead-lag result {lead_lag_result_id!r}")
    return LeadLagResult(
        lead_lag_result_id=row.lead_lag_result_id,
        lead_lag_analysis_id=row.lead_lag_analysis_id,
        analysis_method=row.analysis_method,
        lead_asset=row.lead_asset,
        lag_asset=row.lag_asset,
        best_lag=row.best_lag,
        correlation_at_best_lag=row.correlation_at_best_lag,
        p_value=row.p_value,
        sample_size=row.sample_size,
        confidence_interval_lower=row.confidence_interval_lower,
        confidence_interval_upper=row.confidence_interval_upper,
        confidence_level=row.confidence_level,
        analysis_version=row.analysis_version,
        execution_reference=row.execution_reference,
        created_at=row.created_at,
    )


def list_historical_lead_lag_results(
    lead_lag_analysis_id: str,
) -> tuple[LeadLagResult, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(LeadLagResultRow)
                .where(LeadLagResultRow.lead_lag_analysis_id == lead_lag_analysis_id)
                .order_by(LeadLagResultRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.lead_lag_result_id for row in rows)
    return tuple(assemble_lead_lag_result(rid) for rid in ids)


def get_latest_lead_lag_result(
    lead_lag_analysis_id: str,
) -> LeadLagResult | None:
    results = list_historical_lead_lag_results(lead_lag_analysis_id)
    if not results:
        return None
    return results[-1]


def list_strongest_leading_relationships(limit: int) -> tuple[LeadLagResult, ...]:
    """`docs/60` §8: highest `|correlation_at_best_lag|` first, among
    results where `best_lag > 0` (dataset_reference_a leads) --
    explicitly capped at a caller-supplied `limit`, mirrors `analytics
    .correlation.list_strongest_correlations`'s identical precedent."""
    if limit < 1:
        raise ValueError(f"limit must be a positive integer, got {limit}")
    with session_scope() as session:
        rows = (
            session.execute(
                select(LeadLagResultRow).where(LeadLagResultRow.best_lag > 0)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.lead_lag_result_id for row in rows)
    results = tuple(assemble_lead_lag_result(rid) for rid in ids)
    ordered = sorted(
        results, key=lambda r: abs(r.correlation_at_best_lag), reverse=True
    )
    return tuple(ordered[:limit])


def list_strongest_lagging_relationships(limit: int) -> tuple[LeadLagResult, ...]:
    """`docs/60` §8: highest `|correlation_at_best_lag|` first, among
    results where `best_lag < 0` (dataset_reference_a lags -- i.e.
    dataset_reference_b leads)."""
    if limit < 1:
        raise ValueError(f"limit must be a positive integer, got {limit}")
    with session_scope() as session:
        rows = (
            session.execute(
                select(LeadLagResultRow).where(LeadLagResultRow.best_lag < 0)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.lead_lag_result_id for row in rows)
    results = tuple(assemble_lead_lag_result(rid) for rid in ids)
    ordered = sorted(
        results, key=lambda r: abs(r.correlation_at_best_lag), reverse=True
    )
    return tuple(ordered[:limit])


def insert_lead_lag_history(
    *,
    history_id: str,
    lead_lag_analysis_id: str,
    previous_result_id: str,
    new_result_id: str,
    previous_best_lag: int,
    new_best_lag: int,
    previous_correlation_at_best_lag: Decimal,
    new_correlation_at_best_lag: Decimal,
    superseded_at: datetime,
) -> None:
    if not history_id.strip():
        raise ValueError("history_id must be a non-empty string")
    require_utc(superseded_at, field_name="superseded_at")
    with session_scope() as session:
        if session.get(LeadLagHistoryRow, history_id) is not None:
            raise DuplicateLeadLagHistoryError(
                f"history_id {history_id!r} already exists"
            )
        session.add(
            LeadLagHistoryRow(
                history_id=history_id,
                lead_lag_analysis_id=lead_lag_analysis_id,
                previous_result_id=previous_result_id,
                new_result_id=new_result_id,
                previous_best_lag=previous_best_lag,
                new_best_lag=new_best_lag,
                previous_correlation_at_best_lag=previous_correlation_at_best_lag,
                new_correlation_at_best_lag=new_correlation_at_best_lag,
                superseded_at=superseded_at,
            )
        )


def get_lead_lag_history_row(history_id: str) -> LeadLagHistoryRow | None:
    with session_scope() as session:
        return session.get(LeadLagHistoryRow, history_id)


def assemble_lead_lag_history(history_id: str) -> LeadLagHistory:
    row = get_lead_lag_history_row(history_id)
    if row is None:
        raise LookupError(f"no lead-lag history {history_id!r}")
    return LeadLagHistory(
        history_id=row.history_id,
        lead_lag_analysis_id=row.lead_lag_analysis_id,
        previous_result_id=row.previous_result_id,
        new_result_id=row.new_result_id,
        previous_best_lag=row.previous_best_lag,
        new_best_lag=row.new_best_lag,
        previous_correlation_at_best_lag=row.previous_correlation_at_best_lag,
        new_correlation_at_best_lag=row.new_correlation_at_best_lag,
        superseded_at=row.superseded_at,
    )


def list_lead_lag_history(
    lead_lag_analysis_id: str,
) -> tuple[LeadLagHistory, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(LeadLagHistoryRow)
                .where(LeadLagHistoryRow.lead_lag_analysis_id == lead_lag_analysis_id)
                .order_by(LeadLagHistoryRow.superseded_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.history_id for row in rows)
    return tuple(assemble_lead_lag_history(hid) for hid in ids)


__all__ = [
    "DuplicateLeadLagAnalysisError",
    "DuplicateLeadLagHistoryError",
    "DuplicateLeadLagResultError",
    "LeadLagAnalysis",
    "LeadLagHistory",
    "LeadLagResult",
    "assemble_lead_lag_analysis",
    "assemble_lead_lag_history",
    "assemble_lead_lag_result",
    "get_latest_lead_lag_result",
    "get_lead_lag_analysis_row",
    "get_lead_lag_history_row",
    "get_lead_lag_result_row",
    "insert_lead_lag_analysis",
    "insert_lead_lag_history",
    "insert_lead_lag_result",
    "list_historical_lead_lag_results",
    "list_lead_lag_analyses_by_dataset",
    "list_lead_lag_analyses_by_method",
    "list_lead_lag_history",
    "list_strongest_lagging_relationships",
    "list_strongest_leading_relationships",
]
