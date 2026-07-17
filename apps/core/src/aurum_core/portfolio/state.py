"""Portfolio state (`docs/42` §4) -- a read model assembled from the
latest registrations plus the latest `ALLOCATION_COMPUTED`/
`HEALTH_REPORT` events. **Never a second source of truth**: every field
here is derived fresh from `portfolio_registrations`/`portfolio_events`
at read time, exactly like `discovery.research_unit`'s own promotion
status/evidence grade are always resolved fresh from `discovery_events`
rather than cached anywhere.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select

from aurum_core.portfolio.allocation import ALLOCATION_COMPUTED_EVENT_KIND
from aurum_core.portfolio.db import session_scope
from aurum_core.portfolio.health import HEALTH_REPORT_EVENT_KIND
from aurum_core.portfolio.models import PortfolioEventRow
from aurum_core.portfolio.registry import (
    StrategyRegistration,
    list_registered_strategies,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class PortfolioSnapshot:
    as_of: datetime
    active_registrations: tuple[StrategyRegistration, ...]
    latest_allocation: dict[str, Any] | None
    """Raw payload of the most recent `ALLOCATION_COMPUTED` event, or
    `None` if no allocation has ever been computed."""
    latest_health_report: dict[str, Any] | None
    """Raw payload of the most recent `HEALTH_REPORT` event, or `None`
    if no health report has ever been computed."""


def _latest_event_payload(kind: str) -> dict[str, Any] | None:
    with session_scope() as session:
        row = session.execute(
            select(PortfolioEventRow)
            .where(
                PortfolioEventRow.subject_id == "PORTFOLIO",
                PortfolioEventRow.kind == kind,
            )
            .order_by(PortfolioEventRow.id.desc())
            .limit(1)
        ).scalar_one_or_none()
        return row.payload if row is not None else None


def get_portfolio_snapshot() -> PortfolioSnapshot:
    """`docs/42` §4: the "Portfolio state" deliverable."""
    return PortfolioSnapshot(
        as_of=datetime.now(UTC),
        active_registrations=list_registered_strategies(active_only=True),
        latest_allocation=_latest_event_payload(ALLOCATION_COMPUTED_EVENT_KIND),
        latest_health_report=_latest_event_payload(HEALTH_REPORT_EVENT_KIND),
    )
