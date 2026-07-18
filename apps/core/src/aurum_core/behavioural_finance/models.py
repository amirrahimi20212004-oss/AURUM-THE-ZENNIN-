"""SQLAlchemy models for the `behavioural_finance` schema (Milestone
31, ADR-0033). Both tables are append-only -- `aurum_behavioural_
finance` gets SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/
P-10). An observation's current status/confidence_score/
evidence_references/last_review_at are never mutable columns -- always
resolved fresh from `ObservationEventRow` at read time, mirroring
every other module's identical "current = latest event" discipline.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `behavioural_finance` schema only."""


class ObservationRow(Base):
    """One immutable observation identity. Never updated after insert
    -- `related_assets`/`related_relationships`/`related_hypotheses`
    are captured once at creation time (ADR-0033 Decision: "store
    references only")."""

    __tablename__ = "observations"
    __table_args__ = {"schema": "behavioural_finance"}  # noqa: RUF012

    observation_id: Mapped[str] = mapped_column(String, primary_key=True)
    observation_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    description: Mapped[str] = mapped_column(String, nullable=False)
    related_assets: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    market_regime: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    related_relationships: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    related_hypotheses: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    notes: Mapped[str | None] = mapped_column(String, nullable=True)


class ObservationEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail -- every
    review, acceptance, rejection, evidence association, and archival
    lives here, distinguished only by `kind`. Mirrors every other
    module's `*EventRow` exactly. Nothing is ever deleted -- the
    `aurum_behavioural_finance` role has no DELETE grant, a
    DB-enforced fact, not merely a convention."""

    __tablename__ = "observation_events"
    __table_args__ = {"schema": "behavioural_finance"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    observation_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
