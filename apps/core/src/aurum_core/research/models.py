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
from typing import Any

from sqlalchemy import ARRAY, BigInteger, DateTime, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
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


class ExperimentRow(Base):
    """One experiment run (DOC-15 §9.1's mandatory per-run record;
    Milestone 4 task scope item 5). Append-only — a run's fields never
    change once inserted; a corrected/updated understanding of a run is
    always a *new* experiment row, never an edit of this one."""

    __tablename__ = "experiments"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    experiment_id: Mapped[str] = mapped_column(String, primary_key=True)
    hypothesis_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    family_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    strategy_id: Mapped[str] = mapped_column(String, nullable=False)
    strategy_version: Mapped[str] = mapped_column(String, nullable=False)
    parameter_set_version: Mapped[str] = mapped_column(String, nullable=False)
    dataset_manifest_id: Mapped[str] = mapped_column(String, nullable=False)
    manifest_regions_read: Mapped[list[str]] = mapped_column(
        ARRAY(String), nullable=False
    )
    feature_engine_version: Mapped[str] = mapped_column(String, nullable=False)
    feature_vector_schema_version: Mapped[str] = mapped_column(String, nullable=False)
    regime_taxonomy_version: Mapped[str] = mapped_column(String, nullable=False)
    regime_engine_version: Mapped[str] = mapped_column(String, nullable=False)
    execution_model_version: Mapped[str] = mapped_column(String, nullable=False)
    risk_profile_version: Mapped[str] = mapped_column(String, nullable=False)
    application_commit_hash: Mapped[str] = mapped_column(String, nullable=False)
    random_seed: Mapped[int] = mapped_column(Integer, nullable=False)
    partition: Mapped[str] = mapped_column(String, nullable=False)
    trial_number: Mapped[int] = mapped_column(Integer, nullable=False)
    is_frictionless: Mapped[bool] = mapped_column(nullable=False)
    outcome_status: Mapped[str] = mapped_column(String, nullable=False)
    metrics: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class TradeRow(Base):
    """One `TradeResult` (`research.execution`), persisted regardless of
    outcome (task scope item 12: "Persist all trial variants, not just
    winners" — applied one level down, to individual trades within a
    trial)."""

    __tablename__ = "trades"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    experiment_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    correlation_id: Mapped[str] = mapped_column(String, nullable=False)
    candidate_params_hash: Mapped[str] = mapped_column(String, nullable=False)
    strategy_id: Mapped[str] = mapped_column(String, nullable=False)
    strategy_version: Mapped[str] = mapped_column(String, nullable=False)
    regime_record_ref: Mapped[str | None] = mapped_column(String, nullable=True)
    direction: Mapped[str] = mapped_column(String, nullable=False)
    outcome: Mapped[str] = mapped_column(String, nullable=False)
    entry_fill_price: Mapped[str | None] = mapped_column(String, nullable=True)
    exit_price: Mapped[str | None] = mapped_column(String, nullable=True)
    entry_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    exit_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    r_multiple: Mapped[str | None] = mapped_column(String, nullable=True)
    mae: Mapped[str | None] = mapped_column(String, nullable=True)
    mfe: Mapped[str | None] = mapped_column(String, nullable=True)
    is_frictionless: Mapped[bool] = mapped_column(nullable=False)
    source_candle_ids: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ReportRow(Base):
    """A generated research report (task scope item 10), always derived
    from `ExperimentRow`/`TradeRow` records already in this schema —
    never hand-assembled (DOC-15 §7's "report template generated from
    tracker records only")."""

    __tablename__ = "reports"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    report_id: Mapped[str] = mapped_column(String, primary_key=True)
    experiment_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    verdict: Mapped[str] = mapped_column(String, nullable=False)
    reasons: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    failed_checks: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False)
    contamination_status: Mapped[str] = mapped_column(String, nullable=False)
    document: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class HoldoutUnlockRow(Base):
    """A deterministic, human-authorised holdout-unlock record (Milestone
    15 Part G; docs/15 §5.4; `research.holdout_unlock`). Append-only, and
    `family_id` is DB-uniquely constrained — exactly one unlock, ever, per
    family, enforced structurally (a unique-constraint violation, not
    merely an application-level check-then-insert race) rather than
    merely by convention."""

    __tablename__ = "holdout_unlocks"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    unlock_id: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    family_id: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    hypothesis_id: Mapped[str] = mapped_column(String, nullable=False)
    dataset_manifest_id: Mapped[str] = mapped_column(String, nullable=False)
    reviewer_identity: Mapped[str] = mapped_column(String, nullable=False)
    reason: Mapped[str] = mapped_column(String, nullable=False)
    scope_note: Mapped[str] = mapped_column(String, nullable=False)
    authorized_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
