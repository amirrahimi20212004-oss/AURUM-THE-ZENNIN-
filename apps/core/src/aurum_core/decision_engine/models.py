"""SQLAlchemy models for the `decision_engine` schema (Milestone 38,
ADR-0040). All four tables are append-only --
`aurum_decision_engine` gets SELECT/INSERT only, no UPDATE/DELETE
(docs/02 P-06/P-10). A decision's `status`, an evidence item's `status`,
and a recommendation's `status` are never mutable columns -- always
resolved fresh from `DecisionEventRow` at read time, extending
`research_orchestrator.WorkflowStep`/`portfolio_intelligence
.PortfolioPosition`/`.PortfolioRecommendation`'s "secondary entity
derives status from the parent's shared event log" pattern.
"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, DateTime, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `decision_engine` schema only."""


class DecisionRow(Base):
    """One immutable decision identity. Never updated after insert --
    `notes` is captured once at creation time, mirrors every prior
    module's identical precedent. `status` is not a column here --
    resolved fresh from `DecisionEventRow` (ADR-0040 Decision).
    `overall_confidence`/`evidence_grade` are caller-supplied and never
    recomputed from attached evidence (ADR-0040 Consequences item 5)."""

    __tablename__ = "decisions"
    __table_args__ = {"schema": "decision_engine"}  # noqa: RUF012

    decision_id: Mapped[str] = mapped_column(String, primary_key=True)
    decision_name: Mapped[str] = mapped_column(String, nullable=False)
    decision_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    overall_confidence: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    evidence_grade: Mapped[str] = mapped_column(String, nullable=False)
    notes: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class DecisionEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail -- every
    evaluation start, evidence attachment, recommendation generation/
    review/acceptance/decline, approval, rejection, and archival lives
    here, distinguished only by `kind`. Shared by decision-, evidence-,
    and recommendation-level events (`EVIDENCE_ATTACHED`/`GENERATED`/
    `REVIEWED`/`ACCEPTED`/`DECLINED` each carry the target
    `evidence_id`/`recommendation_id` in their payload). Mirrors every
    other module's `*EventRow` exactly. Nothing is ever deleted -- the
    `aurum_decision_engine` role has no DELETE grant, a DB-enforced
    fact, not merely a convention."""

    __tablename__ = "decision_events"
    __table_args__ = {"schema": "decision_engine"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    decision_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class DecisionEvidenceRow(Base):
    """One immutable evidence identity row. Never updated after insert
    -- `status` is not a column here; it is resolved fresh from the
    parent decision's own `DecisionEventRow` log, fixed at `"attached"`
    for the entity's entire life (no lifecycle diagram this milestone
    -- mirrors `market_universe.MarketRow`'s precedent). `source_
    reference` is opaque, never dereferenced."""

    __tablename__ = "decision_evidence"
    __table_args__ = {"schema": "decision_engine"}  # noqa: RUF012

    evidence_id: Mapped[str] = mapped_column(String, primary_key=True)
    decision_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    source_module: Mapped[str] = mapped_column(String, nullable=False, index=True)
    source_reference: Mapped[str] = mapped_column(String, nullable=False)
    evidence_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    weight: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class DecisionRecommendationRow(Base):
    """One immutable recommendation identity row. Never updated after
    insert -- `status` is not a column here; it is resolved fresh from
    the parent decision's own `DecisionEventRow` log, filtered by
    `recommendation_id`, and additionally swept to `archived` by the
    parent's own portfolio-scoped -- here decision-scoped -- `ARCHIVED`
    event regardless of prior status (ADR-0040 Context/Consequences
    item 4). `portfolio_id`/`alpha_candidate_id`/`strategy_id` are each
    nullable, opaque pointers -- never dereferenced, never validated to
    exist."""

    __tablename__ = "decision_recommendations"
    __table_args__ = {"schema": "decision_engine"}  # noqa: RUF012

    recommendation_id: Mapped[str] = mapped_column(String, primary_key=True)
    decision_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    portfolio_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    alpha_candidate_id: Mapped[str | None] = mapped_column(
        String, nullable=True, index=True
    )
    strategy_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    recommendation: Mapped[str] = mapped_column(String, nullable=False, index=True)
    suggested_allocation: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    notes: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
