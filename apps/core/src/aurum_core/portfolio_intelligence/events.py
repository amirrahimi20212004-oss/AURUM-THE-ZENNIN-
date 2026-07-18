"""Domain events (`docs/55` §3.7) -- `PortfolioCreated`,
`PortfolioActivated`, `PositionAdded`, `PositionRemoved`,
`RecommendationGenerated`, `RecommendationReviewed`,
`RecommendationAccepted`, `RecommendationRejected`, `PortfolioArchived`
are real, importable dataclasses, not just string labels in a log. All
nine of the instruction's own named events map onto event kinds -- zero
additive kinds needed, the eighth consecutive milestone with this
property (ADR-0039 Consequences item 1). `record_event`/
`list_events_for_portfolio` are the low-level append-only primitives
every other function in this package writes/reads through.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.portfolio_intelligence.db import session_scope
from aurum_core.portfolio_intelligence.lifecycle import ALL_EVENT_KINDS, EventKind
from aurum_core.portfolio_intelligence.models import PortfolioEventRow


def record_event(
    *,
    portfolio_id: str,
    kind: EventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_EVENT_KINDS:
        raise ValueError(f"kind must be one of {sorted(ALL_EVENT_KINDS)}, got {kind!r}")
    with session_scope() as session:
        session.add(
            PortfolioEventRow(
                portfolio_id=portfolio_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_portfolio(portfolio_id: str) -> tuple[PortfolioEventRow, ...]:
    """Every event ever recorded for `portfolio_id`, in `id` (insertion)
    order -- the same "append order is the natural, honest order"
    convention every other module's `list_events_for_*` already uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(PortfolioEventRow)
                .where(PortfolioEventRow.portfolio_id == portfolio_id)
                .order_by(PortfolioEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class PortfolioCreated:
    portfolio_id: str
    name: str
    base_currency: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class PortfolioActivated:
    portfolio_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class PositionAdded:
    portfolio_id: str
    position_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class PositionRemoved:
    portfolio_id: str
    position_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RecommendationGenerated:
    portfolio_id: str
    recommendation_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RecommendationReviewed:
    portfolio_id: str
    recommendation_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RecommendationAccepted:
    portfolio_id: str
    recommendation_id: str
    accepted_by: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RecommendationRejected:
    portfolio_id: str
    recommendation_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class PortfolioArchived:
    portfolio_id: str
    reason: str
    at: datetime
