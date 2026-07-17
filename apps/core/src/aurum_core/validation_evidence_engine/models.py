"""SQLAlchemy models for the `validation_evidence_engine` schema
(Milestone 29, ADR-0031). Both tables are append-only --
`aurum_validation_evidence_engine` gets SELECT/INSERT only, no
UPDATE/DELETE (docs/02 P-06/P-10). A validation's current
status/reviewer/evidence_grade/confidence_score/statistical_score/
robustness_score/sample_size/validation_timestamp are never mutable
columns -- always resolved fresh from `ValidationEventRow` at read
time, mirroring `hypothesis_engine`/`relationship_discovery`/
`research_scheduler`/`discovery`/`challenger`/`portfolio`'s identical
"current = latest event" discipline.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `validation_evidence_engine`
    schema only."""


class ValidationRow(Base):
    """One immutable validation identity. Never updated after insert
    -- `related_hypothesis_id` is captured once at creation time
    (ADR-0031 Decision: "store references only")."""

    __tablename__ = "validations"
    __table_args__ = {"schema": "validation_evidence_engine"}  # noqa: RUF012

    validation_id: Mapped[str] = mapped_column(String, primary_key=True)
    related_hypothesis_id: Mapped[str] = mapped_column(
        String, nullable=False, index=True
    )
    validation_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    notes: Mapped[str | None] = mapped_column(String, nullable=True)


class ValidationEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail -- every
    start, pass, fail, rejection, evidence grading, and archival lives
    here, distinguished only by `kind`. Mirrors
    `hypothesis_engine.HypothesisEventRow`/`relationship_discovery.
    RelationshipEventRow`/`research_scheduler.
    ResearchSchedulerEventRow` exactly. Nothing is ever deleted -- the
    `aurum_validation_evidence_engine` role has no DELETE grant, a
    DB-enforced fact, not merely a convention."""

    __tablename__ = "validation_events"
    __table_args__ = {"schema": "validation_evidence_engine"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    validation_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
