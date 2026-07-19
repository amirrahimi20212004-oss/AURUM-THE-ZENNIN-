"""Domain events for `RegimeAnalysis` (`docs/61` §3.4, ADR-0045) --
`RegimeAnalysisCreated`, `RegimeRunStarted`, `RegimeRunCompleted`,
`RegimeSuperseded`, `RegimeAnalysisArchived` are real, importable
dataclasses. All five are ADR-invented, mirroring `analytics
.correlation`/`.cointegration`/`.lead_lag`'s identical gap (ADR-0045
Context). `record_event`/`list_events_for_regime_analysis` are the
low-level append-only primitives every other function in this
subpackage writes/reads through -- reusing `analytics.db.session_scope`
directly (same schema, same engine, no new `db.py` needed).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.analytics.db import session_scope
from aurum_core.analytics.regime.lifecycle import (
    ALL_REGIME_EVENT_KINDS,
    RegimeEventKind,
)
from aurum_core.analytics.regime.models import RegimeEventRow


def record_event(
    *,
    regime_analysis_id: str,
    kind: RegimeEventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_REGIME_EVENT_KINDS:
        raise ValueError(
            f"kind must be one of {sorted(ALL_REGIME_EVENT_KINDS)}, got {kind!r}"
        )
    with session_scope() as session:
        session.add(
            RegimeEventRow(
                regime_analysis_id=regime_analysis_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_regime_analysis(
    regime_analysis_id: str,
) -> tuple[RegimeEventRow, ...]:
    """Every event ever recorded for `regime_analysis_id`, in `id`
    (insertion) order -- the same "append order is the natural, honest
    order" convention every other module's `list_events_for_*` already
    uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(RegimeEventRow)
                .where(RegimeEventRow.regime_analysis_id == regime_analysis_id)
                .order_by(RegimeEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class RegimeAnalysisCreated:
    regime_analysis_id: str
    analysis_id: str
    regime_method: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RegimeRunStarted:
    regime_analysis_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RegimeRunCompleted:
    regime_analysis_id: str
    regime_result_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RegimeSuperseded:
    regime_analysis_id: str
    previous_result_id: str
    new_result_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RegimeAnalysisArchived:
    regime_analysis_id: str
    reason: str
    at: datetime
