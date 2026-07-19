"""The assembled `CointegrationAnalysis`/`CointegrationResult`/
`CointegrationHistory` read models (`docs/59` §4/§7). `CointegrationAnalysis`
mirrors `analytics.correlation`'s "immutable row + fields resolved fresh
from the event log" assembly, including the sticky `superseded`
derivation via the same monotonic-status-index technique (ADR-0043
Context). `CointegrationResult`/`CointegrationHistory` are both plain
immutable rows -- neither has a lifecycle diagram this milestone.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import or_, select

from aurum_core.analytics.cointegration.events import (
    list_events_for_cointegration_analysis,
)
from aurum_core.analytics.cointegration.lifecycle import CointegrationAnalysisStatus
from aurum_core.analytics.cointegration.models import (
    CointegrationAnalysisRow,
    CointegrationHistoryRow,
    CointegrationResultRow,
)
from aurum_core.analytics.db import session_scope
from aurum_core.common.time import require_utc


class DuplicateCointegrationAnalysisError(ValueError):
    """Raised when `insert_cointegration_analysis` is asked to create a
    `cointegration_analysis_id` that already exists -- a fact, never
    silently overwritten (docs/02 P-06)."""


class DuplicateCointegrationResultError(ValueError):
    """Raised when `insert_cointegration_result` is asked to create a
    `cointegration_result_id` that already exists."""


class DuplicateCointegrationHistoryError(ValueError):
    """Raised when `insert_cointegration_history` is asked to create a
    `history_id` that already exists."""


_STATUS_BY_INDEX: dict[int, CointegrationAnalysisStatus] = {
    0: "pending",
    1: "running",
    2: "completed",
    3: "superseded",
    4: "archived",
}


@dataclass(frozen=True, slots=True, kw_only=True)
class CointegrationAnalysis:
    cointegration_analysis_id: str
    analysis_id: str
    cointegration_method: str
    dataset_reference_a: str
    dataset_reference_b: str | None
    status: CointegrationAnalysisStatus
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class CointegrationResult:
    cointegration_result_id: str
    cointegration_analysis_id: str
    test_method: str
    test_statistic: Decimal
    p_value: Decimal
    critical_value_1pct: Decimal
    critical_value_5pct: Decimal
    critical_value_10pct: Decimal
    cointegration_detected: bool
    confidence_interval_lower: Decimal | None
    confidence_interval_upper: Decimal | None
    confidence_level: Decimal | None
    sample_size: int
    analysis_version: str
    execution_reference: str
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class CointegrationHistory:
    history_id: str
    cointegration_analysis_id: str
    previous_result_id: str
    new_result_id: str
    previous_test_statistic: Decimal
    new_test_statistic: Decimal
    previous_cointegration_detected: bool
    new_cointegration_detected: bool
    superseded_at: datetime


def insert_cointegration_analysis(
    *,
    cointegration_analysis_id: str,
    analysis_id: str,
    cointegration_method: str,
    dataset_reference_a: str,
    dataset_reference_b: str | None,
    created_at: datetime,
) -> None:
    if not cointegration_analysis_id.strip():
        raise ValueError("cointegration_analysis_id must be a non-empty string")
    if not dataset_reference_a.strip():
        raise ValueError("dataset_reference_a must be a non-empty string")
    if dataset_reference_b is not None and not dataset_reference_b.strip():
        raise ValueError("dataset_reference_b must be a non-empty string if supplied")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(CointegrationAnalysisRow, cointegration_analysis_id) is not None:
            raise DuplicateCointegrationAnalysisError(
                f"cointegration_analysis_id {cointegration_analysis_id!r} already "
                "exists"
            )
        session.add(
            CointegrationAnalysisRow(
                cointegration_analysis_id=cointegration_analysis_id,
                analysis_id=analysis_id,
                cointegration_method=cointegration_method,
                dataset_reference_a=dataset_reference_a,
                dataset_reference_b=dataset_reference_b,
                created_at=created_at,
            )
        )


def get_cointegration_analysis_row(
    cointegration_analysis_id: str,
) -> CointegrationAnalysisRow | None:
    with session_scope() as session:
        return session.get(CointegrationAnalysisRow, cointegration_analysis_id)


def assemble_cointegration_analysis(
    cointegration_analysis_id: str,
) -> CointegrationAnalysis:
    row = get_cointegration_analysis_row(cointegration_analysis_id)
    if row is None:
        raise LookupError(f"no cointegration analysis {cointegration_analysis_id!r}")
    events = list_events_for_cointegration_analysis(cointegration_analysis_id)

    # Same monotonic-status-index technique `analytics.correlation`
    # introduced: this lifecycle has no branch at all, so status is the
    # *highest* status index any recorded event reaches, not a
    # branching if/elif chain -- a re-run legitimately fires
    # `COINTEGRATION_RUN_STARTED`/`COINTEGRATION_RUN_COMPLETED` again on
    # an already-`completed`/`superseded` analysis (ADR-0043 Decision).
    status_index = 0
    for event in events:
        if event.kind == "COINTEGRATION_RUN_STARTED":
            status_index = max(status_index, 1)
        elif event.kind == "COINTEGRATION_RUN_COMPLETED":
            status_index = max(status_index, 2)
        elif event.kind == "COINTEGRATION_SUPERSEDED":
            status_index = max(status_index, 3)
        elif event.kind == "COINTEGRATION_ANALYSIS_ARCHIVED":
            status_index = max(status_index, 4)
    status: CointegrationAnalysisStatus = _STATUS_BY_INDEX[status_index]

    return CointegrationAnalysis(
        cointegration_analysis_id=row.cointegration_analysis_id,
        analysis_id=row.analysis_id,
        cointegration_method=row.cointegration_method,
        dataset_reference_a=row.dataset_reference_a,
        dataset_reference_b=row.dataset_reference_b,
        status=status,
        created_at=row.created_at,
    )


def list_cointegration_analyses_by_method(
    cointegration_method: str,
) -> tuple[CointegrationAnalysis, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(CointegrationAnalysisRow)
                .where(
                    CointegrationAnalysisRow.cointegration_method
                    == cointegration_method
                )
                .order_by(CointegrationAnalysisRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.cointegration_analysis_id for row in rows)
    return tuple(assemble_cointegration_analysis(cid) for cid in ids)


def list_cointegration_analyses_by_dataset(
    dataset_reference: str,
) -> tuple[CointegrationAnalysis, ...]:
    """`docs/59` §8: matches either `dataset_reference_a` or
    `dataset_reference_b`."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(CointegrationAnalysisRow)
                .where(
                    or_(
                        CointegrationAnalysisRow.dataset_reference_a
                        == dataset_reference,
                        CointegrationAnalysisRow.dataset_reference_b
                        == dataset_reference,
                    )
                )
                .order_by(CointegrationAnalysisRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.cointegration_analysis_id for row in rows)
    return tuple(assemble_cointegration_analysis(cid) for cid in ids)


