"""SQLAlchemy models for the `research_scheduler` schema (Milestone 26,
ADR-0028). Both tables are append-only -- `aurum_research_scheduler`
gets SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/P-10). A job's
current status/retry_count/scheduled_execution_time/execution_duration/
result_summary/failure_reason are never mutable columns -- always
resolved fresh from `ResearchSchedulerEventRow` at read time, mirroring
`discovery`/`challenger`/`portfolio`'s identical "current = latest
event" discipline.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `research_scheduler` schema only."""


class ResearchJobRow(Base):
    """One immutable research-job definition. Never updated after
    insert -- `manual_priority` is stored as `String` (a serialised
    `Decimal`), mirroring `research.trades.TradeRow`'s own precedent for
    exact-`Decimal` fields."""

    __tablename__ = "research_jobs"
    __table_args__ = {"schema": "research_scheduler"}  # noqa: RUF012

    job_id: Mapped[str] = mapped_column(String, primary_key=True)
    research_domain: Mapped[str] = mapped_column(String, nullable=False, index=True)
    manual_priority: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    dependencies: Mapped[list[str]] = mapped_column(JSONB, nullable=False)


class ResearchSchedulerEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail -- every
    status transition, retry, and reprioritisation lives here,
    distinguished only by `kind`. Mirrors `discovery.DiscoveryEventRow`/
    `challenger.ChallengerEventRow`/`portfolio.PortfolioEventRow`
    exactly. Nothing is ever deleted -- the `aurum_research_scheduler`
    role has no DELETE grant, a DB-enforced fact, not merely a
    convention."""

    __tablename__ = "research_scheduler_events"
    __table_args__ = {"schema": "research_scheduler"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
