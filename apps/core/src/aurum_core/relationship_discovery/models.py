"""SQLAlchemy models for the `relationship_discovery` schema (Milestone
27, ADR-0029). Both tables are append-only -- `aurum_relationship_
discovery` gets SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/
P-10). A relationship's current status/strength_score/stability_score/
confidence_score/validation_count/failure_count/last_validation_at are
never mutable columns -- always resolved fresh from
`RelationshipEventRow` at read time, mirroring
`research_scheduler`/`discovery`/`challenger`/`portfolio`'s identical
"current = latest event" discipline.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `relationship_discovery` schema only."""


class RelationshipRow(Base):
    """One immutable relationship identity. Never updated after insert
    -- `notes` is captured once at discovery time (ADR-0029
    Consequences item 2: no update-notes operation exists this
    milestone)."""

    __tablename__ = "relationships"
    __table_args__ = {"schema": "relationship_discovery"}  # noqa: RUF012

    relationship_id: Mapped[str] = mapped_column(String, primary_key=True)
    asset_a: Mapped[str] = mapped_column(String, nullable=False, index=True)
    asset_b: Mapped[str] = mapped_column(String, nullable=False, index=True)
    relationship_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    discovered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    notes: Mapped[str | None] = mapped_column(String, nullable=True)


class RelationshipEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail -- every
    validation, activation, weakening, decay, and retirement lives
    here, distinguished only by `kind`. Mirrors
    `research_scheduler.ResearchSchedulerEventRow`/
    `discovery.DiscoveryEventRow`/`challenger.ChallengerEventRow`/
    `portfolio.PortfolioEventRow` exactly. Nothing is ever deleted --
    the `aurum_relationship_discovery` role has no DELETE grant, a
    DB-enforced fact, not merely a convention."""

    __tablename__ = "relationship_events"
    __table_args__ = {"schema": "relationship_discovery"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    relationship_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
