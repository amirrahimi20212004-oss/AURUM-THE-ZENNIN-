"""SQLAlchemy models for the `monte_carlo_scenario_engine` schema
(Milestone 30, ADR-0032). All four tables are append-only --
`aurum_monte_carlo_scenario_engine` gets SELECT/INSERT only, no
UPDATE/DELETE (docs/02 P-06/P-10). A simulation's/scenario's current
status and every derived field are never mutable columns -- always
resolved fresh from the corresponding `*EventRow` at read time,
mirroring every other module's identical "current = latest event"
discipline.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `monte_carlo_scenario_engine`
    schema only."""


class SimulationRow(Base):
    """One immutable simulation identity. Never updated after insert --
    `num_iterations`/`random_seed`/`confidence_level` are fixed
    configuration decided before running, never derived from whatever
    results happen to come back (ADR-0032 Decision)."""

    __tablename__ = "simulations"
    __table_args__ = {"schema": "monte_carlo_scenario_engine"}  # noqa: RUF012

    simulation_id: Mapped[str] = mapped_column(String, primary_key=True)
    related_hypothesis_id: Mapped[str] = mapped_column(
        String, nullable=False, index=True
    )
    related_scenario_id: Mapped[str | None] = mapped_column(
        String, nullable=True, index=True
    )
    simulation_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    num_iterations: Mapped[int] = mapped_column(Integer, nullable=False)
    random_seed: Mapped[int] = mapped_column(Integer, nullable=False)
    confidence_level: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    notes: Mapped[str | None] = mapped_column(String, nullable=True)


class SimulationEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail for
    simulations. Nothing is ever deleted -- the
    `aurum_monte_carlo_scenario_engine` role has no DELETE grant, a
    DB-enforced fact, not merely a convention."""

    __tablename__ = "simulation_events"
    __table_args__ = {"schema": "monte_carlo_scenario_engine"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    simulation_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ScenarioRow(Base):
    """One immutable scenario identity. Never updated after insert --
    `parameters` (mutable in substance) live entirely in the event log,
    never on this row."""

    __tablename__ = "scenarios"
    __table_args__ = {"schema": "monte_carlo_scenario_engine"}  # noqa: RUF012

    scenario_id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str] = mapped_column(String, nullable=False)
    scenario_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ScenarioEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail for
    scenarios."""

    __tablename__ = "scenario_events"
    __table_args__ = {"schema": "monte_carlo_scenario_engine"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    scenario_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
