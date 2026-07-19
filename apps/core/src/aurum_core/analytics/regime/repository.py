"""The assembled `RegimeAnalysis`/`RegimeResult`/`RegimeHistory` read
models (`docs/61` §4/§7). `RegimeAnalysis` mirrors `analytics
.correlation`/`.cointegration`/`.lead_lag`'s "immutable row + fields
resolved fresh from the event log" assembly, including the sticky
`superseded` derivation via the same monotonic-status-index technique
(ADR-0045 Context). `RegimeResult`/`RegimeHistory` are both plain
immutable rows -- neither has a lifecycle diagram this milestone.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select

from aurum_core.analytics.db import session_scope
from aurum_core.analytics.regime.events import list_events_for_regime_analysis
from aurum_core.analytics.regime.lifecycle import RegimeAnalysisStatus
from aurum_core.analytics.regime.models import (
    RegimeAnalysisRow,
    RegimeHistoryRow,
    RegimeResultRow,
)
from aurum_core.common.time import require_utc


class DuplicateRegimeAnalysisError(ValueError):
    """Raised when `insert_regime_analysis` is asked to create a
    `regime_analysis_id` that already exists -- a fact, never silently
    overwritten (docs/02 P-06)."""


class DuplicateRegimeResultError(ValueError):
    """Raised when `insert_regime_result` is asked to create a
    `regime_result_id` that already exists."""


class DuplicateRegimeHistoryError(ValueError):
    """Raised when `insert_regime_history` is asked to create a
    `history_id` that already exists."""


_STATUS_BY_INDEX: dict[int, RegimeAnalysisStatus] = {
    0: "pending",
    1: "running",
    2: "completed",
    3: "superseded",
    4: "archived",
}


@dataclass(frozen=True, slots=True, kw_only=True)
class RegimeAnalysis:
    regime_analysis_id: str
    analysis_id: str
    regime_method: str
    dataset_reference: str
    status: RegimeAnalysisStatus
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RegimeResult:
    regime_result_id: str
    regime_analysis_id: str
    analysis_method: str
    regime_classification: str
    confidence: Decimal
    transition_detected: bool
    transition_strength: Decimal
    sample_size: int
    analysis_version: str
    execution_reference: str
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RegimeHistory:
    history_id: str
    regime_analysis_id: str
    previous_result_id: str
    new_result_id: str
    previous_regime_classification: str
    new_regime_classification: str
    previous_confidence: Decimal
    new_confidence: Decimal
    superseded_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RegimeDuration:
    regime_classification: str
    started_at: datetime
    run_count: int


def insert_regime_analysis(
    *,
    regime_analysis_id: str,
    analysis_id: str,
    regime_method: str,
    dataset_reference: str,
    created_at: datetime,
) -> None:
    if not regime_analysis_id.strip():
        raise ValueError("regime_analysis_id must be a non-empty string")
    if not dataset_reference.strip():
        raise ValueError("dataset_reference must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(RegimeAnalysisRow, regime_analysis_id) is not None:
            raise DuplicateRegimeAnalysisError(
                f"regime_analysis_id {regime_analysis_id!r} already exists"
            )
        session.add(
            RegimeAnalysisRow(
                regime_analysis_id=regime_analysis_id,
                analysis_id=analysis_id,
                regime_method=regime_method,
                dataset_reference=dataset_reference,
                created_at=created_at,
            )
        )


def get_regime_analysis_row(regime_analysis_id: str) -> RegimeAnalysisRow | None:
    with session_scope() as session:
        return session.get(RegimeAnalysisRow, regime_analysis_id)


def assemble_regime_analysis(regime_analysis_id: str) -> RegimeAnalysis:
    row = get_regime_analysis_row(regime_analysis_id)
    if row is None:
        raise LookupError(f"no regime analysis {regime_analysis_id!r}")
    events = list_events_for_regime_analysis(regime_analysis_id)

    # Same monotonic-status-index technique `analytics.correlation`/
    # `analytics.cointegration`/`analytics.lead_lag` introduced: this
    # lifecycle has no branch at all, so status is the *highest* status
    # index any recorded event reaches, not a branching if/elif chain
    # -- a re-run legitimately fires `REGIME_RUN_STARTED`/
    # `REGIME_RUN_COMPLETED` again on an already-`completed`/
    # `superseded` analysis (ADR-0045 Decision).
    status_index = 0
    for event in events:
        if event.kind == "REGIME_RUN_STARTED":
            status_index = max(status_index, 1)
        elif event.kind == "REGIME_RUN_COMPLETED":
            status_index = max(status_index, 2)
        elif event.kind == "REGIME_SUPERSEDED":
            status_index = max(status_index, 3)
        elif event.kind == "REGIME_ANALYSIS_ARCHIVED":
            status_index = max(status_index, 4)
    status: RegimeAnalysisStatus = _STATUS_BY_INDEX[status_index]

    return RegimeAnalysis(
        regime_analysis_id=row.regime_analysis_id,
        analysis_id=row.analysis_id,
        regime_method=row.regime_method,
        dataset_reference=row.dataset_reference,
        status=status,
        created_at=row.created_at,
    )


def list_regime_analyses_by_method(regime_method: str) -> tuple[RegimeAnalysis, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(RegimeAnalysisRow)
                .where(RegimeAnalysisRow.regime_method == regime_method)
                .order_by(RegimeAnalysisRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.regime_analysis_id for row in rows)
    return tuple(assemble_regime_analysis(rid) for rid in ids)


def list_regime_analyses_by_dataset(
    dataset_reference: str,
) -> tuple[RegimeAnalysis, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(RegimeAnalysisRow)
                .where(RegimeAnalysisRow.dataset_reference == dataset_reference)
                .order_by(RegimeAnalysisRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.regime_analysis_id for row in rows)
    return tuple(assemble_regime_analysis(rid) for rid in ids)


def insert_regime_result(
    *,
    regime_result_id: str,
    regime_analysis_id: str,
    analysis_method: str,
    regime_classification: str,
    confidence: Decimal,
    transition_detected: bool,
    transition_strength: Decimal,
    sample_size: int,
    analysis_version: str,
    execution_reference: str,
    created_at: datetime,
) -> None:
    if not regime_result_id.strip():
        raise ValueError("regime_result_id must be a non-empty string")
    if sample_size < 3:
        raise ValueError(f"sample_size must be at least 3, got {sample_size}")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(RegimeResultRow, regime_result_id) is not None:
            raise DuplicateRegimeResultError(
                f"regime_result_id {regime_result_id!r} already exists"
            )
        session.add(
            RegimeResultRow(
                regime_result_id=regime_result_id,
                regime_analysis_id=regime_analysis_id,
                analysis_method=analysis_method,
                regime_classification=regime_classification,
                confidence=confidence,
                transition_detected=transition_detected,
                transition_strength=transition_strength,
                sample_size=sample_size,
                analysis_version=analysis_version,
                execution_reference=execution_reference,
                created_at=created_at,
            )
        )


def get_regime_result_row(regime_result_id: str) -> RegimeResultRow | None:
    with session_scope() as session:
        return session.get(RegimeResultRow, regime_result_id)


def assemble_regime_result(regime_result_id: str) -> RegimeResult:
    row = get_regime_result_row(regime_result_id)
    if row is None:
        raise LookupError(f"no regime result {regime_result_id!r}")
    return RegimeResult(
        regime_result_id=row.regime_result_id,
        regime_analysis_id=row.regime_analysis_id,
        analysis_method=row.analysis_method,
        regime_classification=row.regime_classification,
        confidence=row.confidence,
        transition_detected=row.transition_detected,
        transition_strength=row.transition_strength,
        sample_size=row.sample_size,
        analysis_version=row.analysis_version,
        execution_reference=row.execution_reference,
        created_at=row.created_at,
    )


def list_historical_regime_results(
    regime_analysis_id: str,
) -> tuple[RegimeResult, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(RegimeResultRow)
                .where(RegimeResultRow.regime_analysis_id == regime_analysis_id)
                .order_by(RegimeResultRow.created_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.regime_result_id for row in rows)
    return tuple(assemble_regime_result(rid) for rid in ids)


def get_latest_regime_result(regime_analysis_id: str) -> RegimeResult | None:
    results = list_historical_regime_results(regime_analysis_id)
    if not results:
        return None
    return results[-1]


def compute_regime_duration(regime_analysis_id: str) -> RegimeDuration | None:
    """`docs/61` §7: how long (in terms of consecutive runs) the
    current, most recent classification has persisted -- walks the
    historical results backward from the latest, counting consecutive
    trailing results sharing the same classification. `None` when no
    results have been recorded yet."""
    results = list_historical_regime_results(regime_analysis_id)
    if not results:
        return None
    classification = results[-1].regime_classification
    run_count = 0
    started_at = results[-1].created_at
    for result in reversed(results):
        if result.regime_classification != classification:
            break
        run_count += 1
        started_at = result.created_at
    return RegimeDuration(
        regime_classification=classification, started_at=started_at, run_count=run_count
    )


def insert_regime_history(
    *,
    history_id: str,
    regime_analysis_id: str,
    previous_result_id: str,
    new_result_id: str,
    previous_regime_classification: str,
    new_regime_classification: str,
    previous_confidence: Decimal,
    new_confidence: Decimal,
    superseded_at: datetime,
) -> None:
    if not history_id.strip():
        raise ValueError("history_id must be a non-empty string")
    require_utc(superseded_at, field_name="superseded_at")
    with session_scope() as session:
        if session.get(RegimeHistoryRow, history_id) is not None:
            raise DuplicateRegimeHistoryError(
                f"history_id {history_id!r} already exists"
            )
        session.add(
            RegimeHistoryRow(
                history_id=history_id,
                regime_analysis_id=regime_analysis_id,
                previous_result_id=previous_result_id,
                new_result_id=new_result_id,
                previous_regime_classification=previous_regime_classification,
                new_regime_classification=new_regime_classification,
                previous_confidence=previous_confidence,
                new_confidence=new_confidence,
                superseded_at=superseded_at,
            )
        )


def get_regime_history_row(history_id: str) -> RegimeHistoryRow | None:
    with session_scope() as session:
        return session.get(RegimeHistoryRow, history_id)


def assemble_regime_history(history_id: str) -> RegimeHistory:
    row = get_regime_history_row(history_id)
    if row is None:
        raise LookupError(f"no regime history {history_id!r}")
    return RegimeHistory(
        history_id=row.history_id,
        regime_analysis_id=row.regime_analysis_id,
        previous_result_id=row.previous_result_id,
        new_result_id=row.new_result_id,
        previous_regime_classification=row.previous_regime_classification,
        new_regime_classification=row.new_regime_classification,
        previous_confidence=row.previous_confidence,
        new_confidence=row.new_confidence,
        superseded_at=row.superseded_at,
    )


def list_regime_history(regime_analysis_id: str) -> tuple[RegimeHistory, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(RegimeHistoryRow)
                .where(RegimeHistoryRow.regime_analysis_id == regime_analysis_id)
                .order_by(RegimeHistoryRow.superseded_at)
            )
            .scalars()
            .all()
        )
        ids = tuple(row.history_id for row in rows)
    return tuple(assemble_regime_history(hid) for hid in ids)


__all__ = [
    "DuplicateRegimeAnalysisError",
    "DuplicateRegimeHistoryError",
    "DuplicateRegimeResultError",
    "RegimeAnalysis",
    "RegimeDuration",
    "RegimeHistory",
    "RegimeResult",
    "assemble_regime_analysis",
    "assemble_regime_history",
    "assemble_regime_result",
    "compute_regime_duration",
    "get_latest_regime_result",
    "get_regime_analysis_row",
    "get_regime_history_row",
    "get_regime_result_row",
    "insert_regime_analysis",
    "insert_regime_history",
    "insert_regime_result",
    "list_historical_regime_results",
    "list_regime_analyses_by_dataset",
    "list_regime_analyses_by_method",
    "list_regime_history",
]
