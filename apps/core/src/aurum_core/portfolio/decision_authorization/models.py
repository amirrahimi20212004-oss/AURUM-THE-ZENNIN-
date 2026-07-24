"""SQLAlchemy models for the decision-authorization tables within the
*existing* `portfolio` schema (Milestone 50, ADR-0052) -- reuses
`aurum_core.portfolio.models.Base` directly, the same declarative base
`capital_allocation`'s/`risk_governance`'s own tables already share.
All six tables are append-only -- the existing `aurum_portfolio` role
gets SELECT/INSERT only, no UPDATE/DELETE (docs/02 P-06/P-10),
unchanged from Milestone 24.

Unlike `risk_governance` (which split its governed judgement into a
separate `RiskReview`/`RiskDecision` pair), `Decision` here carries its
own `outcome`/`reasoning` directly -- the instruction's own five-entity
list (`Decision`, `DecisionReason`, `DecisionSnapshot`, `DecisionHistory`,
`DecisionAudit`) names no sixth, separate outcome-bearing entity, so the
root `DecisionRow` itself is the outcome-bearing record (`status` is
still resolved fresh from `DecisionEventRow`, exactly as every other
entity's status in this arc is; `outcome`/`reasoning` are fixed once at
creation time, exactly as `RiskReviewRow.overall_governance_score` is)."""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, DateTime, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from aurum_core.portfolio.models import Base


class DecisionRow(Base):
    """One immutable decision identity. Never updated after insert --
    `status` is resolved fresh from `DecisionEventRow`
    (`lifecycle.resolve_decision_status`); `outcome`/`reasoning` are
    fixed once at creation time (ADR-0052 Decision)."""

    __tablename__ = "decisions"
    __table_args__ = {"schema": "portfolio"}  # noqa: RUF012

    decision_id: Mapped[str] = mapped_column(String, primary_key=True)
    allocation_set_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    risk_review_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    parameters_version: Mapped[str] = mapped_column(String, nullable=False)
    overall_decision_score: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    assessments: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    outcome: Mapped[str] = mapped_column(String, nullable=False, index=True)
    reasoning: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class DecisionEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail scoped to
    `decision_id` -- mirrors `risk_governance.RiskReviewEventRow`'s
    identical shape."""

    __tablename__ = "decision_events"
    __table_args__ = {"schema": "portfolio"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    decision_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class DecisionReasonRow(Base):
    """One immutable reason record per named reason type, independently
    recorded per `docs/68` §7 -- one row per `Decision`'s own evaluation,
    covering all ten named reason types (several deliberately sharing an
    underlying value already governed by `RiskReview.assessments`,
    disclosed exactly as every prior milestone's identical "shared
    formula, distinct policy angle" precedent -- ADR-0052 Context)."""

    __tablename__ = "decision_reasons"
    __table_args__ = {"schema": "portfolio"}  # noqa: RUF012

    decision_reason_id: Mapped[str] = mapped_column(String, primary_key=True)
    decision_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    reason_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    value: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    narrative: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class DecisionSnapshotRow(Base):
    """One immutable explanation snapshot per `Decision` -- exactly one,
    frozen at creation time (`docs/68` §9: Summary/Supporting Evidence/
    Allocation Summary/Risk Summary/Decision Reasoning/Publication
    Status), referencing upstream evidence rather than duplicating it
    (`supporting_evidence` is the already-computed `DecisionReason`
    value map, not a re-derivation)."""

    __tablename__ = "decision_snapshots"
    __table_args__ = {"schema": "portfolio"}  # noqa: RUF012

    decision_snapshot_id: Mapped[str] = mapped_column(String, primary_key=True)
    decision_id: Mapped[str] = mapped_column(
        String, nullable=False, index=True, unique=True
    )
    summary: Mapped[str] = mapped_column(String, nullable=False)
    supporting_evidence: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    allocation_summary: Mapped[str] = mapped_column(String, nullable=False)
    risk_summary: Mapped[str] = mapped_column(String, nullable=False)
    decision_reasoning: Mapped[str] = mapped_column(String, nullable=False)
    publication_status: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class DecisionHistoryRow(Base):
    """One immutable delta record between an allocation set's own two
    consecutive `Decision`s -- mirrors
    `risk_governance.RiskReviewHistoryRow`'s identical shape and purpose,
    one level up the governance stack again."""

    __tablename__ = "decision_history"
    __table_args__ = {"schema": "portfolio"}  # noqa: RUF012

    decision_history_id: Mapped[str] = mapped_column(String, primary_key=True)
    allocation_set_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    previous_decision_id: Mapped[str] = mapped_column(String, nullable=False)
    new_decision_id: Mapped[str] = mapped_column(String, nullable=False)
    previous_score: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    new_score: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    previous_outcome: Mapped[str] = mapped_column(String, nullable=False)
    new_outcome: Mapped[str] = mapped_column(String, nullable=False)
    new_version: Mapped[int] = mapped_column(Integer, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class DecisionAuditRow(Base):
    """One immutable provenance record per `Decision` -- exactly one,
    recording precisely which upstream governed facts (allocation set
    version, risk review version, opportunity-ranking coverage) were
    consulted, distinct from both the narrative `DecisionSnapshotRow`
    (human-readable explanation) and the raw `DecisionEventRow` log
    (bare lifecycle timeline) -- a genuine reproducibility/provenance
    record, not a restatement of either (ADR-0052 Context)."""

    __tablename__ = "decision_audits"
    __table_args__ = {"schema": "portfolio"}  # noqa: RUF012

    decision_audit_id: Mapped[str] = mapped_column(String, primary_key=True)
    decision_id: Mapped[str] = mapped_column(
        String, nullable=False, index=True, unique=True
    )
    allocation_set_id: Mapped[str] = mapped_column(String, nullable=False)
    allocation_set_version: Mapped[int] = mapped_column(Integer, nullable=False)
    risk_review_id: Mapped[str] = mapped_column(String, nullable=False)
    risk_review_version: Mapped[int] = mapped_column(Integer, nullable=False)
    opportunity_ranking_count: Mapped[int] = mapped_column(Integer, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
