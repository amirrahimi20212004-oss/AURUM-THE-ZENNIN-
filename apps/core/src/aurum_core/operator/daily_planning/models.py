"""SQLAlchemy models for the daily-planning tables within the new
`operator` schema (Milestone 53, ADR-0055) -- reuses
`aurum_core.operator.models.Base`, the declarative base this milestone
introduces for the `operator` top-level package (`operator_intelligence`
itself owns no tables). All four tables are append-only -- the new
`aurum_operator` role gets SELECT/INSERT only, no UPDATE/DELETE
(docs/02 P-06/P-10), mirroring every prior schema's identical discipline.

Four persisted entities cover the instruction's own sixteen named "Core
Domain Objects": `DailyPlanVersionRow` is the one immutable, lifecycle-
bearing row per plan generation (the instruction's own `DailyPlan`/
`DailyPlanVersion` pair collapses to this one persisted row plus a
computed aggregate read model -- `daily_planning.snapshot.DailyPlan` --
built fresh from it, mirroring `capital_allocation`'s own
`AllocationSet`(persisted)/`AllocationSnapshot`(computed aggregate)
split). `WatchlistEntryRow` is one row per opportunity per plan version
-- needed so "Daily Plan Comparison" can diff two *real* historical
rows, not two freshly-recomputed-and-potentially-drifted facts.
`DailyPlanningEvidenceRow` is the provenance record every explanation
and every watchlist entry claim traces back to (`docs/71` §9's own
"every explanation must terminate in raw evidence"). `DailyPlanEventRow`
is the generic, `kind`-discriminated audit log every other read model
(`DailyPlanningTimeline` most directly) reconstructs from -- mirrors
`portfolio.PortfolioEventRow`'s identical multi-purpose shape. Every
other named object (`DailyPlanningSession`/`Snapshot`/`Summary`/
`Watchlist`/`PriorityAssessment`/`ScenarioAssessment`/`MacroAgenda`/
`RiskOutlook`/`PortfolioSummary`/`OperatorChecklist`/`Timeline`) is a
computed, frozen value object assembled fresh at read time, never a
fifth table -- mirrors `operator_intelligence`'s own established
"named entity != persisted row" precedent one layer down (ADR-0054
Context), now proven to hold even in a genuinely-persisted sibling
subpackage.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, Date, DateTime, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from aurum_core.operator.models import Base


class DailyPlanVersionRow(Base):
    """One immutable row per plan generation. Never updated after insert
    -- `status` is resolved fresh from `DailyPlanEventRow`
    (`lifecycle.resolve_daily_plan_status`); every other field is fixed
    once at generation time, mirroring `RiskReviewRow`'s/`DecisionRow`'s
    own "outcome fixed at creation" precedent."""

    __tablename__ = "daily_plan_versions"
    __table_args__ = {"schema": "operator"}  # noqa: RUF012

    daily_plan_version_id: Mapped[str] = mapped_column(String, primary_key=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    parameters_version: Mapped[str] = mapped_column(String, nullable=False)
    plan_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    market_outlook: Mapped[str] = mapped_column(String, nullable=False)
    overall_readiness: Mapped[str] = mapped_column(String, nullable=False)
    primary_focus: Mapped[str] = mapped_column(String, nullable=False)
    expected_volatility: Mapped[str] = mapped_column(String, nullable=False)
    research_confidence: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    validation_confidence: Mapped[Decimal | None] = mapped_column(
        Numeric, nullable=True
    )
    portfolio_readiness: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class DailyPlanEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail scoped to
    `daily_plan_version_id` -- mirrors `portfolio.PortfolioEventRow`'s
    identical multi-purpose shape (lifecycle transitions, priority
    changes, evidence updates, and operator acknowledgement all live
    here, distinguished only by `kind`, per `lifecycle.py`'s own
    Context)."""

    __tablename__ = "daily_plan_events"
    __table_args__ = {"schema": "operator"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    daily_plan_version_id: Mapped[str] = mapped_column(
        String, nullable=False, index=True
    )
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class WatchlistEntryRow(Base):
    """One immutable row per opportunity per plan version -- `docs/71`
    §7's own eleven required fields. `priority_rank`/`priority_level`
    are resolved once by `priority.compute_priority_assessment`'s own
    fixed, never-weighted rule ordering (`docs/71` §8 Context) and
    persisted verbatim, never re-derived at read time -- reproducibility
    for a given plan version means reading back the *same* rank every
    time, not recomputing against whatever the platform's own facts
    happen to be right now."""

    __tablename__ = "watchlist_entries"
    __table_args__ = {"schema": "operator"}  # noqa: RUF012

    watchlist_entry_id: Mapped[str] = mapped_column(String, primary_key=True)
    daily_plan_version_id: Mapped[str] = mapped_column(
        String, nullable=False, index=True
    )
    opportunity_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    edge_id: Mapped[str] = mapped_column(String, nullable=False)
    asset: Mapped[str] = mapped_column(String, nullable=False)
    direction: Mapped[str] = mapped_column(String, nullable=False)
    priority_rank: Mapped[int] = mapped_column(Integer, nullable=False)
    priority_level: Mapped[str] = mapped_column(String, nullable=False, index=True)
    readiness_level: Mapped[str] = mapped_column(String, nullable=False)
    activation_conditions: Mapped[str] = mapped_column(String, nullable=False)
    trigger_zone: Mapped[str | None] = mapped_column(String, nullable=True)
    research_confidence: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    validation_confidence: Mapped[Decimal | None] = mapped_column(
        Numeric, nullable=True
    )
    risk_status: Mapped[str] = mapped_column(String, nullable=False)
    time_sensitivity: Mapped[str] = mapped_column(String, nullable=False)
    invalidation_conditions: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class DailyPlanningEvidenceRow(Base):
    """One immutable evidence-reference row per claim a plan version
    makes -- `docs/71` §11's own "every explanation must terminate in
    raw evidence." `evidence_type` names which upstream governed source
    `reference_id` points into (`opportunity_ranking`/`validation_study`/
    `risk_review`/`decision`/`allocation`/`macro_event`); `macro_event`
    is the one caller-supplied, never-fabricated exception (`docs/71`
    §10 Context: no economic-calendar integration exists anywhere on
    this platform), mirroring `OperatorEvidenceInput`'s own established
    precedent one layer down."""

    __tablename__ = "daily_planning_evidence"
    __table_args__ = {"schema": "operator"}  # noqa: RUF012

    daily_planning_evidence_id: Mapped[str] = mapped_column(String, primary_key=True)
    daily_plan_version_id: Mapped[str] = mapped_column(
        String, nullable=False, index=True
    )
    evidence_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    reference_id: Mapped[str] = mapped_column(String, nullable=False)
    claim: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
