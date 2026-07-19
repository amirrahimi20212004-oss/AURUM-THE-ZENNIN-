"""SQLAlchemy models for the lead/lag tables within the *existing*
`analytics` schema (Milestone 42, ADR-0044) -- **no new bounded
context**: this reuses `aurum_core.analytics.models.Base` directly
rather than declaring a second declarative base, so Milestone 39's,
Milestone 40's, Milestone 41's, and this milestone's tables all share
one SQLAlchemy metadata/schema. All four tables are append-only -- the
existing `aurum_analytics` role gets SELECT/INSERT only, no
UPDATE/DELETE (docs/02 P-06/P-10), unchanged from Milestone 39/40/41.
"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, DateTime, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from aurum_core.analytics.models import Base


class LeadLagAnalysisRow(Base):
    """One immutable lead/lag-configuration identity. Never updated
    after insert. `status` is not a column here -- resolved fresh from
    `LeadLagEventRow` (ADR-0044 Decision). Both dataset references are
    required -- lead/lag always needs two series, unlike `analytics
    .cointegration`'s optional second reference."""

    __tablename__ = "lead_lag_analyses"
    __table_args__ = {"schema": "analytics"}  # noqa: RUF012

    lead_lag_analysis_id: Mapped[str] = mapped_column(String, primary_key=True)
    analysis_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    lead_lag_method: Mapped[str] = mapped_column(String, nullable=False, index=True)
    dataset_reference_a: Mapped[str] = mapped_column(String, nullable=False)
    dataset_reference_b: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class LeadLagEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail scoped to
    `lead_lag_analysis_id` -- deliberately its own log, not a reuse of
    `analysis_events`/`correlation_events`/`cointegration_events`
    (ADR-0044 Decision)."""

    __tablename__ = "lead_lag_events"
    __table_args__ = {"schema": "analytics"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    lead_lag_analysis_id: Mapped[str] = mapped_column(
        String, nullable=False, index=True
    )
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class LeadLagResultRow(Base):
    """One immutable computed-result row. Never updated after insert --
    no status column and no lifecycle diagram this milestone. The
    confidence interval columns are always populated -- every method
    produces a well-defined correlation-at-best-lag with a CI, unlike
    `analytics.cointegration`'s method-dependent nullability."""

    __tablename__ = "lead_lag_results"
    __table_args__ = {"schema": "analytics"}  # noqa: RUF012

    lead_lag_result_id: Mapped[str] = mapped_column(String, primary_key=True)
    lead_lag_analysis_id: Mapped[str] = mapped_column(
        String, nullable=False, index=True
    )
    analysis_method: Mapped[str] = mapped_column(String, nullable=False, index=True)
    lead_asset: Mapped[str] = mapped_column(String, nullable=False)
    lag_asset: Mapped[str] = mapped_column(String, nullable=False)
    best_lag: Mapped[int] = mapped_column(Integer, nullable=False)
    correlation_at_best_lag: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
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


class LeadLagHistoryRow(Base):
    """One immutable supersession-link row. Never updated after insert,
    no lifecycle diagram of its own -- a pure historical fact connecting
    a superseded result to the one that replaced it. Denormalizes both
    sides' own `best_lag` and `correlation_at_best_lag` -- lets "did the
    detected lead/lag relationship itself change" be answered without
    recomputing anything, extending `CointegrationHistoryRow`'s own
    precedent (ADR-0044 Context)."""

    __tablename__ = "lead_lag_history"
    __table_args__ = {"schema": "analytics"}  # noqa: RUF012

    history_id: Mapped[str] = mapped_column(String, primary_key=True)
    lead_lag_analysis_id: Mapped[str] = mapped_column(
        String, nullable=False, index=True
    )
    previous_result_id: Mapped[str] = mapped_column(String, nullable=False)
    new_result_id: Mapped[str] = mapped_column(String, nullable=False)
    previous_best_lag: Mapped[int] = mapped_column(Integer, nullable=False)
    new_best_lag: Mapped[int] = mapped_column(Integer, nullable=False)
    previous_correlation_at_best_lag: Mapped[Decimal] = mapped_column(
        Numeric, nullable=False
    )
    new_correlation_at_best_lag: Mapped[Decimal] = mapped_column(
        Numeric, nullable=False
    )
    superseded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
