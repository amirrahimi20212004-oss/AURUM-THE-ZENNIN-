"""SQLAlchemy models for the edge-lifecycle tables within the
*existing* `research` schema (Milestone 44, ADR-0046) -- **no new
bounded context**: this reuses `aurum_core.research.models.Base`
directly rather than declaring a second declarative base, so this
milestone's tables share the same SQLAlchemy metadata/schema every
other `research` table already lives in (`hypotheses`, `experiments`,
`trades`, `reports`, `holdout_unlocks`). All four tables are
append-only -- the existing `aurum_research` role gets SELECT/INSERT
only, no UPDATE/DELETE (docs/02 P-06/P-10), unchanged from Milestone 3.
"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, DateTime, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from aurum_core.research.models import Base


class EdgeRow(Base):
    """One immutable edge-configuration identity. Never updated after
    insert. `status` is not a column here -- resolved fresh from
    `EdgeEventRow` (ADR-0046 Decision)."""

    __tablename__ = "edges"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    edge_id: Mapped[str] = mapped_column(String, primary_key=True)
    edge_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    regime_context: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class EdgeEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail scoped to
    `edge_id` -- deliberately its own log, exposed publicly as
    `EdgeLifecycleEvent` (satisfies "Retrieve Edge History" directly,
    ADR-0046 Decision)."""

    __tablename__ = "edge_events"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    edge_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class EdgeEvidenceRow(Base):
    """One immutable piece of supporting evidence. Never updated after
    insert. `analysis_reference` is an opaque pointer, never
    dereferenced (ADR-0046 Context)."""

    __tablename__ = "edge_evidence"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    edge_evidence_id: Mapped[str] = mapped_column(String, primary_key=True)
    edge_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    analysis_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    analysis_reference: Mapped[str] = mapped_column(String, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class EdgeHealthRow(Base):
    """One immutable, versioned health snapshot. Never updated after
    insert, no lifecycle diagram of its own."""

    __tablename__ = "edge_health"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    edge_health_id: Mapped[str] = mapped_column(String, primary_key=True)
    edge_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    health_score: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    confidence: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    stability: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    durability: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    regime_consistency: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    supporting_evidence_count: Mapped[int] = mapped_column(Integer, nullable=False)
    last_validation: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
