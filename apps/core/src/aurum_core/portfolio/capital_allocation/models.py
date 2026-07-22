"""SQLAlchemy models for the capital-allocation tables within the
*existing* `portfolio` schema (Milestone 48, ADR-0050) -- reuses
`aurum_core.portfolio.models.Base` directly, the same declarative base
`portfolio_registrations`/`portfolio_events` already share. All six
tables are append-only -- the existing `aurum_portfolio` role gets
SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/P-10), unchanged
from Milestone 24.

`AllocationRow.recommended_weight`/`normalized_weight`/`allocation_score`
and `AllocationSetRow`/`AllocationSnapshotRow`'s own weight fields are
plain `Numeric` -- dimensionless `[0, 1]` ratios, mirroring
`research.opportunity_ranking.OpportunityScoreRow.overall_score`'s
convention, not `aurum_contracts.DecimalValue` (reserved for actual
currency-scaled amounts elsewhere in this module, e.g.
`portfolio.exposure`).
"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, DateTime, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from aurum_core.portfolio.models import Base


class AllocationSetRow(Base):
    """One immutable allocation-cycle identity. Never updated after
    insert. `status` is not a column here -- resolved fresh from
    `AllocationEventRow` (ADR-0050 Decision), mirroring every prior
    milestone's identical monotonic-status-index technique."""

    __tablename__ = "allocation_sets"
    __table_args__ = {"schema": "portfolio"}  # noqa: RUF012

    allocation_set_id: Mapped[str] = mapped_column(String, primary_key=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    parameters_version: Mapped[str] = mapped_column(String, nullable=False)
    cash_reserve_weight: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    total_opportunities_considered: Mapped[int] = mapped_column(Integer, nullable=False)
    total_opportunities_allocated: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class AllocationEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail scoped to
    `allocation_set_id` -- deliberately its own log, mirrors
    `research.explainability.ExplanationEventRow`'s identical shape."""

    __tablename__ = "allocation_events"
    __table_args__ = {"schema": "portfolio"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    allocation_set_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class AllocationRow(Base):
    """One immutable per-opportunity allocation line item within one
    `AllocationSet`. Never updated after insert -- a fresh row per
    `(allocation_set_id, opportunity_id)` pair, written once at
    calculation time."""

    __tablename__ = "allocations"
    __table_args__ = {"schema": "portfolio"}  # noqa: RUF012

    allocation_id: Mapped[str] = mapped_column(String, primary_key=True)
    allocation_set_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    opportunity_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    edge_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    allocation_score: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    recommended_weight: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    normalized_weight: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    components: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    supporting_explanation_id: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class AllocationConstraintRow(Base):
    """One immutable constraint-evaluation record per check applied
    during one `AllocationSet`'s own calculation -- `docs/66` §6:
    "Constraint evaluation must be explainable" is satisfied structurally
    by this table's own fields (limit/observed/breached/action), not by
    a runtime dependency on `research.explainability` (ADR-0050
    Context)."""

    __tablename__ = "allocation_constraints"
    __table_args__ = {"schema": "portfolio"}  # noqa: RUF012

    allocation_constraint_id: Mapped[str] = mapped_column(String, primary_key=True)
    allocation_set_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    constraint_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    target_reference: Mapped[str] = mapped_column(String, nullable=False)
    limit_value: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    observed_value: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    breached: Mapped[bool] = mapped_column(nullable=False)
    action_taken: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class AllocationHistoryRow(Base):
    """One immutable delta record between an opportunity's own two
    consecutive `Allocation` rows across allocation-set versions --
    mirrors `research.opportunity_ranking.OpportunityRankingHistoryRow`'s
    identical shape and purpose exactly."""

    __tablename__ = "allocation_history"
    __table_args__ = {"schema": "portfolio"}  # noqa: RUF012

    allocation_history_id: Mapped[str] = mapped_column(String, primary_key=True)
    opportunity_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    previous_allocation_id: Mapped[str] = mapped_column(String, nullable=False)
    new_allocation_id: Mapped[str] = mapped_column(String, nullable=False)
    previous_weight: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    new_weight: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    previous_rank: Mapped[int] = mapped_column(Integer, nullable=False)
    new_rank: Mapped[int] = mapped_column(Integer, nullable=False)
    new_allocation_set_version: Mapped[int] = mapped_column(Integer, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class AllocationSnapshotRow(Base):
    """One immutable, aggregate, resulting-portfolio-state record per
    `AllocationSet` -- distinct from `AllocationSetRow` (the cycle's own
    identity/metadata) and from `AllocationRow` (per-opportunity line
    items): this is the coarse-grained "what does the portfolio look
    like after this allocation" fact, satisfying "Retrieve Allocation
    Snapshots" as a genuinely separate repository operation (ADR-0050
    Decision, mirroring `docs/63`'s own disclosed "Retrieve Historical
    Rankings" vs "Retrieve Ranking History" precedent one level up)."""

    __tablename__ = "allocation_snapshots"
    __table_args__ = {"schema": "portfolio"}  # noqa: RUF012

    allocation_snapshot_id: Mapped[str] = mapped_column(String, primary_key=True)
    allocation_set_id: Mapped[str] = mapped_column(
        String, nullable=False, index=True, unique=True
    )
    total_allocated_weight: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    cash_reserve_weight: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    concentration_index: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    exposure_by_asset: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    exposure_by_sector: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    exposure_by_strategy: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    opportunity_count: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
