"""SQLAlchemy models for the cointegration tables within the *existing*
`analytics` schema (Milestone 41, ADR-0043) -- **no new bounded
context**: this reuses `aurum_core.analytics.models.Base` directly
rather than declaring a second declarative base, so Milestone 39's,
Milestone 40's, and this milestone's tables all share one SQLAlchemy
metadata/schema. All four tables are append-only -- the existing
`aurum_analytics` role gets SELECT/INSERT only, no UPDATE/DELETE
(docs/02 P-06/P-10), unchanged from Milestone 39/40.
"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, Boolean, DateTime, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from aurum_core.analytics.models import Base


class CointegrationAnalysisRow(Base):
    """One immutable cointegration-configuration identity. Never updated
    after insert. `status` is not a column here -- resolved fresh from
    `CointegrationEventRow` (ADR-0043 Decision). `dataset_reference_b`
    is nullable -- absent for `residual_stationarity`, which takes one
    series."""

    __tablename__ = "cointegration_analyses"
    __table_args__ = {"schema": "analytics"}  # noqa: RUF012

    cointegration_analysis_id: Mapped[str] = mapped_column(String, primary_key=True)
    analysis_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    cointegration_method: Mapped[str] = mapped_column(
        String, nullable=False, index=True
    )
    dataset_reference_a: Mapped[str] = mapped_column(String, nullable=False)
    dataset_reference_b: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class CointegrationEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail scoped to
    `cointegration_analysis_id` -- deliberately its own log, not a reuse
    of `analysis_events`/`correlation_events` (ADR-0043 Decision)."""

    __tablename__ = "cointegration_events"
    __table_args__ = {"schema": "analytics"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    cointegration_analysis_id: Mapped[str] = mapped_column(
        String, nullable=False, index=True
    )
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class CointegrationResultRow(Base):
    """One immutable computed-result row. Never updated after insert --
    no status column and no lifecycle diagram this milestone. Confidence
    interval columns are nullable -- populated only for `engle_granger`
    (ADR-0043 Decision)."""

    __tablename__ = "cointegration_results"
    __table_args__ = {"schema": "analytics"}  # noqa: RUF012

    cointegration_result_id: Mapped[str] = mapped_column(String, primary_key=True)
    cointegration_analysis_id: Mapped[str] = mapped_column(
        String, nullable=False, index=True
    )
    test_method: Mapped[str] = mapped_column(String, nullable=False, index=True)
    test_statistic: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    p_value: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    critical_value_1pct: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    critical_value_5pct: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    critical_value_10pct: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    cointegration_detected: Mapped[bool] = mapped_column(Boolean, nullable=False)
    confidence_interval_lower: Mapped[Decimal | None] = mapped_column(
        Numeric, nullable=True
    )
    confidence_interval_upper: Mapped[Decimal | None] = mapped_column(
        Numeric, nullable=True
    )
    confidence_level: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    sample_size: Mapped[int] = mapped_column(Integer, nullable=False)
    analysis_version: Mapped[str] = mapped_column(String, nullable=False)
    execution_reference: Mapped[str] = mapped_column(String, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class CointegrationHistoryRow(Base):
    """One immutable supersession-link row. Never updated after insert,
    no lifecycle diagram of its own -- a pure historical fact connecting
    a superseded result to the one that replaced it. Denormalizes both
    sides' own `cointegration_detected` boolean, not just the numeric
    statistic delta -- lets "did the verdict flip" be answered without
    recomputing anything, a genuine extension beyond
    `CorrelationHistoryRow`'s own shape (ADR-0043 Context)."""

    __tablename__ = "cointegration_history"
    __table_args__ = {"schema": "analytics"}  # noqa: RUF012

    history_id: Mapped[str] = mapped_column(String, primary_key=True)
    cointegration_analysis_id: Mapped[str] = mapped_column(
        String, nullable=False, index=True
    )
    previous_result_id: Mapped[str] = mapped_column(String, nullable=False)
    new_result_id: Mapped[str] = mapped_column(String, nullable=False)
    previous_test_statistic: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    new_test_statistic: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    previous_cointegration_detected: Mapped[bool] = mapped_column(
        Boolean, nullable=False
    )
    new_cointegration_detected: Mapped[bool] = mapped_column(Boolean, nullable=False)
    superseded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
