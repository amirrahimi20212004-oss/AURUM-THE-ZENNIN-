"""SQLAlchemy models for the risk-governance tables within the
*existing* `portfolio` schema (Milestone 49, ADR-0051) -- reuses
`aurum_core.portfolio.models.Base` directly, the same declarative base
`portfolio_registrations`/`portfolio_events`/`capital_allocation`'s own
tables already share. All six tables are append-only -- the existing
`aurum_portfolio` role gets SELECT/INSERT only, no UPDATE/DELETE
(docs/02 P-06/P-10), unchanged from Milestone 24.
"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, Boolean, DateTime, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from aurum_core.portfolio.models import Base


class RiskReviewRow(Base):
    """One immutable risk-review identity. Never updated after insert.
    `status` is not a column here -- resolved fresh from
    `RiskReviewEventRow` via `lifecycle.resolve_risk_review_status`
    (ADR-0051 Decision)."""

    __tablename__ = "risk_reviews"
    __table_args__ = {"schema": "portfolio"}  # noqa: RUF012

    risk_review_id: Mapped[str] = mapped_column(String, primary_key=True)
    allocation_set_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    parameters_version: Mapped[str] = mapped_column(String, nullable=False)
    overall_governance_score: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    assessments: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class RiskReviewEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail scoped to
    `risk_review_id` -- mirrors `capital_allocation.AllocationEventRow`'s
    identical shape."""

    __tablename__ = "risk_review_events"
    __table_args__ = {"schema": "portfolio"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    risk_review_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class RiskConstraintRow(Base):
    """One immutable constraint-evaluation record per check performed
    during one `RiskReview`'s own evaluation -- every check performed,
    breached or not, mirrors `capital_allocation.AllocationConstraintRow`
    (though this module's own governance decision, `RiskDecisionRow`,
    lives separately from a per-constraint action field, unlike
    `AllocationConstraintRow.action_taken`, since risk constraints are
    independently *reported*, never individually *enforced* -- ADR-0051
    Context)."""

    __tablename__ = "risk_constraints"
    __table_args__ = {"schema": "portfolio"}  # noqa: RUF012

    risk_constraint_id: Mapped[str] = mapped_column(String, primary_key=True)
    risk_review_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    constraint_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    target_reference: Mapped[str] = mapped_column(String, nullable=False)
    limit_value: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    observed_value: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    breached: Mapped[bool] = mapped_column(Boolean, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class RiskViolationRow(Base):
    """One immutable violation record per *breached* constraint check --
    a richer, violation-specific view (severity, recommendation) than
    `RiskConstraintRow`'s own plain pass/fail record. `docs/67` §4.4:
    "Each violation records: Constraint, Observed Value, Threshold,
    Severity, Recommendation, Timestamp"."""

    __tablename__ = "risk_violations"
    __table_args__ = {"schema": "portfolio"}  # noqa: RUF012

    risk_violation_id: Mapped[str] = mapped_column(String, primary_key=True)
    risk_review_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    constraint_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    observed_value: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    threshold: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    severity: Mapped[str] = mapped_column(String, nullable=False, index=True)
    recommendation: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class RiskDecisionRow(Base):
    """One immutable governance-decision record per `RiskReview` --
    exactly one per review, capturing the outcome and its own
    deterministic reasoning text. `docs/67` §5.4: "Every decision must
    include deterministic reasoning"."""

    __tablename__ = "risk_decisions"
    __table_args__ = {"schema": "portfolio"}  # noqa: RUF012

    risk_decision_id: Mapped[str] = mapped_column(String, primary_key=True)
    risk_review_id: Mapped[str] = mapped_column(
        String, nullable=False, index=True, unique=True
    )
    outcome: Mapped[str] = mapped_column(String, nullable=False, index=True)
    reasoning: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class RiskReviewHistoryRow(Base):
    """One immutable delta record between an allocation set's own two
    consecutive `RiskReview`s -- mirrors
    `capital_allocation.AllocationHistoryRow`'s identical shape and
    purpose exactly, one level up the governance stack."""

    __tablename__ = "risk_review_history"
    __table_args__ = {"schema": "portfolio"}  # noqa: RUF012

    risk_review_history_id: Mapped[str] = mapped_column(String, primary_key=True)
    allocation_set_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    previous_risk_review_id: Mapped[str] = mapped_column(String, nullable=False)
    new_risk_review_id: Mapped[str] = mapped_column(String, nullable=False)
    previous_governance_score: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    new_governance_score: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    previous_outcome: Mapped[str] = mapped_column(String, nullable=False)
    new_outcome: Mapped[str] = mapped_column(String, nullable=False)
    new_version: Mapped[int] = mapped_column(Integer, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
