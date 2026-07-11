"""SQLAlchemy models for the `research` schema (DOC-15 §4.2; Milestone
3). Append-only, like every other schema (`aurum_research` role has
INSERT/SELECT only, no UPDATE/DELETE, docs/02 P-06/P-10) — a hypothesis
status change is a new `HypothesisStatusEvent` row, never a mutation of
the original `Hypothesis` document.

Scope note: this milestone implements only the dataset-snapshot and
hypothesis-registration substrate DOC-15 §4 needs (task scope item 9) —
not the full experiment tracker/MLflow integration/promotion governance
of DOC-15 §7-§9, which requires strategies and a Risk Engine that do not
exist yet (out of Milestone 3 scope by direct instruction).
"""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `research` schema only."""


class Hypothesis(Base):
    """The registered hypothesis document (DOC-15 §4.2). Immutable once
    inserted — `hypothesis_id` is the natural key, never reused.
    """

    __tablename__ = "hypotheses"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    hypothesis_id: Mapped[str] = mapped_column(String, primary_key=True)
    family_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    statement: Mapped[str] = mapped_column(String, nullable=False)
    mechanism_reasoning: Mapped[str] = mapped_column(String, nullable=False)
    source: Mapped[str] = mapped_column(String, nullable=False)
    registered_by: Mapped[str] = mapped_column(String, nullable=False)
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class HypothesisStatusEvent(Base):
    """Append-only status transition log (DOC-15 §3's lifecycle stages:
    draft -> registered -> in_progress -> accepted/rejected/...). The
    current status is always "the latest event for this hypothesis_id",
    never a mutable column (docs/02 P-06)."""

    __tablename__ = "hypothesis_status_events"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    hypothesis_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String, nullable=False)
    note: Mapped[str] = mapped_column(String, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
