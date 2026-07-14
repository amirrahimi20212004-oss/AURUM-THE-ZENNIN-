"""SQLAlchemy models for the `challenger` schema (Milestone 14). Every
table is append-only — `aurum_challenger` gets SELECT/INSERT only, no
UPDATE/DELETE (docs/02 P-06/P-10) — mirrors `shadow`/`paper`'s own
tables exactly. A champion is never edited or overwritten: "replacing"
one is always a new `ChampionRow` (see `champions.py`); a challenger's
lifecycle status is never a mutable column, it is derived from the
latest matching row in `ChallengerEventRow` (mirrors
`shadow.ShadowEventRow`'s "current state is always the latest event"
pattern).
"""

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `challenger` schema only."""


class ChampionRow(Base):
    """One immutable champion configuration for a strategy (a specific,
    named parameter-value set). Never updated: "replacing" a champion
    always inserts a new row with `champion_number` one higher than the
    prior one for the same `strategy_id` — never an edit of this one."""

    __tablename__ = "champions"
    __table_args__ = {"schema": "challenger"}  # noqa: RUF012

    champion_id: Mapped[str] = mapped_column(String, primary_key=True)
    strategy_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    strategy_version: Mapped[str] = mapped_column(String, nullable=False)
    champion_number: Mapped[int] = mapped_column(nullable=False)
    parameter_values: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    source: Mapped[str] = mapped_column(String, nullable=False)
    source_challenger_id: Mapped[str | None] = mapped_column(String, nullable=True)
    fingerprint: Mapped[str] = mapped_column(String, nullable=False)
    created_by: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ChallengerRow(Base):
    """One challenger — exactly one named parameter differs from its
    parent champion's own `parameter_values` (enforced in
    `challengers.create_challenger`, not merely documented here).
    Immutable once inserted; its evolving lifecycle status lives in
    `ChallengerEventRow`, never as a column on this row."""

    __tablename__ = "challengers"
    __table_args__ = {"schema": "challenger"}  # noqa: RUF012

    challenger_id: Mapped[str] = mapped_column(String, primary_key=True)
    champion_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    hypothesis_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    strategy_id: Mapped[str] = mapped_column(String, nullable=False)
    strategy_version: Mapped[str] = mapped_column(String, nullable=False)
    varied_parameter_id: Mapped[str] = mapped_column(String, nullable=False)
    varied_parameter_display_alias: Mapped[str] = mapped_column(String, nullable=False)
    base_value: Mapped[str] = mapped_column(String, nullable=False)
    challenger_value: Mapped[str] = mapped_column(String, nullable=False)
    parameter_values: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    rationale: Mapped[str] = mapped_column(String, nullable=False)
    author: Mapped[str] = mapped_column(String, nullable=False)
    fingerprint: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ChallengerEventRow(Base):
    """One generic, append-only, `kind`-discriminated audit-trail entry
    — lifecycle transitions, validation-stage completions, comparison
    reports, and promotion decisions all live here, distinguished only
    by `kind`. Mirrors `shadow.ShadowEventRow`/`paper`'s own event-table
    shape exactly. `subject_id` is whichever `challenger_id` (almost
    always) or `champion_id` (only the `champion_seeded` kind) the event
    concerns. Nothing is ever deleted — the `aurum_challenger` role has
    no DELETE grant, a DB-enforced fact, not merely a convention."""

    __tablename__ = "challenger_events"
    __table_args__ = {"schema": "challenger"}  # noqa: RUF012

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
