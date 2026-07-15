"""SQLAlchemy models for the `discovery` schema (Milestone 20). Every
table is append-only -- `aurum_discovery` gets SELECT/INSERT only, no
UPDATE/DELETE (docs/02 P-06/P-10) -- mirrors `challenger`'s own tables
exactly. A research unit's definition is never edited or overwritten
once registered; its evolving promotion status, evidence grade, and
promotion recommendation are never mutable columns, they are derived
from the latest matching row in `DiscoveryEventRow` (mirrors
`challenger.ChallengerEventRow`'s "current state is always the latest
event" pattern).
"""

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `discovery` schema only."""


class ResearchUnitRow(Base):
    """One immutable research-unit definition -- a hypothesis under
    scientific evaluation, never a strategy and never itself a trading
    signal. See `discovery.research_unit.ResearchUnit` for the full,
    assembled read model (this row plus derived promotion status and
    evidence grade)."""

    __tablename__ = "research_units"
    __table_args__ = {"schema": "discovery"}  # noqa: RUF012

    unit_id: Mapped[str] = mapped_column(String, primary_key=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str] = mapped_column(String, nullable=False)
    creator: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    hypothesis_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    expected_behaviour: Mapped[str] = mapped_column(String, nullable=False)
    required_features: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    target_instrument_class: Mapped[str] = mapped_column(
        String, nullable=False, index=True
    )
    supported_timeframes: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    required_market_regime: Mapped[str | None] = mapped_column(String, nullable=True)
    expected_holding_horizon: Mapped[str] = mapped_column(String, nullable=False)
    reproducibility_fingerprint: Mapped[str] = mapped_column(String, nullable=False)


class DiscoveryEventRow(Base):
    """One generic, append-only, `kind`-discriminated audit-trail entry
    -- lifecycle transitions, promotion recommendations, and evidence-
    report snapshots all live here, distinguished only by `kind`.
    Mirrors `challenger.ChallengerEventRow`'s own event-table shape
    exactly. `subject_id` is always the `unit_id` of the research unit
    the event concerns. Nothing is ever deleted -- the `aurum_discovery`
    role has no DELETE grant, a DB-enforced fact, not merely a
    convention."""

    __tablename__ = "discovery_events"
    __table_args__ = {"schema": "discovery"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    subject_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    correlation_id: Mapped[str | None] = mapped_column(
        String, nullable=True, index=True
    )
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
