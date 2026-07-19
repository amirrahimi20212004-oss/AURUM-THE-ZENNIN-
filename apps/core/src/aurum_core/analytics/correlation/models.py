"""SQLAlchemy models for the correlation tables within the *existing*
`analytics` schema (Milestone 40, ADR-0042) -- **no new bounded
context**: this reuses `aurum_core.analytics.models.Base` directly
rather than declaring a second declarative base, so both Milestone 39's
and this milestone's tables share one SQLAlchemy metadata/schema. All
four tables are append-only -- the existing `aurum_analytics` role gets
SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/P-10), unchanged from
Milestone 39.
"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, DateTime, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from aurum_core.analytics.models import Base


class CorrelationAnalysisRow(Base):
    """One immutable correlation-configuration identity. Never updated
    after insert. `status` is not a column here -- resolved fresh from
    `CorrelationEventRow` (ADR-0042 Decision)."""

    __tablename__ = "correlation_analyses"
    __table_args__ = {"schema": "analytics"}  # noqa: RUF012

    correlation_analysis_id: Mapped[str] = mapped_column(String, primary_key=True)
    analysis_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    correlation_method: Mapped[str] = mapped_column(String, nullable=False, index=True)
    dataset_reference_a: Mapped[str] = mapped_column(String, nullable=False)
    dataset_reference_b: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class CorrelationEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail scoped to
    `correlation_analysis_id` -- deliberately its own log, not a reuse
    of `analytics.models.AnalysisEventRow` (ADR-0042 Context/
    Consequences item 4)."""

    __tablename__ = "correlation_events"
    __table_args__ = {"schema": "analytics"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    correlation_analysis_id: Mapped[str] = mapped_column(
        String, nullable=False, index=True
    )
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class CorrelationResultRow(Base):
    """One immutable computed-result row. Never updated after insert --
    no status column and no lifecycle diagram this milestone (the
    instruction's own Outputs list names no such field -- mirrors
    `decision_engine.DecisionEvidenceRow`'s "no lifecycle diagram"
    precedent, but without inventing an unrequested status field this
    time)."""

    __tablename__ = "correlation_results"
    __table_args__ = {"schema": "analytics"}  # noqa: RUF012

    correlation_result_id: Mapped[str] = mapped_column(String, primary_key=True)
    correlation_analysis_id: Mapped[str] = mapped_column(
        String, nullable=False, index=True
    )
    correlation_method: Mapped[str] = mapped_column(String, nullable=False, index=True)
    correlation_coefficient: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    p_value: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    sample_size: Mapped[int] = mapped_column(Integer, nullable=False)
    confidence_interval_lower: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    confidence_interval_upper: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    confidence_level: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    analysis_version: Mapped[str] = mapped_column(String, nullable=False)
    execution_reference: Mapped[str] = mapped_column(String, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class CorrelationHistoryRow(Base):
    """One immutable supersession-link row. Never updated after insert,
    no lifecycle diagram of its own -- a pure historical fact connecting
    a superseded result to the one that replaced it (ADR-0042 Context)."""

    __tablename__ = "correlation_history"
    __table_args__ = {"schema": "analytics"}  # noqa: RUF012

    history_id: Mapped[str] = mapped_column(String, primary_key=True)
    correlation_analysis_id: Mapped[str] = mapped_column(
        String, nullable=False, index=True
    )
    previous_result_id: Mapped[str] = mapped_column(String, nullable=False)
    new_result_id: Mapped[str] = mapped_column(String, nullable=False)
    previous_coefficient: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    new_coefficient: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    superseded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
