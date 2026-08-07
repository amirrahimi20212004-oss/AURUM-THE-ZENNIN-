"""SQLAlchemy models for the `research_runner` schema
(ResearchRunner — Continuous Research Operating Infrastructure). Every
table is append-only -- `aurum_research_runner` gets SELECT/INSERT
only, no UPDATE/DELETE (docs/02 P-06/P-10). Mirrors
`research_scheduler.models`/`operator.daily_planning.models`'s
identical "new version = new row, current state resolved from the
event log at read time" discipline; nothing here is ever updated after
insert.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base scoped to the `research_runner` schema only."""


class ResearchCampaignRow(Base):
    """One immutable research-campaign manifest version (task
    requirement 2: "a manifest describing every research campaign").
    `campaign_id` is the stable natural key a caller refers to
    (`--campaign eurusd-regime-validation`); `campaign_definition_id`
    (PK) is a fresh id per version, mirroring `DailyPlanVersionRow`'s
    "PK is a fresh per-version id, `version: int` is the separate
    monotonic column" shape -- a campaign definition is never updated,
    only superseded by inserting a new, higher `version` row."""

    __tablename__ = "research_campaigns"
    __table_args__ = {"schema": "research_runner"}  # noqa: RUF012

    campaign_definition_id: Mapped[str] = mapped_column(String, primary_key=True)
    campaign_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    version: Mapped[int] = mapped_column(nullable=False, index=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    purpose: Mapped[str] = mapped_column(String, nullable=False)
    inputs: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    outputs: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    assumptions: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    required_datasets: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    generated_reports: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    success_criteria: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_by: Mapped[str] = mapped_column(String, nullable=False)


class ResearchRunRow(Base):
    """One pipeline execution attempt against one campaign version.
    `outcome`/`failed_stage`/`failure_reason`/`finished_at` start `NULL`
    at insert (the run has just started) -- **not** updated in place
    when the run finishes; `runner.run_campaign` inserts this row once,
    already carrying its terminal outcome, after the run has actually
    concluded (success, failure, or a not-ready skip), matching the
    append-only role grant (no UPDATE possible even if code tried).
    Full stage-by-stage progress lives in `ResearchRunEventRow`."""

    __tablename__ = "research_runs"
    __table_args__ = {"schema": "research_runner"}  # noqa: RUF012

    run_id: Mapped[str] = mapped_column(String, primary_key=True)
    campaign_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    campaign_definition_id: Mapped[str] = mapped_column(String, nullable=False)
    as_of: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    outcome: Mapped[str | None] = mapped_column(String, nullable=True)
    failed_stage: Mapped[str | None] = mapped_column(String, nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(String, nullable=True)


class ResearchRunEventRow(Base):
    """Generic, append-only, `kind`-discriminated audit trail -- one
    event per stage transition (`StageStarted`/`StageCompleted`/
    `StageFailed`/`StageSkipped`). Mirrors `ResearchSchedulerEventRow`/
    `DailyPlanEventRow` exactly."""

    __tablename__ = "research_run_events"
    __table_args__ = {"schema": "research_runner"}  # noqa: RUF012

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ResearchReportRow(Base):
    """Persisted report + metadata (task requirement 1: "persist
    reports and metadata"). Same JSONB-document + append-only pattern
    as `research.reports.ReportRow` (fresh `report_id` every call,
    never an UPDATE) but its own schema -- `ReportRow`'s columns are
    tightly shaped around one strategy experiment (`experiment_id`/
    `hypothesis_id`/`verdict`, all NOT NULL), which does not fit a
    campaign/pipeline-run report (no experiment, no verdict)."""

    __tablename__ = "research_reports"
    __table_args__ = {"schema": "research_runner"}  # noqa: RUF012

    report_id: Mapped[str] = mapped_column(String, primary_key=True)
    run_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    report_type: Mapped[str] = mapped_column(String, nullable=False, index=True)
    document: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ResearchEvidenceRow(Base):
    """The evidence-accumulation table (task requirement 3): one
    immutable row per run, never overwritten, appended to on every
    execution. `dataset_manifest_id` is `registry.DatasetSnapshotManifest`'s
    id (the verified candle range evaluated); `dataset_certification_id`
    is `marketdata.DatasetManifest`'s `dataset_id` (the imported/
    certified file identity) -- these are genuinely two separate
    manifest systems (see `research_runner.README`), both referenced
    here by string, never by cross-schema DB foreign key (matching this
    codebase's established insert-only, reference-by-id-string
    convention)."""

    __tablename__ = "research_evidence"
    __table_args__ = {"schema": "research_runner"}  # noqa: RUF012

    evidence_id: Mapped[str] = mapped_column(String, primary_key=True)
    run_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    campaign_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    instrument: Mapped[str] = mapped_column(String, nullable=False)
    timeframe: Mapped[str] = mapped_column(String, nullable=False)
    dataset_manifest_id: Mapped[str | None] = mapped_column(String, nullable=True)
    dataset_certification_id: Mapped[str | None] = mapped_column(String, nullable=True)
    certification_status: Mapped[str | None] = mapped_column(String, nullable=True)
    integrity_state: Mapped[str | None] = mapped_column(String, nullable=True)
    feature_engine_version: Mapped[str | None] = mapped_column(String, nullable=True)
    regime_engine_version: Mapped[str | None] = mapped_column(String, nullable=True)
    regime_taxonomy_version: Mapped[str | None] = mapped_column(String, nullable=True)
    report_id: Mapped[str | None] = mapped_column(String, nullable=True)
    confidence_summary: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
