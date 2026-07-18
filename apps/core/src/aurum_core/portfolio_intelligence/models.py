"""SQLAlchemy models for the `portfolio_intelligence` schema (Milestone
37, ADR-0039). All four tables are append-only --
`aurum_portfolio_intelligence` gets SELECT/INSERT only, no UPDATE/DELETE
(docs/02 P-06/P-10). A portfolio's `status`, a position's `status`, and
a recommendation's `status` are never mutable columns -- always
resolved fresh from `PortfolioEventRow` at read time, extending
`research_orchestrator.WorkflowStep`'s "secondary entity derives status
from the parent's shared event log" pattern to two secondary entities
in the same milestone (ADR-0039 Context).
"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, DateTime, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `portfolio_intelligence` schema
    only."""


class PortfolioRow(Base):
    """One immutable portfolio identity. Never updated after insert --
    `notes` is captured once at creation time, mirrors every prior
    module's identical precedent. `status` is not a column here --
    resolved fresh from `PortfolioEventRow` (ADR-0039 Decision)."""

    __tablename__ = "portfolios"
    __table_args__ = {"schema": "portfolio_intelligence"}  # noqa: RUF012

    portfolio_id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    base_currency: Mapped[str] = mapped_column(String, nullable=False)
    notes: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class PortfolioEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail -- every
    activation, position addition/removal, recommendation generation/
    review/acceptance/rejection, and archival lives here, distinguished
    only by `kind`. Shared by portfolio-, position-, and
    recommendation-level events (`POSITION_ADDED`/`POSITION_REMOVED`/
    `GENERATED`/`REVIEWED`/`ACCEPTED`/`REJECTED` each carry the target
    `position_id`/`recommendation_id` in their payload). Mirrors every
    other module's `*EventRow` exactly. Nothing is ever deleted -- the
    `aurum_portfolio_intelligence` role has no DELETE grant, a
    DB-enforced fact, not merely a convention."""

    __tablename__ = "portfolio_events"
    __table_args__ = {"schema": "portfolio_intelligence"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    portfolio_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class PortfolioPositionRow(Base):
    """One immutable position identity row. Never updated after insert
    -- `status` is not a column here; it is resolved fresh from the
    parent portfolio's own `PortfolioEventRow` log, filtered by
    `position_id` -- the second consecutive milestone with this pattern
    for a secondary entity, after `research_orchestrator.WorkflowStep`
    (ADR-0039 Context/Consequences item 2)."""

    __tablename__ = "portfolio_positions"
    __table_args__ = {"schema": "portfolio_intelligence"}  # noqa: RUF012

    position_id: Mapped[str] = mapped_column(String, primary_key=True)
    portfolio_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    asset_symbol: Mapped[str] = mapped_column(String, nullable=False, index=True)
    position_direction: Mapped[str] = mapped_column(String, nullable=False)
    allocation_percentage: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class PortfolioRecommendationRow(Base):
    """One immutable recommendation identity row. Never updated after
    insert -- `status` is not a column here; it is resolved fresh from
    the parent portfolio's own `PortfolioEventRow` log, filtered by
    `recommendation_id`, and additionally swept to `archived` by the
    parent's own portfolio-scoped `ARCHIVED` event regardless of prior
    status (ADR-0039 Context/Consequences item 3). `alpha_candidate_id`/
    `strategy_id` are both nullable, opaque pointers -- never
    dereferenced, never validated to exist."""

    __tablename__ = "portfolio_recommendations"
    __table_args__ = {"schema": "portfolio_intelligence"}  # noqa: RUF012

    recommendation_id: Mapped[str] = mapped_column(String, primary_key=True)
    portfolio_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    alpha_candidate_id: Mapped[str | None] = mapped_column(
        String, nullable=True, index=True
    )
    strategy_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    confidence: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    recommendation_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    priority: Mapped[int] = mapped_column(Integer, nullable=False)
    notes: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
