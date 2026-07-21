"""SQLAlchemy models for the explainability tables within the
*existing* `research` schema (Milestone 47, ADR-0049) -- **no new
bounded context**: this reuses `aurum_core.research.models.Base`
directly, the same declarative base `edge_lifecycle`/`opportunity_ranking`/
`autonomous_orchestrator`'s own tables already share. All four tables
are append-only -- the existing `aurum_research` role gets SELECT/INSERT
only, no UPDATE/DELETE (docs/02 P-06/P-10), unchanged from Milestone 3.

`ExplanationSectionRow.content` is `JSONB`, storing `dict[str, str]` at
the row level (`Decimal` converted to `str` before insert) -- the same
Decimal-as-string-in-JSONB convention every event `payload` and
`OpportunityScoreRow.components` in this codebase already uses.
"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, DateTime, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from aurum_core.research.models import Base


class ExplanationRow(Base):
    """One immutable explanation-generation identity. Never updated
    after insert. `status` is not a column here -- resolved fresh from
    `ExplanationEventRow` (ADR-0049 Decision)."""

    __tablename__ = "explanations"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    explanation_id: Mapped[str] = mapped_column(String, primary_key=True)
    target_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    target_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    target_status_at_generation: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ExplanationEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail scoped to
    `explanation_id` -- deliberately its own log, mirrors
    `research_task_events`/`opportunity_events`/`edge_events`."""

    __tablename__ = "explanation_events"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    explanation_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ExplanationSectionRow(Base):
    """One immutable explanation section. Never updated after insert --
    a fresh row per `(explanation_id, section_type)` pair, written once
    at generation time."""

    __tablename__ = "explanation_sections"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    explanation_section_id: Mapped[str] = mapped_column(String, primary_key=True)
    explanation_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    section_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    content: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ExplanationEvidenceRow(Base):
    """One immutable evidence snapshot -- copied from caller-supplied
    input at generation time, never a live foreign key into
    `edge_lifecycle.EdgeEvidence` or any `analytics.*` result table
    (ADR-0049 Context)."""

    __tablename__ = "explanation_evidence"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    explanation_evidence_id: Mapped[str] = mapped_column(String, primary_key=True)
    explanation_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    analysis_type: Mapped[str] = mapped_column(String, nullable=False)
    analysis_reference: Mapped[str] = mapped_column(String, nullable=False)
    contribution_score: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
