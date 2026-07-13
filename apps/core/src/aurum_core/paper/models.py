"""SQLAlchemy models for the `paper` schema (ADR-0014; docs/29).
Append-only — `aurum_paper` gets SELECT/INSERT only, no UPDATE/DELETE
(docs/02 P-06/P-10).
"""

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, Integer, SmallInteger, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `paper` schema only."""


class PaperSessionRow(Base):
    """One paper trading session (docs/29 §6) — immutable, insert-once
    metadata only (the `aurum_paper` role has no UPDATE grant, docs/02
    P-06). Lifecycle status (`running`/`halted`/`completed`) is never a
    column here; it is derived from the latest `"session_status_changed"`
    row in `PaperEventRow` for this `session_id` — exactly
    `shadow.ShadowSessionRow`'s own pattern (ADR-0013), applied here."""

    __tablename__ = "paper_sessions"
    __table_args__ = {"schema": "paper"}  # noqa: RUF012

    session_id: Mapped[str] = mapped_column(String, primary_key=True)
    start_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    provider: Mapped[str] = mapped_column(String, nullable=False)
    instrument: Mapped[str] = mapped_column(String, nullable=False)
    strategy_versions: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    feature_engine_version: Mapped[str] = mapped_column(String, nullable=False)
    feature_vector_schema_version: Mapped[str] = mapped_column(String, nullable=False)
    risk_profile_version: Mapped[str] = mapped_column(String, nullable=False)
    system_version: Mapped[str] = mapped_column(String, nullable=False)
    application_commit_hash: Mapped[str] = mapped_column(String, nullable=False)
    fingerprint: Mapped[str] = mapped_column(String, nullable=False)
    predecessor_session_id: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    starting_balance_mantissa: Mapped[int] = mapped_column(BigInteger, nullable=False)
    starting_balance_scale: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    account_currency: Mapped[str] = mapped_column(String, nullable=False)
    instrument_metadata_ref: Mapped[str] = mapped_column(String, nullable=False)
    cost_assumptions_ref: Mapped[str] = mapped_column(String, nullable=False)
    max_staleness_seconds: Mapped[int] = mapped_column(Integer, nullable=False)


class PaperEventRow(Base):
    """One paper order-lifecycle / ledger / position-lifecycle /
    session-status entry (docs/29 §6.2). One generic, append-only,
    `kind`-discriminated table — mirrors `shadow.ShadowEventRow`'s own
    generic-log shape exactly (ADR-0013), scoped to `paper`'s own
    schema."""

    __tablename__ = "paper_events"
    __table_args__ = {"schema": "paper"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    correlation_id: Mapped[str | None] = mapped_column(
        String, nullable=True, index=True
    )
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