def insert_cointegration_result(
    *,
    cointegration_result_id: str,
    cointegration_analysis_id: str,
    test_method: str,
    test_statistic: Decimal,
    p_value: Decimal,
    critical_value_1pct: Decimal,
    critical_value_5pct: Decimal,
    critical_value_10pct: Decimal,
    cointegration_detected: bool,
    confidence_interval_lower: Decimal | None,
    confidence_interval_upper: Decimal | None,
    confidence_level: Decimal | None,
    sample_size: int,
    analysis_version: str,
    execution_reference: str,
    created_at: datetime,
) -> None:
    if not cointegration_result_id.strip():
        raise ValueError("cointegration_result_id must be a non-empty string")
    if sample_size < 4:
        raise ValueError(f"sample_size must be at least 4, got {sample_size}")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(CointegrationResultRow, cointegration_result_id) is not None:
            raise DuplicateCointegrationResultError(
                f"cointegration_result_id {cointegration_result_id!r} already exists"
            )
        session.add(
            CointegrationResultRow(
                cointegration_result_id=cointegration_result_id,
                cointegration_analysis_id=cointegration_analysis_id,
                test_method=test_method,
                test_statistic=test_statistic,
                p_value=p_value,
                critical_value_1pct=critical_value_1pct,
                critical_value_5pct=critical_value_5pct,
                critical_value_10pct=critical_value_10pct,
                cointegration_detected=cointegration_detected,
                confidence_interval_lower=confidence_interval_lower,
                confidence_interval_upper=confidence_interval_upper,
                confidence_level=confidence_level,
                sample_size=sample_size,
                analysis_version=analysis_version,
                execution_reference=execution_reference,
                created_at=created_at,
            )
        )


def get_cointegration_result_row(
    cointegration_result_id: str,
) -> CointegrationResultRow | None:
    with session_scope() as session:
        return session.get(CointegrationResultRow, cointegration_result_id)


def assemble_cointegration_result(
    cointegration_result_id: str,
) -> CointegrationResult:
    row = get_cointegration_result_row(cointegration_result_id)
    if row is None:
        raise LookupError(f"no cointegration result {cointegration_result_id!r}")
    return CointegrationResult(
        cointegration_result_id=row.cointegration_result_id,
        cointegration_analysis_id=row.cointegration_analysis_id,
        test_method=row.test_method,
        test_statistic=row.test_statistic,
        p_value=row.p_value,
        critical_value_1pct=row.critical_value_1pct,
        critical_value_5pct=row.critical_value_5pct,
        critical_value_10pct=row.critical_value_10pct,
        cointegration_detected=row.cointegration_detected,
        confidence_interval_lower=row.confidence_interval_lower,
        confidence_interval_upper=row.confidence_interval_upper,
        confidence_level=row.confidence_level,
        sample_size=row.sample_size,
        analysis_version=row.analysis_version,
        execution_reference=row.execution_reference,
        created_at=row.created_at,
    )


