"""SQLAlchemy models for the autonomous-research-orchestrator tables
within the *existing* `research` schema (Milestone 46, ADR-0048) --
**no new bounded context**: this reuses `aurum_core.research.models
.Base` directly, the same declarative base `edge_lifecycle`'s and
`opportunity_ranking`'s own tables already share. All five tables are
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


class ResearchTaskRow(Base):
    """One immutable task-registration identity. Never updated after
    insert. `status` is not a column here -- resolved fresh from
    `ResearchTaskEventRow` (ADR-0048 Decision)."""

    __tablename__ = "research_tasks"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    research_task_id: Mapped[str] = mapped_column(String, primary_key=True)
    task_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    edge_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    opportunity_id: Mapped[str | None] = mapped_column(
        String, nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ResearchTaskEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail scoped to
    `research_task_id` -- deliberately its own log, exposed publicly as
    `ResearchExecutionHistory` (satisfies "Retrieve Task History"
    directly, mirrors `EdgeLifecycleEvent`'s precedent)."""

    __tablename__ = "research_task_events"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    research_task_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ResearchQueueEntryRow(Base):
    """One immutable per-queue-computation-pass snapshot row. Never
    updated after insert -- a fresh row is written every pass a task is
    included in, mirrors `OpportunityRankingRow`'s identical shape."""

    __tablename__ = "research_queue_entries"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    research_queue_id: Mapped[str] = mapped_column(String, primary_key=True)
    research_task_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    task_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    priority_score: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    queue_position: Mapped[int] = mapped_column(Integer, nullable=False)
    queue_version: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ResearchScheduleRow(Base):
    """One immutable scheduling decision, exactly one per task. Never
    updated after insert."""

    __tablename__ = "research_schedules"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    research_schedule_id: Mapped[str] = mapped_column(String, primary_key=True)
    research_task_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    priority_score: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    queue_position: Mapped[int | None] = mapped_column(Integer, nullable=True)
    scheduled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ResearchExecutionRow(Base):
    """One immutable execution record, exactly one per task, written
    atomically at completion. Never updated after insert."""

    __tablename__ = "research_executions"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    research_execution_id: Mapped[str] = mapped_column(String, primary_key=True)
    research_task_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    duration_seconds: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    outcome: Mapped[str] = mapped_column(String, nullable=False, index=True)
    failure_reason: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
