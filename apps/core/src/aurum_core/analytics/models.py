"""SQLAlchemy models for the `analytics` schema (Milestone 39,
ADR-0041). All four tables are append-only -- `aurum_analytics` gets
SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/P-10). An analysis's
`status`, an execution's `status`/`completed_at`, and a result's
`status` are never mutable columns -- always resolved fresh from
`AnalysisEventRow` at read time, extending `research_orchestrator
.WorkflowStep`/`portfolio_intelligence`/`decision_engine`'s "secondary
entity derives status from the parent's shared event log" pattern.
`AnalysisExecutionRow` has no `created_at` column -- `started_at`
doubles as its own creation timestamp, since `start_execution` is the
sole creation-and-first-transition entry point (ADR-0041 Context/
Consequences item 2).
"""

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `analytics` schema only."""


class AnalysisRow(Base):
    """One immutable analysis identity. Never updated after insert --
    `notes` is captured once at creation time, mirrors every prior
    module's identical precedent. `status` is not a column here --
    resolved fresh from `AnalysisEventRow` (ADR-0041 Decision).
    `version` is caller-supplied and never auto-incremented -- no
    version-bump operation exists this milestone."""

    __tablename__ = "analyses"
    __table_args__ = {"schema": "analytics"}  # noqa: RUF012

    analysis_id: Mapped[str] = mapped_column(String, primary_key=True)
    analysis_name: Mapped[str] = mapped_column(String, nullable=False)
    analysis_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    version: Mapped[str] = mapped_column(String, nullable=False)
    notes: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class AnalysisEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail -- every
    registration, activation, execution start/completion/failure,
    result recording, deprecation, and archival lives here,
    distinguished only by `kind`. Shared by analysis-, execution-, and
    result-level events (`EXECUTION_STARTED`/`EXECUTION_COMPLETED`/
    `EXECUTION_FAILED`/`RESULT_RECORDED` each carry the target
    `execution_id`/`result_id` in their payload). Mirrors every other
    module's `*EventRow` exactly. Nothing is ever deleted -- the
    `aurum_analytics` role has no DELETE grant, a DB-enforced fact, not
    merely a convention."""

    __tablename__ = "analysis_events"
    __table_args__ = {"schema": "analytics"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    analysis_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class AnalysisExecutionRow(Base):
    """One immutable execution identity row. Never updated after insert
    -- `status`/`completed_at` are not columns here; they are resolved
    fresh from the parent analysis's own `AnalysisEventRow` log,
    filtered by `execution_id`. `started_at` is set once, at insertion,
    and doubles as this row's own creation timestamp -- there is no
    separate `created_at` field, since the instruction's own
    Repositories list names no "Create execution" operation distinct
    from `start_execution` (ADR-0041 Context/Consequences item 2)."""

    __tablename__ = "analysis_executions"
    __table_args__ = {"schema": "analytics"}  # noqa: RUF012

    execution_id: Mapped[str] = mapped_column(String, primary_key=True)
    analysis_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    execution_identifier: Mapped[str] = mapped_column(String, nullable=False)
    dataset_reference: Mapped[str] = mapped_column(String, nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class AnalysisResultRow(Base):
    """One immutable result identity row. Never updated after insert --
    `status` is not a column here; it is resolved fresh from the parent
    analysis's own `AnalysisEventRow` log, fixed at `"recorded"` for the
    entity's entire life (no lifecycle diagram this milestone -- mirrors
    `decision_engine.DecisionEvidenceRow`'s precedent). `result_
    reference` is opaque, never dereferenced."""

    __tablename__ = "analysis_results"
    __table_args__ = {"schema": "analytics"}  # noqa: RUF012

    result_id: Mapped[str] = mapped_column(String, primary_key=True)
    execution_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    result_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    result_reference: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
