"""The assembled `Portfolio`/`PortfolioPosition`/`PortfolioRecommendation`
read models (`docs/55` §4/§7). `Portfolio` mirrors every prior primary
aggregate's "immutable row + fields resolved fresh from the event log"
assembly, including the cross-entity dual-role derivation (ADR-0039
Context): `GENERATED` advances `active` -> `under_review` on a
portfolio's first recommendation, `ACCEPTED` advances `under_review` ->
`approved` on its first acceptance. `PortfolioPosition` and
`PortfolioRecommendation` each extend
`research_orchestrator.WorkflowStep`'s "secondary entity derives status
from the parent's shared event log" pattern -- `PortfolioRecommendation`
additionally reads the parent's own `ARCHIVED` event as an
unconditional sweep, regardless of the recommendation's own prior
status (ADR-0039 Context/Consequences item 3).
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select

from aurum_core.common.time import require_utc
from aurum_core.portfolio_intelligence.db import session_scope
from aurum_core.portfolio_intelligence.events import list_events_for_portfolio
from aurum_core.portfolio_intelligence.lifecycle import (
    PortfolioStatus,
    PositionStatus,
    RecommendationStatus,
)
from aurum_core.portfolio_intelligence.models import (
    PortfolioPositionRow,
    PortfolioRecommendationRow,
    PortfolioRow,
)


class DuplicatePortfolioError(ValueError):
    """Raised when `insert_portfolio` is asked to create a
    `portfolio_id` that already exists -- a portfolio is a fact, never
    silently overwritten (docs/02 P-06)."""


class DuplicatePositionError(ValueError):
    """Raised when `insert_position` is asked to create a `position_id`
    that already exists."""


class DuplicateRecommendationError(ValueError):
    """Raised when `insert_recommendation` is asked to create a
    `recommendation_id` that already exists."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Portfolio:
    portfolio_id: str
    name: str
    base_currency: str
    status: PortfolioStatus
    notes: str | None
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class PortfolioPosition:
    position_id: str
    portfolio_id: str
    asset_symbol: str
    position_direction: str
    allocation_percentage: Decimal
    status: PositionStatus
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class PortfolioRecommendation:
    recommendation_id: str
    portfolio_id: str
    alpha_candidate_id: str | None
    strategy_id: str | None
    confidence: Decimal
    recommendation_type: str
    priority: int
    status: RecommendationStatus
    notes: str | None
    created_at: datetime


