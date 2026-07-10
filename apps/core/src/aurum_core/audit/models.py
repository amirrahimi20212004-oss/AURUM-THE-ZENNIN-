"""SQLAlchemy model for the `audit` schema (docs/03 §3, §9; docs/02 P-13).

Append-only: the `aurum_audit` Postgres role granted by the Alembic
migration has INSERT/SELECT only, no UPDATE/DELETE ("no role has
UPDATE/DELETE", docs/03 §3) — enforced at the database level.

One generic log table, not one table per event/step type: docs/03 §9
describes audit as holding "the ordered, append-only record of
everything with correlation IDs" — a single ordered log, not a
structured decision store (that is `pipeline`'s own `decisions` schema).
Structured decision content (No Trade records, fingerprints) is never
duplicated here — the audit entry references it by ID.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `audit` schema only (see
    `aurum_core.registry.models.Base` for why this isn't shared)."""


class AuditLogEntry(Base):
    __tablename__ = "log_entries"
    # SQLAlchemy's declarative metaclass requires a plain dict literal
    # here; ClassVar conflicts with DeclarativeBase's own instance-variable
    # typing (mypy), so the ruff "mutable default" warning is a known,
    # accepted false positive for this SQLAlchemy 2.0 pattern.
    __table_args__ = {"schema": "audit"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    correlation_id: Mapped[str | None] = mapped_column(String, nullable=True)
    event_type: Mapped[str] = mapped_column(String, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
