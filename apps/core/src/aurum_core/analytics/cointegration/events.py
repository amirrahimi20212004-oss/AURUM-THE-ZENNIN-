"""Domain events for `CointegrationAnalysis` (`docs/59` §3.3, ADR-0043)
-- `CointegrationAnalysisCreated`, `CointegrationRunStarted`,
`CointegrationRunCompleted`, `CointegrationSuperseded`,
`CointegrationAnalysisArchived` are real, importable dataclasses. All
five are ADR-invented, mirroring `analytics.correlation`'s identical gap
(ADR-0043 Context). `record_event`/`list_events_for_cointegration_analysis`
are the low-level append-only primitives every other function in this
subpackage writes/reads through -- reusing `analytics.db.session_scope`
directly (same schema, same engine, no new `db.py` needed).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.analytics.cointegration.lifecycle import (
    ALL_COINTEGRATION_EVENT_KINDS,
    CointegrationEventKind,
)
from aurum_core.analytics.cointegration.models import CointegrationEventRow
from aurum_core.analytics.db import session_scope


def record_event(
    *,
    cointegration_analysis_id: str,
    kind: CointegrationEventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_COINTEGRATION_EVENT_KINDS:
        raise ValueError(
            f"kind must be one of {sorted(ALL_COINTEGRATION_EVENT_KINDS)}, "
            f"got {kind!r}"
        )
    with session_scope() as session:
        session.add(
            CointegrationEventRow(
                cointegration_analysis_id=cointegration_analysis_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_cointegration_analysis(
    cointegration_analysis_id: str,
) -> tuple[CointegrationEventRow, ...]:
    """Every event ever recorded for `cointegration_analysis_id`, in
    `id` (insertion) order -- the same "append order is the natural,
    honest order" convention every other module's `list_events_for_*`
    already uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(CointegrationEventRow)
                .where(
                    CointegrationEventRow.cointegration_analysis_id
                    == cointegration_analysis_id
                )
                .order_by(CointegrationEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class CointegrationAnalysisCreated:
    cointegration_analysis_id: str
    analysis_id: str
    cointegration_method: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class CointegrationRunStarted:
    cointegration_analysis_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class CointegrationRunCompleted:
    cointegration_analysis_id: str
    cointegration_result_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class CointegrationSuperseded:
    cointegration_analysis_id: str
    previous_result_id: str
    new_result_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class CointegrationAnalysisArchived:
    cointegration_analysis_id: str
    reason: str
    at: datetime