def insert_portfolio(
    *,
    portfolio_id: str,
    name: str,
    base_currency: str,
    created_at: datetime,
    notes: str | None = None,
) -> None:
    if not portfolio_id.strip():
        raise ValueError("portfolio_id must be a non-empty string")
    if not name.strip():
        raise ValueError("name must be a non-empty string")
    if not base_currency.strip():
        raise ValueError("base_currency must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(PortfolioRow, portfolio_id) is not None:
            raise DuplicatePortfolioError(
                f"portfolio_id {portfolio_id!r} already exists"
            )
        session.add(
            PortfolioRow(
                portfolio_id=portfolio_id,
                name=name,
                base_currency=base_currency,
                notes=notes,
                created_at=created_at,
            )
        )


def get_portfolio_row(portfolio_id: str) -> PortfolioRow | None:
    with session_scope() as session:
        return session.get(PortfolioRow, portfolio_id)


def assemble_portfolio(portfolio_id: str) -> Portfolio:
    row = get_portfolio_row(portfolio_id)
    if row is None:
        raise LookupError(f"no portfolio {portfolio_id!r}")
    events = list_events_for_portfolio(portfolio_id)

    status: PortfolioStatus = "created"
    for event in events:
        if event.kind == "ACTIVATED":
            status = "active"
        elif event.kind == "GENERATED":
            if status == "active":
                status = "under_review"
        elif event.kind == "ACCEPTED":
            if status == "under_review":
                status = "approved"
        elif event.kind == "ARCHIVED":
            status = "archived"

    return Portfolio(
        portfolio_id=row.portfolio_id,
        name=row.name,
        base_currency=row.base_currency,
        status=status,
        notes=row.notes,
        created_at=row.created_at,
    )


def list_portfolios(
    *,
    status: PortfolioStatus | None = None,
    base_currency: str | None = None,
) -> tuple[Portfolio, ...]:
    """Generic filter query the named monitoring queries (`docs/55` §7)
    are built from. `status` is filtered in Python after assembly,
    since it is derived from the event log, never a queryable column
    directly."""
    with session_scope() as session:
        query = select(PortfolioRow)
        if base_currency is not None:
            query = query.where(PortfolioRow.base_currency == base_currency)
        query = query.order_by(PortfolioRow.created_at)
        rows = session.execute(query).scalars().all()
        portfolio_ids = tuple(row.portfolio_id for row in rows)

    portfolios = tuple(
        assemble_portfolio(portfolio_id) for portfolio_id in portfolio_ids
    )
    if status is not None:
        portfolios = tuple(p for p in portfolios if p.status == status)
    return portfolios


def list_by_status(status: PortfolioStatus) -> tuple[Portfolio, ...]:
    return list_portfolios(status=status)


def list_active_portfolios() -> tuple[Portfolio, ...]:
    return list_by_status("active")


def list_archived_portfolios() -> tuple[Portfolio, ...]:
    return list_by_status("archived")


def insert_position(
    *,
    position_id: str,
    portfolio_id: str,
    asset_symbol: str,
    position_direction: str,
    allocation_percentage: Decimal,
    created_at: datetime,
) -> None:
    if not position_id.strip():
        raise ValueError("position_id must be a non-empty string")
    if not asset_symbol.strip():
        raise ValueError("asset_symbol must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(PortfolioPositionRow, position_id) is not None:
            raise DuplicatePositionError(f"position_id {position_id!r} already exists")
        session.add(
            PortfolioPositionRow(
                position_id=position_id,
                portfolio_id=portfolio_id,
                asset_symbol=asset_symbol,
                position_direction=position_direction,
                allocation_percentage=allocation_percentage,
                created_at=created_at,
            )
        )


def get_position_row(position_id: str) -> PortfolioPositionRow | None:
    with session_scope() as session:
        return session.get(PortfolioPositionRow, position_id)


def assemble_position(position_id: str) -> PortfolioPosition:
    row = get_position_row(position_id)
    if row is None:
        raise LookupError(f"no position {position_id!r}")
    events = list_events_for_portfolio(row.portfolio_id)

    status: PositionStatus = "active"
    for event in events:
        if (
            event.kind == "POSITION_REMOVED"
            and event.payload.get("position_id") == position_id
        ):
            status = "removed"

    return PortfolioPosition(
        position_id=row.position_id,
        portfolio_id=row.portfolio_id,
        asset_symbol=row.asset_symbol,
        position_direction=row.position_direction,
        allocation_percentage=row.allocation_percentage,
        status=status,
        created_at=row.created_at,
    )


def list_positions_by_portfolio(portfolio_id: str) -> tuple[PortfolioPosition, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(PortfolioPositionRow)
                .where(PortfolioPositionRow.portfolio_id == portfolio_id)
                .order_by(PortfolioPositionRow.created_at)
            )
            .scalars()
            .all()
        )
        position_ids = tuple(row.position_id for row in rows)
    return tuple(assemble_position(position_id) for position_id in position_ids)


def insert_recommendation(
    *,
    recommendation_id: str,
    portfolio_id: str,
    confidence: Decimal,
    recommendation_type: str,
    priority: int,
    created_at: datetime,
    alpha_candidate_id: str | None = None,
    strategy_id: str | None = None,
    notes: str | None = None,
) -> None:
    if not recommendation_id.strip():
        raise ValueError("recommendation_id must be a non-empty string")
    if not recommendation_type.strip():
        raise ValueError("recommendation_type must be a non-empty string")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(PortfolioRecommendationRow, recommendation_id) is not None:
            raise DuplicateRecommendationError(
                f"recommendation_id {recommendation_id!r} already exists"
            )
        session.add(
            PortfolioRecommendationRow(
                recommendation_id=recommendation_id,
                portfolio_id=portfolio_id,
                alpha_candidate_id=alpha_candidate_id,
                strategy_id=strategy_id,
                confidence=confidence,
                recommendation_type=recommendation_type,
                priority=priority,
                notes=notes,
                created_at=created_at,
            )
        )


def get_recommendation_row(recommendation_id: str) -> PortfolioRecommendationRow | None:
    with session_scope() as session:
        return session.get(PortfolioRecommendationRow, recommendation_id)


def assemble_recommendation(recommendation_id: str) -> PortfolioRecommendation:
    row = get_recommendation_row(recommendation_id)
    if row is None:
        raise LookupError(f"no recommendation {recommendation_id!r}")
    events = list_events_for_portfolio(row.portfolio_id)

    status: RecommendationStatus = "generated"
    for event in events:
        if event.kind == "REVIEWED" and event.payload.get("recommendation_id") == (
            recommendation_id
        ):
            status = "reviewed"
        if event.kind == "ACCEPTED" and event.payload.get("recommendation_id") == (
            recommendation_id
        ):
            status = "accepted"
        if event.kind == "REJECTED" and event.payload.get("recommendation_id") == (
            recommendation_id
        ):
            status = "rejected"
        if event.kind == "ARCHIVED":
            status = "archived"

    return PortfolioRecommendation(
        recommendation_id=row.recommendation_id,
        portfolio_id=row.portfolio_id,
        alpha_candidate_id=row.alpha_candidate_id,
        strategy_id=row.strategy_id,
        confidence=row.confidence,
        recommendation_type=row.recommendation_type,
        priority=row.priority,
        status=status,
        notes=row.notes,
        created_at=row.created_at,
    )


def list_recommendations_by_portfolio(
    portfolio_id: str,
) -> tuple[PortfolioRecommendation, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(PortfolioRecommendationRow)
                .where(PortfolioRecommendationRow.portfolio_id == portfolio_id)
                .order_by(PortfolioRecommendationRow.created_at)
            )
            .scalars()
            .all()
        )
        recommendation_ids = tuple(row.recommendation_id for row in rows)
    return tuple(
        assemble_recommendation(recommendation_id)
        for recommendation_id in recommendation_ids
    )


