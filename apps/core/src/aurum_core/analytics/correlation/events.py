"""Domain events for `CorrelationAnalysis` (`docs/58` §3.3, ADR-0042) --
`CorrelationAnalysisCreated`, `CorrelationRunStarted`,
`CorrelationRunCompleted`, `CorrelationSuperseded`,
`CorrelationAnalysisArchived` are real, importable dataclasses. All five
are ADR-invented, since this instruction's own brief provides no Events
section (ADR-0042 Context/Consequences item 5). `record_event`/
`list_events_for_correlation_analysis` are the low-level append-only
primitives every other function in this subpackage writes/reads
through -- reusing `analytics.db.session_scope` directly (same schema,
same engine, no new `db.py` needed).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.analytics.correlation.lifecycle import (
    ALL_CORRELATION_EVENT_KINDS,
    CorrelationEventKind,
)
from aurum_core.analytics.correlation.models import CorrelationEventRow
from aurum_core.analytics.db import session_scope


def record_event(
    *,
    correlation_analysis_id: str,
    kind: CorrelationEventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_CORRELATION_EVENT_KINDS:
        raise ValueError(
            f"kind must be one of {sorted(ALL_CORRELATION_EVENT_KINDS)}, got {kind!r}"
        )
    with session_scope() as session:
        session.add(
            CorrelationEventRow(
                correlation_analysis_id=correlation_analysis_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_correlation_analysis(
    correlation_analysis_id: str,
) -> tuple[CorrelationEventRow, ...]:
    """Every event ever recorded for `correlation_analysis_id`, in `id`
    (insertion) order -- the same "append order is the natural, honest
    order" convention every other module's `list_events_for_*` already
    uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(CorrelationEventRow)
                .where(
                    CorrelationEventRow.correlation_analysis_id
                    == correlation_analysis_id
                )
                .order_by(CorrelationEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class CorrelationAnalysisCreated:
    correlation_analysis_id: str
    analysis_id: str
    correlation_method: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class CorrelationRunStarted:
    correlation_analysis_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class CorrelationRunCompleted:
    correlation_analysis_id: str
    correlation_result_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class CorrelationSuperseded:
    correlation_analysis_id: str
    previous_result_id: str
    new_result_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class CorrelationAnalysisArchived:
    correlation_analysis_id: str
    reason: str
    at: datetime
