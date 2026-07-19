"""Domain events for `LeadLagAnalysis` (`docs/60` §3.3, ADR-0044) --
`LeadLagAnalysisCreated`, `LeadLagRunStarted`, `LeadLagRunCompleted`,
`LeadLagSuperseded`, `LeadLagAnalysisArchived` are real, importable
dataclasses. All five are ADR-invented, mirroring `analytics
.correlation`/`analytics.cointegration`'s identical gap (ADR-0044
Context). `record_event`/`list_events_for_lead_lag_analysis` are the
low-level append-only primitives every other function in this
subpackage writes/reads through -- reusing `analytics.db.session_scope`
directly (same schema, same engine, no new `db.py` needed).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.analytics.db import session_scope
from aurum_core.analytics.lead_lag.lifecycle import (
    ALL_LEAD_LAG_EVENT_KINDS,
    LeadLagEventKind,
)
from aurum_core.analytics.lead_lag.models import LeadLagEventRow


def record_event(
    *,
    lead_lag_analysis_id: str,
    kind: LeadLagEventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_LEAD_LAG_EVENT_KINDS:
        raise ValueError(
            f"kind must be one of {sorted(ALL_LEAD_LAG_EVENT_KINDS)}, got {kind!r}"
        )
    with session_scope() as session:
        session.add(
            LeadLagEventRow(
                lead_lag_analysis_id=lead_lag_analysis_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_lead_lag_analysis(
    lead_lag_analysis_id: str,
) -> tuple[LeadLagEventRow, ...]:
    """Every event ever recorded for `lead_lag_analysis_id`, in `id`
    (insertion) order -- the same "append order is the natural, honest
    order" convention every other module's `list_events_for_*` already
    uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(LeadLagEventRow)
                .where(LeadLagEventRow.lead_lag_analysis_id == lead_lag_analysis_id)
                .order_by(LeadLagEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class LeadLagAnalysisCreated:
    lead_lag_analysis_id: str
    analysis_id: str
    lead_lag_method: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class LeadLagRunStarted:
    lead_lag_analysis_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class LeadLagRunCompleted:
    lead_lag_analysis_id: str
    lead_lag_result_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class LeadLagSuperseded:
    lead_lag_analysis_id: str
    previous_result_id: str
    new_result_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class LeadLagAnalysisArchived:
    lead_lag_analysis_id: str
    reason: str
    at: datetime
