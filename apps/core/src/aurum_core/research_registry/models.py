"""SQLAlchemy models for the `research_registry` schema (Milestone 33,
ADR-0035). All three tables are append-only -- `aurum_research_registry`
gets SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/P-10). An
experiment's `status`/`started_at`/`completed_at`/`evidence_references`
are never mutable columns -- always resolved fresh from
`ExperimentEventRow` at read time, mirroring every other module's
identical "current = latest event" discipline. `ExperimentResultRow` is
a single immutable fact with no companion event table -- a first for
this arc (ADR-0035 Context).
"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, DateTime, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `research_registry` schema only."""


class ExperimentRow(Base):
    """One immutable experiment identity. Never updated after insert --
    `notes` is captured once at creation time, mirrors every prior
    module's identical precedent. `created_at` is an ADR-added
    structural field (not in the instruction's literal field list);
    `started_at`/`completed_at` are not columns here -- resolved fresh
    from `ExperimentEventRow` (ADR-0035 Decision)."""

    __tablename__ = "experiments"
    __table_args__ = {"schema": "research_registry"}  # noqa: RUF012

    experiment_id: Mapped[str] = mapped_column(String, primary_key=True)
    experiment_name: Mapped[str] = mapped_column(String, nullable=False)
    experiment_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    source_module: Mapped[str] = mapped_column(String, nullable=False, index=True)
    related_hypothesis: Mapped[str | None] = mapped_column(
        String, nullable=True, index=True
    )
    related_relationship: Mapped[str | None] = mapped_column(
        String, nullable=True, index=True
    )
    related_strategy: Mapped[str | None] = mapped_column(String, nullable=True)
    dataset_reference: Mapped[str | None] = mapped_column(String, nullable=True)
    parameter_reference: Mapped[str | None] = mapped_column(String, nullable=True)
    notes: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ExperimentEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail -- every
    start, completion, result recording, evidence attachment, review,
    approval, rejection, and archival lives here, distinguished only by
    `kind`. Mirrors every other module's `*EventRow` exactly. Nothing is
    ever deleted -- the `aurum_research_registry` role has no DELETE
    grant, a DB-enforced fact, not merely a convention -- so a rejected
    or archived experiment remains permanent institutional memory
    (ADR-0035 Context)."""

    __tablename__ = "experiment_events"
    __table_args__ = {"schema": "research_registry"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    experiment_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ExperimentResultRow(Base):
    """One immutable result fact -- no lifecycle, no companion event
    table (ADR-0035 Context/Consequences item 2). Multiple results per
    `experiment_id` are legal; `evidence_references` is a fixed
    snapshot captured once at `record_result` time, never revised."""

    __tablename__ = "experiment_results"
    __table_args__ = {"schema": "research_registry"}  # noqa: RUF012

    result_id: Mapped[str] = mapped_column(String, primary_key=True)
    experiment_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    outcome: Mapped[str] = mapped_column(String, nullable=False)
    confidence: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    validation_status: Mapped[str] = mapped_column(String, nullable=False)
    summary: Mapped[str] = mapped_column(String, nullable=False)
    evidence_references: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
