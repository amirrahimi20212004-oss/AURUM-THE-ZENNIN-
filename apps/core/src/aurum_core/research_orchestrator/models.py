"""SQLAlchemy models for the `research_orchestrator` schema (Milestone
36, ADR-0038). All four tables are append-only --
`aurum_research_orchestrator` gets SELECT/INSERT only, no UPDATE/DELETE
(docs/02 P-06/P-10). A workflow's `status`/`current_stage`/
`started_at`/`completed_at`, and a step's `status`/`started_at`/
`completed_at`, are never mutable columns -- always resolved fresh from
`WorkflowEventRow` at read time, mirroring every other module's
identical "current = latest event" discipline, extended here to a
secondary entity for the first time in this arc (ADR-0038 Context).
`WorkflowDependencyRow` is a single immutable fact with no companion
event table.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `research_orchestrator` schema
    only."""


class WorkflowRow(Base):
    """One immutable workflow identity. Never updated after insert --
    `notes` is captured once at creation time, mirrors every prior
    module's identical precedent. `status`/`current_stage`/
    `started_at`/`completed_at` are not columns here -- resolved fresh
    from `WorkflowEventRow` (ADR-0038 Decision)."""

    __tablename__ = "workflows"
    __table_args__ = {"schema": "research_orchestrator"}  # noqa: RUF012

    workflow_id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    workflow_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    notes: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class WorkflowEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail -- every
    queue, start, pause, step start/completion, completion, failure,
    and archival lives here, distinguished only by `kind`. Shared by
    both workflow-level and step-level events (`STEP_STARTED`/
    `STEP_COMPLETED` carry a `step_id` in their payload). Mirrors every
    other module's `*EventRow` exactly. Nothing is ever deleted -- the
    `aurum_research_orchestrator` role has no DELETE grant, a
    DB-enforced fact, not merely a convention."""

    __tablename__ = "workflow_events"
    __table_args__ = {"schema": "research_orchestrator"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    workflow_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class WorkflowStepRow(Base):
    """One immutable step identity row. Never updated after insert --
    `status`/`started_at`/`completed_at` are not columns here; they are
    resolved fresh from the parent workflow's own `WorkflowEventRow`
    log, filtered by `step_id` -- a first for a secondary entity in
    this arc (ADR-0038 Context/Consequences item 2). `created_at` is an
    ADR-added structural field, not in the instruction's literal field
    list."""

    __tablename__ = "workflow_steps"
    __table_args__ = {"schema": "research_orchestrator"}  # noqa: RUF012

    step_id: Mapped[str] = mapped_column(String, primary_key=True)
    workflow_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    step_name: Mapped[str] = mapped_column(String, nullable=False)
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    source_module: Mapped[str] = mapped_column(String, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class WorkflowDependencyRow(Base):
    """One immutable dependency fact -- no lifecycle, no companion
    event table. Purely declarative: tracked and queried, never
    automatically enforced, since the instruction's own field model
    names no blocked step to gate (ADR-0038 Context/Consequences item
    3)."""

    __tablename__ = "workflow_dependencies"
    __table_args__ = {"schema": "research_orchestrator"}  # noqa: RUF012

    dependency_id: Mapped[str] = mapped_column(String, primary_key=True)
    workflow_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    depends_on_step: Mapped[str] = mapped_column(String, nullable=False, index=True)
    required_status: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
