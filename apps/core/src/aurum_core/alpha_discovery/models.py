"""SQLAlchemy models for the `alpha_discovery` schema (Milestone 35,
ADR-0037). All four tables are append-only -- `aurum_alpha_discovery`
gets SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/P-10). A
candidate's `status`/`confidence_score`/`validated_at` are never
mutable columns -- always resolved fresh from `AlphaCandidateEventRow`
at read time, mirroring every other module's identical "current =
latest event" discipline. `AlphaEvidenceRow` is a genuine, separately-
persisted entity (not an event payload) -- a first for this arc
(ADR-0037 Context). `AlphaAssessmentRow` mirrors `strategy_evolution.
StrategyEvaluationRow`'s identical "no lifecycle" shape.
"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, DateTime, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `alpha_discovery` schema only."""


class AlphaCandidateRow(Base):
    """One immutable alpha candidate identity. Never updated after
    insert -- `notes` is captured once at creation time, mirrors every
    prior module's identical precedent. `status`/`confidence_score`/
    `validated_at` are not columns here -- resolved fresh from
    `AlphaCandidateEventRow` (ADR-0037 Decision)."""

    __tablename__ = "alpha_candidates"
    __table_args__ = {"schema": "alpha_discovery"}  # noqa: RUF012

    alpha_candidate_id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    source_strategy: Mapped[str | None] = mapped_column(
        String, nullable=True, index=True
    )
    source_hypothesis: Mapped[str | None] = mapped_column(
        String, nullable=True, index=True
    )
    source_relationship: Mapped[str | None] = mapped_column(
        String, nullable=True, index=True
    )
    experiment_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    signal_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    notes: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class AlphaCandidateEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail -- every
    review, submission, validation, approval, rejection, assessment
    bookkeeping mark, evidence bookkeeping mark, and archival lives
    here, distinguished only by `kind`. Mirrors every other module's
    `*EventRow` exactly. Nothing is ever deleted -- the
    `aurum_alpha_discovery` role has no DELETE grant, a DB-enforced
    fact, not merely a convention -- so a rejected or archived
    candidate remains permanently recorded (ADR-0037 Context)."""

    __tablename__ = "alpha_candidate_events"
    __table_args__ = {"schema": "alpha_discovery"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    alpha_candidate_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class AlphaEvidenceRow(Base):
    """One immutable evidence fact -- a genuine, separately-persisted
    entity, not an event payload (ADR-0037 Context/Consequences item
    2). No lifecycle, no companion event table. Multiple evidence rows
    per candidate are expected."""

    __tablename__ = "alpha_evidence"
    __table_args__ = {"schema": "alpha_discovery"}  # noqa: RUF012

    evidence_id: Mapped[str] = mapped_column(String, primary_key=True)
    alpha_candidate_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    evidence_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    reference: Mapped[str] = mapped_column(String, nullable=False)
    summary: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class AlphaAssessmentRow(Base):
    """One immutable assessment fact -- no lifecycle, no companion
    event table (mirrors `strategy_evolution.StrategyEvaluationRow`'s
    identical shape). Multiple assessments per `alpha_candidate_id`
    are legal."""

    __tablename__ = "alpha_assessments"
    __table_args__ = {"schema": "alpha_discovery"}  # noqa: RUF012

    assessment_id: Mapped[str] = mapped_column(String, primary_key=True)
    alpha_candidate_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    validation_reference: Mapped[str | None] = mapped_column(String, nullable=True)
    monte_carlo_reference: Mapped[str | None] = mapped_column(String, nullable=True)
    behavioural_reference: Mapped[str | None] = mapped_column(String, nullable=True)
    assessment_result: Mapped[str] = mapped_column(String, nullable=False)
    confidence: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    summary: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