def list_historical_cointegration_results(
    cointegration_analysis_id: str,
) -> tuple[CointegrationResult, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(CointegrationResultRow)
                .where(
                    CointegrationResultRow.cointegration_analysis_id
                    == cointegration_analysis_id
                )
                .order_by(CointegrationResultRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.cointegration_result_id for row in rows)
    return tuple(assemble_cointegration_result(rid) for rid in ids)


def get_latest_cointegration_result(
    cointegration_analysis_id: str,
) -> CointegrationResult | None:
    results = list_historical_cointegration_results(cointegration_analysis_id)
    if not results:
        return None
    return results[-1]


def list_strongest_cointegration_relationships(
    limit: int,
) -> tuple[CointegrationResult, ...]:
    """`docs/59` §8: highest |test_statistic| first, explicitly capped
    at a caller-supplied `limit` -- no autonomous "top N" default
    (mirrors `analytics.correlation.list_strongest_correlations`'s
    identical precedent)."""
    if limit < 1:
        raise ValueError(f"limit must be a positive integer, got {limit}")
    with session_scope() as session:
        rows = session.execute(select(CointegrationResultRow)).scalars().all()
        ids = tuple(row.cointegration_result_id for row in rows)
    results = tuple(assemble_cointegration_result(rid) for rid in ids)
    ordered = sorted(results, key=lambda r: abs(r.test_statistic), reverse=True)
    return tuple(ordered[:limit])


def insert_cointegration_history(
    *,
    history_id: str,
    cointegration_analysis_id: str,
    previous_result_id: str,
    new_result_id: str,
    previous_test_statistic: Decimal,
    new_test_statistic: Decimal,
    previous_cointegration_detected: bool,
    new_cointegration_detected: bool,
    superseded_at: datetime,
) -> None:
    if not history_id.strip():
        raise ValueError("history_id must be a non-empty string")
    require_utc(superseded_at, field_name="superseded_at")
    with session_scope() as session:
        if session.get(CointegrationHistoryRow, history_id) is not None:
            raise DuplicateCointegrationHistoryError(
                f"history_id {history_id!r} already exists"
            )
        session.add(
            CointegrationHistoryRow(
                history_id=history_id,
                cointegration_analysis_id=cointegration_analysis_id,
                previous_result_id=previous_result_id,
                new_result_id=new_result_id,
                previous_test_statistic=previous_test_statistic,
                new_test_statistic=new_test_statistic,
                previous_cointegration_detected=previous_cointegration_detected,
                new_cointegration_detected=new_cointegration_detected,
                superseded_at=superseded_at,
            )
        )


def get_cointegration_history_row(
    history_id: str,
) -> CointegrationHistoryRow | None:
    with session_scope() as session:
        return session.get(CointegrationHistoryRow, history_id)


def assemble_cointegration_history(history_id: str) -> CointegrationHistory:
    row = get_cointegration_history_row(history_id)
    if row is None:
        raise LookupError(f"no cointegration history {history_id!r}")
    return CointegrationHistory(
        history_id=row.history_id,
        cointegration_analysis_id=row.cointegration_analysis_id,
        previous_result_id=row.previous_result_id,
        new_result_id=row.new_result_id,
        previous_test_statistic=row.previous_test_statistic,
        new_test_statistic=row.new_test_statistic,
        previous_cointegration_detected=row.previous_cointegration_detected,
        new_cointegration_detected=row.new_cointegration_detected,
        superseded_at=row.superseded_at,
    )


def list_cointegration_history(
    cointegration_analysis_id: str,
) -> tuple[CointegrationHistory, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(CointegrationHistoryRow)
                .where(
                    CointegrationHistoryRow.cointegration_analysis_id
                    == cointegration_analysis_id
                )
                .order_by(CointegrationHistoryRow.superseded_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.history_id for row in rows)
    return tuple(assemble_cointegration_history(hid) for hid in ids)


__all__ = [
    "CointegrationAnalysis",
    "CointegrationHistory",
    "CointegrationResult",
    "DuplicateCointegrationAnalysisError",
    "DuplicateCointegrationHistoryError",
    "DuplicateCointegrationResultError",
    "assemble_cointegration_analysis",
    "assemble_cointegration_history",
    "assemble_cointegration_result",
    "get_cointegration_analysis_row",
    "get_cointegration_history_row",
    "get_cointegration_result_row",
    "get_latest_cointegration_result",
    "insert_cointegration_analysis",
    "insert_cointegration_history",
    "insert_cointegration_result",
    "list_cointegration_analyses_by_dataset",
    "list_cointegration_analyses_by_method",
    "list_cointegration_history",
    "list_historical_cointegration_results",
    "list_strongest_cointegration_relationships",
]
