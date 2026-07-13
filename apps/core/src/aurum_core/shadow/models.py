"""SQLAlchemy models for the `shadow` schema (ADR-0013). Append-only —
`aurum_shadow` gets SELECT/INSERT only, no UPDATE/DELETE (docs/02
P-06/P-10).
"""

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `shadow` schema only."""


class ShadowSessionRow(Base):
    """One shadow session (`docs/19`/ADR-0013 Part B) — immutable,
    insert-once metadata only (the `aurum_shadow` role has no UPDATE
    grant, docs/02 P-06). Lifecycle status (`running`/`halted`/`completed`)
    is never a column here; it is derived from the latest
    `"session_status_changed"` row in `ShadowEventRow` for this
    `session_id` — exactly `registry.strategy_state_events`'s own
    "current state is always the latest event, never a mutation"
    pattern, applied to sessions."""

    __tablename__ = "shadow_sessions"
    __table_args__ = {"schema": "shadow"}  # noqa: RUF012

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
    validation_gates_version: Mapped[str] = mapped_column(String, nullable=False)
    promotion_logic_version: Mapped[str] = mapped_column(String, nullable=False)
    system_version: Mapped[str] = mapped_column(String, nullable=False)
    application_commit_hash: Mapped[str] = mapped_column(String, nullable=False)
    fingerprint: Mapped[str] = mapped_column(String, nullable=False)
    predecessor_session_id: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ShadowEventRow(Base):
    """One shadow decision-log / monitoring / alert / historical-comparison
    entry (`docs/19` §3/§4/§6; ADR-0013 Part C/D/F/G). One generic,
    append-only, `kind`-discriminated table — mirrors `audit.log_entries`'s
    own generic-log shape, scoped to `shadow`'s own schema so nothing
    written here duplicates or mutates `audit`'s cross-cutting trail."""

    __tablename__ = "shadow_events"
    __table_args__ = {"schema": "shadow"}  # noqa: RUF012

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
