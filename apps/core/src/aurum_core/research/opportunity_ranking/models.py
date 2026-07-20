"""SQLAlchemy models for the opportunity-ranking tables within the
*existing* `research` schema (Milestone 45, ADR-0047) -- **no new
bounded context**: this reuses `aurum_core.research.models.Base`
directly, the same declarative base `edge_lifecycle`'s own tables
already share. All five tables are append-only -- the existing
`aurum_research` role gets SELECT/INSERT only, no UPDATE/DELETE (docs/02
P-06/P-10), unchanged from Milestone 3.

`components`/`weights` are `JSONB`, storing `dict[str, str]` at the row
level (`Decimal` converted to `str` before insert, back to `Decimal` at
assembly) -- the same Decimal-as-string-in-JSONB convention every event
`payload` in this codebase already uses.
"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, DateTime, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from aurum_core.research.models import Base


class OpportunityRow(Base):
    """One immutable opportunity-registration identity. Never updated
    after insert. `status` is not a column here -- resolved fresh from
    `OpportunityEventRow` (ADR-0047 Decision)."""

    __tablename__ = "opportunities"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    opportunity_id: Mapped[str] = mapped_column(String, primary_key=True)
    edge_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    regime_context: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class OpportunityEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail scoped to
    `opportunity_id` -- deliberately its own log, mirrors `edge_events`."""

    __tablename__ = "opportunity_events"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    opportunity_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class OpportunityScoreRow(Base):
    """One immutable weighted-score computation, exactly one per
    opportunity. Never updated after insert."""

    __tablename__ = "opportunity_scores"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    opportunity_score_id: Mapped[str] = mapped_column(String, primary_key=True)
    opportunity_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    components: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    weights: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    overall_score: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class OpportunityRankingRow(Base):
    """One immutable per-ranking-pass snapshot row. Never updated after
    insert -- a fresh row is written every pass an opportunity is
    included in, never mutated in place (ADR-0047 Decision)."""

    __tablename__ = "opportunity_rankings"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    opportunity_ranking_id: Mapped[str] = mapped_column(String, primary_key=True)
    opportunity_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    edge_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    overall_score: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    confidence: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    ranking_version: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    evaluation_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class OpportunityRankingHistoryRow(Base):
    """One immutable rank/score-delta row, written from an opportunity's
    second ranking pass onward. Never updated after insert."""

    __tablename__ = "opportunity_ranking_history"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    opportunity_ranking_history_id: Mapped[str] = mapped_column(
        String, primary_key=True
    )
    opportunity_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    previous_opportunity_ranking_id: Mapped[str] = mapped_column(String, nullable=False)
    new_opportunity_ranking_id: Mapped[str] = mapped_column(String, nullable=False)
    previous_rank: Mapped[int] = mapped_column(Integer, nullable=False)
    new_rank: Mapped[int] = mapped_column(Integer, nullable=False)
    previous_overall_score: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    new_overall_score: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    new_ranking_version: Mapped[int] = mapped_column(
        Integer, nullable=False, index=True
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
