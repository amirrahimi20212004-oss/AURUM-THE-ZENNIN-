"""SQLAlchemy models for the `hypothesis_engine` schema (Milestone 28,
ADR-0030). Both tables are append-only -- `aurum_hypothesis_engine`
gets SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/P-10). A
hypothesis's current status/evidence_references/confidence_score/
priority_score/validation_count/failure_count/last_review_at are never
mutable columns -- always resolved fresh from `HypothesisEventRow` at
read time, mirroring `relationship_discovery`/`research_scheduler`/
`discovery`/`challenger`/`portfolio`'s identical "current = latest
event" discipline.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `hypothesis_engine` schema only."""


class HypothesisRow(Base):
    """One immutable hypothesis identity. Never updated after insert --
    `related_assets`/`related_relationships` are captured once at
    creation time (ADR-0030 Decision: "store references only")."""

    __tablename__ = "hypotheses"
    __table_args__ = {"schema": "hypothesis_engine"}  # noqa: RUF012

    hypothesis_id: Mapped[str] = mapped_column(String, primary_key=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str] = mapped_column(String, nullable=False)
    research_domain: Mapped[str] = mapped_column(String, nullable=False, index=True)
    origin: Mapped[str] = mapped_column(String, nullable=False, index=True)
    related_assets: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    related_relationships: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    notes: Mapped[str | None] = mapped_column(String, nullable=True)


class HypothesisEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail -- every
    acceptance, validation, confirmation, rejection, archival, evidence
    association, and priority assignment lives here, distinguished only
    by `kind`. Mirrors `relationship_discovery.RelationshipEventRow`/
    `research_scheduler.ResearchSchedulerEventRow` exactly. Nothing is
    ever deleted -- the `aurum_hypothesis_engine` role has no DELETE
    grant, a DB-enforced fact, not merely a convention."""

    __tablename__ = "hypothesis_events"
    __table_args__ = {"schema": "hypothesis_engine"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    hypothesis_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
