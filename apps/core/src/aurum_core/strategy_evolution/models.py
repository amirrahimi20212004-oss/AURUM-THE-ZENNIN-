"""SQLAlchemy models for the `strategy_evolution` schema (Milestone 34,
ADR-0036). All four tables are append-only -- `aurum_strategy_evolution`
gets SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/P-10). A
strategy's `status`/`evidence_references` are never mutable columns --
always resolved fresh from `StrategyEventRow` at read time, mirroring
every other module's identical "current = latest event" discipline.
`StrategyRevisionRow`/`StrategyEvaluationRow` are single immutable
facts with no companion event tables -- doubling the pattern
`research_registry.ExperimentResultRow` first established (ADR-0035
Context).
"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, DateTime, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `strategy_evolution` schema only."""


class StrategyRow(Base):
    """One immutable strategy identity. Never updated after insert --
    `notes` is captured once at creation time, mirrors every prior
    module's identical precedent. `status`/`evidence_references` are
    not columns here -- resolved fresh from `StrategyEventRow`
    (ADR-0036 Decision)."""

    __tablename__ = "strategies"
    __table_args__ = {"schema": "strategy_evolution"}  # noqa: RUF012

    strategy_id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    version: Mapped[str] = mapped_column(String, nullable=False)
    parent_strategy_id: Mapped[str | None] = mapped_column(
        String, nullable=True, index=True
    )
    source_hypothesis: Mapped[str | None] = mapped_column(
        String, nullable=True, index=True
    )
    source_relationship: Mapped[str | None] = mapped_column(
        String, nullable=True, index=True
    )
    experiment_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    notes: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class StrategyEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail -- every
    revision, submission, validation, promotion, rejection, evidence
    attachment, and archival lives here, distinguished only by `kind`.
    Mirrors every other module's `*EventRow` exactly. Nothing is ever
    deleted -- the `aurum_strategy_evolution` role has no DELETE grant,
    a DB-enforced fact, not merely a convention -- so a rejected or
    archived strategy remains permanently recorded (ADR-0036
    Context)."""

    __tablename__ = "strategy_events"
    __table_args__ = {"schema": "strategy_evolution"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    strategy_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class StrategyRevisionRow(Base):
    """One immutable revision fact -- no lifecycle, no companion event
    table (ADR-0036 Context/Consequences item 2). `revision_number` is
    always module-computed, never caller-supplied."""

    __tablename__ = "strategy_revisions"
    __table_args__ = {"schema": "strategy_evolution"}  # noqa: RUF012

    revision_id: Mapped[str] = mapped_column(String, primary_key=True)
    strategy_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    revision_number: Mapped[int] = mapped_column(BigInteger, nullable=False)
    reason: Mapped[str] = mapped_column(String, nullable=False)
    parameter_reference: Mapped[str | None] = mapped_column(String, nullable=True)
    dataset_reference: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class StrategyEvaluationRow(Base):
    """One immutable evaluation fact -- no lifecycle, no companion
    event table (ADR-0036 Context/Consequences item 2). Multiple
    evaluations per `strategy_id` are legal."""

    __tablename__ = "strategy_evaluations"
    __table_args__ = {"schema": "strategy_evolution"}  # noqa: RUF012

    evaluation_id: Mapped[str] = mapped_column(String, primary_key=True)
    strategy_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    validation_reference: Mapped[str | None] = mapped_column(String, nullable=True)
    monte_carlo_reference: Mapped[str | None] = mapped_column(String, nullable=True)
    behavioural_reference: Mapped[str | None] = mapped_column(String, nullable=True)
    result: Mapped[str] = mapped_column(String, nullable=False)
    confidence: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    summary: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
