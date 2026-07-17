"""SQLAlchemy models for the `portfolio` schema (Milestone 24, ADR-0026).
Both tables are append-only -- `aurum_portfolio` gets SELECT/INSERT
only, no UPDATE/DELETE (docs/02 P-06/P-10) -- mirrors `discovery`'s two-
table shape exactly (an immutable definitions table plus a generic,
`kind`-discriminated event log). A strategy's current status
(active/retired) is never a mutable column; it is derived from the
latest matching row in `PortfolioEventRow` (mirrors
`discovery.research_units`/`discovery_events`'s "current state is
always the latest event" pattern).
"""

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `portfolio` schema only."""


class PortfolioRegistrationRow(Base):
    """One immutable row per strategy admitted to the portfolio universe.
    Never updated -- retirement is recorded as a `RETIRED` event, never a
    column change. `source_champion_id`/`source_research_unit_id` are
    plain-string lineage references, never a cross-schema foreign key
    (mirrors `edge_observations.challenger_id`'s existing precedent --
    each module owns exactly one schema, per P-10)."""

    __tablename__ = "portfolio_registrations"
    __table_args__ = {"schema": "portfolio"}  # noqa: RUF012

    strategy_id: Mapped[str] = mapped_column(String, primary_key=True)
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    instrument: Mapped[str] = mapped_column(String, nullable=False)
    asset_class: Mapped[str] = mapped_column(String, nullable=False)
    registered_by: Mapped[str] = mapped_column(String, nullable=False)
    source_champion_id: Mapped[str | None] = mapped_column(String, nullable=True)
    source_research_unit_id: Mapped[str | None] = mapped_column(String, nullable=True)


class PortfolioEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail -- retirement,
    allocation computations, dynamic-trigger firings, correlation/
    concentration snapshots, health reports, and stress-test reports all
    live here, distinguished only by `kind`. Mirrors
    `discovery.DiscoveryEventRow`/`challenger.ChallengerEventRow` exactly.
    Nothing is ever deleted -- the `aurum_portfolio` role has no DELETE
    grant, a DB-enforced fact, not merely a convention."""

    __tablename__ = "portfolio_events"
    __table_args__ = {"schema": "portfolio"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    subject_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
