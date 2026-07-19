"""SQLAlchemy models for the regime tables within the *existing*
`analytics` schema (Milestone 43, ADR-0045) -- **no new bounded
context**: this reuses `aurum_core.analytics.models.Base` directly
rather than declaring a second declarative base, so Milestone 39's,
Milestone 40's, Milestone 41's, Milestone 42's, and this milestone's
tables all share one SQLAlchemy metadata/schema. All four tables are
append-only -- the existing `aurum_analytics` role gets SELECT/INSERT
only, no UPDATE/DELETE (docs/02 P-06/P-10), unchanged from Milestone
39/40/41/42.
"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, Boolean, DateTime, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from aurum_core.analytics.models import Base


class RegimeAnalysisRow(Base):
    """One immutable regime-configuration identity. Never updated after
    insert. `status` is not a column here -- resolved fresh from
    `RegimeEventRow` (ADR-0045 Decision). A single `dataset_reference`
    -- regime detection classifies one series' own state, not a
    pairwise relationship, unlike every prior `analytics.*` statistical
    subpackage."""

    __tablename__ = "regime_analyses"
    __table_args__ = {"schema": "analytics"}  # noqa: RUF012

    regime_analysis_id: Mapped[str] = mapped_column(String, primary_key=True)
    analysis_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    regime_method: Mapped[str] = mapped_column(String, nullable=False, index=True)
    dataset_reference: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class RegimeEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail scoped to
    `regime_analysis_id` -- deliberately its own log, not a reuse of
    `analysis_events`/`correlation_events`/`cointegration_events`/
    `lead_lag_events` (ADR-0045 Decision)."""

    __tablename__ = "regime_events"
    __table_args__ = {"schema": "analytics"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    regime_analysis_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class RegimeResultRow(Base):
    """One immutable computed-result row. Never updated after insert --
    no status column and no lifecycle diagram this milestone. No
    p-value/confidence-interval columns -- `Confidence` is a closed-form
    distance-from-threshold computation, needing no seeded resampling
    machinery this milestone (ADR-0045 Decision)."""

    __tablename__ = "regime_results"
    __table_args__ = {"schema": "analytics"}  # noqa: RUF012

    regime_result_id: Mapped[str] = mapped_column(String, primary_key=True)
    regime_analysis_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    analysis_method: Mapped[str] = mapped_column(String, nullable=False, index=True)
    regime_classification: Mapped[str] = mapped_column(
        String, nullable=False, index=True
    )
    confidence: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    transition_detected: Mapped[bool] = mapped_column(Boolean, nullable=False)
    transition_strength: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    sample_size: Mapped[int] = mapped_column(Integer, nullable=False)
    analysis_version: Mapped[str] = mapped_column(String, nullable=False)
    execution_reference: Mapped[str] = mapped_column(String, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class RegimeHistoryRow(Base):
    """One immutable supersession-link row. Never updated after insert,
    no lifecycle diagram of its own -- a pure historical fact connecting
    a superseded result to the one that replaced it. Denormalizes both
    sides' own `regime_classification` and `confidence` -- lets "did
    the regime itself change, and by how much" be answered without
    recomputing anything, extending `CointegrationHistoryRow`/
    `LeadLagHistoryRow`'s own precedent (ADR-0045 Context)."""

    __tablename__ = "regime_history"
    __table_args__ = {"schema": "analytics"}  # noqa: RUF012

    history_id: Mapped[str] = mapped_column(String, primary_key=True)
    regime_analysis_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    previous_result_id: Mapped[str] = mapped_column(String, nullable=False)
    new_result_id: Mapped[str] = mapped_column(String, nullable=False)
    previous_regime_classification: Mapped[str] = mapped_column(String, nullable=False)
    new_regime_classification: Mapped[str] = mapped_column(String, nullable=False)
    previous_confidence: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    new_confidence: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    superseded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
