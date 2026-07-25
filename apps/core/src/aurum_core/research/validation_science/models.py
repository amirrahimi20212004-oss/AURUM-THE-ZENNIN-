"""SQLAlchemy models for the validation-science tables within the
*existing* `research` schema (Milestone 51, ADR-0053) -- reuses
`aurum_core.research.models.Base` directly, the same declarative base
`edge_lifecycle`'s/`opportunity_ranking`'s/`explainability`'s own
tables already share. All eight tables are append-only -- the existing
`aurum_research` role gets SELECT/INSERT only, no UPDATE/DELETE
(docs/02 P-06/P-10), unchanged from Milestone 3.

`ValidationStudy` carries its own `outcome`/`reasoning` directly (fixed
at creation), mirroring `Decision`'s own precedent (Milestone 50) --
the instruction's own seven-entity list names no separate outcome
entity.
"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, Boolean, DateTime, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from aurum_core.research.models import Base


class ValidationStudyRow(Base):
    """One immutable validation-study identity. Never updated after
    insert -- `status` is resolved fresh from `ValidationEventRow`
    (`lifecycle.resolve_validation_status`); `outcome`/`reasoning` are
    fixed once at creation time (ADR-0053 Decision)."""

    __tablename__ = "validation_studies"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    validation_study_id: Mapped[str] = mapped_column(String, primary_key=True)
    target_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    target_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    parameters_version: Mapped[str] = mapped_column(String, nullable=False)
    overall_validation_score: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    assessments: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    outcome: Mapped[str] = mapped_column(String, nullable=False, index=True)
    reasoning: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ValidationEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail scoped to
    `validation_study_id` -- mirrors `decision_authorization
    .DecisionEventRow`'s identical shape."""

    __tablename__ = "validation_events"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    validation_study_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ValidationResultRow(Base):
    """One immutable record per named deterministic metric (`docs/69`
    §7 -- Sharpe/Sortino/Calmar/Profit Factor/Expectancy/Maximum
    Drawdown/Recovery Factor/Win Rate/Average R/Tail Risk/Exposure/
    Holding Time/Turnover/Capacity Estimate), always all fourteen,
    regardless of outcome. `value` is nullable -- an undefined metric
    (e.g. Sharpe Ratio with fewer than two observations) is honestly
    recorded as `NULL`, never a fabricated zero."""

    __tablename__ = "validation_results"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    validation_result_id: Mapped[str] = mapped_column(String, primary_key=True)
    validation_study_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    metric_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    value: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    narrative: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ValidationScoreRow(Base):
    """One immutable record per named robustness dimension (`docs/69`
    §9 -- Market/Time/Instrument/Volatility/Liquidity/Regime/Execution
    robustness, plus the Overall Robustness Score), always all eight."""

    __tablename__ = "validation_scores"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    validation_score_id: Mapped[str] = mapped_column(String, primary_key=True)
    validation_study_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    dimension_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    value: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    narrative: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ValidationEvidenceRow(Base):
    """One immutable record per structured finding -- bias-detection
    checks (`docs/69` §8, seven named types), overfitting-analysis
    metrics (`docs/69` §10, five named metrics), and scientific-test
    outcomes (`docs/69` §6, nine named tests) all share this one
    flexible entity, distinguished by `category`/`evidence_type` (open
    strings), mirroring `decision_authorization.DecisionReason`'s own
    "one flexible, independently-recorded finding entity" precedent
    rather than three separate near-identical tables."""

    __tablename__ = "validation_evidence"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    validation_evidence_id: Mapped[str] = mapped_column(String, primary_key=True)
    validation_study_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    category: Mapped[str] = mapped_column(String, nullable=False, index=True)
    evidence_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    value: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    detected: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    narrative: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ValidationSnapshotRow(Base):
    """One immutable explanation snapshot per `ValidationStudy` --
    exactly one, frozen at creation time (`docs/69` §11: Summary/
    Statistical Findings/Bias Findings/Robustness Findings/Failure
    Conditions/Confidence Assessment/Recommendation)."""

    __tablename__ = "validation_snapshots"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    validation_snapshot_id: Mapped[str] = mapped_column(String, primary_key=True)
    validation_study_id: Mapped[str] = mapped_column(
        String, nullable=False, index=True, unique=True
    )
    summary: Mapped[str] = mapped_column(String, nullable=False)
    statistical_findings: Mapped[str] = mapped_column(String, nullable=False)
    bias_findings: Mapped[str] = mapped_column(String, nullable=False)
    robustness_findings: Mapped[str] = mapped_column(String, nullable=False)
    failure_conditions: Mapped[str] = mapped_column(String, nullable=False)
    confidence_assessment: Mapped[str] = mapped_column(String, nullable=False)
    recommendation: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ValidationHistoryRow(Base):
    """One immutable delta record between a target's own two
    consecutive `ValidationStudy`s -- mirrors `decision_authorization
    .DecisionHistoryRow`'s identical shape and purpose."""

    __tablename__ = "validation_history"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    validation_history_id: Mapped[str] = mapped_column(String, primary_key=True)
    target_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    target_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    previous_validation_study_id: Mapped[str] = mapped_column(String, nullable=False)
    new_validation_study_id: Mapped[str] = mapped_column(String, nullable=False)
    previous_score: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    new_score: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    previous_outcome: Mapped[str] = mapped_column(String, nullable=False)
    new_outcome: Mapped[str] = mapped_column(String, nullable=False)
    new_version: Mapped[int] = mapped_column(Integer, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ValidationReportRow(Base):
    """One immutable, consolidated report per `ValidationStudy` --
    exactly one, distinct from `ValidationSnapshotRow`'s own short,
    fixed-section explanation: the full bundled document (every metric,
    every score, every evidence finding, plus one narrative body),
    `docs/69` §4.8."""

    __tablename__ = "validation_reports"
    __table_args__ = {"schema": "research"}  # noqa: RUF012

    validation_report_id: Mapped[str] = mapped_column(String, primary_key=True)
    validation_study_id: Mapped[str] = mapped_column(
        String, nullable=False, index=True, unique=True
    )
    report_text: Mapped[str] = mapped_column(String, nullable=False)
    metrics_summary: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    scores_summary: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    evidence_summary: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
