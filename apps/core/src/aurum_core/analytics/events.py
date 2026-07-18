"""Domain events (`docs/57` §3.7) -- `AnalysisCreated`,
`AnalysisRegistered`, `AnalysisActivated`, `ExecutionStarted`,
`ExecutionCompleted`, `ExecutionFailed`, `ResultRecorded`,
`AnalysisDeprecated`, `AnalysisArchived` are real, importable
dataclasses, not just string labels in a log. All nine of the
instruction's own named events map onto event kinds -- zero additive
kinds needed, the tenth consecutive milestone with this property
(ADR-0041 Consequences item 1). `record_event`/`list_events_for_
analysis` are the low-level append-only primitives every other function
in this package writes/reads through.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.analytics.db import session_scope
from aurum_core.analytics.lifecycle import ALL_EVENT_KINDS, EventKind
from aurum_core.analytics.models import AnalysisEventRow


def record_event(
    *,
    analysis_id: str,
    kind: EventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_EVENT_KINDS:
        raise ValueError(f"kind must be one of {sorted(ALL_EVENT_KINDS)}, got {kind!r}")
    with session_scope() as session:
        session.add(
            AnalysisEventRow(
                analysis_id=analysis_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_analysis(analysis_id: str) -> tuple[AnalysisEventRow, ...]:
    """Every event ever recorded for `analysis_id`, in `id` (insertion)
    order -- the same "append order is the natural, honest order"
    convention every other module's `list_events_for_*` already uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(AnalysisEventRow)
                .where(AnalysisEventRow.analysis_id == analysis_id)
                .order_by(AnalysisEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class AnalysisCreated:
    analysis_id: str
    analysis_name: str
    analysis_type: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class AnalysisRegistered:
    analysis_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class AnalysisActivated:
    analysis_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ExecutionStarted:
    analysis_id: str
    execution_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ExecutionCompleted:
    analysis_id: str
    execution_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ExecutionFailed:
    analysis_id: str
    execution_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ResultRecorded:
    analysis_id: str
    execution_id: str
    result_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class AnalysisDeprecated:
    analysis_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class AnalysisArchived:
    analysis_id: str
    reason: str
    at: datetime