def list_recommendations_by_status(
    status: RecommendationStatus,
) -> tuple[PortfolioRecommendation, ...]:
    with session_scope() as session:
        rows = session.execute(select(PortfolioRecommendationRow)).scalars().all()
        recommendation_ids = tuple(row.recommendation_id for row in rows)
    recommendations = tuple(
        assemble_recommendation(recommendation_id)
        for recommendation_id in recommendation_ids
    )
    return tuple(r for r in recommendations if r.status == status)


def list_recommendations_by_strategy(
    strategy_id: str,
) -> tuple[PortfolioRecommendation, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(PortfolioRecommendationRow).where(
                    PortfolioRecommendationRow.strategy_id == strategy_id
                )
            )
            .scalars()
            .all()
        )
        recommendation_ids = tuple(row.recommendation_id for row in rows)
    return tuple(
        assemble_recommendation(recommendation_id)
        for recommendation_id in recommendation_ids
    )


def list_recommendations_by_alpha_candidate(
    alpha_candidate_id: str,
) -> tuple[PortfolioRecommendation, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(PortfolioRecommendationRow).where(
                    PortfolioRecommendationRow.alpha_candidate_id == alpha_candidate_id
                )
            )
            .scalars()
            .all()
        )
        recommendation_ids = tuple(row.recommendation_id for row in rows)
    return tuple(
        assemble_recommendation(recommendation_id)
        for recommendation_id in recommendation_ids
    )


def list_outstanding_reviews() -> tuple[PortfolioRecommendation, ...]:
    """`docs/55` §7: every recommendation still awaiting its first
    review (`generated`, not yet `reviewed`/`accepted`/`rejected`/
    `archived`)."""
    return list_recommendations_by_status("generated")


__all__ = [
    "DuplicatePortfolioError",
    "DuplicatePositionError",
    "DuplicateRecommendationError",
    "Portfolio",
    "PortfolioPosition",
    "PortfolioRecommendation",
    "assemble_portfolio",
    "assemble_position",
    "assemble_recommendation",
    "get_portfolio_row",
    "get_position_row",
    "get_recommendation_row",
    "insert_portfolio",
    "insert_position",
    "insert_recommendation",
    "list_active_portfolios",
    "list_archived_portfolios",
    "list_by_status",
    "list_outstanding_reviews",
    "list_portfolios",
    "list_positions_by_portfolio",
    "list_recommendations_by_alpha_candidate",
    "list_recommendations_by_portfolio",
    "list_recommendations_by_status",
    "list_recommendations_by_strategy",
]
