"""SQLAlchemy models for the `market_universe` schema (Milestone 32,
ADR-0034). All four tables are append-only -- `aurum_market_universe`
gets SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/P-10). A
market's `status`, and a relationship's `status`/`confidence_score`/
`stability_score`/`half_life`/`evidence_references`/`last_validated_at`,
are never mutable columns -- always resolved fresh from the matching
`*EventRow` at read time, mirroring every other module's identical
"current = latest event" discipline.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `market_universe` schema only."""


class MarketRow(Base):
    """One immutable market identity. Never updated after insert --
    `status` is deliberately not a column here; it is resolved fresh
    from `MarketEventRow` (ADR-0034 Decision), even though no
    transition operation exists this milestone."""

    __tablename__ = "markets"
    __table_args__ = {"schema": "market_universe"}  # noqa: RUF012

    market_id: Mapped[str] = mapped_column(String, primary_key=True)
    symbol: Mapped[str] = mapped_column(String, nullable=False, unique=True, index=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    asset_class: Mapped[str] = mapped_column(String, nullable=False, index=True)
    exchange: Mapped[str] = mapped_column(String, nullable=False, index=True)
    currency: Mapped[str] = mapped_column(String, nullable=False, index=True)
    country: Mapped[str] = mapped_column(String, nullable=False)
    sector: Mapped[str | None] = mapped_column(String, nullable=True)
    industry: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class MarketEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail for
    markets. Currently only ever holds a single `REGISTERED` row per
    market, kept as a table (rather than folded into `MarketRow`) for
    the same "reconstruct from the event log" discipline every other
    entity in this arc follows (ADR-0034 Context)."""

    __tablename__ = "market_events"
    __table_args__ = {"schema": "market_universe"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    market_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class RelationshipRow(Base):
    """One immutable relationship identity. Never updated after insert
    -- `notes` is captured once at discovery time (mirrors
    `relationship_discovery.RelationshipRow`'s identical precedent: no
    update-notes operation exists this milestone)."""

    __tablename__ = "relationships"
    __table_args__ = {"schema": "market_universe"}  # noqa: RUF012

    relationship_id: Mapped[str] = mapped_column(String, primary_key=True)
    market_a_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    market_b_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    relationship_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    discovered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    notes: Mapped[str | None] = mapped_column(String, nullable=True)


class RelationshipEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail -- every
    validation, activation, weakening, decay, evidence attachment,
    review, and retirement lives here, distinguished only by `kind`.
    Mirrors `relationship_discovery.RelationshipEventRow` exactly.
    Nothing is ever deleted -- the `aurum_market_universe` role has no
    DELETE grant, a DB-enforced fact, not merely a convention."""

    __tablename__ = "relationship_events"
    __table_args__ = {"schema": "market_universe"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    relationship_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
